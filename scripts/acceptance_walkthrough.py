#!/usr/bin/env python3
"""Run the AGENTS.md section 11 end-to-end acceptance walkthrough over HTTP.

Required environment variables:
  API_BASE_URL   Backend base URL (exported from the environment)
  OWNER_EMAIL    Seeded owner email
  OWNER_PASSWORD Seeded owner password

Run with the backend virtual environment so httpx is available.
No credential or endpoint is hardcoded in this script.
"""

import asyncio
import base64
import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlparse

import httpx

CHECKS = 0


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_config() -> tuple[str, str, str]:
    base_url = required_env("API_BASE_URL").rstrip("/")
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("API_BASE_URL must be an http(s) URL")
    return base_url, required_env("OWNER_EMAIL"), required_env("OWNER_PASSWORD")


def dec(value):
    return Decimal(str(value))


def check(label, condition, detail=""):
    global CHECKS
    CHECKS += 1
    suffix = f" :: {detail}" if detail else ""
    print(f"[{'PASS' if condition else 'FAIL'}] {label}{suffix}")
    if not condition:
        raise AssertionError(label)


def bd_phone(prefix="17"):
    digits = "".join(str(int(ch, 16) % 10) for ch in uuid.uuid4().hex[:9])
    return f"+880{prefix}{digits}"


async def call(client, method, path, token=None, expected=(200,), **kwargs):
    headers = dict(kwargs.pop("headers", {}) or {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = await client.request(method, path, headers=headers, **kwargs)
    if response.status_code not in expected:
        raise AssertionError(
            f"{method} {path}: expected {expected}, got {response.status_code}: {response.text}"
        )
    return response


async def main() -> int:
    base_url, owner_email, owner_password = load_config()
    customer_password = f"Acc-{secrets.token_urlsafe(18)}!"
    stamp = uuid.uuid4().hex[:8]
    now = datetime.now(UTC)
    today = now.date().isoformat()
    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l9sAAAAASUVORK5CYII="
    )

    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        login = await call(
            client,
            "POST",
            "/api/v1/auth/login",
            json={"email": owner_email, "password": owner_password},
        )
        owner_token = login.json()["access_token"]
        check("Owner login", bool(owner_token), "owner credentials accepted")

        overview_before = (await call(client, "GET", "/api/v1/owner/dashboard/overview", owner_token)).json()
        reports_before = (
            await call(client, "GET", f"/api/v1/owner/reports?date_from={today}", owner_token)
        ).json()

        package_payload = {
            "title": f"Acceptance Sundarbans {stamp}",
            "slug": f"acceptance-sundarbans-{stamp}",
            "destination": "Sundarbans",
            "description": "End-to-end verification tour.",
            "base_price": "12000.00",
            "discount": "1000.00",
            "advance_amount": "6000.00",
            "booking_policy": "Advance confirms the reservation.",
            "cancellation_policy": "Cancel before departure for a refund review.",
            "itinerary_days": [
                {
                    "day_number": 1,
                    "title": "Arrival and briefing",
                    "description": "Board the launch and receive the safety briefing.",
                    "accommodation": "On board",
                    "meals": "Lunch",
                    "sort_order": 0,
                },
                {
                    "day_number": 2,
                    "title": "Forest cruise",
                    "description": "Guided cruise through the mangrove channels.",
                    "sort_order": 1,
                },
            ],
            "inclusions": [{"item": "Experienced guide", "sort_order": 0}],
            "exclusions": [{"item": "Personal expenses", "sort_order": 0}],
        }
        package_res = await call(
            client,
            "POST",
            "/api/v1/owner/packages",
            owner_token,
            expected=(200, 201),
            json=package_payload,
        )
        package = package_res.json()
        package_id = package["id"]
        slug = package["slug"]
        check("Package created as DRAFT", package["status"] == "DRAFT", package_id)

        image_res = await call(
            client,
            "POST",
            f"/api/v1/owner/packages/{package_id}/images",
            owner_token,
            files={"file": ("cover.png", png, "image/png")},
            data={"caption": "Acceptance cover", "is_cover": "true"},
        )
        image = image_res.json()
        check("Cover image stored", bool(image["storage_key"]) and bool(image["url"]), "presigned GET URL generated")

        publish_res = await call(
            client, "POST", f"/api/v1/owner/packages/{package_id}/publish", owner_token
        )
        check("Package published", publish_res.json()["status"] == "PUBLISHED", slug)

        public_list = (
            await call(
                client,
                "GET",
                "/api/v1/public/packages",
                params={"search": package_payload["title"]},
            )
        ).json()
        public_items = public_list["items"]
        check(
            "Public catalogue lists package",
            any(item["id"] == package_id for item in public_items),
            f"{len(public_items)} of {public_list['total']} result(s); "
            f"sort=newest, limit={public_list['limit']}, offset={public_list['offset']}",
        )
        public_detail = (await call(client, "GET", f"/api/v1/public/packages/{slug}")).json()
        check(
            "Public detail exposes server-calculated price",
            dec(public_detail["final_price"]) == dec("11000.00")
            and len(public_detail["itinerary_days"]) == 2
            and len(public_detail["inclusions"]) == 1,
            str(public_detail["final_price"]),
        )

        departure_payload = {
            "package_id": package_id,
            "departure_date": (now.date() + timedelta(days=60)).isoformat(),
            "return_date": (now.date() + timedelta(days=64)).isoformat(),
            "booking_deadline": (now + timedelta(days=30)).isoformat(),
            "capacity": 20,
        }
        departure = (
            await call(
                client,
                "POST",
                "/api/v1/owner/departures",
                owner_token,
                json=departure_payload,
            )
        ).json()
        departure_id = departure["id"]
        check("Departure created with capacity 20", departure["available_seats"] == 20, departure_id)

        customer_phone = bd_phone("17")
        customer_email = f"acceptance_{stamp}@example.com"
        register = await call(
            client,
            "POST",
            "/api/v1/auth/register",
            json={
                "full_name": "Acceptance Customer",
                "email": customer_email,
                "phone": customer_phone,
                "password": customer_password,
            },
        )
        customer_token = register.json()["access_token"]
        check("Customer account registered", bool(customer_token), customer_email)

        enquiry = (
            await call(
                client,
                "POST",
                "/api/v1/public/enquiries",
                json={
                    "customer_name": "Acceptance Customer",
                    "phone": customer_phone,
                    "email": customer_email,
                    "package_id": package_id,
                    "departure_id": departure_id,
                    "travellers": 2,
                    "notes": "Website enquiry for acceptance walkthrough.",
                },
                expected=(201,),
            )
        ).json()
        enquiry_id = enquiry["id"]
        check(
            "Website enquiry created",
            enquiry["source"] == "WEBSITE" and enquiry["status"] == "NEW",
            enquiry_id,
        )

        owner_enquiry = (
            await call(client, "GET", f"/api/v1/owner/enquiries/{enquiry_id}", owner_token)
        ).json()
        check(
            "Owner sees website enquiry",
            owner_enquiry["customer_name"] == "Acceptance Customer",
            owner_enquiry["status"],
        )

        quote_payload = {
            "enquiry_id": enquiry_id,
            "package_id": package_id,
            "departure_id": departure_id,
            "travellers": 2,
            "price_per_traveller": "11000.00",
            "discount": "1000.00",
            "advance_required": "6000.00",
            "valid_until": (now + timedelta(days=7)).isoformat(),
            "notes_terms": "Acceptance quotation.",
        }
        quote = (
            await call(
                client,
                "POST",
                "/api/v1/owner/quotations",
                owner_token,
                json=quote_payload,
                expected=(201,),
            )
        ).json()
        quote_id = quote["id"]
        check(
            "Quotation total server-calculated",
            dec(quote["total"]) == dec("21000.00"),
            quote["quotation_number"],
        )

        sent = (
            await call(
                client, "POST", f"/api/v1/owner/quotations/{quote_id}/send", owner_token
            )
        ).json()
        accepted = (
            await call(
                client, "POST", f"/api/v1/owner/quotations/{quote_id}/accept", owner_token
            )
        ).json()
        check(
            "Quotation sent and owner-approved",
            sent["status"] == "SENT" and accepted["status"] == "ACCEPTED",
            accepted["status"],
        )

        printable = await call(
            client, "GET", f"/api/v1/owner/quotations/{quote_id}/printable", owner_token
        )
        check(
            "Printable quotation renders",
            package_payload["title"] in printable.text,
            f"{len(printable.text)} bytes",
        )

        booking = (
            await call(
                client,
                "POST",
                "/api/v1/owner/bookings",
                owner_token,
                json={"quotation_id": quote_id, "source": "WEBSITE"},
                expected=(201,),
            )
        ).json()
        booking_id = booking["id"]
        check(
            "Quotation converted by shared BookingService",
            booking["status"] == "PENDING_PAYMENT"
            and booking["travellers"] == 2
            and dec(booking["total_amount"]) == dec("21000.00")
            and dec(booking["advance_required"]) == dec("6000.00"),
            booking["booking_number"],
        )
        check("Price snapshot stored", dec(booking["price_per_traveller"]) == dec("11000.00"))

        after_booking_departures = (
            await call(client, "GET", f"/api/v1/public/packages/{slug}/departures")
        ).json()
        booked_departure = next(
            item for item in after_booking_departures if item["id"] == departure_id
        )
        check(
            "Seats atomically reserved",
            booked_departure["seats_booked"] == 2
            and booked_departure["available_seats"] == 18,
            f"{booked_departure['seats_booked']}/20",
        )

        duplicate = await call(
            client,
            "POST",
            "/api/v1/owner/bookings",
            owner_token,
            json={"quotation_id": quote_id},
            expected=(409,),
        )
        check(
            "Duplicate conversion blocked",
            duplicate.json()["error"]["code"] == "CONFLICT",
            duplicate.json()["error"]["message"],
        )

        converted_enquiry = (
            await call(client, "GET", f"/api/v1/owner/enquiries/{enquiry_id}", owner_token)
        ).json()
        check(
            "Enquiry marked CONVERTED",
            converted_enquiry["status"] == "CONVERTED",
            converted_enquiry["status"],
        )

        customer_booking = (
            await call(
                client, "GET", f"/api/v1/customer/bookings/{booking_id}", customer_token
            )
        ).json()
        check(
            "Customer sees pending booking",
            customer_booking["booking_number"] == booking["booking_number"],
            customer_booking["status"],
        )

        payment = (
            await call(
                client,
                "POST",
                f"/api/v1/customer/bookings/{booking_id}/payments",
                customer_token,
                json={
                    "method": "BKASH",
                    "amount": "6000.00",
                    "transaction_reference": f"ACC{stamp}",
                    "sender_number": customer_phone,
                },
                expected=(201,),
            )
        ).json()
        payment_id = payment["id"]
        check(
            "Customer payment is SUBMITTED only",
            payment["status"] == "SUBMITTED",
            payment["status"],
        )

        before_verify = (
            await call(
                client, "GET", f"/api/v1/customer/bookings/{booking_id}", customer_token
            )
        ).json()
        check(
            "Unverified payment does not confirm booking",
            before_verify["status"] == "PENDING_PAYMENT"
            and dec(before_verify["amount_paid"]) == dec("0.00"),
            before_verify["status"],
        )

        verified = (
            await call(
                client, "POST", f"/api/v1/owner/payments/{payment_id}/verify", owner_token
            )
        ).json()
        check("Owner verifies payment", verified["status"] == "VERIFIED", verified["status"])

        confirmed_owner = (
            await call(client, "GET", f"/api/v1/owner/bookings/{booking_id}", owner_token)
        ).json()
        confirmed_customer = (
            await call(
                client, "GET", f"/api/v1/customer/bookings/{booking_id}", customer_token
            )
        ).json()
        check(
            "Booking CONFIRMED after verified advance",
            confirmed_owner["status"] == "CONFIRMED"
            and confirmed_customer["status"] == "CONFIRMED"
            and dec(confirmed_owner["amount_paid"]) == dec("6000.00")
            and dec(confirmed_owner["balance_due"]) == dec("15000.00"),
            confirmed_owner["booking_number"],
        )

        over_departure = (
            await call(
                client,
                "POST",
                "/api/v1/owner/departures",
                owner_token,
                json={
                    "package_id": package_id,
                    "departure_date": (now.date() + timedelta(days=70)).isoformat(),
                    "return_date": (now.date() + timedelta(days=74)).isoformat(),
                    "booking_deadline": (now + timedelta(days=30)).isoformat(),
                    "capacity": 1,
                },
            )
        ).json()
        over_id = over_departure["id"]
        first_over = (
            await call(
                client,
                "POST",
                "/api/v1/customer/bookings",
                customer_token,
                headers={"Idempotency-Key": f"over-{stamp}-1"},
                json={"departure_id": over_id, "travellers": 1},
                expected=(201,),
            )
        ).json()
        check(
            "Capacity-1 departure filled",
            first_over["status"] == "PENDING_PAYMENT",
            first_over["booking_number"],
        )
        # The public list only shows bookable departures, so verify the sold-out
        # departure through the owner's authoritative seat view.
        over_view = (
            await call(client, "GET", f"/api/v1/owner/departures/{over_id}", owner_token)
        ).json()
        check(
            "No seats remain",
            over_view["seats_booked"] == 1 and over_view["available_seats"] == 0,
            f"{over_view['seats_booked']}/1",
        )
        over_attempt = await call(
            client,
            "POST",
            "/api/v1/customer/bookings",
            customer_token,
            headers={"Idempotency-Key": f"over-{stamp}-2"},
            json={"departure_id": over_id, "travellers": 1},
            expected=(409,),
        )
        check(
            "Overbooking rejected atomically",
            over_attempt.json()["error"]["code"] == "CONFLICT",
            over_attempt.json()["error"]["message"],
        )

        manual_phone = bd_phone("19")
        manual_enquiry = (
            await call(
                client,
                "POST",
                "/api/v1/owner/enquiries",
                owner_token,
                json={
                    "customer_name": "Manual Phone Customer",
                    "phone": manual_phone,
                    "source": "PHONE",
                    "travellers": 1,
                    "notes": "Phone enquiry for acceptance walkthrough.",
                },
                expected=(201,),
            )
        ).json()
        manual_enquiry_id = manual_enquiry["id"]
        check(
            "Manual phone enquiry created",
            manual_enquiry["source"] == "PHONE",
            manual_enquiry_id,
        )

        manual_quote = (
            await call(
                client,
                "POST",
                "/api/v1/owner/quotations",
                owner_token,
                json={
                    "enquiry_id": manual_enquiry_id,
                    "package_id": package_id,
                    "departure_id": departure_id,
                    "travellers": 1,
                    "price_per_traveller": "11000.00",
                    "discount": "0.00",
                    "advance_required": "5000.00",
                    "valid_until": (now + timedelta(days=7)).isoformat(),
                },
                expected=(201,),
            )
        ).json()
        manual_quote_id = manual_quote["id"]
        await call(
            client,
            "POST",
            f"/api/v1/owner/quotations/{manual_quote_id}/send",
            owner_token,
        )
        await call(
            client,
            "POST",
            f"/api/v1/owner/quotations/{manual_quote_id}/accept",
            owner_token,
        )
        manual_booking = (
            await call(
                client,
                "POST",
                "/api/v1/owner/bookings",
                owner_token,
                json={"quotation_id": manual_quote_id, "source": "PHONE"},
                expected=(201,),
            )
        ).json()
        manual_booking_id = manual_booking["id"]
        check(
            "Phone enquiry follows same booking flow",
            manual_booking["source"] == "PHONE"
            and manual_booking["status"] == "PENDING_PAYMENT",
            manual_booking["booking_number"],
        )

        manual_payment = (
            await call(
                client,
                "POST",
                f"/api/v1/owner/bookings/{manual_booking_id}/payments",
                owner_token,
                json={
                    "method": "CASH",
                    "amount": "5000.00",
                    "notes": "Cash advance received at desk.",
                },
                expected=(201,),
            )
        ).json()
        check(
            "Manual cash payment recorded VERIFIED",
            manual_payment["status"] == "VERIFIED",
            manual_payment["status"],
        )
        manual_confirmed = (
            await call(
                client, "GET", f"/api/v1/owner/bookings/{manual_booking_id}", owner_token
            )
        ).json()
        check(
            "Phone booking confirmed",
            manual_confirmed["status"] == "CONFIRMED",
            manual_confirmed["booking_number"],
        )

        for protected in (
            "/api/v1/owner/enquiries",
            "/api/v1/owner/customers",
            "/api/v1/owner/quotations",
            "/api/v1/owner/reports",
        ):
            anon = await call(client, "GET", protected, expected=(401,))
            forbidden = await call(client, "GET", protected, customer_token, expected=(403,))
            check(
                f"Owner-only guard {protected}",
                anon.json()["error"]["code"] == "UNAUTHORIZED"
                and forbidden.json()["error"]["code"] == "FORBIDDEN",
            )

        overview_after = (
            await call(client, "GET", "/api/v1/owner/dashboard/overview", owner_token)
        ).json()
        reports_after = (
            await call(client, "GET", f"/api/v1/owner/reports?date_from={today}", owner_token)
        ).json()
        expected_revenue_delta = dec("6000.00") + dec("5000.00")
        expected_outstanding_delta = (
            dec(booking["total_amount"])
            - dec("6000.00")
            + dec(manual_booking["total_amount"])
            - dec("5000.00")
        )
        revenue_delta_overview = dec(overview_after["revenue_received"]) - dec(
            overview_before["revenue_received"]
        )
        revenue_delta_reports = dec(reports_after["revenue_received"]) - dec(
            reports_before["revenue_received"]
        )
        check(
            "Overview revenue delta matches verified ledger",
            revenue_delta_overview == expected_revenue_delta,
            f"{revenue_delta_overview} BDT",
        )
        check(
            "Reports revenue delta matches verified ledger",
            revenue_delta_reports == expected_revenue_delta,
            f"{revenue_delta_reports} BDT",
        )
        check(
            "Overview and reports agree on revenue delta",
            revenue_delta_overview == revenue_delta_reports,
        )
        check(
            "Booking count delta matches created bookings",
            dec(overview_after["total_bookings"]) - dec(overview_before["total_bookings"]) == dec(3)
            and dec(reports_after["total_bookings"]) - dec(reports_before["total_bookings"]) == dec(3),
        )
        outstanding_delta = dec(reports_after["outstanding"]) - dec(reports_before["outstanding"])
        check(
            "Outstanding delta matches confirmed booking balances",
            outstanding_delta == expected_outstanding_delta,
            f"{outstanding_delta} BDT",
        )
        check(
            "Package popularity counts confirmed travellers",
            any(
                row["package_id"] == package_id and row["confirmed_travellers"] >= 3
                for row in reports_after["package_popularity"]
            ),
        )

    print(f"ACCEPTANCE_SCENARIO=PASS ({CHECKS} checks)")
    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
    except Exception as exc:  # noqa: BLE001 - CLI boundary should print a concise failure
        print(f"ACCEPTANCE_SCENARIO=FAIL ({CHECKS} checks): {exc}")
        raise SystemExit(1) from None
    raise SystemExit(exit_code)
