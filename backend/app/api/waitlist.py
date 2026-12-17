from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db
from app.api.schemas import WaitlistIn
from app.models.entities import DoctorProfile, SlotOffer, User, WaitlistEntry
from app.services.waitlist import WaitlistService

router = APIRouter(prefix="/api/waitlist", tags=["S12 Waitlist"])
service = WaitlistService()


def entry_json(db: Session, row: WaitlistEntry) -> dict:
    doctor = db.get(DoctorProfile, row.doctor_id)
    offer = db.query(SlotOffer).filter_by(waitlist_entry_id=row.id).order_by(SlotOffer.expires_at.desc()).first()
    return {"id": row.id, "doctor_id": row.doctor_id, "doctor_name": doctor.user.full_name if doctor else "", "specialty": doctor.specialty.name if doctor else "", "date_from": row.date_from.isoformat(), "date_to": row.date_to.isoformat(), "time_from": row.time_from.isoformat() if row.time_from else None, "time_to": row.time_to.isoformat() if row.time_to else None, "status": row.status, "position": row.position, "created_at": row.created_at.isoformat(), "offer": offer_json(db, offer) if offer else None}


def offer_json(db: Session, offer: SlotOffer) -> dict:
    entry = db.get(WaitlistEntry, offer.waitlist_entry_id)
    doctor = db.get(DoctorProfile, entry.doctor_id) if entry else None
    return {"id": offer.id, "entry_id": offer.waitlist_entry_id, "doctor_name": doctor.user.full_name if doctor else "", "slot": offer.offered_slot.isoformat(), "expires_at": offer.expires_at.isoformat(), "status": offer.status}


@router.post("/entries", status_code=201)
def enroll(payload: WaitlistIn, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "patient":
        raise HTTPException(403, "Only patients may join the waitlist")
    return entry_json(db, service.enroll(db, actor.id, payload.doctor_id, payload.date_from, payload.date_to, payload.time_from, payload.time_to))


@router.get("/entries")
def my_entries(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role == "patient":
        rows = db.query(WaitlistEntry).filter_by(patient_id=actor.id).order_by(WaitlistEntry.created_at.desc()).all()
    elif actor.role in {"clinic_staff", "clinic_admin"}:
        rows = db.query(WaitlistEntry).order_by(WaitlistEntry.created_at.desc()).limit(500).all()
    else:
        raise HTTPException(403, "Not permitted")
    return [entry_json(db, row) for row in rows]


@router.delete("/entries/{entry_id}")
def leave(entry_id: str, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    entry = db.get(WaitlistEntry, entry_id)
    if not entry or entry.patient_id != actor.id:
        raise HTTPException(404, "Waitlist entry not found")
    if entry.status in {"matched", "left"}:
        raise HTTPException(409, "This waitlist entry is already closed")
    pending = db.query(SlotOffer).filter_by(waitlist_entry_id=entry.id, status="pending").first()
    if pending:
        pending.status = "withdrawn"
    entry.status = "left"
    db.commit()
    return {"message": "You left the waitlist"}


@router.get("/offers")
def my_offers(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "patient":
        raise HTTPException(403, "Not permitted")
    rows = db.query(SlotOffer).join(WaitlistEntry).filter(WaitlistEntry.patient_id == actor.id).order_by(SlotOffer.expires_at.desc()).all()
    return [offer_json(db, o) for o in rows]


@router.post("/offers/{offer_id}/respond")
def respond(offer_id: str, payload: dict, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "patient":
        raise HTTPException(403, "Only patients may respond to offers")
    offer = db.execute(select(SlotOffer).where(SlotOffer.id == offer_id).with_for_update()).scalar_one_or_none()
    if not offer:
        raise HTTPException(404, "Offer not found")
    result = service.respond(db, actor.id, offer, bool(payload.get("accept", False)))
    return offer_json(db, result)
