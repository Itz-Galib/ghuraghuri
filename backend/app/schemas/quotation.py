import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.quotation import QuotationStatus
from app.schemas.common import Money


class QuotationBase(BaseModel):
    travellers: int = Field(ge=1)
    price_per_traveller: Money = Field(ge=0)
    discount: Money = Field(default=Decimal("0.00"), ge=0)
    advance_required: Money = Field(ge=0)
    valid_until: datetime
    notes_terms: str | None = None


class QuotationCreate(QuotationBase):
    enquiry_id: uuid.UUID
    package_id: uuid.UUID
    departure_id: uuid.UUID | None = None


class QuotationUpdate(BaseModel):
    travellers: int | None = Field(default=None, ge=1)
    price_per_traveller: Money | None = Field(default=None, ge=0)
    discount: Money | None = Field(default=None, ge=0)
    advance_required: Money | None = Field(default=None, ge=0)
    valid_until: datetime | None = None
    notes_terms: str | None = None


class QuotationRead(QuotationBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    enquiry_id: uuid.UUID
    customer_id: uuid.UUID
    customer_name: str | None = None
    package_id: uuid.UUID
    package_title: str | None = None
    departure_id: uuid.UUID | None = None
    quotation_number: str
    version: int
    total: Money
    status: QuotationStatus
    created_at: datetime
