from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.user import User
from app.schemas.report import OverviewRead, ReportsRead
from app.services.report_service import ReportService

dashboard_router = APIRouter(
    prefix="/dashboard",
    tags=["Owner - Dashboard"],
    dependencies=[Depends(require_owner)],
)
reports_router = APIRouter(
    prefix="/reports",
    tags=["Owner - Reports"],
    dependencies=[Depends(require_owner)],
)


@dashboard_router.get("/overview", response_model=OverviewRead)
async def get_overview(
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> OverviewRead:
    return await ReportService.overview(db, current_owner.agency_id)


@reports_router.get("", response_model=ReportsRead)
async def get_reports(
    date_from: date | None = None,
    date_to: date | None = None,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> ReportsRead:
    return await ReportService.reports(
        db,
        current_owner.agency_id,
        date_from=date_from,
        date_to=date_to,
    )
