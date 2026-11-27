import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError, ValidationError
from app.models.departure import Departure, DepartureStatus
from app.models.package import Package
from app.schemas.departure import (
    DepartureCreate,
    DepartureRead,
    DepartureStatusUpdate,
    DepartureUpdate,
)


class DepartureService:
    @staticmethod
    async def list_public_departures(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID | None = None,
    ) -> list[DepartureRead]:
        now = datetime.now(UTC)
        query = (
            select(Departure)
            .join(Package, Departure.package_id == Package.id)
            .where(
                Departure.agency_id == agency_id,
                Departure.status == DepartureStatus.OPEN,
                Departure.booking_deadline > now,
                Departure.capacity > Departure.seats_booked,
            )
            .options(selectinload(Departure.package))
            .order_by(Departure.departure_date.asc())
        )
        if package_id:
            query = query.where(Departure.package_id == package_id)

        result = await db.execute(query)
        departures = result.scalars().all()

        return [
            DepartureRead(
                id=d.id,
                agency_id=d.agency_id,
                package_id=d.package_id,
                departure_date=d.departure_date,
                return_date=d.return_date,
                booking_deadline=d.booking_deadline,
                capacity=d.capacity,
                seats_booked=d.seats_booked,
                available_seats=d.available_seats,
                status=d.status,
                price_override=d.price_override,
                package_title=d.package.title if d.package else None,
            )
            for d in departures
        ]

    @staticmethod
    async def list_owner_departures(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID | None = None,
        status: DepartureStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DepartureRead]:
        query = (
            select(Departure)
            .where(Departure.agency_id == agency_id)
            .options(selectinload(Departure.package))
        )
        if package_id:
            query = query.where(Departure.package_id == package_id)
        if status:
            query = query.where(Departure.status == status)

        query = query.order_by(Departure.departure_date.asc()).limit(limit).offset(offset)
        result = await db.execute(query)
        departures = result.scalars().all()

        return [
            DepartureRead(
                id=d.id,
                agency_id=d.agency_id,
                package_id=d.package_id,
                departure_date=d.departure_date,
                return_date=d.return_date,
                booking_deadline=d.booking_deadline,
                capacity=d.capacity,
                seats_booked=d.seats_booked,
                available_seats=d.available_seats,
                status=d.status,
                price_override=d.price_override,
                package_title=d.package.title if d.package else None,
            )
            for d in departures
        ]

    @staticmethod
    async def get_departure(
        db: AsyncSession,
        agency_id: uuid.UUID,
        departure_id: uuid.UUID,
    ) -> DepartureRead:
        query = (
            select(Departure)
            .where(Departure.id == departure_id, Departure.agency_id == agency_id)
            .options(selectinload(Departure.package))
        )
        result = await db.execute(query)
        d = result.scalar_one_or_none()
        if not d:
            raise NotFoundError("Departure not found")

        return DepartureRead(
            id=d.id,
            agency_id=d.agency_id,
            package_id=d.package_id,
            departure_date=d.departure_date,
            return_date=d.return_date,
            booking_deadline=d.booking_deadline,
            capacity=d.capacity,
            seats_booked=d.seats_booked,
            available_seats=d.available_seats,
            status=d.status,
            price_override=d.price_override,
            package_title=d.package.title if d.package else None,
        )

    @staticmethod
    async def create_departure(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: DepartureCreate,
    ) -> DepartureRead:
        # Check package exists
        pkg_stmt = select(Package).where(
            Package.id == payload.package_id, Package.agency_id == agency_id
        )
        if not (await db.execute(pkg_stmt)).scalar_one_or_none():
            raise NotFoundError("Tour package not found")

        if payload.return_date < payload.departure_date:
            raise ValidationError("Return date cannot be earlier than departure date")

        departure = Departure(
            agency_id=agency_id,
            package_id=payload.package_id,
            departure_date=payload.departure_date,
            return_date=payload.return_date,
            booking_deadline=payload.booking_deadline,
            capacity=payload.capacity,
            seats_booked=0,
            status=DepartureStatus.OPEN,
            price_override=payload.price_override,
        )
        db.add(departure)
        await db.commit()
        await db.refresh(departure)

        return await DepartureService.get_departure(db, agency_id, departure.id)

    @staticmethod
    async def update_departure(
        db: AsyncSession,
        agency_id: uuid.UUID,
        departure_id: uuid.UUID,
        payload: DepartureUpdate,
    ) -> DepartureRead:
        stmt = select(Departure).where(
            Departure.id == departure_id, Departure.agency_id == agency_id
        )
        res = await db.execute(stmt)
        departure = res.scalar_one_or_none()
        if not departure:
            raise NotFoundError("Departure not found")

        # AGENTS.md rule: "Reducing capacity below seats_booked is rejected."
        if payload.capacity is not None:
            if payload.capacity < departure.seats_booked:
                raise ValidationError(
                    f"Cannot reduce capacity to {payload.capacity}. "
                    f"Already booked seats: {departure.seats_booked}."
                )
            departure.capacity = payload.capacity

        if payload.departure_date is not None:
            departure.departure_date = payload.departure_date
        if payload.return_date is not None:
            departure.return_date = payload.return_date
        if payload.booking_deadline is not None:
            departure.booking_deadline = payload.booking_deadline
        if payload.price_override is not None:
            departure.price_override = payload.price_override

        if departure.return_date < departure.departure_date:
            raise ValidationError("Return date cannot be earlier than departure date")

        await db.commit()
        return await DepartureService.get_departure(db, agency_id, departure.id)

    @staticmethod
    async def update_status(
        db: AsyncSession,
        agency_id: uuid.UUID,
        departure_id: uuid.UUID,
        payload: DepartureStatusUpdate,
    ) -> DepartureRead:
        stmt = select(Departure).where(
            Departure.id == departure_id, Departure.agency_id == agency_id
        )
        res = await db.execute(stmt)
        departure = res.scalar_one_or_none()
        if not departure:
            raise NotFoundError("Departure not found")

        departure.status = payload.status
        await db.commit()
        return await DepartureService.get_departure(db, agency_id, departure.id)
