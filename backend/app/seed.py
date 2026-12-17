from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.entities import Appointment, ClinicHour, ClinicInformation, DoctorProfile, MedicalHistory, Notification, NotificationPreference, ScheduleRule, Specialty, User, WaitlistEntry, WaitlistPolicy

DEMO_USERS = {
    "admin@harborclinic.example.com": ("clinic_admin", "Alla Mohamed Ali", ""),
    "staff@harborclinic.example.com": ("clinic_staff", "Mohamed Ragab Ali", ""),
    "patient@harborclinic.example.com": ("patient", "Mohamed Nasreldeen", ""),
    "patient2@harborclinic.example.com": ("patient", "Adham Ahmed", ""),
    "doctor@harborclinic.example.com": ("doctor", "Ahmed Mohamed Nagay", ""),
    "doctor2@harborclinic.example.com": ("doctor", "Mohamed Yasser", ""),
}


def seed(db: Session) -> None:
    demo_password = settings.demo_password
    if not demo_password:
        raise RuntimeError("Set DEMO_PASSWORD in the environment before seeding demo accounts")
    # Earlier development seed addresses are upgraded in place for EmailStr-compatible demo logins.
    legacy = {
        "admin@harborclinic.demo": "admin@harborclinic.example.com",
        "staff@harborclinic.demo": "staff@harborclinic.example.com",
        "patient@harborclinic.demo": "patient@harborclinic.example.com",
        "doctor@harborclinic.demo": "doctor@harborclinic.example.com",
        "doctor2@harborclinic.demo": "doctor2@harborclinic.example.com",
    }
    for old, new in legacy.items():
        account = db.query(User).filter_by(email=old).one_or_none()
        if account and not db.query(User).filter_by(email=new).first():
            account.email = new
    db.flush()

    users: dict[str, User] = {}
    for email, (role, name, phone) in DEMO_USERS.items():
        user = db.query(User).filter_by(email=email).one_or_none()
        if not user:
            user = User(email=email, password_hash=hash_password(demo_password), role=role, full_name=name, phone=phone)
            db.add(user)
            db.flush()
        else:
            # Keep demo identities aligned on each startup without rotating credentials
            # or changing account IDs referenced by existing synthetic records.
            user.role = role
            user.full_name = name
            user.phone = phone
        users[email] = user

    specialties: dict[str, Specialty] = {}
    for name in ("Family Medicine", "Pediatrics"):
        specialty = db.query(Specialty).filter_by(name=name).one_or_none()
        if not specialty:
            specialty = Specialty(name=name)
            db.add(specialty)
            db.flush()
        specialties[name] = specialty

    doctor_specs = {
        "doctor@harborclinic.example.com": ("Family Medicine", "Synthetic CSE251 demonstration provider profile.", "Room 3"),
        "doctor2@harborclinic.example.com": ("Pediatrics", "Synthetic CSE251 demonstration provider profile.", "Room 5"),
    }
    doctors: list[DoctorProfile] = []
    for email, (specialty_name, bio, room) in doctor_specs.items():
        profile = db.query(DoctorProfile).filter_by(user_id=users[email].id).one_or_none()
        if not profile:
            profile = DoctorProfile(user_id=users[email].id, specialty_id=specialties[specialty_name].id, bio=bio, room=room)
            db.add(profile)
            db.flush()
        else:
            profile.specialty_id = specialties[specialty_name].id
            profile.bio = bio
            profile.room = room
        doctors.append(profile)

    for user in users.values():
        if not db.query(NotificationPreference).filter_by(user_id=user.id).first():
            db.add(NotificationPreference(user_id=user.id))
    for weekday in range(5):
        if not db.query(ClinicHour).filter_by(weekday=weekday).first():
            db.add(ClinicHour(weekday=weekday, open_time=time(9), close_time=time(17), closed=False))
        for profile in doctors:
            if not db.query(ScheduleRule).filter_by(doctor_id=profile.id, weekday=weekday, start_time=time(9), end_time=time(17)).first():
                db.add(ScheduleRule(doctor_id=profile.id, weekday=weekday, start_time=time(9), end_time=time(17), slot_minutes=30))

    today = date.today()
    next_weekday = today + timedelta(days=(0 - today.weekday()) % 7 + 1)
    demo_appointments = (
        ("HC-DEMO001", "patient@harborclinic.example.com", doctors[0], datetime.combine(next_weekday, time(10), tzinfo=timezone.utc)),
        ("HC-DEMO002", "patient2@harborclinic.example.com", doctors[1], datetime.combine(next_weekday, time(10, 30), tzinfo=timezone.utc)),
    )
    for reference, patient_email, doctor, slot in demo_appointments:
        appointment = db.query(Appointment).filter_by(reference=reference).one_or_none()
        if not appointment:
            appointment = Appointment(reference=reference, patient_id=users[patient_email].id, doctor_id=doctor.id, starts_at=slot, status="confirmed")
            db.add(appointment)
            db.flush()
        else:
            appointment.patient_id = users[patient_email].id
            appointment.doctor_id = doctor.id
        confirmation = db.query(Notification).filter_by(appointment_id=appointment.id, kind="booking_confirmation").first()
        message = f"Synthetic CSE251 demo appointment for {users[patient_email].full_name} with {doctor.user.full_name}. No real clinical information."
        if not confirmation:
            db.add(Notification(user_id=users[patient_email].id, appointment_id=appointment.id, kind="booking_confirmation", title="Demo appointment confirmation", body=message, delivery_status="in_app"))
        else:
            confirmation.user_id = users[patient_email].id
            confirmation.title = "Demo appointment confirmation"
            confirmation.body = message

    for old_title in ("Allergy note", "Demo medical-history entry"):
        history = db.query(MedicalHistory).filter_by(patient_id=users["patient@harborclinic.example.com"].id, title=old_title).first()
        if history:
            history.title = "Demo medical-history entry"
            history.details = "Synthetic record for the CSE251 demonstration. No real clinical information."
    for patient_email in ("patient@harborclinic.example.com", "patient2@harborclinic.example.com"):
        patient_id = users[patient_email].id
        if not db.query(MedicalHistory).filter_by(patient_id=patient_id, title="Demo medical-history entry").first():
            db.add(MedicalHistory(patient_id=patient_id, title="Demo medical-history entry", details="Synthetic record for the CSE251 demonstration. No real clinical information."))

    # A sample queue request is tied to the already booked demo slot, so it does not
    # bypass the waitlist service's final availability rule or create an offer.
    queue_date = next_weekday
    queue_time = time(12)  # 12:00 Cairo is the seeded doctor's 10:00 UTC appointment.
    queue_entry = db.query(WaitlistEntry).filter_by(
        patient_id=users["patient2@harborclinic.example.com"].id,
        doctor_id=doctors[0].id,
        date_from=queue_date,
        date_to=queue_date,
        time_from=queue_time,
        time_to=time(12, 30),
    ).first()
    if not queue_entry:
        position = (db.query(WaitlistEntry.position).filter_by(doctor_id=doctors[0].id).order_by(WaitlistEntry.position.desc()).first() or (0,))[0] + 1
        db.add(WaitlistEntry(patient_id=users["patient2@harborclinic.example.com"].id, doctor_id=doctors[0].id, date_from=queue_date, date_to=queue_date, time_from=queue_time, time_to=time(12, 30), position=position))
    if not db.query(ClinicInformation).first():
        db.add(ClinicInformation(name=settings.clinic_name, address="12 Marina Walk, Alexandria", phone=settings.clinic_phone, email=settings.clinic_email, reminder_lead_minutes=1440))
    if not db.query(WaitlistPolicy).first():
        db.add(WaitlistPolicy(expiry_minutes=120, earliest_match=True, updated_by=users["admin@harborclinic.example.com"].id))
    db.commit()


if __name__ == "__main__" and settings.seed_demo_data:
    with SessionLocal() as session:
        seed(session)
