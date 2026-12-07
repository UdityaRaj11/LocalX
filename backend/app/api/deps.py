"""Reusable FastAPI dependencies for authentication and role enforcement."""

from __future__ import annotations

import hmac
import uuid

from fastapi import Cookie, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.database import get_db
from app.core.security import TokenError, decode_access_token
from app.models.professional import Professional
from app.models.user import User

_bearer_scheme = HTTPBearer(auto_error=False)
ADMIN_SESSION_COOKIE = "localx_admin_session"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(str(payload["sub"]))
    except (TokenError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_professional(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Professional:
    profile = db.query(Professional).filter(Professional.user_id == current_user.id).first()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Professional profile not found. Please complete onboarding first.",
        )
    return profile


def is_operator_admin_authenticated(
    *,
    x_admin_password: str | None = None,
    admin_cookie: str | None = None,
    credentials: HTTPAuthorizationCredentials | None = None,
    db: Session | None = None,
) -> bool:
    settings = get_settings()
    if x_admin_password and hmac.compare_digest(x_admin_password, settings.ADMIN_PASSWORD):
        return True

    if admin_cookie:
        try:
            payload = decode_access_token(admin_cookie)
            if payload.get("sub") == "operator-admin" and payload.get("role") == UserRole.ADMIN.value:
                return True
        except TokenError:
            pass

    if credentials and credentials.credentials and db is not None:
        try:
            user = get_current_user(credentials=credentials, db=db)
            if user.role == UserRole.ADMIN.value:
                return True
        except HTTPException:
            pass

    return False


def require_operator_admin(
    x_admin_password: str | None = Header(default=None, alias="X-Admin-Password"),
    localx_admin_session: str | None = Cookie(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> None:
    """Allow access via operator admin password header, signed admin cookie, or admin bearer token."""
    if is_operator_admin_authenticated(
        x_admin_password=x_admin_password,
        admin_cookie=localx_admin_session,
        credentials=credentials,
        db=db,
    ):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Operator admin credentials required",
    )
