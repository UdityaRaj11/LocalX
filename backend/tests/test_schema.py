"""Database schema verification tests for Day 1 tables and constraints."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingEvent
from app.models.professional import Professional
from app.models.request import ServiceRequest
from app.models.user import User


def test_required_day1_tables_exist(db_session: Session) -> None:
    inspector = inspect(db_session.bind)
    table_names = set(inspector.get_table_names())
    expected = {
        "users",
        "otp_challenges",
        "professionals",
        "requests",
        "bookings",
        "booking_events",
    }
    assert expected.issubset(table_names)


def test_pilot_category_and_pincode_constraints(db_session: Session) -> None:
    user = User(phone="+919876543210", full_name="Ravi Kumar", role="professional")
    db_session.add(user)
    db_session.commit()

    # Non-pilot category like 'carpenter' must be rejected by DB check constraint.
    bad_prof = Professional(
        user_id=user.id,
        category="carpenter",
        pincode_cluster="831001",
    )
    db_session.add(bad_prof)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Non-pilot pincode must be rejected by DB check constraint.
    bad_pincode_prof = Professional(
        user_id=user.id,
        category="electrician",
        pincode_cluster="831002",
    )
    db_session.add(bad_pincode_prof)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_booking_and_booking_events_roundtrip(db_session: Session) -> None:
    customer = User(phone="+919876543211", full_name="Anita Devi", role="customer")
    pro_user = User(phone="+919876543212", full_name="Suresh", role="professional")
    db_session.add_all([customer, pro_user])
    db_session.commit()

    pro = Professional(
        user_id=pro_user.id,
        category="plumber",
        pincode_cluster="831005",
        is_verified=True,
        is_available=True,
    )
    db_session.add(pro)
    db_session.commit()

    req = ServiceRequest(
        customer_id=customer.id,
        category="plumber",
        pincode_cluster="831005",
        address_text="Kadma Flat 12B",
        description="Kitchen sink pipe leaking",
        status="BROADCASTING",
    )
    db_session.add(req)
    db_session.commit()

    booking = Booking(
        id=uuid.uuid4(),
        request_id=req.id,
        customer_id=customer.id,
        professional_id=pro.id,
        category="plumber",
        pincode_cluster="831005",
        status="ACCEPTED",
    )
    db_session.add(booking)
    db_session.commit()

    event_row = BookingEvent(
        booking_id=booking.id,
        from_status="BROADCASTING",
        to_status="ACCEPTED",
        actor_user_id=pro_user.id,
        note="Accepted via test",
    )
    db_session.add(event_row)
    db_session.commit()

    db_session.refresh(booking)
    assert len(booking.events) == 1
    assert booking.events[0].to_status == "ACCEPTED"


def test_database_url_normalizes_render_postgres_schemes() -> None:
    from app.core.config import Settings

    assert (
        Settings(DATABASE_URL="postgres://u:p@host:5432/db").DATABASE_URL
        == "postgresql+psycopg://u:p@host:5432/db"
    )
    assert (
        Settings(DATABASE_URL="postgresql://u:p@host:5432/db").DATABASE_URL
        == "postgresql+psycopg://u:p@host:5432/db"
    )
    assert (
        Settings(DATABASE_URL="postgresql+psycopg://u:p@host:5432/db").DATABASE_URL
        == "postgresql+psycopg://u:p@host:5432/db"
    )
