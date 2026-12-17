# Final acceptance report

**Project:** Smart Clinic Booking System (CSE251)

**Verification date:** 17 December 2026
**Specification basis:** PM1 requirements, the project proposal, and the bonus brief. The user's pasted implementation-stage request controls the delivery scope; the attached documents were treated as requirements and evaluation references.

## Delivery status

The application is implemented as an integrated React/TypeScript, FastAPI, SQLAlchemy/Alembic, and PostgreSQL project. It starts locally with Docker Compose. The source includes twelve PM1 service modules, explicit protocol contracts, role authorization, persistent storage, a one-minute worker, synthetic seed data, and an actual application-backed screen index.

Production deployment is live: the frontend and prototype index are hosted on Vercel, while the FastAPI service, minute worker, and persistent PostgreSQL database run on Railway. The API health endpoint reported a successful database connection after deployment. The production URLs, platform limits, and demo account details are documented in [DEPLOYMENT.md](../DEPLOYMENT.md). Live login and feature checks are recorded only after completion below.

## Functional requirement audit

| Requirement | Implemented behavior | Verification |
|---|---|---|
| FR1 | Role-aware login, generic failure, revocable session/logout | API auth tests; four-role browser test |
| FR2 | Patient self-registration and duplicate handling | API auth tests; registration browser flow |
| FR3 | Own profile read/update | Profile privacy and persistence API test |
| FR4 | Patient history ownership; doctor access only with care relationship; audit event | Cross-patient and unrelated-doctor denial API tests |
| FR5 | Doctor profile creation/edit/deactivation with history retained | Catalog API CRUD test; admin browser create flow |
| FR6 | Doctor directory and detail | Role screen sweep; 100-user doctor search check |
| FR7 | Doctor name search and specialty filter | Search screen sweep; 100-user search check |
| FR8 | Specialty create/edit/deactivate and active-doctor dependency guard | Catalog API CRUD/guard test; admin browser create/edit flow |
| FR9 | Weekly doctor schedule rules and validation | Schedule authorization, overlap, and clinic-hours API tests |
| FR10 | Derived available slots exclude bookings, closures, and exceptions | Booking flows; 100-user availability check |
| FR11 | Doctor leave and clinic closure exceptions | Exception persistence, validation, and access API test |
| FR12 | Administrator clinic hours | Admin update and persistence API test |
| FR13 | Confirmed appointment booking with final availability check and conflict protection | API double-book test; concurrent race check; browser booking flow |
| FR14 | Patient/staff cancellation, audit/notification, slot recovery | API cancellation test; browser cancellation and recovery flow |
| FR15 | Reschedule with replacement validation and notification | Conflict preserves old time; successful reschedule API path |
| FR16 | Patient, doctor, and clinic appointment views; staff visit outcome | Ownership/role API tests; four role workspace checks |
| FR17 | Booking confirmation notification stored in patient inbox | Notification API test and persisted inbox behavior |
| FR18 | Reminder generation, preference suppression, and idempotent processing | Due-time, preference, and idempotence API test; worker running in Compose |
| FR19 | Cancellation and reschedule notices | Notification persistence API test |
| FR20 | Patient reminder preferences; essential messages remain enabled | Preference privacy and persistence API test |
| FR21 | Administrator patient account suspend/reactivate with audit and self-protection | User administration API test; protected-route browser check |
| FR22 | Persisted clinic booking and recovery metrics | Report values checked against persisted state in API test |
| FR23 | Patient-facing clinic information | Administrator update/persistence API test |
| FR24 | Searchable, append-only audit events | Role denial, filtered event, and mutation audit tests |
| FR25 | Patient waitlist enrollment and duplicate prevention | API enrollment test; browser recovery workflow |
| FR26 | Patient-private queue listing and leave action | Waitlist ownership API test |
| FR27 | FIFO matching, expiring offers, decline handoff, expiry rollover | API queue-ordering and expiry tests; browser recovery workflow |
| FR28 | Offer acceptance/decline; recheck availability before creating appointment | Accept/replay/lost-slot API tests; browser offer acceptance |
| FR29 | Administrator waitlist policy and confirmation screen | Policy persistence/audit API test; screen role sweep |

All listed requirements have corresponding implementations. Verification depth is shown in the last column; the browser sweep establishes screen render/access coverage, while behavior and data invariants are tested mainly at the API/service layer.

## Roles and prototype screens

- Patient, Doctor, Clinic Staff, and Clinic Administrator have separate role-aware workspaces and backend permission checks.
- `/prototype` exposes all **33** screens: SCR-01 through SCR-32 plus SCR-30A. It navigates the real application routes and enforces screen permissions.
- Playwright opened every screen through each permitted workspace index. It also completed a five-step patient booking flow, joined that same slot to the waitlist, canceled it, and accepted the recovered offer.
- Registration, catalog administration, protected routes, and each role's landing workspace were exercised in the browser.

## Architecture, data, and operations

- Twelve separate service modules map to PM1 service boundaries; explicit Python protocols name service contracts. HTTP routers perform actor-facing orchestration and role checks.
- Alembic revisions are included. A fresh disposable PostgreSQL database upgraded through the complete migration chain, then was removed.
- The persistent Compose database contained 5 users and 21 appointments before a real PostgreSQL restart; afterward those same 5 users and 21 appointments remained. API startup and health recovered successfully. A later browser catalog test added a synthetic provider record.
- Seed operation is idempotent and runs at API startup. Production demo emails and the locally stored password location are documented in [DEPLOYMENT.md](../DEPLOYMENT.md); the password is not embedded in the frontend bundle.
- The development notification adapter stores messages in the database-backed inbox. No external email or SMS provider is configured.
- Waitlist offers expire on schedule through the local worker and are checked again at response time. The appointment unique constraint plus service-level availability check produced one winner and one 409 conflict under a concurrent booking race.

Security controls include password hashing, short-lived signed access tokens backed by revocable database sessions, server-side role checks, account suspension, generic credential failure, patient ownership checks, an explicit CORS origin allowlist, HTTPS endpoints, private database networking, and production secrets stored as provider variables.

## Test and performance results

- Backend: **23 passed** with pytest, including seeded team data idempotency. One upstream Starlette/AnyIO deprecation warning was reported.
- Frontend inventory: **1 Vitest test passed**, asserting all 33 screen IDs.
- Browser: **6 Playwright tests passed**.
- Production frontend TypeScript check and Vite build: passed.
- PostgreSQL clean migration chain: passed.
- Persistence: API/worker restart and PostgreSQL restart completed; row counts persisted and `/health` returned database-connected.
- Concurrent booking check: statuses **201 and 409**, exactly one booking created.
- Load check: **100 concurrent authenticated users**, 100 doctor-search and 100 availability requests, no errors, total 0.92 seconds; p95 was 816.8 ms for search and 817.1 ms for availability on this local Docker stack.

These are local verification results. They do not establish hosted performance, production availability, or the PM1 99% monthly uptime target.

### Production deployment checks (17 December 2026)

- Vercel public site loaded over HTTPS. The production UI accepted all six named demo logins and displayed the correct role workspace.
- `/prototype` rendered all 33 screens.
- Railway API `/health` returned `status=ok` and `database=connected`; an authenticated patient request returned the two seeded doctors.
- CORS preflight from the production Vercel origin returned the exact allowlisted origin.
- Railway reports API and worker services deployed successfully and running. The PostgreSQL service has a persistent volume configured.
- The production seed preserved existing demo account IDs and credentials, personalized six unique demo accounts, and created idempotent synthetic appointments, confirmation notifications, histories, and a waitlist request. API reads confirmed matching names across doctor, patient, appointment, notification, waitlist, and administrator report views.
- The public prototype displays all six team members with their actual CSE251 responsibilities. Its note marks clinic records and activity as synthetic evaluation data.
- Authenticated workspaces display a persistent synthetic-data label.

## Remaining delivery constraints

1. **Free-tier usage:** Railway includes a limited monthly usage allowance. Monitor it; running out may interrupt the API, worker, or database.
2. **External notification delivery:** email/SMS transport needs provider credentials and configuration; current delivery is the persistent in-app inbox adapter.
3. **Production NFRs:** Hosted load, backups, 99% monthly availability, and participant usability targets have not been independently measured.

## Final assessment

The complete application and requested screen inventory are ready for CSE251 evaluation. Its core booking, access-control, schedule, notification, administration, audit, reporting, and Smart Waitlist paths have automated test coverage and local runtime verification. Public hosting is available at the URLs in [DEPLOYMENT.md](../DEPLOYMENT.md); external email/SMS delivery and high-availability targets remain outside the verified scope.
