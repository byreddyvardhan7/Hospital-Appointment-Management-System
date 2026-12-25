"""Administrator management, analytics DataFrames, and CSV report services."""

from __future__ import annotations

from datetime import date

import pandas as pd
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.auth import hash_password, validate_password_strength
from app.core.models import (
    ROLE_DOCTOR,
    ROLE_PATIENT,
    STATUS_BOOKED,
    STATUS_CANCELLED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    STATUS_NO_SHOW,
    VALID_ROLES,
    Appointment,
    AuditLog,
    Doctor,
    User,
)
from app.core.utils import is_valid_email, is_valid_phone, local_now


class AdminServiceError(Exception):
    """Raised when admin CRUD or access-management operations fail."""


def add_doctor(
    session: Session,
    full_name: str,
    email: str,
    phone: str,
    password: str,
    specialization: str,
    experience: int,
    consultation_fee: float,
    qualification: str = "MD",
    bio: str = "",
    actor_id: int | None = None,
) -> Doctor:
    """Create a new doctor user account and linked doctor profile."""
    clean_name = (full_name or "").strip()
    clean_email = (email or "").strip().lower()
    clean_phone = (phone or "").strip()
    clean_spec = (specialization or "").strip()

    if len(clean_name) < 2:
        raise AdminServiceError("Doctor name must be at least 2 characters.")
    if not is_valid_email(clean_email):
        raise AdminServiceError("Please enter a valid email address.")
    if not is_valid_phone(clean_phone):
        raise AdminServiceError("Please enter a valid phone number.")
    if not clean_spec:
        raise AdminServiceError("Specialization is required.")
    if experience < 0:
        raise AdminServiceError("Experience cannot be negative.")
    if consultation_fee < 0:
        raise AdminServiceError("Consultation fee cannot be negative.")

    ok, msg = validate_password_strength(password)
    if not ok:
        raise AdminServiceError(msg)

    if session.scalar(select(User).where(User.email == clean_email)):
        raise AdminServiceError("A user with this email already exists.")

    user = User(
        full_name=clean_name,
        email=clean_email,
        phone=clean_phone,
        password_hash=hash_password(password),
        role=ROLE_DOCTOR,
        is_active=True,
    )
    session.add(user)
    session.flush()

    doctor = Doctor(
        user_id=user.user_id,
        specialization=clean_spec,
        experience=int(experience),
        consultation_fee=float(consultation_fee),
        qualification=(qualification or "MD").strip()[:160],
        bio=(bio or "").strip(),
        active_status=True,
    )
    session.add(doctor)
    session.flush()

    session.add(
        AuditLog(
            actor_id=actor_id,
            appointment_id=None,
            action=f"Added doctor {clean_name} ({clean_spec}, ID {doctor.doctor_id})",
        )
    )
    session.commit()
    session.refresh(doctor)
    return doctor


def update_doctor(
    session: Session,
    doctor_id: int,
    full_name: str,
    phone: str,
    specialization: str,
    experience: int,
    consultation_fee: float,
    qualification: str,
    bio: str,
    active_status: bool,
    actor_id: int | None = None,
) -> Doctor:
    doctor = session.scalar(
        select(Doctor).options(joinedload(Doctor.user)).where(Doctor.doctor_id == doctor_id)
    )
    if not doctor:
        raise AdminServiceError("Doctor not found.")
    if len((full_name or "").strip()) < 2:
        raise AdminServiceError("Doctor name must be at least 2 characters.")
    if not is_valid_phone((phone or "").strip()):
        raise AdminServiceError("Please enter a valid phone number.")
    if experience < 0 or consultation_fee < 0:
        raise AdminServiceError("Experience and fee must be non-negative.")

    doctor.user.full_name = full_name.strip()
    doctor.user.phone = phone.strip()
    doctor.user.is_active = bool(active_status)
    doctor.specialization = specialization.strip()
    doctor.experience = int(experience)
    doctor.consultation_fee = float(consultation_fee)
    doctor.qualification = (qualification or "MD").strip()[:160]
    doctor.bio = (bio or "").strip()
    doctor.active_status = bool(active_status)

    session.add(
        AuditLog(
            actor_id=actor_id,
            appointment_id=None,
            action=f"Updated doctor ID {doctor_id} ({doctor.user.full_name})",
        )
    )
    session.commit()
    session.refresh(doctor)
    return doctor


def list_patients(session: Session) -> list[User]:
    stmt = (
        select(User)
        .where(User.role == ROLE_PATIENT)
        .order_by(desc(User.created_at), User.full_name)
    )
    return list(session.scalars(stmt).all())


def list_all_users(session: Session) -> list[User]:
    stmt = select(User).order_by(User.role, User.full_name)
    return list(session.scalars(stmt).all())


def update_user_access(
    session: Session,
    target_user_id: int,
    is_active: bool,
    new_role: str | None = None,
    actor_id: int | None = None,
) -> User:
    """Activate/deactivate user accounts or adjust role safely."""
    if actor_id is not None and actor_id == target_user_id and not is_active:
        raise AdminServiceError("You cannot deactivate your own administrator account.")

    user = session.get(User, target_user_id)
    if not user:
        raise AdminServiceError("User not found.")

    user.is_active = bool(is_active)
    if new_role is not None:
        if new_role not in VALID_ROLES:
            raise AdminServiceError(f"Invalid role: {new_role}")
        user.role = new_role

    if user.doctor_profile:
        user.doctor_profile.active_status = bool(is_active)

    state = "activated" if user.is_active else "deactivated"
    session.add(
        AuditLog(
            actor_id=actor_id,
            appointment_id=None,
            action=f"User access updated: {user.email} ({state}, role={user.role})",
        )
    )
    session.commit()
    session.refresh(user)
    return user


def get_hospital_metrics(session: Session, target_date: date | None = None) -> dict[str, int]:
    today = target_date or local_now().date()
    total_patients = (
        session.scalar(select(func.count(User.user_id)).where(User.role == ROLE_PATIENT))
        or 0
    )
    total_doctors = session.scalar(select(func.count(Doctor.doctor_id))) or 0
    total_appts = session.scalar(select(func.count(Appointment.appointment_id))) or 0
    today_appts = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_date == today
            )
        )
        or 0
    )
    completed = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_status == STATUS_COMPLETED
            )
        )
        or 0
    )
    cancelled = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_status == STATUS_CANCELLED
            )
        )
        or 0
    )
    checked_in = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_status == STATUS_CHECKED_IN
            )
        )
        or 0
    )
    booked = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_status == STATUS_BOOKED
            )
        )
        or 0
    )
    no_show = (
        session.scalar(
            select(func.count(Appointment.appointment_id)).where(
                Appointment.appointment_status == STATUS_NO_SHOW
            )
        )
        or 0
    )
    return {
        "total_patients": int(total_patients),
        "total_doctors": int(total_doctors),
        "total_appointments": int(total_appts),
        "today_appointments": int(today_appts),
        "completed_appointments": int(completed),
        "cancelled_appointments": int(cancelled),
        "checked_in_appointments": int(checked_in),
        "booked_appointments": int(booked),
        "no_show_appointments": int(no_show),
    }


def build_appointments_dataframe(session: Session) -> pd.DataFrame:
    """Return a clean Pandas DataFrame of all appointments for charts and CSV reports."""
    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.user),
        )
        .order_by(Appointment.appointment_date, Appointment.appointment_time)
    )
    rows = []
    for appt in session.scalars(stmt).unique().all():
        rows.append(
            {
                "Appointment ID": appt.appointment_code,
                "DB ID": appt.appointment_id,
                "Patient Name": appt.patient.full_name,
                "Patient Email": appt.patient.email,
                "Doctor Name": appt.doctor.user.full_name,
                "Specialization": appt.doctor.specialization,
                "Fee": float(appt.doctor.consultation_fee),
                "Date": appt.appointment_date,
                "Time": appt.appointment_time,
                "Month": appt.appointment_date.strftime("%Y-%m"),
                "Status": appt.appointment_status,
                "Reason": appt.reason,
                "Created At": appt.created_at.strftime("%Y-%m-%d %H:%M"),
            }
        )
    if not rows:
        return pd.DataFrame(
            columns=[
                "Appointment ID",
                "DB ID",
                "Patient Name",
                "Patient Email",
                "Doctor Name",
                "Specialization",
                "Fee",
                "Date",
                "Time",
                "Month",
                "Status",
                "Reason",
                "Created At",
            ]
        )
    return pd.DataFrame(rows)


def get_report_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Generate aggregated report tables required by the Reports page."""
    if df.empty:
        empty = pd.DataFrame()
        return {
            "daily": empty,
            "doctor_wise": empty,
            "status_dist": empty,
            "monthly_trends": empty,
            "cancellation_stats": empty,
        }

    daily = (
        df.groupby("Date", as_index=False)
        .agg(
            Total=("Appointment ID", "count"),
            Completed=("Status", lambda s: (s == STATUS_COMPLETED).sum()),
            Cancelled=("Status", lambda s: (s == STATUS_CANCELLED).sum()),
            Active=("Status", lambda s: s.isin([STATUS_BOOKED, STATUS_CHECKED_IN]).sum()),
        )
        .sort_values("Date")
    )

    doctor_wise = (
        df.groupby(["Doctor Name", "Specialization"], as_index=False)
        .agg(
            Total=("Appointment ID", "count"),
            Completed=("Status", lambda s: (s == STATUS_COMPLETED).sum()),
            Cancelled=("Status", lambda s: (s == STATUS_CANCELLED).sum()),
            No_Show=("Status", lambda s: (s == STATUS_NO_SHOW).sum()),
            Revenue_Completed=(
                "Fee",
                lambda s: s[df.loc[s.index, "Status"] == STATUS_COMPLETED].sum(),
            ),
        )
        .sort_values("Total", ascending=False)
    )

    status_dist = (
        df.groupby("Status", as_index=False)
        .agg(Count=("Appointment ID", "count"))
        .sort_values("Count", ascending=False)
    )
    status_dist["Percentage"] = (
        status_dist["Count"] / status_dist["Count"].sum() * 100
    ).round(1)

    monthly_trends = (
        df.groupby("Month", as_index=False)
        .agg(
            Total=("Appointment ID", "count"),
            Completed=("Status", lambda s: (s == STATUS_COMPLETED).sum()),
            Cancelled=("Status", lambda s: (s == STATUS_CANCELLED).sum()),
        )
        .sort_values("Month")
    )

    cancellation_stats = (
        df.groupby("Doctor Name", as_index=False)
        .agg(
            Total_Appointments=("Appointment ID", "count"),
            Cancelled=("Status", lambda s: (s == STATUS_CANCELLED).sum()),
        )
    )
    cancellation_stats["Cancellation Rate (%)"] = (
        cancellation_stats["Cancelled"]
        / cancellation_stats["Total_Appointments"]
        * 100
    ).round(1)
    cancellation_stats = cancellation_stats.sort_values(
        "Cancellation Rate (%)", ascending=False
    )

    return {
        "daily": daily,
        "doctor_wise": doctor_wise,
        "status_dist": status_dist,
        "monthly_trends": monthly_trends,
        "cancellation_stats": cancellation_stats,
    }


def get_audit_logs(session: Session, limit: int = 100) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .options(joinedload(AuditLog.actor), joinedload(AuditLog.appointment))
        .order_by(desc(AuditLog.timestamp), desc(AuditLog.log_id))
        .limit(limit)
    )
    return list(session.scalars(stmt).unique().all())
