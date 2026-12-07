"""Day 1 initial schema: users, otp_challenges, professionals, requests, bookings, booking_events.

Revision ID: 0001_day1_initial
Revises:
Create Date: 2026-12-04
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_day1_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("phone", sa.String(20), nullable=False, unique=True),
        sa.Column("full_name", sa.String(120), nullable=True),
        sa.Column("role", sa.String(20), nullable=False, server_default="customer"),
        sa.Column("default_pincode", sa.String(10), nullable=True),
        sa.Column("fcm_token", sa.String(512), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('customer', 'professional', 'admin')", name="ck_users_role"),
        sa.CheckConstraint(
            "default_pincode IS NULL OR default_pincode IN ('831001', '831005')",
            name="ck_users_default_pincode",
        ),
    )
    op.create_index("ix_users_phone", "users", ["phone"], unique=True)

    op.create_table(
        "otp_challenges",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("otp_hash", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("consumed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_otp_challenges_phone", "otp_challenges", ["phone"])

    op.create_table(
        "professionals",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("pincode_cluster", sa.String(10), nullable=False),
        sa.Column("locality_name", sa.String(100), nullable=True),
        sa.Column("experience_years", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("rating_avg", sa.Numeric(3, 2), nullable=False, server_default="0.00"),
        sa.Column("completed_jobs_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("category IN ('electrician', 'plumber')", name="ck_professionals_category"),
        sa.CheckConstraint(
            "pincode_cluster IN ('831001', '831005')",
            name="ck_professionals_pincode_cluster",
        ),
        sa.CheckConstraint("experience_years >= 0", name="ck_professionals_experience_non_negative"),
    )
    op.create_index(
        "ix_professionals_broadcast_match",
        "professionals",
        ["category", "pincode_cluster", "is_verified", "is_available"],
    )

    op.create_table(
        "requests",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "customer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("pincode_cluster", sa.String(10), nullable=False),
        sa.Column("address_text", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("estimated_min_inr", sa.Integer(), nullable=True),
        sa.Column("estimated_max_inr", sa.Integer(), nullable=True),
        sa.Column("image_urls", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(32), nullable=False, server_default="SUBMITTED"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("category IN ('electrician', 'plumber')", name="ck_requests_category"),
        sa.CheckConstraint(
            "pincode_cluster IN ('831001', '831005')",
            name="ck_requests_pincode_cluster",
        ),
        sa.CheckConstraint(
            "status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')",
            name="ck_requests_status",
        ),
    )
    op.create_index("ix_requests_customer_id", "requests", ["customer_id"])

    op.create_table(
        "bookings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "request_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("requests.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "customer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "professional_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("professionals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("pincode_cluster", sa.String(10), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="SUBMITTED"),
        sa.Column("final_amount_inr", sa.Integer(), nullable=True),
        sa.Column("payment_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("customer_rating", sa.Integer(), nullable=True),
        sa.Column("customer_feedback", sa.Text(), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("category IN ('electrician', 'plumber')", name="ck_bookings_category"),
        sa.CheckConstraint(
            "pincode_cluster IN ('831001', '831005')",
            name="ck_bookings_pincode_cluster",
        ),
        sa.CheckConstraint(
            "status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')",
            name="ck_bookings_status",
        ),
        sa.CheckConstraint(
            "customer_rating IS NULL OR (customer_rating >= 1 AND customer_rating <= 5)",
            name="ck_bookings_rating_range",
        ),
    )
    op.create_index(
        "ix_bookings_broadcast_feed",
        "bookings",
        ["status", "category", "pincode_cluster"],
    )
    op.create_index("ix_bookings_customer_id", "bookings", ["customer_id"])
    op.create_index("ix_bookings_professional_id", "bookings", ["professional_id"])

    op.create_table(
        "booking_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "booking_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("bookings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", sa.String(32), nullable=True),
        sa.Column("to_status", sa.String(32), nullable=False),
        sa.Column(
            "actor_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "to_status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')",
            name="ck_booking_events_to_status",
        ),
    )
    op.create_index("ix_booking_events_booking_id", "booking_events", ["booking_id"])


def downgrade() -> None:
    op.drop_index("ix_booking_events_booking_id", table_name="booking_events")
    op.drop_table("booking_events")
    op.drop_index("ix_bookings_professional_id", table_name="bookings")
    op.drop_index("ix_bookings_customer_id", table_name="bookings")
    op.drop_index("ix_bookings_broadcast_feed", table_name="bookings")
    op.drop_table("bookings")
    op.drop_index("ix_requests_customer_id", table_name="requests")
    op.drop_table("requests")
    op.drop_index("ix_professionals_broadcast_match", table_name="professionals")
    op.drop_table("professionals")
    op.drop_index("ix_otp_challenges_phone", table_name="otp_challenges")
    op.drop_table("otp_challenges")
    op.drop_index("ix_users_phone", table_name="users")
    op.drop_table("users")
