"""Professional profile onboarding, availability, and admin verification endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_professional, get_current_user, require_operator_admin
from app.core.constants import PincodeCluster, ServiceCategory, UserRole
from app.core.database import get_db
from app.models.professional import Professional
from app.models.user import User
from app.schemas.professional import (
    ProfessionalAvailabilityIn,
    ProfessionalListOut,
    ProfessionalOut,
    ProfessionalProfileUpdateIn,
    ProfessionalProfileUpsertIn,
)

router = APIRouter(prefix="/professionals", tags=["professionals"])


class ProfessionalVerificationIn(BaseModel):
    is_verified: bool


def _to_professional_out(prof: Professional, user: User) -> ProfessionalOut:
    return ProfessionalOut(
        id=prof.id,
        user_id=prof.user_id,
        phone=user.phone,
        full_name=user.full_name,
        category=prof.category,
        pincode_cluster=prof.pincode_cluster,
        locality_name=prof.locality_name,
        experience_years=prof.experience_years,
        bio=prof.bio,
        is_verified=prof.is_verified,
        is_available=prof.is_available,
        rating_avg=prof.rating_avg,
        completed_jobs_count=prof.completed_jobs_count,
        created_at=prof.created_at,
        updated_at=prof.updated_at,
    )


@router.post("/profile", response_model=ProfessionalOut, status_code=status.HTTP_201_CREATED)
def create_or_update_my_profile(
    payload: ProfessionalProfileUpsertIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfessionalOut:
    """Create or update the authenticated user's professional profile."""
    prof = db.query(Professional).filter(Professional.user_id == current_user.id).first()

    if prof is None:
        prof = Professional(
            user_id=current_user.id,
            category=payload.category.value,
            pincode_cluster=payload.pincode_cluster.value,
            locality_name=payload.locality_name,
            experience_years=payload.experience_years,
            bio=payload.bio,
            is_verified=False,
            is_available=False,
        )
        db.add(prof)
    else:
        prof.category = payload.category.value
        prof.pincode_cluster = payload.pincode_cluster.value
        prof.locality_name = payload.locality_name
        prof.experience_years = payload.experience_years
        prof.bio = payload.bio

    if current_user.role != UserRole.ADMIN.value:
        current_user.role = UserRole.PROFESSIONAL.value

    db.commit()
    db.refresh(prof)
    db.refresh(current_user)
    return _to_professional_out(prof, current_user)


@router.get("/me", response_model=ProfessionalOut)
def get_my_professional_profile(
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
) -> ProfessionalOut:
    """Fetch the authenticated professional's profile."""
    return _to_professional_out(prof, current_user)


@router.patch("/me", response_model=ProfessionalOut)
def update_my_professional_profile(
    payload: ProfessionalProfileUpdateIn,
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfessionalOut:
    """Partially update the authenticated professional's profile."""
    if payload.is_available is True and not prof.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile must be verified by LocalX before going available for jobs.",
        )

    if payload.category is not None:
        prof.category = payload.category.value
    if payload.pincode_cluster is not None:
        prof.pincode_cluster = payload.pincode_cluster.value
    if payload.locality_name is not None:
        prof.locality_name = payload.locality_name
    if payload.experience_years is not None:
        prof.experience_years = payload.experience_years
    if payload.bio is not None:
        prof.bio = payload.bio
    if payload.is_available is not None:
        prof.is_available = payload.is_available

    db.commit()
    db.refresh(prof)
    return _to_professional_out(prof, current_user)


@router.patch("/me/availability", response_model=ProfessionalOut)
def set_my_availability(
    payload: ProfessionalAvailabilityIn,
    prof: Professional = Depends(get_current_professional),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfessionalOut:
    """Toggle online/available status for receiving broadcasted jobs."""
    if payload.is_available and not prof.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile must be verified by LocalX before going available for jobs.",
        )

    prof.is_available = payload.is_available
    db.commit()
    db.refresh(prof)
    return _to_professional_out(prof, current_user)


@router.get("", response_model=ProfessionalListOut, dependencies=[Depends(require_operator_admin)])
def list_professionals(
    category: ServiceCategory | None = Query(default=None),
    pincode_cluster: PincodeCluster | None = Query(default=None),
    is_verified: bool | None = Query(default=None),
    is_available: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ProfessionalListOut:
    """List professionals filtered by category, pincode_cluster, verification, and availability (operator/admin)."""
    query = db.query(Professional).options(joinedload(Professional.user))

    if category is not None:
        query = query.filter(Professional.category == category.value)
    if pincode_cluster is not None:
        query = query.filter(Professional.pincode_cluster == pincode_cluster.value)
    if is_verified is not None:
        query = query.filter(Professional.is_verified.is_(is_verified))
    if is_available is not None:
        query = query.filter(Professional.is_available.is_(is_available))

    rows = query.order_by(Professional.created_at.desc()).all()
    items = [_to_professional_out(prof, prof.user) for prof in rows]
    return ProfessionalListOut(items=items, total=len(items))


@router.patch(
    "/{professional_id}/verification",
    response_model=ProfessionalOut,
    dependencies=[Depends(require_operator_admin)],
)
def set_professional_verification(
    professional_id: uuid.UUID,
    payload: ProfessionalVerificationIn,
    db: Session = Depends(get_db),
) -> ProfessionalOut:
    """Operator/Admin toggle for `is_verified` after manual ID and safety interview."""
    prof = (
        db.query(Professional)
        .options(joinedload(Professional.user))
        .filter(Professional.id == professional_id)
        .first()
    )
    if prof is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Professional not found.",
        )

    prof.is_verified = payload.is_verified
    if not payload.is_verified:
        prof.is_available = False

    db.commit()
    db.refresh(prof)
    return _to_professional_out(prof, prof.user)
