# CarePulse Hospital Appointment Management System

<p align="center">
  <img src="./frontend/public/mouritech-logo.png" alt="Mouritech" width="240" />
</p>

CarePulse is a full-stack hospital appointment platform with a React frontend, FastAPI REST API, JWT authentication, and SQLite database. It supports patient booking, doctor scheduling, administrative operations, notifications, reports, and conflict-free appointment management.

## Features

- JWT login and role-based access for patients, doctors, and administrators
- Doctor directory, specialties, availability, and appointment slots
- Conflict-free booking with transactional database checks
- Appointment cancellation, rescheduling, and status updates
- Doctor recurring schedules, leave blocks, and partial availability
- Patient profiles and appointment history
- Admin metrics, reports, CSV exports, user access control, and audit logs
- In-app demo notifications and optional SMTP email delivery
- Responsive React interface with Tailwind CSS and Recharts

## Technology Stack

| Area | Technology |
| --- | --- |
| Frontend | React 18, Vite 5, React Router 6, Tailwind CSS 3 |
| API data | Axios, Recharts |
| Backend | Python 3.11+, FastAPI, Uvicorn |
| Authentication | JWT bearer tokens, bcrypt password hashing |
| Validation | Pydantic v2 |
| Database | SQLite, SQLAlchemy 2.0 |
| Testing | pytest, FastAPI TestClient |

## Project Structure

```text
Hospital Appointment Management System/
├── backend/
│   ├── app/
│   │   ├── core/          # Database, models, authentication, seed data, configuration
│   │   ├── routers/       # Auth, doctors, appointments, patients, admin, notifications
│   │   ├── services/      # Business logic
│   │   ├── main.py        # FastAPI application entry point
│   │   ├── schemas.py     # API request and response models
│   │   └── security.py    # JWT and role-based authorization
│   ├── tests/             # Core and API test suites
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/           # Axios API client
│   │   ├── components/    # Shared UI components
│   │   ├── context/       # Authentication state
│   │   └── pages/         # Application screens
│   ├── package.json
│   └── vite.config.js
├── database/
│   └── hospital_appointments.db
└── README.md
```

## Prerequisites

- Windows PowerShell
- Python 3.11 or later
- Node.js and npm
- SQLite database tools are optional

## Installation

Run all commands from the project root.

### 1. Create the Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

If `python` is unavailable, use `py -m venv .venv`.

### 2. Install frontend dependencies

```powershell
npm --prefix frontend install
```

### 3. Configure environment variables

Copy the sample files:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

For local development, the frontend proxy can remain unchanged. Set `JWT_SECRET_KEY` to a strong random value before deployment. Do not commit `backend/.env` or real SMTP credentials.

## Running the Application

Start the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Start the frontend in a separate terminal:

```powershell
npm --prefix frontend run dev
```

Open:

- Application: http://localhost:5173
- Backend API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/api/health

The Vite server proxies `/api/*` requests to the FastAPI server on port `8000`.

## Demo Accounts

These accounts are for local demonstration only.

| Role | Email | Password |
| --- | --- | --- |
| Hospital administrator | `admin@carepulse.demo` | `Admin@123` |
| Cardiologist | `ananya.sharma@carepulse.demo` | `Doctor@123` |
| Neurologist | `marcus.vance@carepulse.demo` | `Doctor@123` |
| Pediatrician | `priya.nair@carepulse.demo` | `Doctor@123` |
| Orthopedist | `daniel.brooks@carepulse.demo` | `Doctor@123` |
| Dermatologist | `elena.rostova@carepulse.demo` | `Doctor@123` |
| Patient | `aarav.patel@example.demo` | `Patient@123` |

## Main Application Areas

### Public and patient areas

- Home page and specialist overview
- Account registration and login
- Doctor directory and specialty search
- Available slot selection and appointment booking
- Personal dashboard and appointment history
- Profile maintenance
- In-app notifications

### Doctor areas

- Doctor dashboard and appointments
- Single-day, recurring, and blocked availability
- Calendar and status workflow
- Checked-in, completed, cancelled, and no-show appointments

### Administrator areas

- Hospital metrics and operational reports
- Doctor and patient management
- User access control
- CSV report exports
- Audit logs

## API Overview

Authentication:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Register a patient |
| `POST` | `/api/auth/login` | Obtain a JWT bearer token |
| `GET` | `/api/auth/me` | Retrieve the authenticated user |

Doctors and availability:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/doctors/specializations` | List specialties |
| `GET` | `/api/doctors` | List doctors |
| `GET` | `/api/doctors/{doctor_id}` | Retrieve doctor details |
| `GET` | `/api/doctors/{doctor_id}/slots` | Retrieve available slots |
| `GET` | `/api/doctors/{doctor_id}/availability` | Retrieve availability |
| `POST` | `/api/doctors/{doctor_id}/availability` | Create availability |
| `POST` | `/api/doctors/{doctor_id}/availability/recurring` | Create recurring availability |
| `POST` | `/api/doctors/{doctor_id}/availability/block` | Block availability |
| `DELETE` | `/api/doctors/availability/{availability_id}` | Remove availability |

Appointments:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/appointments` | Create a booking |
| `GET` | `/api/appointments/mine` | List the current patient's appointments |
| `GET` | `/api/appointments/doctor` | List doctor appointments |
| `GET` | `/api/appointments/{appointment_id}` | Retrieve an appointment |
| `POST` | `/api/appointments/{appointment_id}/cancel` | Cancel an appointment |
| `POST` | `/api/appointments/{appointment_id}/reschedule` | Reschedule an appointment |
| `PATCH` | `/api/appointments/{appointment_id}/status` | Update appointment status |
| `POST` | `/api/appointments/reminders` | Trigger appointment reminders |

Patients, notifications, and administration:

- `/api/patient/metrics` - patient dashboard metrics
- `/api/patient/profile` - update patient profile
- `/api/notifications` - retrieve notifications
- `/api/notifications/read-all` - mark notifications as read
- `/api/public/stats` - public summary statistics
- `/api/admin/metrics` - administrative metrics
- `/api/admin/reports` - report data
- `/api/admin/reports/export/{report_type}` - CSV export
- `/api/admin/audit-logs` - audit history

Use the Swagger interface for complete request schemas and response models.

## Authorization

Every protected API request requires:

```text
Authorization: Bearer <access-token>
```

The frontend stores the JWT in browser storage and automatically adds the bearer header through its Axios interceptor. Administrative and doctor endpoints enforce their required roles in the backend.

## Database and Booking Safety

The application uses `database/hospital_appointments.db` by default. The database model includes a partial unique index that prevents multiple active appointments for the same doctor and slot.

Booking and rescheduling use transactional checks. A conflicting booking returns an HTTP `409 Conflict` instead of silently overwriting or creating a duplicate.

Cancellation immediately releases the slot. Rescheduling is performed atomically so the old slot is released and the new slot is reserved in one operation.

## Environment Configuration

The backend supports the settings in `backend/.env.example`, including:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`
- `CORS_ORIGINS`
- `CANCELLATION_CUTOFF_MINUTES`
- `RESCHEDULE_CUTOFF_MINUTES`
- `DEFAULT_SLOT_DURATION`
- `DEMO_NOTIFICATION_MODE`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`
- `SMTP_USE_TLS`
- `AUTO_SEED_DEMO_DATA`

The frontend supports `VITE_API_BASE_URL`. When empty, it uses the Vite proxy for local development.

## Notifications

By default, notifications are stored in demo in-app mode. When SMTP settings are configured, the backend can send email notifications for supported booking events.

No real email credentials should be stored in the repository or committed to source control.

## Testing

Run the backend test suite:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest -v
Set-Location ..
```

The suite covers core business logic, concurrency and booking rules, JWT authentication, role-based access, API integrations, and CSV exports.

## Production Build

Create the frontend production build:

```powershell
npm --prefix frontend run build
```

The generated static application is written to `frontend/dist`.

Before production deployment:

1. Replace all demo credentials and default passwords.
2. Replace `JWT_SECRET_KEY` with a strong random secret.
3. Restrict `CORS_ORIGINS` to trusted frontend domains.
4. Use HTTPS and secure secret storage.
5. Use a production database and managed backup strategy.
6. Configure monitored SMTP credentials if email is required.

## Troubleshooting

### Backend will not start

- Confirm the virtual environment exists.
- Reinstall dependencies with `.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt`.
- Confirm port `8000` is not already in use.

### Frontend will not start

- Run `npm --prefix frontend install`.
- Confirm port `5173` is not already in use.
- Restart Vite after changing frontend environment variables.

### API requests fail with CORS errors

- Confirm `backend/.env` contains `http://localhost:5173` or the deployed frontend origin.
- Restart the backend after changing environment settings.

### Login fails

- Verify the backend is running and reachable.
- Confirm demo data has been seeded.
- Confirm the account has not been disabled by an administrator.
