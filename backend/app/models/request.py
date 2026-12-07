"""Customer service request ORM model (table: requests)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import BookingStatus
from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ServiceRequest(Base):
    __tablename__ = "requests"
    __table_args__ = (
        CheckConstraint(
            "category IN ('electrician', 'plumber')",
            name="ck_requests_category",
        ),
        CheckConstraint(
            "pincode_cluster IN ('831001', '831005')",
            name="ck_requests_pincode_cluster",
        ),
        CheckConstraint(
            "status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')",
            name="ck_requests_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    pincode_cluster: Mapped[str] = mapped_column(String(10), nullable=False)
    address_text: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_min_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_max_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    image_urls: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=BookingStatus.SUBMITTED.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
