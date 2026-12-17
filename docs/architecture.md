# Architecture

## System boundary

The system provides patient booking and clinic operations to four roles. The only named external system in PM1 is the Notification Gateway. The local adapter writes delivery outcomes and patient-visible messages into PostgreSQL. A real email/SMS provider can later implement `INotificationGateway` without changing appointment rules.

## Twelve service modules

| PM1 | Module | Owns |
|---|---|---|
| S1 Identity | `services/identity.py` | Password verification and account identity; `/api/auth` owns session issuance and profile operations |
| S2 Patient Record | `services/records.py` | Patient history ownership, doctor-care relationship checks, audit call |
| S3 Doctor Catalog | `services/catalog.py` | Active doctor search and specialty filtering |
| S4 Schedule | `services/scheduling.py` | Overlap validation and clinic-hour rules; route module records exceptions |
| S5 Slot Availability | `services/availability.py` | Future slot derivation from clinic hours, doctor rules, bookings and exceptions |
| S6 Appointment | `services/appointments.py` | Booking, cancel, reschedule and visit outcomes |
| S7 Preference | `services/preferences.py` | Patient reminder channel preferences |
| S8 Notification Delivery | `services/notifications.py` | Persistent inbox adapter and scheduled reminders |
| S9 User Administration | `services/user_admin.py` | Supported staff roles, account change and suspension |
| S10 Clinic Information & Reporting | `services/clinic_reporting.py` | Patient-facing clinic details and persisted operational metrics |
| S11 Audit | `services/audit.py` | Append-only event creation |
| S12 Waitlist | `services/waitlist.py` | FIFO entry and expiring recovered-slot offers |

The contracts in `services/contracts.py` name the PM1 interfaces: `IIdentity`, `IPatientRecord`, `IDoctorCatalog`, `ISchedule`, `ISlotAvailability`, `IAppointment`, `IPreferences`, `INotificationDelivery`, `IUserAdmin`, `IClinicInformation`, `IClinicReporting`, `IAudit`, and `IWaitlist`. The outer boundary contracts are `IBookingAccess`, `IWaitlistAccess`, `IDoctorOperations`, `IClinicAdministration`, and `INotificationGateway` in PM1; the HTTP routers expose these actor-facing capabilities while the inner protocols keep service calls explicit.

## Transaction and privacy decisions

- PostgreSQL enforces one confirmed doctor appointment per start time with a partial unique index. The booking service rechecks derived availability before insert; the unique index resolves concurrent requests.
- Rescheduling updates the existing appointment inside a transaction after replacement availability is checked. A unique-index failure rolls back the slot change.
- Cancellation changes appointment state first in the same transaction that starts the next FIFO offer. Notifications are persisted in the transaction and never claim external delivery.
- Medical history reads check patient ownership or an existing appointment relationship for the current doctor, then write an audit event.
- Waitlist entry/offer endpoints scope patient access by the authenticated user. A new appointment is created only after an intended patient accepts and the availability service confirms the slot again.
- JWTs use persisted `auth_sessions` rows so logout revokes the current token immediately.

## NFR honesty

Production HTTPS is provided by the deployment platform and must be verified after deployment. Development runs HTTP on localhost. The 99% availability, 2-second p95 at 100 users, and 90%/five-action usability targets require observation/load testing before they can be claimed. Free hosting can sleep or have quota limits; see [deployment notes](../DEPLOYMENT.md).
