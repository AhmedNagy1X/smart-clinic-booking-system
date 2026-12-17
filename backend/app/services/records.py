from sqlalchemy.orm import Session

from app.models.entities import Appointment, MedicalHistory
from app.services.audit import AuditService


class PatientRecordService:
    """S2: private patient records with audited doctor access."""
    def __init__(self) -> None:
        self.audit = AuditService()

    def history_for(self, db: Session, patient_id: str, actor_id: str, actor_role: str) -> list[MedicalHistory]:
        if actor_role == "doctor":
            # Access is allowed only if this doctor has an appointment relationship with the patient.
            from app.models.entities import DoctorProfile, User
            actor = db.get(User, actor_id)
            doctor_profile = db.query(DoctorProfile).filter_by(user_id=actor_id, active=True).one_or_none()
            if not actor or not doctor_profile or not db.query(Appointment).filter_by(patient_id=patient_id, doctor_id=doctor_profile.id).first():
                return []
        elif actor_id != patient_id:
            return []
        self.audit.record(db, actor_id, "medical_history.view", "patient", patient_id)
        return db.query(MedicalHistory).filter_by(patient_id=patient_id).order_by(MedicalHistory.recorded_at.desc()).all()
