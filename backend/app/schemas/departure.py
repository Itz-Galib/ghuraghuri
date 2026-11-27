import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.departure import DepartureStatus
from app.schemas.common import Money


class DepartureBase(BaseModel):
    departure_date: date
    return_date: date
    booking_deadline: datetime
    capacity: int = Field(gt=0)
    price_override: Money | None = Field(default=None, ge=0)


class DepartureCreate(DepartureBase):
    package_id: uuid.UUID


class DepartureUpdate(BaseModel):
    departure_date: date | None = None
    return_date: date | None = None
    booking_deadline: datetime | None = None
    capacity: int | None = Field(default=None, gt=0)
    price_override: Money | None = Field(default=None, ge=0)


class DepartureStatusUpdate(BaseModel):
    status: DepartureStatus


class DepartureRead(DepartureBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    package_id: uuid.UUID
    seats_booked: int
    available_seats: int
    status: DepartureStatus
    package_title: str | None = None
