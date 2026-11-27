import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_owner
from app.db.session import get_db
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerDetailRead, CustomerRead
from app.services.customer_service import CustomerService

router = APIRouter(
    prefix="/customers",
    tags=["Owner - Customers"],
    dependencies=[Depends(require_owner)],
)


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
async def create_customer(
    payload: CustomerCreate,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> CustomerRead:
    return await CustomerService.create_customer(db, current_owner.agency_id, payload)


@router.get("", response_model=list[CustomerRead])
async def list_customers(
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> list[CustomerRead]:
    return await CustomerService.list_customers(
        db,
        current_owner.agency_id,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/{customer_id}", response_model=CustomerDetailRead)
async def get_customer(
    customer_id: uuid.UUID,
    current_owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> CustomerDetailRead:
    return await CustomerService.get_customer(db, current_owner.agency_id, customer_id)
