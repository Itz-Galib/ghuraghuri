import pytest
from httpx import AsyncClient

from app.core.config import normalize_asyncpg_url


def test_normalize_asyncpg_url() -> None:
    # Test converting postgresql to postgresql+asyncpg,
    # replacing sslmode with ssl, and dropping channel_binding
    url = (
        "postgresql://user:pass@ep-cool-1234.region.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    normalized = normalize_asyncpg_url(url)
    assert normalized.startswith("postgresql+asyncpg://")
    assert "ssl=require" in normalized
    assert "sslmode" not in normalized
    assert "channel_binding" not in normalized


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data
    assert "database" in data
