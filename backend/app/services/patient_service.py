"""Patient profile management and personal appointment summary helpers."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.auth import hash_password, validate_password_strength, verify_password
from app.core.models import (
    STATUS_BOOKED,
    STATUS_CANCELLED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    AuditLog,
    User,
)
from app.services.appointment_service import get_patient_appointments
from app.core.utils import is_valid_phone, local_now


class PatientServiceError(Exception):
    """Raised when patient profile updates fail validation."""


def update_patient_profile(
    session: Session,
    user_id: int,
    full_name: str,
    phone: str,
    new_password: str = "",
    current_password: str = "",
) -> User:
    user = session.get(User, user_id)
    if not user:
        raise PatientServiceError("User account not found.")

    clean_name = (full_name or "").strip()
    clean_phone = (phone or "").strip()
    if len(clean_name) < 2:
        raise PatientServiceError("Full name must be at least 2 characters.")
    if not is_valid_phone(clean_phone):
        raise PatientServiceError("Please enter a valid phone number.")

    user.full_name = clean_name
    user.phone = clean_phone

    if new_password:
        if not verify_password(current_password, user.password_hash):
            raise PatientServiceError("Current password is incorrect.")
        ok, msg = validate_password_strength(new_password)
        if not ok:
            raise PatientServiceError(msg)
        user.password_hash = hash_password(new_password)

    session.add(
        AuditLog(
            actor_id=user.user_id,
            appointment_id=None,
            action=f"Updated profile for {user.email}",
        )
    )
    session.commit()
    session.refresh(user)
    return user


def get_patient_metrics(session: Session, patient_id: int) -> dict[str, int]:
    appts = get_patient_appointments(session, patient_id)
    today = local_now().date()
    upcoming = sum(
        1
        for a in appts
        if a.appointment_status in {STATUS_BOOKED, STATUS_CHECKED_IN}
        and a.appointment_date >= today
    )
    completed = sum(1 for a in appts if a.appointment_status == STATUS_COMPLETED)
    cancelled = sum(1 for a in appts if a.appointment_status == STATUS_CANCELLED)
    return {
        "total": len(appts),
        "upcoming": upcoming,
        "completed": completed,
        "cancelled": cancelled,
    }
