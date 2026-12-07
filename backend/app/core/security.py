"""Security helpers: Indian phone normalization, OTP hashing, and HS256 JWT tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.config import get_settings

_INDIAN_PHONE_RE = re.compile(r"^(?:\+91|91|0)?([6-9]\d{9})$")


def normalize_indian_phone(raw_phone: str) -> str:
    """Normalize an Indian mobile number to E.164 (+91XXXXXXXXXX).

    Raises ValueError if the input is not a valid 10-digit Indian mobile number.
    """
    cleaned = re.sub(r"[\s\-()]+", "", raw_phone.strip())
    match = _INDIAN_PHONE_RE.match(cleaned)
    if not match:
        raise ValueError(
            "Invalid Indian mobile number. Enter a 10-digit number starting with 6-9."
        )
    return f"+91{match.group(1)}"


def generate_otp_code(length: int = 6) -> str:
    """Generate a cryptographically random numeric OTP."""
    upper = 10**length
    value = secrets.randbelow(upper)
    return str(value).zfill(length)


def hash_otp(phone: str, otp: str) -> str:
    """Compute keyed HMAC-SHA256 hash of an OTP bound to the phone number."""
    secret = get_settings().JWT_SECRET_KEY.encode("utf-8")
    msg = f"{phone}:{otp}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_otp_hash(phone: str, otp: str, expected_hash: str) -> bool:
    """Constant-time verification of an OTP against its stored hash."""
    candidate = hash_otp(phone, otp)
    return hmac.compare_digest(candidate, expected_hash)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> tuple[str, int]:
    """Create a signed HS256 JWT token and return (token, expires_in_seconds)."""
    settings = get_settings()
    ttl_minutes = expires_minutes or settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    exp_dt = now + timedelta(minutes=ttl_minutes)

    payload: dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int(exp_dt.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)

    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    sig = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    token = f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"
    return token, ttl_minutes * 60


class TokenError(Exception):
    """Raised when a bearer token is invalid or expired."""


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify signature and expiration of an HS256 JWT token."""
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise TokenError("Malformed token")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()

    try:
        actual_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise TokenError("Invalid token encoding") from exc

    if not hmac.compare_digest(actual_sig, expected_sig):
        raise TokenError("Invalid token signature")

    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(time.time()):
        raise TokenError("Token has expired")

    if not payload.get("sub"):
        raise TokenError("Token missing subject")

    return payload
