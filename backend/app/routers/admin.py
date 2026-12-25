"""Administrator management, analytics, CSV export, and public snapshot routes."""

from __future__ import annotations

import io
from datetime import date

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.models import ROLE_ADMIN, User
from app.schemas import (
    DoctorCreateRequest,
    DoctorUpdateRequest,
    UserAccessUpdateRequest,
    serialize_audit_log,
    serialize_doctor,
    serialize_user,
)
from app.security import get_db, require_roles
from app.services.admin_service import (
    AdminServiceError,
    add_doctor,
    build_appointments_dataframe,
    get_audit_logs,
    get_hospital_metrics,
    get_report_tables,
    list_all_users,
    list_patients,
    update_doctor,
    update_user_access,
)

router = APIRouter(tags=["Admin & Reports"])


def _df_to_records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    clean = df.copy()
    for col in clean.columns:
        clean[col] = clean[col].apply(
            lambda v: v.isoformat() if isinstance(v, date) else v
        )
    return clean.to_dict(orient="records")


@router.get("/api/public/stats")
def public_stats(db: Session = Depends(get_db)):
    """Public summary metrics for the hospital landing page."""
    return get_hospital_metrics(db)


@router.get("/api/admin/metrics")
def admin_metrics(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    return get_hospital_metrics(db)


@router.post("/api/admin/doctors", status_code=status.HTTP_201_CREATED)
def create_doctor(
    payload: DoctorCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    try:
        doctor = add_doctor(
            session=db,
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            password=payload.password,
            specialization=payload.specialization,
            experience=payload.experience,
            consultation_fee=payload.consultation_fee,
            qualification=payload.qualification,
            bio=payload.bio,
            actor_id=admin.user_id,
        )
    except AdminServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_doctor(doctor)


@router.put("/api/admin/doctors/{doctor_id}")
def edit_doctor(
    doctor_id: int,
    payload: DoctorUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    try:
        doctor = update_doctor(
            session=db,
            doctor_id=doctor_id,
            full_name=payload.full_name,
            phone=payload.phone,
            specialization=payload.specialization,
            experience=payload.experience,
            consultation_fee=payload.consultation_fee,
            qualification=payload.qualification,
            bio=payload.bio,
            active_status=payload.active_status,
            actor_id=admin.user_id,
        )
    except AdminServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_doctor(doctor)


@router.get("/api/admin/patients")
def get_patients(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    return {"patients": [serialize_user(p) for p in list_patients(db)]}


@router.get("/api/admin/users")
def get_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    return {"users": [serialize_user(u) for u in list_all_users(db)]}


@router.patch("/api/admin/users/{user_id}/access")
def modify_user_access(
    user_id: int,
    payload: UserAccessUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    try:
        user = update_user_access(
            session=db,
            target_user_id=user_id,
            is_active=payload.is_active,
            new_role=payload.role,
            actor_id=admin.user_id,
        )
    except AdminServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return serialize_user(user)


@router.get("/api/admin/reports")
def get_reports(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    df = build_appointments_dataframe(db)
    if df.empty:
        return {
            "total_rows": 0,
            "min_date": None,
            "max_date": None,
            "daily": [],
            "doctor_wise": [],
            "status_dist": [],
            "monthly_trends": [],
            "cancellation_stats": [],
        }

    min_d = df["Date"].min()
    max_d = df["Date"].max()
    filtered = df.copy()
    if start_date:
        filtered = filtered[filtered["Date"] >= start_date]
    if end_date:
        filtered = filtered[filtered["Date"] <= end_date]

    tables = get_report_tables(filtered)
    return {
        "total_rows": int(len(filtered)),
        "min_date": min_d.isoformat(),
        "max_date": max_d.isoformat(),
        "daily": _df_to_records(tables["daily"]),
        "doctor_wise": _df_to_records(tables["doctor_wise"]),
        "status_dist": _df_to_records(tables["status_dist"]),
        "monthly_trends": _df_to_records(tables["monthly_trends"]),
        "cancellation_stats": _df_to_records(tables["cancellation_stats"]),
    }


@router.get("/api/admin/reports/export/{report_type}")
def export_report_csv(
    report_type: str,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    df = build_appointments_dataframe(db)
    if not df.empty:
        if start_date:
            df = df[df["Date"] >= start_date]
        if end_date:
            df = df[df["Date"] <= end_date]

    if report_type == "full":
        target = df
        filename = "hospital_appointments_full.csv"
    else:
        tables = get_report_tables(df)
        if report_type not in tables:
            raise HTTPException(status_code=400, detail=f"Unknown report type: {report_type}")
        target = tables[report_type]
        filename = f"{report_type}_report.csv"

    csv_buf = io.StringIO()
    target.to_csv(csv_buf, index=False)
    csv_buf.seek(0)
    return StreamingResponse(
        iter([csv_buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/admin/audit-logs")
def audit_logs(
    limit: int = Query(default=150, ge=1, le=500),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(ROLE_ADMIN)),
):
    logs = get_audit_logs(db, limit=limit)
    return {"logs": [serialize_audit_log(lg) for lg in logs]}
