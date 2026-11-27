import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.booking import BookingRead
from app.schemas.enquiry import EnquiryRead


class CustomerBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_normalized: str | None = None
    email: EmailStr | None = None
    notes: str | None = None


class CustomerCreate(CustomerBase):
    user_id: uuid.UUID | None = None


class CustomerUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    phone_normalized: str | None = None
    email: EmailStr | None = None
    notes: str | None = None


class CustomerRead(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    user_id: uuid.UUID | None = None


class CustomerDetailRead(CustomerRead):
    enquiries_count: int = 0
    bookings_count: int = 0
    quotations_count: int = 0
    enquiries: list[EnquiryRead] = []
    bookings: list[BookingRead] = []
