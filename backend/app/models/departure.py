import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Index, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.package import Package


class DepartureStatus(enum.StrEnum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class Departure(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "departures"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    package_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("packages.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[date] = mapped_column(Date, nullable=False)
    booking_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    seats_booked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    status: Mapped[DepartureStatus] = mapped_column(
        Enum(DepartureStatus, name="departure_status_enum"),
        default=DepartureStatus.OPEN,
        index=True,
        nullable=False,
    )
    price_override: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)

    package: Mapped["Package"] = relationship("Package", back_populates="departures")

    @property
    def available_seats(self) -> int:
        return max(0, self.capacity - self.seats_booked)

    __table_args__ = (
        CheckConstraint("capacity > 0", name="chk_departure_capacity_positive"),
        CheckConstraint(
            "seats_booked >= 0 AND seats_booked <= capacity",
            name="chk_departure_seats_booked_range",
        ),
        Index("ix_departures_package_date", "package_id", "departure_date"),
        Index("ix_departures_agency_status", "agency_id", "status"),
    )
