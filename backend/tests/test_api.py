"""FastAPI endpoint integration tests covering JWT auth, RBAC, booking conflicts, and CSV exports."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.database import create_db_engine, init_db
from app.core.seed_data import (
    DEMO_ADMIN_EMAIL,
    DEMO_ADMIN_PASSWORD,
    DEMO_DOCTOR_PASSWORD,
    DEMO_PATIENT_PASSWORD,
    seed_demo_data,
)
from app.core.utils import local_now
from app.main import app
from app.security import get_db


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "api_test.db"
    eng = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(eng)
    TestingSession = sessionmaker(bind=eng, autoflush=False, autocommit=False, future=True)
    with TestingSession() as s:
        seed_demo_data(s)

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
    eng.dispose()


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _future_weekday(days_ahead: int = 8) -> str:
    d = local_now().date() + timedelta(days=days_ahead)
    if d.weekday() == 6:
        d += timedelta(days=1)
    return d.isoformat()


def test_health_and_public_stats(client: TestClient):
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    stats = client.get("/api/public/stats")
    assert stats.status_code == 200
    assert stats.json()["total_doctors"] == 5
    assert stats.json()["total_patients"] == 15


def test_jwt_register_login_and_rbac(client: TestClient):
    # Protected route without token -> 401
    assert client.get("/api/appointments/mine").status_code == 401
    assert client.get("/api/admin/metrics").status_code == 401

    # Register new patient
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "API Patient",
            "email": "api.patient@example.com",
            "phone": "+1-555-8888",
            "password": "StrongPassword1",
            "confirm_password": "StrongPassword1",
        },
    )
    assert reg.status_code == 201, reg.text
    pat_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Patient cannot access admin or doctor endpoints -> 403
    assert client.get("/api/admin/metrics", headers=pat_headers).status_code == 403
    assert client.get("/api/appointments/doctor", headers=pat_headers).status_code == 403

    # /api/auth/me returns user info
    me = client.get("/api/auth/me", headers=pat_headers)
    assert me.status_code == 200
    assert me.json()["email"] == "api.patient@example.com"


def test_booking_conflict_cancel_reschedule_and_isolation(client: TestClient):
    p1 = _login_headers(client, "aarav.patel@example.demo", DEMO_PATIENT_PASSWORD)
    p2 = _login_headers(client, "sophia.martinez@example.demo", DEMO_PATIENT_PASSWORD)
    doc_h = _login_headers(client, "ananya.sharma@carepulse.demo", DEMO_DOCTOR_PASSWORD)
    adm = _login_headers(client, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)

    docs = client.get("/api/doctors").json()["doctors"]
    doc_id = docs[0]["doctor_id"]
    target_date = _future_weekday(8)
    slots = client.get(f"/api/doctors/{doc_id}/slots", params={"date": target_date}).json()["slots"]
    assert len(slots) >= 3
    s1, s2 = slots[0]["time"], slots[1]["time"]

    # Book slot s1 as p1
    b1 = client.post(
        "/api/appointments",
        headers=p1,
        json={"doctor_id": doc_id, "appointment_date": target_date, "appointment_time": s1, "reason": "API Test"},
    )
    assert b1.status_code == 201, b1.text
    appt_id = b1.json()["appointment_id"]

    # Double-booking same slot as p2 -> 409 Conflict
    b2 = client.post(
        "/api/appointments",
        headers=p2,
        json={"doctor_id": doc_id, "appointment_date": target_date, "appointment_time": s1},
    )
    assert b2.status_code == 409

    # AT-06: p2 cannot view or cancel p1's appointment -> 403
    assert client.get(f"/api/appointments/{appt_id}", headers=p2).status_code == 403
    assert client.post(f"/api/appointments/{appt_id}/cancel", headers=p2).status_code == 403

    # Atomic reschedule s1 -> s2
    rs = client.post(
        f"/api/appointments/{appt_id}/reschedule",
        headers=p1,
        json={"new_date": target_date, "new_time": s2},
    )
    assert rs.status_code == 200
    assert rs.json()["appointment_time"] == s2

    # Admin check-in -> Doctor completes
    ci = client.patch(f"/api/appointments/{appt_id}/status", headers=adm, json={"status": "Checked In"})
    assert ci.status_code == 200
    assert ci.json()["appointment_status"] == "Checked In"

    done = client.patch(f"/api/appointments/{appt_id}/status", headers=doc_h, json={"status": "Completed"})
    assert done.status_code == 200
    assert done.json()["appointment_status"] == "Completed"


def test_availability_block_and_admin_reports_csv(client: TestClient):
    adm = _login_headers(client, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)
    docs = client.get("/api/doctors").json()["doctors"]
    doc_id = docs[0]["doctor_id"]
    block_d = _future_weekday(11)

    # Block full day
    blk = client.post(
        f"/api/doctors/{doc_id}/availability/block",
        headers=adm,
        json={"block_date": block_d, "start_time": "00:00", "end_time": "23:59", "reason": "Leave"},
    )
    assert blk.status_code == 201
    open_after = client.get(f"/api/doctors/{doc_id}/slots", params={"date": block_d}).json()["slots"]
    assert open_after == []

    # Reports JSON & CSV export
    rep = client.get("/api/admin/reports", headers=adm)
    assert rep.status_code == 200
    assert rep.json()["total_rows"] >= 20

    csv_res = client.get("/api/admin/reports/export/full", headers=adm)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Appointment ID" in csv_res.text

    # Audit logs & notifications
    logs = client.get("/api/admin/audit-logs", headers=adm)
    assert logs.status_code == 200
    assert len(logs.json()["logs"]) >= 1

    notifs = client.get("/api/notifications", headers=adm)
    assert notifs.status_code == 200
