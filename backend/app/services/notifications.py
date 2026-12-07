"""Free real-time notification hub: DB persistence + WebSocket push + optional ntfy.sh."""

from __future__ import annotations

import asyncio
import logging
import uuid
from collections import defaultdict
from typing import Any

import httpx
from fastapi import WebSocket
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notification import Notification

logger = logging.getLogger(__name__)


class WebSocketNotificationHub:
    """In-memory WebSocket connection registry keyed by user_id."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[user_id].add(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        sockets = self._connections.get(user_id)
        if not sockets:
            return
        sockets.discard(websocket)
        if not sockets:
            self._connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict[str, Any]) -> None:
        sockets = list(self._connections.get(user_id, ()))
        for ws in sockets:
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(user_id, ws)

    def push_sync_best_effort(self, user_id: str, message: dict[str, Any]) -> None:
        """Schedule a WebSocket send from a synchronous route handler if an event loop is running."""
        if user_id not in self._connections:
            return
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.send_to_user(user_id, message))
        except RuntimeError:
            # No running asyncio loop (e.g., sync TestClient or background script)
            pass


notification_hub = WebSocketNotificationHub()


def build_ntfy_topic(professional_id: uuid.UUID | str) -> str:
    prefix = get_settings().NTFY_TOPIC_PREFIX.strip().strip("/")
    return f"{prefix}-{professional_id}"


def send_ntfy_push(
    *,
    topic: str,
    title: str,
    body: str,
    tags: str = "wrench,loudspeaker",
    priority: str = "4",
    http_client: httpx.Client | None = None,
) -> bool:
    """Send a free HTTP push alert via ntfy (ntfy.sh or self-hosted ntfy server)."""
    settings = get_settings()
    base_url = settings.NTFY_BASE_URL.rstrip("/")
    url = f"{base_url}/{topic}"
    safe_title = title.replace("•", "-").encode("ascii", "ignore").decode("ascii").strip() or "LocalX Alert"
    headers = {
        "Title": safe_title,
        "Priority": priority,
        "Tags": tags,
    }
    try:
        if http_client is not None:
            response = http_client.post(
                url,
                content=body.encode("utf-8"),
                headers=headers,
                timeout=settings.NTFY_TIMEOUT_SECONDS,
            )
        else:
            with httpx.Client(timeout=settings.NTFY_TIMEOUT_SECONDS) as client:
                response = client.post(url, content=body.encode("utf-8"), headers=headers)
        response.raise_for_status()
        return True
    except Exception as exc:
        logger.warning("ntfy push failed for topic %s: %s", topic, exc)
        return False


def create_and_dispatch_notification(
    db: Session,
    *,
    user_id: uuid.UUID,
    booking_id: uuid.UUID | None,
    event_type: str,
    title: str,
    body: str,
    payload: dict[str, Any] | None = None,
    ntfy_topic: str | None = None,
    http_client: httpx.Client | None = None,
) -> Notification:
    """Persist an in-app notification, emit WebSocket push, and optionally send ntfy push."""
    settings = get_settings()
    clean_payload = payload or {}

    record = Notification(
        user_id=user_id,
        booking_id=booking_id,
        event_type=event_type,
        title=title,
        body=body,
        payload=clean_payload,
        is_read=False,
    )
    db.add(record)
    db.flush()

    ws_event = {
        "id": str(record.id),
        "event_type": event_type,
        "booking_id": str(booking_id) if booking_id else None,
        "title": title,
        "body": body,
        "payload": clean_payload,
    }
    notification_hub.push_sync_best_effort(str(user_id), ws_event)

    if settings.NTFY_ENABLED and ntfy_topic:
        send_ntfy_push(
            topic=ntfy_topic,
            title=title,
            body=body,
            http_client=http_client,
        )

    return record
