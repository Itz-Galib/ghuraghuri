from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ConflictError, UnauthorizedError
from app.core.phone import normalize_phone_bd
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.customer import Customer
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole
from app.schemas.auth import RegisterRequest
from app.services.agency_service import AgencyService
from app.services.customer_service import CustomerService


class AuthService:
    @staticmethod
    async def register_customer(
        db: AsyncSession,
        payload: RegisterRequest,
    ) -> User:
        # Check if email exists
        stmt = select(User).where(User.email == payload.email.lower().strip())
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise ConflictError("A user with this email already exists")

        agency = await AgencyService.get_or_create_default_agency(db)

        user = User(
            agency_id=agency.id,
            email=payload.email.lower().strip(),
            full_name=payload.full_name.strip(),
            phone_normalized=normalize_phone_bd(payload.phone),
            password_hash=hash_password(payload.password),
            role=UserRole.CUSTOMER,
            is_active=True,
        )
        db.add(user)
        await db.flush()

        # Registration must produce an agency-scoped Customer record so later
        # enquiries and owner-created bookings are visible in the customer's account.
        attached, _possible_match = await CustomerService.match_or_find_customer(
            db,
            agency_id=agency.id,
            name=user.full_name,
            phone=user.phone_normalized,
            email=user.email,
        )
        if attached is not None:
            if attached.user_id is None:
                attached.user_id = user.id
        else:
            # A same-phone match with a materially different name is left for
            # owner confirmation; give the new account its own customer row.
            customer = Customer(
                agency_id=agency.id,
                full_name=user.full_name,
                phone_normalized=user.phone_normalized,
                email=user.email,
                user_id=user.id,
            )
            db.add(customer)

        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def authenticate_user(
        db: AsyncSession,
        email: str,
        password: str,
    ) -> User:
        stmt = select(User).where(User.email == email.lower().strip())
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()

        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedError("User account is disabled")

        return user

    @staticmethod
    async def create_session(
        db: AsyncSession,
        user: User,
    ) -> tuple[str, str]:
        """Creates access token (JWT) and refresh token (stored as SHA256 in DB)."""
        access_token = create_access_token(str(user.id), user.role.value)

        raw_refresh_token = generate_refresh_token()
        token_hash = hash_refresh_token(raw_refresh_token)
        expires_at = datetime.now(UTC) + timedelta(days=settings.JWT_REFRESH_DAYS)

        refresh_record = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        db.add(refresh_record)
        await db.commit()

        return access_token, raw_refresh_token

    @staticmethod
    async def refresh_session(
        db: AsyncSession,
        raw_refresh_token: str,
    ) -> tuple[str, str, User]:
        token_hash = hash_refresh_token(raw_refresh_token)
        now = datetime.now(UTC)

        stmt = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        res = await db.execute(stmt)
        token_record = res.scalar_one_or_none()

        if not token_record:
            raise UnauthorizedError("Invalid or expired refresh token")

        # Invalidate old refresh token (rotation)
        token_record.revoked_at = now

        user_stmt = select(User).where(User.id == token_record.user_id)
        user_res = await db.execute(user_stmt)
        user = user_res.scalar_one()

        new_access_token, new_raw_refresh = await AuthService.create_session(db, user)
        return new_access_token, new_raw_refresh, user

    @staticmethod
    async def revoke_refresh_token(
        db: AsyncSession,
        raw_refresh_token: str,
    ) -> None:
        token_hash = hash_refresh_token(raw_refresh_token)
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        res = await db.execute(stmt)
        token_record = res.scalar_one_or_none()
        if token_record:
            token_record.revoked_at = datetime.now(UTC)
            await db.commit()
