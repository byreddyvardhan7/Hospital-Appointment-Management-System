"""Appointment booking, cancellation, rescheduling, status updates, and reminders."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.models import ROLE_ADMIN, ROLE_DOCTOR, ROLE_PATIENT, User
from app.schemas import (
    BookAppointmentRequest,
    ReminderDispatchRequest,
    RescheduleRequest,
    StatusUpdateRequest,
    serialize_appointment,
)
from app.security import get_current_user, get_db, require_roles
from app.services.appointment_service import (
    AppointmentError,
    AuthorizationError,
    SlotUnavailableError,
    book_appointment,
    cancel_appointment,
    get_all_appointments,
    get_appointment_by_id,
    get_doctor_appointments,
    get_patient_appointments,
    reschedule_appointment,
    send_upcoming_reminders,
    update_appointment_status,
)

router = APIRouter(prefix="/api/appointments", tags=["Appointments"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: BookAppointmentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_PATIENT, ROLE_ADMIN)),
):
    patient_id = (
        payload.patient_id
        if (current_user.role == ROLE_ADMIN and payload.patient_id is not None)
        else current_user.user_id
    )
    try:
        appt = book_appointment(
            session=db,
            patient_id=patient_id,
            doctor_id=payload.doctor_id,
            appointment_date=payload.appointment_date,
            appointment_time=payload.appointment_time,
            reason=payload.reason,
            actor_id=current_user.user_id,
        )
    except SlotUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AppointmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return serialize_appointment(appt)


@router.get("/mine")
def my_appointments(
    status_filter: str = Query(default="All", alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_PATIENT)),
):
    items = get_patient_appointments(
        db, current_user.user_id, status_filter=status_filter
    )
    return {"appointments": [serialize_appointment(a) for a in items]}


@router.get("/doctor")
def doctor_appointments(
    target_date: date | None = Query(default=None, alias="date"),
    status_filter: str = Query(default="All", alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR)),
):
    if not current_user.doctor_profile:
        raise HTTPException(status_code=404, detail="Doctor profile not linked.")
    items = get_doctor_appointments(
        db,
        doctor_id=current_user.doctor_profile.doctor_id,
        target_date=target_date,
        status_filter=status_filter,
    )
    return {"appointments": [serialize_appointment(a) for a in items]}


@router.get("")
def all_appointments(
    target_date: date | None = Query(default=None, alias="date"),
    doctor_id: int | None = Query(default=None),
    status_filter: str = Query(default="All", alias="status"),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    items = get_all_appointments(
        db,
        target_date=target_date,
        doctor_id=doctor_id,
        status_filter=status_filter,
    )
    return {"appointments": [serialize_appointment(a) for a in items]}


@router.post("/reminders")
def dispatch_reminders(
    payload: ReminderDispatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    doctor_id = payload.doctor_id
    if current_user.role == ROLE_DOCTOR:
        if not current_user.doctor_profile:
            raise HTTPException(status_code=404, detail="Doctor profile not linked.")
        doctor_id = current_user.doctor_profile.doctor_id

    count = send_upcoming_reminders(
        session=db,
        days_ahead=payload.days_ahead,
        doctor_id=doctor_id,
        actor_id=current_user.user_id,
    )
    return {"sent": count}


@router.get("/{appointment_id}")
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        appt = get_appointment_by_id(db, appointment_id, current_user)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except AppointmentError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return serialize_appointment(appt)


@router.post("/{appointment_id}/cancel")
def cancel(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        appt = cancel_appointment(db, appointment_id, current_user)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except AppointmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return serialize_appointment(appt)


@router.post("/{appointment_id}/reschedule")
def reschedule(
    appointment_id: int,
    payload: RescheduleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        appt = reschedule_appointment(
            session=db,
            appointment_id=appointment_id,
            new_date=payload.new_date,
            new_time=payload.new_time,
            actor=current_user,
        )
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except SlotUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AppointmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return serialize_appointment(appt)


@router.patch("/{appointment_id}/status")
def change_status(
    appointment_id: int,
    payload: StatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    try:
        appt = update_appointment_status(
            session=db,
            appointment_id=appointment_id,
            new_status=payload.status,
            actor=current_user,
        )
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    except SlotUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except AppointmentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return serialize_appointment(appt)
