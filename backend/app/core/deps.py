import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.agency import Agency
from app.models.user import User, UserRole

security_scheme = HTTPBearer(auto_error=False)


async def get_optional_current_user(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(security_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User | None:
    if not auth or not auth.credentials:
        return None

    payload = decode_access_token(auth.credentials)
    if not payload or "sub" not in payload:
        return None

    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, Exception):
        return None

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_current_user(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(security_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if not auth or not auth.credentials:
        raise UnauthorizedError(message="Authentication token missing")

    user = await get_optional_current_user(auth, db)
    if not user:
        raise UnauthorizedError(message="Invalid or expired access token")

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if not current_user.is_active:
        raise ForbiddenError(message="User account is deactivated")
    return current_user


async def require_owner(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    if current_user.role != UserRole.OWNER:
        raise ForbiddenError(message="Access restricted to agency owners only")
    return current_user


async def require_customer(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    if current_user.role != UserRole.CUSTOMER:
        raise ForbiddenError(message="Access restricted to customer accounts")
    return current_user


async def get_current_agency(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_optional_current_user)] = None,
) -> Agency:
    if current_user and current_user.agency_id:
        stmt = select(Agency).where(Agency.id == current_user.agency_id)
        result = await db.execute(stmt)
        agency = result.scalar_one_or_none()
        if agency:
            return agency

    # Fallback to the first agency in system
    stmt = select(Agency).order_by(Agency.created_at.asc()).limit(1)
    result = await db.execute(stmt)
    agency = result.scalar_one_or_none()
    if not agency:
        raise NotFoundError(message="No agency configured in platform")
    return agency
