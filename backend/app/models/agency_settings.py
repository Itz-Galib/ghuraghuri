import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.agency import Agency


class AgencySettings(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agency_settings"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    agency_name: Mapped[str] = mapped_column(
        String(255), default="GhuraGhuri Travel Desk", nullable=False
    )
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    default_currency: Mapped[str] = mapped_column(String(10), default="BDT", nullable=False)
    payment_instructions: Mapped[str | None] = mapped_column(
        Text,
        default=(
            "Please send advance payments via bKash/Nagad Merchant number: "
            "01700000000 or Bank Transfer."
        ),
        nullable=True,
    )

    agency: Mapped["Agency"] = relationship("Agency", back_populates="settings")
