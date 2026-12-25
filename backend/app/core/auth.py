"""Authentication, secure password hashing, and role-based access helpers."""

from __future__ import annotations

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models import ROLE_ADMIN, ROLE_DOCTOR, ROLE_PATIENT, AuditLog, User
from app.core.utils import is_valid_email, is_valid_phone


class AuthError(Exception):
    """Raised on authentication, validation, or authorization failures."""


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def validate_password_strength(password: str) -> tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return False, "Password must include at least one letter and one number."
    return True, ""


def register_patient(
    session: Session,
    full_name: str,
    email: str,
    phone: str,
    password: str,
    confirm_password: str,
) -> User:
    """Validate and register a new patient account."""
    clean_name = (full_name or "").strip()
    clean_email = (email or "").strip().lower()
    clean_phone = (phone or "").strip()

    if len(clean_name) < 2:
        raise AuthError("Full name must be at least 2 characters.")
    if not is_valid_email(clean_email):
        raise AuthError("Please enter a valid email address.")
    if not is_valid_phone(clean_phone):
        raise AuthError("Please enter a valid phone number (7-20 digits/symbols).")
    if password != confirm_password:
        raise AuthError("Passwords do not match.")

    ok, msg = validate_password_strength(password)
    if not ok:
        raise AuthError(msg)

    existing = session.scalar(select(User).where(User.email == clean_email))
    if existing:
        raise AuthError("An account with this email address is already registered.")

    user = User(
        full_name=clean_name,
        email=clean_email,
        phone=clean_phone,
        password_hash=hash_password(password),
        role=ROLE_PATIENT,
        is_active=True,
    )
    session.add(user)
    session.flush()
    session.add(
        AuditLog(
            actor_id=user.user_id,
            appointment_id=None,
            action=f"Patient account registered: {clean_email}",
        )
    )
    session.commit()
    session.refresh(user)
    return user


def authenticate_user(session: Session, email: str, password: str) -> User:
    """Authenticate a user by email and password."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        raise AuthError("Please enter both email and password.")

    user = session.scalar(select(User).where(User.email == clean_email))
    if not user or not verify_password(password, user.password_hash):
        raise AuthError("Invalid email or password.")
    if not user.is_active:
        raise AuthError(
            "Your account has been deactivated. Please contact the hospital administrator."
        )
    return user


def get_user_by_id(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def require_role(user: dict | User | None, allowed_roles: tuple[str, ...]) -> None:
    """Raise AuthError if the current user does not hold one of the allowed roles."""
    if user is None:
        raise AuthError("Please log in to access this feature.")
    role = user["role"] if isinstance(user, dict) else user.role
    if role not in allowed_roles:
        raise AuthError("Access denied: you do not have permission for this action.")


def is_admin(user: dict | User | None) -> bool:
    if user is None:
        return False
    return (user["role"] if isinstance(user, dict) else user.role) == ROLE_ADMIN


def is_doctor(user: dict | User | None) -> bool:
    if user is None:
        return False
    return (user["role"] if isinstance(user, dict) else user.role) == ROLE_DOCTOR


def is_patient(user: dict | User | None) -> bool:
    if user is None:
        return False
    return (user["role"] if isinstance(user, dict) else user.role) == ROLE_PATIENT


def serialize_user_session(user: User) -> dict:
    """Create a minimal serializable user dict for Streamlit session_state."""
    return {
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_active": user.is_active,
        "doctor_id": user.doctor_profile.doctor_id if user.doctor_profile else None,
    }
