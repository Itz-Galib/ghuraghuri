import uuid

from fastapi import APIRouter, Depends, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.user import User
from app.schemas.quotation import QuotationCreate, QuotationRead, QuotationUpdate
from app.services.quotation_service import QuotationService

router = APIRouter(
    prefix="/quotations",
    tags=["Owner - Quotations"],
    dependencies=[Depends(require_owner)],
)


@router.post("", response_model=QuotationRead, status_code=status.HTTP_201_CREATED)
async def create_quotation(
    payload: QuotationCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> QuotationRead:
    return await QuotationService.create_quotation(db, current_owner.agency_id, payload)


@router.get("", response_model=list[QuotationRead])
async def list_quotations(
    enquiry_id: uuid.UUID | None = None,
    customer_id: uuid.UUID | None = None,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[QuotationRead]:
    return await QuotationService.list_quotations(
        db, current_owner.agency_id, enquiry_id=enquiry_id, customer_id=customer_id
    )


@router.get("/{quotation_id}", response_model=QuotationRead)
async def get_quotation(
    quotation_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> QuotationRead:
    return await QuotationService.get_quotation(db, current_owner.agency_id, quotation_id)


@router.put("/{quotation_id}", response_model=QuotationRead)
async def update_quotation(
    quotation_id: uuid.UUID,
    payload: QuotationUpdate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> QuotationRead:
    """Editing a sent quotation creates a new version; older versions stay readable."""
    return await QuotationService.update_quotation(
        db, current_owner.agency_id, quotation_id, payload
    )


@router.post("/{quotation_id}/send", response_model=QuotationRead)
async def send_quotation(
    quotation_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> QuotationRead:
    return await QuotationService.send_quotation(db, current_owner.agency_id, quotation_id)


@router.post("/{quotation_id}/accept", response_model=QuotationRead)
async def accept_quotation(
    quotation_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> QuotationRead:
    return await QuotationService.accept_quotation(db, current_owner.agency_id, quotation_id)


@router.get("/{quotation_id}/printable", response_class=HTMLResponse)
async def get_printable_quotation(
    quotation_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    html = await QuotationService.get_printable_html(db, current_owner.agency_id, quotation_id)
    return HTMLResponse(content=html)
