import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.booking import BookingStatus
from app.schemas.common import Money


class OverviewRead(BaseModel):
    new_enquiries: int
    follow_ups_due: int
    pending_bookings: int
    upcoming_departures: int
    payments_awaiting_verification: int
    payments_awaiting_amount: Money
    total_customers: int
    total_bookings: int
    revenue_received: Money


class BookingStatusCount(BaseModel):
    status: BookingStatus
    count: int
    total_amount: Money


class PackagePopularityRow(BaseModel):
    package_id: uuid.UUID
    package_title: str
    confirmed_bookings: int
    confirmed_travellers: int
    revenue_received: Money


class DepartureOccupancyRow(BaseModel):
    departure_id: uuid.UUID
    package_title: str
    departure_date: date
    capacity: int
    seats_booked: int
    occupancy_percentage: float
    status: str


class EnquiryConversionRead(BaseModel):
    total_enquiries: int
    converted_enquiries: int
    conversion_rate: float


class ReportsRead(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    bookings_by_status: list[BookingStatusCount]
    total_bookings: int
    revenue_received: Money
    outstanding: Money
    package_popularity: list[PackagePopularityRow]
    departure_occupancy: list[DepartureOccupancyRow]
    enquiry_conversion: EnquiryConversionRead
    generated_at: datetime
