"""Email (SMTP) and demo in-app notification service."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Config
from app.core.models import Appointment, Notification, User


def _send_smtp_email(to_email: str, subject: str, body: str) -> tuple[bool, str]:
    """Send an email via configured SMTP server."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = Config.SMTP_FROM_EMAIL
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=10) as server:
            if Config.SMTP_USE_TLS:
                server.starttls()
            server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
            server.send_message(msg)
        return True, "Sent (SMTP)"
    except Exception as exc:
        return False, f"Failed (Demo Fallback: {exc.__class__.__name__})"


def create_notification(
    session: Session,
    user_id: int,
    subject: str,
    message: str,
    notification_type: str = "info",
    appointment_id: int | None = None,
    recipient_email: str | None = None,
    commit: bool = False,
) -> Notification:
    """Create and deliver a notification via SMTP (if configured) or demo mode."""
    status = "Sent (Demo)"

    if Config.smtp_is_configured():
        target_email = recipient_email
        if not target_email:
            user = session.get(User, user_id)
            target_email = user.email if user else None
        if target_email:
            ok, smtp_status = _send_smtp_email(target_email, subject, message)
            status = smtp_status if ok else smtp_status

    notification = Notification(
        user_id=user_id,
        appointment_id=appointment_id,
        notification_type=notification_type,
        subject=subject[:160],
        message=message,
        notification_status=status[:30],
        is_read=False,
    )
    session.add(notification)
    if commit:
        session.commit()
        session.refresh(notification)
    return notification


def notify_booking_confirmation(session: Session, appointment: Appointment) -> Notification:
    patient_name = appointment.patient.full_name
    doctor_name = appointment.doctor.user.full_name
    spec = appointment.doctor.specialization
    subject = f"Booking Confirmed - {appointment.appointment_code}"
    message = (
        f"Hello {patient_name}, your appointment {appointment.appointment_code} with "
        f"{doctor_name} ({spec}) is confirmed for {appointment.appointment_date.strftime('%b %d, %Y')} "
        f"at {appointment.appointment_time}. Please arrive 10 minutes early."
    )
    return create_notification(
        session=session,
        user_id=appointment.patient_id,
        appointment_id=appointment.appointment_id,
        notification_type="booking_confirmation",
        subject=subject,
        message=message,
        recipient_email=appointment.patient.email,
    )


def notify_cancellation(
    session: Session, appointment: Appointment, cancelled_by: str
) -> Notification:
    patient_name = appointment.patient.full_name
    doctor_name = appointment.doctor.user.full_name
    subject = f"Appointment Cancelled - {appointment.appointment_code}"
    message = (
        f"Hello {patient_name}, your appointment {appointment.appointment_code} with "
        f"{doctor_name} on {appointment.appointment_date.strftime('%b %d, %Y')} at "
        f"{appointment.appointment_time} was cancelled by {cancelled_by}. "
        "The slot has been released and you can rebook anytime."
    )
    return create_notification(
        session=session,
        user_id=appointment.patient_id,
        appointment_id=appointment.appointment_id,
        notification_type="cancellation",
        subject=subject,
        message=message,
        recipient_email=appointment.patient.email,
    )


def notify_reschedule(
    session: Session,
    appointment: Appointment,
    old_date_str: str,
    old_time_str: str,
    rescheduled_by: str,
) -> Notification:
    patient_name = appointment.patient.full_name
    doctor_name = appointment.doctor.user.full_name
    subject = f"Appointment Rescheduled - {appointment.appointment_code}"
    message = (
        f"Hello {patient_name}, your appointment {appointment.appointment_code} with "
        f"{doctor_name} has been moved from {old_date_str} at {old_time_str} to "
        f"{appointment.appointment_date.strftime('%b %d, %Y')} at {appointment.appointment_time} "
        f"(updated by {rescheduled_by})."
    )
    return create_notification(
        session=session,
        user_id=appointment.patient_id,
        appointment_id=appointment.appointment_id,
        notification_type="reschedule",
        subject=subject,
        message=message,
        recipient_email=appointment.patient.email,
    )


def notify_reminder(session: Session, appointment: Appointment) -> Notification:
    patient_name = appointment.patient.full_name
    doctor_name = appointment.doctor.user.full_name
    subject = f"Appointment Reminder - {appointment.appointment_code}"
    message = (
        f"Reminder for {patient_name}: You have an upcoming appointment "
        f"({appointment.appointment_code}) with {doctor_name} "
        f"on {appointment.appointment_date.strftime('%b %d, %Y')} at {appointment.appointment_time}."
    )
    return create_notification(
        session=session,
        user_id=appointment.patient_id,
        appointment_id=appointment.appointment_id,
        notification_type="reminder",
        subject=subject,
        message=message,
        recipient_email=appointment.patient.email,
    )


def get_user_notifications(
    session: Session, user_id: int, limit: int = 30
) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(desc(Notification.created_at), desc(Notification.notification_id))
        .limit(limit)
    )
    return list(session.scalars(stmt).all())


def mark_notifications_read(session: Session, user_id: int) -> int:
    stmt = select(Notification).where(
        Notification.user_id == user_id, Notification.is_read.is_(False)
    )
    items = list(session.scalars(stmt).all())
    for item in items:
        item.is_read = True
    session.commit()
    return len(items)
