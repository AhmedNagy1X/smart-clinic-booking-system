from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, require_roles
from app.api.schemas import DoctorIn
from app.core.security import hash_password
from app.models.entities import DoctorProfile, Specialty, User
from app.services.catalog import DoctorCatalogService
from app.services.audit import AuditService

router = APIRouter(prefix="/api", tags=["S3 Doctor Catalog", "S5 Availability"])


@router.get("/specialties")
def specialties(db: Session = Depends(get_db), actor: User = Depends(current_user)):
    return [{"id": x.id, "name": x.name} for x in db.query(Specialty).filter_by(active=True).order_by(Specialty.name).all()]


@router.get("/doctors")
def doctors(q: str | None = None, specialty_id: str | None = None, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    return DoctorCatalogService.search(db, q, specialty_id)


@router.get("/doctors/{doctor_id}")
def doctor_detail(doctor_id: str, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    doctor = db.get(DoctorProfile, doctor_id)
    if not doctor or not doctor.active:
        raise HTTPException(404, "Doctor not found")
    return {"id": doctor.id, "name": doctor.user.full_name, "phone": doctor.user.phone, "email": doctor.user.email, "specialty": doctor.specialty.name, "specialty_id": doctor.specialty_id, "bio": doctor.bio, "room": doctor.room}


@router.get("/doctors/{doctor_id}/availability")
def availability(doctor_id: str, from_date: str, to_date: str, db: Session = Depends(get_db), actor: User = Depends(current_user)):
    from datetime import date
    from app.services.availability import SlotAvailabilityService
    try:
        slots = SlotAvailabilityService().available(db, doctor_id, date.fromisoformat(from_date), date.fromisoformat(to_date))
    except ValueError as exc:
        raise HTTPException(422, "Dates must use ISO YYYY-MM-DD") from exc
    return [{"starts_at": slot.isoformat()} for slot in slots]


@router.post("/admin/doctors", status_code=201)
def create_doctor(payload: DoctorIn, actor: User = Depends(require_roles("clinic_staff", "clinic_admin")), db: Session = Depends(get_db)):
    specialty = db.get(Specialty, payload.specialty_id)
    if not specialty or not specialty.active:
        raise HTTPException(422, "Select an active specialty")
    email = payload.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "Email is already registered")
    user = User(email=email, password_hash=hash_password(payload.password), role="doctor", full_name=payload.full_name.strip(), phone=payload.phone)
    db.add(user)
    db.flush()
    profile = DoctorProfile(user_id=user.id, specialty_id=specialty.id, bio=payload.bio, room=payload.room)
    db.add(profile)
    db.flush()
    AuditService().record(db, actor.id, "doctor.created", "doctor_profile", profile.id, specialty.name)
    db.commit()
    return {"id": profile.id, "user_id": user.id, "name": user.full_name}


@router.patch("/admin/doctors/{doctor_id}")
def update_doctor(doctor_id: str, payload: dict, actor: User = Depends(require_roles("clinic_staff", "clinic_admin")), db: Session = Depends(get_db)):
    doctor = db.get(DoctorProfile, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found")
    for key in ("bio", "room", "active"):
        if key in payload:
            if key == "active" and not isinstance(payload[key], bool):
                raise HTTPException(422, "Doctor active must be true or false")
            setattr(doctor, key, payload[key])
    if "full_name" in payload:
        full_name = str(payload["full_name"]).strip()
        if not full_name:
            raise HTTPException(422, "Doctor name cannot be empty")
        doctor.user.full_name = full_name
    if "phone" in payload:
        doctor.user.phone = payload["phone"]
    if "specialty_id" in payload:
        specialty = db.get(Specialty, payload["specialty_id"])
        if not specialty or not specialty.active:
            raise HTTPException(422, "Select an active specialty")
        doctor.specialty_id = payload["specialty_id"]
    AuditService().record(db, actor.id, "doctor.updated", "doctor_profile", doctor.id, ",".join(sorted(payload.keys())))
    db.commit()
    return {"id": doctor.id, "active": doctor.active}


@router.post("/admin/specialties", status_code=201)
def add_specialty(payload: dict, actor: User = Depends(require_roles("clinic_staff", "clinic_admin")), db: Session = Depends(get_db)):
    name = str(payload.get("name", "")).strip()
    if not name or db.query(Specialty).filter_by(name=name).first():
        raise HTTPException(422, "A unique specialty name is required")
    row = Specialty(name=name)
    db.add(row)
    db.flush()
    AuditService().record(db, actor.id, "specialty.created", "specialty", row.id, row.name)
    db.commit()
    return {"id": row.id, "name": row.name}


@router.patch("/admin/specialties/{specialty_id}")
def edit_specialty(specialty_id: str, payload: dict, actor: User = Depends(require_roles("clinic_staff", "clinic_admin")), db: Session = Depends(get_db)):
    row = db.get(Specialty, specialty_id)
    if not row:
        raise HTTPException(404, "Specialty not found")
    if payload.get("active") is False and db.query(DoctorProfile).filter_by(specialty_id=row.id, active=True).first():
        raise HTTPException(409, "Reassign active doctors before deactivating this specialty")
    if "name" in payload:
        name = str(payload["name"]).strip()
        if not name:
            raise HTTPException(422, "A non-empty specialty name is required")
        duplicate = db.query(Specialty).filter(Specialty.name == name, Specialty.id != row.id).first()
        if duplicate:
            raise HTTPException(409, "A specialty with that name already exists")
        row.name = name
    if "active" in payload:
        if not isinstance(payload["active"], bool):
            raise HTTPException(422, "Specialty active must be true or false")
        row.active = bool(payload["active"])
    AuditService().record(db, actor.id, "specialty.updated", "specialty", row.id, ",".join(sorted(payload.keys())))
    db.commit()
    return {"id": row.id, "name": row.name, "active": row.active}
