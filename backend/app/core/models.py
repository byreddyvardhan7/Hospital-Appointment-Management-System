"""SQLAlchemy ORM models for the Hospital Appointment Management System."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# Shared status & role constants
ROLE_PATIENT = "patient"
ROLE_DOCTOR = "doctor"
ROLE_ADMIN = "admin"
VALID_ROLES = (ROLE_PATIENT, ROLE_DOCTOR, ROLE_ADMIN)

STATUS_BOOKED = "Booked"
STATUS_CHECKED_IN = "Checked In"
STATUS_COMPLETED = "Completed"
STATUS_CANCELLED = "Cancelled"
STATUS_NO_SHOW = "No-show"
APPOINTMENT_STATUSES = (
    STATUS_BOOKED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    STATUS_CANCELLED,
    STATUS_NO_SHOW,
)
ACTIVE_APPOINTMENT_STATUSES = (STATUS_BOOKED, STATUS_CHECKED_IN)

AVAIL_AVAILABLE = "Available"
AVAIL_BLOCKED = "Blocked"


def utcnow() -> datetime:
    """Return current naive UTC datetime for consistent SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    """Users table for patients, doctors, and hospital administrators."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('patient', 'doctor', 'admin')", name="ck_users_valid_role"
        ),
    )

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=ROLE_PATIENT)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    doctor_profile: Mapped["Doctor | None"] = relationship(
        "Doctor", back_populates="user", uselist=False
    )
    patient_appointments: Mapped[list["Appointment"]] = relationship(
        "Appointment",
        back_populates="patient",
        foreign_keys="Appointment.patient_id",
    )
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="user"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="actor"
    )

    def __repr__(self) -> str:
        return f"<User id={self.user_id} email={self.email!r} role={self.role!r}>"


class Doctor(Base):
    """Doctors table extending a User account with medical metadata."""

    __tablename__ = "doctors"
    __table_args__ = (
        CheckConstraint("experience >= 0", name="ck_doctors_experience_nonneg"),
        CheckConstraint("consultation_fee >= 0", name="ck_doctors_fee_nonneg"),
    )

    doctor_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    specialization: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    experience: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    consultation_fee: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    qualification: Mapped[str] = mapped_column(String(160), nullable=False, default="MD")
    bio: Mapped[str] = mapped_column(Text, nullable=False, default="")
    active_status: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    user: Mapped["User"] = relationship("User", back_populates="doctor_profile")
    availabilities: Mapped[list["DoctorAvailability"]] = relationship(
        "DoctorAvailability", back_populates="doctor", cascade="all, delete-orphan"
    )
    appointments: Mapped[list["Appointment"]] = relationship(
        "Appointment", back_populates="doctor"
    )

    def __repr__(self) -> str:
        return f"<Doctor id={self.doctor_id} spec={self.specialization!r}>"


class DoctorAvailability(Base):
    """Doctor working schedule windows and blocked dates."""

    __tablename__ = "doctor_availability"
    __table_args__ = (
        CheckConstraint(
            "availability_status IN ('Available', 'Blocked')",
            name="ck_availability_status",
        ),
        CheckConstraint("slot_duration > 0", name="ck_slot_duration_positive"),
        UniqueConstraint(
            "doctor_id",
            "available_date",
            "start_time",
            "end_time",
            "availability_status",
            name="uq_doctor_availability_window",
        ),
        Index("ix_doctor_avail_date", "doctor_id", "available_date"),
    )

    availability_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    doctor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("doctors.doctor_id", ondelete="CASCADE"), nullable=False
    )
    available_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    slot_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    availability_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=AVAIL_AVAILABLE
    )
    note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="availabilities")


class Appointment(Base):
    """Appointments table with database-enforced double-booking protection."""

    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(
            "appointment_status IN ('Booked', 'Checked In', 'Completed', 'Cancelled', 'No-show')",
            name="ck_appointment_status",
        ),
        # Partial unique index ensures a doctor cannot have two non-cancelled
        # appointments at the same date & time while releasing cancelled slots.
        Index(
            "uq_doctor_active_slot",
            "doctor_id",
            "appointment_date",
            "appointment_time",
            unique=True,
            sqlite_where=(mapped_column is not None),
        ),
        Index("ix_appointments_date_status", "appointment_date", "appointment_status"),
    )

    appointment_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    appointment_code: Mapped[str] = mapped_column(
        String(24), unique=True, nullable=False, index=True
    )
    patient_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("doctors.doctor_id", ondelete="CASCADE"), nullable=False, index=True
    )
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False)
    appointment_time: Mapped[str] = mapped_column(String(5), nullable=False)  # HH:MM
    reason: Mapped[str] = mapped_column(String(300), nullable=False, default="General Consultation")
    appointment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=STATUS_BOOKED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    patient: Mapped["User"] = relationship(
        "User", back_populates="patient_appointments", foreign_keys=[patient_id]
    )
    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="appointments")
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification", back_populates="appointment", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="appointment"
    )


# Replace placeholder sqlite_where on the partial unique index properly.
for _idx in list(Appointment.__table__.indexes):
    if _idx.name == "uq_doctor_active_slot":
        Appointment.__table__.indexes.discard(_idx)
        break

Index(
    "uq_doctor_active_slot",
    Appointment.__table__.c.doctor_id,
    Appointment.__table__.c.appointment_date,
    Appointment.__table__.c.appointment_time,
    unique=True,
    sqlite_where=(Appointment.__table__.c.appointment_status != STATUS_CANCELLED),
)


class Notification(Base):
    """Email / demo in-app notifications table."""

    __tablename__ = "notifications"

    notification_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    appointment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("appointments.appointment_id", ondelete="SET NULL"),
        nullable=True,
    )
    notification_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="info"
    )
    subject: Mapped[str] = mapped_column(String(160), nullable=False, default="Notification")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Sent (Demo)"
    )
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    user: Mapped["User"] = relationship("User", back_populates="notifications")
    appointment: Mapped["Appointment | None"] = relationship(
        "Appointment", back_populates="notifications"
    )


class AuditLog(Base):
    """Audit logs for accountability on booking and schedule changes."""

    __tablename__ = "audit_logs"

    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    appointment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("appointments.appointment_id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    actor: Mapped["User | None"] = relationship("User", back_populates="audit_logs")
    appointment: Mapped["Appointment | None"] = relationship(
        "Appointment", back_populates="audit_logs"
    )
