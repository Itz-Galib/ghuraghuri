from fastapi import APIRouter, Depends

from app.api.v1.owner.bookings import router as bookings_router
from app.api.v1.owner.customers import router as customers_router
from app.api.v1.owner.departures import router as departures_router
from app.api.v1.owner.enquiries import router as enquiries_router
from app.api.v1.owner.packages import router as packages_router
from app.api.v1.owner.payments import router as payments_router
from app.api.v1.owner.quotations import router as quotations_router
from app.api.v1.owner.reports import dashboard_router, reports_router
from app.api.v1.owner.settings import router as settings_router
from app.core.deps import require_owner

owner_router = APIRouter(
    prefix="/owner",
    dependencies=[Depends(require_owner)],
)

owner_router.include_router(settings_router)
owner_router.include_router(packages_router)
owner_router.include_router(departures_router)
owner_router.include_router(customers_router)
owner_router.include_router(enquiries_router)
owner_router.include_router(quotations_router)
owner_router.include_router(bookings_router)
owner_router.include_router(payments_router)
owner_router.include_router(dashboard_router)
owner_router.include_router(reports_router)
