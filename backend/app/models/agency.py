from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.agency_settings import AgencySettings
    from app.models.user import User


class Agency(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agencies"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)

    users: Mapped[list["User"]] = relationship(
        "User", back_populates="agency", cascade="all, delete-orphan"
    )
    settings: Mapped["AgencySettings"] = relationship(
        "AgencySettings", back_populates="agency", uselist=False, cascade="all, delete-orphan"
    )
