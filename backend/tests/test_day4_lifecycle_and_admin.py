"""Tests for Day 4: booking lifecycle, payment confirmation, customer rating, and operator admin."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings


def _login(client: TestClient, phone: str, role: str, name: str) -> dict[str, str]:
    req = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    otp = req.json()["dev_otp"]
    res = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "otp": otp, "role": role, "full_name": name},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _create_verified_pro(
    client: TestClient, phone: str, name: str, category: str, pincode: str
) -> tuple[dict[str, str], str]:
    headers = _login(client, phone, "professional", name)
    created = client.post(
        "/api/v1/professionals/profile",
        headers=headers,
        json={
            "category": category,
            "pincode_cluster": pincode,
            "locality_name": "Bistupur",
            "experience_years": 5,
        },
    )
    prof_id = created.json()["id"]
    admin_headers = {"X-Admin-Password": get_settings().ADMIN_PASSWORD}
    client.patch(
        f"/api/v1/professionals/{prof_id}/verification",
        headers=admin_headers,
        json={"is_verified": True},
    )
    client.patch(
        "/api/v1/professionals/me/availability",
        headers=headers,
        json={"is_available": True},
    )
    return headers, prof_id


def test_full_booking_lifecycle_payment_and_rating(client: TestClient) -> None:
    pro_headers, _ = _create_verified_pro(
        client, "9876512001", "Vikram Electrician", "electrician", "831001"
    )
    cust_headers = _login(client, "9876512000", "customer", "Sunita Customer")

    created = client.post(
        "/api/v1/requests",
        headers=cust_headers,
        json={
            "category": "electrician",
            "pincode_cluster": "831001",
            "address_text": "Flat 201, Bistupur Heights",
            "description": "Ceiling fan capacitor replacement",
            "ai_summary": "Ceiling fan running slow, capacitor check",
            "estimated_min_inr": 199,
            "estimated_max_inr": 399,
        },
    )
    assert created.status_code == 201
    booking_id = created.json()["booking_id"]

    # Accept
    acc = client.post(f"/api/v1/bookings/{booking_id}/accept", headers=pro_headers)
    assert acc.status_code == 200

    # Invalid jump ACCEPTED -> COMPLETED must fail with 409
    bad_jump = client.post(
        f"/api/v1/bookings/{booking_id}/status",
        headers=pro_headers,
        json={"status": "COMPLETED"},
    )
    assert bad_jump.status_code == 409

    # ARRIVED -> IN_PROGRESS -> COMPLETED
    arrived = client.post(
        f"/api/v1/bookings/{booking_id}/status",
        headers=pro_headers,
        json={"status": "ARRIVED", "note": "Reached gate"},
    )
    assert arrived.status_code == 200
    assert arrived.json()["status"] == "ARRIVED"

    in_prog = client.post(
        f"/api/v1/bookings/{booking_id}/status",
        headers=pro_headers,
        json={"status": "IN_PROGRESS"},
    )
    assert in_prog.status_code == 200
    assert in_prog.json()["status"] == "IN_PROGRESS"

    completed = client.post(
        f"/api/v1/bookings/{booking_id}/status",
        headers=pro_headers,
        json={"status": "COMPLETED", "final_amount_inr": 250},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"
    assert completed.json()["completed_at"] is not None
    assert completed.json()["payment_confirmed"] is False

    # Confirm direct UPI/cash payment
    paid = client.post(
        f"/api/v1/bookings/{booking_id}/confirm-payment",
        headers=pro_headers,
        json={"final_amount_inr": 250},
    )
    assert paid.status_code == 200
    assert paid.json()["payment_confirmed"] is True
    assert paid.json()["final_amount_inr"] == 250

    # Customer submits 5-star rating
    rated = client.post(
        f"/api/v1/bookings/{booking_id}/rating",
        headers=cust_headers,
        json={"rating": 5, "feedback": "Quick repair and polite technician!"},
    )
    assert rated.status_code == 200
    assert rated.json()["customer_rating"] == 5

    # Duplicate rating rejected
    dup_rate = client.post(
        f"/api/v1/bookings/{booking_id}/rating",
        headers=cust_headers,
        json={"rating": 4},
    )
    assert dup_rate.status_code == 409

    # Verify professional rating_avg & completed_jobs_count updated
    pro_me = client.get("/api/v1/professionals/me", headers=pro_headers)
    assert float(pro_me.json()["rating_avg"]) == 5.0
    assert pro_me.json()["completed_jobs_count"] == 1

    # Verify customer sees assigned pro + payment + rating in /requests/my
    my_reqs = client.get("/api/v1/requests/my", headers=cust_headers)
    req_item = my_reqs.json()["items"][0]
    assert req_item["professional_name"] == "Vikram Electrician"
    assert req_item["professional_phone"] == "+919876512001"
    assert req_item["payment_confirmed"] is True
    assert req_item["customer_rating"] == 5

    # Verify all booking_events recorded in chronological order
    detail = client.get(f"/api/v1/bookings/{booking_id}", headers=cust_headers)
    assert detail.status_code == 200
    statuses = [ev["to_status"] for ev in detail.json()["events"]]
    assert statuses == [
        "SUBMITTED",
        "BROADCASTING",
        "ACCEPTED",
        "ARRIVED",
        "IN_PROGRESS",
        "COMPLETED",
        "COMPLETED",
        "COMPLETED",
    ]


def test_customer_cancellation_and_operator_admin_console(client: TestClient) -> None:
    pro1_headers, pro1_id = _create_verified_pro(
        client, "9876513001", "Arjun Plumber", "plumber", "831005"
    )
    _, pro2_id = _create_verified_pro(
        client, "9876513002", "Karan Plumber", "plumber", "831005"
    )
    cust_headers = _login(client, "9876513000", "customer", "Meena Customer")

    created = client.post(
        "/api/v1/requests",
        headers=cust_headers,
        json={
            "category": "plumber",
            "pincode_cluster": "831005",
            "address_text": "Kadma Block C",
            "description": "Kitchen tap leaking",
            "estimated_min_inr": 149,
            "estimated_max_inr": 349,
        },
    )
    booking_id = created.json()["booking_id"]

    # Operator HTML page renders login before auth, dashboard after login
    unauth_page = client.get("/admin")
    assert unauth_page.status_code == 200
    assert "LocalX Operator Admin" in unauth_page.text

    login_res = client.post(
        "/admin/login",
        data={"password": get_settings().ADMIN_PASSWORD},
        follow_redirects=False,
    )
    assert login_res.status_code == 303

    # Using cookie from login_res, /api/v1/admin/overview succeeds
    overview = client.get("/api/v1/admin/overview", cookies=login_res.cookies)
    assert overview.status_code == 200
    assert len(overview.json()["professionals"]) == 2
    assert len(overview.json()["bookings"]) == 1

    # Pro1 accepts, then stalls -> Operator reassigns to Pro2
    assert client.post(f"/api/v1/bookings/{booking_id}/accept", headers=pro1_headers).status_code == 200
    reassigned = client.post(
        f"/api/v1/admin/bookings/{booking_id}/assign",
        cookies=login_res.cookies,
        json={"professional_id": pro2_id, "note": "Pro1 stuck in traffic"},
    )
    assert reassigned.status_code == 200
    assert reassigned.json()["professional_id"] == pro2_id

    # Operator can also re-broadcast a stalled booking
    rebroadcast = client.post(
        f"/api/v1/admin/bookings/{booking_id}/rebroadcast",
        cookies=login_res.cookies,
    )
    assert rebroadcast.status_code == 200
    assert rebroadcast.json()["status"] == "BROADCASTING"

    # Customer can cancel while BROADCASTING
    cancelled = client.post(
        f"/api/v1/bookings/{booking_id}/status",
        headers=cust_headers,
        json={"status": "CANCELLED", "note": "Issue resolved"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
