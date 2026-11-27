import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.package import Package


class PackageInclusion(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "package_inclusions"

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
    item: Mapped[str] = mapped_column(String(500), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    package: Mapped["Package"] = relationship("Package", back_populates="inclusions")

    __table_args__ = (Index("ix_package_inclusions_package_sort", "package_id", "sort_order"),)


class PackageExclusion(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "package_exclusions"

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
    item: Mapped[str] = mapped_column(String(500), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    package: Mapped["Package"] = relationship("Package", back_populates="exclusions")

    __table_args__ = (Index("ix_package_exclusions_package_sort", "package_id", "sort_order"),)
