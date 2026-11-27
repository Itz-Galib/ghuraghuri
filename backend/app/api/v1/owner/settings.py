from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.user import User
from app.schemas.agency import AgencySettingsRead, AgencySettingsUpdate
from app.services.agency_service import AgencyService

router = APIRouter(
    prefix="/settings",
    tags=["Owner - Agency Settings"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=AgencySettingsRead)
async def get_agency_settings(
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> AgencySettingsRead:
    settings = await AgencyService.get_settings(db, current_owner.agency_id)
    return AgencySettingsRead.model_validate(settings)


@router.put("", response_model=AgencySettingsRead)
async def update_agency_settings(
    payload: AgencySettingsUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> AgencySettingsRead:
    updated = await AgencyService.update_settings(db, current_owner.agency_id, payload)
    return AgencySettingsRead.model_validate(updated)
