"""Authentication and user profile schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import PincodeCluster
from app.core.security import normalize_indian_phone


class OtpRequestIn(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20, examples=["9876543210", "+919876543210"])

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_indian_phone(value)


class OtpRequestOut(BaseModel):
    phone: str
    expires_in_seconds: int
    message: str
    dev_otp: str | None = None


class OtpVerifyIn(BaseModel):
    phone: str = Field(..., min_length=10, max_length=20)
    otp: str = Field(..., min_length=4, max_length=8, pattern=r"^\d+$")
    role: Literal["customer", "professional"] = "customer"
    full_name: str | None = Field(default=None, min_length=2, max_length=120)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_indian_phone(value)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phone: str
    full_name: str | None
    role: str
    default_pincode: str | None
    is_active: bool
    has_professional_profile: bool = False
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: UserOut


class UserUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    role: Literal["customer", "professional"] | None = None
    default_pincode: PincodeCluster | None = None
    fcm_token: str | None = Field(default=None, max_length=512)
