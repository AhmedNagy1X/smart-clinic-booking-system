from app.core.config import settings
from app.models.entities import Appointment, DoctorProfile, MedicalHistory, Notification, User, WaitlistEntry
from app.seed import DEMO_USERS, seed


def test_seed_personalizes_demo_accounts_and_relations_idempotently(client, monkeypatch):
    monkeypatch.setattr(settings, "demo_password", "SafeSeedPassword#123")
    factory = client.test_session_factory
    with factory() as db:
        seed(db)
        first_ids = {email: db.query(User).filter_by(email=email).one().id for email in DEMO_USERS}
        seed(db)

        users = {email: db.query(User).filter_by(email=email).one() for email in DEMO_USERS}
        assert {email: user.id for email, user in users.items()} == first_ids
        assert {user.full_name for user in users.values()} == {
            "Alla Mohamed Ali", "Mohamed Ragab Ali", "Ahmed Mohamed Nagay",
            "Mohamed Yasser", "Mohamed Nasreldeen", "Adham Ahmed",
        }
        assert db.query(Appointment).filter(Appointment.reference.in_(["HC-DEMO001", "HC-DEMO002"])).count() == 2
        assert db.query(Notification).filter(Notification.title == "Demo appointment confirmation").count() == 2
        assert db.query(WaitlistEntry).filter_by(patient_id=users["patient2@harborclinic.example.com"].id).count() == 1
        assert db.query(MedicalHistory).filter(MedicalHistory.details.like("Synthetic record for the CSE251 demonstration.%")).count() == 2
        assert db.query(DoctorProfile).filter(DoctorProfile.user_id.in_([users["doctor@harborclinic.example.com"].id, users["doctor2@harborclinic.example.com"].id])).count() == 2
        assert all(user.phone == "" for user in users.values())
