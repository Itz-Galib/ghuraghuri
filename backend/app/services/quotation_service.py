import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError, ValidationError
from app.models.customer import Customer
from app.models.enquiry import Enquiry, EnquiryStatus
from app.models.quotation import Quotation, QuotationStatus
from app.schemas.quotation import QuotationCreate, QuotationRead, QuotationUpdate


class QuotationService:
    @staticmethod
    def _to_read(quotation: Quotation) -> QuotationRead:
        return QuotationRead(
            id=quotation.id,
            agency_id=quotation.agency_id,
            enquiry_id=quotation.enquiry_id,
            customer_id=quotation.customer_id,
            customer_name=quotation.customer.full_name if quotation.customer else None,
            package_id=quotation.package_id,
            package_title=quotation.package.title if quotation.package else None,
            departure_id=quotation.departure_id,
            quotation_number=quotation.quotation_number,
            version=quotation.version,
            travellers=quotation.travellers,
            price_per_traveller=quotation.price_per_traveller,
            discount=quotation.discount,
            total=quotation.total,
            advance_required=quotation.advance_required,
            valid_until=quotation.valid_until,
            notes_terms=quotation.notes_terms,
            status=quotation.status,
            created_at=quotation.created_at,
        )

    @staticmethod
    async def create_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        payload: QuotationCreate,
    ) -> QuotationRead:
        enq_stmt = select(Enquiry).where(
            Enquiry.id == payload.enquiry_id, Enquiry.agency_id == agency_id
        )
        enquiry = (await db.execute(enq_stmt)).scalar_one_or_none()
        if not enquiry:
            raise NotFoundError("Linked enquiry not found")

        # Resolve or require customer
        customer_id = enquiry.customer_id
        if not customer_id:
            # Create customer automatically from enquiry details if not yet attached
            cust = Customer(
                agency_id=agency_id,
                full_name=enquiry.customer_name,
                phone_normalized=enquiry.phone_normalized,
                email=enquiry.email,
            )
            db.add(cust)
            await db.flush()
            customer_id = cust.id
            enquiry.customer_id = cust.id

        # Server-calculated total
        total = (Decimal(payload.travellers) * payload.price_per_traveller) - payload.discount
        if total < Decimal("0.00"):
            raise ValidationError("Total price cannot be negative")

        # Generate human-readable quotation number: QT-YYYY-XXXXXX
        year = datetime.now(UTC).year
        count_stmt = select(func.count(Quotation.id)).where(Quotation.agency_id == agency_id)
        seq = ((await db.execute(count_stmt)).scalar() or 0) + 1
        quotation_number = f"QT-{year}-{seq:04d}"

        quotation = Quotation(
            agency_id=agency_id,
            enquiry_id=payload.enquiry_id,
            customer_id=customer_id,
            package_id=payload.package_id,
            departure_id=payload.departure_id,
            quotation_number=quotation_number,
            version=1,
            travellers=payload.travellers,
            price_per_traveller=payload.price_per_traveller,
            discount=payload.discount,
            total=total,
            advance_required=payload.advance_required,
            valid_until=payload.valid_until,
            notes_terms=payload.notes_terms,
            status=QuotationStatus.DRAFT,
        )
        db.add(quotation)
        await db.commit()

        return await QuotationService.get_quotation(db, agency_id, quotation.id)

    @staticmethod
    async def _get_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
    ) -> Quotation:
        stmt = select(Quotation).where(
            Quotation.id == quotation_id,
            Quotation.agency_id == agency_id,
        )
        quotation = (await db.execute(stmt)).scalar_one_or_none()
        if not quotation:
            raise NotFoundError("Quotation not found")
        return quotation

    @staticmethod
    async def get_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
    ) -> QuotationRead:
        await QuotationService._get_quotation(db, agency_id, quotation_id)
        stmt = (
            select(Quotation)
            .where(Quotation.id == quotation_id, Quotation.agency_id == agency_id)
            .options(
                selectinload(Quotation.customer),
                selectinload(Quotation.package),
                selectinload(Quotation.departure),
            )
        )
        res = await db.execute(stmt)
        quot = res.scalar_one_or_none()
        if not quot:
            raise NotFoundError("Quotation not found")

        return QuotationService._to_read(quot)

    @staticmethod
    async def update_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
        payload: QuotationUpdate,
    ) -> QuotationRead:
        old = await QuotationService._get_quotation(db, agency_id, quotation_id)

        total = Decimal(payload.travellers or old.travellers) * (
            payload.price_per_traveller or old.price_per_traveller
        ) - (payload.discount if payload.discount is not None else old.discount)
        if total < Decimal("0.00"):
            raise ValidationError("Total price cannot be negative")

        seq = ((await db.execute(select(func.count(Quotation.id)).where(
            Quotation.agency_id == agency_id
        ))).scalar() or 0) + 1
        new_quotation = Quotation(
            agency_id=agency_id,
            enquiry_id=old.enquiry_id,
            customer_id=old.customer_id,
            package_id=old.package_id,
            departure_id=old.departure_id,
            quotation_number=f"QT-{datetime.now(UTC).year}-{seq:04d}",
            version=old.version + 1,
            travellers=payload.travellers or old.travellers,
            price_per_traveller=payload.price_per_traveller or old.price_per_traveller,
            discount=payload.discount if payload.discount is not None else old.discount,
            total=total,
            advance_required=(
                payload.advance_required
                if payload.advance_required is not None
                else old.advance_required
            ),
            valid_until=payload.valid_until or old.valid_until,
            notes_terms=payload.notes_terms if payload.notes_terms is not None else old.notes_terms,
            status=QuotationStatus.DRAFT,
        )
        db.add(new_quotation)
        await db.commit()
        return await QuotationService.get_quotation(db, agency_id, new_quotation.id)

    @staticmethod
    async def send_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
    ) -> QuotationRead:
        stmt = select(Quotation).where(
            Quotation.id == quotation_id, Quotation.agency_id == agency_id
        )
        quot = (await db.execute(stmt)).scalar_one_or_none()
        if not quot:
            raise NotFoundError("Quotation not found")

        quot.status = QuotationStatus.SENT

        # Automatically transition linked enquiry to QUOTATION_SENT
        enq_stmt = select(Enquiry).where(Enquiry.id == quot.enquiry_id)
        enquiry = (await db.execute(enq_stmt)).scalar_one_or_none()
        if enquiry and enquiry.status in (
            EnquiryStatus.NEW,
            EnquiryStatus.CONTACTED,
            EnquiryStatus.FOLLOW_UP,
        ):
            enquiry.status = EnquiryStatus.QUOTATION_SENT

        await db.commit()
        return await QuotationService.get_quotation(db, agency_id, quotation_id)

    @staticmethod
    async def accept_quotation(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
    ) -> QuotationRead:
        stmt = select(Quotation).where(
            Quotation.id == quotation_id, Quotation.agency_id == agency_id
        )
        quot = (await db.execute(stmt)).scalar_one_or_none()
        if not quot:
            raise NotFoundError("Quotation not found")

        quot.status = QuotationStatus.ACCEPTED
        await db.commit()
        return await QuotationService.get_quotation(db, agency_id, quotation_id)

    @staticmethod
    async def list_quotations(
        db: AsyncSession,
        agency_id: uuid.UUID,
        enquiry_id: uuid.UUID | None = None,
        customer_id: uuid.UUID | None = None,
    ) -> list[QuotationRead]:
        stmt = (
            select(Quotation)
            .where(Quotation.agency_id == agency_id)
            .order_by(Quotation.created_at.desc())
        )
        if enquiry_id:
            stmt = stmt.where(Quotation.enquiry_id == enquiry_id)
        if customer_id:
            stmt = stmt.where(Quotation.customer_id == customer_id)
        result = await db.execute(stmt)
        return [QuotationRead.model_validate(q) for q in result.scalars().all()]

    @staticmethod
    async def get_printable_html(
        db: AsyncSession,
        agency_id: uuid.UUID,
        quotation_id: uuid.UUID,
    ) -> str:
        quot = await QuotationService.get_quotation(db, agency_id, quotation_id)
        terms = (
            quot.notes_terms
            or "Standard package terms apply. Advance payment required to reserve seats."
        )

        return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Quotation #{quot.quotation_number} - GhuraGhuri</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      padding: 40px;
      color: #1e293b;
    }}
    .header {{
      display: flex;
      justify-content: space-between;
      border-bottom: 2px solid #0d9488;
      padding-bottom: 20px;
    }}
    .logo {{ font-size: 24px; font-weight: bold; color: #0d9488; }}
    .title {{ font-size: 20px; font-weight: 600; text-align: right; }}
    .sub {{ font-size: 14px; font-weight: normal; color: #64748b; }}
    .details {{ margin-top: 30px; display: flex; justify-content: space-between; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 30px; }}
    th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
    th {{ background: #f8fafc; font-weight: 600; color: #475569; }}
    .total {{ font-size: 18px; font-weight: bold; color: #0f766e; text-align: right; }}
    .terms {{
      margin-top: 40px;
      font-size: 13px;
      color: #64748b;
      background: #f8fafc;
      padding: 16px;
      border-radius: 8px;
    }}
    .print-btn {{ margin-bottom: 20px; }}
    @media print {{ .print-btn {{ display: none; }} }}
  </style>
</head>
<body>
  <button class="print-btn" onclick="window.print()">Print Quotation</button>
  <div class="header">
    <div class="logo">GhuraGhuri Travel Desk</div>
    <div class="title">
      Official Tour Quotation<br>
      <span class="sub">#{quot.quotation_number} (v{quot.version})</span>
    </div>
  </div>
  <div class="details">
    <div>
      <strong>Customer:</strong> {quot.customer_name}<br>
      <strong>Date:</strong> {quot.created_at.strftime("%d %b %Y")}<br>
      <strong>Valid Until:</strong> {quot.valid_until.strftime("%d %b %Y")}
    </div>
    <div style="text-align: right;">
      <strong>Tour Package:</strong> {quot.package_title}<br>
      <strong>Travellers:</strong> {quot.travellers} Person(s)<br>
      <strong>Status:</strong> {quot.status}
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>Description</th>
        <th>Price per Person</th>
        <th>Travellers</th>
        <th>Discount</th>
        <th style="text-align: right;">Amount (BDT)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>{quot.package_title} (Tour Package)</td>
        <td>৳{quot.price_per_traveller:,.2f}</td>
        <td>{quot.travellers}</td>
        <td>৳{quot.discount:,.2f}</td>
        <td style="text-align: right;">৳{quot.total:,.2f}</td>
      </tr>
      <tr>
        <td colspan="4" style="text-align: right; font-weight: bold;">Advance Required:</td>
        <td style="text-align: right; font-weight: bold; color: #d97706;">
          ৳{quot.advance_required:,.2f}
        </td>
      </tr>
      <tr>
        <td colspan="4" style="text-align: right; font-weight: bold;">Grand Total:</td>
        <td class="total">৳{quot.total:,.2f} BDT</td>
      </tr>
    </tbody>
  </table>
  <div class="terms">
    <strong>Terms & Inclusions:</strong><br>
    {terms}
  </div>
</body>
</html>"""
