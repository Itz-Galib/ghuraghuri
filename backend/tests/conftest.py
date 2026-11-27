import os
import uuid

# Ensure test environment
os.environ["APP_ENV"] = "test"

from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.db.session import engine
from app.main import create_app


@pytest_asyncio.fixture(autouse=True)
async def cleanup_db() -> AsyncGenerator[None, None]:
    yield
    await engine.dispose()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def owner_headers(client: AsyncClient) -> dict[str, str]:
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": settings.OWNER_EMAIL, "password": settings.OWNER_PASSWORD},
    )
    assert login_res.status_code == 200, f"Owner login failed: {login_res.text}"
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def customer_headers(client: AsyncClient) -> dict[str, str]:
    rand_hex = uuid.uuid4().hex[:8]
    unique_email = f"cust_{rand_hex}@example.com"
    rand_digits = "".join(str(int(c, 16) % 10) for c in rand_hex)
    unique_phone = f"+88017{rand_digits}"[:14]
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Customer",
            "email": unique_email,
            "phone": unique_phone,
            "password": "CustomerSecurePass123!",
        },
    )
    assert reg_res.status_code in (
        200,
        201,
    ), f"Customer registration failed: {reg_res.text}"
    token = reg_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
