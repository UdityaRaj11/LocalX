"""Tests for Day 3: job broadcast matching, free notifications, and atomic acceptance."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.notifications import send_ntfy_push


def _login(
    client: TestClient, phone: str, role: str, full_name: str
) -> dict[str, str]:
    req = client.post("/api/v1/auth/otp/request", json={"phone": phone})
    otp = req.json()["dev_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "otp": otp, "role": role, "full_name": full_name},
    )
    return {"Authorization": f"Bearer {verify.json()['access_token']}"}


def _onboard_pro(
    client: TestClient,
    *,
    phone: str,
    name: str,
    category: str,
    pincode_cluster: str,
    verify: bool,
    available: bool,
) -> tuple[dict[str, str], str]:
    headers = _login(client, phone, "professional", name)
    created = client.post(
        "/api/v1/professionals/profile",
        headers=headers,
        json={
            "category": category,
            "pincode_cluster": pincode_cluster,
            "locality_name": "Bistupur" if pincode_cluster == "831001" else "Kadma",
            "experience_years": 4,
        },
    )
    assert created.status_code == 201
    prof_id = created.json()["id"]

    if verify:
        admin_headers = {"X-Admin-Password": get_settings().ADMIN_PASSWORD}
        res_v = client.patch(
            f"/api/v1/professionals/{prof_id}/verification",
            headers=admin_headers,
            json={"is_verified": True},
        )
        assert res_v.status_code == 200
    if verify and available:
        res_a = client.patch(
            "/api/v1/professionals/me/availability",
            headers=headers,
            json={"is_available": True},
        )
        assert res_a.status_code == 200

    return headers, prof_id


def test_broadcast_matches_only_verified_available_category_pincode(
    client: TestClient,
) -> None:
    # Matched pros (2 electricans in 831001, verified & available)
    pro1_headers, _ = _onboard_pro(
        client,
        phone="9876501001",
        name="Pro One",
        category="electrician",
        pincode_cluster="831001",
        verify=True,
        available=True,
    )
    pro2_headers, _ = _onboard_pro(
        client,
        phone="9876501002",
        name="Pro Two",
        category="electrician",
        pincode_cluster="831001",
        verify=True,
        available=True,
    )
    # Non-matching pros: offline, unverified, wrong category, wrong pincode
    offline_headers, _ = _onboard_pro(
        client,
        phone="9876501003",
        name="Offline Pro",
        category="electrician",
        pincode_cluster="831001",
        verify=True,
        available=False,
    )
    unverified_headers, _ = _onboard_pro(
        client,
        phone="9876501004",
        name="Unverified Pro",
        category="electrician",
        pincode_cluster="831001",
        verify=False,
        available=False,
    )
    plumber_headers, _ = _onboard_pro(
        client,
        phone="9876501005",
        name="Plumber Pro",
        category="plumber",
        pincode_cluster="831001",
        verify=True,
        available=True,
    )
    other_pin_headers, _ = _onboard_pro(
        client,
        phone="9876501006",
        name="Kadma Electrician",
        category="electrician",
        pincode_cluster="831005",
        verify=True,
        available=True,
    )

    cust_headers = _login(client, "9876502000", "customer", "Ritu Customer")
    req_res = client.post(
        "/api/v1/requests",
        headers=cust_headers,
        json={
            "category": "electrician",
            "pincode_cluster": "831001",
            "address_text": "Flat 4A, Bistupur Enclave",
            "description": "Main MCB keeps tripping every 10 minutes",
            "ai_summary": "Electrician job: Main MCB tripping diagnosis",
            "estimated_min_inr": 249,
            "estimated_max_inr": 499,
            "image_urls": [],
        },
    )
    assert req_res.status_code == 201
    created = req_res.json()
    assert created["status"] == "BROADCASTING"
    assert created["matched_professionals_count"] == 2
    booking_id = created["booking_id"]

    # Matched pros see it on feed & received free in-app notifications
    for hdrs in (pro1_headers, pro2_headers):
        feed = client.get("/api/v1/bookings/feed", headers=hdrs)
        assert feed.status_code == 200
        assert feed.json()["eligible"] is True
        assert feed.json()["total"] == 1
        assert feed.json()["items"][0]["booking_id"] == booking_id

        notifs = client.get("/api/v1/notifications/my", headers=hdrs)
        assert notifs.status_code == 200
        assert notifs.json()["unread_count"] == 1
        assert "831001" in notifs.json()["items"][0]["title"]
        assert "INR 249-499" in notifs.json()["items"][0]["body"]

    # Non-matching pros do not see the job or notification
    assert client.get("/api/v1/bookings/feed", headers=offline_headers).json()["eligible"] is False
    assert (
        client.get("/api/v1/bookings/feed", headers=unverified_headers).json()["eligible"]
        is False
    )
    assert client.get("/api/v1/bookings/feed", headers=plumber_headers).json()["total"] == 0
    assert client.get("/api/v1/bookings/feed", headers=other_pin_headers).json()["total"] == 0
    assert client.get("/api/v1/notifications/my", headers=plumber_headers).json()["unread_count"] == 0

    # Atomic accept: first pro wins (200), second pro gets 409 Conflict
    win = client.post(f"/api/v1/bookings/{booking_id}/accept", headers=pro1_headers)
    assert win.status_code == 200
    assert win.json()["booking"]["status"] == "ACCEPTED"
    assert win.json()["booking"]["customer_phone"] == "+919876502000"
    assert win.json()["booking"]["address_text"] == "Flat 4A, Bistupur Enclave"

    lose = client.post(f"/api/v1/bookings/{booking_id}/accept", headers=pro2_headers)
    assert lose.status_code == 409

    # Feed is now empty for pro2; pro1 sees it in /my-jobs; customer notified
    assert client.get("/api/v1/bookings/feed", headers=pro2_headers).json()["total"] == 0
    my_jobs = client.get("/api/v1/bookings/my-jobs", headers=pro1_headers)
    assert my_jobs.status_code == 200
    assert my_jobs.json()["total"] == 1
    assert my_jobs.json()["items"][0]["booking_id"] == booking_id

    cust_notifs = client.get("/api/v1/notifications/my", headers=cust_headers)
    assert cust_notifs.json()["unread_count"] == 1
    assert cust_notifs.json()["items"][0]["event_type"] == "JOB_ACCEPTED"


def test_concurrent_atomic_accept_race(tmp_path) -> None:
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker
    from app.core.database import Base, get_db
    from app.main import create_app

    db_file = tmp_path / "race.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )

    @event.listens_for(engine, "connect")
    def _sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    SessionMaker = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    app = create_app()

    def _override_db():
        session = SessionMaker()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_db

    with TestClient(app) as race_client:
        pro1_headers, _ = _onboard_pro(
            race_client,
            phone="9876503001",
            name="Racer One",
            category="plumber",
            pincode_cluster="831005",
            verify=True,
            available=True,
        )
        pro2_headers, _ = _onboard_pro(
            race_client,
            phone="9876503002",
            name="Racer Two",
            category="plumber",
            pincode_cluster="831005",
            verify=True,
            available=True,
        )
        cust_headers = _login(race_client, "9876503000", "customer", "Race Customer")

        req_res = race_client.post(
            "/api/v1/requests",
            headers=cust_headers,
            json={
                "category": "plumber",
                "pincode_cluster": "831005",
                "address_text": "Kadma Road 5",
                "description": "Bathroom tap leaking",
                "estimated_min_inr": 149,
                "estimated_max_inr": 349,
            },
        )
        booking_id = req_res.json()["booking_id"]

        def _accept(hdrs: dict[str, str]) -> int:
            with TestClient(app) as thread_client:
                res = thread_client.post(
                    f"/api/v1/bookings/{booking_id}/accept", headers=hdrs
                )
                return res.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(_accept, [pro1_headers, pro2_headers]))

        assert sorted(statuses) == [200, 409]

    app.dependency_overrides.clear()
    engine.dispose()


def test_ntfy_free_push_and_websocket_notifications(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, object] = {}

    def _handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["title"] = request.headers.get("Title")
        captured["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json={"id": "ok"})

    settings = get_settings()
    monkeypatch.setattr(settings, "NTFY_BASE_URL", "https://ntfy.sh")
    with httpx.Client(transport=httpx.MockTransport(_handler)) as mock_http:
        ok = send_ntfy_push(
            topic="localx-pro-test",
            title="New Plumber Job • 831005",
            body="Sink leak | Est: INR 249-549",
            http_client=mock_http,
        )
    assert ok is True
    assert captured["url"] == "https://ntfy.sh/localx-pro-test"
    assert captured["title"] == "New Plumber Job - 831005"

    # WebSocket notification endpoint authenticates JWT and supports ping/pong
    pro_headers, _ = _onboard_pro(
        client,
        phone="9876504001",
        name="WS Pro",
        category="electrician",
        pincode_cluster="831001",
        verify=True,
        available=True,
    )
    token = pro_headers["Authorization"].split(" ", 1)[1]
    with client.websocket_connect(f"/api/v1/ws/notifications?token={token}") as ws:
        ws.send_text("ping")
        assert ws.receive_json() == {"event_type": "PONG"}
