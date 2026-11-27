import uuid

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_customer
from app.db.session import get_db
from app.models.booking import BookingStatus
from app.models.user import User
from app.schemas.booking import (
    BookingCancelRequest,
    BookingRead,
    CustomerBookingCreate,
    PaymentCreate,
    PaymentRead,
)
from app.services.booking_service import BookingService
from app.services.payment_service import PaymentService

router = APIRouter(
    prefix="/customer/bookings",
    tags=["Customer - Bookings"],
    dependencies=[Depends(require_customer)],
)


@router.get("", response_model=list[BookingRead])
async def list_my_bookings(
    status_filter: BookingStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_customer),
    db: AsyncSession = Depends(get_db),
) -> list[BookingRead]:
    return await BookingService.list_bookings(
        db,
        current_user.agency_id,
        status=status_filter,
        customer_user_id=current_user.id,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_my_booking(
    payload: CustomerBookingCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_customer),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.create_booking(
        db,
        current_user.agency_id,
        departure_id=payload.departure_id,
        travellers=payload.travellers,
        user=current_user,
        notes=payload.notes,
        idempotency_key=idempotency_key,
        actor_id=current_user.id,
        actor_name=current_user.full_name,
    )


@router.get("/{booking_id}", response_model=BookingRead)
async def get_my_booking(
    booking_id: uuid.UUID,
    current_user: User = Depends(require_customer),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.get_booking(
        db,
        current_user.agency_id,
        booking_id,
        customer_user_id=current_user.id,
    )


@router.post("/{booking_id}/cancel", response_model=BookingRead)
async def cancel_my_booking(
    booking_id: uuid.UUID,
    payload: BookingCancelRequest | None = None,
    current_user: User = Depends(require_customer),
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    return await BookingService.cancel_booking(
        db,
        current_user.agency_id,
        booking_id,
        reason=payload.reason if payload else None,
        actor_id=current_user.id,
        actor_name=current_user.full_name,
        customer_user_id=current_user.id,
    )


@router.post(
    "/{booking_id}/payments",
    response_model=PaymentRead,
    status_code=status.HTTP_201_CREATED,
)
async def submit_my_payment(
    booking_id: uuid.UUID,
    payload: PaymentCreate,
    current_user: User = Depends(require_customer),
    db: AsyncSession = Depends(get_db),
) -> PaymentRead:
    return await PaymentService.submit_payment(
        db,
        current_user.agency_id,
        booking_id,
        payload,
        customer_user_id=current_user.id,
    )
