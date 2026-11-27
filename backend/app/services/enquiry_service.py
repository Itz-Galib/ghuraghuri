import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ConflictError, NotFoundError
from app.core.phone import normalize_phone_bd
from app.models.customer import Customer
from app.models.enquiry import Enquiry, EnquirySource, EnquiryStatus
from app.models.enquiry_note import EnquiryNote
from app.schemas.enquiry import (
    EnquiryCreateManual,
    EnquiryCreatePublic,
    EnquiryNoteRead,
    EnquiryRead,
)
from app.services.customer_service import CustomerService


class EnquiryService:
    ALLOWED_TRANSITIONS: dict[EnquiryStatus, set[EnquiryStatus]] = {
        EnquiryStatus.NEW: {EnquiryStatus.CONTACTED, EnquiryStatus.CLOSED},
        EnquiryStatus.CONTACTED: {
            EnquiryStatus.QUOTATION_SENT,
            EnquiryStatus.FOLLOW_UP,
            EnquiryStatus.LOST,
        },
        EnquiryStatus.QUOTATION_SENT: {
            EnquiryStatus.FOLLOW_UP,
            EnquiryStatus.CONVERTED,
            EnquiryStatus.LOST,
        },
        EnquiryStatus.FOLLOW_UP: {
            EnquiryStatus.QUOTATION_SENT,
            EnquiryStatus.CONVERTED,
            EnquiryStatus.LOST,
        },
        EnquiryStatus.CONVERTED: set(),
        EnquiryStatus.LOST: {EnquiryStatus.CLOSED},
        EnquiryStatus.CLOSED: set(),
    }

    @staticmethod
    def _to_read(enquiry: Enquiry) -> EnquiryRead:
        return EnquiryRead(
            id=enquiry.id,
            agency_id=enquiry.agency_id,
            customer_id=enquiry.customer_id,
            customer_name=enquiry.customer_name,
            phone_normalized=enquiry.phone_normalized,
            email=enquiry.email,
            travellers=enquiry.travellers,
            notes=enquiry.notes,
            source=enquiry.source,
            status=enquiry.status,
            follow_up_date=enquiry.follow_up_date,
            preferred_date=enquiry.preferred_date,
            package_id=enquiry.package_id,
            package_title=enquiry.package.title if enquiry.package else None,
            departure_id=enquiry.departure_id,
            possible_match_customer_id=enquiry.possible_match_customer_id,
            possible_match_customer_name=(
                enquiry.possible_match_customer.full_name
                if enquiry.possible_match_customer
                else None
            ),
            created_at=enquiry.created_at,
            notes_history=[
                EnquiryNoteRead(
                    id=n.id,
                    author_name=n.author_name,
                    note_text=n.note_text,
                    created_at=n.created_at,
                )
                for n in enquiry.notes_history
            ],
        )

    @staticmethod
    async def create_enquiry(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: EnquiryCreatePublic | EnquiryCreateManual,
        source: EnquirySource = EnquirySource.WEBSITE,
    ) -> EnquiryRead:
        phone_norm = normalize_phone_bd(payload.phone)

        # Match or find customer
        attached_customer, possible_match = await CustomerService.match_or_find_customer(
            db,
            agency_id=agency_id,
            name=payload.customer_name,
            phone=phone_norm,
            email=payload.email,
        )

        enquiry = Enquiry(
            agency_id=agency_id,
            customer_id=attached_customer.id if attached_customer else None,
            possible_match_customer_id=possible_match.id if possible_match else None,
            customer_name=payload.customer_name.strip(),
            phone_normalized=phone_norm,
            email=payload.email.lower().strip() if payload.email else None,
            travellers=payload.travellers,
            notes=payload.notes,
            package_id=payload.package_id,
            departure_id=payload.departure_id,
            source=source,
            status=EnquiryStatus.NEW,
            follow_up_date=(getattr(payload, "follow_up_date", None)),
            preferred_date=payload.preferred_date,
        )
        db.add(enquiry)
        await db.commit()

        return await EnquiryService.get_enquiry(db, agency_id, enquiry.id)

    @staticmethod
    async def get_enquiry(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID,
    ) -> EnquiryRead:
        stmt = (
            select(Enquiry)
            .where(Enquiry.id == enquiry_id, Enquiry.agency_id == agency_id)
            .options(
                selectinload(Enquiry.package),
                selectinload(Enquiry.departure),
                selectinload(Enquiry.possible_match_customer),
                selectinload(Enquiry.notes_history),
            )
        )
        res = await db.execute(stmt)
        enquiry = res.scalar_one_or_none()
        if not enquiry:
            raise NotFoundError("Enquiry not found")

        return EnquiryService._to_read(enquiry)

    @staticmethod
    async def list_enquiries(
        db: AsyncSession,
        agency_id: uuid.UUID,
        status: EnquiryStatus | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[EnquiryRead]:
        query = (
            select(Enquiry)
            .where(Enquiry.agency_id == agency_id)
            .options(
                selectinload(Enquiry.package),
                selectinload(Enquiry.departure),
                selectinload(Enquiry.possible_match_customer),
                selectinload(Enquiry.notes_history),
            )
        )
        if status:
            query = query.where(Enquiry.status == status)
        if search:
            query = query.where(
                (Enquiry.customer_name.ilike(f"%{search.strip()}%"))
                | (Enquiry.phone_normalized.ilike(f"%{search.strip()}%"))
                | (Enquiry.email.ilike(f"%{search.strip()}%"))
            )

        query = query.order_by(Enquiry.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        enquiries = result.scalars().all()

        return [EnquiryService._to_read(e) for e in enquiries]

    @staticmethod
    async def update_status(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID,
        new_status: EnquiryStatus,
    ) -> EnquiryRead:
        stmt = select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.agency_id == agency_id)
        res = await db.execute(stmt)
        enquiry = res.scalar_one_or_none()
        if not enquiry:
            raise NotFoundError("Enquiry not found")

        # AGENTS.md rule: "invalid transitions return 409"
        allowed = EnquiryService.ALLOWED_TRANSITIONS.get(enquiry.status, set())
        if new_status not in allowed:
            raise ConflictError(f"Invalid status transition from {enquiry.status} to {new_status}")

        enquiry.status = new_status
        await db.commit()
        return await EnquiryService.get_enquiry(db, agency_id, enquiry.id)

    @staticmethod
    async def set_follow_up_date(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID,
        follow_up_date: datetime | None,
    ) -> EnquiryRead:
        stmt = select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.agency_id == agency_id)
        enquiry = (await db.execute(stmt)).scalar_one_or_none()
        if not enquiry:
            raise NotFoundError("Enquiry not found")
        enquiry.follow_up_date = follow_up_date
        await db.commit()
        return await EnquiryService.get_enquiry(db, agency_id, enquiry_id)

    @staticmethod
    async def add_note(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID,
        author_id: uuid.UUID | None,
        author_name: str,
        note_text: str,
    ) -> EnquiryNoteRead:
        stmt = select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.agency_id == agency_id)
        if not (await db.execute(stmt)).scalar_one_or_none():
            raise NotFoundError("Enquiry not found")

        note = EnquiryNote(
            agency_id=agency_id,
            enquiry_id=enquiry_id,
            author_id=author_id,
            author_name=author_name,
            note_text=note_text.strip(),
        )
        db.add(note)
        await db.commit()
        await db.refresh(note)

        return EnquiryNoteRead.model_validate(note)

    @staticmethod
    async def confirm_match(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID,
        confirm: bool,
    ) -> EnquiryRead:
        stmt = select(Enquiry).where(Enquiry.id == enquiry_id, Enquiry.agency_id == agency_id)
        enquiry = (await db.execute(stmt)).scalar_one_or_none()
        if not enquiry:
            raise NotFoundError("Enquiry not found")

        if confirm and enquiry.possible_match_customer_id:
            # Attach to existing customer
            enquiry.customer_id = enquiry.possible_match_customer_id
            enquiry.possible_match_customer_id = None
        else:
            # Create a brand new customer
            new_cust = Customer(
                agency_id=agency_id,
                full_name=enquiry.customer_name,
                phone_normalized=enquiry.phone_normalized,
                email=enquiry.email,
            )
            db.add(new_cust)
            await db.flush()
            enquiry.customer_id = new_cust.id
            enquiry.possible_match_customer_id = None

        await db.commit()
        return await EnquiryService.get_enquiry(db, agency_id, enquiry.id)
