import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models.booking import Booking, BookingStatus
from app.models.booking_event import BookingEvent, BookingEventType
from app.models.payment import Payment, PaymentMethod, PaymentStatus
from app.models.user import User
from app.schemas.booking import (
    ManualPaymentCreate,
    PaymentCreate,
    PaymentRead,
)


class PaymentService:
    @staticmethod
    def _to_read(payment: Payment) -> PaymentRead:
        booking = payment.booking
        customer = booking.customer if booking else None
        return PaymentRead(
            id=payment.id,
            agency_id=payment.agency_id,
            booking_id=payment.booking_id,
            booking_number=booking.booking_number if booking else None,
            customer_name=customer.full_name if customer else None,
            method=payment.method,
            amount=payment.amount,
            transaction_reference=payment.transaction_reference,
            sender_number=payment.sender_number,
            status=payment.status,
            rejection_reason=payment.rejection_reason,
            verified_by=payment.verified_by,
            verified_at=payment.verified_at,
            proof_image_key=payment.proof_image_key,
            notes=payment.notes,
            created_at=payment.created_at,
        )

    @staticmethod
    async def _get_booking(
        db: AsyncSession,
        agency_id: uuid.UUID,
        booking_id: uuid.UUID,
        *,
        customer_user_id: uuid.UUID | None = None,
    ) -> Booking:
        stmt = (
            select(Booking)
            .where(Booking.id == booking_id, Booking.agency_id == agency_id)
            .options(
                selectinload(Booking.customer),
                selectinload(Booking.payments),
                selectinload(Booking.events),
            )
        )
        booking = (await db.execute(stmt)).scalar_one_or_none()
        if not booking:
            raise NotFoundError("Booking not found")
        if customer_user_id is not None and (
            not booking.customer or booking.customer.user_id != customer_user_id
        ):
            raise NotFoundError("Booking not found")
        return booking

    @staticmethod
    async def _add_event(
        db: AsyncSession,
        booking: Booking,
        event_type: BookingEventType,
        *,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
        note: str | None = None,
    ) -> None:
        db.add(
            BookingEvent(
                agency_id=booking.agency_id,
                booking_id=booking.id,
                event_type=event_type,
                from_status=booking.status.value,
                to_status=booking.status.value,
                actor_id=actor_id,
                actor_name=actor_name,
                note=note,
            )
        )

    @staticmethod
    async def _refresh_amount_paid(
        db: AsyncSession,
        booking: Booking,
        *,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
    ) -> None:
        # autoflush is disabled on the session, so flush the status change first.
        await db.flush()
        verified_total = (
            await db.execute(
                select(func.coalesce(func.sum(Payment.amount), 0)).where(
                    Payment.booking_id == booking.id,
                    Payment.status == PaymentStatus.VERIFIED,
                )
            )
        ).scalar_one()
        booking.amount_paid = Decimal(verified_total or 0)

        if (
            booking.status == BookingStatus.PENDING_PAYMENT
            and booking.amount_paid >= booking.advance_required
            and booking.advance_required > Decimal("0.00")
        ):
            previous = booking.status
            booking.status = BookingStatus.CONFIRMED
            db.add(
                BookingEvent(
                    agency_id=booking.agency_id,
                    booking_id=booking.id,
                    event_type=BookingEventType.STATUS_CHANGED,
                    from_status=previous.value,
                    to_status=BookingStatus.CONFIRMED.value,
                    actor_id=actor_id,
                    actor_name=actor_name,
                    note="Required advance received and verified",
                )
            )

    @staticmethod
    async def _validate_reference(
        db: AsyncSession,
        agency_id: uuid.UUID,
        method: PaymentMethod,
        transaction_reference: str | None,
    ) -> str | None:
        reference = transaction_reference.strip() if transaction_reference else None
        if method in (
            PaymentMethod.BKASH,
            PaymentMethod.NAGAD,
            PaymentMethod.BANK_TRANSFER,
        ) and not reference:
            raise ValidationError(
                "A transaction reference is required for mobile banking and bank transfers"
            )

        if reference:
            duplicate = (
                await db.execute(
                    select(Payment.id).where(
                        Payment.agency_id == agency_id,
                        Payment.method == method,
                        Payment.transaction_reference == reference,
                    )
                )
            ).scalar_one_or_none()
            if duplicate:
                raise ConflictError(
                    "This transaction reference has already been recorded"
                )
        return reference

    @staticmethod
    async def submit_payment(
        db: AsyncSession,
        agency_id: uuid.UUID,
        booking_id: uuid.UUID,
        payload: PaymentCreate,
        *,
        customer_user_id: uuid.UUID,
    ) -> PaymentRead:
        booking = await PaymentService._get_booking(
            db, agency_id, booking_id, customer_user_id=customer_user_id
        )
        if booking.status == BookingStatus.PENDING_PAYMENT:
            if booking.hold_expires_at < datetime.now(UTC):
                raise ConflictError(
                    "The payment hold for this booking has expired. Please contact the agency."
                )
        elif booking.status not in (BookingStatus.CONFIRMED,):
            raise ConflictError(
                f"Payments cannot be submitted for a {booking.status.value} booking"
            )

        reference = await PaymentService._validate_reference(
            db, agency_id, payload.method, payload.transaction_reference
        )

        payment = Payment(
            agency_id=agency_id,
            booking_id=booking.id,
            method=payload.method,
            amount=payload.amount,
            transaction_reference=reference,
            sender_number=payload.sender_number,
            status=PaymentStatus.SUBMITTED,
            notes=payload.notes,
        )
        db.add(payment)
        await db.flush()

        await PaymentService._add_event(
            db,
            booking,
            BookingEventType.PAYMENT_SUBMITTED,
            note=f"Payment submitted: BDT {payload.amount} via {payload.method.value}",
        )
        await db.commit()
        await db.refresh(payment)
        payment = (
            await db.execute(
                select(Payment)
                .where(Payment.id == payment.id)
                .options(
                    selectinload(Payment.booking).selectinload(Booking.customer)
                )
            )
        ).scalar_one()
        return PaymentService._to_read(payment)

    @staticmethod
    async def record_manual_payment(
        db: AsyncSession,
        agency_id: uuid.UUID,
        booking_id: uuid.UUID,
        payload: ManualPaymentCreate,
        *,
        owner: User,
    ) -> PaymentRead:
        booking = await PaymentService._get_booking(db, agency_id, booking_id)
        if booking.status not in (BookingStatus.PENDING_PAYMENT, BookingStatus.CONFIRMED):
            raise ConflictError(
                f"Payments cannot be recorded for a {booking.status.value} booking"
            )

        reference = await PaymentService._validate_reference(
            db, agency_id, payload.method, payload.transaction_reference
        )
        payment = Payment(
            agency_id=agency_id,
            booking_id=booking.id,
            method=payload.method,
            amount=payload.amount,
            transaction_reference=reference,
            sender_number=payload.sender_number,
            status=PaymentStatus.VERIFIED,
            verified_by=owner.id,
            verified_at=datetime.now(UTC),
            notes=payload.notes,
        )
        db.add(payment)
        await db.flush()

        await PaymentService._add_event(
            db,
            booking,
            BookingEventType.PAYMENT_VERIFIED,
            actor_id=owner.id,
            actor_name=owner.full_name,
            note=f"Manual payment recorded: BDT {payload.amount} via {payload.method.value}",
        )
        await PaymentService._refresh_amount_paid(
            db, booking, actor_id=owner.id, actor_name=owner.full_name
        )
        await db.commit()

        payment = (
            await db.execute(
                select(Payment)
                .where(Payment.id == payment.id)
                .options(selectinload(Payment.booking).selectinload(Booking.customer))
            )
        ).scalar_one()
        return PaymentService._to_read(payment)

    @staticmethod
    async def verify_payment(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payment_id: uuid.UUID,
        *,
        owner: User,
    ) -> PaymentRead:
        payment = (
            await db.execute(
                select(Payment)
                .where(Payment.id == payment_id, Payment.agency_id == agency_id)
                .options(selectinload(Payment.booking).selectinload(Booking.customer))
            )
        ).scalar_one_or_none()
        if not payment:
            raise NotFoundError("Payment not found")
        if payment.status != PaymentStatus.SUBMITTED:
            raise ConflictError(
                f"A {payment.status.value} payment cannot be verified"
            )

        payment.status = PaymentStatus.VERIFIED
        payment.verified_by = owner.id
        payment.verified_at = datetime.now(UTC)
        payment.rejection_reason = None

        booking = payment.booking
        await PaymentService._add_event(
            db,
            booking,
            BookingEventType.PAYMENT_VERIFIED,
            actor_id=owner.id,
            actor_name=owner.full_name,
            note=f"Verified BDT {payment.amount} via {payment.method.value}",
        )
        await PaymentService._refresh_amount_paid(
            db, booking, actor_id=owner.id, actor_name=owner.full_name
        )
        await db.commit()
        await db.refresh(payment)
        return PaymentService._to_read(payment)

    @staticmethod
    async def reject_payment(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payment_id: uuid.UUID,
        *,
        reason: str,
        owner: User,
    ) -> PaymentRead:
        payment = (
            await db.execute(
                select(Payment)
                .where(Payment.id == payment_id, Payment.agency_id == agency_id)
                .options(selectinload(Payment.booking).selectinload(Booking.customer))
            )
        ).scalar_one_or_none()
        if not payment:
            raise NotFoundError("Payment not found")
        if payment.status != PaymentStatus.SUBMITTED:
            raise ConflictError(f"A {payment.status.value} payment cannot be rejected")

        payment.status = PaymentStatus.REJECTED
        payment.rejection_reason = reason
        payment.verified_by = owner.id
        payment.verified_at = datetime.now(UTC)

        booking = payment.booking
        await PaymentService._add_event(
            db,
            booking,
            BookingEventType.PAYMENT_REJECTED,
            actor_id=owner.id,
            actor_name=owner.full_name,
            note=f"Payment rejected: {reason}",
        )
        await PaymentService._refresh_amount_paid(
            db, booking, actor_id=owner.id, actor_name=owner.full_name
        )
        await db.commit()
        await db.refresh(payment)
        return PaymentService._to_read(payment)

    @staticmethod
    async def list_payments(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        status: PaymentStatus | None = None,
        method: PaymentMethod | None = None,
        booking_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[PaymentRead]:
        query = (
            select(Payment)
            .where(Payment.agency_id == agency_id)
            .options(selectinload(Payment.booking).selectinload(Booking.customer))
        )
        if status:
            query = query.where(Payment.status == status)
        if method:
            query = query.where(Payment.method == method)
        if booking_id:
            query = query.where(Payment.booking_id == booking_id)
        query = query.order_by(Payment.created_at.desc()).limit(limit).offset(offset)
        payments = (await db.execute(query)).scalars().all()
        return [PaymentService._to_read(p) for p in payments]
