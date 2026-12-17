from datetime import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.security import hash_password
from app.db.session import Base
from app.main import app
from app.models.entities import ClinicHour, DoctorProfile, MedicalHistory, ScheduleRule, Specialty, User


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    with TestingSession() as db:
        admin = User(email="admin@example.com", password_hash=hash_password("AdminPassword#123"), role="clinic_admin", full_name="Test Admin")
        patient = User(email="patient@example.com", password_hash=hash_password("PatientPassword#123"), role="patient", full_name="Test Patient")
        doctor_user = User(email="doctor@example.com", password_hash=hash_password("DoctorPassword#123"), role="doctor", full_name="Test Doctor")
        staff = User(email="staff@example.com", password_hash=hash_password("StaffPassword#123"), role="clinic_staff", full_name="Test Staff")
        db.add_all([admin, patient, doctor_user, staff])
        db.flush()
        db.add(MedicalHistory(patient_id=patient.id, title="Recorded history", details="Synthetic test history"))
        specialty = Specialty(name="Family Medicine")
        db.add(specialty)
        db.flush()
        doctor = DoctorProfile(user_id=doctor_user.id, specialty_id=specialty.id, bio="Test care")
        db.add(doctor)
        db.flush()
        for weekday in range(7):
            db.add(ClinicHour(weekday=weekday, open_time=time(0), close_time=time(23, 59), closed=False))
            db.add(ScheduleRule(doctor_id=doctor.id, weekday=weekday, start_time=time(0), end_time=time(23, 30), slot_minutes=30))
        db.commit()
        ids = {"admin": admin.id, "patient": patient.id, "doctor": doctor.id, "staff": staff.id}

    def override_db():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        test_client.test_ids = ids  # type: ignore[attr-defined]
        test_client.test_session_factory = TestingSession  # type: ignore[attr-defined]
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def login(client, email, password):
    result = client.post("/api/auth/login", json={"email": email, "password": password})
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json()['access_token']}"}
