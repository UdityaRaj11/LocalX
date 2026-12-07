"""Domain constants and enums for LocalX MVP (Jamshedpur Pilot)."""

from enum import Enum


class UserRole(str, Enum):
    CUSTOMER = "customer"
    PROFESSIONAL = "professional"
    ADMIN = "admin"


class ServiceCategory(str, Enum):
    """Pilot strictly supports Electricians and Plumbers only."""

    ELECTRICIAN = "electrician"
    PLUMBER = "plumber"


class PincodeCluster(str, Enum):
    """Jamshedpur pilot pincode clusters."""

    BISTUPUR_SAKCHI = "831001"
    KADMA_SONARI = "831005"


PINCODE_LOCALITY_LABELS: dict[str, str] = {
    PincodeCluster.BISTUPUR_SAKCHI.value: "Bistupur & Sakchi (831001)",
    PincodeCluster.KADMA_SONARI.value: "Kadma & Sonari (831005)",
}

CATEGORY_LABELS: dict[str, str] = {
    ServiceCategory.ELECTRICIAN.value: "Electrician",
    ServiceCategory.PLUMBER.value: "Plumber",
}


class BookingStatus(str, Enum):
    """Simplified MVP booking lifecycle states."""

    SUBMITTED = "SUBMITTED"
    BROADCASTING = "BROADCASTING"
    ACCEPTED = "ACCEPTED"
    ARRIVED = "ARRIVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
