import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.departure import Departure
    from app.models.enquiry_note import EnquiryNote
    from app.models.package import Package
    from app.models.quotation import Quotation


class EnquirySource(enum.StrEnum):
    WEBSITE = "WEBSITE"
    PHONE = "PHONE"
    WALK_IN = "WALK_IN"
    REFERRAL = "REFERRAL"
    OTHER = "OTHER"


class EnquiryStatus(enum.StrEnum):
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    QUOTATION_SENT = "QUOTATION_SENT"
    FOLLOW_UP = "FOLLOW_UP"
    CONVERTED = "CONVERTED"
    LOST = "LOST"
    CLOSED = "CLOSED"


class Enquiry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "enquiries"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    package_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("packages.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    departure_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departures.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )

    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_normalized: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    travellers: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    source: Mapped[EnquirySource] = mapped_column(
        Enum(EnquirySource, name="enquiry_source_enum"),
        default=EnquirySource.WEBSITE,
        nullable=False,
    )
    status: Mapped[EnquiryStatus] = mapped_column(
        Enum(EnquiryStatus, name="enquiry_status_enum"),
        default=EnquiryStatus.NEW,
        index=True,
        nullable=False,
    )
    follow_up_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    preferred_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    possible_match_customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
    )

    customer: Mapped["Customer | None"] = relationship(
        "Customer",
        foreign_keys=[customer_id],
        back_populates="enquiries",
    )
    possible_match_customer: Mapped["Customer | None"] = relationship(
        "Customer",
        foreign_keys=[possible_match_customer_id],
    )
    package: Mapped["Package | None"] = relationship("Package")
    departure: Mapped["Departure | None"] = relationship("Departure")

    notes_history: Mapped[list["EnquiryNote"]] = relationship(
        "EnquiryNote",
        back_populates="enquiry",
        cascade="all, delete-orphan",
        order_by="EnquiryNote.created_at.desc()",
    )
    quotations: Mapped[list["Quotation"]] = relationship(
        "Quotation",
        back_populates="enquiry",
    )

    __table_args__ = (
        Index("ix_enquiries_agency_status", "agency_id", "status"),
        Index("ix_enquiries_agency_created", "agency_id", "created_at"),
    )
