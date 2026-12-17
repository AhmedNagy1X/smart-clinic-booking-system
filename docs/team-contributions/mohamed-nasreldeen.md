# Mohamed Nasreldeen — Developer

**Allocated scope:** FR17–FR20 and FR27. This responsibility map covers booking confirmations, reminders, notification preferences, and recovered-slot offer creation and expiry.

**Architecture:** S7 Preference Service, S8 Notification Delivery Service, and the offer-creation/expiry portions of S12 Waitlist Service.

**Review paths:** `backend/app/api/notifications.py`, `backend/app/services/preferences.py`, `backend/app/services/notifications.py`, `backend/app/services/waitlist.py`, `backend/app/worker.py`.

**Relevant checks:** `backend/tests/test_profiles_schedules_admin.py`, `backend/tests/test_booking_and_waitlist.py`.

The branch `feature/mohamed-nasreldeen` inherits the complete shared application and adds this focused responsibility map. It does not assert individual historical authorship of the existing code.
