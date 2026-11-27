import uuid
from typing import TYPE_CHECKING

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.core.security import hash_password, verify_password

if TYPE_CHECKING:
    pass


def test_argon2_password_hashing() -> None:
    pw = "SuperSecureP@ssword123!"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


@pytest.mark.asyncio
async def test_customer_registration_and_login_flow(client: AsyncClient) -> None:
    # 1. Register customer with dynamic email
    email = f"customer_{uuid.uuid4().hex[:8]}@example.com"
    reg_payload = {
        "email": email,
        "password": "customerpassword123",
        "full_name": "Rahim Khan",
        "phone": "01711223344",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 200, reg_res.text
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == email
    assert reg_data["user"]["role"] == "CUSTOMER"
    assert reg_data["user"]["phone_normalized"] == "+8801711223344"
    assert "set-cookie" in reg_res.headers
    # Non-secret hint lets the SPA avoid anonymous refresh probes; the real token stays httpOnly.
    assert reg_res.cookies.get("refresh_session") == "1"

    # 2. Get me with customer token
    token = reg_data["access_token"]
    me_res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email

    # 3. Update profile
    update_res = await client.put(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Rahim Uddin Khan", "phone_normalized": "01811223344"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["full_name"] == "Rahim Uddin Khan"
    assert update_res.json()["phone_normalized"] == "+8801811223344"

    # 4. Login with registered customer
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "customerpassword123"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

    # 5. Logout
    logout_res = await client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200


@pytest.mark.asyncio
async def test_customer_registration_creates_linked_customer(
    client: AsyncClient,
    owner_headers: dict[str, str],
) -> None:
    token_hex = uuid.uuid4().hex[:9]
    digits = "".join(str(int(ch, 16) % 10) for ch in token_hex)
    email = f"linked_{token_hex}@example.com"
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Linked Customer",
            "email": email,
            "phone": f"+88017{digits}",
            "password": "customerpassword123",
        },
    )
    assert reg_res.status_code == 200, reg_res.text
    user_id = reg_res.json()["user"]["id"]

    customers_res = await client.get(
        "/api/v1/owner/customers",
        params={"search": email},
        headers=owner_headers,
    )
    assert customers_res.status_code == 200, customers_res.text
    matches = [row for row in customers_res.json() if row["email"] == email]
    assert len(matches) == 1
    assert matches[0]["user_id"] == user_id


@pytest.mark.asyncio
async def test_owner_rbac_authorization(client: AsyncClient) -> None:
    # 1. Anonymous request to owner settings -> 401
    anon_res = await client.get("/api/v1/owner/settings")
    assert anon_res.status_code == 401
    assert anon_res.json()["error"]["code"] == "UNAUTHORIZED"

    # 2. Customer token to owner settings -> 403
    cust_email = f"rbac_{uuid.uuid4().hex[:8]}@example.com"
    cust_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": cust_email,
            "password": "password123",
            "full_name": "RBAC Customer",
        },
    )
    assert cust_res.status_code == 200
    cust_token = cust_res.json()["access_token"]

    cust_attempt = await client.get(
        "/api/v1/owner/settings",
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert cust_attempt.status_code == 403
    assert cust_attempt.json()["error"]["code"] == "FORBIDDEN"

    # 3. Owner login and access to owner settings -> 200
    owner_login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": settings.OWNER_EMAIL,
            "password": settings.OWNER_PASSWORD,
        },
    )
    assert owner_login.status_code == 200, owner_login.text
    owner_token = owner_login.json()["access_token"]

    owner_get = await client.get(
        "/api/v1/owner/settings",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert owner_get.status_code == 200
    settings_data = owner_get.json()
    assert "agency_name" in settings_data
    assert settings_data["default_currency"] == "BDT"

    # 4. Owner updates settings -> 200
    owner_put = await client.put(
        "/api/v1/owner/settings",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "agency_name": "GhuraGhuri Travel Desk Ltd",
            "phone": "+8801711999999",
            "payment_instructions": "Send to bKash Merchant: 01711999999",
        },
    )
    assert owner_put.status_code == 200
    assert owner_put.json()["agency_name"] == "GhuraGhuri Travel Desk Ltd"
