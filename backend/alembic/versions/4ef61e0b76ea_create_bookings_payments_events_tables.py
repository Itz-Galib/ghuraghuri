"""create_bookings_payments_events_tables

Revision ID: 4ef61e0b76ea
Revises: ce924a05ad64
Create Date: 2026-11-27 15:45:47.107945

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4ef61e0b76ea"
down_revision: str | None = "ce924a05ad64"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BOOKING_STATUS = sa.Enum(
    "PENDING_PAYMENT",
    "CONFIRMED",
    "CANCELLED",
    "EXPIRED",
    "COMPLETED",
    name="booking_status_enum",
)
BOOKING_EVENT_TYPE = sa.Enum(
    "CREATED",
    "STATUS_CHANGED",
    "SEATS_RESERVED",
    "SEATS_RELEASED",
    "PAYMENT_SUBMITTED",
    "PAYMENT_VERIFIED",
    "PAYMENT_REJECTED",
    "CANCELLED",
    "EXPIRED",
    name="booking_event_type_enum",
)
PAYMENT_METHOD = sa.Enum(
    "BKASH",
    "NAGAD",
    "BANK_TRANSFER",
    "CASH",
    "OTHER",
    name="payment_method_enum",
)
PAYMENT_STATUS = sa.Enum(
    "SUBMITTED",
    "VERIFIED",
    "REJECTED",
    name="payment_status_enum",
)
# The enquiry source enum already exists from the enquiries migration.
EXISTING_ENQUIRY_SOURCE = postgresql.ENUM(
    "WEBSITE",
    "PHONE",
    "WALK_IN",
    "REFERRAL",
    "OTHER",
    name="enquiry_source_enum",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE SEQUENCE IF NOT EXISTS booking_number_seq")

    op.create_table(
        "bookings",
        sa.Column("agency_id", sa.UUID(), nullable=False),
        sa.Column("customer_id", sa.UUID(), nullable=False),
        sa.Column("package_id", sa.UUID(), nullable=True),
        sa.Column("departure_id", sa.UUID(), nullable=True),
        sa.Column("quotation_id", sa.UUID(), nullable=True),
        sa.Column("enquiry_id", sa.UUID(), nullable=True),
        sa.Column("booking_number", sa.String(length=50), nullable=False),
        sa.Column("travellers", sa.Integer(), nullable=False),
        sa.Column("price_per_traveller", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("advance_required", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("hold_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", BOOKING_STATUS, nullable=False),
        sa.Column("source", EXISTING_ENQUIRY_SOURCE, nullable=False),
        sa.Column("seats_released", sa.Boolean(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["agency_id"], ["agencies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["departure_id"], ["departures.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["enquiry_id"], ["enquiries.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["package_id"], ["packages.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["quotation_id"], ["quotations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bookings_agency_id", "bookings", ["agency_id"], unique=False)
    op.create_index(
        "ix_bookings_agency_number", "bookings", ["agency_id", "booking_number"], unique=True
    )
    op.create_index("ix_bookings_agency_status", "bookings", ["agency_id", "status"])
    op.create_index(
        "ix_bookings_agency_created", "bookings", ["agency_id", "created_at"]
    )
    op.create_index("ix_bookings_customer_id", "bookings", ["customer_id"])
    op.create_index(
        "ix_bookings_customer_status", "bookings", ["customer_id", "status"]
    )
    op.create_index("ix_bookings_departure_id", "bookings", ["departure_id"])
    op.create_index("ix_bookings_package_id", "bookings", ["package_id"])
    op.create_index("ix_bookings_status", "bookings", ["status"])
    op.create_index(
        "uq_bookings_agency_idempotency",
        "bookings",
        ["agency_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )
    op.create_index(
        "uq_bookings_enquiry_id",
        "bookings",
        ["enquiry_id"],
        unique=True,
        postgresql_where=sa.text("enquiry_id IS NOT NULL"),
    )
    op.create_index(
        "uq_bookings_quotation_id",
        "bookings",
        ["quotation_id"],
        unique=True,
        postgresql_where=sa.text("quotation_id IS NOT NULL"),
    )

    op.create_table(
        "booking_events",
        sa.Column("agency_id", sa.UUID(), nullable=False),
        sa.Column("booking_id", sa.UUID(), nullable=False),
        sa.Column("event_type", BOOKING_EVENT_TYPE, nullable=False),
        sa.Column("from_status", sa.String(length=50), nullable=True),
        sa.Column("to_status", sa.String(length=50), nullable=True),
        sa.Column("actor_id", sa.UUID(), nullable=True),
        sa.Column("actor_name", sa.String(length=255), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(["agency_id"], ["agencies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_booking_events_agency_id", "booking_events", ["agency_id"])
    op.create_index("ix_booking_events_booking_id", "booking_events", ["booking_id"])
    op.create_index(
        "ix_booking_events_booking_created",
        "booking_events",
        ["booking_id", "created_at"],
    )

    op.create_table(
        "payments",
        sa.Column("agency_id", sa.UUID(), nullable=False),
        sa.Column("booking_id", sa.UUID(), nullable=False),
        sa.Column("method", PAYMENT_METHOD, nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("transaction_reference", sa.String(length=255), nullable=True),
        sa.Column("sender_number", sa.String(length=50), nullable=True),
        sa.Column("status", PAYMENT_STATUS, nullable=False),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("verified_by", sa.UUID(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("proof_image_key", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["agency_id"], ["agencies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_payments_agency_id", "payments", ["agency_id"])
    op.create_index("ix_payments_agency_status", "payments", ["agency_id", "status"])
    op.create_index("ix_payments_booking_id", "payments", ["booking_id"])
    op.create_index("ix_payments_booking_status", "payments", ["booking_id", "status"])
    op.create_index("ix_payments_status", "payments", ["status"])
    op.create_index(
        "uq_payments_agency_method_reference",
        "payments",
        ["agency_id", "method", "transaction_reference"],
        unique=True,
        postgresql_where=sa.text("transaction_reference IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_payments_agency_method_reference", table_name="payments")
    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_index("ix_payments_booking_status", table_name="payments")
    op.drop_index("ix_payments_booking_id", table_name="payments")
    op.drop_index("ix_payments_agency_status", table_name="payments")
    op.drop_index("ix_payments_agency_id", table_name="payments")
    op.drop_table("payments")

    op.drop_index("ix_booking_events_booking_created", table_name="booking_events")
    op.drop_index("ix_booking_events_booking_id", table_name="booking_events")
    op.drop_index("ix_booking_events_agency_id", table_name="booking_events")
    op.drop_table("booking_events")

    op.drop_index("uq_bookings_quotation_id", table_name="bookings")
    op.drop_index("uq_bookings_enquiry_id", table_name="bookings")
    op.drop_index("uq_bookings_agency_idempotency", table_name="bookings")
    op.drop_index("ix_bookings_status", table_name="bookings")
    op.drop_index("ix_bookings_package_id", table_name="bookings")
    op.drop_index("ix_bookings_departure_id", table_name="bookings")
    op.drop_index("ix_bookings_customer_status", table_name="bookings")
    op.drop_index("ix_bookings_customer_id", table_name="bookings")
    op.drop_index("ix_bookings_agency_created", table_name="bookings")
    op.drop_index("ix_bookings_agency_status", table_name="bookings")
    op.drop_index("ix_bookings_agency_number", table_name="bookings")
    op.drop_index("ix_bookings_agency_id", table_name="bookings")
    op.drop_table("bookings")

    op.execute("DROP SEQUENCE IF EXISTS booking_number_seq")

    for enum_name in (
        "payment_status_enum",
        "payment_method_enum",
        "booking_event_type_enum",
        "booking_status_enum",
    ):
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)
