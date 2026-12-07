"""In-app notifications & real-time WebSocket stream endpoints (Day 3)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import TokenError, decode_access_token
from app.models.notification import Notification
from app.models.professional import Professional
from app.models.user import User
from app.schemas.booking import NotificationListOut, NotificationOut
from app.services.notifications import build_ntfy_topic, notification_hub

router = APIRouter(tags=["notifications"])


@router.get("/notifications/my", response_model=NotificationListOut)
def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationListOut:
    """List recent notifications for the authenticated user."""
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )

    prof = db.query(Professional).filter(Professional.user_id == current_user.id).first()
    ntfy_topic = build_ntfy_topic(prof.id) if prof is not None else None

    return NotificationListOut(
        items=[NotificationOut.model_validate(item) for item in items],
        unread_count=unread_count,
        ntfy_topic=ntfy_topic,
    )


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationOut:
    """Mark a notification as read."""
    item = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
        .first()
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    item.is_read = True
    db.commit()
    db.refresh(item)
    return NotificationOut.model_validate(item)


@router.websocket("/ws/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: str | None = Query(default=None),
) -> None:
    """Real-time WebSocket notification channel authenticated via JWT."""
    bearer = token
    if not bearer:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            bearer = auth_header[7:].strip()

    if not bearer:
        await websocket.close(code=1008, reason="Missing auth token")
        return

    try:
        payload = decode_access_token(bearer)
        user_id = str(uuid.UUID(str(payload["sub"])))
    except (TokenError, ValueError):
        await websocket.close(code=1008, reason="Invalid or expired token")
        return

    await notification_hub.connect(user_id, websocket)
    try:
        while True:
            # Keep connection open and handle optional client pings
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event_type": "PONG"})
    except WebSocketDisconnect:
        notification_hub.disconnect(user_id, websocket)
    except Exception:
        notification_hub.disconnect(user_id, websocket)
