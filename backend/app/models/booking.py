import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enquiry import EnquirySource

if TYPE_CHECKING:
    from app.models.booking_event import BookingEvent
    from app.models.customer import Customer
    from app.models.departure import Departure
    from app.models.package import Package
    from app.models.payment import Payment


class BookingStatus(enum.StrEnum):
    PENDING_PAYMENT = "PENDING_PAYMENT"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    COMPLETED = "COMPLETED"


class Booking(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "bookings"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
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
    quotation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotations.id", ondelete="SET NULL"),
        nullable=True,
    )
    enquiry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enquiries.id", ondelete="SET NULL"),
        nullable=True,
    )

    booking_number: Mapped[str] = mapped_column(String(50), nullable=False)
    travellers: Mapped[int] = mapped_column(Integer, nullable=False)

    # Price snapshot so later package edits never change existing bookings
    price_per_traveller: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    advance_required: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )

    hold_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status_enum"),
        default=BookingStatus.PENDING_PAYMENT,
        index=True,
        nullable=False,
    )
    source: Mapped[EnquirySource] = mapped_column(
        Enum(EnquirySource, name="enquiry_source_enum"),
        default=EnquirySource.WEBSITE,
        nullable=False,
    )
    seats_released: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    customer: Mapped["Customer"] = relationship("Customer")
    package: Mapped["Package | None"] = relationship("Package")
    departure: Mapped["Departure | None"] = relationship("Departure")
    payments: Mapped[list["Payment"]] = relationship(
        "Payment",
        back_populates="booking",
        order_by="Payment.created_at.desc()",
        cascade="all, delete-orphan",
    )
    events: Mapped[list["BookingEvent"]] = relationship(
        "BookingEvent",
        back_populates="booking",
        order_by="BookingEvent.created_at.asc()",
        cascade="all, delete-orphan",
    )

    @property
    def balance_due(self) -> Decimal:
        return max(Decimal("0.00"), self.total_amount - self.amount_paid)

    __table_args__ = (
        Index("ix_bookings_agency_number", "agency_id", "booking_number", unique=True),
        Index("ix_bookings_agency_status", "agency_id", "status"),
        Index("ix_bookings_agency_created", "agency_id", "created_at"),
        Index("ix_bookings_customer_status", "customer_id", "status"),
        Index(
            "uq_bookings_quotation_id",
            "quotation_id",
            unique=True,
            postgresql_where=text("quotation_id IS NOT NULL"),
        ),
        Index(
            "uq_bookings_enquiry_id",
            "enquiry_id",
            unique=True,
            postgresql_where=text("enquiry_id IS NOT NULL"),
        ),
        Index(
            "uq_bookings_agency_idempotency",
            "agency_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )
