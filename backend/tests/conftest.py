import asyncio
import os
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path
from urllib.parse import urlparse, urlunparse

# Ensure test environment BEFORE importing app settings/engine.
os.environ["APP_ENV"] = "test"

import pytest
import pytest_asyncio
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from psycopg import connect
from psycopg.sql import SQL, Identifier

from alembic import command
from app.core.config import settings
from app.db.session import engine
from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> None:
    """Create + migrate the isolated test DB. Never touches DATABASE_URL."""
    if settings._database_identity(settings.TEST_DATABASE_URL) == settings._database_identity(
        settings.DATABASE_URL
    ):
        pytest.fail(
            "TEST_DATABASE_URL resolves to DATABASE_URL; refusing to run tests against the "
            "shared/dev database"
        )

    parsed = urlparse(settings.effective_database_url)
    db_name = parsed.path.lstrip("/")
    admin_url = urlunparse(parsed._replace(path="/postgres"))
    with connect(admin_url, autocommit=True) as admin:
        exists = admin.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
        ).fetchone()
        if not exists:
            admin.execute(SQL("CREATE DATABASE {}").format(Identifier(db_name)))

    alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", settings.sync_database_url)
    command.upgrade(alembic_cfg, "head")

    from app.cli import seed_owner

    asyncio.run(seed_owner())


@pytest.fixture(autouse=True)
def reset_rate_limits() -> None:
    """Keep the in-memory limiter from leaking state between API tests."""
    from app.core.security import _rate_limit_store

    _rate_limit_store.clear()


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
