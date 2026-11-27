import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, cast

from sqlalchemy import CursorResult, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models.booking import Booking, BookingStatus
from app.models.booking_event import BookingEvent, BookingEventType
from app.models.customer import Customer
from app.models.departure import Departure, DepartureStatus
from app.models.enquiry import Enquiry, EnquirySource, EnquiryStatus
from app.models.package import Package
from app.models.quotation import Quotation, QuotationStatus
from app.models.user import User
from app.schemas.booking import (
    BookingEventRead,
    BookingRead,
    PaymentRead,
)
from app.services.customer_service import CustomerService


class BookingService:
    """Single entry point for creating and mutating bookings.

    Every booking (website, manual, quotation conversion) flows through
    :meth:`create_booking`. Seats are reserved with one atomic UPDATE so
    concurrent requests can never oversell a departure.
    """

    @staticmethod
    def _load_options() -> tuple[Any, ...]:
        return (
            selectinload(Booking.customer),
            selectinload(Booking.package),
            selectinload(Booking.departure),
            selectinload(Booking.payments),
            selectinload(Booking.events),
        )

    @staticmethod
    def _to_read(booking: Booking) -> BookingRead:
        return BookingRead(
            id=booking.id,
            agency_id=booking.agency_id,
            booking_number=booking.booking_number,
            customer_id=booking.customer_id,
            customer_name=booking.customer.full_name if booking.customer else None,
            customer_phone=(
                booking.customer.phone_normalized if booking.customer else None
            ),
            customer_email=booking.customer.email if booking.customer else None,
            package_id=booking.package_id,
            package_title=booking.package.title if booking.package else None,
            departure_id=booking.departure_id,
            departure_date=booking.departure.departure_date if booking.departure else None,
            return_date=booking.departure.return_date if booking.departure else None,
            quotation_id=booking.quotation_id,
            enquiry_id=booking.enquiry_id,
            travellers=booking.travellers,
            price_per_traveller=booking.price_per_traveller,
            discount=booking.discount,
            total_amount=booking.total_amount,
            advance_required=booking.advance_required,
            amount_paid=booking.amount_paid,
            balance_due=booking.balance_due,
            hold_expires_at=booking.hold_expires_at,
            status=booking.status,
            source=booking.source,
            seats_released=booking.seats_released,
            notes=booking.notes,
            cancellation_reason=booking.cancellation_reason,
            cancelled_at=booking.cancelled_at,
            created_at=booking.created_at,
            payments=[
                PaymentRead(
                    id=p.id,
                    agency_id=p.agency_id,
                    booking_id=p.booking_id,
                    booking_number=booking.booking_number,
                    customer_name=(
                        booking.customer.full_name if booking.customer else None
                    ),
                    method=p.method,
                    amount=p.amount,
                    transaction_reference=p.transaction_reference,
                    sender_number=p.sender_number,
                    status=p.status,
                    rejection_reason=p.rejection_reason,
                    verified_by=p.verified_by,
                    verified_at=p.verified_at,
                    proof_image_key=p.proof_image_key,
                    notes=p.notes,
                    created_at=p.created_at,
                )
                for p in booking.payments
            ],
            events=[
                BookingEventRead(
                    id=e.id,
                    event_type=e.event_type,
                    from_status=e.from_status,
                    to_status=e.to_status,
                    actor_name=e.actor_name,
                    note=e.note,
                    created_at=e.created_at,
                )
                for e in booking.events
            ],
        )

    @staticmethod
    async def _add_event(
        db: AsyncSession,
        booking: Booking,
        event_type: BookingEventType,
        *,
        from_status: BookingStatus | None = None,
        to_status: BookingStatus | None = None,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
        note: str | None = None,
    ) -> None:
        db.add(
            BookingEvent(
                agency_id=booking.agency_id,
                booking_id=booking.id,
                event_type=event_type,
                from_status=from_status.value if from_status else None,
                to_status=to_status.value if to_status else None,
                actor_id=actor_id,
                actor_name=actor_name,
                note=note,
            )
        )

    @staticmethod
    async def _next_booking_number(db: AsyncSession) -> str:
        seq = (await db.execute(text("SELECT nextval('booking_number_seq')"))).scalar_one()
        return f"GG-{datetime.now(UTC).year}-{int(seq):06d}"

    @staticmethod
    async def _resolve_customer(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        customer_id: uuid.UUID | None,
        customer_name: str | None,
        phone: str | None,
        email: str | None,
        user: User | None,
    ) -> Customer:
        if customer_id:
            stmt = select(Customer).where(
                Customer.id == customer_id, Customer.agency_id == agency_id
            )
            customer = (await db.execute(stmt)).scalar_one_or_none()
            if not customer:
                raise NotFoundError("Customer not found")
            return customer

        if user is not None:
            stmt = select(Customer).where(
                Customer.agency_id == agency_id, Customer.user_id == user.id
            )
            customer = (await db.execute(stmt)).scalar_one_or_none()
            if customer:
                return customer

        name = customer_name or (user.full_name if user else None)
        if not name:
            raise ValidationError("Customer name is required to create a booking")
        phone_number = phone or (user.phone_normalized if user else None)
        email_address = email or (user.email if user else None)

        attached, possible_match = await CustomerService.match_or_find_customer(
            db,
            agency_id=agency_id,
            name=name,
            phone=phone_number,
            email=email_address,
        )
        customer = attached or possible_match
        if customer is None:
            raise ValidationError("Unable to resolve customer for this booking")
        if user is not None and customer.user_id is None:
            customer.user_id = user.id
        return customer

    @staticmethod
    async def _release_seats(
        db: AsyncSession,
        booking: Booking,
        *,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
        reason: str | None = None,
    ) -> bool:
        """Release held seats exactly once. Returns True if seats were released."""
        if booking.seats_released or booking.departure_id is None:
            return False

        await db.execute(
            update(Departure)
            .where(
                Departure.id == booking.departure_id,
                Departure.agency_id == booking.agency_id,
                Departure.seats_booked >= booking.travellers,
            )
            .values(seats_booked=Departure.seats_booked - booking.travellers)
            .execution_options(synchronize_session=False)
        )
        booking.seats_released = True
        await BookingService._add_event(
            db,
            booking,
            BookingEventType.SEATS_RELEASED,
            actor_id=actor_id,
            actor_name=actor_name,
            note=reason or f"Released {booking.travellers} seat(s)",
        )
        return True

    @staticmethod
    async def create_booking(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        departure_id: uuid.UUID | None,
        travellers: int | None,
        customer_id: uuid.UUID | None = None,
        customer_name: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        user: User | None = None,
        quotation_id: uuid.UUID | None = None,
        enquiry_id: uuid.UUID | None = None,
        source: EnquirySource = EnquirySource.WEBSITE,
        price_per_traveller: Decimal | None = None,
        discount: Decimal = Decimal("0.00"),
        advance_required: Decimal | None = None,
        notes: str | None = None,
        idempotency_key: str | None = None,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
    ) -> BookingRead:
        now = datetime.now(UTC)

        if idempotency_key:
            existing_stmt = select(Booking).where(
                Booking.agency_id == agency_id,
                Booking.idempotency_key == idempotency_key,
            )
            existing = (await db.execute(existing_stmt)).scalar_one_or_none()
            if existing:
                return await BookingService.get_booking(db, agency_id, existing.id)

        quotation: Quotation | None = None
        if quotation_id:
            quotation = (
                await db.execute(
                    select(Quotation).where(
                        Quotation.id == quotation_id,
                        Quotation.agency_id == agency_id,
                    )
                )
            ).scalar_one_or_none()
            if not quotation:
                raise NotFoundError("Quotation not found")

            duplicate = (
                await db.execute(
                    select(Booking.id).where(Booking.quotation_id == quotation_id)
                )
            ).scalar_one_or_none()
            if duplicate:
                raise ConflictError("This quotation has already been converted to a booking")

            if departure_id is None:
                departure_id = quotation.departure_id
            travellers = travellers or quotation.travellers
            customer_id = quotation.customer_id
            enquiry_id = quotation.enquiry_id
            price_per_traveller = quotation.price_per_traveller
            discount = quotation.discount
            advance_required = quotation.advance_required

        if enquiry_id:
            duplicate_enquiry = (
                await db.execute(
                    select(Booking.id).where(
                        Booking.enquiry_id == enquiry_id,
                        Booking.agency_id == agency_id,
                    )
                )
            ).scalar_one_or_none()
            if duplicate_enquiry:
                raise ConflictError("This enquiry has already been converted to a booking")

        if not departure_id:
            raise ValidationError("A departure is required to create a booking")
        if not travellers or travellers < 1:
            raise ValidationError("At least one traveller is required")

        departure = (
            await db.execute(
                select(Departure)
                .where(
                    Departure.id == departure_id,
                    Departure.agency_id == agency_id,
                )
                .options(selectinload(Departure.package))
            )
        ).scalar_one_or_none()
        if not departure:
            raise NotFoundError("Departure not found")
        if departure.status != DepartureStatus.OPEN:
            raise ConflictError("This departure is not open for booking")
        if departure.booking_deadline < now:
            raise ConflictError("The booking deadline for this departure has passed")

        package: Package | None = departure.package
        if price_per_traveller is None:
            if departure.price_override is not None:
                price_per_traveller = departure.price_override
            elif package is not None:
                price_per_traveller = max(
                    Decimal("0.00"), package.base_price - package.discount
                )
            else:
                raise ValidationError("Unable to determine the price for this departure")

        total_amount = (Decimal(travellers) * price_per_traveller) - discount
        if total_amount < Decimal("0.00"):
            raise ValidationError("Total amount cannot be negative")

        if advance_required is None:
            if package is not None and package.advance_amount is not None:
                advance_required = package.advance_amount
            elif package is not None and package.advance_percentage is not None:
                advance_required = (
                    total_amount * Decimal(package.advance_percentage) / Decimal("100")
                ).quantize(Decimal("0.01"))
            else:
                advance_required = total_amount

        if advance_required > total_amount:
            advance_required = total_amount

        customer = await BookingService._resolve_customer(
            db,
            agency_id,
            customer_id=customer_id,
            customer_name=customer_name,
            phone=phone,
            email=email,
            user=user,
        )

        reserved = await db.execute(
            update(Departure)
            .where(
                Departure.id == departure.id,
                Departure.agency_id == agency_id,
                Departure.status == DepartureStatus.OPEN,
                Departure.booking_deadline >= now,
                Departure.capacity - Departure.seats_booked >= travellers,
            )
            .values(seats_booked=Departure.seats_booked + travellers)
            .execution_options(synchronize_session=False)
        )
        if cast(CursorResult[Any], reserved).rowcount != 1:
            await db.rollback()
            raise ConflictError(
                "Not enough seats are available for this departure. "
                "Please choose another departure or reduce travellers."
            )

        booking = Booking(
            agency_id=agency_id,
            customer_id=customer.id,
            package_id=package.id if package else departure.package_id,
            departure_id=departure.id,
            quotation_id=quotation_id,
            enquiry_id=enquiry_id,
            booking_number=await BookingService._next_booking_number(db),
            travellers=travellers,
            price_per_traveller=price_per_traveller,
            discount=discount,
            total_amount=total_amount,
            advance_required=advance_required,
            amount_paid=Decimal("0.00"),
            hold_expires_at=now + timedelta(minutes=settings.PAYMENT_HOLD_MINUTES),
            status=(
                BookingStatus.CONFIRMED
                if advance_required <= Decimal("0.00")
                else BookingStatus.PENDING_PAYMENT
            ),
            source=source,
            idempotency_key=idempotency_key,
            notes=notes,
        )
        db.add(booking)
        await db.flush()

        await BookingService._add_event(
            db,
            booking,
            BookingEventType.CREATED,
            to_status=booking.status,
            actor_id=actor_id,
            actor_name=actor_name,
            note=f"{travellers} seat(s) reserved",
        )

        if quotation is not None:
            quotation.status = QuotationStatus.ACCEPTED
        if enquiry_id:
            enquiry = (
                await db.execute(select(Enquiry).where(Enquiry.id == enquiry_id))
            ).scalar_one_or_none()
            if enquiry and enquiry.status != EnquiryStatus.CONVERTED:
                enquiry.status = EnquiryStatus.CONVERTED

        await db.commit()
        return await BookingService.get_booking(db, agency_id, booking.id)

    @staticmethod
    async def get_booking(
        db: AsyncSession,
        agency_id: uuid.UUID,
        booking_id: uuid.UUID,
        *,
        customer_user_id: uuid.UUID | None = None,
    ) -> BookingRead:
        stmt = (
            select(Booking)
            .where(Booking.id == booking_id, Booking.agency_id == agency_id)
            .options(*BookingService._load_options())
        )
        booking = (await db.execute(stmt)).scalar_one_or_none()
        if not booking:
            raise NotFoundError("Booking not found")
        if customer_user_id is not None and (
            not booking.customer or booking.customer.user_id != customer_user_id
        ):
            raise NotFoundError("Booking not found")
        return BookingService._to_read(booking)

    @staticmethod
    async def list_bookings(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        status: BookingStatus | None = None,
        search: str | None = None,
        departure_id: uuid.UUID | None = None,
        package_id: uuid.UUID | None = None,
        customer_user_id: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[BookingRead]:
        await BookingService.expire_stale_holds(db, agency_id)

        query = (
            select(Booking)
            .where(Booking.agency_id == agency_id)
            .options(*BookingService._load_options())
        )
        if status:
            query = query.where(Booking.status == status)
        if departure_id:
            query = query.where(Booking.departure_id == departure_id)
        if package_id:
            query = query.where(Booking.package_id == package_id)
        if date_from:
            query = query.where(Booking.created_at >= date_from)
        if date_to:
            query = query.where(Booking.created_at <= date_to)
        if customer_user_id is not None:
            query = query.join(Customer, Booking.customer_id == Customer.id).where(
                Customer.user_id == customer_user_id
            )
        if search:
            term = f"%{search.strip()}%"
            query = query.join(Customer, Booking.customer_id == Customer.id).where(
                (Booking.booking_number.ilike(term))
                | (Customer.full_name.ilike(term))
                | (Customer.phone_normalized.ilike(term))
            )

        query = query.order_by(Booking.created_at.desc()).limit(limit).offset(offset)
        bookings = (await db.execute(query)).scalars().all()
        return [BookingService._to_read(b) for b in bookings]

    @staticmethod
    async def cancel_booking(
        db: AsyncSession,
        agency_id: uuid.UUID,
        booking_id: uuid.UUID,
        *,
        reason: str | None = None,
        actor_id: uuid.UUID | None = None,
        actor_name: str | None = None,
        customer_user_id: uuid.UUID | None = None,
    ) -> BookingRead:
        stmt = (
            select(Booking)
            .where(Booking.id == booking_id, Booking.agency_id == agency_id)
            .options(*BookingService._load_options())
        )
        booking = (await db.execute(stmt)).scalar_one_or_none()
        if not booking:
            raise NotFoundError("Booking not found")
        if customer_user_id is not None and (
            not booking.customer or booking.customer.user_id != customer_user_id
        ):
            raise NotFoundError("Booking not found")

        if booking.status not in (BookingStatus.PENDING_PAYMENT, BookingStatus.CONFIRMED):
            raise ConflictError(f"A {booking.status.value} booking cannot be cancelled")

        previous = booking.status
        booking.status = BookingStatus.CANCELLED
        booking.cancelled_at = datetime.now(UTC)
        booking.cancellation_reason = reason

        await BookingService._release_seats(
            db,
            booking,
            actor_id=actor_id,
            actor_name=actor_name,
            reason=reason,
        )
        await BookingService._add_event(
            db,
            booking,
            BookingEventType.CANCELLED,
            from_status=previous,
            to_status=BookingStatus.CANCELLED,
            actor_id=actor_id,
            actor_name=actor_name,
            note=reason,
        )
        await db.commit()
        return await BookingService.get_booking(db, agency_id, booking.id)

    @staticmethod
    async def expire_stale_holds(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        now: datetime | None = None,
    ) -> int:
        deadline = now or datetime.now(UTC)
        stmt = (
            select(Booking)
            .where(
                Booking.agency_id == agency_id,
                Booking.status == BookingStatus.PENDING_PAYMENT,
                Booking.hold_expires_at < deadline,
            )
            .options(*BookingService._load_options())
        )
        stale = (await db.execute(stmt)).scalars().all()
        if not stale:
            return 0

        for booking in stale:
            previous = booking.status
            booking.status = BookingStatus.EXPIRED
            await BookingService._release_seats(
                db, booking, reason="Payment hold expired"
            )
            await BookingService._add_event(
                db,
                booking,
                BookingEventType.EXPIRED,
                from_status=previous,
                to_status=BookingStatus.EXPIRED,
                note="Payment hold expired",
            )
        await db.commit()
        return len(stale)

    @staticmethod
    async def customer_booking_count(db: AsyncSession, customer_id: uuid.UUID) -> int:
        stmt = select(func.count(Booking.id)).where(Booking.customer_id == customer_id)
        return int((await db.execute(stmt)).scalar() or 0)
