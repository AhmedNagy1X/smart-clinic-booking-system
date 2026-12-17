from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db
from app.api.schemas import BookingIn, CancelIn, RescheduleIn
from app.models.entities import Appointment, DoctorProfile, User
from app.services.appointments import AppointmentService

router = APIRouter(prefix="/api/appointments", tags=["S6 Appointment"])
service = AppointmentService()


def serialize(db: Session, row: Appointment) -> dict:
    patient = db.get(User, row.patient_id)
    doctor = db.get(DoctorProfile, row.doctor_id)
    return {"id": row.id, "reference": row.reference, "patient_id": row.patient_id, "patient_name": patient.full_name if patient else "", "doctor_id": row.doctor_id, "doctor_name": doctor.user.full_name if doctor else "", "specialty": doctor.specialty.name if doctor else "", "starts_at": row.starts_at.isoformat(), "status": row.status, "outcome": row.outcome, "cancellation_reason": row.cancellation_reason}


@router.get("")
def list_appointments(status: str | None = None, from_date: str | None = None, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    query = db.query(Appointment)
    if actor.role == "patient":
        query = query.filter(Appointment.patient_id == actor.id)
    elif actor.role == "doctor":
        profile = db.query(DoctorProfile).filter_by(user_id=actor.id).one_or_none()
        if not profile:
            return []
        query = query.filter(Appointment.doctor_id == profile.id)
    elif actor.role not in {"clinic_staff", "clinic_admin"}:
        raise HTTPException(403, "Not permitted")
    if status:
        query = query.filter(Appointment.status == status)
    if from_date:
        try:
            query = query.filter(Appointment.starts_at >= datetime.fromisoformat(from_date))
        except ValueError as exc:
            raise HTTPException(422, "Invalid date") from exc
    rows = query.order_by(Appointment.starts_at).limit(500).all()
    return [serialize(db, a) for a in rows]


@router.post("", status_code=201)
def book(payload: BookingIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    return serialize(db, service.book(db, actor, payload.doctor_id, payload.starts_at))


@router.get("/{appointment_id}")
def detail(appointment_id: str, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Appointment, appointment_id)
    if not row or (actor.role == "patient" and row.patient_id != actor.id):
        raise HTTPException(404, "Appointment not found")
    if actor.role == "doctor":
        profile = db.query(DoctorProfile).filter_by(user_id=actor.id).one_or_none()
        if not profile or row.doctor_id != profile.id:
            raise HTTPException(404, "Appointment not found")
    return serialize(db, row)


@router.post("/{appointment_id}/cancel")
def cancel(appointment_id: str, payload: CancelIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Appointment, appointment_id)
    if not row:
        raise HTTPException(404, "Appointment not found")
    return serialize(db, service.cancel(db, actor, row, payload.reason))


@router.post("/{appointment_id}/reschedule")
def reschedule(appointment_id: str, payload: RescheduleIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Appointment, appointment_id)
    if not row:
        raise HTTPException(404, "Appointment not found")
    return serialize(db, service.reschedule(db, actor, row, payload.starts_at))


@router.post("/{appointment_id}/outcome")
def outcome(appointment_id: str, payload: dict, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Appointment, appointment_id)
    if not row:
        raise HTTPException(404, "Appointment not found")
    return serialize(db, service.record_outcome(db, actor, row, str(payload.get("outcome", ""))))
