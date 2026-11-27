import argparse
import asyncio
import sys

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.agency import Agency
from app.models.agency_settings import AgencySettings
from app.models.user import User, UserRole


async def seed_owner() -> None:
    owner_email = settings.OWNER_EMAIL.lower().strip()
    owner_password = settings.OWNER_PASSWORD

    if len(owner_password) < 8:
        print(
            "ERROR: OWNER_PASSWORD must be at least 8 characters long. "
            "Please configure a strong password in your environment.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"[*] Checking/seeding agency and owner ({owner_email})...")

    async with AsyncSessionLocal() as session:
        # Check or create Agency
        stmt = select(Agency).order_by(Agency.created_at.asc()).limit(1)
        res = await session.execute(stmt)
        agency = res.scalar_one_or_none()

        if not agency:
            print("[*] Creating default agency: GhuraGhuri Travel Desk")
            agency = Agency(
                name="GhuraGhuri Travel Desk",
                slug="ghuraghuri",
                email="info@ghuraghuri.com",
                phone="+8801700000000",
            )
            session.add(agency)
            await session.flush()

            agency_settings = AgencySettings(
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
            session.add(agency_settings)
            await session.flush()
        else:
            print(f"[*] Found existing agency: {agency.name}")

        # Check or create Owner user
        user_stmt = select(User).where(User.email == owner_email)
        user_res = await session.execute(user_stmt)
        owner_user = user_res.scalar_one_or_none()

        if not owner_user:
            print("[*] Creating owner account...")
            password_hash = hash_password(owner_password)
            owner_user = User(
                agency_id=agency.id,
                email=owner_email,
                full_name="Agency Owner",
                phone_normalized="+8801700000000",
                password_hash=password_hash,
                role=UserRole.OWNER,
                is_active=True,
            )
            session.add(owner_user)
            await session.commit()
            print(f"[+] Successfully seeded owner account: {owner_email}")
        else:
            print(f"[*] Owner user already exists with ID: {owner_user.id}")


async def expire_holds() -> None:
    async with AsyncSessionLocal() as session:
        agency_stmt = select(Agency).order_by(Agency.created_at.asc()).limit(1)
        agency = (await session.execute(agency_stmt)).scalar_one_or_none()
        if not agency:
            print("No agency configured; nothing to expire.")
            return

        from app.services.booking_service import BookingService

        expired = await BookingService.expire_stale_holds(session, agency.id)
        print(f"[+] Expired {expired} stale booking hold(s) and released their seats.")


def main() -> None:
    parser = argparse.ArgumentParser(description="GhuraGhuri CLI tools")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "seed-owner",
        help="Seed initial agency and owner account from environment",
    )
    subparsers.add_parser("expire-holds", help="Expire unpaid holds and release seats")

    args = parser.parse_args()

    if args.command == "seed-owner":
        asyncio.run(seed_owner())
    elif args.command == "expire-holds":
        asyncio.run(expire_holds())
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
