from tests.conftest import login
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def test_registration_duplicate_and_generic_login_failure(client):
    payload = {"full_name": "New Patient", "email": "new@example.com", "phone": "+201000000000", "password": "SecurePass#2026"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409
    failed = client.post("/api/auth/login", json={"email": payload["email"], "password": "wrong"})
    assert failed.status_code == 401
    assert "incorrect" in failed.json()["detail"].lower()


def test_patient_cannot_view_another_patient_history(client):
    patient_headers = login(client, "patient@example.com", "PatientPassword#123")
    result = client.get(f"/api/patients/{client.test_ids['admin']}/history", headers=patient_headers)
    assert result.status_code == 404


def test_admin_endpoints_reject_patient(client):
    patient_headers = login(client, "patient@example.com", "PatientPassword#123")
    assert client.get("/api/admin/audit", headers=patient_headers).status_code == 403
    assert client.get("/api/admin/waitlist-policy", headers=patient_headers).status_code == 403


def test_logout_revokes_current_session(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_doctor_history_requires_appointment_relationship(client):
    patient_headers = login(client, "patient@example.com", "PatientPassword#123")
    doctor_headers = login(client, "doctor@example.com", "DoctorPassword#123")
    day = date.today() + timedelta(days=32)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    slot = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo")).isoformat()
    booking = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": slot}, headers=patient_headers)
    assert booking.status_code == 201
    assert client.get(f"/api/patients/{client.test_ids['patient']}/history", headers=doctor_headers).status_code == 200
    stranger = client.post("/api/auth/register", json={"full_name":"Other Patient","email":"other@example.com","phone":"+201000000002","password":"OtherPassword#123"})
    assert stranger.status_code == 201
    other_id = stranger.json()["id"]
    assert client.get(f"/api/patients/{other_id}/history", headers=doctor_headers).status_code == 404


def test_doctor_cannot_book_and_staff_cannot_read_admin_reports(client):
    doctor_headers = login(client, "doctor@example.com", "DoctorPassword#123")
    start = (datetime.now(ZoneInfo("Africa/Cairo")) + timedelta(days=30)).replace(hour=10, minute=0, second=0, microsecond=0)
    assert client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": start.isoformat()}, headers=doctor_headers).status_code == 403
    staff_headers = login(client, "staff@example.com", "StaffPassword#123")
    assert client.get("/api/admin/audit", headers=staff_headers).status_code == 403
    assert client.get("/api/admin/waitlist-policy", headers=staff_headers).status_code == 403
