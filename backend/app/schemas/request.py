"""Schemas for AI intake analysis, rate card, media uploads, and service requests."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import PincodeCluster, ServiceCategory


class RateCardEntryOut(BaseModel):
    code: str
    category: str
    task_name: str
    min_inr: int
    max_inr: int
    unit: str
    notes: str = ""


class RateCardOut(BaseModel):
    city: str
    standard_inspection_min_inr: int
    standard_inspection_max_inr: int
    items: list[RateCardEntryOut]


class AnalyzeRequestIn(BaseModel):
    description: str = Field(..., min_length=5, max_length=1500)
    pincode_cluster: PincodeCluster | None = None
    category_hint: ServiceCategory | None = None


class AnalyzeRequestOut(BaseModel):
    category: ServiceCategory | None
    is_supported: bool
    summary: str
    estimated_min_inr: int
    estimated_max_inr: int
    requires_inspection: bool
    matched_tasks: list[str]
    clarifying_note: str
    provider: str


class UploadedImageOut(BaseModel):
    url: str
    filename: str
    size_bytes: int
    content_type: str


class UploadImagesOut(BaseModel):
    images: list[UploadedImageOut]


class CreateRequestIn(BaseModel):
    category: ServiceCategory
    pincode_cluster: PincodeCluster
    address_text: str = Field(..., min_length=5, max_length=400)
    description: str = Field(..., min_length=5, max_length=1500)
    ai_summary: str | None = Field(default=None, max_length=500)
    estimated_min_inr: int | None = Field(default=None, ge=99, le=50000)
    estimated_max_inr: int | None = Field(default=None, ge=99, le=50000)
    image_urls: list[str] = Field(default_factory=list, max_length=3)


class RequestBookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    request_id: uuid.UUID
    booking_id: uuid.UUID
    customer_id: uuid.UUID
    category: str
    pincode_cluster: str
    address_text: str
    description: str
    ai_summary: str | None
    estimated_min_inr: int | None
    estimated_max_inr: int | None
    image_urls: list[str]
    status: str
    matched_professionals_count: int = 0
    professional_id: uuid.UUID | None = None
    professional_name: str | None = None
    professional_phone: str | None = None
    final_amount_inr: int | None = None
    payment_confirmed: bool = False
    customer_rating: int | None = None
    customer_feedback: str | None = None
    created_at: datetime


class CustomerRequestListOut(BaseModel):
    items: list[RequestBookingOut]
    total: int
