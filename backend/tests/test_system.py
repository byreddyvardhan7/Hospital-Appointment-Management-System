"""Comprehensive automated tests for the Hospital Appointment Management System.

Covers all prompt requirements and BRD acceptance scenarios (AT-01 to AT-07):
1. Patient registration & validation & duplicate prevention
2. Login authentication & bcrypt password hashing
3. Role-based access & unauthorized appointment protection (AT-06)
4. Doctor search by name and specialization
5. Appointment booking & confirmation notification (AT-01)
6. Double-booking prevention (sequential + concurrent threads) (AT-02)
7. Past-date booking prevention
8. Appointment cancellation & slot release (AT-03)
9. Atomic appointment rescheduling (AT-04)
10. Doctor availability & blocked date enforcement (AT-07)
11. Status updates including reception Check In (AT-05)
12. Administrator operations, analytics reports, and user access control
13. Reminder notification dispatch and audit logging
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.auth import (
    AuthError,
    authenticate_user,
    hash_password,
    register_patient,
    require_role,
    verify_password,
)
from app.core.database import create_db_engine, init_db
from app.core.models import (
    ROLE_ADMIN,
    ROLE_DOCTOR,
    ROLE_PATIENT,
    STATUS_BOOKED,
    STATUS_CANCELLED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    AuditLog,
    Notification,
)
from app.core.seed_data import (
    DEMO_ADMIN_EMAIL,
    DEMO_ADMIN_PASSWORD,
    DEMO_DOCTOR_PASSWORD,
    DEMO_PATIENT_PASSWORD,
    seed_demo_data,
)
from app.services.admin_service import (
    AdminServiceError,
    add_doctor,
    build_appointments_dataframe,
    get_hospital_metrics,
    get_report_tables,
    list_patients,
    update_doctor,
    update_user_access,
)
from app.services.appointment_service import (
    AppointmentError,
    AuthorizationError,
    SlotUnavailableError,
    book_appointment,
    cancel_appointment,
    get_appointment_by_id,
    reschedule_appointment,
    send_upcoming_reminders,
    update_appointment_status,
)
from app.services.doctor_service import (
    add_availability_window,
    block_doctor_date,
    get_available_slots,
    search_doctors,
)
from app.services.patient_service import update_patient_profile
from app.core.utils import local_now


@pytest.fixture()
def db_env(tmp_path: Path):
    """Create an isolated temporary SQLite database seeded with demo data."""
    db_file = tmp_path / "test_hospital.db"
    eng = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(eng)
    SessionFactory = sessionmaker(bind=eng, autoflush=False, autocommit=False, future=True)
    with SessionFactory() as session:
        seed_demo_data(session)
    yield SessionFactory
    eng.dispose()


def _future_weekday_date(days_ahead: int = 8):
    d = local_now().date() + timedelta(days=days_ahead)
    if d.weekday() == 6:  # Sunday skipped in demo seed
        d += timedelta(days=1)
    return d


def test_patient_registration_and_duplicate_prevention(db_env):
    Session = db_env
    with Session() as session:
        user = register_patient(
            session,
            full_name="Jordan Test",
            email="Jordan.Test@Example.com",
            phone="+1-555-9999",
            password="StrongPassword1",
            confirm_password="StrongPassword1",
        )
        assert user.user_id is not None
        assert user.email == "jordan.test@example.com"
        assert user.role == ROLE_PATIENT
        assert user.password_hash != "StrongPassword1"
        assert verify_password("StrongPassword1", user.password_hash)

        # Duplicate email rejected
        with pytest.raises(AuthError, match="already registered"):
            register_patient(
                session,
                full_name="Jordan Duplicate",
                email="jordan.test@example.com",
                phone="+1-555-8888",
                password="StrongPassword1",
                confirm_password="StrongPassword1",
            )

        # Mismatched passwords rejected
        with pytest.raises(AuthError, match="do not match"):
            register_patient(
                session,
                full_name="Bad Pass",
                email="bad.pass@example.com",
                phone="+1-555-7777",
                password="StrongPassword1",
                confirm_password="WrongPassword1",
            )

        # Weak password rejected
        with pytest.raises(AuthError):
            register_patient(
                session,
                full_name="Weak Pass",
                email="weak.pass@example.com",
                phone="+1-555-6666",
                password="short",
                confirm_password="short",
            )


def test_login_authentication_and_password_hashing(db_env):
    Session = db_env
    hashed = hash_password("Secret123")
    assert hashed != "Secret123"
    assert verify_password("Secret123", hashed)
    assert not verify_password("Wrong123", hashed)

    with Session() as session:
        admin = authenticate_user(session, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)
        assert admin.role == ROLE_ADMIN

        doctor = authenticate_user(session, "ananya.sharma@carepulse.demo", DEMO_DOCTOR_PASSWORD)
        assert doctor.role == ROLE_DOCTOR

        patient = authenticate_user(session, "aarav.patel@example.demo", DEMO_PATIENT_PASSWORD)
        assert patient.role == ROLE_PATIENT

        with pytest.raises(AuthError, match="Invalid email or password"):
            authenticate_user(session, DEMO_ADMIN_EMAIL, "WrongPassword")


def test_role_based_access_and_at06_patient_isolation(db_env):
    Session = db_env
    with Session() as session:
        patients = list_patients(session)
        p1, p2 = patients[0], patients[1]
        doctor = search_doctors(session)[0]
        target_date = _future_weekday_date(7)
        slots = get_available_slots(session, doctor.doctor_id, target_date)
        assert slots

        appt = book_appointment(session, p1.user_id, doctor.doctor_id, target_date, slots[0])

        # AT-06: p2 cannot view, cancel, or reschedule p1's appointment
        with pytest.raises(AuthorizationError):
            get_appointment_by_id(session, appt.appointment_id, p2)
        with pytest.raises(AuthorizationError):
            cancel_appointment(session, appt.appointment_id, p2)
        with pytest.raises(AuthorizationError):
            reschedule_appointment(session, appt.appointment_id, target_date, slots[1], p2)

        # Role helper check
        require_role(p1, (ROLE_PATIENT,))
        with pytest.raises(AuthError):
            require_role(p1, (ROLE_ADMIN,))


def test_doctor_search(db_env):
    Session = db_env
    with Session() as session:
        all_docs = search_doctors(session)
        assert len(all_docs) == 5

        cardio = search_doctors(session, specialization="Cardiology")
        assert len(cardio) == 1
        assert "Ananya" in cardio[0].user.full_name

        by_name = search_doctors(session, query="Vance")
        assert len(by_name) == 1
        assert by_name[0].specialization == "Neurology"

        empty = search_doctors(session, query="NonExistentXYZ")
        assert empty == []


def test_appointment_booking_and_confirmation_at01(db_env):
    Session = db_env
    with Session() as session:
        patient = list_patients(session)[0]
        doctor = search_doctors(session)[0]
        target_date = _future_weekday_date(7)
        slots = get_available_slots(session, doctor.doctor_id, target_date)
        assert len(slots) >= 2

        appt = book_appointment(
            session, patient.user_id, doctor.doctor_id, target_date, slots[0], reason="Checkup"
        )
        assert appt.appointment_code.startswith("APT-")
        assert appt.appointment_status == STATUS_BOOKED

        # Confirmation notification saved
        notif = session.scalar(
            select(Notification).where(Notification.appointment_id == appt.appointment_id)
        )
        assert notif is not None
        assert "confirmed" in notif.message.lower()

        # Audit log saved
        log = session.scalar(
            select(AuditLog).where(AuditLog.appointment_id == appt.appointment_id)
        )
        assert log is not None


def test_double_booking_prevention_sequential_and_concurrent_at02(db_env):
    Session = db_env
    with Session() as session:
        patients = list_patients(session)
        p1_id, p2_id = patients[0].user_id, patients[1].user_id
        doc_id = search_doctors(session)[0].doctor_id
        target_date = _future_weekday_date(8)
        slot = get_available_slots(session, doc_id, target_date)[0]

        # Sequential double-booking rejected
        book_appointment(session, p1_id, doc_id, target_date, slot)
        with pytest.raises(SlotUnavailableError):
            book_appointment(session, p2_id, doc_id, target_date, slot)

    # Concurrent threads trying to reserve the exact same slot
    target_date_2 = _future_weekday_date(9)
    with Session() as session:
        slot_2 = get_available_slots(session, doc_id, target_date_2)[0]

    def attempt(pat_id: int) -> str:
        with Session() as s:
            try:
                book_appointment(s, pat_id, doc_id, target_date_2, slot_2)
                return "success"
            except SlotUnavailableError:
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [p1_id, p2_id]))

    assert results.count("success") == 1
    assert results.count("conflict") == 1


def test_past_appointment_rejected(db_env):
    Session = db_env
    with Session() as session:
        patient = list_patients(session)[0]
        doctor = search_doctors(session)[0]
        yesterday = local_now().date() - timedelta(days=1)

        with pytest.raises(AppointmentError, match="past"):
            book_appointment(session, patient.user_id, doctor.doctor_id, yesterday, "10:00")


def test_cancel_appointment_releases_slot_at03(db_env):
    Session = db_env
    with Session() as session:
        patients = list_patients(session)
        p1, p2 = patients[0], patients[1]
        doctor = search_doctors(session)[0]
        target_date = _future_weekday_date(10)
        slot = get_available_slots(session, doctor.doctor_id, target_date)[0]

        appt = book_appointment(session, p1.user_id, doctor.doctor_id, target_date, slot)
        assert slot not in get_available_slots(session, doctor.doctor_id, target_date)

        cancelled = cancel_appointment(session, appt.appointment_id, p1)
        assert cancelled.appointment_status == STATUS_CANCELLED
        assert slot in get_available_slots(session, doctor.doctor_id, target_date)

        # Another patient can now book the released slot
        rebooked = book_appointment(session, p2.user_id, doctor.doctor_id, target_date, slot)
        assert rebooked.appointment_status == STATUS_BOOKED


def test_reschedule_appointment_atomic_at04(db_env):
    Session = db_env
    with Session() as session:
        patients = list_patients(session)
        p1, p2 = patients[0], patients[1]
        doctor = search_doctors(session)[0]
        target_date = _future_weekday_date(11)
        slots = get_available_slots(session, doctor.doctor_id, target_date)
        slot_a, slot_b, slot_c = slots[0], slots[1], slots[2]

        appt1 = book_appointment(session, p1.user_id, doctor.doctor_id, target_date, slot_a)
        book_appointment(session, p2.user_id, doctor.doctor_id, target_date, slot_c)

        # Attempting to reschedule into occupied slot_c fails and preserves slot_a
        with pytest.raises(SlotUnavailableError):
            reschedule_appointment(session, appt1.appointment_id, target_date, slot_c, p1)
        session.refresh(appt1)
        assert appt1.appointment_time == slot_a

        # Rescheduling into open slot_b releases slot_a and claims slot_b
        moved = reschedule_appointment(session, appt1.appointment_id, target_date, slot_b, p1)
        assert moved.appointment_time == slot_b
        open_now = get_available_slots(session, doctor.doctor_id, target_date)
        assert slot_a in open_now
        assert slot_b not in open_now


def test_doctor_availability_and_blocked_date_at07(db_env):
    Session = db_env
    with Session() as session:
        admin = authenticate_user(session, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)
        doctor = search_doctors(session)[0]
        patient = list_patients(session)[0]
        leave_date = _future_weekday_date(12)

        assert len(get_available_slots(session, doctor.doctor_id, leave_date)) > 0

        # Block entire leave date
        block_doctor_date(
            session,
            doctor.doctor_id,
            leave_date,
            "00:00",
            "23:59",
            "Annual leave",
            actor_id=admin.user_id,
        )
        assert get_available_slots(session, doctor.doctor_id, leave_date) == []

        with pytest.raises(SlotUnavailableError):
            book_appointment(session, patient.user_id, doctor.doctor_id, leave_date, "09:00")

        # Custom availability window on a farther future date
        far_date = local_now().date() + timedelta(days=35)
        add_availability_window(
            session, doctor.doctor_id, far_date, "10:00", "11:00", 30, "Special clinic", admin.user_id
        )
        assert get_available_slots(session, doctor.doctor_id, far_date) == ["10:00", "10:30"]


def test_status_updates_checkin_at05_and_reminders(db_env):
    Session = db_env
    with Session() as session:
        admin = authenticate_user(session, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)
        patient = list_patients(session)[0]
        doctor = search_doctors(session)[0]
        target_date = _future_weekday_date(1)
        slots = get_available_slots(session, doctor.doctor_id, target_date)
        appt = book_appointment(session, patient.user_id, doctor.doctor_id, target_date, slots[0])

        # Patient cannot update visit status
        with pytest.raises(AuthorizationError):
            update_appointment_status(session, appt.appointment_id, STATUS_CHECKED_IN, patient)

        # AT-05: Admin/receptionist checks patient in
        checked = update_appointment_status(session, appt.appointment_id, STATUS_CHECKED_IN, admin)
        assert checked.appointment_status == STATUS_CHECKED_IN

        # Assigned doctor marks completed
        done = update_appointment_status(session, appt.appointment_id, STATUS_COMPLETED, doctor.user)
        assert done.appointment_status == STATUS_COMPLETED

        # Reminders dispatch for upcoming booked visits
        sent = send_upcoming_reminders(session, days_ahead=5, actor_id=admin.user_id)
        assert sent >= 1


def test_admin_operations_reports_and_user_access(db_env):
    Session = db_env
    with Session() as session:
        admin = authenticate_user(session, DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)

        # Add doctor
        new_doc = add_doctor(
            session,
            full_name="Dr. Hannah Kim",
            email="hannah.kim@carepulse.demo",
            phone="+1-555-0301",
            password="DoctorPassword1",
            specialization="ENT",
            experience=10,
            consultation_fee=130.0,
            qualification="MD, ENT",
            bio="Ear, nose, and throat specialist.",
            actor_id=admin.user_id,
        )
        assert new_doc.doctor_id is not None

        # Update doctor
        updated_doc = update_doctor(
            session,
            doctor_id=new_doc.doctor_id,
            full_name="Dr. Hannah Kim",
            phone="+1-555-0302",
            specialization="ENT",
            experience=11,
            consultation_fee=135.0,
            qualification="MD, ENT",
            bio="Updated bio.",
            active_status=True,
            actor_id=admin.user_id,
        )
        assert updated_doc.experience == 11
        assert updated_doc.consultation_fee == 135.0

        # Cannot deactivate own admin account
        with pytest.raises(AdminServiceError):
            update_user_access(session, admin.user_id, is_active=False, actor_id=admin.user_id)

        # Metrics and reports
        metrics = get_hospital_metrics(session)
        assert metrics["total_doctors"] == 6
        assert metrics["total_patients"] == 15
        assert metrics["total_appointments"] >= 20

        df = build_appointments_dataframe(session)
        assert not df.empty
        tables = get_report_tables(df)
        assert set(tables.keys()) == {
            "daily",
            "doctor_wise",
            "status_dist",
            "monthly_trends",
            "cancellation_stats",
        }
        assert not tables["status_dist"].empty
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        assert b"Appointment ID" in csv_bytes

        # Patient profile update
        patient = list_patients(session)[0]
        prof = update_patient_profile(session, patient.user_id, "Aarav P. Updated", "+1-555-9000")
        assert prof.full_name == "Aarav P. Updated"
