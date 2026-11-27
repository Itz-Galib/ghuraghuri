import asyncio
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.security import create_access_token, hash_password
from app.db.session import AsyncSessionLocal
from app.models.agency import Agency
from app.models.booking import Booking
from app.models.user import User, UserRole


async def _create_package_and_departure(
    client: AsyncClient,
    owner_headers: dict[str, str],
    *,
    capacity: int = 10,
    advance_amount: float = 2000.0,
) -> tuple[str, str]:
    slug = f"booking-test-{uuid.uuid4().hex[:8]}"
    package_res = await client.post(
        "/api/v1/owner/packages",
        headers=owner_headers,
        json={
            "title": "Booking Test Package",
            "slug": slug,
            "destination": "Cox's Bazar",
            "description": "Test package for the booking pipeline.",
            "base_price": 7500.00,
            "discount": 500.00,
            "advance_amount": advance_amount,
            "currency": "BDT",
            "itinerary_days": [
                {
                    "day_number": 1,
                    "title": "Arrival",
                    "description": "Arrive and check in.",
                }
            ],
        },
    )
    assert package_res.status_code in (200, 201), package_res.text
    package_id = package_res.json()["id"]

    departure_date = date.today() + timedelta(days=40)
    departure_res = await client.post(
        "/api/v1/owner/departures",
        headers=owner_headers,
        json={
            "package_id": package_id,
            "departure_date": departure_date.isoformat(),
            "return_date": (departure_date + timedelta(days=3)).isoformat(),
            "booking_deadline": (
                datetime.now(UTC) + timedelta(days=20)
            ).isoformat(),
            "capacity": capacity,
        },
    )
    assert departure_res.status_code in (200, 201), departure_res.text
    return package_id, departure_res.json()["id"]


async def _create_customer_token(label: str) -> str:
    async with AsyncSessionLocal() as session:
        agency = (
            await session.execute(select(Agency).order_by(Agency.created_at.asc()).limit(1))
        ).scalar_one()
        user = User(
            agency_id=agency.id,
            email=f"race_{label}_{uuid.uuid4().hex[:8]}@example.com",
            full_name=f"Race Customer {label}",
            phone_normalized=f"+88017{uuid.uuid4().int % 10**8:08d}",
            password_hash=hash_password("RaceCustomerPass123!"),
            role=UserRole.CUSTOMER,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return create_access_token(str(user.id), user.role.value)


@pytest.mark.asyncio
async def test_booking_payment_lifecycle(
    client: AsyncClient,
    owner_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    _, departure_id = await _create_package_and_departure(
        client, owner_headers, capacity=5, advance_amount=2000
    )

    # Customer books two seats
    booking_res = await client.post(
        "/api/v1/customer/bookings",
        headers=customer_headers,
        json={"departure_id": departure_id, "travellers": 2, "notes": "Window seats please"},
    )
    assert booking_res.status_code == 201, booking_res.text
    booking = booking_res.json()
    booking_id = booking["id"]
    assert booking["status"] == "PENDING_PAYMENT"
    assert booking["booking_number"].startswith("GG-")
    assert float(booking["total_amount"]) == 14000.0
    assert float(booking["amount_paid"]) == 0.0

    # Seats are held
    owner_dep = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": booking["package_id"]},
    )
    assert owner_dep.status_code == 200
    seat_row = next(d for d in owner_dep.json() if d["id"] == departure_id)
    assert seat_row["available_seats"] == 3

    # Idempotent repeat does not reserve a second time
    idem_headers = {**customer_headers, "Idempotency-Key": f"idem-{uuid.uuid4().hex[:10]}"}
    first = await client.post(
        "/api/v1/customer/bookings",
        headers=idem_headers,
        json={"departure_id": departure_id, "travellers": 1},
    )
    assert first.status_code == 201
    second = await client.post(
        "/api/v1/customer/bookings",
        headers=idem_headers,
        json={"departure_id": departure_id, "travellers": 1},
    )
    assert second.status_code == 201
    assert second.json()["booking_number"] == first.json()["booking_number"]
    seats_after = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": booking["package_id"]},
    )
    available = next(d for d in seats_after.json() if d["id"] == departure_id)["available_seats"]
    assert available == 2

    # Submitting a payment does NOT mark the booking paid or confirmed
    reference = f"BK{uuid.uuid4().hex[:10].upper()}"
    payment_res = await client.post(
        f"/api/v1/customer/bookings/{booking_id}/payments",
        headers=customer_headers,
        json={
            "method": "BKASH",
            "amount": 4000,
            "transaction_reference": reference,
            "sender_number": "01711111111",
        },
    )
    assert payment_res.status_code == 201, payment_res.text
    payment = payment_res.json()
    assert payment["status"] == "SUBMITTED"

    still_pending = await client.get(
        f"/api/v1/customer/bookings/{booking_id}", headers=customer_headers
    )
    assert still_pending.json()["status"] == "PENDING_PAYMENT"
    assert float(still_pending.json()["amount_paid"]) == 0.0

    # Duplicate transaction reference is rejected
    duplicate = await client.post(
        f"/api/v1/customer/bookings/{booking_id}/payments",
        headers=customer_headers,
        json={"method": "BKASH", "amount": 100, "transaction_reference": reference},
    )
    assert duplicate.status_code == 409

    # Owner verifies the payment -> booking becomes CONFIRMED
    verify_res = await client.post(
        f"/api/v1/owner/payments/{payment['id']}/verify", headers=owner_headers
    )
    assert verify_res.status_code == 200, verify_res.text
    assert verify_res.json()["status"] == "VERIFIED"

    confirmed = await client.get(
        f"/api/v1/customer/bookings/{booking_id}", headers=customer_headers
    )
    assert confirmed.json()["status"] == "CONFIRMED"
    assert float(confirmed.json()["amount_paid"]) == 4000.0
    assert float(confirmed.json()["balance_due"]) == 10000.0
    events = [e["event_type"] for e in confirmed.json()["events"]]
    assert "CREATED" in events
    assert "PAYMENT_SUBMITTED" in events
    assert "PAYMENT_VERIFIED" in events

    # Owner can reject a bad submission; verified balance is unaffected
    bad_ref = f"NG{uuid.uuid4().hex[:10].upper()}"
    bad_payment = await client.post(
        f"/api/v1/customer/bookings/{booking_id}/payments",
        headers=customer_headers,
        json={"method": "NAGAD", "amount": 500, "transaction_reference": bad_ref},
    )
    assert bad_payment.status_code == 201
    reject_res = await client.post(
        f"/api/v1/owner/payments/{bad_payment.json()['id']}/reject",
        headers=owner_headers,
        json={"reason": "Reference not found in statement"},
    )
    assert reject_res.status_code == 200
    assert reject_res.json()["status"] == "REJECTED"

    after_reject = await client.get(
        f"/api/v1/customer/bookings/{booking_id}", headers=customer_headers
    )
    assert float(after_reject.json()["amount_paid"]) == 4000.0

    # Dashboard and reports expose real numbers
    overview = await client.get("/api/v1/owner/dashboard/overview", headers=owner_headers)
    assert overview.status_code == 200
    assert float(overview.json()["revenue_received"]) >= 4000.0

    reports = await client.get("/api/v1/owner/reports", headers=owner_headers)
    assert reports.status_code == 200
    assert float(reports.json()["revenue_received"]) >= 4000.0
    assert "bookings_by_status" in reports.json()


@pytest.mark.asyncio
async def test_duplicate_quotation_conversion_blocked(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    package_id, departure_id = await _create_package_and_departure(
        client, owner_headers, capacity=5, advance_amount=1000
    )

    enquiry_res = await client.post(
        "/api/v1/owner/enquiries",
        headers=owner_headers,
        json={
            "customer_name": "Quotation Convert Customer",
            "phone": f"0171{uuid.uuid4().int % 10**7:07d}",
            "travellers": 2,
            "package_id": package_id,
            "source": "PHONE",
        },
    )
    assert enquiry_res.status_code == 201, enquiry_res.text
    enquiry_id = enquiry_res.json()["id"]

    quotation_res = await client.post(
        "/api/v1/owner/quotations",
        headers=owner_headers,
        json={
            "enquiry_id": enquiry_id,
            "package_id": package_id,
            "departure_id": departure_id,
            "travellers": 2,
            "price_per_traveller": 7000,
            "discount": 500,
            "advance_required": 3000,
            "valid_until": (datetime.now(UTC) + timedelta(days=7)).isoformat(),
        },
    )
    assert quotation_res.status_code == 201, quotation_res.text
    quotation_id = quotation_res.json()["id"]

    first = await client.post(
        "/api/v1/owner/bookings",
        headers=owner_headers,
        json={"quotation_id": quotation_id},
    )
    assert first.status_code == 201, first.text
    assert float(first.json()["total_amount"]) == 13500.0

    duplicate = await client.post(
        "/api/v1/owner/bookings",
        headers=owner_headers,
        json={"quotation_id": quotation_id},
    )
    assert duplicate.status_code == 409

    # The linked enquiry is now CONVERTED
    enquiry_after = await client.get(
        f"/api/v1/owner/enquiries/{enquiry_id}", headers=owner_headers
    )
    assert enquiry_after.json()["status"] == "CONVERTED"

    quotation_after = await client.get(
        f"/api/v1/owner/quotations/{quotation_id}", headers=owner_headers
    )
    assert quotation_after.json()["status"] == "ACCEPTED"


@pytest.mark.asyncio
async def test_concurrent_bookings_never_oversell(
    client: AsyncClient, owner_headers: dict[str, str]
) -> None:
    capacity = 3
    _, departure_id = await _create_package_and_departure(
        client, owner_headers, capacity=capacity
    )

    tokens = await asyncio.gather(*[_create_customer_token(str(i)) for i in range(8)])

    async def attempt(index: int):
        return await client.post(
            "/api/v1/customer/bookings",
            headers={"Authorization": f"Bearer {tokens[index]}"},
            json={"departure_id": departure_id, "travellers": 1},
        )

    results = await asyncio.gather(*(attempt(i) for i in range(len(tokens))))
    success = [r for r in results if r.status_code == 201]
    conflicts = [r for r in results if r.status_code == 409]
    assert len(success) == capacity
    assert len(conflicts) == len(tokens) - capacity

    owner_dep = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": success[0].json()["package_id"]},
    )
    row = next(d for d in owner_dep.json() if d["id"] == departure_id)
    assert row["seats_booked"] == capacity
    assert row["available_seats"] == 0


@pytest.mark.asyncio
async def test_cancel_releases_seats_exactly_once(
    client: AsyncClient,
    owner_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    _, departure_id = await _create_package_and_departure(
        client, owner_headers, capacity=2
    )
    booking_res = await client.post(
        "/api/v1/customer/bookings",
        headers=customer_headers,
        json={"departure_id": departure_id, "travellers": 2},
    )
    assert booking_res.status_code == 201
    booking_id = booking_res.json()["id"]
    package_id = booking_res.json()["package_id"]

    dep = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": package_id},
    )
    assert next(d for d in dep.json() if d["id"] == departure_id)["available_seats"] == 0

    cancel = await client.post(
        f"/api/v1/customer/bookings/{booking_id}/cancel",
        headers=customer_headers,
        json={"reason": "Change of plans"},
    )
    assert cancel.status_code == 200, cancel.text
    assert cancel.json()["status"] == "CANCELLED"
    assert cancel.json()["seats_released"] is True

    second_cancel = await client.post(
        f"/api/v1/customer/bookings/{booking_id}/cancel",
        headers=customer_headers,
        json={"reason": "Again"},
    )
    assert second_cancel.status_code == 409

    dep_after = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": package_id},
    )
    assert next(d for d in dep_after.json() if d["id"] == departure_id)["available_seats"] == 2


@pytest.mark.asyncio
async def test_expired_hold_releases_seats_exactly_once(
    client: AsyncClient,
    owner_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    _, departure_id = await _create_package_and_departure(
        client, owner_headers, capacity=2
    )
    booking_res = await client.post(
        "/api/v1/customer/bookings",
        headers=customer_headers,
        json={"departure_id": departure_id, "travellers": 1},
    )
    assert booking_res.status_code == 201
    booking_id = booking_res.json()["id"]
    package_id = booking_res.json()["package_id"]

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Booking)
            .where(Booking.id == uuid.UUID(booking_id))
            .values(hold_expires_at=datetime.now(UTC) - timedelta(hours=1))
        )
        await session.commit()

    expired = await client.post("/api/v1/owner/bookings/expire-holds", headers=owner_headers)
    assert expired.status_code == 200
    assert expired.json()["expired"] >= 1

    booking_after = await client.get(
        f"/api/v1/owner/bookings/{booking_id}", headers=owner_headers
    )
    assert booking_after.status_code == 200
    assert booking_after.json()["status"] == "EXPIRED"
    assert booking_after.json()["seats_released"] is True

    dep_after = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": package_id},
    )
    assert next(d for d in dep_after.json() if d["id"] == departure_id)["available_seats"] == 2

    # Running the sweep again must not release seats a second time.
    await client.post("/api/v1/owner/bookings/expire-holds", headers=owner_headers)
    dep_again = await client.get(
        "/api/v1/owner/departures",
        headers=owner_headers,
        params={"package_id": package_id},
    )
    assert next(d for d in dep_again.json() if d["id"] == departure_id)["available_seats"] == 2


@pytest.mark.asyncio
async def test_owner_endpoints_are_protected(
    client: AsyncClient, customer_headers: dict[str, str]
) -> None:
    protected = [
        "/api/v1/owner/bookings",
        "/api/v1/owner/payments",
        "/api/v1/owner/dashboard/overview",
        "/api/v1/owner/reports",
    ]
    for path in protected:
        anonymous = await client.get(path)
        assert anonymous.status_code == 401, path
        forbidden = await client.get(path, headers=customer_headers)
        assert forbidden.status_code == 403, path
