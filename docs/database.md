# Database and migration notes

The Alembic revision `20261216_0001` creates the schema from SQLAlchemy metadata. Run `alembic upgrade head` from `backend/`. The Docker API startup applies migrations before seeding.

## Entity map

```mermaid
erDiagram
  USER ||--o| DOCTOR_PROFILE : has
  SPECIALTY ||--o{ DOCTOR_PROFILE : classifies
  DOCTOR_PROFILE ||--o{ SCHEDULE_RULE : works
  USER ||--o{ APPOINTMENT : books
  DOCTOR_PROFILE ||--o{ APPOINTMENT : receives
  USER ||--o{ MEDICAL_HISTORY : owns
  USER ||--o{ NOTIFICATION : receives
  USER ||--o{ AUDIT_EVENT : performs
  USER ||--o{ WAITLIST_ENTRY : enrolls
  DOCTOR_PROFILE ||--o{ WAITLIST_ENTRY : targets
  WAITLIST_ENTRY ||--o{ SLOT_OFFER : receives
  APPOINTMENT ||--o{ SLOT_OFFER : recovers
  USER ||--o{ AUTH_SESSION : opens
```

Tables: `users`, `auth_sessions`, `specialties`, `doctor_profiles`, `schedule_rules`, `clinic_hours`, `schedule_exceptions`, `appointments`, `medical_history`, `notification_preferences`, `notifications`, `audit_events`, `waitlist_policy`, `waitlist_entries`, `slot_offers`, and `clinic_information`.

Critical constraints include unique user email, one doctor profile per doctor account, unique weekday clinic hours, unique schedule periods, unique appointment references, and a PostgreSQL partial unique index for confirmed `(doctor_id, starts_at)` bookings. Database restart persistence is provided by Compose volume `clinic_data`.
