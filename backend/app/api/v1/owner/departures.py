import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.departure import DepartureStatus
from app.models.user import User
from app.schemas.departure import (
    DepartureCreate,
    DepartureRead,
    DepartureStatusUpdate,
    DepartureUpdate,
)
from app.services.departure_service import DepartureService

router = APIRouter(
    prefix="/departures",
    tags=["Owner - Departures & Seats"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=list[DepartureRead])
async def list_owner_departures(
    package_id: uuid.UUID | None = None,
    status: DepartureStatus | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[DepartureRead]:
    return await DepartureService.list_owner_departures(
        db,
        current_owner.agency_id,
        package_id=package_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=DepartureRead)
async def create_departure(
    payload: DepartureCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> DepartureRead:
    return await DepartureService.create_departure(db, current_owner.agency_id, payload)


@router.get("/{departure_id}", response_model=DepartureRead)
async def get_departure(
    departure_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> DepartureRead:
    return await DepartureService.get_departure(db, current_owner.agency_id, departure_id)


@router.put("/{departure_id}", response_model=DepartureRead)
async def update_departure(
    departure_id: uuid.UUID,
    payload: DepartureUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> DepartureRead:
    return await DepartureService.update_departure(
        db, current_owner.agency_id, departure_id, payload
    )


@router.post("/{departure_id}/status", response_model=DepartureRead)
async def update_departure_status(
    departure_id: uuid.UUID,
    payload: DepartureStatusUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> DepartureRead:
    return await DepartureService.update_status(db, current_owner.agency_id, departure_id, payload)
