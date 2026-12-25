"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "hospital_appointments.db"

load_dotenv(BACKEND_DIR / ".env")


class Config:
    APP_NAME: str = os.getenv(
        "APP_NAME", "CarePulse Hospital Appointment Management System"
    )
    HOSPITAL_NAME: str = os.getenv("HOSPITAL_NAME", "CarePulse Medical Center")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
    )

    # JWT Authentication
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", "carepulse-dev-secret-change-in-production-9f8e7d6c5b4a"
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "480")
    )

    # CORS Origins (comma-separated)
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]

    # Booking Policy Settings
    CANCELLATION_CUTOFF_MINUTES: int = int(os.getenv("CANCELLATION_CUTOFF_MINUTES", "0"))
    RESCHEDULE_CUTOFF_MINUTES: int = int(os.getenv("RESCHEDULE_CUTOFF_MINUTES", "0"))
    DEFAULT_SLOT_DURATION: int = int(os.getenv("DEFAULT_SLOT_DURATION", "30"))

    # Notification settings
    DEMO_NOTIFICATION_MODE: bool = (
        os.getenv("DEMO_NOTIFICATION_MODE", "true").strip().lower()
        in {"1", "true", "yes", "on"}
    )
    SMTP_HOST: str = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587") or "587")
    SMTP_USER: str = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM_EMAIL: str = os.getenv(
        "SMTP_FROM_EMAIL", "noreply@carepulsehospital.example"
    ).strip()
    SMTP_USE_TLS: bool = (
        os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}
    )

    AUTO_SEED_DEMO_DATA: bool = (
        os.getenv("AUTO_SEED_DEMO_DATA", "true").strip().lower()
        in {"1", "true", "yes", "on"}
    )

    @classmethod
    def smtp_is_configured(cls) -> bool:
        return bool(
            not cls.DEMO_NOTIFICATION_MODE
            and cls.SMTP_HOST
            and cls.SMTP_USER
            and cls.SMTP_PASSWORD
        )
