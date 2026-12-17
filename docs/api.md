# API reference

All protected routes use `Authorization: Bearer <token>`. OpenAPI is served at `/docs`.

| Domain | Routes | Access |
|---|---|---|
| Identity | `POST /api/auth/register`, `POST /api/auth/login`, `GET/PATCH /api/auth/me`, `POST /api/auth/logout` | Registration creates patient role; current session required for profile/logout |
| Doctor catalog | `GET /api/doctors`, `GET /api/doctors/{id}`, `GET /api/specialties` | Public active directory |
| Schedule/availability | `GET /api/doctors/{id}/availability?from_date=YYYY-MM-DD&to_date=YYYY-MM-DD`, `GET /api/schedule/rules`, `POST /api/doctors/{id}/schedule/rules`, `DELETE /api/schedule/rules/{id}`, `POST /api/schedule/exceptions`, `GET/PUT /api/admin/clinic-hours` | Role checked; patients only query availability |
| Appointment | `GET/POST /api/appointments`, `GET /api/appointments/{id}`, `POST /api/appointments/{id}/cancel`, `POST /api/appointments/{id}/reschedule`, `POST /api/appointments/{id}/outcome` | Patient ownership, doctor assignment, and staff permissions enforced |
| Patient records | `GET /api/patients/{patient_id}/history`, `GET /api/patients` | Own patient history; doctor relationship; admin patient list |
| Waitlist | `POST/GET /api/waitlist/entries`, `DELETE /api/waitlist/entries/{id}`, `GET /api/waitlist/offers`, `POST /api/waitlist/offers/{id}/respond` | Patient owns entries and offers; staff can inspect queues |
| Notifications/preferences | `GET /api/notifications`, `POST /api/notifications/{id}/read`, `GET/PUT /api/preferences`, `POST /api/admin/run-reminders` | Private patient inbox and preferences; staff may trigger reminder processing |
| Administration | `POST /api/admin/doctors`, `PATCH /api/admin/doctors/{id}`, `POST/PATCH /api/admin/specialties`, `POST/PATCH /api/admin/users/{id}`, `GET/PUT /api/admin/clinic`, `GET/PUT /api/admin/waitlist-policy`, `GET /api/admin/reports`, `GET /api/admin/audit` | Clinic administrator unless a route explicitly supports clinic staff |

Successful operations return JSON. Validation errors use 422, unauthenticated requests 401, forbidden operations 403, hidden private resources 404, and booking conflicts 409. Appointment reference and timestamps are returned with the resulting state.
