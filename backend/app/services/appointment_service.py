"""Transaction-safe appointment booking, cancellation, rescheduling, and status services."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import and_, desc, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import Config
from app.core.models import (
    ROLE_ADMIN,
    ROLE_DOCTOR,
    ROLE_PATIENT,
    STATUS_BOOKED,
    STATUS_CANCELLED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    STATUS_NO_SHOW,
    APPOINTMENT_STATUSES,
    Appointment,
    AuditLog,
    Doctor,
    User,
)
from app.services.doctor_service import get_available_slots
from app.services.notification_service import (
    notify_booking_confirmation,
    notify_cancellation,
    notify_reminder,
    notify_reschedule,
)
from app.core.utils import (
    generate_appointment_code,
    is_slot_in_past,
    is_within_cutoff,
    local_now,
)


class AppointmentError(Exception):
    """Base error for appointment workflow failures."""


class SlotUnavailableError(AppointmentError):
    """Raised when a requested slot is blocked, outside clinic hours, or already booked."""


class AuthorizationError(AppointmentError):
    """Raised when a user tries to access or mutate an unauthorized appointment."""


def _acquire_sqlite_write_lock(session: Session) -> None:
    """Upgrade a SQLite transaction to IMMEDIATE when safe to serialize concurrent writes."""
    bind = session.get_bind()
    if bind is None or bind.dialect.name != "sqlite":
        return
    if not session.in_transaction():
        try:
            session.execute(text("BEGIN IMMEDIATE"))
        except Exception:
            # Fallback to normal transaction + partial unique index integrity check
            pass


def _authorize_appointment_access(
    user: dict | User,
    appointment: Appointment,
    require_staff_for_status: bool = False,
) -> None:
    role = user["role"] if isinstance(user, dict) else user.role
    uid = user["user_id"] if isinstance(user, dict) else user.user_id

    if role == ROLE_ADMIN:
        return
    if require_staff_for_status:
        if role == ROLE_DOCTOR and appointment.doctor.user_id == uid:
            return
        raise AuthorizationError("Only the assigned doctor or administrator can update visit status.")
    if role == ROLE_PATIENT and appointment.patient_id == uid:
        return
    if role == ROLE_DOCTOR and appointment.doctor.user_id == uid:
        return
    raise AuthorizationError("Access denied: you cannot access another user's appointment.")


def book_appointment(
    session: Session,
    patient_id: int,
    doctor_id: int,
    appointment_date: date,
    appointment_time: str,
    reason: str = "General Consultation",
    actor_id: int | None = None,
    reference_now: datetime | None = None,
) -> Appointment:
    """Book an appointment atomically while strictly preventing double-bookings."""
    ref_now = reference_now or local_now()

    if is_slot_in_past(appointment_date, appointment_time, reference_now=ref_now):
        raise AppointmentError("Appointments cannot be booked in the past.")

    patient = session.get(User, patient_id)
    if not patient or not patient.is_active:
        raise AppointmentError("Patient account not found or inactive.")

    doctor = session.scalar(
        select(Doctor).options(joinedload(Doctor.user)).where(Doctor.doctor_id == doctor_id)
    )
    if not doctor or not doctor.active_status or not doctor.user.is_active:
        raise AppointmentError("Selected doctor is currently unavailable.")

    # Serialize concurrent booking attempts on SQLite
    _acquire_sqlite_write_lock(session)

    # Re-check slot availability inside the transaction
    open_slots = get_available_slots(
        session, doctor_id, appointment_date, reference_now=ref_now
    )
    if appointment_time not in open_slots:
        session.rollback()
        raise SlotUnavailableError(
            f"The slot {appointment_time} on {appointment_date.strftime('%b %d, %Y')} "
            "is no longer available. Please choose another slot."
        )

    code = generate_appointment_code(appointment_date)
    appointment = Appointment(
        appointment_code=code,
        patient_id=patient_id,
        doctor_id=doctor_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        reason=(reason or "General Consultation").strip()[:300],
        appointment_status=STATUS_BOOKED,
    )
    session.add(appointment)

    try:
        session.flush()
        # Attach relations for notification message generation
        appointment.patient = patient
        appointment.doctor = doctor
        session.add(
            AuditLog(
                actor_id=actor_id or patient_id,
                appointment_id=appointment.appointment_id,
                action=(
                    f"Booked {code} with Dr. {doctor.user.full_name} "
                    f"on {appointment_date} at {appointment_time}"
                ),
            )
        )
        notify_booking_confirmation(session, appointment)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise SlotUnavailableError(
            f"The slot {appointment_time} on {appointment_date.strftime('%b %d, %Y')} "
            "was just booked by another patient. Please pick a different time."
        ) from exc

    session.refresh(appointment)
    return appointment


def get_appointment_by_id(
    session: Session, appointment_id: int, actor: dict | User
) -> Appointment:
    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.user),
        )
        .where(Appointment.appointment_id == appointment_id)
    )
    appt = session.scalar(stmt)
    if not appt:
        raise AppointmentError("Appointment not found.")
    _authorize_appointment_access(actor, appt)
    return appt


def cancel_appointment(
    session: Session,
    appointment_id: int,
    actor: dict | User,
    reference_now: datetime | None = None,
) -> Appointment:
    """Cancel an appointment and immediately release its slot."""
    appt = get_appointment_by_id(session, appointment_id, actor)
    if appt.appointment_status == STATUS_CANCELLED:
        raise AppointmentError("This appointment is already cancelled.")
    if appt.appointment_status == STATUS_COMPLETED:
        raise AppointmentError("Completed appointments cannot be cancelled.")

    actor_role = actor["role"] if isinstance(actor, dict) else actor.role
    actor_id = actor["user_id"] if isinstance(actor, dict) else actor.user_id
    actor_name = actor["full_name"] if isinstance(actor, dict) else actor.full_name

    if actor_role == ROLE_PATIENT and not is_within_cutoff(
        appt.appointment_date,
        appt.appointment_time,
        Config.CANCELLATION_CUTOFF_MINUTES,
        reference_now=reference_now,
    ):
        raise AppointmentError(
            "Cancellation deadline has passed for this appointment."
        )

    appt.appointment_status = STATUS_CANCELLED
    session.add(
        AuditLog(
            actor_id=actor_id,
            appointment_id=appt.appointment_id,
            action=f"Cancelled {appt.appointment_code} (slot {appt.appointment_date} {appt.appointment_time} released)",
        )
    )
    notify_cancellation(session, appt, cancelled_by=actor_name)
    session.commit()
    session.refresh(appt)
    return appt


def reschedule_appointment(
    session: Session,
    appointment_id: int,
    new_date: date,
    new_time: str,
    actor: dict | User,
    reference_now: datetime | None = None,
) -> Appointment:
    """Atomically release the old slot and reserve the new slot."""
    ref_now = reference_now or local_now()
    appt = get_appointment_by_id(session, appointment_id, actor)

    if appt.appointment_status in {STATUS_CANCELLED, STATUS_COMPLETED, STATUS_NO_SHOW}:
        raise AppointmentError(
            f"Appointments with status '{appt.appointment_status}' cannot be rescheduled."
        )

    actor_role = actor["role"] if isinstance(actor, dict) else actor.role
    actor_id = actor["user_id"] if isinstance(actor, dict) else actor.user_id
    actor_name = actor["full_name"] if isinstance(actor, dict) else actor.full_name

    if actor_role == ROLE_PATIENT and not is_within_cutoff(
        appt.appointment_date,
        appt.appointment_time,
        Config.RESCHEDULE_CUTOFF_MINUTES,
        reference_now=ref_now,
    ):
        raise AppointmentError("Rescheduling deadline has passed for this appointment.")

    if is_slot_in_past(new_date, new_time, reference_now=ref_now):
        raise AppointmentError("Cannot reschedule an appointment to a past time.")

    if appt.appointment_date == new_date and appt.appointment_time == new_time:
        return appt

    open_slots = get_available_slots(
        session,
        appt.doctor_id,
        new_date,
        exclude_appointment_id=appt.appointment_id,
        reference_now=ref_now,
    )
    if new_time not in open_slots:
        raise SlotUnavailableError(
            f"The selected slot {new_time} on {new_date.strftime('%b %d, %Y')} is unavailable."
        )

    old_date_str = appt.appointment_date.strftime("%b %d, %Y")
    old_time_str = appt.appointment_time

    appt.appointment_date = new_date
    appt.appointment_time = new_time
    appt.appointment_status = STATUS_BOOKED

    try:
        session.add(
            AuditLog(
                actor_id=actor_id,
                appointment_id=appt.appointment_id,
                action=(
                    f"Rescheduled {appt.appointment_code} from {old_date_str} {old_time_str} "
                    f"to {new_date} {new_time}"
                ),
            )
        )
        notify_reschedule(
            session, appt, old_date_str, old_time_str, rescheduled_by=actor_name
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise SlotUnavailableError(
            "The new slot was just reserved by someone else. Your original appointment is unchanged."
        ) from exc

    session.refresh(appt)
    return appt


def update_appointment_status(
    session: Session,
    appointment_id: int,
    new_status: str,
    actor: dict | User,
) -> Appointment:
    """Update appointment status (Booked, Checked In, Completed, Cancelled, No-show)."""
    if new_status not in APPOINTMENT_STATUSES:
        raise AppointmentError(f"Invalid appointment status: {new_status}")

    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.user),
        )
        .where(Appointment.appointment_id == appointment_id)
    )
    appt = session.scalar(stmt)
    if not appt:
        raise AppointmentError("Appointment not found.")

    _authorize_appointment_access(actor, appt, require_staff_for_status=True)

    old_status = appt.appointment_status
    if old_status == new_status:
        return appt

    actor_id = actor["user_id"] if isinstance(actor, dict) else actor.user_id
    actor_name = actor["full_name"] if isinstance(actor, dict) else actor.full_name

    appt.appointment_status = new_status
    try:
        session.add(
            AuditLog(
                actor_id=actor_id,
                appointment_id=appt.appointment_id,
                action=f"Status of {appt.appointment_code} changed from '{old_status}' to '{new_status}'",
            )
        )
        if new_status == STATUS_CANCELLED:
            notify_cancellation(session, appt, cancelled_by=actor_name)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise SlotUnavailableError(
            "Cannot reactivate this appointment because another booking now occupies this slot."
        ) from exc

    session.refresh(appt)
    return appt


def get_patient_appointments(
    session: Session, patient_id: int, status_filter: str | None = None
) -> list[Appointment]:
    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.doctor).joinedload(Doctor.user),
            joinedload(Appointment.patient),
        )
        .where(Appointment.patient_id == patient_id)
        .order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time))
    )
    if status_filter and status_filter != "All":
        stmt = stmt.where(Appointment.appointment_status == status_filter)
    return list(session.scalars(stmt).unique().all())


def get_doctor_appointments(
    session: Session,
    doctor_id: int,
    target_date: date | None = None,
    status_filter: str | None = None,
) -> list[Appointment]:
    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.user),
        )
        .where(Appointment.doctor_id == doctor_id)
    )
    if target_date is not None:
        stmt = stmt.where(Appointment.appointment_date == target_date)
    if status_filter and status_filter != "All":
        stmt = stmt.where(Appointment.appointment_status == status_filter)
    stmt = stmt.order_by(Appointment.appointment_date, Appointment.appointment_time)
    return list(session.scalars(stmt).unique().all())


def get_all_appointments(
    session: Session,
    target_date: date | None = None,
    doctor_id: int | None = None,
    status_filter: str | None = None,
) -> list[Appointment]:
    stmt = select(Appointment).options(
        joinedload(Appointment.patient),
        joinedload(Appointment.doctor).joinedload(Doctor.user),
    )
    if target_date is not None:
        stmt = stmt.where(Appointment.appointment_date == target_date)
    if doctor_id is not None:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)
    if status_filter and status_filter != "All":
        stmt = stmt.where(Appointment.appointment_status == status_filter)
    stmt = stmt.order_by(
        desc(Appointment.appointment_date), Appointment.appointment_time
    )
    return list(session.scalars(stmt).unique().all())


def send_upcoming_reminders(
    session: Session,
    days_ahead: int = 2,
    doctor_id: int | None = None,
    actor_id: int | None = None,
) -> int:
    """Send demo/SMTP reminder notifications for upcoming Booked appointments."""
    today = local_now().date()
    end_date = today + timedelta(days=days_ahead)
    stmt = (
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor).joinedload(Doctor.user),
        )
        .where(
            and_(
                Appointment.appointment_status == STATUS_BOOKED,
                Appointment.appointment_date >= today,
                Appointment.appointment_date <= end_date,
            )
        )
    )
    if doctor_id is not None:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)

    appts = list(session.scalars(stmt).unique().all())
    for appt in appts:
        notify_reminder(session, appt)
    if appts:
        session.add(
            AuditLog(
                actor_id=actor_id,
                appointment_id=None,
                action=f"Dispatched {len(appts)} upcoming appointment reminder(s)",
            )
        )
        session.commit()
    return len(appts)
