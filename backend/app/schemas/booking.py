"""Schemas for Day 3 & Day 4 booking lifecycle, ratings, and notifications."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import BookingStatus


class BookingEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    from_status: str | None
    to_status: str
    actor_user_id: uuid.UUID | None
    note: str | None
    created_at: datetime


class BroadcastJobFeedItemOut(BaseModel):
    booking_id: uuid.UUID
    request_id: uuid.UUID
    category: str
    pincode_cluster: str
    locality_label: str
    summary: str
    estimated_min_inr: int | None
    estimated_max_inr: int | None
    image_urls: list[str]
    status: str
    created_at: datetime


class BroadcastJobFeedOut(BaseModel):
    eligible: bool
    eligibility_reason: str | None = None
    items: list[BroadcastJobFeedItemOut]
    total: int


class AssignedBookingOut(BaseModel):
    booking_id: uuid.UUID
    request_id: uuid.UUID
    category: str
    pincode_cluster: str
    locality_label: str
    summary: str
    description: str
    address_text: str
    customer_name: str | None
    customer_phone: str
    professional_id: uuid.UUID | None = None
    professional_name: str | None = None
    professional_phone: str | None = None
    estimated_min_inr: int | None
    estimated_max_inr: int | None
    final_amount_inr: int | None = None
    payment_confirmed: bool = False
    customer_rating: int | None = None
    customer_feedback: str | None = None
    image_urls: list[str]
    status: str
    accepted_at: datetime | None
    completed_at: datetime | None = None
    created_at: datetime
    events: list[BookingEventOut] = Field(default_factory=list)


class AssignedBookingListOut(BaseModel):
    items: list[AssignedBookingOut]
    total: int


class AcceptBookingOut(BaseModel):
    message: str
    booking: AssignedBookingOut


class BookingStatusUpdateIn(BaseModel):
    status: BookingStatus
    note: str | None = Field(default=None, max_length=300)
    final_amount_inr: int | None = Field(default=None, ge=0, le=100000)
    payment_confirmed: bool | None = None


class ConfirmPaymentIn(BaseModel):
    final_amount_inr: int | None = Field(default=None, ge=0, le=100000)
    note: str | None = Field(default=None, max_length=300)


class BookingRatingIn(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    feedback: str | None = Field(default=None, max_length=500)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    booking_id: uuid.UUID | None
    event_type: str
    title: str
    body: str
    payload: dict[str, Any]
    is_read: bool
    created_at: datetime


class NotificationListOut(BaseModel):
    items: list[NotificationOut]
    unread_count: int
    ntfy_topic: str | None = None
