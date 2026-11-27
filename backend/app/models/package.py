import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.departure import Departure
    from app.models.itinerary_day import ItineraryDay
    from app.models.package_image import PackageImage
    from app.models.package_inclusion import PackageExclusion, PackageInclusion


class PackageStatus(enum.StrEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class Package(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "packages"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    destination: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    category: Mapped[str | None] = mapped_column(
        String(80), nullable=True, default="TOUR", server_default="TOUR"
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    advance_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    advance_percentage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="BDT", nullable=False)

    booking_policy: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_policy: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[PackageStatus] = mapped_column(
        Enum(PackageStatus, name="package_status_enum"),
        default=PackageStatus.DRAFT,
        index=True,
        nullable=False,
    )

    images: Mapped[list["PackageImage"]] = relationship(
        "PackageImage",
        back_populates="package",
        cascade="all, delete-orphan",
        order_by="PackageImage.sort_order",
    )
    itinerary_days: Mapped[list["ItineraryDay"]] = relationship(
        "ItineraryDay",
        back_populates="package",
        cascade="all, delete-orphan",
        order_by="ItineraryDay.day_number",
    )
    inclusions: Mapped[list["PackageInclusion"]] = relationship(
        "PackageInclusion",
        back_populates="package",
        cascade="all, delete-orphan",
        order_by="PackageInclusion.sort_order",
    )
    exclusions: Mapped[list["PackageExclusion"]] = relationship(
        "PackageExclusion",
        back_populates="package",
        cascade="all, delete-orphan",
        order_by="PackageExclusion.sort_order",
    )
    departures: Mapped[list["Departure"]] = relationship(
        "Departure",
        back_populates="package",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_packages_agency_slug", "agency_id", "slug", unique=True),
        Index("ix_packages_agency_status", "agency_id", "status"),
        Index("ix_packages_public_destination", "agency_id", "status", "destination"),
        Index("ix_packages_public_category", "agency_id", "status", "category"),
        Index("ix_packages_public_published", "agency_id", "status", "published_at"),
        Index(
            "ix_packages_public_final_price",
            "agency_id",
            "status",
            base_price - discount,
        ),
    )
