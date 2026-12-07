"""Professional profile ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Professional(Base):
    __tablename__ = "professionals"
    __table_args__ = (
        CheckConstraint(
            "category IN ('electrician', 'plumber')",
            name="ck_professionals_category",
        ),
        CheckConstraint(
            "pincode_cluster IN ('831001', '831005')",
            name="ck_professionals_pincode_cluster",
        ),
        CheckConstraint(
            "experience_years >= 0",
            name="ck_professionals_experience_non_negative",
        ),
        Index(
            "ix_professionals_broadcast_match",
            "category",
            "pincode_cluster",
            "is_verified",
            "is_available",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    pincode_cluster: Mapped[str] = mapped_column(String(10), nullable=False)
    locality_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rating_avg: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False, default=Decimal("0.00")
    )
    completed_jobs_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    user = relationship("User", back_populates="professional_profile")
