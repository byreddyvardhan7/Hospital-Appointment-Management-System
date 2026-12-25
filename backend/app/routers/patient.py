"""Patient dashboard metrics and profile update endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.models import ROLE_PATIENT, User
from app.schemas import ProfileUpdateRequest, serialize_user
from app.security import get_current_user, get_db, require_roles
from app.services.patient_service import (
    PatientServiceError,
    get_patient_metrics,
    update_patient_profile,
)

router = APIRouter(prefix="/api/patient", tags=["Patient"])


@router.get("/metrics")
def patient_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_PATIENT)),
):
    return get_patient_metrics(db, current_user.user_id)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        user = update_patient_profile(
            session=db,
            user_id=current_user.user_id,
            full_name=payload.full_name,
            phone=payload.phone,
            new_password=payload.new_password,
            current_password=payload.current_password,
        )
    except PatientServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_user(user)
