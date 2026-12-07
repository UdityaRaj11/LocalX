"""Operator Admin HTML dashboard and management APIs (Day 4)."""

from __future__ import annotations

import hmac
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, Depends, Form, Header, HTTPException, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.orm import Session, aliased, joinedload

from app.api.deps import (
    ADMIN_SESSION_COOKIE,
    is_operator_admin_authenticated,
    require_operator_admin,
)
from app.core.config import get_settings
from app.core.constants import BookingStatus, UserRole
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.booking import Booking, BookingEvent
from app.models.professional import Professional
from app.models.request import ServiceRequest
from app.models.user import User
from app.services.broadcast import broadcast_booking_to_professionals
from app.services.notifications import create_and_dispatch_notification

router = APIRouter(tags=["admin"])
_bearer_scheme = HTTPBearer(auto_error=False)


class AdminAssignProfessionalIn(BaseModel):
    professional_id: uuid.UUID
    note: str | None = None


@router.get("/admin", response_class=HTMLResponse)
def admin_console_page(
    localx_admin_session: str | None = Cookie(default=None),
    x_admin_password: str | None = Header(default=None, alias="X-Admin-Password"),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Serve the password-protected LocalX Operator Admin console."""
    authed = is_operator_admin_authenticated(
        x_admin_password=x_admin_password,
        admin_cookie=localx_admin_session,
        credentials=credentials,
        db=db,
    )
    if not authed:
        return HTMLResponse(_LOGIN_HTML)
    return HTMLResponse(_DASHBOARD_HTML)


@router.post("/admin/login")
def admin_login(password: str = Form(...)) -> Response:
    """Verify operator admin password and issue signed HttpOnly cookie."""
    settings = get_settings()
    if not hmac.compare_digest(password, settings.ADMIN_PASSWORD):
        return HTMLResponse(
            _LOGIN_HTML.replace(
                "<!--ERROR-->",
                '<p class="err">Invalid operator password.</p>',
            ),
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    token, max_age = create_access_token(
        subject="operator-admin",
        extra_claims={"role": UserRole.ADMIN.value},
        expires_minutes=60 * 12,
    )
    response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key=ADMIN_SESSION_COOKIE,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/admin/logout")
def admin_logout() -> RedirectResponse:
    response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(ADMIN_SESSION_COOKIE)
    return response


@router.get("/api/v1/admin/overview", dependencies=[Depends(require_operator_admin)])
def get_admin_overview(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return professionals, bookings, active broadcasts, and timeline events for operator UI."""
    pros = (
        db.query(Professional)
        .options(joinedload(Professional.user))
        .order_by(Professional.created_at.desc())
        .all()
    )
    ProUser = aliased(User)
    booking_rows = (
        db.query(Booking, ServiceRequest, User, Professional, ProUser)
        .join(ServiceRequest, Booking.request_id == ServiceRequest.id)
        .join(User, Booking.customer_id == User.id)
        .outerjoin(Professional, Booking.professional_id == Professional.id)
        .outerjoin(ProUser, Professional.user_id == ProUser.id)
        .options(joinedload(Booking.events))
        .order_by(Booking.created_at.desc())
        .limit(100)
        .all()
    )

    now = datetime.now(timezone.utc)
    pro_list = [
        {
            "id": str(p.id),
            "user_id": str(p.user_id),
            "full_name": p.user.full_name,
            "phone": p.user.phone,
            "category": p.category,
            "pincode_cluster": p.pincode_cluster,
            "locality_name": p.locality_name,
            "experience_years": p.experience_years,
            "is_verified": p.is_verified,
            "is_available": p.is_available,
            "rating_avg": float(p.rating_avg),
            "completed_jobs_count": p.completed_jobs_count,
        }
        for p in pros
    ]

    booking_list = []
    for booking, req, customer, _pro, pro_user in booking_rows:
        created_utc = (
            booking.created_at
            if booking.created_at.tzinfo is not None
            else booking.created_at.replace(tzinfo=timezone.utc)
        )
        age_minutes = max(0, int((now - created_utc).total_seconds() // 60))
        booking_list.append(
            {
                "booking_id": str(booking.id),
                "request_id": str(req.id),
                "category": booking.category,
                "pincode_cluster": booking.pincode_cluster,
                "status": booking.status,
                "summary": req.ai_summary or req.description,
                "address_text": req.address_text,
                "customer_name": customer.full_name,
                "customer_phone": customer.phone,
                "professional_id": str(booking.professional_id)
                if booking.professional_id
                else None,
                "professional_name": pro_user.full_name if pro_user else None,
                "professional_phone": pro_user.phone if pro_user else None,
                "estimated_min_inr": req.estimated_min_inr,
                "estimated_max_inr": req.estimated_max_inr,
                "final_amount_inr": booking.final_amount_inr,
                "payment_confirmed": booking.payment_confirmed,
                "customer_rating": booking.customer_rating,
                "age_minutes": age_minutes,
                "created_at": booking.created_at.isoformat(),
                "events": [
                    {
                        "from_status": ev.from_status,
                        "to_status": ev.to_status,
                        "note": ev.note,
                        "created_at": ev.created_at.isoformat(),
                    }
                    for ev in booking.events
                ],
            }
        )

    return {
        "professionals": pro_list,
        "bookings": booking_list,
    }


@router.post(
    "/api/v1/admin/bookings/{booking_id}/rebroadcast",
    dependencies=[Depends(require_operator_admin)],
)
def admin_rebroadcast_stalled_booking(
    booking_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Reset a stalled non-completed booking back to BROADCASTING and notify matching pros."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    if booking.status in (
        BookingStatus.COMPLETED.value,
        BookingStatus.CANCELLED.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot re-broadcast booking in status {booking.status}.",
        )

    req = db.get(ServiceRequest, booking.request_id)
    assert req is not None

    prev_status = booking.status
    now = datetime.now(timezone.utc)
    if prev_status != BookingStatus.BROADCASTING.value:
        booking.status = BookingStatus.BROADCASTING.value
        booking.professional_id = None
        booking.accepted_at = None
        booking.updated_at = now
        req.status = BookingStatus.BROADCASTING.value
        req.updated_at = now
        db.add(
            BookingEvent(
                booking_id=booking.id,
                from_status=prev_status,
                to_status=BookingStatus.BROADCASTING.value,
                note="Operator re-broadcasted stalled request",
            )
        )
    else:
        db.add(
            BookingEvent(
                booking_id=booking.id,
                from_status=prev_status,
                to_status=BookingStatus.BROADCASTING.value,
                note="Operator triggered repeat broadcast",
            )
        )

    matched = broadcast_booking_to_professionals(
        db,
        booking=booking,
        service_request=req,
        actor_user_id=None,
    )
    db.commit()

    return {
        "booking_id": str(booking.id),
        "status": booking.status,
        "matched_professionals_count": len(matched),
    }


@router.post(
    "/api/v1/admin/bookings/{booking_id}/assign",
    dependencies=[Depends(require_operator_admin)],
)
def admin_assign_professional(
    booking_id: uuid.UUID,
    payload: AdminAssignProfessionalIn,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Operator manually assigns or reassigns a verified professional to a stalled booking."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    if booking.status in (
        BookingStatus.COMPLETED.value,
        BookingStatus.CANCELLED.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reassign booking in status {booking.status}.",
        )

    prof = (
        db.query(Professional)
        .options(joinedload(Professional.user))
        .filter(Professional.id == payload.professional_id)
        .first()
    )
    if prof is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found."
        )

    if not prof.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign an unverified professional.",
        )

    if prof.category != booking.category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Professional category ({prof.category}) does not match booking ({booking.category}).",
        )

    req = db.get(ServiceRequest, booking.request_id)
    assert req is not None

    prev_status = booking.status
    now = datetime.now(timezone.utc)
    booking.professional_id = prof.id
    booking.status = BookingStatus.ACCEPTED.value
    booking.accepted_at = now
    booking.updated_at = now
    req.status = BookingStatus.ACCEPTED.value
    req.updated_at = now

    pro_name = prof.user.full_name or prof.user.phone
    note = (
        payload.note.strip()
        if payload.note
        else f"Operator assigned professional {pro_name}"
    )
    db.add(
        BookingEvent(
            booking_id=booking.id,
            from_status=prev_status,
            to_status=BookingStatus.ACCEPTED.value,
            note=note,
        )
    )

    create_and_dispatch_notification(
        db,
        user_id=prof.user_id,
        booking_id=booking.id,
        event_type="ADMIN_ASSIGNED_JOB",
        title=f"Job Assigned by LocalX - {booking.pincode_cluster}",
        body=f"{req.ai_summary or req.description} | Address: {req.address_text}",
        payload={"booking_id": str(booking.id)},
    )
    create_and_dispatch_notification(
        db,
        user_id=booking.customer_id,
        booking_id=booking.id,
        event_type="JOB_ACCEPTED",
        title="Professional Assigned!",
        body=f"{pro_name} has been assigned to your {booking.category} request.",
        payload={"booking_id": str(booking.id), "professional_id": str(prof.id)},
    )

    db.commit()
    return {
        "booking_id": str(booking.id),
        "status": booking.status,
        "professional_id": str(prof.id),
        "professional_name": pro_name,
    }


_LOGIN_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>LocalX Operator Login</title>
  <style>
    body { font-family: system-ui, sans-serif; background:#f5f7f8; display:flex; align-items:center; justify-content:center; min-height:100vh; margin:0; }
    .card { background:#fff; padding:28px; border-radius:14px; border:1px solid #e5e7eb; width:100%; max-width:360px; box-shadow:0 6px 24px rgba(0,0,0,0.05); }
    h1 { margin:0 0 6px; font-size:20px; color:#0f4c5c; }
    p { margin:0 0 18px; color:#4b5563; font-size:14px; }
    .err { color:#b91c1c; background:#fef2f2; padding:8px 12px; border-radius:8px; font-size:13px; }
    input { width:100%; box-sizing:border-box; padding:10px 12px; border:1px solid #d1d5db; border-radius:8px; font-size:15px; margin-bottom:14px; }
    button { width:100%; padding:11px; background:#0f4c5c; color:#fff; border:none; border-radius:8px; font-weight:600; font-size:15px; cursor:pointer; }
  </style>
</head>
<body>
  <div class="card">
    <h1>LocalX Operator Admin</h1>
    <p>Jamshedpur Pilot Control Panel (831001 &amp; 831005)</p>
    <!--ERROR-->
    <form method="post" action="/admin/login">
      <input type="password" name="password" placeholder="Operator password" required autofocus />
      <button type="submit">Sign In</button>
    </form>
  </div>
</body>
</html>"""


_DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>LocalX Operator Console</title>
  <style>
    body { font-family: system-ui, sans-serif; background:#f5f7f8; color:#111827; margin:0; }
    header { background:#0f4c5c; color:#fff; padding:14px 20px; display:flex; justify-content:space-between; align-items:center; }
    header h1 { margin:0; font-size:18px; }
    .wrap { max-width:1160px; margin:20px auto; padding:0 16px; }
    .panel { background:#fff; border:1px solid #e5e7eb; border-radius:12px; padding:16px; margin-bottom:20px; overflow-x:auto; }
    h2 { margin:0 0 12px; font-size:16px; color:#0f4c5c; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { text-align:left; padding:10px 8px; border-bottom:1px solid #e5e7eb; vertical-align:top; }
    th { color:#4b5563; font-weight:600; }
    .pill { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; background:#e5e7eb; }
    .pill.ok { background:#d1fae5; color:#065f46; }
    .pill.warn { background:#fef3c7; color:#92400e; }
    .pill.info { background:#dbeafe; color:#1e40af; }
    button { padding:6px 10px; border-radius:6px; border:none; cursor:pointer; font-size:12px; font-weight:600; }
    .btn-primary { background:#0f4c5c; color:#fff; }
    .btn-warn { background:#d97706; color:#fff; }
    .btn-ghost { background:#e5e7eb; color:#111827; }
    select { padding:5px; border-radius:6px; border:1px solid #d1d5db; font-size:12px; max-width:160px; }
    .row-actions { display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>LocalX Operator Admin • Jamshedpur Pilot</h1>
    </div>
    <div class="row-actions">
      <button class="btn-ghost" onclick="loadOverview()">Refresh</button>
      <form method="post" action="/admin/logout" style="margin:0;">
        <button class="btn-ghost" type="submit">Sign Out</button>
      </form>
    </div>
  </header>
  <div class="wrap">
    <div class="panel">
      <h2>Professionals (Verify &amp; Availability)</h2>
      <table>
        <thead>
          <tr><th>Name</th><th>Phone</th><th>Category</th><th>Pincode</th><th>Exp</th><th>Verified</th><th>Online</th><th>Rating</th><th>Action</th></tr>
        </thead>
        <tbody id="pros-body"><tr><td colspan="9">Loading...</td></tr></tbody>
      </table>
    </div>
    <div class="panel">
      <h2>Active Broadcasts &amp; Bookings</h2>
      <table>
        <thead>
          <tr><th>Booking</th><th>Status</th><th>Locality</th><th>Summary</th><th>Customer</th><th>Assigned Pro</th><th>Age</th><th>Actions</th></tr>
        </thead>
        <tbody id="bookings-body"><tr><td colspan="8">Loading...</td></tr></tbody>
      </table>
    </div>
  </div>
  <script>
    let cachedPros = [];
    async function loadOverview() {
      const res = await fetch('/api/v1/admin/overview');
      if (res.status === 403 || res.status === 401) { window.location.reload(); return; }
      const data = await res.json();
      cachedPros = data.professionals || [];
      renderPros(cachedPros);
      renderBookings(data.bookings || []);
    }
    function renderPros(pros) {
      const tb = document.getElementById('pros-body');
      if (!pros.length) { tb.innerHTML = '<tr><td colspan="9">No professionals registered yet.</td></tr>'; return; }
      tb.innerHTML = pros.map(p => `
        <tr>
          <td>${p.full_name || '—'}</td>
          <td>${p.phone}</td>
          <td>${p.category}</td>
          <td>${p.pincode_cluster}</td>
          <td>${p.experience_years}y</td>
          <td><span class="pill ${p.is_verified ? 'ok' : 'warn'}">${p.is_verified ? 'Verified' : 'Pending'}</span></td>
          <td><span class="pill ${p.is_available ? 'info' : ''}">${p.is_available ? 'Online' : 'Offline'}</span></td>
          <td>${p.rating_avg.toFixed(1)} (${p.completed_jobs_count})</td>
          <td>
            <button class="${p.is_verified ? 'btn-ghost' : 'btn-primary'}" onclick="toggleVerify('${p.id}', ${!p.is_verified})">
              ${p.is_verified ? 'Revoke' : 'Verify'}
            </button>
          </td>
        </tr>
      `).join('');
    }
    function renderBookings(bookings) {
      const tb = document.getElementById('bookings-body');
      if (!bookings.length) { tb.innerHTML = '<tr><td colspan="8">No bookings yet.</td></tr>'; return; }
      tb.innerHTML = bookings.map(b => {
        const eligiblePros = cachedPros.filter(p => p.is_verified && p.category === b.category);
        const options = eligiblePros.map(p => `<option value="${p.id}">${p.full_name || p.phone} (${p.pincode_cluster})</option>`).join('');
        const isTerminal = b.status === 'COMPLETED' || b.status === 'CANCELLED';
        return `
          <tr>
            <td><code>${b.booking_id.slice(0, 8)}</code><br/>${b.category}</td>
            <td><span class="pill ${b.status === 'COMPLETED' ? 'ok' : b.status === 'BROADCASTING' ? 'warn' : 'info'}">${b.status}</span></td>
            <td>${b.pincode_cluster}</td>
            <td>${b.summary}<br/><small>${b.address_text}</small></td>
            <td>${b.customer_name || 'Customer'}<br/>${b.customer_phone}</td>
            <td>${b.professional_name || 'Unassigned'}<br/><small>${b.professional_phone || ''}</small></td>
            <td>${b.age_minutes}m</td>
            <td>
              ${isTerminal ? '—' : `
                <div class="row-actions">
                  <button class="btn-warn" onclick="rebroadcast('${b.booking_id}')">Re-broadcast</button>
                  ${eligiblePros.length ? `
                    <select id="sel-${b.booking_id}">${options}</select>
                    <button class="btn-primary" onclick="assignPro('${b.booking_id}')">Assign</button>
                  ` : ''}
                </div>
              `}
            </td>
          </tr>
        `;
      }).join('');
    }
    async function toggleVerify(id, nextState) {
      await fetch('/api/v1/professionals/' + id + '/verification', {
        method: 'PATCH',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({is_verified: nextState})
      });
      await loadOverview();
    }
    async function rebroadcast(bookingId) {
      await fetch('/api/v1/admin/bookings/' + bookingId + '/rebroadcast', { method: 'POST' });
      await loadOverview();
    }
    async function assignPro(bookingId) {
      const sel = document.getElementById('sel-' + bookingId);
      if (!sel || !sel.value) return;
      await fetch('/api/v1/admin/bookings/' + bookingId + '/assign', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({professional_id: sel.value})
      });
      await loadOverview();
    }
    loadOverview();
  </script>
</body>
</html>"""
