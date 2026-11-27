import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agency import Agency
from app.models.agency_settings import AgencySettings
from app.schemas.agency import AgencySettingsUpdate


class AgencyService:
    @staticmethod
    async def get_or_create_default_agency(db: AsyncSession) -> Agency:
        stmt = select(Agency).order_by(Agency.created_at.asc()).limit(1)
        result = await db.execute(stmt)
        agency = result.scalar_one_or_none()

        if not agency:
            agency = Agency(
                name="GhuraGhuri Travel Desk",
                slug="ghuraghuri",
                email="info@ghuraghuri.com",
                phone="+8801700000000",
            )
            db.add(agency)
            await db.flush()

            settings = AgencySettings(
                agency_id=agency.id,
                agency_name=agency.name,
                email=agency.email,
                phone=agency.phone,
                default_currency="BDT",
                payment_instructions=(
                    "Please send payments via bKash/Nagad Merchant number: "
                    "01700000000 or Bank Transfer."
                ),
            )
            db.add(settings)
            await db.commit()
            await db.refresh(agency)

        return agency

    @staticmethod
    async def get_settings(db: AsyncSession, agency_id: uuid.UUID) -> AgencySettings:
        stmt = select(AgencySettings).where(AgencySettings.agency_id == agency_id)
        result = await db.execute(stmt)
        settings = result.scalar_one_or_none()

        if not settings:
            agency_stmt = select(Agency).where(Agency.id == agency_id)
            agency_res = await db.execute(agency_stmt)
            agency = agency_res.scalar_one()

            settings = AgencySettings(
                agency_id=agency_id,
                agency_name=agency.name,
                email=agency.email,
                phone=agency.phone,
                default_currency="BDT",
            )
            db.add(settings)
            await db.commit()
            await db.refresh(settings)

        return settings

    @staticmethod
    async def update_settings(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: AgencySettingsUpdate,
    ) -> AgencySettings:
        settings = await AgencyService.get_settings(db, agency_id)

        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(settings, field, value)

        await db.commit()
        await db.refresh(settings)
        return settings
