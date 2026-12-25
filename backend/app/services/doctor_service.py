"""Doctor directory, profile lookup, slot computation, and availability management."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.models import (
    AVAIL_AVAILABLE,
    AVAIL_BLOCKED,
    STATUS_CANCELLED,
    Appointment,
    AuditLog,
    Doctor,
    DoctorAvailability,
    User,
)
from app.core.utils import (
    generate_time_slots,
    is_slot_in_past,
    is_time_overlapping,
    is_valid_time_str,
    local_now,
    time_to_minutes,
)


class DoctorServiceError(Exception):
    """Raised when doctor availability or lookup operations fail."""


def get_specializations(session: Session, active_only: bool = True) -> list[str]:
    stmt = select(Doctor.specialization).distinct().order_by(Doctor.specialization)
    if active_only:
        stmt = stmt.where(Doctor.active_status.is_(True))
    return list(session.scalars(stmt).all())


def search_doctors(
    session: Session,
    query: str = "",
    specialization: str = "All",
    active_only: bool = True,
) -> list[Doctor]:
    """Search doctors by name, qualification, or specialization."""
    stmt = (
        select(Doctor)
        .join(User, Doctor.user_id == User.user_id)
        .options(joinedload(Doctor.user))
        .order_by(User.full_name)
    )
    if active_only:
        stmt = stmt.where(Doctor.active_status.is_(True), User.is_active.is_(True))
    if specialization and specialization != "All":
        stmt = stmt.where(Doctor.specialization == specialization)
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(
            or_(
                User.full_name.ilike(pattern),
                Doctor.specialization.ilike(pattern),
                Doctor.qualification.ilike(pattern),
            )
        )
    return list(session.scalars(stmt).unique().all())


def get_doctor_by_id(session: Session, doctor_id: int) -> Doctor | None:
    stmt = (
        select(Doctor)
        .options(joinedload(Doctor.user))
        .where(Doctor.doctor_id == doctor_id)
    )
    return session.scalar(stmt)


def get_doctor_by_user_id(session: Session, user_id: int) -> Doctor | None:
    stmt = (
        select(Doctor)
        .options(joinedload(Doctor.user))
        .where(Doctor.user_id == user_id)
    )
    return session.scalar(stmt)


def get_doctor_availability_records(
    session: Session,
    doctor_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[DoctorAvailability]:
    stmt = select(DoctorAvailability).where(DoctorAvailability.doctor_id == doctor_id)
    if start_date:
        stmt = stmt.where(DoctorAvailability.available_date >= start_date)
    if end_date:
        stmt = stmt.where(DoctorAvailability.available_date <= end_date)
    stmt = stmt.order_by(
        DoctorAvailability.available_date, DoctorAvailability.start_time
    )
    return list(session.scalars(stmt).all())


def add_availability_window(
    session: Session,
    doctor_id: int,
    available_date: date,
    start_time: str,
    end_time: str,
    slot_duration: int = 30,
    note: str = "",
    actor_id: int | None = None,
) -> DoctorAvailability:
    """Create or verify an Available time window for a doctor."""
    if not is_valid_time_str(start_time) or not is_valid_time_str(end_time):
        raise DoctorServiceError("Start and end times must be in HH:MM format.")
    if time_to_minutes(end_time) <= time_to_minutes(start_time):
        raise DoctorServiceError("End time must be after start time.")
    if slot_duration <= 0 or slot_duration > 240:
        raise DoctorServiceError("Slot duration must be between 1 and 240 minutes.")

    doctor = get_doctor_by_id(session, doctor_id)
    if not doctor:
        raise DoctorServiceError("Doctor not found.")

    window = DoctorAvailability(
        doctor_id=doctor_id,
        available_date=available_date,
        start_time=start_time.strip(),
        end_time=end_time.strip(),
        slot_duration=int(slot_duration),
        availability_status=AVAIL_AVAILABLE,
        note=(note or "").strip()[:200],
    )
    session.add(window)
    try:
        session.flush()
        session.add(
            AuditLog(
                actor_id=actor_id,
                appointment_id=None,
                action=(
                    f"Added availability for Dr. ID {doctor_id} on {available_date} "
                    f"({start_time}-{end_time}, {slot_duration} min)"
                ),
            )
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise DoctorServiceError(
            "An identical availability window already exists for this date and time."
        ) from exc

    session.refresh(window)
    return window


def add_recurring_availability(
    session: Session,
    doctor_id: int,
    start_date: date,
    end_date: date,
    weekdays: list[int],
    start_time: str,
    end_time: str,
    slot_duration: int = 30,
    actor_id: int | None = None,
) -> int:
    """Bulk-add available windows across a date range for selected weekdays (0=Mon..6=Sun)."""
    if end_date < start_date:
        raise DoctorServiceError("End date must be on or after start date.")
    if (end_date - start_date).days > 62:
        raise DoctorServiceError("Please add recurring schedules in ranges of 62 days or less.")
    if not weekdays:
        raise DoctorServiceError("Select at least one weekday.")

    created = 0
    cur = start_date
    while cur <= end_date:
        if cur.weekday() in weekdays:
            existing = session.scalar(
                select(DoctorAvailability).where(
                    DoctorAvailability.doctor_id == doctor_id,
                    DoctorAvailability.available_date == cur,
                    DoctorAvailability.start_time == start_time.strip(),
                    DoctorAvailability.end_time == end_time.strip(),
                    DoctorAvailability.availability_status == AVAIL_AVAILABLE,
                )
            )
            if not existing:
                add_availability_window(
                    session=session,
                    doctor_id=doctor_id,
                    available_date=cur,
                    start_time=start_time,
                    end_time=end_time,
                    slot_duration=slot_duration,
                    note="Clinic Schedule",
                    actor_id=actor_id,
                )
                created += 1
        cur += timedelta(days=1)
    return created


def block_doctor_date(
    session: Session,
    doctor_id: int,
    block_date: date,
    start_time: str = "00:00",
    end_time: str = "23:59",
    reason: str = "Doctor unavailable / leave",
    actor_id: int | None = None,
) -> DoctorAvailability:
    """Block a full day or specific time range for a doctor."""
    if not is_valid_time_str(start_time) or not is_valid_time_str(end_time):
        raise DoctorServiceError("Start and end times must be in HH:MM format.")
    if time_to_minutes(end_time) <= time_to_minutes(start_time):
        raise DoctorServiceError("End time must be after start time.")

    doctor = get_doctor_by_id(session, doctor_id)
    if not doctor:
        raise DoctorServiceError("Doctor not found.")

    blocked = DoctorAvailability(
        doctor_id=doctor_id,
        available_date=block_date,
        start_time=start_time.strip(),
        end_time=end_time.strip(),
        slot_duration=30,
        availability_status=AVAIL_BLOCKED,
        note=(reason or "Leave / Blocked")[:200],
    )
    session.add(blocked)
    try:
        session.flush()
        session.add(
            AuditLog(
                actor_id=actor_id,
                appointment_id=None,
                action=(
                    f"Blocked schedule for Dr. ID {doctor_id} on {block_date} "
                    f"({start_time}-{end_time}): {reason}"
                ),
            )
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise DoctorServiceError(
            "This exact date/time range is already blocked."
        ) from exc

    session.refresh(blocked)
    return blocked


def delete_availability_record(
    session: Session,
    availability_id: int,
    actor_id: int | None = None,
) -> None:
    """Remove an availability or block record."""
    rec = session.get(DoctorAvailability, availability_id)
    if not rec:
        raise DoctorServiceError("Availability record not found.")
    summary = f"{rec.availability_status} {rec.available_date} {rec.start_time}-{rec.end_time}"
    doc_id = rec.doctor_id
    session.delete(rec)
    session.add(
        AuditLog(
            actor_id=actor_id,
            appointment_id=None,
            action=f"Deleted availability record for Dr. ID {doc_id}: {summary}",
        )
    )
    session.commit()


def get_available_slots(
    session: Session,
    doctor_id: int,
    target_date: date,
    exclude_appointment_id: int | None = None,
    reference_now: datetime | None = None,
) -> list[str]:
    """Return sorted HH:MM available slots for a doctor on target_date.

    Applies working windows, blocked dates/ranges, active booked slots, and past-time filtering.
    """
    doctor = session.get(Doctor, doctor_id)
    if not doctor or not doctor.active_status:
        return []

    records = session.scalars(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == doctor_id,
            DoctorAvailability.available_date == target_date,
        )
    ).all()

    available_windows = [r for r in records if r.availability_status == AVAIL_AVAILABLE]
    blocked_windows = [r for r in records if r.availability_status == AVAIL_BLOCKED]

    if not available_windows:
        return []

    # Active appointments occupy their slots (Cancelled releases the slot)
    booked_stmt = select(Appointment.appointment_time).where(
        and_(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == target_date,
            Appointment.appointment_status != STATUS_CANCELLED,
        )
    )
    if exclude_appointment_id is not None:
        booked_stmt = booked_stmt.where(
            Appointment.appointment_id != exclude_appointment_id
        )
    booked_times = set(session.scalars(booked_stmt).all())

    ref_now = reference_now or local_now()
    slot_set: set[str] = set()

    for win in available_windows:
        candidates = generate_time_slots(win.start_time, win.end_time, win.slot_duration)
        for slot in candidates:
            if slot in booked_times:
                continue
            if is_slot_in_past(target_date, slot, reference_now=ref_now):
                continue
            blocked = any(
                is_time_overlapping(slot, win.slot_duration, b.start_time, b.end_time)
                for b in blocked_windows
            )
            if blocked:
                continue
            slot_set.add(slot)

    return sorted(slot_set)


def get_next_available_date(session: Session, doctor_id: int, days_ahead: int = 30) -> date | None:
    today = local_now().date()
    for offset in range(days_ahead + 1):
        candidate = today + timedelta(days=offset)
        if get_available_slots(session, doctor_id, candidate):
            return candidate
    return None
