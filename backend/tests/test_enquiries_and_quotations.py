import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_public_enquiry_and_customer_matching(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    phone = "+8801711998877"
    # 1. Public user submits enquiry
    resp = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Tanzim Hasan",
            "phone": phone,
            "email": "tanzim@example.com",
            "notes": "Interested in Sundarbans tour for 4 people.",
            "travellers": 4,
            "preferred_date": "2026-12-20T00:00:00Z",
        },
    )
    assert resp.status_code == 201, f"Enquiry submission failed: {resp.text}"
    data = resp.json()
    assert data["customer_name"] == "Tanzim Hasan"
    assert data["phone_normalized"] == phone
    assert data["status"] == "NEW"
    assert data["source"] == "WEBSITE"
    assert data["email"] == "tanzim@example.com"
    assert data["notes"] == "Interested in Sundarbans tour for 4 people."
    assert data["preferred_date"] is not None
    assert data["created_at"] is not None
    assert data["customer_id"] is not None
    customer_id = data["customer_id"]

    detail = await client.get(f"/api/v1/owner/enquiries/{data['id']}", headers=owner_headers)
    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data["customer_name"] == "Tanzim Hasan"
    assert detail_data["phone_normalized"] == phone
    assert detail_data["travellers"] == 4

    listing = await client.get(
        "/api/v1/owner/enquiries",
        params={"search": phone},
        headers=owner_headers,
    )
    assert listing.status_code == 200
    listed = listing.json()[0]
    assert listed["customer_name"] == "Tanzim Hasan"
    assert listed["phone_normalized"] == phone
    assert listed["source"] == "WEBSITE"
    assert "package_title" in listed

    # 2. Public user submits another enquiry with same phone and similar name
    resp2 = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Tanzim Hasan",
            "phone": phone,
            "notes": "Another inquiry for next month.",
            "travellers": 2,
        },
    )
    assert resp2.status_code == 201
    data2 = resp2.json()
    # Should attach to the same customer
    assert data2["customer_id"] == customer_id
    assert data2["possible_match_customer_id"] is None


@pytest.mark.asyncio
async def test_enquiry_name_discrepancy_and_match_confirmation(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    phone = f"+8801712{uuid.uuid4().hex[:6]}"
    # 1. Initial customer created
    resp = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Arif Chowdhury",
            "phone": phone,
            "notes": "Hello from Arif",
        },
    )
    assert resp.status_code == 201
    first_cust_id = resp.json()["customer_id"]

    # 2. Second enquiry with same phone but very different name
    resp2 = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Farhana Sultana",
            "phone": phone,
            "notes": "Hello from Farhana",
        },
    )
    assert resp2.status_code == 201
    data2 = resp2.json()
    # Creates new customer for Farhana, but flags Arif as possible match!
    assert data2["customer_id"] != first_cust_id
    assert data2["possible_match_customer_id"] == first_cust_id
    enquiry_id = data2["id"]

    # 3. Owner confirms match to merge/link to first customer
    resp_confirm = await client.post(
        f"/api/v1/owner/enquiries/{enquiry_id}/confirm-customer?confirm=true",
        headers=owner_headers,
    )
    assert resp_confirm.status_code == 200
    assert resp_confirm.json()["customer_id"] == first_cust_id
    assert resp_confirm.json()["possible_match_customer_id"] is None


@pytest.mark.asyncio
async def test_enquiry_status_transitions_and_notes(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    # Create enquiry
    resp = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Kamrul Islam",
            "phone": "+8801819001122",
            "notes": "Planning trip to Cox's Bazar",
        },
    )
    assert resp.status_code == 201
    enquiry_id = resp.json()["id"]

    # Add note
    note_resp = await client.post(
        f"/api/v1/owner/enquiries/{enquiry_id}/notes",
        headers=owner_headers,
        json={"note_text": "Called customer, agreed to send quotation."},
    )
    assert note_resp.status_code == 201
    assert note_resp.json()["note_text"] == "Called customer, agreed to send quotation."

    detail = await client.get(f"/api/v1/owner/enquiries/{enquiry_id}", headers=owner_headers)
    note_history = detail.json()["notes_history"]
    assert len(note_history) == 1
    assert note_history[0]["note_text"] == "Called customer, agreed to send quotation."
    assert note_history[0]["author_name"]
    assert note_history[0]["created_at"]

    # Valid status transition: NEW -> CONTACTED
    trans_resp = await client.patch(
        f"/api/v1/owner/enquiries/{enquiry_id}/status",
        headers=owner_headers,
        json={"status": "CONTACTED"},
    )
    assert trans_resp.status_code == 200
    assert trans_resp.json()["status"] == "CONTACTED"

    # Invalid status transition: CONTACTED -> CONVERTED directly (not allowed without quote/booking)
    invalid_resp = await client.patch(
        f"/api/v1/owner/enquiries/{enquiry_id}/status",
        headers=owner_headers,
        json={"status": "CONVERTED"},
    )
    assert invalid_resp.status_code == 409
    assert invalid_resp.json()["error"]["code"] == "CONFLICT"


@pytest.mark.asyncio
async def test_quotation_lifecycle_and_versioning(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    # 1. Create a customer and enquiry
    unique_phone = f"+88016{uuid.uuid4().hex[:8]}"[:14]
    enq_resp = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Nabil Ahmed",
            "phone": unique_phone,
            "email": f"nabil_{uuid.uuid4().hex[:6]}@example.com",
            "notes": "Looking for Sylhet trip",
        },
    )
    assert enq_resp.status_code == 201
    enquiry_id = enq_resp.json()["id"]

    # 2. Create a package
    pkg_resp = await client.post(
        "/api/v1/owner/packages",
        headers=owner_headers,
        json={
            "title": "Sylhet Tea Garden Tour",
            "slug": f"sylhet-tea-{uuid.uuid4().hex[:6]}",
            "destination": "Sylhet",
            "base_price": 7500,
        },
    )
    assert pkg_resp.status_code in (200, 201)
    package_id = pkg_resp.json()["id"]

    # 3. Create Quotation: 3 travellers * 7500 = 22500, discount = 1500 => total = 21000
    valid_until = (datetime.now(UTC) + timedelta(days=7)).isoformat()
    quote_resp = await client.post(
        "/api/v1/owner/quotations",
        headers=owner_headers,
        json={
            "enquiry_id": enquiry_id,
            "package_id": package_id,
            "travellers": 3,
            "price_per_traveller": 7500,
            "discount": 1500,
            "advance_required": 10000,
            "valid_until": valid_until,
            "notes_terms": "Includes resort stay and breakfast.",
        },
    )
    assert quote_resp.status_code == 201, f"Quotation creation failed: {quote_resp.text}"
    quote = quote_resp.json()
    assert quote["quotation_number"].startswith("QT-")
    assert quote["total"] == 21000
    assert quote["status"] == "DRAFT"
    assert quote["version"] == 1
    quote_id = quote["id"]

    # 4. Update Quotation: creates version 2
    update_resp = await client.put(
        f"/api/v1/owner/quotations/{quote_id}",
        headers=owner_headers,
        json={
            "travellers": 4,
            "price_per_traveller": 7000,
            "discount": 1000,
            "advance_required": 10000,
        },
    )
    assert update_resp.status_code == 200
    updated_quote = update_resp.json()
    # 4 * 7000 - 1000 = 27000
    assert updated_quote["total"] == 27000
    assert updated_quote["version"] == 2

    # 5. Send quotation
    send_resp = await client.post(
        f"/api/v1/owner/quotations/{quote_id}/send",
        headers=owner_headers,
    )
    assert send_resp.status_code == 200
    assert send_resp.json()["status"] == "SENT"

    # 6. Accept quotation
    accept_resp = await client.post(
        f"/api/v1/owner/quotations/{quote_id}/accept",
        headers=owner_headers,
    )
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "ACCEPTED"

    # 7. Printable view
    print_resp = await client.get(
        f"/api/v1/owner/quotations/{quote_id}/printable",
        headers=owner_headers,
    )
    assert print_resp.status_code == 200
    assert "Sylhet Tea Garden Tour" in print_resp.text
    assert "Nabil Ahmed" in print_resp.text


@pytest.mark.asyncio
async def test_owner_quotation_and_customer_auth_guards(
    client: AsyncClient,
    customer_headers: dict[str, str],
) -> None:
    # Customer token cannot access owner routes
    resp = await client.get("/api/v1/owner/enquiries", headers=customer_headers)
    assert resp.status_code == 403

    resp2 = await client.get("/api/v1/owner/customers", headers=customer_headers)
    assert resp2.status_code == 403

    # Unauthenticated
    resp3 = await client.get("/api/v1/owner/quotations")
    assert resp3.status_code == 401
