"""Tests for Professional profile creation, availability, and verification endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _auth_headers(client: TestClient, phone: str, name: str) -> dict[str, str]:
    req = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    otp = req.json()["dev_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "otp": otp, "role": "professional", "full_name": name},
    )
    token = verify.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_professional_onboarding_and_verification_flow(client: TestClient) -> None:
    headers = _auth_headers(client, "9876500001", "Ramesh Electrician")

    # Reject non-pilot category and non-pilot pincode
    bad_cat = client.post(
        "/api/v1/professionals/profile",
        headers=headers,
        json={"category": "carpenter", "pincode_cluster": "831001"},
    )
    assert bad_cat.status_code == 422

    bad_pin = client.post(
        "/api/v1/professionals/profile",
        headers=headers,
        json={"category": "electrician", "pincode_cluster": "831009"},
    )
    assert bad_pin.status_code == 422

    # Valid profile creation starts unverified and unavailable
    created = client.post(
        "/api/v1/professionals/profile",
        headers=headers,
        json={
            "category": "electrician",
            "pincode_cluster": "831001",
            "locality_name": "Bistupur",
            "experience_years": 6,
            "bio": "MCB, wiring, inverter, ceiling fan repairs",
        },
    )
    assert created.status_code == 201
    prof = created.json()
    assert prof["category"] == "electrician"
    assert prof["pincode_cluster"] == "831001"
    assert prof["is_verified"] is False
    assert prof["is_available"] is False

    # Cannot go available before manual verification
    blocked_avail = client.patch(
        "/api/v1/professionals/me/availability",
        headers=headers,
        json={"is_available": True},
    )
    assert blocked_avail.status_code == 400

    # Operator admin verifies professional
    admin_headers = {"X-Admin-Password": get_settings().ADMIN_PASSWORD}
    verified = client.patch(
        f"/api/v1/professionals/{prof['id']}/verification",
        headers=admin_headers,
        json={"is_verified": True},
    )
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True

    # Now professional can go available
    avail = client.patch(
        "/api/v1/professionals/me/availability",
        headers=headers,
        json={"is_available": True},
    )
    assert avail.status_code == 200
    assert avail.json()["is_available"] is True

    # Listing with filters returns this verified & available professional
    listed = client.get(
        "/api/v1/professionals?category=electrician&pincode_cluster=831001&is_verified=true&is_available=true",
        headers=admin_headers,
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == prof["id"]
