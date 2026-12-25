what oi s# CarePulse - Complete Project Documentation

<p align="center">
  <img src="./frontend/public/mouritech-logo.png" alt="Mouritech" width="240" />
</p>

## 1. Project Overview

CarePulse is a full-stack Hospital Appointment Management System for patients, doctors, and hospital administrators. It provides account management, appointment booking, scheduling, status workflows, notifications, analytics, CSV reporting, and audit tracking.

The system is divided into:

- a React single-page application in `frontend/`
- a FastAPI REST API in `backend/`
- a SQLite relational database in `database/`

## 2. System Goals

- Make specialist appointments easy to search and reserve.
- Prevent the same doctor from being booked twice for one active slot.
- Support atomic cancellation and rescheduling.
- Separate patient, doctor, and administrator responsibilities.
- Keep changes traceable through notifications and audit logs.
- Provide operational metrics and downloadable reports.
- Run locally with minimal infrastructure.

## 3. Technology

### Frontend

| Component | Purpose |
| --- | --- |
| React 18 | Component-based user interface |
| Vite 5 | Development server and production bundling |
| React Router 6 | Browser routing and protected pages |
| Tailwind CSS 3 | Responsive interface styling |
| Axios | HTTP API client and bearer-token interceptor |
| Recharts | Charts and analytics |
| Lucide React | Interface icons |

### Backend

| Component | Purpose |
| --- | --- |
| Python 3.11+ | Backend runtime |
| FastAPI | REST API and OpenAPI documentation |
| Uvicorn | ASGI application server |
| SQLAlchemy 2.0 | ORM and database transactions |
| Pydantic v2 | Request validation and response serialization |
| PyJWT | Signed JWT access tokens |
| bcrypt | Password hashing |
| Pandas | Report tables and CSV exports |
| python-dotenv | Environment variable loading |
| pytest/httpx | API and core test coverage |

### Database

SQLite is the default database. WAL mode, foreign keys, and a busy timeout are enabled by the database engine.

## 4. Project Structure

```text
Hospital Appointment Management System/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── models.py
│   │   │   ├── seed_data.py
│   │   │   └── utils.py
│   │   ├── routers/
│   │   │   ├── admin.py
│   │   │   ├── appointments.py
│   │   │   ├── auth.py
│   │   │   ├── doctors.py
│   │   │   ├── notifications.py
│   │   │   └── patient.py
│   │   ├── services/
│   │   ├── main.py
│   │   ├── schemas.py
│   │   └── security.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── database/
│   └── hospital_appointments.db
├── README.md
└── PROJECT_DOCUMENTATION.md
```

## 5. Installation

### Windows prerequisites

- Python 3.11 or newer
- Node.js with npm
- PowerShell

### Create the backend environment

```powershell
Set-Location "C:\Users\vardhanb\Desktop\Hospital Appointment Management System"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### Install frontend dependencies

```powershell
npm --prefix frontend install
```

### Environment files

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

## 6. Running

### Backend

```powershell
Set-Location "C:\Users\vardhanb\Desktop\Hospital Appointment Management System"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Backend URLs:

- API root: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/api/health

### Frontend

```powershell
Set-Location "C:\Users\vardhanb\Desktop\Hospital Appointment Management System"
npm --prefix frontend run dev
```

Frontend URL: http://localhost:5173

The Vite development server proxies `/api` requests to `http://127.0.0.1:8000`.

## 7. Roles and Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@carepulse.demo` | `Admin@123` |
| Doctor - Cardiology | `ananya.sharma@carepulse.demo` | `Doctor@123` |
| Doctor - Neurology | `marcus.vance@carepulse.demo` | `Doctor@123` |
| Doctor - Pediatrics | `priya.nair@carepulse.demo` | `Doctor@123` |
| Doctor - Orthopedics | `daniel.brooks@carepulse.demo` | `Doctor@123` |
| Doctor - Dermatology | `elena.rostova@carepulse.demo` | `Doctor@123` |
| Patient | `aarav.patel@example.demo` | `Patient@123` |

Demo accounts are synthetic. Replace or remove them before production use.

## 8. Database Model

### `users`

Stores all account types.

- `user_id`
- `full_name`
- `email`
- `phone`
- `password_hash`
- `role`: `patient`, `doctor`, or `admin`
- `is_active`
- `created_at`

The email column is unique.

### `doctors`

Stores the doctor profile linked to a doctor user.

- `doctor_id`
- `user_id`
- specialization
- experience
- consultation fee
- qualification
- biography
- active status

### `doctor_availability`

Stores available clinic windows and blocked periods.

- `doctor_id`
- date
- start time
- end time
- slot duration
- status: `Available` or `Blocked`
- note

### `appointments`

Stores patient bookings.

- appointment identifier and code
- patient and doctor identifiers
- appointment date and time
- reason
- status
- creation and update timestamps

Appointment statuses:

1. `Booked`
2. `Checked In`
3. `Completed`
4. `Cancelled`
5. `No-show`

### `notifications`

Stores user-facing notification records, delivery status, and read state.

### `audit_logs`

Stores actor, appointment, action description, and timestamp for accountability.

## 9. Booking and Scheduling Rules

### Slot generation

A doctor availability window is split into slots according to its configured duration. Generated slots are excluded if a blocked window overlaps them or if an active appointment already reserves the slot.

### Double booking protection

The `uq_doctor_active_slot` partial unique index prevents two active records for the same doctor, date, and time.

Cancelled appointments do not participate in the active-slot uniqueness rule. This allows the slot to be reused after cancellation.

### Booking transaction

The service performs availability and conflict checks before adding an appointment. Database constraints provide a second line of protection under concurrent requests.

A conflict is reported as HTTP `409 Conflict`.

### Cancellation

Cancellation sets the appointment status to `Cancelled`. The corresponding slot becomes eligible for booking again.

### Rescheduling

Rescheduling:

1. validates the target slot
2. releases the old slot
3. reserves the new slot
4. updates the appointment in a transaction
5. creates notifications and audit information

### Status updates

Doctor or administrator actions can move an active appointment through the workflow. Status values are constrained in the database.

## 10. Authentication

The backend uses signed JWT bearer tokens.

Example header:

```http
Authorization: Bearer <access-token>
```

The login response contains:

- `access_token`
- `token_type`
- serialized user details

The frontend stores the token and user record in local storage using the keys:

- `carepulse_token`
- `carepulse_user`

An Axios request interceptor adds the bearer header. An HTTP `401` response removes local authentication state and publishes `carepulse:unauthorized`.

Password values are never returned by account serializers.

## 11. Authorization

### Patient

- Register and log in
- View available doctors and slots
- Book appointments
- View and cancel/reschedule personal appointments
- Update profile
- View notifications

### Doctor

- View assigned appointments
- View and manage availability
- Update appointment status
- View notifications
- Update profile

### Administrator

- View organization metrics
- Create and update doctors
- View patients and all users
- Enable or disable accounts
- Change user roles
- View and export reports
- Review audit logs
- Access calendar/availability functions

Frontend route protection is also backed by FastAPI role dependencies. Do not rely on frontend restrictions alone.

## 12. API Reference

The complete live schema is available at `/docs`.

### Health

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/health` | Public |

### Authentication

| Method | Path | Access |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Public |
| `POST` | `/api/auth/login` | Public |
| `GET` | `/api/auth/me` | Authenticated |

### Doctors

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/doctors/specializations` | Public |
| `GET` | `/api/doctors` | Public |
| `GET` | `/api/doctors/{doctor_id}` | Public |
| `GET` | `/api/doctors/{doctor_id}/slots` | Public |
| `GET` | `/api/doctors/{doctor_id}/availability` | Doctor/Admin |
| `POST` | `/api/doctors/{doctor_id}/availability` | Doctor/Admin |
| `POST` | `/api/doctors/{doctor_id}/availability/recurring` | Doctor/Admin |
| `POST` | `/api/doctors/{doctor_id}/availability/block` | Doctor/Admin |
| `DELETE` | `/api/doctors/availability/{availability_id}` | Doctor/Admin |

### Appointments

| Method | Path | Access |
| --- | --- | --- |
| `POST` | `/api/appointments` | Patient/Admin |
| `GET` | `/api/appointments/mine` | Patient |
| `GET` | `/api/appointments/doctor` | Doctor |
| `GET` | `/api/appointments` | Doctor/Admin |
| `POST` | `/api/appointments/reminders` | Doctor/Admin |
| `GET` | `/api/appointments/{appointment_id}` | Authorized role |
| `POST` | `/api/appointments/{appointment_id}/cancel` | Authorized role |
| `POST` | `/api/appointments/{appointment_id}/reschedule` | Authorized role |
| `PATCH` | `/api/appointments/{appointment_id}/status` | Doctor/Admin |

### Patients

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/patient/metrics` | Patient |
| `PUT` | `/api/patient/profile` | Patient |

### Notifications

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/notifications` | Authenticated |
| `POST` | `/api/notifications/read-all` | Authenticated |

### Public and Administration

| Method | Path | Access |
| --- | --- | --- |
| `GET` | `/api/public/stats` | Public |
| `GET` | `/api/admin/metrics` | Administrator |
| `POST` | `/api/admin/doctors` | Administrator |
| `PUT` | `/api/admin/doctors/{doctor_id}` | Administrator |
| `GET` | `/api/admin/patients` | Administrator |
| `GET` | `/api/admin/users` | Administrator |
| `PATCH` | `/api/admin/users/{user_id}/access` | Administrator |
| `GET` | `/api/admin/reports` | Administrator |
| `GET` | `/api/admin/reports/export/{report_type}` | Administrator |
| `GET` | `/api/admin/audit-logs` | Administrator |

## 13. Request Examples

### Login

```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "aarav.patel@example.demo",
  "password": "Patient@123"
}
```

### Book appointment

```http
POST /api/appointments
Authorization: Bearer <token>
Content-Type: application/json

{
  "doctor_id": 1,
  "appointment_date": "2026-12-28",
  "appointment_time": "10:30",
  "reason": "General Consultation"
}
```

### Reschedule appointment

```http
POST /api/appointments/123/reschedule
Authorization: Bearer <token>
Content-Type: application/json

{
  "new_date": "2026-12-29",
  "new_time": "11:00"
}
```

### Update status

```http
PATCH /api/appointments/123/status
Authorization: Bearer <token>
Content-Type: application/json

{
  "status": "Checked In"
}
```

## 14. Frontend Routes

| Path | Access |
| --- | --- |
| `/` | Public |
| `/login` | Public |
| `/register` | Public |
| `/doctors` | Public |
| `/patient` | Patient |
| `/appointments` | Patient |
| `/book` | Patient/Admin |
| `/doctor` | Doctor |
| `/availability` | Doctor/Admin |
| `/admin` | Administrator |
| `/reports` | Administrator |
| `/notifications` | Patient/Doctor/Administrator |
| `/profile` | Patient/Doctor/Administrator |

Unknown paths redirect to `/`.

## 15. Configuration

### Backend settings

| Setting | Purpose |
| --- | --- |
| `APP_NAME` | FastAPI application name |
| `HOSPITAL_NAME` | Display/service name |
| `DATABASE_URL` | SQLAlchemy database URL |
| `JWT_SECRET_KEY` | JWT signing key |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime |
| `CORS_ORIGINS` | Comma-separated allowed browser origins |
| `CANCELLATION_CUTOFF_MINUTES` | Cancellation policy boundary |
| `RESCHEDULE_CUTOFF_MINUTES` | Rescheduling policy boundary |
| `DEFAULT_SLOT_DURATION` | Default slot length |
| `DEMO_NOTIFICATION_MODE` | Enables in-app demo notifications |
| `SMTP_HOST` | SMTP server |
| `SMTP_PORT` | SMTP server port |
| `SMTP_USER` | SMTP username |
| `SMTP_PASSWORD` | SMTP password |
| `SMTP_FROM_EMAIL` | Sender address |
| `SMTP_USE_TLS` | Enables TLS |
| `AUTO_SEED_DEMO_DATA` | Seeds demo data for an empty users table |

The default SQLite URL resolves to `database/hospital_appointments.db`.

### Frontend setting

`VITE_API_BASE_URL` may contain an external API origin. When empty, Axios uses relative paths and Vite proxies `/api` to FastAPI.

## 16. Reports

The report service uses Pandas to build:

- daily appointment volume
- doctor-wise appointment totals
- status distribution
- monthly trends
- cancellation statistics

CSV exports are available for the full appointment dataset or named report tables.

Supported report export names include:

- `full`
- `daily`
- `doctor_wise`
- `status_dist`
- `monthly_trends`
- `cancellation_stats`

## 17. Notifications and Audit Logging

In demo mode, notifications are persisted as in-app records.

SMTP delivery is enabled only when demo mode is disabled and host, username, and password settings are present.

Audit logs record important administrative and scheduling actions. The actor can be a user or `System` in the serialized response.

## 18. Testing

### Run backend tests

```powershell
Set-Location "C:\Users\vardhanb\Desktop\Hospital Appointment Management System\backend"
..\.venv\Scripts\python.exe -m pytest -v
Set-Location ..
```

Expected coverage areas include:

- authentication and JWT validation
- role authorization
- account access restrictions
- booking conflict protection
- cancellation and rescheduling
- availability windows
- notification behavior
- report and CSV integration

### Build frontend

```powershell
npm --prefix frontend run build
```

The static build is written to `frontend/dist`.

## 19. Operations

### Database backup

For a live local SQLite database, stop application writers or use a SQLite backup procedure before copying the database file.

Recommended files to include in a backup:

- `database/hospital_appointments.db`
- `database/hospital_appointments.db-wal`
- `database/hospital_appointments.db-shm`

### Log output

- FastAPI and Uvicorn lifecycle information is printed in the backend terminal.
- Vite status and browser console warnings appear in the frontend terminal and browser.

### Browser storage

Clear `carepulse_token` and `carepulse_user` from local storage to remove a stale frontend session.

## 20. Production Considerations

Before deployment:

1. Replace every demo password.
2. Set a strong, unique `JWT_SECRET_KEY`.
3. Restrict CORS to production origins.
4. Serve both frontend and API over HTTPS.
5. Replace SQLite with an appropriate production database if concurrent multi-server deployment is required.
6. Protect SMTP credentials with a secret manager.
7. Disable demo notification mode and demo seeding as needed.
8. Configure database backups and restore testing.
9. Add rate limiting and centralized monitoring.
10. Review HTTP-only cookie or refresh-token strategy if long-lived JWT exposure is a concern.

## 21. Troubleshooting

### Port already in use

Stop the process using ports `8000` or `5173`, or start each server on another available port and update proxy/CORS settings.

### Backend dependency failure

Reinstall dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### Frontend dependency failure

Reinstall dependencies:

```powershell
npm --prefix frontend install
```

### CORS failure

Confirm the frontend origin appears in `backend/.env` under `CORS_ORIGINS`, then restart FastAPI.

### Authentication failure

- Confirm the backend is running.
- Log in using a current account.
- Remove stale `carepulse_token`/`carepulse_user` browser storage.
- Confirm the account is not disabled.

### `409 Conflict`

The selected doctor slot has become unavailable. Refresh available slots and choose another time.

### Database lock

Stop other processes writing to the SQLite database and retry. Check for stale WAL processes only after confirming no application process is actively using the database.
