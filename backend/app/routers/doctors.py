"""Doctor directory, profile, slot lookup, and availability management routes."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.models import ROLE_ADMIN, ROLE_DOCTOR, DoctorAvailability, User
from app.core.utils import format_time_12h, local_now
from app.schemas import (
    AvailabilityCreateRequest,
    BlockDateRequest,
    RecurringAvailabilityRequest,
    serialize_availability,
    serialize_doctor,
)
from app.security import get_db, require_roles
from app.services.doctor_service import (
    DoctorServiceError,
    add_availability_window,
    add_recurring_availability,
    block_doctor_date,
    delete_availability_record,
    get_available_slots,
    get_doctor_availability_records,
    get_doctor_by_id,
    get_next_available_date,
    get_specializations,
    search_doctors,
)

router = APIRouter(prefix="/api/doctors", tags=["Doctors & Availability"])


def _verify_schedule_owner(current_user: User, doctor_id: int) -> None:
    if current_user.role == ROLE_ADMIN:
        return
    if (
        current_user.role == ROLE_DOCTOR
        and current_user.doctor_profile
        and current_user.doctor_profile.doctor_id == doctor_id
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You can only manage your own schedule.",
    )


@router.get("/specializations")
def list_specializations(
    active_only: bool = True, db: Session = Depends(get_db)
):
    return {"specializations": get_specializations(db, active_only=active_only)}


@router.get("")
def list_doctors(
    query: str = Query(default=""),
    specialization: str = Query(default="All"),
    active_only: bool = Query(default=True),
    include_next_date: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    doctors = search_doctors(
        db, query=query, specialization=specialization, active_only=active_only
    )
    items = []
    for doc in doctors:
        nd = get_next_available_date(db, doc.doctor_id) if include_next_date else None
        payload = serialize_doctor(doc, next_available_date=nd)
        if nd and include_next_date:
            payload["sample_slots"] = [
                {"time": s, "label": format_time_12h(s)}
                for s in get_available_slots(db, doc.doctor_id, nd)[:4]
            ]
        else:
            payload["sample_slots"] = []
        items.append(payload)
    return {"doctors": items}


@router.get("/{doctor_id}")
def get_doctor(doctor_id: int, db: Session = Depends(get_db)):
    doctor = get_doctor_by_id(db, doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    nd = get_next_available_date(db, doctor.doctor_id)
    return serialize_doctor(doctor, next_available_date=nd)


@router.get("/{doctor_id}/slots")
def get_slots(
    doctor_id: int,
    target_date: date = Query(..., alias="date"),
    exclude_appointment_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    doctor = get_doctor_by_id(db, doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    slots = get_available_slots(
        db,
        doctor_id=doctor_id,
        target_date=target_date,
        exclude_appointment_id=exclude_appointment_id,
    )
    return {
        "doctor_id": doctor_id,
        "date": target_date.isoformat(),
        "slots": [{"time": s, "label": format_time_12h(s)} for s in slots],
    }


@router.get("/{doctor_id}/availability")
def list_availability(
    doctor_id: int,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    _verify_schedule_owner(current_user, doctor_id)
    eff_start = start_date if start_date is not None else local_now().date()
    records = get_doctor_availability_records(
        db, doctor_id, start_date=eff_start, end_date=end_date
    )
    return {"records": [serialize_availability(r) for r in records]}


@router.post("/{doctor_id}/availability", status_code=status.HTTP_201_CREATED)
def create_availability(
    doctor_id: int,
    payload: AvailabilityCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    _verify_schedule_owner(current_user, doctor_id)
    try:
        rec = add_availability_window(
            session=db,
            doctor_id=doctor_id,
            available_date=payload.available_date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            slot_duration=payload.slot_duration,
            note=payload.note,
            actor_id=current_user.user_id,
        )
    except DoctorServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_availability(rec)


@router.post("/{doctor_id}/availability/recurring", status_code=status.HTTP_201_CREATED)
def create_recurring_availability(
    doctor_id: int,
    payload: RecurringAvailabilityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    _verify_schedule_owner(current_user, doctor_id)
    try:
        created = add_recurring_availability(
            session=db,
            doctor_id=doctor_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
            weekdays=payload.weekdays,
            start_time=payload.start_time,
            end_time=payload.end_time,
            slot_duration=payload.slot_duration,
            actor_id=current_user.user_id,
        )
    except DoctorServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"created": created}


@router.post("/{doctor_id}/availability/block", status_code=status.HTTP_201_CREATED)
def block_date(
    doctor_id: int,
    payload: BlockDateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    _verify_schedule_owner(current_user, doctor_id)
    try:
        rec = block_doctor_date(
            session=db,
            doctor_id=doctor_id,
            block_date=payload.block_date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            reason=payload.reason,
            actor_id=current_user.user_id,
        )
    except DoctorServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_availability(rec)


@router.delete("/availability/{availability_id}")
def remove_availability(
    availability_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_DOCTOR, ROLE_ADMIN)),
):
    rec = db.get(DoctorAvailability, availability_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Availability record not found.")
    _verify_schedule_owner(current_user, rec.doctor_id)
    try:
        delete_availability_record(db, availability_id, actor_id=current_user.user_id)
    except DoctorServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"deleted": True, "availability_id": availability_id}
