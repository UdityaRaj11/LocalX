"""Job broadcasting service matching verified, available professionals in target pincodes."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session, joinedload

from app.core.constants import (
    CATEGORY_LABELS,
    PINCODE_LOCALITY_LABELS,
    BookingStatus,
)
from app.models.booking import Booking, BookingEvent
from app.models.professional import Professional
from app.models.request import ServiceRequest
from app.models.user import User
from app.services.notifications import (
    build_ntfy_topic,
    create_and_dispatch_notification,
)


def find_matching_professionals(
    db: Session,
    *,
    category: str,
    pincode_cluster: str,
) -> list[Professional]:
    """Return verified, available, active professionals matching category and pincode_cluster."""
    return (
        db.query(Professional)
        .join(User, Professional.user_id == User.id)
        .options(joinedload(Professional.user))
        .filter(
            Professional.category == category,
            Professional.pincode_cluster == pincode_cluster,
            Professional.is_verified.is_(True),
            Professional.is_available.is_(True),
            User.is_active.is_(True),
        )
        .all()
    )


def format_price_range(min_inr: int | None, max_inr: int | None) -> str:
    if min_inr is not None and max_inr is not None:
        return f"INR {min_inr}-{max_inr}"
    return "INR 149-199 (inspection)"


def broadcast_booking_to_professionals(
    db: Session,
    *,
    booking: Booking,
    service_request: ServiceRequest,
    actor_user_id: uuid.UUID | None,
) -> list[Professional]:
    """Transition booking to BROADCASTING (if SUBMITTED) and notify all matching professionals."""
    if booking.status == BookingStatus.SUBMITTED.value:
        booking.status = BookingStatus.BROADCASTING.value
        service_request.status = BookingStatus.BROADCASTING.value
        db.add(
            BookingEvent(
                booking_id=booking.id,
                from_status=BookingStatus.SUBMITTED.value,
                to_status=BookingStatus.BROADCASTING.value,
                actor_user_id=actor_user_id,
                note="Broadcasted to verified available professionals",
            )
        )

    matched = find_matching_professionals(
        db,
        category=booking.category,
        pincode_cluster=booking.pincode_cluster,
    )

    category_label = CATEGORY_LABELS.get(booking.category, booking.category.capitalize())
    locality_label = PINCODE_LOCALITY_LABELS.get(
        booking.pincode_cluster, booking.pincode_cluster
    )
    price_label = format_price_range(
        service_request.estimated_min_inr,
        service_request.estimated_max_inr,
    )
    summary = service_request.ai_summary or service_request.description

    title = f"New {category_label} Job • {booking.pincode_cluster}"
    body = f"{summary} | Locality: {locality_label} | Est: {price_label}"

    for prof in matched:
        create_and_dispatch_notification(
            db,
            user_id=prof.user_id,
            booking_id=booking.id,
            event_type="NEW_JOB_BROADCAST",
            title=title,
            body=body,
            payload={
                "booking_id": str(booking.id),
                "request_id": str(service_request.id),
                "category": booking.category,
                "pincode_cluster": booking.pincode_cluster,
                "locality_label": locality_label,
                "summary": summary,
                "estimated_min_inr": service_request.estimated_min_inr,
                "estimated_max_inr": service_request.estimated_max_inr,
            },
            ntfy_topic=build_ntfy_topic(prof.id),
        )

    return matched
