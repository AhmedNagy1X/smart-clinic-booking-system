from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db
from app.models.entities import MedicalHistory, User
from app.services.records import PatientRecordService

router = APIRouter(prefix="/api/patients", tags=["S2 Patient Record"])


@router.get("/{patient_id}/history")
def history(patient_id: str, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role not in {"patient", "doctor"}:
        raise HTTPException(403, "Not permitted to view medical history")
    if actor.role == "patient" and patient_id != actor.id:
        raise HTTPException(404, "Medical history not found")
    rows = PatientRecordService().history_for(db, patient_id, actor.id, actor.role)
    if not rows and actor.role != "patient" and actor.id != patient_id:
        # Avoid distinguishing an unknown patient from a patient whose record is not accessible.
        raise HTTPException(404, "Medical history not found")
    db.commit()
    return [{"id": x.id, "title": x.title, "details": x.details, "recorded_at": x.recorded_at.isoformat()} for x in rows]


@router.get("")
def patients(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "clinic_admin":
        raise HTTPException(403, "Administrator access required")
    return [{"id": u.id, "name": u.full_name, "email": u.email, "phone": u.phone, "active": u.active} for u in db.query(User).filter_by(role="patient").order_by(User.full_name).all()]
