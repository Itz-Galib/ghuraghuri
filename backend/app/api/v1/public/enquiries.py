from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_agency
from app.core.security import check_rate_limit
from app.db.session import get_db
from app.models.agency import Agency
from app.models.enquiry import EnquirySource
from app.schemas.enquiry import EnquiryCreatePublic, EnquiryRead
from app.services.enquiry_service import EnquiryService

router = APIRouter(prefix="/public/enquiries", tags=["Public - Enquiries"])


@router.post("", response_model=EnquiryRead, status_code=status.HTTP_201_CREATED)
async def submit_public_enquiry(
    request: Request,
    payload: EnquiryCreatePublic,
    agency: Agency = Depends(get_current_agency),
    db: AsyncSession = Depends(get_db),
) -> EnquiryRead:
    check_rate_limit(request, limit=10, window_seconds=60)
    return await EnquiryService.create_enquiry(
        db,
        agency.id,
        payload,
        source=EnquirySource.WEBSITE,
    )
