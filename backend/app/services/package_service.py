import uuid
from decimal import Decimal

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models.itinerary_day import ItineraryDay
from app.models.package import Package, PackageStatus
from app.models.package_image import PackageImage
from app.models.package_inclusion import PackageExclusion, PackageInclusion
from app.schemas.package import (
    PackageCreate,
    PackageImageRead,
    PackageListRead,
    PackageRead,
    PackageUpdate,
)
from app.storage.provider import get_storage_provider, validate_image_upload


class PackageService:
    @staticmethod
    def _attach_image_urls(package: Package) -> PackageRead:
        storage = get_storage_provider()
        read_obj = PackageRead.model_validate(package)

        cover_url = None
        for img in read_obj.images:
            img.url = storage.get_url(img.storage_key)
            if img.is_cover:
                cover_url = img.url

        if not cover_url and read_obj.images:
            cover_url = read_obj.images[0].url

        read_obj.cover_image_url = cover_url
        read_obj.final_price = max(Decimal("0.00"), package.base_price - package.discount)
        return read_obj

    @staticmethod
    async def list_public_packages(
        db: AsyncSession,
        agency_id: uuid.UUID,
        destination: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[PackageListRead]:
        query = (
            select(Package)
            .where(
                Package.agency_id == agency_id,
                Package.status == PackageStatus.PUBLISHED,
            )
            .options(
                selectinload(Package.images),
                selectinload(Package.itinerary_days),
            )
        )

        if destination:
            query = query.where(Package.destination.ilike(f"%{destination.strip()}%"))
        if min_price is not None:
            query = query.where(Package.base_price >= min_price)
        if max_price is not None:
            query = query.where(Package.base_price <= max_price)
        if search:
            query = query.where(
                (Package.title.ilike(f"%{search.strip()}%"))
                | (Package.destination.ilike(f"%{search.strip()}%"))
                | (Package.description.ilike(f"%{search.strip()}%"))
            )

        query = query.order_by(Package.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        packages = result.scalars().all()

        storage = get_storage_provider()
        list_items: list[PackageListRead] = []
        for pkg in packages:
            cover_url = None
            for img in pkg.images:
                if img.is_cover:
                    cover_url = storage.get_url(img.storage_key)
                    break
            if not cover_url and pkg.images:
                cover_url = storage.get_url(pkg.images[0].storage_key)

            duration = len(pkg.itinerary_days) if pkg.itinerary_days else 1
            item = PackageListRead(
                id=pkg.id,
                title=pkg.title,
                slug=pkg.slug,
                destination=pkg.destination,
                base_price=pkg.base_price,
                discount=pkg.discount,
                final_price=max(Decimal("0.00"), pkg.base_price - pkg.discount),
                currency=pkg.currency,
                status=pkg.status,
                cover_image_url=cover_url,
                duration_days=duration,
            )
            list_items.append(item)

        return list_items

    @staticmethod
    async def get_public_package_by_slug(
        db: AsyncSession,
        agency_id: uuid.UUID,
        slug: str,
    ) -> PackageRead:
        query = (
            select(Package)
            .where(
                Package.agency_id == agency_id,
                Package.slug == slug,
                Package.status == PackageStatus.PUBLISHED,
            )
            .options(
                selectinload(Package.images),
                selectinload(Package.itinerary_days),
                selectinload(Package.inclusions),
                selectinload(Package.exclusions),
                selectinload(Package.departures),
            )
        )
        result = await db.execute(query)
        package = result.scalar_one_or_none()
        if not package:
            raise NotFoundError("Tour package not found")

        return PackageService._attach_image_urls(package)

    @staticmethod
    async def list_owner_packages(
        db: AsyncSession,
        agency_id: uuid.UUID,
        status: PackageStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[PackageListRead]:
        query = (
            select(Package)
            .where(Package.agency_id == agency_id)
            .options(
                selectinload(Package.images),
                selectinload(Package.itinerary_days),
            )
        )
        if status:
            query = query.where(Package.status == status)

        query = query.order_by(Package.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        packages = result.scalars().all()

        storage = get_storage_provider()
        list_items: list[PackageListRead] = []
        for pkg in packages:
            cover_url = None
            for img in pkg.images:
                if img.is_cover:
                    cover_url = storage.get_url(img.storage_key)
                    break
            if not cover_url and pkg.images:
                cover_url = storage.get_url(pkg.images[0].storage_key)

            duration = len(pkg.itinerary_days) if pkg.itinerary_days else 1
            item = PackageListRead(
                id=pkg.id,
                title=pkg.title,
                slug=pkg.slug,
                destination=pkg.destination,
                base_price=pkg.base_price,
                discount=pkg.discount,
                final_price=max(Decimal("0.00"), pkg.base_price - pkg.discount),
                currency=pkg.currency,
                status=pkg.status,
                cover_image_url=cover_url,
                duration_days=duration,
            )
            list_items.append(item)

        return list_items

    @staticmethod
    async def get_owner_package(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
    ) -> PackageRead:
        query = (
            select(Package)
            .where(
                Package.id == package_id,
                Package.agency_id == agency_id,
            )
            .options(
                selectinload(Package.images),
                selectinload(Package.itinerary_days),
                selectinload(Package.inclusions),
                selectinload(Package.exclusions),
                selectinload(Package.departures),
            )
        )
        result = await db.execute(query)
        package = result.scalar_one_or_none()
        if not package:
            raise NotFoundError("Tour package not found")

        return PackageService._attach_image_urls(package)

    @staticmethod
    async def create_package(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: PackageCreate,
    ) -> PackageRead:
        # Check slug uniqueness per agency
        existing_stmt = select(Package).where(
            Package.agency_id == agency_id,
            Package.slug == payload.slug.strip().lower(),
        )
        existing = await db.execute(existing_stmt)
        if existing.scalar_one_or_none():
            raise ConflictError("A package with this URL slug already exists")

        package = Package(
            agency_id=agency_id,
            title=payload.title.strip(),
            slug=payload.slug.strip().lower(),
            destination=payload.destination.strip(),
            description=payload.description,
            base_price=payload.base_price,
            discount=payload.discount,
            advance_amount=payload.advance_amount,
            advance_percentage=payload.advance_percentage,
            currency=payload.currency or "BDT",
            booking_policy=payload.booking_policy,
            cancellation_policy=payload.cancellation_policy,
            status=PackageStatus.DRAFT,
        )
        db.add(package)
        await db.flush()

        # Add itinerary days
        for day in payload.itinerary_days:
            itinerary = ItineraryDay(
                agency_id=agency_id,
                package_id=package.id,
                day_number=day.day_number,
                title=day.title.strip(),
                description=day.description.strip(),
                accommodation=day.accommodation,
                meals=day.meals,
                sort_order=day.sort_order,
            )
            db.add(itinerary)

        # Add inclusions
        for inc in payload.inclusions:
            inclusion = PackageInclusion(
                agency_id=agency_id,
                package_id=package.id,
                item=inc.item.strip(),
                sort_order=inc.sort_order,
            )
            db.add(inclusion)

        # Add exclusions
        for exc in payload.exclusions:
            exclusion = PackageExclusion(
                agency_id=agency_id,
                package_id=package.id,
                item=exc.item.strip(),
                sort_order=exc.sort_order,
            )
            db.add(exclusion)

        await db.commit()
        return await PackageService.get_owner_package(db, agency_id, package.id)

    @staticmethod
    async def update_package(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
        payload: PackageUpdate,
    ) -> PackageRead:
        query = (
            select(Package)
            .where(Package.id == package_id, Package.agency_id == agency_id)
            .options(
                selectinload(Package.images),
                selectinload(Package.itinerary_days),
                selectinload(Package.inclusions),
                selectinload(Package.exclusions),
            )
        )
        result = await db.execute(query)
        package = result.scalar_one_or_none()
        if not package:
            raise NotFoundError("Tour package not found")

        if payload.slug and payload.slug.strip().lower() != package.slug:
            existing_stmt = select(Package).where(
                Package.agency_id == agency_id,
                Package.slug == payload.slug.strip().lower(),
                Package.id != package_id,
            )
            if (await db.execute(existing_stmt)).scalar_one_or_none():
                raise ConflictError("A package with this URL slug already exists")
            package.slug = payload.slug.strip().lower()

        update_dict = payload.model_dump(
            exclude_unset=True,
            exclude={"slug", "itinerary_days", "inclusions", "exclusions"},
        )
        for field, value in update_dict.items():
            setattr(package, field, value)

        # Update child tables if provided
        if payload.itinerary_days is not None:
            package.itinerary_days.clear()
            for day in payload.itinerary_days:
                package.itinerary_days.append(
                    ItineraryDay(
                        agency_id=agency_id,
                        package_id=package.id,
                        day_number=day.day_number,
                        title=day.title.strip(),
                        description=day.description.strip(),
                        accommodation=day.accommodation,
                        meals=day.meals,
                        sort_order=day.sort_order,
                    )
                )

        if payload.inclusions is not None:
            package.inclusions.clear()
            for inc in payload.inclusions:
                package.inclusions.append(
                    PackageInclusion(
                        agency_id=agency_id,
                        package_id=package.id,
                        item=inc.item.strip(),
                        sort_order=inc.sort_order,
                    )
                )

        if payload.exclusions is not None:
            package.exclusions.clear()
            for exc in payload.exclusions:
                package.exclusions.append(
                    PackageExclusion(
                        agency_id=agency_id,
                        package_id=package.id,
                        item=exc.item.strip(),
                        sort_order=exc.sort_order,
                    )
                )

        await db.commit()
        return await PackageService.get_owner_package(db, agency_id, package.id)

    @staticmethod
    async def publish_package(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
    ) -> PackageRead:
        package_obj = await PackageService.get_owner_package(db, agency_id, package_id)

        # Validate publishing criteria per AGENTS.md:
        # Title, destination, cover image, base price, and at least 1 itinerary day
        errors: list[str] = []
        if not package_obj.title:
            errors.append("Title is required")
        if not package_obj.destination:
            errors.append("Destination is required")
        if not package_obj.base_price or package_obj.base_price <= 0:
            errors.append("Base price must be greater than zero")
        if not any(img.is_cover for img in package_obj.images):
            errors.append("At least one cover image is required")
        if not package_obj.itinerary_days or len(package_obj.itinerary_days) < 1:
            errors.append("At least one itinerary day detail is required")

        if errors:
            raise ValidationError(
                message=f"Cannot publish package: {', '.join(errors)}",
                details=errors,
            )

        stmt = select(Package).where(Package.id == package_id, Package.agency_id == agency_id)
        pkg = (await db.execute(stmt)).scalar_one()
        pkg.status = PackageStatus.PUBLISHED
        await db.commit()

        return await PackageService.get_owner_package(db, agency_id, package_id)

    @staticmethod
    async def archive_package(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
    ) -> PackageRead:
        stmt = select(Package).where(Package.id == package_id, Package.agency_id == agency_id)
        res = await db.execute(stmt)
        pkg = res.scalar_one_or_none()
        if not pkg:
            raise NotFoundError("Tour package not found")

        pkg.status = PackageStatus.ARCHIVED
        await db.commit()
        return await PackageService.get_owner_package(db, agency_id, package_id)

    @staticmethod
    async def upload_image(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
        file: UploadFile,
        caption: str | None = None,
        is_cover: bool = False,
    ) -> PackageImageRead:
        await validate_image_upload(file)

        # Check package exists
        stmt = select(Package).where(Package.id == package_id, Package.agency_id == agency_id)
        res = await db.execute(stmt)
        package = res.scalar_one_or_none()
        if not package:
            raise NotFoundError("Tour package not found")

        storage = get_storage_provider()
        storage_key = await storage.upload(file, folder=f"packages/{package_id}")

        # If marked as cover, unmark existing covers
        if is_cover:
            img_stmt = select(PackageImage).where(PackageImage.package_id == package_id)
            for existing_img in (await db.execute(img_stmt)).scalars().all():
                existing_img.is_cover = False

        image = PackageImage(
            agency_id=agency_id,
            package_id=package_id,
            storage_key=storage_key,
            caption=caption,
            is_cover=is_cover,
        )
        db.add(image)
        await db.commit()
        await db.refresh(image)

        image_read = PackageImageRead.model_validate(image)
        image_read.url = storage.get_url(image.storage_key)
        return image_read

    @staticmethod
    async def delete_image(
        db: AsyncSession,
        agency_id: uuid.UUID,
        package_id: uuid.UUID,
        image_id: uuid.UUID,
    ) -> None:
        stmt = select(PackageImage).where(
            PackageImage.id == image_id,
            PackageImage.package_id == package_id,
            PackageImage.agency_id == agency_id,
        )
        res = await db.execute(stmt)
        image = res.scalar_one_or_none()
        if not image:
            raise NotFoundError("Image not found")

        storage = get_storage_provider()
        await storage.delete(image.storage_key)

        await db.delete(image)
        await db.commit()
