# Functional requirement traceability

| FR | Backend module and route | Frontend screens | Tables | Test coverage |
|---|---|---|---|---|
| FR1 | S1 `auth.py`; `/api/auth/login`, `/logout` | SCR-01 | users, auth_sessions | generic login failure and logout revocation |
| FR2 | S1; `/api/auth/register` | SCR-02 | users, notification_preferences | registration and duplicate rejection |
| FR3 | S1; `/api/auth/me` | SCR-14 | users | patient profile update and persistence |
| FR4 | S2; `/api/patients/{id}/history` | SCR-15 | medical_history, appointments, audit_events | cross-patient denial; doctor relationship allowed/stranger denied |
| FR5 | S3; `/api/admin/doctors` | SCR-26 | users, doctor_profiles, specialties | API catalog CRUD/deactivation guard; admin catalog browser workflow |
| FR6 | S3; `GET /api/doctors` | SCR-04, SCR-06 | doctor_profiles, users, specialties | directory/profile screens in role sweep; 100-user endpoint check |
| FR7 | S3; `GET /api/doctors?q=&specialty_id=` | SCR-05 | doctor_profiles, users, specialties | search endpoint exercised in 100-user check; UI search screen included in role sweep |
| FR8 | S3; `/api/admin/specialties` | SCR-05, SCR-26 | specialties, doctor_profiles | API specialty CRUD/deactivation guard; admin browser create/edit/retire flow |
| FR9 | S4; `/api/doctors/{id}/schedule/rules` | SCR-23 | schedule_rules | schedule authorization, overlap validation, clinic-hours validation, and role screen checks |
| FR10 | S5; `/api/doctors/{id}/availability` | SCR-07 | clinic_hours, schedule_rules, schedule_exceptions, appointments | booking tests and 100-user availability load check |
| FR11 | S4; `/api/schedule/exceptions` | SCR-24 | schedule_exceptions, appointments | schedule exception validation, persistence, and patient denial |
| FR12 | S4/S5; `/api/admin/clinic-hours` | SCR-25 | clinic_hours | administrator updates persistent hours |
| FR13 | S6; `POST /api/appointments` | SCR-07–SCR-09 | appointments, notifications, audit_events | double-booking conflict and concurrent race (one 201, one 409) |
| FR14 | S6; `POST /api/appointments/{id}/cancel` | SCR-12 | appointments, notifications, audit_events, slot_offers | cancellation state and inbox notice |
| FR15 | S6; `POST /api/appointments/{id}/reschedule` | SCR-13 | appointments, notifications, audit_events | conflicting reschedule preserves original slot; successful reschedule creates notification |
| FR16 | S6; `GET /api/appointments`, `/outcome` | SCR-03, SCR-10–SCR-11, SCR-21–SCR-22 | appointments | ownership checks, role list paths, and staff-only visit outcome/report state |
| FR17 | S8; booking confirmation inbox | SCR-09, SCR-16 | notifications, appointments | booking confirmation, cancellation, reschedule, and recovered offer notifications |
| FR18 | S8; scheduled reminder worker and `/api/admin/run-reminders` | SCR-16 | notifications, appointments, notification_preferences | due reminder generation, preference suppression, idempotence, plus Compose worker startup |
| FR19 | S8; cancellation/reschedule inbox | SCR-12–SCR-13, SCR-16 | notifications, appointments | cancellation and reschedule notification persistence |
| FR20 | S7; `/api/preferences` | SCR-28 | notification_preferences | patient preference persistence and role privacy |
| FR21 | S9; `/api/admin/users` | SCR-27 | users, doctor_profiles, audit_events | role suspension/reactivation, self-protection, protected-route denials |
| FR22 | S10; `/api/admin/reports` | SCR-29 | appointments, slot_offers, waitlist_entries | report totals and recovery metrics validated against persisted records |
| FR23 | S10; `/api/admin/clinic` | SCR-31 | clinic_information | administrator update and persistence |
| FR24 | S11; `/api/admin/audit` | SCR-32 | audit_events | role denial and filtered waitlist-policy event |
| FR25 | S12; `POST /api/waitlist/entries` | SCR-17 | waitlist_entries | enrollment and duplicate rejection |
| FR26 | S12; `GET/DELETE /api/waitlist/entries` | SCR-18 | waitlist_entries, slot_offers | patient-private queue listing; duplicate rejection |
| FR27 | S12; cancellation matching and `/api/waitlist/offers` | SCR-19 | slot_offers, waitlist_entries, notifications | FIFO offer ordering, decline handoff, expiry rollover, and lost-slot final check |
| FR28 | S12; `POST /api/waitlist/offers/{id}/respond` | SCR-20 | slot_offers, appointments, waitlist_entries | accepted offer; lost-slot final availability check |
| FR29 | S12/S11; `/api/admin/waitlist-policy` | SCR-30, SCR-30A | waitlist_policy, audit_events | policy update, persistence, and audit trail |

The final local verification completed 23 API integration tests, 1 Vitest screen-inventory test, and 6 Playwright browser tests. The browser suite includes all 33 proposal screens across permitted workspaces, all four role landing screens, appointment booking, waitlist matching and offer acceptance, and administrator catalog maintenance. Alembic upgraded a fresh disposable PostgreSQL database through both revisions. A real PostgreSQL restart preserved the existing user and appointment rows, and API/worker startup completed afterward. A concurrent booking race produced one successful booking and one conflict; 100 concurrent authenticated sessions each exercised doctor search and availability with p95 response times below 1 second in the local Docker stack. These local measurements do not guarantee hosted capacity or availability.
