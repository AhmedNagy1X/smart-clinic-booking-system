from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from tests.conftest import login
from app.models.entities import Appointment, Notification, NotificationPreference, SlotOffer, WaitlistEntry
from app.services.notifications import DevelopmentNotificationGateway, NotificationScheduler
from app.services.waitlist import WaitlistService


def test_patient_profile_and_notification_preferences_are_private(client):
    patient = login(client, "patient@example.com", "PatientPassword#123")
    updated = client.patch("/api/auth/me", json={"full_name": "Mohamed Nasreldeen", "phone": "+201111111111"}, headers=patient)
    assert updated.status_code == 200
    assert updated.json()["name"] == "Mohamed Nasreldeen"
    assert client.get("/api/auth/me", headers=patient).json()["phone"] == "+201111111111"

    prefs = client.put("/api/preferences", json={"email_reminders": False, "sms_reminders": True, "in_app_reminders": False}, headers=patient)
    assert prefs.status_code == 200
    assert prefs.json() == {"email_reminders": False, "sms_reminders": True, "in_app_reminders": False, "essential_notices": True}
    assert client.get("/api/preferences", headers=login(client, "doctor@example.com", "DoctorPassword#123")).status_code == 403


def test_administrator_supported_roles_suspension_and_self_protection(client):
    admin = login(client, "admin@example.com", "AdminPassword#123")
    created = client.post("/api/admin/users", json={"full_name": "Clinic Operator", "email": "operator@example.com", "phone": "+201000000077", "role": "clinic_staff", "password": "OperatorPassword#123"}, headers=admin)
    assert created.status_code == 201 and created.json()["role"] == "clinic_staff"
    staff = login(client, "operator@example.com", "OperatorPassword#123")
    assert client.patch(f"/api/admin/users/{created.json()['id']}", json={"active": False}, headers=admin).json()["active"] is False
    assert client.get("/api/auth/me", headers=staff).status_code == 401
    assert client.post("/api/auth/login", json={"email": "operator@example.com", "password": "OperatorPassword#123"}).status_code == 401
    assert client.post("/api/admin/users", json={"full_name": "Not Allowed", "email": "badrole@example.com", "role": "patient", "password": "BadRolePassword#1"}, headers=admin).status_code == 422
    assert client.patch(f"/api/admin/users/{client.test_ids['admin']}", json={"active": False}, headers=admin).status_code == 409
    assert client.patch(f"/api/admin/users/{client.test_ids['admin']}", json={"role": "clinic_staff"}, headers=admin).status_code == 409


def test_visit_outcome_is_staff_only_and_updates_reporting_state(client):
    patient = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=45)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    start = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    booked = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": start.isoformat()}, headers=patient)
    assert booked.status_code == 201
    with client.test_session_factory() as db:
        row = db.get(Appointment, booked.json()["id"])
        row.starts_at = datetime.now(ZoneInfo("Africa/Cairo")) - timedelta(days=1)
        db.commit()
    doctor = login(client, "doctor@example.com", "DoctorPassword#123")
    assert client.post(f"/api/appointments/{booked.json()['id']}/outcome", json={"outcome": "attended"}, headers=doctor).status_code == 403
    staff = login(client, "staff@example.com", "StaffPassword#123")
    outcome = client.post(f"/api/appointments/{booked.json()['id']}/outcome", json={"outcome": "attended"}, headers=staff)
    assert outcome.status_code == 200 and outcome.json()["status"] == "attended"


def test_admin_updates_clinic_hours_policy_and_reports_with_audit(client):
    admin = login(client, "admin@example.com", "AdminPassword#123")
    hours = client.put("/api/admin/clinic-hours", json={"weekday": 0, "open_time": "08:00:00", "close_time": "18:00:00", "closed": False}, headers=admin)
    assert hours.status_code == 200 and hours.json()["open_time"] == "08:00:00"

    clinic = client.put("/api/admin/clinic", json={"name": "Harbor Clinic East", "address": "12 Nile Street", "phone": "+2025550101", "email": "east@example.com", "reminder_lead_minutes": 60}, headers=admin)
    assert clinic.status_code == 200 and clinic.json()["name"] == "Harbor Clinic East"
    policy = client.put("/api/admin/waitlist-policy", json={"expiry_minutes": 30, "earliest_match": True}, headers=admin)
    assert policy.status_code == 200 and policy.json()["saved"] is True
    assert client.get("/api/admin/waitlist-policy", headers=admin).json()["expiry_minutes"] == 30

    report = client.get("/api/admin/reports?start=2020-01-01T00:00:00&end=2030-01-01T00:00:00", headers=admin)
    assert report.status_code == 200 and "bookings" in report.json()
    audit = client.get("/api/admin/audit?event_type=waitlist.policy_changed", headers=admin)
    assert audit.status_code == 200 and len(audit.json()) == 1


def test_schedule_exception_and_private_schedule_controls(client):
    doctor = login(client, "doctor@example.com", "DoctorPassword#123")
    profile_id = client.test_ids["doctor"]
    rules = client.get("/api/schedule/rules", headers=doctor)
    assert rules.status_code == 200 and all(rule["doctor_id"] == profile_id for rule in rules.json())

    day = date.today() + timedelta(days=40)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    slot = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    patient = login(client, "patient@example.com", "PatientPassword#123")
    booked = client.post("/api/appointments", json={"doctor_id": profile_id, "starts_at": slot.isoformat()}, headers=patient)
    assert booked.status_code == 201
    starts = datetime.combine(day, time(9), tzinfo=ZoneInfo("Africa/Cairo"))
    exception = client.post("/api/schedule/exceptions", json={"doctor_id": profile_id, "starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=2)).isoformat(), "reason": "Conference"}, headers=doctor)
    assert exception.status_code == 201 and len(exception.json()["affected_appointments"]) == 1
    assert client.get(f"/api/appointments/{booked.json()['id']}", headers=patient).json()["status"] == "confirmed"
    available = client.get(f"/api/doctors/{profile_id}/availability?from_date={day.isoformat()}&to_date={day.isoformat()}", headers=patient).json()
    assert not any(row["starts_at"].startswith(slot.isoformat()[:16]) for row in available)

    assert client.get("/api/schedule/rules", headers=patient).status_code == 403
    assert client.post("/api/schedule/exceptions", json={"starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=1)).isoformat(), "reason": "Not allowed"}, headers=patient).status_code == 403


def test_schedule_overlap_and_clinic_hour_validation(client):
    doctor = login(client, "doctor@example.com", "DoctorPassword#123")
    doctor_id = client.test_ids["doctor"]
    overlap = client.post(f"/api/doctors/{doctor_id}/schedule/rules", json={"weekday": 1, "start_time": "09:00:00", "end_time": "10:00:00", "slot_minutes": 30}, headers=doctor)
    assert overlap.status_code == 409
    invalid = client.post(f"/api/doctors/{doctor_id}/schedule/rules", json={"weekday": 1, "start_time": "12:00:00", "end_time": "11:00:00", "slot_minutes": 30}, headers=doctor)
    assert invalid.status_code == 422

    admin = login(client, "admin@example.com", "AdminPassword#123")
    closed = client.put("/api/admin/clinic-hours", json={"weekday": 2, "open_time": "09:00:00", "close_time": "09:00:00", "closed": False}, headers=admin)
    assert closed.status_code == 422
    patient = login(client, "patient@example.com", "PatientPassword#123")
    assert client.put("/api/admin/clinic-hours", json={"weekday": 2, "open_time": "09:00:00", "close_time": "17:00:00", "closed": False}, headers=patient).status_code == 403


def test_catalog_crud_and_specialty_deactivation_guard(client):
    admin = login(client, "admin@example.com", "AdminPassword#123")
    patient = login(client, "patient@example.com", "PatientPassword#123")
    specialty = client.post("/api/admin/specialties", json={"name": "Cardiology"}, headers=admin)
    assert specialty.status_code == 201
    specialty_id = specialty.json()["id"]
    assert client.post("/api/admin/specialties", json={"name": "Cardiology"}, headers=admin).status_code == 422
    assert client.patch(f"/api/admin/specialties/{specialty_id}", json={"name": "Cardiovascular Medicine"}, headers=admin).json()["name"] == "Cardiovascular Medicine"
    assert client.patch(f"/api/admin/specialties/{specialty_id}", json={"name": "  "}, headers=admin).status_code == 422
    assert client.post("/api/admin/specialties", json={"name": "Family Medicine"}, headers=admin).status_code == 422
    assert client.patch(f"/api/admin/specialties/{specialty_id}", json={"name": "Family Medicine"}, headers=admin).status_code == 409

    created = client.post("/api/admin/doctors", json={"full_name": "Dr. Cora Malik", "email": "cora@example.com", "phone": "+201000000055", "specialty_id": specialty_id, "bio": "Heart care", "room": "C-4", "password": "CoraPassword#123"}, headers=admin)
    assert created.status_code == 201
    doctor_id = created.json()["id"]
    assert client.patch(f"/api/admin/specialties/{specialty_id}", json={"active": False}, headers=admin).status_code == 409
    edited = client.patch(f"/api/admin/doctors/{doctor_id}", json={"full_name": "Dr. Cora M.", "bio": "Updated bio", "specialty_id": specialty_id}, headers=admin)
    assert edited.status_code == 200
    detail = client.get(f"/api/doctors/{doctor_id}", headers=patient)
    assert detail.status_code == 200 and detail.json()["name"] == "Dr. Cora M."
    empty = client.get("/api/doctors?q=No%20matching%20doctor", headers=patient)
    assert empty.status_code == 200 and empty.json() == []
    assert client.patch(f"/api/admin/doctors/{doctor_id}", json={"active": False}, headers=admin).status_code == 200
    assert client.get(f"/api/doctors/{doctor_id}", headers=patient).status_code == 404
    assert all(row["event_type"].startswith(("doctor.", "specialty.")) for row in client.get("/api/admin/audit", headers=admin).json() if row["record_id"] in {doctor_id, specialty_id})
    assert client.post("/api/admin/specialties", json={"name": "No Access"}, headers=patient).status_code == 403


def test_notification_confirmation_reschedule_and_reminder_processing(client):
    patient = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=41)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    original = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    replacement = datetime.combine(day, time(10, 30), tzinfo=ZoneInfo("Africa/Cairo"))
    booking = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": original.isoformat()}, headers=patient)
    assert booking.status_code == 201
    assert client.get("/api/preferences", headers=patient).status_code == 200
    inbox = client.get("/api/notifications", headers=patient).json()
    assert any(row["kind"] == "booking_confirmation" and row["delivery_status"] == "in_app" for row in inbox)
    moved = client.post(f"/api/appointments/{booking.json()['id']}/reschedule", json={"starts_at": replacement.isoformat()}, headers=patient)
    assert moved.status_code == 200 and moved.json()["starts_at"].startswith(replacement.isoformat()[:16])
    inbox = client.get("/api/notifications", headers=patient).json()
    assert any(row["kind"] == "rescheduled" for row in inbox)

    with client.test_session_factory() as db:
        reminder = db.query(Notification).filter_by(appointment_id=booking.json()["id"], kind="reminder", delivery_status="scheduled").one()
        reminder.deliver_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
        assert NotificationScheduler().deliver_due(db) == 1
        assert NotificationScheduler().deliver_due(db) == 0
        db.refresh(reminder)
        assert reminder.delivery_status == "in_app"
        pref = db.query(NotificationPreference).filter_by(user_id=client.test_ids["patient"]).one()
        pref.in_app_reminders = False
        disabled = Notification(user_id=client.test_ids["patient"], appointment_id=booking.json()["id"], kind="reminder", title="Disabled reminder", body="Test", delivery_status="scheduled", deliver_at=datetime.now(timezone.utc) - timedelta(seconds=1))
        db.add(disabled)
        db.commit()
        assert NotificationScheduler().deliver_due(db) == 0
        db.refresh(disabled)
        assert disabled.delivery_status == "preference_disabled"


def test_notification_provider_failure_is_persisted(client):
    def failing_transport(*args):
        raise RuntimeError("simulated provider outage")

    with client.test_session_factory() as db:
        row = DevelopmentNotificationGateway(transport=failing_transport).deliver(db, client.test_ids["patient"], "reminder", "Reminder", "Synthetic provider failure")
        db.commit()
        notification_id = row.id
        db.expire_all()
        persisted = db.get(Notification, notification_id)
        assert persisted.delivery_status == "failed"


def test_declined_recovery_offer_advances_to_next_fifo_patient(client):
    first_patient = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=35)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    slot = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    booked = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": slot.isoformat()}, headers=first_patient)
    assert booked.status_code == 201

    other = client.post("/api/auth/register", json={"full_name": "Second Patient", "email": "second@example.com", "phone": "+201000000099", "password": "SecondPassword#123"})
    assert other.status_code == 201
    second_patient = login(client, "second@example.com", "SecondPassword#123")
    waitlist = {"doctor_id": client.test_ids["doctor"], "date_from": day.isoformat(), "date_to": day.isoformat(), "time_from": "10:00:00", "time_to": "10:30:00"}
    first_entry = client.post("/api/waitlist/entries", json=waitlist, headers=first_patient)
    second_entry = client.post("/api/waitlist/entries", json=waitlist, headers=second_patient)
    assert first_entry.status_code == second_entry.status_code == 201
    assert first_entry.json()["position"] < second_entry.json()["position"]
    assert client.post(f"/api/appointments/{booked.json()['id']}/cancel", json={}, headers=first_patient).status_code == 200
    first_offer = client.get("/api/waitlist/offers", headers=first_patient).json()[0]
    declined = client.post(f"/api/waitlist/offers/{first_offer['id']}/respond", json={"accept": False}, headers=first_patient)
    assert declined.status_code == 200 and declined.json()["status"] == "declined"
    next_offer = client.get("/api/waitlist/offers", headers=second_patient).json()
    assert len(next_offer) == 1 and next_offer[0]["status"] == "pending"

    # A slot can be taken between offer and response; acceptance must recheck it.
    rebooked = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": slot.isoformat()}, headers=first_patient)
    assert rebooked.status_code == 201
    lost = client.post(f"/api/waitlist/offers/{next_offer[0]['id']}/respond", json={"accept": True}, headers=second_patient)
    assert lost.status_code == 200 and lost.json()["status"] == "lost_slot"


def test_expired_offer_is_persisted_and_advances_fifo_queue(client):
    first_patient = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=38)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    slot = datetime.combine(day, time(11), tzinfo=ZoneInfo("Africa/Cairo"))
    booked = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": slot.isoformat()}, headers=first_patient)
    assert booked.status_code == 201
    other = client.post("/api/auth/register", json={"full_name": "Third Patient", "email": "third@example.com", "phone": "+201000000098", "password": "ThirdPassword#123"})
    assert other.status_code == 201
    second_patient = login(client, "third@example.com", "ThirdPassword#123")
    constraints = {"doctor_id": client.test_ids["doctor"], "date_from": day.isoformat(), "date_to": day.isoformat(), "time_from": "11:00:00", "time_to": "11:30:00"}
    first_entry = client.post("/api/waitlist/entries", json=constraints, headers=first_patient)
    second_entry = client.post("/api/waitlist/entries", json=constraints, headers=second_patient)
    assert first_entry.status_code == second_entry.status_code == 201
    assert client.post(f"/api/appointments/{booked.json()['id']}/cancel", json={}, headers=first_patient).status_code == 200
    first_offer = client.get("/api/waitlist/offers", headers=first_patient).json()[0]

    with client.test_session_factory() as db:
        db.query(SlotOffer).filter_by(id=first_offer["id"]).update({"expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)})
        db.commit()
        assert WaitlistService.expire_due(db) == 1
        assert db.get(SlotOffer, first_offer["id"]).status == "expired"
        assert db.get(WaitlistEntry, first_entry.json()["id"]).status == "active"

    next_offer = client.get("/api/waitlist/offers", headers=second_patient).json()
    assert len(next_offer) == 1 and next_offer[0]["status"] == "pending"
