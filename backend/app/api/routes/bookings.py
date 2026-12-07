"""Job broadcast feed, atomic acceptance, lifecycle transitions, payment confirm, and ratings (Days 3 & 4)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, update
from sqlalchemy.orm import Session, aliased

from app.api.deps import get_current_professional, get_current_user
from app.core.constants import PINCODE_LOCALITY_LABELS, BookingStatus, UserRole
from app.core.database import get_db
from app.models.booking import Booking, BookingEvent
from app.models.professional import Professional
from app.models.request import ServiceRequest
from app.models.user import User
from app.schemas.booking import (
    AcceptBookingOut,
    AssignedBookingListOut,
    AssignedBookingOut,
    BookingEventOut,
    BookingRatingIn,
    BookingStatusUpdateIn,
    BroadcastJobFeedItemOut,
    BroadcastJobFeedOut,
    ConfirmPaymentIn,
)
from app.services.broadcast import (
    broadcast_booking_to_professionals,
    find_matching_professionals,
)
from app.services.notifications import (
    create_and_dispatch_notification,
    notification_hub,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])

_PRO_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    BookingStatus.ACCEPTED.value: {
        BookingStatus.ARRIVED.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.ARRIVED.value: {
        BookingStatus.IN_PROGRESS.value,
        BookingStatus.CANCELLED.value,
    },
    BookingStatus.IN_PROGRESS.value: {
        BookingStatus.COMPLETED.value,
    },
}

_CUSTOMER_CANCELLABLE_STATUSES: set[str] = {
    BookingStatus.SUBMITTED.value,
    BookingStatus.BROADCASTING.value,
    BookingStatus.ACCEPTED.value,
    BookingStatus.ARRIVED.value,
}


def _to_assigned_booking_out(
    booking: Booking,
    req: ServiceRequest,
    customer: User,
    pro_user: User | None = None,
    *,
    include_events: bool = False,
) -> AssignedBookingOut:
    events_out = (
        [BookingEventOut.model_validate(ev) for ev in booking.events]
        if include_events
        else []
    )
    return AssignedBookingOut(
        booking_id=booking.id,
        request_id=req.id,
        category=booking.category,
        pincode_cluster=booking.pincode_cluster,
        locality_label=PINCODE_LOCALITY_LABELS.get(
            booking.pincode_cluster, booking.pincode_cluster
        ),
        summary=req.ai_summary or req.description,
        description=req.description,
        address_text=req.address_text,
        customer_name=customer.full_name,
        customer_phone=customer.phone,
        professional_id=booking.professional_id,
        professional_name=pro_user.full_name if pro_user else None,
        professional_phone=pro_user.phone if pro_user else None,
        estimated_min_inr=req.estimated_min_inr,
        estimated_max_inr=req.estimated_max_inr,
        final_amount_inr=booking.final_amount_inr,
        payment_confirmed=booking.payment_confirmed,
        customer_rating=booking.customer_rating,
        customer_feedback=booking.customer_feedback,
        image_urls=list(req.image_urls),
        status=booking.status,
        accepted_at=booking.accepted_at,
        completed_at=booking.completed_at,
        created_at=booking.created_at,
        events=events_out,
    )


def _load_booking_bundle(
    db: Session, booking_id: uuid.UUID
) -> tuple[Booking, ServiceRequest, User, Professional | None, User | None] | None:
    ProUser = aliased(User)
    row = (
        db.query(Booking, ServiceRequest, User, Professional, ProUser)
        .join(ServiceRequest, Booking.request_id == ServiceRequest.id)
        .join(User, Booking.customer_id == User.id)
        .outerjoin(Professional, Booking.professional_id == Professional.id)
        .outerjoin(ProUser, Professional.user_id == ProUser.id)
        .filter(Booking.id == booking_id)
        .first()
    )
    return row


@router.get("/feed", response_model=BroadcastJobFeedOut)
def get_professional_job_feed(
    prof: Professional = Depends(get_current_professional),
    db: Session = Depends(get_db),
) -> BroadcastJobFeedOut:
    """Return open BROADCASTING jobs matching the professional's category and pincode."""
    if not prof.is_verified:
        return BroadcastJobFeedOut(
            eligible=False,
            eligibility_reason="PENDING_VERIFICATION",
            items=[],
            total=0,
        )

    if not prof.is_available:
        return BroadcastJobFeedOut(
            eligible=False,
            eligibility_reason="OFFLINE",
            items=[],
            total=0,
        )

    rows = (
        db.query(Booking, ServiceRequest)
        .join(ServiceRequest, Booking.request_id == ServiceRequest.id)
        .filter(
            Booking.status == BookingStatus.BROADCASTING.value,
            Booking.category == prof.category,
            Booking.pincode_cluster == prof.pincode_cluster,
        )
        .order_by(Booking.created_at.desc())
        .all()
    )

    items = [
        BroadcastJobFeedItemOut(
            booking_id=booking.id,
            request_id=req.id,
            category=booking.category,
            pincode_cluster=booking.pincode_cluster,
            locality_label=PINCODE_LOCALITY_LABELS.get(
                booking.pincode_cluster, booking.pincode_cluster
            ),
            summary=req.ai_summary or req.description,
            estimated_min_inr=req.estimated_min_inr,
            estimated_max_inr=req.estimated_max_inr,
            image_urls=list(req.image_urls),
            status=booking.status,
            created_at=booking.created_at,
        )
        for booking, req in rows
    ]
    return BroadcastJobFeedOut(eligible=True, items=items, total=len(items))


@router.get("/my-jobs", response_model=AssignedBookingListOut)
def list_my_assigned_jobs(
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignedBookingListOut:
    """List bookings won by the authenticated professional."""
    rows = (
        db.query(Booking, ServiceRequest, User)
        .join(ServiceRequest, Booking.request_id == ServiceRequest.id)
        .join(User, Booking.customer_id == User.id)
        .filter(Booking.professional_id == prof.id)
        .order_by(Booking.created_at.desc())
        .all()
    )

    items = [
        _to_assigned_booking_out(
            booking, req, customer, pro_user=current_user, include_events=True
        )
        for booking, req, customer in rows
    ]
    return AssignedBookingListOut(items=items, total=len(items))


@router.get("/{booking_id}", response_model=AssignedBookingOut)
def get_booking_detail(
    booking_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignedBookingOut:
    """Fetch full booking details and event timeline for customer, assigned pro, or admin."""
    bundle = _load_booking_bundle(db, booking_id)
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    booking, req, customer, prof, pro_user = bundle
    is_customer = booking.customer_id == current_user.id
    is_assigned_pro = prof is not None and prof.user_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value

    if not (is_customer or is_assigned_pro or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this booking.",
        )

    return _to_assigned_booking_out(
        booking, req, customer, pro_user=pro_user, include_events=True
    )


@router.post("/{booking_id}/accept", response_model=AcceptBookingOut)
def accept_broadcast_booking(
    booking_id: uuid.UUID,
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AcceptBookingOut:
    """Atomically claim a BROADCASTING booking (`200 OK` winner, `409 Conflict` losers)."""
    if not prof.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified professionals can accept jobs.",
        )

    if not prof.is_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Go Online / Available before accepting jobs.",
        )

    now = datetime.now(timezone.utc)
    stmt = (
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.status == BookingStatus.BROADCASTING.value,
            Booking.category == prof.category,
            Booking.pincode_cluster == prof.pincode_cluster,
        )
        .values(
            status=BookingStatus.ACCEPTED.value,
            professional_id=prof.id,
            accepted_at=now,
            updated_at=now,
        )
    )
    result = db.execute(stmt)

    if result.rowcount == 0:
        db.rollback()
        existing = db.get(Booking, booking_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found.",
            )
        if existing.status != BookingStatus.BROADCASTING.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Job has already been accepted by another professional or is no longer open.",
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This job does not match your registered category or pincode cluster.",
        )

    db.execute(
        update(ServiceRequest)
        .where(
            ServiceRequest.id
            == db.query(Booking.request_id).filter(Booking.id == booking_id).scalar_subquery()
        )
        .values(status=BookingStatus.ACCEPTED.value, updated_at=now)
    )

    db.add(
        BookingEvent(
            booking_id=booking_id,
            from_status=BookingStatus.BROADCASTING.value,
            to_status=BookingStatus.ACCEPTED.value,
            actor_user_id=current_user.id,
            note=f"Accepted by professional {prof.id}",
        )
    )

    bundle = _load_booking_bundle(db, booking_id)
    assert bundle is not None
    booking, req, customer, _, _ = bundle

    pro_name = current_user.full_name or "A verified LocalX professional"
    create_and_dispatch_notification(
        db,
        user_id=customer.id,
        booking_id=booking.id,
        event_type="JOB_ACCEPTED",
        title="Professional Assigned!",
        body=f"{pro_name} accepted your {booking.category} request in {booking.pincode_cluster}.",
        payload={
            "booking_id": str(booking.id),
            "professional_id": str(prof.id),
            "professional_name": pro_name,
            "professional_phone": current_user.phone,
        },
    )

    peers = find_matching_professionals(
        db,
        category=booking.category,
        pincode_cluster=booking.pincode_cluster,
    )
    for peer in peers:
        if peer.id != prof.id:
            notification_hub.push_sync_best_effort(
                str(peer.user_id),
                {
                    "event_type": "JOB_TAKEN",
                    "booking_id": str(booking.id),
                },
            )

    db.commit()
    db.refresh(booking)

    return AcceptBookingOut(
        message="Job accepted! Customer contact and address are now unlocked.",
        booking=_to_assigned_booking_out(
            booking, req, customer, pro_user=current_user, include_events=True
        ),
    )


@router.post("/{booking_id}/status", response_model=AssignedBookingOut)
def update_booking_status(
    booking_id: uuid.UUID,
    payload: BookingStatusUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignedBookingOut:
    """Advance or cancel a booking while recording every transition timestamp in booking_events."""
    bundle = _load_booking_bundle(db, booking_id)
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    booking, req, customer, prof, pro_user = bundle
    target_status = payload.status.value
    current_status = booking.status

    is_customer = booking.customer_id == current_user.id
    is_assigned_pro = prof is not None and prof.user_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value

    if target_status == BookingStatus.CANCELLED.value:
        if is_admin:
            if current_status in (
                BookingStatus.COMPLETED.value,
                BookingStatus.CANCELLED.value,
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Cannot cancel booking in status {current_status}.",
                )
        elif is_customer:
            if current_status not in _CUSTOMER_CANCELLABLE_STATUSES:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Customer cannot cancel booking once {current_status}.",
                )
        elif is_assigned_pro:
            if target_status not in _PRO_ALLOWED_TRANSITIONS.get(current_status, set()):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Professional cannot cancel booking from {current_status}.",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to cancel this booking.",
            )
    else:
        if not (is_assigned_pro or is_admin):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the assigned professional can advance job status.",
            )
        allowed_next = _PRO_ALLOWED_TRANSITIONS.get(current_status, set())
        if target_status not in allowed_next:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invalid status transition from {current_status} to {target_status}.",
            )

    now = datetime.now(timezone.utc)
    booking.status = target_status
    booking.updated_at = now
    req.status = target_status
    req.updated_at = now

    if target_status == BookingStatus.COMPLETED.value:
        booking.completed_at = now
        if payload.final_amount_inr is not None:
            booking.final_amount_inr = payload.final_amount_inr
        if payload.payment_confirmed is True:
            booking.payment_confirmed = True
        if prof is not None:
            prof.completed_jobs_count += 1

    db.add(
        BookingEvent(
            booking_id=booking.id,
            from_status=current_status,
            to_status=target_status,
            actor_user_id=current_user.id,
            note=payload.note.strip() if payload.note else None,
        )
    )

    notify_user_id = (
        pro_user.id if (is_customer and pro_user is not None) else customer.id
    )
    if notify_user_id != current_user.id:
        create_and_dispatch_notification(
            db,
            user_id=notify_user_id,
            booking_id=booking.id,
            event_type="BOOKING_STATUS_UPDATED",
            title=f"Booking {target_status.replace('_', ' ').title()}",
            body=f"Your {booking.category} booking in {booking.pincode_cluster} is now {target_status}.",
            payload={
                "booking_id": str(booking.id),
                "from_status": current_status,
                "to_status": target_status,
            },
        )

    db.commit()
    db.refresh(booking)
    return _to_assigned_booking_out(
        booking, req, customer, pro_user=pro_user, include_events=True
    )


@router.post("/{booking_id}/confirm-payment", response_model=AssignedBookingOut)
def confirm_direct_payment(
    booking_id: uuid.UUID,
    payload: ConfirmPaymentIn,
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignedBookingOut:
    """Professional confirms direct UPI/cash payment received from customer."""
    bundle = _load_booking_bundle(db, booking_id)
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    booking, req, customer, _, pro_user = bundle
    if booking.professional_id != prof.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the assigned professional can confirm payment.",
        )

    if booking.status != BookingStatus.COMPLETED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booking must be COMPLETED before confirming payment.",
        )

    now = datetime.now(timezone.utc)
    if payload.final_amount_inr is not None:
        booking.final_amount_inr = payload.final_amount_inr
    booking.payment_confirmed = True
    booking.updated_at = now

    amount_label = (
        f"INR {booking.final_amount_inr}"
        if booking.final_amount_inr is not None
        else "direct UPI/cash"
    )
    db.add(
        BookingEvent(
            booking_id=booking.id,
            from_status=booking.status,
            to_status=booking.status,
            actor_user_id=current_user.id,
            note=payload.note.strip()
            if payload.note
            else f"Payment confirmed ({amount_label})",
        )
    )

    create_and_dispatch_notification(
        db,
        user_id=customer.id,
        booking_id=booking.id,
        event_type="PAYMENT_CONFIRMED",
        title="Payment Confirmed • Please Rate Service",
        body=f"Payment recorded ({amount_label}). Please submit your 1-5 star rating.",
        payload={"booking_id": str(booking.id)},
    )

    db.commit()
    db.refresh(booking)
    return _to_assigned_booking_out(
        booking, req, customer, pro_user=pro_user, include_events=True
    )


@router.post("/{booking_id}/rating", response_model=AssignedBookingOut)
def submit_booking_rating(
    booking_id: uuid.UUID,
    payload: BookingRatingIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignedBookingOut:
    """Customer submits a 1-to-5 star rating and feedback after job completion."""
    bundle = _load_booking_bundle(db, booking_id)
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found."
        )

    booking, req, customer, prof, pro_user = bundle
    if booking.customer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the booking customer can submit a rating.",
        )

    if booking.status != BookingStatus.COMPLETED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ratings can only be submitted after job completion.",
        )

    if booking.customer_rating is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already rated this booking.",
        )

    booking.customer_rating = payload.rating
    booking.customer_feedback = (
        payload.feedback.strip() if payload.feedback else None
    )
    booking.updated_at = datetime.now(timezone.utc)

    db.add(
        BookingEvent(
            booking_id=booking.id,
            from_status=booking.status,
            to_status=booking.status,
            actor_user_id=current_user.id,
            note=f"Customer rated {payload.rating}/5",
        )
    )
    db.flush()

    if prof is not None:
        avg_val = (
            db.query(func.avg(Booking.customer_rating))
            .filter(
                Booking.professional_id == prof.id,
                Booking.customer_rating.is_not(None),
            )
            .scalar()
        )
        if avg_val is not None:
            prof.rating_avg = Decimal(str(round(float(avg_val), 2)))

    db.commit()
    db.refresh(booking)
    return _to_assigned_booking_out(
        booking, req, customer, pro_user=pro_user, include_events=True
    )


@router.post("/{booking_id}/broadcast")
def rebroadcast_booking(
    booking_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Broadcast or re-broadcast an open booking to matched verified, available professionals."""
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if booking.customer_id != current_user.id and current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the request owner or admin can broadcast this booking.",
        )

    if booking.status not in (
        BookingStatus.SUBMITTED.value,
        BookingStatus.BROADCASTING.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot broadcast booking in status {booking.status}.",
        )

    req = db.get(ServiceRequest, booking.request_id)
    assert req is not None
    matched = broadcast_booking_to_professionals(
        db,
        booking=booking,
        service_request=req,
        actor_user_id=current_user.id,
    )
    db.commit()

    return {
        "booking_id": str(booking.id),
        "status": booking.status,
        "matched_professionals_count": len(matched),
    }
