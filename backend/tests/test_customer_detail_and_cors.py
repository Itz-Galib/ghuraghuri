import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

from app.db.session import AsyncSessionLocal
from app.main import create_app
from app.models.agency import Agency
from app.models.customer import Customer
from app.models.enquiry import Enquiry, EnquirySource, EnquiryStatus
from app.services.customer_service import CustomerService


async def _create_departure(
    client: AsyncClient, owner_headers: dict[str, str]
) -> tuple[str, str]:
    slug = f"customer-detail-{uuid.uuid4().hex[:8]}"
    package_res = await client.post(
        "/api/v1/owner/packages",
        headers=owner_headers,
        json={
            "title": "Customer Detail Package",
            "slug": slug,
            "destination": "Sylhet",
            "base_price": 5000.00,
            "itinerary_days": [
                {"day_number": 1, "title": "Arrival", "description": "Arrive in Sylhet."}
            ],
        },
    )
    assert package_res.status_code in (200, 201), package_res.text
    package_id = package_res.json()["id"]

    departure_date = date.today() + timedelta(days=45)
    departure_res = await client.post(
        "/api/v1/owner/departures",
        headers=owner_headers,
        json={
            "package_id": package_id,
            "departure_date": departure_date.isoformat(),
            "return_date": (departure_date + timedelta(days=3)).isoformat(),
            "booking_deadline": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
            "capacity": 10,
        },
    )
    assert departure_res.status_code in (200, 201), departure_res.text
    return package_id, departure_res.json()["id"]


@pytest.mark.asyncio
async def test_customer_detail_loads_related_records_and_filters_by_agency(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    unique_hex = uuid.uuid4().hex[:10]
    phone = "+88017" + "".join(str(int(char, 16) % 10) for char in unique_hex)
    unique_email = f"detail.verification.{unique_hex}@example.com"
    enquiry_res = await client.post(
        "/api/v1/public/enquiries",
        json={
            "customer_name": "Detail Verification Customer",
            "phone": phone,
            "email": unique_email,
            "travellers": 2,
            "notes": "Original detail verification message",
        },
    )
    assert enquiry_res.status_code == 201, enquiry_res.text
    customer_id = enquiry_res.json()["customer_id"]

    _, departure_id = await _create_departure(client, owner_headers)
    booking_res = await client.post(
        "/api/v1/owner/bookings",
        headers=owner_headers,
        json={
            "customer_id": customer_id,
            "departure_id": departure_id,
            "travellers": 2,
            "notes": "Detail verification booking",
        },
    )
    assert booking_res.status_code == 201, booking_res.text
    booking_number = booking_res.json()["booking_number"]

    async with AsyncSessionLocal() as session:
        other_agency = Agency(
            name="Other Agency",
            slug=f"other-agency-{uuid.uuid4().hex[:8]}",
        )
        session.add(other_agency)
        await session.flush()

        # A malformed cross-agency row must never leak into this agency's detail view.
        session.add(
            Enquiry(
                agency_id=other_agency.id,
                customer_id=customer_id,
                customer_name="Foreign Agency Enquiry",
                phone_normalized=phone,
                notes="must not appear",
                source=EnquirySource.PHONE,
                status=EnquiryStatus.NEW,
                travellers=1,
            )
        )
        foreign_customer = Customer(
            agency_id=other_agency.id,
            full_name="Foreign Agency Customer",
            phone_normalized=f"+88017{uuid.uuid4().int % 10**8:08d}",
        )
        session.add(foreign_customer)
        await session.commit()
        foreign_customer_id = foreign_customer.id

    detail = await client.get(
        f"/api/v1/owner/customers/{customer_id}", headers=owner_headers
    )
    assert detail.status_code == 200, detail.text
    data = detail.json()
    assert data["full_name"] == "Detail Verification Customer"
    assert data["enquiries_count"] == 1
    assert data["quotations_count"] == 0
    assert data["bookings_count"] == 1

    assert len(data["enquiries"]) == 1
    enquiry = data["enquiries"][0]
    assert enquiry["notes"] == "Original detail verification message"
    assert enquiry["source"] == "WEBSITE"
    assert "package_title" in enquiry
    assert "preferred_date" in enquiry
    assert "notes_history" in enquiry

    assert len(data["bookings"]) == 1
    booking = data["bookings"][0]
    assert booking["booking_number"] == booking_number
    assert booking["customer_name"] == "Detail Verification Customer"
    assert booking["package_title"] == "Customer Detail Package"
    assert booking["notes"] == "Detail verification booking"
    assert any(event["event_type"] == "CREATED" for event in booking["events"])

    foreign_detail = await client.get(
        f"/api/v1/owner/customers/{foreign_customer_id}", headers=owner_headers
    )
    assert foreign_detail.status_code == 404
    assert foreign_detail.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_handled_errors_include_cors_headers(client: AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/owner/customers/{uuid.uuid4()}",
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"


@pytest.mark.asyncio
async def test_unhandled_errors_include_cors_headers(
    monkeypatch: pytest.MonkeyPatch,
    owner_headers: dict[str, str],
) -> None:
    async def explode(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("deliberate 500 verification")

    monkeypatch.setattr(CustomerService, "get_customer", staticmethod(explode))

    app = create_app()
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            f"/api/v1/owner/customers/{uuid.uuid4()}",
            headers={
                **owner_headers,
                "Origin": "http://localhost:5173",
                "X-Request-ID": "cors-500-verification",
            },
        )

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"
    assert response.headers["vary"] == "Origin"
    assert response.headers["x-request-id"] == "cors-500-verification"
