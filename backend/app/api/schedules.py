from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, require_roles
from app.api.schemas import ExceptionIn, HoursIn, ScheduleRuleIn
from app.models.entities import ClinicHour, DoctorProfile, ScheduleException, ScheduleRule, User
from app.services.audit import AuditService
from app.services.scheduling import ScheduleService

router = APIRouter(prefix="/api", tags=["S4 Schedule"])


@router.get("/schedule/rules")
def rules(doctor_id: str | None = None, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role == "doctor":
        profile = db.query(DoctorProfile).filter_by(user_id=actor.id).one_or_none()
        doctor_id = profile.id if profile else ""
    if actor.role == "patient":
        raise HTTPException(403, "Schedule management is restricted")
    query = db.query(ScheduleRule)
    if doctor_id:
        query = query.filter_by(doctor_id=doctor_id)
    return [{"id": r.id, "doctor_id": r.doctor_id, "weekday": r.weekday, "start_time": r.start_time.isoformat(), "end_time": r.end_time.isoformat(), "slot_minutes": r.slot_minutes} for r in query.order_by(ScheduleRule.weekday, ScheduleRule.start_time).all()]


@router.post("/doctors/{doctor_id}/schedule/rules", status_code=201)
def add_rule(doctor_id: str, payload: ScheduleRuleIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    doctor = db.get(DoctorProfile, doctor_id)
    if actor.role == "doctor" and (not doctor or doctor.user_id != actor.id):
        raise HTTPException(403, "Doctors may edit only their own schedule")
    if actor.role not in {"doctor", "clinic_staff", "clinic_admin"}:
        raise HTTPException(403, "Not permitted")
    if not doctor or payload.end_time <= payload.start_time:
        raise HTTPException(422, "Schedule period is invalid")
    ScheduleService.validate_period(db, doctor_id, payload.weekday, payload.start_time, payload.end_time)
    row = ScheduleRule(doctor_id=doctor_id, weekday=payload.weekday, start_time=payload.start_time, end_time=payload.end_time, slot_minutes=payload.slot_minutes)
    db.add(row)
    db.commit()
    return {"id": row.id}


@router.delete("/schedule/rules/{rule_id}")
def deactivate_rule(rule_id: str, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(ScheduleRule, rule_id)
    if not row:
        raise HTTPException(404, "Schedule period not found")
    if actor.role == "doctor":
        doctor = db.get(DoctorProfile, row.doctor_id)
        if not doctor or doctor.user_id != actor.id:
            raise HTTPException(403, "Doctors may edit only their own schedule")
    elif actor.role not in {"clinic_staff", "clinic_admin"}:
        raise HTTPException(403, "Not permitted")
    row.active = False
    db.commit()
    return {"message": "Schedule period deactivated"}


@router.post("/schedule/exceptions", status_code=201)
def add_exception(payload: ExceptionIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if payload.ends_at <= payload.starts_at:
        raise HTTPException(422, "Exception end must follow its start")
    if actor.role == "doctor":
        profile = db.query(DoctorProfile).filter_by(user_id=actor.id).one_or_none()
        if not profile or payload.doctor_id not in (None, profile.id) or payload.clinic_wide:
            raise HTTPException(403, "Doctors can record only their own leave")
        doctor_id = profile.id
    elif actor.role in {"clinic_staff", "clinic_admin"}:
        doctor_id = payload.doctor_id
    else:
        raise HTTPException(403, "Not permitted")
    if payload.clinic_wide and actor.role not in {"clinic_admin", "clinic_staff"}:
        raise HTTPException(403, "Clinic closure access is restricted to clinic staff")
    clinic_wide = payload.clinic_wide or (doctor_id is None and actor.role in {"clinic_admin", "clinic_staff"})
    row = ScheduleException(doctor_id=doctor_id, starts_at=payload.starts_at, ends_at=payload.ends_at, reason=payload.reason, clinic_wide=clinic_wide, created_by=actor.id)
    db.add(row)
    db.flush()
    affected = db.query(__import__("app.models.entities", fromlist=["Appointment"]).Appointment).filter(
        __import__("app.models.entities", fromlist=["Appointment"]).Appointment.status == "confirmed",
        __import__("app.models.entities", fromlist=["Appointment"]).Appointment.starts_at >= payload.starts_at,
        __import__("app.models.entities", fromlist=["Appointment"]).Appointment.starts_at < payload.ends_at,
    )
    if doctor_id:
        affected = affected.filter(__import__("app.models.entities", fromlist=["Appointment"]).Appointment.doctor_id == doctor_id)
    affected_rows = affected.all()
    AuditService().record(db, actor.id, "schedule.exception_created", "schedule_exception", row.id, f"affected appointments: {len(affected_rows)}")
    db.commit()
    return {"id": row.id, "affected_appointments": [{"id": a.id, "reference": a.reference} for a in affected_rows]}


@router.get("/admin/clinic-hours")
def get_hours(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"weekday": h.weekday, "open_time": h.open_time.isoformat(), "close_time": h.close_time.isoformat(), "closed": h.closed} for h in db.query(ClinicHour).order_by(ClinicHour.weekday).all()]


@router.put("/admin/clinic-hours")
def set_hours(payload: HoursIn, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    row = ScheduleService.replace_hours(db, payload.weekday, payload.open_time, payload.close_time, payload.closed)
    db.commit()
    return {"weekday": row.weekday, "open_time": row.open_time.isoformat(), "close_time": row.close_time.isoformat(), "closed": row.closed}
