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
        "category": "HILLS",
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
    public_page = pub_list.json()
    slugs = [p["slug"] for p in public_page["items"]]
    assert slug in slugs
    assert public_page["total"] >= 1
    assert public_page["limit"] == 20
    assert public_page["offset"] == 0
    listed = next(item for item in public_page["items"] if item["slug"] == slug)
    assert listed["category"] == "HILLS"
    assert listed["is_new"] is True
    assert listed["published_at"] is not None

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


@pytest.mark.asyncio
async def test_public_package_filters_sort_and_pagination(client: AsyncClient) -> None:
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": settings.OWNER_EMAIL, "password": settings.OWNER_PASSWORD},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
    prefix = uuid.uuid4().hex[:6]

    async def create_published(
        *,
        suffix: str,
        destination: str,
        category: str,
        base_price: float,
        itinerary_days: int,
        departure_offset: int,
    ) -> dict[str, object]:
        slug = f"{prefix}-{suffix}"
        days = [
            {
                "day_number": idx + 1,
                "title": f"Day {idx + 1}",
                "description": f"Explore {destination} on day {idx + 1}",
            }
            for idx in range(itinerary_days)
        ]
        created_res = await client.post(
            "/api/v1/owner/packages",
            json={
                "title": f"Test Tour {suffix}",
                "slug": slug,
                "destination": destination,
                "category": category,
                "base_price": base_price,
                "discount": 0,
                "itinerary_days": days,
            },
            headers=headers,
        )
        assert created_res.status_code == 200, created_res.text
        package = created_res.json()
        fake_image_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 200
        upload_res = await client.post(
            f"/api/v1/owner/packages/{package['id']}/images",
            files={"file": ("cover.jpg", io.BytesIO(fake_image_bytes), "image/jpeg")},
            data={"is_cover": "true"},
            headers=headers,
        )
        assert upload_res.status_code == 200, upload_res.text
        publish_res = await client.post(
            f"/api/v1/owner/packages/{package['id']}/publish",
            headers=headers,
        )
        assert publish_res.status_code == 200, publish_res.text
        departure_date = date.today() + timedelta(days=departure_offset)
        departure_res = await client.post(
            "/api/v1/owner/departures",
            json={
                "package_id": package["id"],
                "departure_date": departure_date.isoformat(),
                "return_date": (departure_date + timedelta(days=2)).isoformat(),
                "booking_deadline": f"{departure_date.isoformat()}T09:00:00Z",
                "capacity": 10,
            },
            headers=headers,
        )
        assert departure_res.status_code == 200, departure_res.text
        return package

    cheapest = await create_published(
        suffix="cheap",
        destination="Cox's Bazar",
        category="BEACH",
        base_price=5000,
        itinerary_days=2,
        departure_offset=40,
    )
    priciest = await create_published(
        suffix="premium",
        destination="Sajek",
        category="HILLS",
        base_price=15000,
        itinerary_days=5,
        departure_offset=10,
    )
    soonest = await create_published(
        suffix="soon",
        destination="Cox's Bazar",
        category="BEACH",
        base_price=9000,
        itinerary_days=3,
        departure_offset=5,
    )

    async def get_page(params: dict[str, str | int]) -> dict[str, object]:
        res = await client.get("/api/v1/public/packages", params=params)
        assert res.status_code == 200, res.text
        return res.json()

    filtered = await get_page({"destination": "cox", "category": "BEACH"})
    filtered_items = filtered["items"]
    assert isinstance(filtered_items, list)
    filtered_ids = [item["id"] for item in filtered_items]
    assert cheapest["id"] in filtered_ids
    assert soonest["id"] in filtered_ids
    assert priciest["id"] not in filtered_ids

    duration = await get_page({"min_duration_days": 3, "max_duration_days": 5})
    duration_items = duration["items"]
    assert isinstance(duration_items, list)
    duration_ids = [item["id"] for item in duration_items]
    assert priciest["id"] in duration_ids
    assert soonest["id"] in duration_ids
    assert cheapest["id"] not in duration_ids

    price = await get_page({"min_price": 8000, "max_price": 10000})
    price_items = price["items"]
    assert isinstance(price_items, list)
    price_ids = [item["id"] for item in price_items]
    assert soonest["id"] in price_ids
    assert cheapest["id"] not in price_ids
    assert priciest["id"] not in price_ids

    low_high = await get_page({"sort": "price_low_high", "limit": 100})
    low_high_items = low_high["items"]
    assert isinstance(low_high_items, list)
    low_high_ids = [item["id"] for item in low_high_items]
    assert low_high_ids.index(cheapest["id"]) < low_high_ids.index(soonest["id"])
    assert low_high_ids.index(soonest["id"]) < low_high_ids.index(priciest["id"])

    high_low = await get_page({"sort": "price_high_low", "limit": 100})
    high_low_items = high_low["items"]
    assert isinstance(high_low_items, list)
    high_low_ids = [item["id"] for item in high_low_items]
    assert high_low_ids.index(priciest["id"]) < high_low_ids.index(soonest["id"])

    soonest_first = await get_page({"sort": "departing_soonest", "limit": 100})
    soonest_items = soonest_first["items"]
    assert isinstance(soonest_items, list)
    soonest_ids = [item["id"] for item in soonest_items]
    assert soonest_ids.index(soonest["id"]) < soonest_ids.index(priciest["id"])

    newest = await get_page({"sort": "newest", "limit": 100})
    oldest = await get_page({"sort": "oldest", "limit": 100})
    newest_items = newest["items"]
    oldest_items = oldest["items"]
    assert isinstance(newest_items, list)
    assert isinstance(oldest_items, list)
    newest_ids = [item["id"] for item in newest_items]
    oldest_ids = [item["id"] for item in oldest_items]
    assert newest_ids.index(soonest["id"]) < newest_ids.index(priciest["id"])
    assert newest_ids.index(priciest["id"]) < newest_ids.index(cheapest["id"])
    assert oldest_ids.index(cheapest["id"]) < oldest_ids.index(priciest["id"])
    assert oldest_ids.index(priciest["id"]) < oldest_ids.index(soonest["id"])

    page_one = await get_page({"sort": "newest", "limit": 1})
    page_one_items = page_one["items"]
    page_two = await get_page({"sort": "newest", "limit": 1, "offset": 1})
    page_two_items = page_two["items"]
    assert isinstance(page_one_items, list)
    assert isinstance(page_two_items, list)
    assert page_one["total"] >= 3
    assert len(page_one_items) == 1
    assert page_two_items[0]["id"] != page_one_items[0]["id"]

    bad_price = await client.get(
        "/api/v1/public/packages", params={"min_price": 9000, "max_price": 1000}
    )
    assert bad_price.status_code == 422
    bad_duration = await client.get(
        "/api/v1/public/packages", params={"min_duration_days": 10, "max_duration_days": 2}
    )
    assert bad_duration.status_code == 422
