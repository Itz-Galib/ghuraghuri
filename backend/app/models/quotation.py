import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.departure import Departure
    from app.models.enquiry import Enquiry
    from app.models.package import Package


class QuotationStatus(enum.StrEnum):
    DRAFT = "DRAFT"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class Quotation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "quotations"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    enquiry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enquiries.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    package_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("packages.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    departure_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departures.id", ondelete="SET NULL"),
        nullable=True,
    )

    quotation_number: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    travellers: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    price_per_traveller: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    advance_required: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes_terms: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[QuotationStatus] = mapped_column(
        Enum(QuotationStatus, name="quotation_status_enum"),
        default=QuotationStatus.DRAFT,
        index=True,
        nullable=False,
    )

    enquiry: Mapped["Enquiry"] = relationship("Enquiry", back_populates="quotations")
    customer: Mapped["Customer"] = relationship("Customer", back_populates="quotations")
    package: Mapped["Package"] = relationship("Package")
    departure: Mapped["Departure | None"] = relationship("Departure")

    __table_args__ = (
        Index("ix_quotations_agency_number", "agency_id", "quotation_number"),
        Index("ix_quotations_enquiry_version", "enquiry_id", "version", unique=True),
    )
