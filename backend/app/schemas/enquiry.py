import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enquiry import EnquirySource, EnquiryStatus


class EnquiryNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    author_name: str
    note_text: str
    created_at: datetime


class EnquiryNoteCreate(BaseModel):
    note_text: str = Field(min_length=1)


class EnquiryCreatePublic(BaseModel):
    customer_name: str = Field(min_length=2, max_length=255)
    phone: str = Field(min_length=8, max_length=50)
    email: EmailStr | None = None
    package_id: uuid.UUID | None = None
    departure_id: uuid.UUID | None = None
    travellers: int = Field(default=1, ge=1)
    preferred_date: datetime | None = None
    notes: str | None = None


class EnquiryCreateManual(EnquiryCreatePublic):
    source: EnquirySource = EnquirySource.PHONE
    follow_up_date: datetime | None = None


class EnquiryStatusUpdate(BaseModel):
    status: EnquiryStatus


class EnquiryFollowUpUpdate(BaseModel):
    follow_up_date: datetime | None = None


class EnquiryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    customer_id: uuid.UUID | None = None
    customer_name: str
    phone_normalized: str | None = None
    email: str | None = None
    travellers: int
    notes: str | None = None
    source: EnquirySource
    status: EnquiryStatus
    follow_up_date: datetime | None = None
    preferred_date: datetime | None = None
    package_id: uuid.UUID | None = None
    package_title: str | None = None
    departure_id: uuid.UUID | None = None
    possible_match_customer_id: uuid.UUID | None = None
    possible_match_customer_name: str | None = None
    created_at: datetime
    notes_history: list[EnquiryNoteRead] = []
