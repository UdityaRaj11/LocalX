"""Tests for Phone OTP authentication and user profile endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import OtpChallenge


def test_health_and_pilot_meta(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    meta = client.get("/api/v1/meta/pilot")
    assert meta.status_code == 200
    data = meta.json()
    assert [c["code"] for c in data["categories"]] == ["electrician", "plumber"]
    assert [p["code"] for p in data["pincode_clusters"]] == ["831001", "831005"]


def test_otp_login_and_profile_update(client: TestClient) -> None:
    req = client.post("/api/v1/auth/otp/request", json={"phone": "9876543210"})
    assert req.status_code == 200
    body = req.json()
    assert body["phone"] == "+919876543210"
    assert body["dev_otp"] is not None

    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={
            "phone": "+919876543210",
            "otp": body["dev_otp"],
            "role": "customer",
            "full_name": "Priya Singh",
        },
    )
    assert verify.status_code == 200
    token_data = verify.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["user"]["phone"] == "+919876543210"
    assert token_data["user"]["role"] == "customer"
    assert token_data["user"]["full_name"] == "Priya Singh"

    headers = {"Authorization": f"Bearer {token_data['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["phone"] == "+919876543210"

    updated = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"default_pincode": "831001", "role": "professional"},
    )
    assert updated.status_code == 200
    assert updated.json()["default_pincode"] == "831001"
    assert updated.json()["role"] == "professional"


def test_invalid_phone_rejected(client: TestClient) -> None:
    res = client.post("/api/v1/auth/otp/request", json={"phone": "12345"})
    assert res.status_code == 422


def test_wrong_otp_and_lockout(client: TestClient) -> None:
    req = client.post("/api/v1/auth/otp/request", json={"phone": "9123456789"})
    assert req.status_code == 200
    valid_otp = req.json()["dev_otp"]
    wrong_otp = "000000" if valid_otp != "000000" else "111111"

    for _ in range(5):
        res = client.post(
            "/api/v1/auth/otp/verify",
            json={"phone": "9123456789", "otp": wrong_otp},
        )
        assert res.status_code == 401

    locked = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": "9123456789", "otp": valid_otp},
    )
    assert locked.status_code == 429


def test_expired_otp_rejected(client: TestClient, db_session: Session) -> None:
    req = client.post("/api/v1/auth/otp/request", json={"phone": "9988776655"})
    assert req.status_code == 200
    otp = req.json()["dev_otp"]

    challenge = db_session.query(OtpChallenge).filter(OtpChallenge.phone == "+919988776655").first()
    assert challenge is not None
    challenge.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
    db_session.commit()

    res = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": "9988776655", "otp": otp},
    )
    assert res.status_code == 400
    assert "expired" in res.json()["detail"].lower()
