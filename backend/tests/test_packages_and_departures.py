import io
import uuid
from datetime import date, timedelta

import pytest
from httpx import AsyncClient

from app.core.config import settings


@pytest.mark.asyncio
async def test_package_and_departure_lifecycle(client: AsyncClient) -> None:
    # 1. Owner Login
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": settings.OWNER_EMAIL, "password": settings.OWNER_PASSWORD},
    )
    assert login_res.status_code == 200
    owner_token = login_res.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Package in DRAFT
    slug = f"sajek-valley-escape-{uuid.uuid4().hex[:6]}"
    create_payload = {
        "title": "Sajek Valley Cloud Escape",
        "slug": slug,
        "destination": "Sajek, Rangamati",
        "description": "3 days and 2 nights amidst the clouds of Sajek.",
        "base_price": 7500.00,
        "discount": 500.00,
        "advance_amount": 2000.00,
        "currency": "BDT",
        "itinerary_days": [
            {
                "day_number": 1,
                "title": "Journey to Sajek",
                "description": "Board morning Chander Gari from Dighinala.",
                "accommodation": "Resort RungRang",
                "meals": "Lunch, Dinner",
            },
            {
                "day_number": 2,
                "title": "Helipad Sunset & Konglak Para",
                "description": "Trek to Konglak para summit.",
                "accommodation": "Resort RungRang",
                "meals": "Breakfast, Lunch, Dinner",
            },
        ],
        "inclusions": [
            {"item": "Dhaka - Khagrachari AC Bus"},
            {"item": "Chander Gari for 3 days"},
        ],
        "exclusions": [
            {"item": "Personal shopping & mineral water"},
        ],
    }

    pkg_res = await client.post(
        "/api/v1/owner/packages",
        json=create_payload,
        headers=owner_headers,
    )
    assert pkg_res.status_code == 200, pkg_res.text
    package = pkg_res.json()
    package_id = package["id"]
    assert package["status"] == "DRAFT"
    assert len(package["itinerary_days"]) == 2

    # 3. Try to publish without cover image -> Expect 400 or 422 validation error
    pub_attempt = await client.post(
        f"/api/v1/owner/packages/{package_id}/publish",
        headers=owner_headers,
    )
    assert pub_attempt.status_code in (400, 422)
    assert "cover image" in pub_attempt.json()["error"]["message"]

    # 4. Upload Cover Image
    fake_image_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 200
    files = {"file": ("cover.jpg", io.BytesIO(fake_image_bytes), "image/jpeg")}
    data = {"caption": "Sajek Clouds", "is_cover": "true"}

    upload_res = await client.post(
        f"/api/v1/owner/packages/{package_id}/images",
        headers=owner_headers,
        files=files,
        data=data,
    )
    assert upload_res.status_code == 200, upload_res.text
    image_data = upload_res.json()
    assert image_data["is_cover"] is True
    assert "url" in image_data
    assert image_data["url"] is not None

    # 5. Now publish package -> Should succeed
    pub_res = await client.post(
        f"/api/v1/owner/packages/{package_id}/publish",
        headers=owner_headers,
    )
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "PUBLISHED"

    # 6. Verify Public API lists published package
    pub_list = await client.get("/api/v1/public/packages")
    assert pub_list.status_code == 200
    slugs = [p["slug"] for p in pub_list.json()]
    assert slug in slugs

    # 7. Create Departure
    dep_date = date.today() + timedelta(days=30)
    ret_date = dep_date + timedelta(days=3)
    deadline = f"{dep_date - timedelta(days=5)}T18:00:00Z"

    dep_payload = {
        "package_id": package_id,
        "departure_date": dep_date.isoformat(),
        "return_date": ret_date.isoformat(),
        "booking_deadline": deadline,
        "capacity": 20,
        "price_override": 7200.00,
    }

    dep_res = await client.post(
        "/api/v1/owner/departures",
        json=dep_payload,
        headers=owner_headers,
    )
    assert dep_res.status_code == 200, dep_res.text
    departure = dep_res.json()
    dep_id = departure["id"]
    assert departure["capacity"] == 20
    assert departure["available_seats"] == 20
    assert departure["seats_booked"] == 0

    # 8. Check Public Departures
    public_deps = await client.get(f"/api/v1/public/packages/{slug}/departures")
    assert public_deps.status_code == 200
    assert len(public_deps.json()) >= 1
    assert public_deps.json()[0]["id"] == dep_id

    # 9. Test Authorization: Customer cannot create departures
    cust_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"customer_dep_{uuid.uuid4().hex[:6]}@example.com",
            "password": "password123",
            "full_name": "Dep Customer",
        },
    )
    cust_token = cust_res.json()["access_token"]
    forbidden_res = await client.post(
        "/api/v1/owner/departures",
        json=dep_payload,
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert forbidden_res.status_code == 403
