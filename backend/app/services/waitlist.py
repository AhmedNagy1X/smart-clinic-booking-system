from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entities import Appointment, DoctorProfile, Notification, SlotOffer, WaitlistEntry, WaitlistPolicy
from app.services.audit import AuditService
from app.services.notifications import DevelopmentNotificationGateway
from app.services.availability import SlotAvailabilityService


class WaitlistService:
    """S12: FIFO waitlist enrollment, matching, expiry and offer response."""
    def __init__(self) -> None:
        self.audit = AuditService()
        self.gateway = DevelopmentNotificationGateway()

    def enroll(self, db: Session, patient_id: str, doctor_id: str, date_from, date_to, time_from=None, time_to=None) -> WaitlistEntry:
        if date_from > date_to:
            raise HTTPException(422, "End date must be on or after start date")
        if (date_to - date_from).days > 90:
            raise HTTPException(422, "Waitlist date range cannot exceed 90 days")
        slots = SlotAvailabilityService().available(db, doctor_id, date_from, date_to)
        if any((time_from is None or slot.timetz().replace(tzinfo=None) >= time_from) and (time_to is None or slot.timetz().replace(tzinfo=None) < time_to) for slot in slots):
            raise HTTPException(409, "Matching appointment times are available; book one before joining the waitlist")
        duplicate = db.query(WaitlistEntry).filter_by(patient_id=patient_id, doctor_id=doctor_id, date_from=date_from, date_to=date_to, time_from=time_from, time_to=time_to, status="active").first()
        if duplicate:
            raise HTTPException(409, "An active matching waitlist request already exists")
        position = (db.query(func.max(WaitlistEntry.position)).filter_by(doctor_id=doctor_id).scalar() or 0) + 1
        entry = WaitlistEntry(patient_id=patient_id, doctor_id=doctor_id, date_from=date_from, date_to=date_to, time_from=time_from, time_to=time_to, position=position)
        db.add(entry)
        db.flush()
        self.audit.record(db, patient_id, "waitlist.enrolled", "waitlist_entry", entry.id)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def expire_due(db: Session) -> int:
        now = datetime.now(timezone.utc)
        pending = db.query(SlotOffer).filter(SlotOffer.status == "pending", SlotOffer.expires_at <= now).all()
        count = 0
        service = WaitlistService()
        for offer in pending:
            offer.status = "expired"
            offer.responded_at = now
            entry = db.get(WaitlistEntry, offer.waitlist_entry_id)
            if entry:
                entry.status = "active"
                # Persist the state transition before the next-candidate query so it
                # cannot observe the old pending offer or inactive queue entry.
                db.flush()
                service.offer_next(db, db.get(Appointment, offer.appointment_id), after_position=entry.position)
            count += 1
        if count:
            db.commit()
        return count

    def offer_next(self, db: Session, cancelled: Appointment, after_position: int = 0) -> SlotOffer | None:
        if not cancelled:
            return None
        slot = cancelled.starts_at
        local_slot = slot.astimezone(ZoneInfo("Africa/Cairo")) if slot.tzinfo else slot.replace(tzinfo=ZoneInfo("Africa/Cairo"))
        local_day = local_slot.date()
        local_time = local_slot.timetz().replace(tzinfo=None)
        candidates = db.query(WaitlistEntry).filter(
            WaitlistEntry.doctor_id == cancelled.doctor_id,
            WaitlistEntry.status == "active",
            WaitlistEntry.position > after_position,
            WaitlistEntry.date_from <= local_day,
            WaitlistEntry.date_to >= local_day,
        ).order_by(WaitlistEntry.position, WaitlistEntry.created_at).all()
        policy = db.query(WaitlistPolicy).order_by(WaitlistPolicy.updated_at.desc()).first()
        expiry_minutes = policy.expiry_minutes if policy else 120
        for entry in candidates:
            if entry.time_from and local_time < entry.time_from or entry.time_to and local_time >= entry.time_to:
                continue
            if db.query(SlotOffer).filter_by(appointment_id=cancelled.id, status="pending").first():
                return None
            expires = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)
            offer = SlotOffer(waitlist_entry_id=entry.id, appointment_id=cancelled.id, offered_slot=slot, expires_at=expires)
            db.add(offer)
            db.flush()
            entry.status = "offered"
            self.gateway.deliver(db, entry.patient_id, "slot_offer", "A clinic slot opened", f"A slot is available for {slot.isoformat()}. Offer expires {expires.isoformat()}.", cancelled.id)
            self.audit.record(db, entry.patient_id, "waitlist.offer_created", "slot_offer", offer.id)
            return offer
        return None

    def respond(self, db: Session, actor_id: str, offer: SlotOffer, accept: bool) -> SlotOffer:
        entry = db.get(WaitlistEntry, offer.waitlist_entry_id)
        if not entry or entry.patient_id != actor_id:
            raise HTTPException(404, "Offer not found")
        expiry = offer.expires_at.replace(tzinfo=timezone.utc) if offer.expires_at.tzinfo is None else offer.expires_at.astimezone(timezone.utc)
        if offer.status != "pending" or expiry <= datetime.now(timezone.utc):
            if offer.status == "pending":
                offer.status = "expired"
                entry.status = "active"
                self.offer_next(db, db.get(Appointment, offer.appointment_id), after_position=entry.position)
                db.commit()
            raise HTTPException(410, "This offer has expired")
        cancelled = db.get(Appointment, offer.appointment_id)
        if not accept:
            offer.status = "declined"
            offer.responded_at = datetime.now(timezone.utc)
            entry.status = "active"
            db.flush()
            self.offer_next(db, cancelled, after_position=entry.position)
        else:
            # A fresh availability query is required; create a single appointment if still free.
            from app.services.appointments import AppointmentService
            svc = AppointmentService()
            if not cancelled or not svc._is_available(db, cancelled.doctor_id, offer.offered_slot):
                offer.status = "lost_slot"
                offer.responded_at = datetime.now(timezone.utc)
                entry.status = "active"
                db.flush()
                self.offer_next(db, cancelled, after_position=entry.position)
            else:
                from uuid import uuid4
                appointment = Appointment(reference=f"HC-{uuid4().hex[:8].upper()}", patient_id=actor_id, doctor_id=entry.doctor_id, starts_at=offer.offered_slot, status="confirmed")
                db.add(appointment)
                try:
                    db.flush()
                except IntegrityError as exc:
                    db.rollback()
                    raise HTTPException(409, "The offered slot was booked by another request") from exc
                offer.status = "accepted"
                offer.responded_at = datetime.now(timezone.utc)
                entry.status = "matched"
                self.gateway.deliver(db, actor_id, "booking_confirmation", "Waitlist offer accepted", f"Confirmed for {offer.offered_slot.isoformat()}.", appointment.id)
        self.audit.record(db, actor_id, "waitlist.offer_response", "slot_offer", offer.id, offer.status)
        db.commit()
        db.refresh(offer)
        return offer
