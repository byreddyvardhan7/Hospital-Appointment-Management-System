"""FastAPI main entry point for CarePulse Hospital Appointment Management System."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Config
from app.core.database import get_session, init_db
from app.core.seed_data import seed_demo_data
from app.routers import admin, appointments, auth, doctors, notifications, patient


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists and seed ONLY when database is empty (preserves existing data!)
    init_db()
    if Config.AUTO_SEED_DEMO_DATA:
        with get_session() as session:
            seed_demo_data(session)
    yield


app = FastAPI(
    title=Config.APP_NAME,
    version="2.0.0",
    description="REST API for CarePulse Hospital Appointment Management System (FastAPI + SQLite + JWT)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(appointments.router)
app.include_router(patient.router)
app.include_router(notifications.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": Config.HOSPITAL_NAME,
        "version": "2.0.0",
        "notification_mode": "SMTP" if Config.smtp_is_configured() else "demo",
    }
