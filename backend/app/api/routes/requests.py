"""Customer AI intake analysis, rate card, and service request submission endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, aliased

from app.api.deps import get_current_user
from app.core.constants import BookingStatus
from app.core.database import get_db
from app.core.rate_card import (
    JAMSHEDPUR_RATE_CARD,
    STANDARD_INSPECTION_MAX_INR,
    STANDARD_INSPECTION_MIN_INR,
)
from app.models.booking import Booking, BookingEvent
from app.models.professional import Professional
from app.models.request import ServiceRequest
from app.models.user import User
from app.schemas.request import (
    AnalyzeRequestIn,
    AnalyzeRequestOut,
    CreateRequestIn,
    CustomerRequestListOut,
    RateCardEntryOut,
    RateCardOut,
    RequestBookingOut,
)
from app.services.broadcast import broadcast_booking_to_professionals
from app.services.groq_intake import analyze_request_with_groq

router = APIRouter(prefix="/requests", tags=["requests"])


@router.get("/rate-card", response_model=RateCardOut)
def get_jamshedpur_rate_card() -> RateCardOut:
    """Return the fixed Jamshedpur labour rate card in INR."""
    return RateCardOut(
        city="Jamshedpur, Jharkhand (831001 & 831005)",
        standard_inspection_min_inr=STANDARD_INSPECTION_MIN_INR,
        standard_inspection_max_inr=STANDARD_INSPECTION_MAX_INR,
        items=[
            RateCardEntryOut(
                code=item.code,
                category=item.category,
                task_name=item.task_name,
                min_inr=item.min_inr,
                max_inr=item.max_inr,
                unit=item.unit,
                notes=item.notes,
            )
            for item in JAMSHEDPUR_RATE_CARD
        ],
    )


@router.post("/analyze", response_model=AnalyzeRequestOut)
def analyze_customer_request(
    payload: AnalyzeRequestIn,
    _current_user: User = Depends(get_current_user),
) -> AnalyzeRequestOut:
    """Use Groq LLM + Jamshedpur rate card to classify and estimate a customer request."""
    result = analyze_request_with_groq(
        description=payload.description,
        pincode_cluster=payload.pincode_cluster.value if payload.pincode_cluster else None,
        category_hint=payload.category_hint.value if payload.category_hint else None,
    )
    return AnalyzeRequestOut(**result)


@router.post("", response_model=RequestBookingOut, status_code=status.HTTP_201_CREATED)
def create_service_request(
    payload: CreateRequestIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RequestBookingOut:
    """Persist a customer request, create its booking, and broadcast to matched professionals."""
    if (
        payload.estimated_min_inr is not None
        and payload.estimated_max_inr is not None
        and payload.estimated_min_inr > payload.estimated_max_inr
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="estimated_min_inr cannot exceed estimated_max_inr.",
        )

    service_request = ServiceRequest(
        customer_id=current_user.id,
        category=payload.category.value,
        pincode_cluster=payload.pincode_cluster.value,
        address_text=payload.address_text.strip(),
        description=payload.description.strip(),
        ai_summary=payload.ai_summary.strip() if payload.ai_summary else None,
        estimated_min_inr=payload.estimated_min_inr,
        estimated_max_inr=payload.estimated_max_inr,
        image_urls=payload.image_urls,
        status=BookingStatus.SUBMITTED.value,
    )
    db.add(service_request)
    db.flush()

    booking = Booking(
        request_id=service_request.id,
        customer_id=current_user.id,
        category=service_request.category,
        pincode_cluster=service_request.pincode_cluster,
        status=BookingStatus.SUBMITTED.value,
    )
    db.add(booking)
    db.flush()

    db.add(
        BookingEvent(
            booking_id=booking.id,
            from_status=None,
            to_status=BookingStatus.SUBMITTED.value,
            actor_user_id=current_user.id,
            note="Request submitted by customer",
        )
    )

    matched_pros = broadcast_booking_to_professionals(
        db,
        booking=booking,
        service_request=service_request,
        actor_user_id=current_user.id,
    )

    db.commit()
    db.refresh(service_request)
    db.refresh(booking)

    return RequestBookingOut(
        request_id=service_request.id,
        booking_id=booking.id,
        customer_id=service_request.customer_id,
        category=service_request.category,
        pincode_cluster=service_request.pincode_cluster,
        address_text=service_request.address_text,
        description=service_request.description,
        ai_summary=service_request.ai_summary,
        estimated_min_inr=service_request.estimated_min_inr,
        estimated_max_inr=service_request.estimated_max_inr,
        image_urls=list(service_request.image_urls),
        status=booking.status,
        matched_professionals_count=len(matched_pros),
        created_at=service_request.created_at,
    )


@router.get("/my", response_model=CustomerRequestListOut)
def list_my_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerRequestListOut:
    """List the authenticated customer's submitted service requests and booking statuses."""
    ProUser = aliased(User)
    rows = (
        db.query(ServiceRequest, Booking, Professional, ProUser)
        .join(Booking, Booking.request_id == ServiceRequest.id)
        .outerjoin(Professional, Booking.professional_id == Professional.id)
        .outerjoin(ProUser, Professional.user_id == ProUser.id)
        .filter(ServiceRequest.customer_id == current_user.id)
        .order_by(ServiceRequest.created_at.desc())
        .all()
    )

    items = [
        RequestBookingOut(
            request_id=req.id,
            booking_id=booking.id,
            customer_id=req.customer_id,
            category=req.category,
            pincode_cluster=req.pincode_cluster,
            address_text=req.address_text,
            description=req.description,
            ai_summary=req.ai_summary,
            estimated_min_inr=req.estimated_min_inr,
            estimated_max_inr=req.estimated_max_inr,
            image_urls=list(req.image_urls),
            status=booking.status,
            professional_id=booking.professional_id,
            professional_name=pro_user.full_name if pro_user else None,
            professional_phone=pro_user.phone if pro_user else None,
            final_amount_inr=booking.final_amount_inr,
            payment_confirmed=booking.payment_confirmed,
            customer_rating=booking.customer_rating,
            customer_feedback=booking.customer_feedback,
            created_at=req.created_at,
        )
        for req, booking, _pro, pro_user in rows
    ]
    return CustomerRequestListOut(items=items, total=len(items))
