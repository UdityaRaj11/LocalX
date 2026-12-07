"""Professional profile request and response schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import PincodeCluster, ServiceCategory


class ProfessionalProfileUpsertIn(BaseModel):
    category: ServiceCategory
    pincode_cluster: PincodeCluster
    locality_name: str | None = Field(default=None, max_length=100)
    experience_years: int = Field(default=0, ge=0, le=60)
    bio: str | None = Field(default=None, max_length=500)


class ProfessionalProfileUpdateIn(BaseModel):
    category: ServiceCategory | None = None
    pincode_cluster: PincodeCluster | None = None
    locality_name: str | None = Field(default=None, max_length=100)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    bio: str | None = Field(default=None, max_length=500)
    is_available: bool | None = None


class ProfessionalAvailabilityIn(BaseModel):
    is_available: bool


class ProfessionalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    phone: str
    full_name: str | None
    category: str
    pincode_cluster: str
    locality_name: str | None
    experience_years: int
    bio: str | None
    is_verified: bool
    is_available: bool
    rating_avg: Decimal
    completed_jobs_count: int
    created_at: datetime
    updated_at: datetime


class ProfessionalListOut(BaseModel):
    items: list[ProfessionalOut]
    total: int
