import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.payment import PaymentMethod, PaymentStatus
from app.models.user import User
from app.schemas.booking import PaymentRead, PaymentRejectRequest
from app.services.payment_service import PaymentService

router = APIRouter(
    prefix="/payments",
    tags=["Owner - Payments"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=list[PaymentRead])
async def list_payments(
    status_filter: PaymentStatus | None = Query(default=None, alias="status"),
    method: PaymentMethod | None = None,
    booking_id: uuid.UUID | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[PaymentRead]:
    return await PaymentService.list_payments(
        db,
        current_owner.agency_id,
        status=status_filter,
        method=method,
        booking_id=booking_id,
        limit=limit,
        offset=offset,
    )


@router.post("/{payment_id}/verify", response_model=PaymentRead)
async def verify_payment(
    payment_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PaymentRead:
    return await PaymentService.verify_payment(
        db, current_owner.agency_id, payment_id, owner=current_owner
    )


@router.post("/{payment_id}/reject", response_model=PaymentRead)
async def reject_payment(
    payment_id: uuid.UUID,
    payload: PaymentRejectRequest,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PaymentRead:
    return await PaymentService.reject_payment(
        db,
        current_owner.agency_id,
        payment_id,
        reason=payload.reason,
        owner=current_owner,
    )
