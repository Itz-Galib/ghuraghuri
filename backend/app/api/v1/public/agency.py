from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_agency
from app.db.session import get_db
from app.models.agency import Agency
from app.schemas.agency import AgencySettingsRead
from app.services.agency_service import AgencyService

router = APIRouter(prefix="/public/agency", tags=["Public - Agency"])


@router.get("/info", response_model=AgencySettingsRead)
async def get_agency_info(
    agency: Agency = Depends(get_current_agency),
    db: AsyncSession = Depends(get_db),
) -> AgencySettingsRead:
    settings = await AgencyService.get_settings(db, agency.id)
    return AgencySettingsRead.model_validate(settings)
