"""Pydantic request/response schemas and ORM serializers."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.core.models import (
    Appointment,
    AuditLog,
    Doctor,
    DoctorAvailability,
    Notification,
    User,
)
from app.core.utils import format_time_12h


# ---------- Auth & Users ----------
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    phone: str = Field(..., min_length=7, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=7, max_length=30)
    current_password: str = ""
    new_password: str = ""


class UserAccessUpdateRequest(BaseModel):
    is_active: bool
    role: str | None = None


class UserOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: str
    role: str
    is_active: bool
    doctor_id: int | None = None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Doctors & Availability ----------
class DoctorCreateRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    password: str
    specialization: str
    experience: int = Field(..., ge=0, le=70)
    consultation_fee: float = Field(..., ge=0)
    qualification: str = "MD"
    bio: str = ""


class DoctorUpdateRequest(BaseModel):
    full_name: str
    phone: str
    specialization: str
    experience: int = Field(..., ge=0, le=70)
    consultation_fee: float = Field(..., ge=0)
    qualification: str = "MD"
    bio: str = ""
    active_status: bool = True


class AvailabilityCreateRequest(BaseModel):
    available_date: date
    start_time: str
    end_time: str
    slot_duration: int = Field(default=30, ge=5, le=240)
    note: str = "Clinic Hours"


class RecurringAvailabilityRequest(BaseModel):
    start_date: date
    end_date: date
    weekdays: list[int]  # 0=Mon..6=Sun
    start_time: str
    end_time: str
    slot_duration: int = Field(default=30, ge=5, le=240)


class BlockDateRequest(BaseModel):
    block_date: date
    start_time: str = "00:00"
    end_time: str = "23:59"
    reason: str = "Doctor unavailable / leave"


# ---------- Appointments ----------
class BookAppointmentRequest(BaseModel):
    doctor_id: int
    appointment_date: date
    appointment_time: str
    reason: str = "General Consultation"
    patient_id: int | None = None  # Admin only


class RescheduleRequest(BaseModel):
    new_date: date
    new_time: str


class StatusUpdateRequest(BaseModel):
    status: str


class ReminderDispatchRequest(BaseModel):
    days_ahead: int = Field(default=2, ge=0, le=30)
    doctor_id: int | None = None


# ---------- Serializers ----------
def serialize_user(user: User) -> dict:
    return {
        "user_id": user.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_active": bool(user.is_active),
        "doctor_id": user.doctor_profile.doctor_id if user.doctor_profile else None,
        "created_at": user.created_at.isoformat(),
    }


def serialize_doctor(doctor: Doctor, next_available_date: date | None = None) -> dict:
    return {
        "doctor_id": doctor.doctor_id,
        "user_id": doctor.user_id,
        "full_name": doctor.user.full_name,
        "email": doctor.user.email,
        "phone": doctor.user.phone,
        "specialization": doctor.specialization,
        "experience": doctor.experience,
        "consultation_fee": float(doctor.consultation_fee),
        "qualification": doctor.qualification,
        "bio": doctor.bio,
        "active_status": bool(doctor.active_status),
        "next_available_date": (
            next_available_date.isoformat() if next_available_date else None
        ),
    }


def serialize_availability(rec: DoctorAvailability) -> dict:
    return {
        "availability_id": rec.availability_id,
        "doctor_id": rec.doctor_id,
        "available_date": rec.available_date.isoformat(),
        "start_time": rec.start_time,
        "end_time": rec.end_time,
        "slot_duration": rec.slot_duration,
        "availability_status": rec.availability_status,
        "note": rec.note,
        "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
    }


def serialize_appointment(appt: Appointment) -> dict:
    return {
        "appointment_id": appt.appointment_id,
        "appointment_code": appt.appointment_code,
        "patient_id": appt.patient_id,
        "patient_name": appt.patient.full_name,
        "patient_email": appt.patient.email,
        "patient_phone": appt.patient.phone,
        "doctor_id": appt.doctor_id,
        "doctor_name": appt.doctor.user.full_name,
        "specialization": appt.doctor.specialization,
        "consultation_fee": float(appt.doctor.consultation_fee),
        "appointment_date": appt.appointment_date.isoformat(),
        "appointment_time": appt.appointment_time,
        "appointment_time_12h": format_time_12h(appt.appointment_time),
        "reason": appt.reason,
        "appointment_status": appt.appointment_status,
        "created_at": appt.created_at.isoformat(),
        "updated_at": appt.updated_at.isoformat(),
    }


def serialize_notification(n: Notification) -> dict:
    return {
        "notification_id": n.notification_id,
        "user_id": n.user_id,
        "appointment_id": n.appointment_id,
        "notification_type": n.notification_type,
        "subject": n.subject,
        "message": n.message,
        "notification_status": n.notification_status,
        "is_read": bool(n.is_read),
        "created_at": n.created_at.isoformat(),
    }


def serialize_audit_log(lg: AuditLog) -> dict:
    return {
        "log_id": lg.log_id,
        "actor_name": lg.actor.full_name if lg.actor else "System",
        "actor_role": lg.actor.role if lg.actor else None,
        "appointment_code": lg.appointment.appointment_code if lg.appointment else None,
        "action": lg.action,
        "timestamp": lg.timestamp.isoformat(),
    }
