"""Synthetic demonstration data generator (1 admin, 5 doctors, 15 patients)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import hash_password
from app.core.models import (
    AVAIL_AVAILABLE,
    AVAIL_BLOCKED,
    ROLE_ADMIN,
    ROLE_DOCTOR,
    ROLE_PATIENT,
    STATUS_BOOKED,
    STATUS_CANCELLED,
    STATUS_CHECKED_IN,
    STATUS_COMPLETED,
    STATUS_NO_SHOW,
    Appointment,
    AuditLog,
    Doctor,
    DoctorAvailability,
    Notification,
    User,
)
from app.core.utils import generate_appointment_code, local_now

# Demo credentials (documented in README for hackathon testing only)
DEMO_ADMIN_EMAIL = "admin@carepulse.demo"
DEMO_ADMIN_PASSWORD = "Admin@123"
DEMO_DOCTOR_PASSWORD = "Doctor@123"
DEMO_PATIENT_PASSWORD = "Patient@123"

SAMPLE_DOCTORS = [
    {
        "full_name": "Dr. Ananya Sharma",
        "email": "ananya.sharma@carepulse.demo",
        "phone": "+1-555-0101",
        "specialization": "Cardiology",
        "experience": 14,
        "consultation_fee": 150.0,
        "qualification": "MD, DM (Cardiology)",
        "bio": "Senior interventional cardiologist specializing in preventive heart care and diagnostics.",
    },
    {
        "full_name": "Dr. Marcus Vance",
        "email": "marcus.vance@carepulse.demo",
        "phone": "+1-555-0102",
        "specialization": "Neurology",
        "experience": 11,
        "consultation_fee": 165.0,
        "qualification": "MD, Neurology",
        "bio": "Expert in migraine management, neuro-rehabilitation, and sleep disorder consultations.",
    },
    {
        "full_name": "Dr. Priya Nair",
        "email": "priya.nair@carepulse.demo",
        "phone": "+1-555-0103",
        "specialization": "Pediatrics",
        "experience": 9,
        "consultation_fee": 95.0,
        "qualification": "MD, Pediatrics",
        "bio": "Compassionate pediatrician focused on child wellness, immunizations, and growth tracking.",
    },
    {
        "full_name": "Dr. Daniel Brooks",
        "email": "daniel.brooks@carepulse.demo",
        "phone": "+1-555-0104",
        "specialization": "Orthopedics",
        "experience": 16,
        "consultation_fee": 140.0,
        "qualification": "MS (Orthopedics), FAAOS",
        "bio": "Sports injury specialist experienced in joint preservation and minimally invasive care.",
    },
    {
        "full_name": "Dr. Elena Rostova",
        "email": "elena.rostova@carepulse.demo",
        "phone": "+1-555-0105",
        "specialization": "Dermatology",
        "experience": 8,
        "consultation_fee": 110.0,
        "qualification": "MD, Dermatology",
        "bio": "Board-certified dermatologist treating skin allergies, eczema, and clinical dermatology.",
    },
]

SAMPLE_PATIENTS = [
    ("Aarav Patel", "aarav.patel@example.demo", "+1-555-0201"),
    ("Sophia Martinez", "sophia.martinez@example.demo", "+1-555-0202"),
    ("Liam Chen", "liam.chen@example.demo", "+1-555-0203"),
    ("Maya Krishnan", "maya.krishnan@example.demo", "+1-555-0204"),
    ("Noah Williams", "noah.williams@example.demo", "+1-555-0205"),
    ("Olivia Brown", "olivia.brown@example.demo", "+1-555-0206"),
    ("Ethan Reddy", "ethan.reddy@example.demo", "+1-555-0207"),
    ("Isabella Garcia", "isabella.garcia@example.demo", "+1-555-0208"),
    ("Lucas Johnson", "lucas.johnson@example.demo", "+1-555-0209"),
    ("Amelia Davis", "amelia.davis@example.demo", "+1-555-0210"),
    ("Rohan Mehta", "rohan.mehta@example.demo", "+1-555-0211"),
    ("Chloe Wilson", "chloe.wilson@example.demo", "+1-555-0212"),
    ("Arjun Verma", "arjun.verma@example.demo", "+1-555-0213"),
    ("Mia Anderson", "mia.anderson@example.demo", "+1-555-0214"),
    ("Benjamin Taylor", "benjamin.taylor@example.demo", "+1-555-0215"),
]


def seed_demo_data(session: Session) -> bool:
    """Populate database with synthetic demo data if empty. Returns True if seeded."""
    user_count = session.scalar(select(func.count(User.user_id))) or 0
    if user_count > 0:
        return False

    today = local_now().date()

    # 1. Administrator
    admin = User(
        full_name="Vardhan Admin",
        email=DEMO_ADMIN_EMAIL,
        phone="+1-555-0100",
        password_hash=hash_password(DEMO_ADMIN_PASSWORD),
        role=ROLE_ADMIN,
        is_active=True,
    )
    session.add(admin)
    session.flush()

    # 2. Five Doctors with different specializations
    doc_hash = hash_password(DEMO_DOCTOR_PASSWORD)
    doctors: list[Doctor] = []
    for doc_info in SAMPLE_DOCTORS:
        u = User(
            full_name=doc_info["full_name"],
            email=doc_info["email"],
            phone=doc_info["phone"],
            password_hash=doc_hash,
            role=ROLE_DOCTOR,
            is_active=True,
        )
        session.add(u)
        session.flush()
        d = Doctor(
            user_id=u.user_id,
            specialization=doc_info["specialization"],
            experience=doc_info["experience"],
            consultation_fee=doc_info["consultation_fee"],
            qualification=doc_info["qualification"],
            bio=doc_info["bio"],
            active_status=True,
        )
        session.add(d)
        session.flush()
        doctors.append(d)

    # 3. Fifteen Sample Patients
    patient_hash = hash_password(DEMO_PATIENT_PASSWORD)
    patients: list[User] = []
    for name, email, phone in SAMPLE_PATIENTS:
        p = User(
            full_name=name,
            email=email,
            phone=phone,
            password_hash=patient_hash,
            role=ROLE_PATIENT,
            is_active=True,
        )
        session.add(p)
        patients.append(p)
    session.flush()

    # 4. Doctor Availability Schedules (past 30 days for context + next 14 days bookable)
    for idx, doc in enumerate(doctors):
        morning_start = "09:00" if idx % 2 == 0 else "09:30"
        morning_end = "12:30" if idx % 2 == 0 else "13:00"
        afternoon_start = "14:00"
        afternoon_end = "17:00" if idx != 2 else "17:30"

        for day_offset in range(-3, 15):
            d = today + timedelta(days=day_offset)
            # Doctors work Mon-Sat for convenient demo booking on any day
            if d.weekday() == 6 and day_offset != 0:
                continue
            session.add(
                DoctorAvailability(
                    doctor_id=doc.doctor_id,
                    available_date=d,
                    start_time=morning_start,
                    end_time=morning_end,
                    slot_duration=30,
                    availability_status=AVAIL_AVAILABLE,
                    note="Morning OPD",
                )
            )
            session.add(
                DoctorAvailability(
                    doctor_id=doc.doctor_id,
                    available_date=d,
                    start_time=afternoon_start,
                    end_time=afternoon_end,
                    slot_duration=30,
                    availability_status=AVAIL_AVAILABLE,
                    note="Afternoon OPD",
                )
            )

        # Sample blocked leave window for Dr. Marcus Vance 5 days from today
        if idx == 1:
            session.add(
                DoctorAvailability(
                    doctor_id=doc.doctor_id,
                    available_date=today + timedelta(days=5),
                    start_time="00:00",
                    end_time="23:59",
                    slot_duration=30,
                    availability_status=AVAIL_BLOCKED,
                    note="Medical Conference Leave",
                )
            )

    # 5. Sample Appointments & History across months (rich analytics charts!)
    sample_plan = [
        # Historical - 2 months ago
        (-62, 0, 0, "09:00", STATUS_COMPLETED, "Annual heart checkup"),
        (-58, 1, 2, "10:00", STATUS_COMPLETED, "Frequent headaches"),
        (-54, 2, 3, "14:00", STATUS_COMPLETED, "Pediatric vaccination"),
        (-49, 3, 5, "09:30", STATUS_CANCELLED, "Knee pain consultation"),
        (-45, 4, 7, "14:30", STATUS_COMPLETED, "Skin rash follow-up"),
        # Historical - last month
        (-34, 0, 1, "10:00", STATUS_COMPLETED, "ECG review"),
        (-30, 1, 4, "11:00", STATUS_COMPLETED, "Sleep assessment"),
        (-26, 2, 6, "15:00", STATUS_COMPLETED, "Child wellness exam"),
        (-22, 3, 8, "14:00", STATUS_NO_SHOW, "Shoulder mobility check"),
        (-18, 4, 9, "10:00", STATUS_COMPLETED, "Eczema treatment"),
        (-15, 0, 10, "14:30", STATUS_CANCELLED, "Blood pressure check"),
        (-12, 1, 11, "15:30", STATUS_COMPLETED, "Migraine therapy"),
        (-9, 2, 12, "09:00", STATUS_COMPLETED, "Seasonal flu symptoms"),
        (-6, 3, 13, "10:30", STATUS_COMPLETED, "Ankle sprain follow-up"),
        (-3, 4, 14, "14:00", STATUS_COMPLETED, "Allergy patch test"),
        (-2, 0, 3, "11:00", STATUS_COMPLETED, "Lipid panel review"),
        (-1, 2, 0, "14:30", STATUS_CANCELLED, "Pediatric follow-up"),
        # Today's appointments (active clinic queue)
        (0, 0, 0, "10:00", STATUS_CHECKED_IN, "Chest discomfort evaluation"),
        (0, 0, 4, "15:00", STATUS_BOOKED, "Cardiac risk screening"),
        (0, 1, 5, "10:30", STATUS_CHECKED_IN, "Vertigo follow-up"),
        (0, 2, 6, "11:00", STATUS_COMPLETED, "Routine growth check"),
        (0, 3, 7, "14:30", STATUS_BOOKED, "Back pain physiotherapy review"),
        (0, 4, 8, "16:00", STATUS_BOOKED, "Dermatitis consultation"),
        # Upcoming appointments
        (1, 0, 2, "09:30", STATUS_BOOKED, "Post-medication check"),
        (1, 2, 9, "14:00", STATUS_BOOKED, "Immunization booster"),
        (2, 1, 10, "10:00", STATUS_BOOKED, "Neurology second opinion"),
        (2, 3, 11, "15:00", STATUS_BOOKED, "Sports knee clearance"),
        (3, 4, 1, "10:30", STATUS_BOOKED, "Acne management plan"),
        (4, 0, 12, "14:00", STATUS_BOOKED, "Hypertension consultation"),
        (6, 2, 13, "09:30", STATUS_BOOKED, "Child allergy review"),
    ]

    for day_offset, doc_idx, pat_idx, slot_time, status, reason in sample_plan:
        appt_date = today + timedelta(days=day_offset)
        doc = doctors[doc_idx]
        pat = patients[pat_idx]
        code = generate_appointment_code(appt_date)
        appt = Appointment(
            appointment_code=code,
            patient_id=pat.user_id,
            doctor_id=doc.doctor_id,
            appointment_date=appt_date,
            appointment_time=slot_time,
            reason=reason,
            appointment_status=status,
        )
        session.add(appt)
        session.flush()

        session.add(
            AuditLog(
                actor_id=pat.user_id if status == STATUS_BOOKED else admin.user_id,
                appointment_id=appt.appointment_id,
                action=f"Seeded {code} ({status}) with {doc.user.full_name} on {appt_date} at {slot_time}",
            )
        )

        if day_offset >= 0 and status in {STATUS_BOOKED, STATUS_CHECKED_IN}:
            session.add(
                Notification(
                    user_id=pat.user_id,
                    appointment_id=appt.appointment_id,
                    notification_type="booking_confirmation",
                    subject=f"Booking Confirmed - {code}",
                    message=(
                        f"Hello {pat.full_name}, your appointment {code} with "
                        f"{doc.user.full_name} ({doc.specialization}) is confirmed for "
                        f"{appt_date.strftime('%b %d, %Y')} at {slot_time}."
                    ),
                    notification_status="Sent (Demo)",
                    is_read=False,
                )
            )

    session.commit()
    return True
