"""Phone OTP authentication and current-user profile endpoints."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    generate_otp_code,
    hash_otp,
    verify_otp_hash,
)
from app.models.professional import Professional
from app.models.user import OtpChallenge, User
from app.schemas.auth import (
    OtpRequestIn,
    OtpRequestOut,
    OtpVerifyIn,
    TokenOut,
    UserOut,
    UserUpdateIn,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


def _to_user_out(user: User, db: Session) -> UserOut:
    has_prof = (
        db.query(Professional.id).filter(Professional.user_id == user.id).first() is not None
    )
    return UserOut(
        id=user.id,
        phone=user.phone,
        full_name=user.full_name,
        role=user.role,
        default_pincode=user.default_pincode,
        is_active=user.is_active,
        has_professional_profile=has_prof,
        created_at=user.created_at,
    )


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


@router.post("/otp/request", response_model=OtpRequestOut)
def request_otp(payload: OtpRequestIn, db: Session = Depends(get_db)) -> OtpRequestOut:
    """Issue a time-limited phone OTP challenge for login/registration."""
    settings = get_settings()
    phone = payload.phone
    now = datetime.now(timezone.utc)

    # Invalidate any prior unconsumed challenges for this phone.
    (
        db.query(OtpChallenge)
        .filter(OtpChallenge.phone == phone, OtpChallenge.consumed.is_(False))
        .update({"consumed": True}, synchronize_session=False)
    )

    otp_code = generate_otp_code(6)
    challenge = OtpChallenge(
        phone=phone,
        otp_hash=hash_otp(phone, otp_code),
        expires_at=now + timedelta(seconds=settings.OTP_EXPIRE_SECONDS),
        attempts=0,
        consumed=False,
    )
    db.add(challenge)
    db.commit()

    # In MVP Day 1, SMS provider (MSG91/Firebase) can be plugged in here.
    logger.info("OTP challenge generated for %s", phone)

    dev_echo = (
        otp_code
        if settings.OTP_DEV_ECHO and settings.ENVIRONMENT.lower() != "production"
        else None
    )

    return OtpRequestOut(
        phone=phone,
        expires_in_seconds=settings.OTP_EXPIRE_SECONDS,
        message="OTP sent to your mobile number.",
        dev_otp=dev_echo,
    )


@router.post("/otp/verify", response_model=TokenOut)
def verify_otp(payload: OtpVerifyIn, db: Session = Depends(get_db)) -> TokenOut:
    """Verify phone OTP, create user on first login, and issue a JWT bearer token."""
    settings = get_settings()
    phone = payload.phone
    now = datetime.now(timezone.utc)

    static_dev_bypass = (
        settings.ENVIRONMENT.lower() != "production"
        and bool(settings.OTP_DEV_STATIC_CODE)
        and payload.otp == settings.OTP_DEV_STATIC_CODE
    )

    challenge = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.phone == phone, OtpChallenge.consumed.is_(False))
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )

    if not static_dev_bypass:
        if challenge is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active OTP request found for this phone number. Please request a new OTP.",
            )

        if _ensure_utc(challenge.expires_at) < now:
            challenge.consumed = True
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OTP has expired. Please request a new OTP.",
            )

        if challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
            challenge.consumed = True
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum OTP verification attempts exceeded. Please request a new OTP.",
            )

        if not verify_otp_hash(phone, payload.otp, challenge.otp_hash):
            challenge.attempts += 1
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid OTP code.",
            )

        challenge.consumed = True
    elif challenge is not None:
        challenge.consumed = True

    user = db.query(User).filter(User.phone == phone).first()
    if user is None:
        user = User(
            phone=phone,
            full_name=payload.full_name,
            role=payload.role,
            is_active=True,
        )
        db.add(user)
    else:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account has been deactivated. Contact LocalX support.",
            )
        if payload.full_name and not user.full_name:
            user.full_name = payload.full_name
        if user.role != "admin":
            user.role = payload.role

    db.commit()
    db.refresh(user)

    token, expires_in = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role, "phone": user.phone},
    )

    return TokenOut(
        access_token=token,
        token_type="bearer",
        expires_in_seconds=expires_in,
        user=_to_user_out(user, db),
    )


@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Return the authenticated user's profile."""
    return _to_user_out(current_user, db)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update the authenticated user's name, active mode (customer/professional), pincode, or FCM token."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.role is not None and current_user.role != "admin":
        current_user.role = payload.role
    if payload.default_pincode is not None:
        current_user.default_pincode = payload.default_pincode.value
    if payload.fcm_token is not None:
        current_user.fcm_token = payload.fcm_token

    db.commit()
    db.refresh(current_user)
    return _to_user_out(current_user, db)
