import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking, BookingStatus
from app.models.customer import Customer
from app.models.departure import Departure, DepartureStatus
from app.models.enquiry import Enquiry, EnquiryStatus
from app.models.package import Package
from app.models.payment import Payment, PaymentStatus
from app.schemas.report import (
    BookingStatusCount,
    DepartureOccupancyRow,
    EnquiryConversionRead,
    OverviewRead,
    PackagePopularityRow,
    ReportsRead,
)


def _start_of_day(value: date) -> datetime:
    return datetime.combine(value, time.min, tzinfo=UTC)


def _end_of_day(value: date) -> datetime:
    return datetime.combine(value, time.max, tzinfo=UTC)


class ReportService:
    @staticmethod
    async def overview(db: AsyncSession, agency_id: uuid.UUID) -> OverviewRead:
        now = datetime.now(UTC)

        async def scalar_count(stmt) -> int:  # type: ignore[no-untyped-def]
            return int((await db.execute(stmt)).scalar() or 0)

        new_enquiries = await scalar_count(
            select(func.count(Enquiry.id)).where(
                Enquiry.agency_id == agency_id,
                Enquiry.status == EnquiryStatus.NEW,
            )
        )
        follow_ups_due = await scalar_count(
            select(func.count(Enquiry.id)).where(
                Enquiry.agency_id == agency_id,
                Enquiry.follow_up_date.is_not(None),
                Enquiry.follow_up_date <= now,
                Enquiry.status.in_(
                    [
                        EnquiryStatus.NEW,
                        EnquiryStatus.CONTACTED,
                        EnquiryStatus.QUOTATION_SENT,
                        EnquiryStatus.FOLLOW_UP,
                    ]
                ),
            )
        )
        pending_bookings = await scalar_count(
            select(func.count(Booking.id)).where(
                Booking.agency_id == agency_id,
                Booking.status == BookingStatus.PENDING_PAYMENT,
            )
        )
        upcoming_departures = await scalar_count(
            select(func.count(Departure.id)).where(
                Departure.agency_id == agency_id,
                Departure.status == DepartureStatus.OPEN,
                Departure.departure_date >= now.date(),
            )
        )
        pending_payments = (
            await db.execute(
                select(
                    func.count(Payment.id),
                    func.coalesce(func.sum(Payment.amount), 0),
                ).where(
                    Payment.agency_id == agency_id,
                    Payment.status == PaymentStatus.SUBMITTED,
                )
            )
        ).one()
        total_customers = await scalar_count(
            select(func.count(Customer.id)).where(Customer.agency_id == agency_id)
        )
        total_bookings = await scalar_count(
            select(func.count(Booking.id)).where(Booking.agency_id == agency_id)
        )
        revenue_received = (
            await db.execute(
                select(func.coalesce(func.sum(Payment.amount), 0)).where(
                    Payment.agency_id == agency_id,
                    Payment.status == PaymentStatus.VERIFIED,
                )
            )
        ).scalar_one()

        return OverviewRead(
            new_enquiries=new_enquiries,
            follow_ups_due=follow_ups_due,
            pending_bookings=pending_bookings,
            upcoming_departures=upcoming_departures,
            payments_awaiting_verification=int(pending_payments[0] or 0),
            payments_awaiting_amount=Decimal(pending_payments[1] or 0),
            total_customers=total_customers,
            total_bookings=total_bookings,
            revenue_received=Decimal(revenue_received or 0),
        )

    @staticmethod
    async def reports(
        db: AsyncSession,
        agency_id: uuid.UUID,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> ReportsRead:
        booking_filters = [Booking.agency_id == agency_id]
        payment_filters = [Payment.agency_id == agency_id]
        enquiry_filters = [Enquiry.agency_id == agency_id]

        if date_from:
            start = _start_of_day(date_from)
            booking_filters.append(Booking.created_at >= start)
            payment_filters.append(Payment.created_at >= start)
            enquiry_filters.append(Enquiry.created_at >= start)
        if date_to:
            end = _end_of_day(date_to)
            booking_filters.append(Booking.created_at <= end)
            payment_filters.append(Payment.created_at <= end)
            enquiry_filters.append(Enquiry.created_at <= end)

        status_rows = (
            await db.execute(
                select(
                    Booking.status,
                    func.count(Booking.id),
                    func.coalesce(func.sum(Booking.total_amount), 0),
                )
                .where(*booking_filters)
                .group_by(Booking.status)
            )
        ).all()
        bookings_by_status = [
            BookingStatusCount(
                status=row[0], count=int(row[1]), total_amount=Decimal(row[2] or 0)
            )
            for row in status_rows
        ]
        total_bookings = sum(row.count for row in bookings_by_status)

        revenue_received = (
            await db.execute(
                select(func.coalesce(func.sum(Payment.amount), 0)).where(
                    *payment_filters, Payment.status == PaymentStatus.VERIFIED
                )
            )
        ).scalar_one()

        paid_subquery = (
            select(
                Payment.booking_id.label("booking_id"),
                func.sum(Payment.amount).label("paid"),
            )
            .where(Payment.status == PaymentStatus.VERIFIED)
            .group_by(Payment.booking_id)
            .subquery()
        )
        outstanding = (
            await db.execute(
                select(
                    func.coalesce(
                        func.sum(
                            Booking.total_amount - func.coalesce(paid_subquery.c.paid, 0)
                        ),
                        0,
                    )
                )
                .select_from(Booking)
                .outerjoin(paid_subquery, paid_subquery.c.booking_id == Booking.id)
                .where(*booking_filters, Booking.status == BookingStatus.CONFIRMED)
            )
        ).scalar_one()

        popularity_rows = (
            await db.execute(
                select(
                    Package.id,
                    Package.title,
                    func.count(Booking.id),
                    func.coalesce(func.sum(Booking.travellers), 0),
                )
                .select_from(Booking)
                .join(Package, Booking.package_id == Package.id)
                .where(*booking_filters, Booking.status == BookingStatus.CONFIRMED)
                .group_by(Package.id, Package.title)
                .order_by(func.count(Booking.id).desc())
            )
        ).all()

        package_revenue_rows = (
            await db.execute(
                select(Booking.package_id, func.coalesce(func.sum(Payment.amount), 0))
                .select_from(Payment)
                .join(Booking, Payment.booking_id == Booking.id)
                .where(
                    *payment_filters,
                    Payment.status == PaymentStatus.VERIFIED,
                    Booking.package_id.is_not(None),
                )
                .group_by(Booking.package_id)
            )
        ).all()
        package_revenue = {row[0]: Decimal(row[1] or 0) for row in package_revenue_rows}

        package_popularity = [
            PackagePopularityRow(
                package_id=row[0],
                package_title=row[1],
                confirmed_bookings=int(row[2]),
                confirmed_travellers=int(row[3]),
                revenue_received=package_revenue.get(row[0], Decimal("0.00")),
            )
            for row in popularity_rows
        ]

        departure_filters = [Departure.agency_id == agency_id]
        if date_from:
            departure_filters.append(Departure.departure_date >= date_from)
        if date_to:
            departure_filters.append(Departure.departure_date <= date_to)
        departure_rows = (
            await db.execute(
                select(
                    Departure.id,
                    Package.title,
                    Departure.departure_date,
                    Departure.capacity,
                    Departure.seats_booked,
                    Departure.status,
                )
                .join(Package, Departure.package_id == Package.id)
                .where(*departure_filters)
                .order_by(Departure.departure_date.asc())
            )
        ).all()
        departure_occupancy = [
            DepartureOccupancyRow(
                departure_id=row[0],
                package_title=row[1],
                departure_date=row[2],
                capacity=row[3],
                seats_booked=row[4],
                occupancy_percentage=(
                    round((row[4] / row[3]) * 100, 1) if row[3] else 0.0
                ),
                status=row[5].value if hasattr(row[5], "value") else str(row[5]),
            )
            for row in departure_rows
        ]

        total_enquiries = int(
            (await db.execute(select(func.count(Enquiry.id)).where(*enquiry_filters)))
            .scalar()
            or 0
        )
        converted_enquiries = int(
            (
                await db.execute(
                    select(func.count(Enquiry.id)).where(
                        *enquiry_filters,
                        Enquiry.status == EnquiryStatus.CONVERTED,
                    )
                )
            ).scalar()
            or 0
        )

        return ReportsRead(
            date_from=date_from,
            date_to=date_to,
            bookings_by_status=bookings_by_status,
            total_bookings=total_bookings,
            revenue_received=Decimal(revenue_received or 0),
            outstanding=Decimal(outstanding or 0),
            package_popularity=package_popularity,
            departure_occupancy=departure_occupancy,
            enquiry_conversion=EnquiryConversionRead(
                total_enquiries=total_enquiries,
                converted_enquiries=converted_enquiries,
                conversion_rate=(
                    round((converted_enquiries / total_enquiries) * 100, 1)
                    if total_enquiries
                    else 0.0
                ),
            ),
            generated_at=datetime.now(UTC),
        )
