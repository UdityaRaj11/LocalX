"""Health check and pilot configuration endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.constants import (
    CATEGORY_LABELS,
    PINCODE_LOCALITY_LABELS,
    PincodeCluster,
    ServiceCategory,
)
from app.core.database import get_db
from app.schemas.common import PilotMetaOut, PilotOption

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify API and database connectivity."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@router.get("/meta/pilot", response_model=PilotMetaOut)
def get_pilot_metadata() -> PilotMetaOut:
    """Return active pilot city, supported categories, and pincode clusters."""
    return PilotMetaOut(
        city="Jamshedpur, Jharkhand",
        categories=[
            PilotOption(code=c.value, label=CATEGORY_LABELS[c.value])
            for c in ServiceCategory
        ],
        pincode_clusters=[
            PilotOption(code=p.value, label=PINCODE_LOCALITY_LABELS[p.value])
            for p in PincodeCluster
        ],
    )
