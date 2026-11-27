from typing import Literal
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_asyncpg_url(url: str) -> str:
    """Normalize postgresql database URL for asyncpg:
    1. Scheme: postgresql+asyncpg://
    2. Convert sslmode=require to ssl=require
    3. Remove channel_binding (not supported by asyncpg)
    """
    if not url:
        return url

    parsed = urlparse(url)
    scheme = "postgresql+asyncpg"
    query_params = parse_qs(parsed.query, keep_blank_values=True)

    # Flatten single-item lists
    flat_params = {k: v[0] if len(v) == 1 else v for k, v in query_params.items()}

    # Remove channel_binding
    flat_params.pop("channel_binding", None)

    # Convert sslmode to ssl
    if "sslmode" in flat_params:
        mode = flat_params.pop("sslmode")
        if mode in ("require", "verify-ca", "verify-full"):
            flat_params["ssl"] = "require"

    new_query = urlencode(flat_params, doseq=True)
    new_parts = (scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment)
    return urlunparse(new_parts)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: Literal["development", "production", "test"] = "development"
    APP_VERSION: str = "0.1.0"

    DATABASE_URL: str = Field(default="postgresql://postgres:postgres@localhost:5432/ghuraghuri")
    DATABASE_URL_UNPOOLED: str | None = None
    NEON_BRANCH: str | None = None
    NEON_BRANCH_ID: str | None = None

    JWT_SECRET: str = Field(default="dev-insecure-secret-key-at-least-32-chars", min_length=16)
    JWT_ACCESS_MINUTES: int = 15
    JWT_REFRESH_DAYS: int = 14

    CORS_ORIGINS: str = "http://localhost:5173"
    COOKIE_SECURE: bool = False

    OWNER_EMAIL: str = "owner@ghuraghuri.com"
    OWNER_PASSWORD: str = "supersecretpassword123"

    STORAGE_PROVIDER: Literal["local", "neon"] = "local"
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_ENDPOINT_URL_S3: str | None = None
    AWS_REGION: str | None = "us-east-1"
    BUCKET_NAME: str = "uploads"

    PAYMENT_HOLD_MINUTES: int = 60
    UPLOAD_DIR: str = "uploads"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def async_database_url(self) -> str:
        return normalize_asyncpg_url(self.DATABASE_URL)

    @property
    def sync_database_url(self) -> str:
        url = self.DATABASE_URL_UNPOOLED or self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://", 1)
        return url


settings = Settings()
