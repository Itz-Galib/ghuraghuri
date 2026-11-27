import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AgencySettingsBase(BaseModel):
    agency_name: str = Field(min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    logo_url: str | None = None
    default_currency: str = Field(default="BDT", max_length=10)
    payment_instructions: str | None = None


class AgencySettingsUpdate(BaseModel):
    agency_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    logo_url: str | None = None
    default_currency: str | None = Field(default=None, max_length=10)
    payment_instructions: str | None = None


class AgencySettingsRead(AgencySettingsBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
