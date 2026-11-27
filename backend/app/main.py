import os

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import router as auth_router
from app.api.v1.customer import customer_router
from app.api.v1.owner import owner_router
from app.api.v1.public.agency import router as public_agency_router
from app.api.v1.public.enquiries import router as public_enquiries_router
from app.api.v1.public.packages import router as public_packages_router
from app.core.config import settings
from app.core.middleware import RequestIDMiddleware, register_exception_handlers
from app.db.session import get_db


def create_app() -> FastAPI:
    app = FastAPI(
        title="GhuraGhuri Travel Desk API",
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Middleware
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    # Static uploads for local development
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    app.mount(
        f"/{settings.UPLOAD_DIR}",
        StaticFiles(directory=settings.UPLOAD_DIR),
        name="uploads",
    )

    # API Routers
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(public_packages_router, prefix="/api/v1")
    app.include_router(public_enquiries_router, prefix="/api/v1")
    app.include_router(public_agency_router, prefix="/api/v1")
    app.include_router(customer_router, prefix="/api/v1")
    app.include_router(owner_router, prefix="/api/v1")

    @app.get("/health", tags=["System"])
    async def health_check(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
        try:
            await db.execute(text("SELECT 1"))
            db_status = "healthy"
        except Exception as e:
            db_status = f"unhealthy: {e!s}"

        return {
            "status": "healthy" if db_status == "healthy" else "degraded",
            "version": settings.APP_VERSION,
            "database": db_status,
            "environment": settings.APP_ENV,
        }

    return app
