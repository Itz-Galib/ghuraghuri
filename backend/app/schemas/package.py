import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models.package import PackageStatus
from app.schemas.common import Money


class ItineraryDayBase(BaseModel):
    day_number: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1)
    accommodation: str | None = None
    meals: str | None = None
    sort_order: int = 0


class ItineraryDayCreate(ItineraryDayBase):
    pass


class ItineraryDayRead(ItineraryDayBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class PackageInclusionBase(BaseModel):
    item: str = Field(min_length=1, max_length=500)
    sort_order: int = 0


class PackageInclusionCreate(PackageInclusionBase):
    pass


class PackageInclusionRead(PackageInclusionBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class PackageExclusionBase(BaseModel):
    item: str = Field(min_length=1, max_length=500)
    sort_order: int = 0


class PackageExclusionCreate(PackageExclusionBase):
    pass


class PackageExclusionRead(PackageExclusionBase):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class PackageImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    storage_key: str
    url: str | None = None
    caption: str | None = None
    sort_order: int = 0
    is_cover: bool = False


class PublicPackageSort(StrEnum):
    NEWEST = "newest"
    OLDEST = "oldest"
    PRICE_LOW_HIGH = "price_low_high"
    PRICE_HIGH_LOW = "price_high_low"
    DEPARTING_SOONEST = "departing_soonest"


class PackageBase(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=255)
    destination: str = Field(min_length=2, max_length=255)
    category: str | None = Field(default="TOUR", max_length=80)
    description: str | None = None
    base_price: Money = Field(ge=0)
    discount: Money = Field(default=Decimal("0.00"), ge=0)
    advance_amount: Money | None = Field(default=None, ge=0)
    advance_percentage: int | None = Field(default=None, ge=0, le=100)
    currency: str = Field(default="BDT", max_length=10)
    booking_policy: str | None = None
    cancellation_policy: str | None = None


class PackageCreate(PackageBase):
    itinerary_days: list[ItineraryDayCreate] = []
    inclusions: list[PackageInclusionCreate] = []
    exclusions: list[PackageExclusionCreate] = []


class PackageUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    slug: str | None = Field(default=None, min_length=2, max_length=255)
    destination: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = Field(default=None, max_length=80)
    description: str | None = None
    base_price: Money | None = Field(default=None, ge=0)
    discount: Money | None = Field(default=None, ge=0)
    advance_amount: Money | None = Field(default=None, ge=0)
    advance_percentage: int | None = Field(default=None, ge=0, le=100)
    currency: str | None = Field(default=None, max_length=10)
    booking_policy: str | None = None
    cancellation_policy: str | None = None
    itinerary_days: list[ItineraryDayCreate] | None = None
    inclusions: list[PackageInclusionCreate] | None = None
    exclusions: list[PackageExclusionCreate] | None = None


class PackageListRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    slug: str
    destination: str
    category: str | None = None
    base_price: Money
    discount: Money
    final_price: Money
    currency: str
    status: PackageStatus
    cover_image_url: str | None = None
    duration_days: int = 1
    published_at: datetime | None = None
    is_new: bool = False
    next_departure_date: date | None = None


class PackageListPage(BaseModel):
    items: list[PackageListRead]
    total: int
    limit: int
    offset: int


class PackageRead(PackageBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agency_id: uuid.UUID
    status: PackageStatus
    published_at: datetime | None = None
    # Server-calculated; populated by PackageService so clients never compute money.
    final_price: Money = Decimal("0.00")
    cover_image_url: str | None = None
    images: list[PackageImageRead] = []
    itinerary_days: list[ItineraryDayRead] = []
    inclusions: list[PackageInclusionRead] = []
    exclusions: list[PackageExclusionRead] = []
