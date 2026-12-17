# Mohamed Yasser — Developer

**Allocated scope:** FR13–FR16, FR26, and FR28. This responsibility map covers appointment booking, cancellation, rescheduling, outcomes, patient queue listing, and offer responses.

**Architecture:** S6 Appointment Service and the entry-listing/response portions of S12 Waitlist Service.

**Review paths:** `backend/app/api/appointments.py`, `backend/app/services/appointments.py`, `backend/app/api/waitlist.py`.

**Relevant checks:** `backend/tests/test_booking_and_waitlist.py`, `backend/tests/test_profiles_schedules_admin.py`, `frontend/e2e/booking.spec.ts`.

The branch `feature/mohamed-yasser` inherits the complete shared application and adds this focused responsibility map. It does not assert individual historical authorship of the existing code.
