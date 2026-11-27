import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models.booking import BookingStatus
from app.models.booking_event import BookingEventType
from app.models.enquiry import EnquirySource
from app.models.payment import PaymentMethod, PaymentStatus
from app.schemas.common import Money


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    booking_id: uuid.UUID
    booking_number: str | None = None
    customer_name: str | None = None
    method: PaymentMethod
    amount: Money
    transaction_reference: str | None = None
    sender_number: str | None = None
    status: PaymentStatus
    rejection_reason: str | None = None
    verified_by: uuid.UUID | None = None
    verified_at: datetime | None = None
    proof_image_key: str | None = None
    notes: str | None = None
    created_at: datetime


class BookingEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: BookingEventType
    from_status: str | None = None
    to_status: str | None = None
    actor_name: str | None = None
    note: str | None = None
    created_at: datetime


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    booking_number: str
    customer_id: uuid.UUID
    customer_name: str | None = None
    customer_phone: str | None = None
    customer_email: str | None = None
    package_id: uuid.UUID | None = None
    package_title: str | None = None
    departure_id: uuid.UUID | None = None
    departure_date: date | None = None
    return_date: date | None = None
    quotation_id: uuid.UUID | None = None
    enquiry_id: uuid.UUID | None = None
    travellers: int
    price_per_traveller: Money
    discount: Money
    total_amount: Money
    advance_required: Money
    amount_paid: Money
    balance_due: Money
    hold_expires_at: datetime
    status: BookingStatus
    source: EnquirySource
    seats_released: bool
    notes: str | None = None
    cancellation_reason: str | None = None
    cancelled_at: datetime | None = None
    created_at: datetime
    payments: list[PaymentRead] = []
    events: list[BookingEventRead] = []


class CustomerBookingCreate(BaseModel):
    departure_id: uuid.UUID
    travellers: int = Field(ge=1)
    notes: str | None = None


class OwnerBookingCreate(BaseModel):
    customer_id: uuid.UUID | None = None
    customer_name: str | None = Field(default=None, min_length=2, max_length=255)
    phone: str | None = None
    email: EmailStr | None = None
    departure_id: uuid.UUID | None = None
    travellers: int | None = Field(default=None, ge=1)
    price_per_traveller: Decimal | None = Field(default=None, ge=0)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0)
    advance_required: Decimal | None = Field(default=None, ge=0)
    quotation_id: uuid.UUID | None = None
    enquiry_id: uuid.UUID | None = None
    source: EnquirySource = EnquirySource.PHONE
    notes: str | None = None

    @model_validator(mode="after")
    def _require_customer(self) -> "OwnerBookingCreate":
        # When converting from a quotation the service resolves the customer itself;
        # when editing/creating manually an explicit customer is mandatory.
        if not self.customer_id and not self.customer_name and self.quotation_id is None:
            raise ValueError("Either customer_id or customer_name is required")
        return self


class BookingCancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class PaymentCreate(BaseModel):
    method: PaymentMethod
    amount: Decimal = Field(gt=0)
    transaction_reference: str | None = Field(default=None, max_length=255)
    sender_number: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=1000)


class ManualPaymentCreate(PaymentCreate):
    pass


class PaymentRejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)
