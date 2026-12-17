# Alla Mohamed Ali — Product Owner

**Allocated scope:** FR1–FR4 and FR25. This responsibility map covers patient identity and registration, profile operations, medical-history privacy, and waitlist enrollment.

**Architecture:** S1 Identity Service, S2 Patient Record Service, and the enrollment portion of S12 Waitlist Service.

**Review paths:** `backend/app/api/auth.py`, `backend/app/api/patient_records.py`, `backend/app/services/identity.py`, `backend/app/services/records.py`, `backend/app/api/waitlist.py`.

**Relevant checks:** `backend/tests/test_auth_and_permissions.py`, `backend/tests/test_booking_and_waitlist.py`.

The branch `feature/alla-mohamed-ali` inherits the complete shared application and adds this focused responsibility map. It does not assert individual historical authorship of the existing code.
