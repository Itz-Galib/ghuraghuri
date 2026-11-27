import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.package import PackageStatus
from app.models.user import User
from app.schemas.package import (
    PackageCreate,
    PackageImageRead,
    PackageListRead,
    PackageRead,
    PackageUpdate,
)
from app.services.package_service import PackageService

router = APIRouter(
    prefix="/packages",
    tags=["Owner - Packages"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=list[PackageListRead])
async def list_owner_packages(
    status: PackageStatus | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[PackageListRead]:
    return await PackageService.list_owner_packages(
        db,
        current_owner.agency_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=PackageRead)
async def create_package(
    payload: PackageCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.create_package(db, current_owner.agency_id, payload)


@router.get("/{package_id}", response_model=PackageRead)
async def get_package(
    package_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.get_owner_package(db, current_owner.agency_id, package_id)


@router.put("/{package_id}", response_model=PackageRead)
async def update_package(
    package_id: uuid.UUID,
    payload: PackageUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.update_package(db, current_owner.agency_id, package_id, payload)


@router.post("/{package_id}/publish", response_model=PackageRead)
async def publish_package(
    package_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.publish_package(db, current_owner.agency_id, package_id)


@router.post("/{package_id}/archive", response_model=PackageRead)
async def archive_package(
    package_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageRead:
    return await PackageService.archive_package(db, current_owner.agency_id, package_id)


@router.post("/{package_id}/images", response_model=PackageImageRead)
async def upload_image(
    package_id: uuid.UUID,
    file: UploadFile = File(...),
    caption: str | None = Form(default=None),
    is_cover: bool = Form(default=False),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> PackageImageRead:
    return await PackageService.upload_image(
        db,
        current_owner.agency_id,
        package_id,
        file,
        caption=caption,
        is_cover=is_cover,
    )


@router.delete("/{package_id}/images/{image_id}")
async def delete_image(
    package_id: uuid.UUID,
    image_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await PackageService.delete_image(db, current_owner.agency_id, package_id, image_id)
    return {"message": "Image deleted successfully"}
