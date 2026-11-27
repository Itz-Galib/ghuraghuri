import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.core.phone import normalize_phone_bd
from app.models.booking import Booking
from app.models.customer import Customer
from app.models.enquiry import Enquiry
from app.models.quotation import Quotation
from app.schemas.booking import BookingRead
from app.schemas.customer import CustomerCreate, CustomerDetailRead, CustomerRead
from app.schemas.enquiry import EnquiryRead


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
    async def get_customer(
        db: AsyncSession,
        agency_id: uuid.UUID,
        customer_id: uuid.UUID,
    ) -> CustomerDetailRead:
        stmt = select(Customer).where(Customer.id == customer_id, Customer.agency_id == agency_id)
        customer = (await db.execute(stmt)).scalar_one_or_none()
        if not customer:
            raise NotFoundError("Customer not found")

        # Counts
        enq_stmt = select(func.count(Enquiry.id)).where(Enquiry.customer_id == customer_id)
        enq_count = (await db.execute(enq_stmt)).scalar() or 0

        quot_stmt = select(func.count(Quotation.id)).where(Quotation.customer_id == customer_id)
        quot_count = (await db.execute(quot_stmt)).scalar() or 0

        book_stmt = select(func.count(Booking.id)).where(Booking.customer_id == customer_id)
        book_count = (await db.execute(book_stmt)).scalar() or 0

        enquiry_rows = (
            (
                await db.execute(
                    select(Enquiry)
                    .where(Enquiry.customer_id == customer_id)
                    .order_by(Enquiry.created_at.desc())
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
        booking_rows = (
            (
                await db.execute(
                    select(Booking)
                    .where(Booking.customer_id == customer_id)
                    .order_by(Booking.created_at.desc())
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )

        detail = CustomerDetailRead.model_validate(customer)
        detail.enquiries_count = enq_count
        detail.quotations_count = quot_count
        detail.bookings_count = book_count
        detail.enquiries = [EnquiryRead.model_validate(row) for row in enquiry_rows]
        detail.bookings = [BookingRead.model_validate(row) for row in booking_rows]
        return detail
