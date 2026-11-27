import uuid

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.booking import BookingStatus
from app.models.user import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingRead,
    ManualPaymentCreate,
    OwnerBookingCreate,
    PaymentRead,
)
from app.services.booking_service import BookingService
from app.services.payment_service import PaymentService

router = APIRouter(
    prefix="/bookings",
    tags=["Owner - Bookings"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=list[BookingRead])
async def list_bookings(
    status_filter: BookingStatus | None = Query(default=None, alias="status"),
    search: str | None = None,
    departure_id: uuid.UUID | None = None,
    package_id: uuid.UUID | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[BookingRead]:
    return await BookingService.list_bookings(
        db,
        current_owner.agency_id,
        status=status_filter,
        search=search,
        departure_id=departure_id,
        package_id=package_id,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_booking(
    payload: OwnerBookingCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.create_booking(
        db,
        current_owner.agency_id,
        departure_id=payload.departure_id,
        travellers=payload.travellers,
        customer_id=payload.customer_id,
        customer_name=payload.customer_name,
        phone=payload.phone,
        email=str(payload.email) if payload.email else None,
        quotation_id=payload.quotation_id,
        enquiry_id=payload.enquiry_id,
        source=payload.source,
        price_per_traveller=payload.price_per_traveller,
        discount=payload.discount,
        advance_required=payload.advance_required,
        notes=payload.notes,
        idempotency_key=idempotency_key,
        actor_id=current_owner.id,
        actor_name=current_owner.full_name,
    )


@router.post("/expire-holds")
async def expire_holds(
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    expired = await BookingService.expire_stale_holds(db, current_owner.agency_id)
    return {"expired": expired}


@router.get("/{booking_id}", response_model=BookingRead)
async def get_booking(
    booking_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.get_booking(db, current_owner.agency_id, booking_id)


@router.post("/{booking_id}/cancel", response_model=BookingRead)
async def cancel_booking(
    booking_id: uuid.UUID,
    payload: BookingCancelRequest | None = None,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.cancel_booking(
        db,
        current_owner.agency_id,
        booking_id,
        reason=payload.reason if payload else None,
        actor_id=current_owner.id,
        actor_name=current_owner.full_name,
    )


@router.post(
    "/{booking_id}/payments",
    status_code=status.HTTP_201_CREATED,
)
async def record_manual_payment(
    booking_id: uuid.UUID,
    payload: ManualPaymentCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PaymentRead:
    return await PaymentService.record_manual_payment(
        db,
        current_owner.agency_id,
        booking_id,
        payload,
        owner=current_owner,
    )
