from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.api.schemas import PolicyIn, StaffIn
from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import Appointment, AuditEvent, ClinicInformation, Notification, ScheduleException, SlotOffer, Specialty, User, WaitlistEntry, WaitlistPolicy
from app.services.audit import AuditService
from app.services.clinic_reporting import ClinicInformationService, ClinicReportingService
from app.services.user_admin import UserAdministrationService

router = APIRouter(prefix="/api/admin", tags=["S9 User Admin", "S10 Clinic and Reporting", "S11 Audit"])


@router.get("/clinic")
def clinic_public(db: Session = Depends(get_db)):
    return ClinicInformationService.get(db)


@router.put("/clinic")
def update_clinic(payload: dict, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    row = db.query(ClinicInformation).first()
    if not row:
        row = ClinicInformation(name=settings.clinic_name, phone=settings.clinic_phone, email=settings.clinic_email)
        db.add(row)
    if "reminder_lead_minutes" in payload and not 15 <= int(payload["reminder_lead_minutes"]) <= 10080:
        raise HTTPException(422, "Reminder lead time must be between 15 minutes and 7 days")
    for key in ("name", "address", "phone", "email", "reminder_lead_minutes"):
        if key in payload:
            setattr(row, key, int(payload[key]) if key == "reminder_lead_minutes" else str(payload[key]).strip())
    row.updated_at = datetime.now(timezone.utc)
    db.flush()
    AuditService().record(db, actor.id, "clinic.information_updated", "clinic_information", row.id)
    db.commit()
    return {"name": row.name, "address": row.address, "phone": row.phone, "email": row.email}


@router.get("/waitlist-policy")
def get_policy(actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    row = db.query(WaitlistPolicy).order_by(WaitlistPolicy.updated_at.desc()).first()
    return {"expiry_minutes": row.expiry_minutes if row else 120, "earliest_match": row.earliest_match if row else True}


@router.put("/waitlist-policy")
def save_policy(payload: PolicyIn, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    row = WaitlistPolicy(expiry_minutes=payload.expiry_minutes, earliest_match=payload.earliest_match, updated_by=actor.id, updated_at=datetime.now(timezone.utc))
    db.add(row)
    db.flush()
    AuditService().record(db, actor.id, "waitlist.policy_changed", "waitlist_policy", row.id, f"expiry={row.expiry_minutes}; FIFO=true")
    db.commit()
    return {"id": row.id, "expiry_minutes": row.expiry_minutes, "earliest_match": row.earliest_match, "saved": True}


@router.post("/users", status_code=201)
def create_user(payload: StaffIn, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    user = UserAdministrationService().create(db, actor, payload.email, payload.password, payload.full_name, payload.phone, payload.role)
    db.commit()
    return {"id": user.id, "email": user.email, "role": user.role}


@router.patch("/users/{user_id}")
def update_user(user_id: str, payload: dict, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    UserAdministrationService().change(db, actor, user, payload.get("role", user.role), bool(payload["active"]) if "active" in payload else None)
    db.commit()
    return {"id": user.id, "role": user.role, "active": user.active}


@router.get("/reports")
def report(start: str, end: str, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    try:
        first = datetime.fromisoformat(start)
        last = datetime.fromisoformat(end)
    except ValueError as exc:
        raise HTTPException(422, "Dates must be ISO formatted") from exc
    if last < first:
        raise HTTPException(422, "End date must not precede start date")
    return {"from": start, "to": end, **ClinicReportingService.report(db, first, last)}


@router.get("/audit")
def audit_events(start: str | None = None, actor_id: str | None = None, event_type: str | None = None, actor: User = Depends(require_roles("clinic_admin")), db: Session = Depends(get_db)):
    query = db.query(AuditEvent)
    if start:
        try:
            query = query.filter(AuditEvent.created_at >= datetime.fromisoformat(start))
        except ValueError as exc:
            raise HTTPException(422, "Invalid timestamp") from exc
    if actor_id:
        query = query.filter(AuditEvent.actor_id == actor_id)
    if event_type:
        query = query.filter(AuditEvent.event_type.ilike(f"%{event_type}%"))
    rows = query.order_by(AuditEvent.created_at.desc()).limit(500).all()
    return [{"id": r.id, "actor_id": r.actor_id, "actor_name": db.get(User, r.actor_id).full_name if db.get(User, r.actor_id) else "", "event_type": r.event_type, "record_type": r.record_type, "record_id": r.record_id, "details": r.details, "created_at": r.created_at.isoformat()} for r in rows]
