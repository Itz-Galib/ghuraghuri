import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.enquiry import Enquiry
    from app.models.quotation import Quotation


class Customer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "customers"

    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agencies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_normalized: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    enquiries: Mapped[list["Enquiry"]] = relationship(
        "Enquiry",
        back_populates="customer",
        foreign_keys="Enquiry.customer_id",
    )
    quotations: Mapped[list["Quotation"]] = relationship(
        "Quotation",
        back_populates="customer",
    )

    __table_args__ = (
        Index("ix_customers_agency_phone", "agency_id", "phone_normalized"),
        Index("ix_customers_agency_email", "agency_id", "email"),
    )
