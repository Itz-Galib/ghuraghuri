import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError
from app.core.phone import normalize_phone_bd
from app.models.booking import Booking
from app.models.customer import Customer
from app.models.enquiry import Enquiry
from app.models.quotation import Quotation
from app.schemas.customer import CustomerCreate, CustomerDetailRead, CustomerRead


class CustomerService:
    @staticmethod
    def _is_name_compatible(existing_name: str, new_name: str) -> bool:
        """Determines if two customer names are materially compatible or differ."""
        s1 = set(existing_name.lower().split())
        s2 = set(new_name.lower().split())
        # If there is common significant name token (excluding Mr/Ms/Md/etc.)
        ignored = {"md", "md.", "mr", "mr.", "ms", "ms.", "mrs", "mrs.", "dr", "dr."}
        meaningful_s1 = s1 - ignored
        meaningful_s2 = s2 - ignored
        if not meaningful_s1 or not meaningful_s2:
            return True
        return len(meaningful_s1.intersection(meaningful_s2)) > 0

    @staticmethod
    async def match_or_find_customer(
        db: AsyncSession,
        agency_id: uuid.UUID,
        name: str,
        phone: str | None,
        email: str | None = None,
    ) -> tuple[Customer | None, Customer | None]:
        """Returns tuple (attached_customer, possible_match_customer).

        If attached_customer is None, possible_match_customer is populated for owner review.
        If neither matches, creates a new customer.
        """
        phone_norm = normalize_phone_bd(phone)
        matched: Customer | None = None

        if phone_norm:
            stmt = (
                select(Customer)
                .where(
                    Customer.agency_id == agency_id,
                    Customer.phone_normalized == phone_norm,
                )
                .order_by(Customer.created_at.desc())
            )
            matched = (await db.execute(stmt)).scalars().first()

        if not matched and email:
            stmt = (
                select(Customer)
                .where(
                    Customer.agency_id == agency_id,
                    func.lower(Customer.email) == email.lower().strip(),
                )
                .order_by(Customer.created_at.desc())
            )
            matched = (await db.execute(stmt)).scalars().first()

        if matched:
            # Check name similarity
            if CustomerService._is_name_compatible(matched.full_name, name):
                return matched, None
            else:
                # Name differs materially; return as possible match
                return None, matched

        # No match found, create new customer
        new_customer = Customer(
            agency_id=agency_id,
            full_name=name.strip(),
            phone_normalized=phone_norm,
            email=email.lower().strip() if email else None,
        )
        db.add(new_customer)
        await db.flush()
        return new_customer, None

    @staticmethod
    async def create_customer(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: CustomerCreate,
    ) -> CustomerRead:
        phone_norm = normalize_phone_bd(payload.phone_normalized)
        customer = Customer(
            agency_id=agency_id,
            full_name=payload.full_name.strip(),
            phone_normalized=phone_norm,
            email=payload.email.lower().strip() if payload.email else None,
            user_id=payload.user_id,
            notes=payload.notes,
        )
        db.add(customer)
        await db.commit()
        await db.refresh(customer)
        return CustomerRead.model_validate(customer)

    @staticmethod
    async def list_customers(
        db: AsyncSession,
        agency_id: uuid.UUID,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CustomerRead]:
        query = select(Customer).where(Customer.agency_id == agency_id)
        if search:
            query = query.where(
                (Customer.full_name.ilike(f"%{search.strip()}%"))
                | (Customer.phone_normalized.ilike(f"%{search.strip()}%"))
                | (Customer.email.ilike(f"%{search.strip()}%"))
            )
        query = query.order_by(Customer.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        return [CustomerRead.model_validate(c) for c in result.scalars().all()]

    @staticmethod
    def _enquiry_loaders() -> tuple[Any, ...]:
        return (
            selectinload(Enquiry.package),
            selectinload(Enquiry.departure),
            selectinload(Enquiry.possible_match_customer),
            selectinload(Enquiry.notes_history),
        )

    @staticmethod
    async def _count(
        db: AsyncSession, model: Any, agency_id: uuid.UUID, customer_id: uuid.UUID
    ) -> int:
        stmt = select(func.count(model.id)).where(
            model.agency_id == agency_id,
            model.customer_id == customer_id,
        )
        return int((await db.execute(stmt)).scalar() or 0)

    @staticmethod
    async def get_customer(
        db: AsyncSession,
        agency_id: uuid.UUID,
        customer_id: uuid.UUID,
    ) -> CustomerDetailRead:
        # Local imports avoid circular service imports at module load time.
        from app.services.booking_service import BookingService
        from app.services.enquiry_service import EnquiryService

        stmt = (
            select(Customer)
            .where(Customer.id == customer_id, Customer.agency_id == agency_id)
            .options(
                selectinload(Customer.enquiries).options(*CustomerService._enquiry_loaders())
            )
        )
        customer = (await db.execute(stmt)).scalar_one_or_none()
        if not customer:
            raise NotFoundError("Customer not found")

        enquiries_count = await CustomerService._count(db, Enquiry, agency_id, customer_id)
        quotations_count = await CustomerService._count(db, Quotation, agency_id, customer_id)
        bookings_count = await CustomerService._count(db, Booking, agency_id, customer_id)

        enquiry_stmt = (
            select(Enquiry)
            .where(Enquiry.agency_id == agency_id, Enquiry.customer_id == customer_id)
            .options(*CustomerService._enquiry_loaders())
            .order_by(Enquiry.created_at.desc())
            .limit(50)
        )
        enquiry_rows = (await db.execute(enquiry_stmt)).scalars().all()

        booking_stmt = (
            select(Booking)
            .where(Booking.agency_id == agency_id, Booking.customer_id == customer_id)
            .options(*BookingService._load_options())
            .order_by(Booking.created_at.desc())
            .limit(50)
        )
        booking_rows = (await db.execute(booking_stmt)).scalars().all()

        return CustomerDetailRead(
            id=customer.id,
            agency_id=customer.agency_id,
            user_id=customer.user_id,
            full_name=customer.full_name,
            phone_normalized=customer.phone_normalized,
            email=customer.email,
            notes=customer.notes,
            enquiries_count=enquiries_count,
            quotations_count=quotations_count,
            bookings_count=bookings_count,
            enquiries=[EnquiryService._to_read(row) for row in enquiry_rows],
            bookings=[BookingService._to_read(row) for row in booking_rows],
        )
