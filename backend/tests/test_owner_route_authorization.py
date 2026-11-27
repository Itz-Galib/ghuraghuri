import uuid
from typing import Any

import pytest
from httpx import AsyncClient

# Owner routers all declare `Depends(require_owner)` at router level. This matrix
# exercises every registered owner operation with no token and with a customer
# token, so both 401 and 403 are enforced before any service logic can run.
DUMMY_ID = str(uuid.uuid4())
FUTURE_ISO = "2030-01-01T00:00:00Z"

ENDPOINTS: list[tuple[str, str, dict[str, Any]]] = [
    # Enquiries
    ("GET", "/api/v1/owner/enquiries", {}),
    ("POST", "/api/v1/owner/enquiries", {
        "json": {"customer_name": "Auth Test", "phone": "+8801711000001", "source": "PHONE"}
    }),
    ("GET", f"/api/v1/owner/enquiries/{DUMMY_ID}", {}),
    ("PATCH", f"/api/v1/owner/enquiries/{DUMMY_ID}/status", {"json": {"status": "CONTACTED"}}),
    ("PATCH", f"/api/v1/owner/enquiries/{DUMMY_ID}/follow-up", {
        "json": {"follow_up_date": FUTURE_ISO}
    }),
    ("POST", f"/api/v1/owner/enquiries/{DUMMY_ID}/notes", {"json": {"note_text": "auth test"}}),
    ("POST", f"/api/v1/owner/enquiries/{DUMMY_ID}/confirm-customer", {
        "params": {"confirm": "true"}
    }),
    # Customers
    ("POST", "/api/v1/owner/customers", {
        "json": {"full_name": "Auth Test", "phone_normalized": "+8801711000002"}
    }),
    ("GET", "/api/v1/owner/customers", {}),
    ("GET", f"/api/v1/owner/customers/{DUMMY_ID}", {}),
    # Quotations
    ("POST", "/api/v1/owner/quotations", {
        "json": {
            "enquiry_id": DUMMY_ID,
            "package_id": DUMMY_ID,
            "travellers": 1,
            "price_per_traveller": "100.00",
            "advance_required": "50.00",
            "valid_until": FUTURE_ISO,
        }
    }),
    ("GET", "/api/v1/owner/quotations", {}),
    ("GET", f"/api/v1/owner/quotations/{DUMMY_ID}", {}),
    ("PUT", f"/api/v1/owner/quotations/{DUMMY_ID}", {"json": {"travellers": 2}}),
    ("POST", f"/api/v1/owner/quotations/{DUMMY_ID}/send", {}),
    ("POST", f"/api/v1/owner/quotations/{DUMMY_ID}/accept", {}),
    ("GET", f"/api/v1/owner/quotations/{DUMMY_ID}/printable", {}),
    # Reports
    ("GET", "/api/v1/owner/dashboard/overview", {}),
    ("GET", "/api/v1/owner/reports", {}),
    # Packages
    ("GET", "/api/v1/owner/packages", {}),
    ("POST", "/api/v1/owner/packages", {
        "json": {
            "title": "Auth Test",
            "slug": "auth-test",
            "destination": "Dhaka",
            "base_price": "100.00",
        }
    }),
    ("GET", f"/api/v1/owner/packages/{DUMMY_ID}", {}),
    ("PUT", f"/api/v1/owner/packages/{DUMMY_ID}", {"json": {"title": "Auth Test 2"}}),
    ("POST", f"/api/v1/owner/packages/{DUMMY_ID}/publish", {}),
    ("POST", f"/api/v1/owner/packages/{DUMMY_ID}/archive", {}),
    ("POST", f"/api/v1/owner/packages/{DUMMY_ID}/images", {
        "files": {"file": ("auth.png", b"not-an-image", "image/png")}
    }),
    ("DELETE", f"/api/v1/owner/packages/{DUMMY_ID}/images/{DUMMY_ID}", {}),
    # Departures
    ("GET", "/api/v1/owner/departures", {}),
    ("POST", "/api/v1/owner/departures", {
        "json": {
            "package_id": DUMMY_ID,
            "departure_date": "2030-01-02",
            "return_date": "2030-01-06",
            "booking_deadline": FUTURE_ISO,
            "capacity": 2,
        }
    }),
    ("GET", f"/api/v1/owner/departures/{DUMMY_ID}", {}),
    ("PUT", f"/api/v1/owner/departures/{DUMMY_ID}", {"json": {"capacity": 3}}),
    ("POST", f"/api/v1/owner/departures/{DUMMY_ID}/status", {"json": {"status": "CLOSED"}}),
    # Bookings
    ("GET", "/api/v1/owner/bookings", {}),
    ("POST", "/api/v1/owner/bookings", {
        "json": {"customer_name": "Auth Test", "travellers": 1, "departure_id": DUMMY_ID}
    }),
    ("POST", "/api/v1/owner/bookings/expire-holds", {}),
    ("GET", f"/api/v1/owner/bookings/{DUMMY_ID}", {}),
    ("POST", f"/api/v1/owner/bookings/{DUMMY_ID}/cancel", {"json": {"reason": "auth test"}}),
    ("POST", f"/api/v1/owner/bookings/{DUMMY_ID}/payments", {
        "json": {"method": "CASH", "amount": "1.00"}
    }),
    # Payments
    ("GET", "/api/v1/owner/payments", {}),
    ("POST", f"/api/v1/owner/payments/{DUMMY_ID}/verify", {}),
    ("POST", f"/api/v1/owner/payments/{DUMMY_ID}/reject", {"json": {"reason": "auth test"}}),
    # Agency settings
    ("GET", "/api/v1/owner/settings", {}),
    ("PUT", "/api/v1/owner/settings", {"json": {"agency_name": "Auth Test Agency"}}),
]


@pytest.mark.asyncio
async def test_every_owner_endpoint_rejects_anonymous_and_customer_tokens(
    client: AsyncClient,
    customer_headers: dict[str, str],
) -> None:
    for method, path, kwargs in ENDPOINTS:
        label = f"{method} {path}"

        anonymous = await client.request(method, path, **kwargs)
        assert anonymous.status_code == 401, f"{label} anonymous: {anonymous.text}"
        assert anonymous.json()["error"]["code"] == "UNAUTHORIZED", label

        customer = await client.request(method, path, headers=customer_headers, **kwargs)
        assert customer.status_code == 403, f"{label} customer: {customer.text}"
        assert customer.json()["error"]["code"] == "FORBIDDEN", label
