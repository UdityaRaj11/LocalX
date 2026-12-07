"""Tests for Day 2: Groq AI intake, Jamshedpur rate card, compressed image upload, and request submission."""

from __future__ import annotations

import json
from pathlib import Path
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.booking import Booking, BookingEvent
from app.services.groq_intake import analyze_request_with_groq


def _customer_headers(client: TestClient, phone: str = "9876511111") -> dict[str, str]:
    req = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    otp = req.json()["dev_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "otp": otp, "role": "customer", "full_name": "Neha Sharma"},
    )
    return {"Authorization": f"Bearer {verify.json()['access_token']}"}


def test_jamshedpur_rate_card_endpoint(client: TestClient) -> None:
    res = client.get("/api/v1/requests/rate-card")
    assert res.status_code == 200
    body = res.json()
    assert body["standard_inspection_min_inr"] == 149
    assert body["standard_inspection_max_inr"] == 199
    categories = {item["category"] for item in body["items"]}
    assert categories == {"electrician", "plumber"}


def test_analyze_request_uses_groq_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_key")

    captured: dict[str, object] = {}

    def _handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "category": "plumber",
                                    "is_supported": True,
                                    "summary": "Kitchen sink outlet pipe leaking continuously.",
                                    "estimated_min_inr": 249,
                                    "estimated_max_inr": 549,
                                    "requires_inspection": True,
                                    "matched_tasks": [
                                        "Sink / Washbasin / Exposed Pipe Leak Repair"
                                    ],
                                    "clarifying_note": "Spare PVC coupling charged extra at MRP if needed.",
                                }
                            )
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(_handler)
    with httpx.Client(transport=transport) as mock_client:
        result = analyze_request_with_groq(
            description="Water is leaking from the pipe under my kitchen sink.",
            pincode_cluster="831001",
            http_client=mock_client,
        )

    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["auth"] == "Bearer gsk_test_key"
    assert result["provider"] == "groq"
    assert result["category"] == "plumber"
    assert result["is_supported"] is True
    assert result["estimated_min_inr"] == 249
    assert result["estimated_max_inr"] == 549


def test_analyze_endpoint_fallback_and_unsupported(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    headers = _customer_headers(client)

    elec = client.post(
        "/api/v1/requests/analyze",
        headers=headers,
        json={
            "description": "Bedroom ceiling fan is running very slow and MCB tripped twice",
            "pincode_cluster": "831001",
        },
    )
    assert elec.status_code == 200
    data = elec.json()
    assert data["category"] == "electrician"
    assert data["is_supported"] is True
    assert data["estimated_min_inr"] <= data["estimated_max_inr"]
    assert data["provider"] == "fallback_rate_card"

    unsupported = client.post(
        "/api/v1/requests/analyze",
        headers=headers,
        json={"description": "Looking for a daily house maid for cooking and cleaning"},
    )
    assert unsupported.status_code == 200
    assert unsupported.json()["is_supported"] is False
    assert unsupported.json()["category"] is None


def test_upload_request_images_validation_and_storage(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "MAX_IMAGE_SIZE_BYTES", 1024)
    headers = _customer_headers(client, "9876522222")

    valid_jpeg = b"\xff\xd8\xff\xe0" + b"0" * 64
    valid_png = b"\x89PNG\r\n\x1a\n" + b"0" * 64

    # 2 valid images succeed
    res = client.post(
        "/api/v1/uploads/request-images",
        headers=headers,
        files=[
            ("files", ("leak1.jpg", valid_jpeg, "image/jpeg")),
            ("files", ("leak2.png", valid_png, "image/png")),
        ],
    )
    assert res.status_code == 201
    images = res.json()["images"]
    assert len(images) == 2
    assert images[0]["url"].startswith("/uploads/requests/")

    # More than 3 images rejected
    too_many = client.post(
        "/api/v1/uploads/request-images",
        headers=headers,
        files=[("files", (f"img{i}.jpg", valid_jpeg, "image/jpeg")) for i in range(4)],
    )
    assert too_many.status_code == 400

    # Unsupported MIME type rejected
    bad_mime = client.post(
        "/api/v1/uploads/request-images",
        headers=headers,
        files=[("files", ("doc.pdf", b"%PDF-1.4", "application/pdf"))],
    )
    assert bad_mime.status_code == 415

    # Invalid magic bytes rejected
    spoofed = client.post(
        "/api/v1/uploads/request-images",
        headers=headers,
        files=[("files", ("fake.jpg", b"NOT_A_JPEG", "image/jpeg"))],
    )
    assert spoofed.status_code == 400

    # Oversized compressed image rejected
    oversized = client.post(
        "/api/v1/uploads/request-images",
        headers=headers,
        files=[("files", ("big.jpg", b"\xff\xd8\xff\xe0" + b"1" * 2048, "image/jpeg"))],
    )
    assert oversized.status_code == 413


def test_create_and_list_customer_requests(
    client: TestClient, db_session: Session
) -> None:
    headers = _customer_headers(client, "9876533333")

    created = client.post(
        "/api/v1/requests",
        headers=headers,
        json={
            "category": "plumber",
            "pincode_cluster": "831005",
            "address_text": "Flat 302, Green Park, Kadma",
            "description": "Bathroom tap is dripping non-stop",
            "ai_summary": "Plumber job: Bathroom tap washer/spindle repair",
            "estimated_min_inr": 149,
            "estimated_max_inr": 349,
            "image_urls": ["/uploads/requests/test/a.jpg"],
        },
    )
    assert created.status_code == 201
    item = created.json()
    assert item["status"] == "BROADCASTING"
    assert item["category"] == "plumber"
    assert item["estimated_min_inr"] == 149
    assert item["estimated_max_inr"] == 349
    assert len(item["image_urls"]) == 1

    # Verify booking + SUBMITTED/BROADCASTING booking_events created atomically
    booking = db_session.get(Booking, uuid.UUID(item["booking_id"]))
    assert booking is not None
    assert booking.status == "BROADCASTING"
    events = (
        db_session.query(BookingEvent)
        .filter(BookingEvent.booking_id == booking.id)
        .order_by(BookingEvent.created_at.asc())
        .all()
    )
    assert [e.to_status for e in events] == ["SUBMITTED", "BROADCASTING"]

    # Reject > 3 image URLs
    too_many_urls = client.post(
        "/api/v1/requests",
        headers=headers,
        json={
            "category": "electrician",
            "pincode_cluster": "831001",
            "address_text": "Bistupur Qtr 45",
            "description": "Switchboard burnt",
            "image_urls": ["1", "2", "3", "4"],
        },
    )
    assert too_many_urls.status_code == 422

    listed = client.get("/api/v1/requests/my", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["request_id"] == item["request_id"]
