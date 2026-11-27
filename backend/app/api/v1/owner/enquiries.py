import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.enquiry import EnquiryStatus
from app.models.user import User
from app.schemas.enquiry import (
    EnquiryCreateManual,
    EnquiryFollowUpUpdate,
    EnquiryNoteCreate,
    EnquiryNoteRead,
    EnquiryRead,
    EnquiryStatusUpdate,
)
from app.services.enquiry_service import EnquiryService

router = APIRouter(
    prefix="/enquiries",
    tags=["Owner - Enquiries"],
    dependencies=[Depends(require_owner)],
)


@router.get("", response_model=list[EnquiryRead])
async def list_enquiries(
    status: EnquiryStatus | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[EnquiryRead]:
    return await EnquiryService.list_enquiries(
        db,
        current_owner.agency_id,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=EnquiryRead, status_code=status.HTTP_201_CREATED)
async def create_manual_enquiry(
    payload: EnquiryCreateManual,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    return await EnquiryService.create_enquiry(
        db,
        current_owner.agency_id,
        payload,
        source=payload.source,
    )


@router.get("/{enquiry_id}", response_model=EnquiryRead)
async def get_enquiry(
    enquiry_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    return await EnquiryService.get_enquiry(db, current_owner.agency_id, enquiry_id)


@router.patch("/{enquiry_id}/status", response_model=EnquiryRead)
async def update_enquiry_status(
    enquiry_id: uuid.UUID,
    payload: EnquiryStatusUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    return await EnquiryService.update_status(
        db, current_owner.agency_id, enquiry_id, payload.status
    )


@router.patch("/{enquiry_id}/follow-up", response_model=EnquiryRead)
async def set_follow_up_date(
    enquiry_id: uuid.UUID,
    payload: EnquiryFollowUpUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    return await EnquiryService.set_follow_up_date(
        db, current_owner.agency_id, enquiry_id, payload.follow_up_date
    )


@router.post(
    "/{enquiry_id}/notes",
    response_model=EnquiryNoteRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_enquiry_note(
    enquiry_id: uuid.UUID,
    payload: EnquiryNoteCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryNoteRead:
    return await EnquiryService.add_note(
        db,
        current_owner.agency_id,
        enquiry_id,
        author_id=current_owner.id,
        author_name=current_owner.full_name,
        note_text=payload.note_text,
    )


@router.post("/{enquiry_id}/confirm-customer", response_model=EnquiryRead)
async def confirm_customer_match(
    enquiry_id: uuid.UUID,
    confirm: bool = Query(default=True),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    return await EnquiryService.confirm_match(
        db, current_owner.agency_id, enquiry_id, confirm=confirm
    )
