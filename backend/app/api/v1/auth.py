from fastapi import APIRouter, Cookie, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_active_user
from app.core.errors import UnauthorizedError
from app.core.phone import normalize_phone_bd
from app.core.security import check_rate_limit
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead, UserUpdate
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_PRESENT_COOKIE = "refresh_session"


def _set_refresh_cookies(response: Response, refresh_token: str) -> None:
    """Set the httpOnly refresh token plus a non-secret presence hint for the SPA.

    The presence cookie lets the frontend skip anonymous refresh probes while the
    real token stays unreadable by JavaScript.
    """
    max_age = settings.JWT_REFRESH_DAYS * 24 * 3600
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=max_age,
    )
    response.set_cookie(
        key=REFRESH_PRESENT_COOKIE,
        value="1",
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=max_age,
    )


@router.post("/register", response_model=TokenResponse)
async def register(
    request: Request,
    response: Response,
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    check_rate_limit(request, limit=10, window_seconds=60)
    user = await AuthService.register_customer(db, payload)
    access_token, refresh_token = await AuthService.create_session(db, user)

    _set_refresh_cookies(response, refresh_token)

    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    check_rate_limit(request, limit=15, window_seconds=60)
    user = await AuthService.authenticate_user(db, payload.email, payload.password)
    access_token, refresh_token = await AuthService.create_session(db, user)

    _set_refresh_cookies(response, refresh_token)

    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token_endpoint(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    if not refresh_token:
        raise UnauthorizedError("Refresh token missing from cookies")

    access_token, new_refresh, user = await AuthService.refresh_session(db, refresh_token)

    _set_refresh_cookies(response, new_refresh)

    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user),
    )


@router.post("/logout")
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    if refresh_token:
        await AuthService.revoke_refresh_token(db, refresh_token)

    response.delete_cookie(key="refresh_token")
    response.delete_cookie(key=REFRESH_PRESENT_COOKIE)
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> UserRead:
    return UserRead.model_validate(current_user)


@router.put("/me", response_model=UserRead)
async def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone_normalized is not None:
        current_user.phone_normalized = normalize_phone_bd(payload.phone_normalized)

    await db.commit()
    await db.refresh(current_user)
    return UserRead.model_validate(current_user)
