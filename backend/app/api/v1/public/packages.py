from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_agency
from app.db.session import get_db
from app.models.agency import Agency
from app.schemas.departure import DepartureRead
from app.schemas.package import (
    PackageListPage,
    PackageRead,
    PublicPackageSort,
)
from app.services.departure_service import DepartureService
from app.services.package_service import PackageService

router = APIRouter(prefix="/public/packages", tags=["Public - Packages"])


@router.get("", response_model=PackageListPage)
async def list_packages(
    destination: str | None = None,
    category: str | None = None,
    min_duration_days: int | None = Query(default=None, ge=1, le=365),
    max_duration_days: int | None = Query(default=None, ge=1, le=365),
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    search: str | None = None,
    sort: PublicPackageSort = Query(default=PublicPackageSort.NEWEST),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    agency: Agency = Depends(get_current_agency),
    db: AsyncSession = Depends(get_db),
) -> PackageListPage:
    return await PackageService.list_public_packages(
        db,
        agency.id,
        destination=destination,
        category=category,
        min_duration_days=min_duration_days,
        max_duration_days=max_duration_days,
        min_price=min_price,
        max_price=max_price,
        search=search,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.get("/{slug}", response_model=PackageRead)
async def get_package_detail(
    slug: str,
    agency: Agency = Depends(get_current_agency),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.get_public_package_by_slug(db, agency.id, slug)


@router.get("/{slug}/departures", response_model=list[DepartureRead])
async def get_package_departures(
    slug: str,
    agency: Agency = Depends(get_current_agency),
    db: AsyncSession = Depends(get_db),
) -> list[DepartureRead]:
    package = await PackageService.get_public_package_by_slug(db, agency.id, slug)
    return await DepartureService.list_public_departures(db, agency.id, package_id=package.id)
