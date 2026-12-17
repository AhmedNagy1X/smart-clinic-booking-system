from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from tests.conftest import login


def future_slot():
    return (datetime.now(timezone.utc) + timedelta(days=30)).replace(hour=10, minute=0, second=0, microsecond=0).isoformat()


def test_booking_double_booking_and_patient_ownership(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    data = {"doctor_id": client.test_ids["doctor"], "starts_at": future_slot()}
    first = client.post("/api/appointments", json=data, headers=headers)
    # If the date is on a weekday the first booking succeeds; if the chosen calendar day is a weekend,
    # move to the next weekday and retry with the returned availability.
    if first.status_code == 409:
        start = datetime.fromisoformat(data["starts_at"])
        for _ in range(8):
            start += timedelta(days=1)
            if start.weekday() < 5:
                break
        data["starts_at"] = start.isoformat()
        first = client.post("/api/appointments", json=data, headers=headers)
    assert first.status_code == 201
    duplicate = client.post("/api/appointments", json=data, headers=headers)
    assert duplicate.status_code == 409
    rows = client.get("/api/appointments", headers=headers).json()
    assert len([a for a in rows if a["id"] == first.json()["id"]]) == 1


def test_cancellation_releases_slot_and_creates_inbox_notice(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    start = datetime.now(timezone.utc) + timedelta(days=30)
    while start.weekday() >= 5:
        start += timedelta(days=1)
    start = start.replace(hour=10, minute=0, second=0, microsecond=0)
    row = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": start.isoformat()}, headers=headers)
    assert row.status_code == 201
    cancelled = client.post(f"/api/appointments/{row.json()['id']}/cancel", json={"reason":"Schedule changed"}, headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    inbox = client.get("/api/notifications", headers=headers).json()
    assert any(n["kind"] == "cancellation" for n in inbox)


def test_waitlist_is_private_and_duplicate_entries_are_rejected(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    today = datetime.now(timezone.utc).date()
    payload = {"doctor_id": client.test_ids["doctor"], "date_from": today.isoformat(), "date_to": (today + timedelta(days=14)).isoformat(), "time_from": "23:30:00", "time_to": "23:59:00"}
    first = client.post("/api/waitlist/entries", json=payload, headers=headers)
    assert first.status_code == 201
    assert client.post("/api/waitlist/entries", json=payload, headers=headers).status_code == 409
    assert client.get("/api/waitlist/entries", headers=headers).json()[0]["id"] == first.json()["id"]
    registered = client.post("/api/auth/register", json={"full_name": "Private Queue Test", "email": "private@example.com", "phone": "+201000000003", "password": "PrivatePassword#123"})
    assert registered.status_code == 201
    other = login(client, "private@example.com", "PrivatePassword#123")
    assert client.get("/api/waitlist/entries", headers=other).json() == []
    assert client.delete(f"/api/waitlist/entries/{first.json()['id']}", headers=other).status_code == 404


def test_reschedule_conflict_keeps_original_slot(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=30)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    original = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    occupied = datetime.combine(day, time(10, 30), tzinfo=ZoneInfo("Africa/Cairo"))
    one = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": original.isoformat()}, headers=headers)
    two = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": occupied.isoformat()}, headers=headers)
    assert one.status_code == two.status_code == 201
    conflict = client.post(f"/api/appointments/{one.json()['id']}/reschedule", json={"starts_at": occupied.isoformat()}, headers=headers)
    assert conflict.status_code == 409
    unchanged = client.get(f"/api/appointments/{one.json()['id']}", headers=headers).json()
    assert unchanged["starts_at"].startswith(original.isoformat()[:16])


def test_cancellation_creates_fifo_offer_and_acceptance_rechecks_slot(client):
    headers = login(client, "patient@example.com", "PatientPassword#123")
    day = date.today() + timedelta(days=30)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    slot = datetime.combine(day, time(10), tzinfo=ZoneInfo("Africa/Cairo"))
    appointment = client.post("/api/appointments", json={"doctor_id": client.test_ids["doctor"], "starts_at": slot.isoformat()}, headers=headers)
    assert appointment.status_code == 201
    constraints = {"doctor_id": client.test_ids["doctor"], "date_from": day.isoformat(), "date_to": day.isoformat(), "time_from": "10:00:00", "time_to": "10:30:00"}
    entry = client.post("/api/waitlist/entries", json=constraints, headers=headers)
    assert entry.status_code == 201
    registered = client.post("/api/auth/register", json={"full_name": "Other Queue Patient", "email": "other-queue@example.com", "phone": "+201000000004", "password": "OtherQueuePassword#123"})
    assert registered.status_code == 201
    other = login(client, "other-queue@example.com", "OtherQueuePassword#123")
    assert client.post(f"/api/appointments/{appointment.json()['id']}/cancel", json={}, headers=headers).status_code == 200
    offers = client.get("/api/waitlist/offers", headers=headers).json()
    assert len(offers) == 1 and offers[0]["status"] == "pending"
    assert client.get("/api/waitlist/offers", headers=other).json() == []
    assert client.post(f"/api/waitlist/offers/{offers[0]['id']}/respond", json={"accept": True}, headers=other).status_code == 404
    accepted = client.post(f"/api/waitlist/offers/{offers[0]['id']}/respond", json={"accept": True}, headers=headers)
    assert accepted.status_code == 200 and accepted.json()["status"] == "accepted"
    replay = client.post(f"/api/waitlist/offers/{offers[0]['id']}/respond", json={"accept": True}, headers=headers)
    assert replay.status_code == 410
    rows = client.get("/api/appointments", headers=headers).json()
    assert len([row for row in rows if row["starts_at"].startswith(slot.isoformat()[:16]) and row["status"] == "confirmed"]) == 1
    admin = login(client, "admin@example.com", "AdminPassword#123")
    report = client.get(f"/api/admin/reports?start={day.isoformat()}T00:00:00&end={day.isoformat()}T23:59:59", headers=admin).json()
    assert report["bookings"] == 2
    assert report["cancellations"] == 1
    assert report["eligible_cancelled_slots"] == 1
    assert report["recovered_appointments"] == 1
    assert report["recovery_rate"] == 1.0
    assert "patient_id" not in report and "email" not in report
