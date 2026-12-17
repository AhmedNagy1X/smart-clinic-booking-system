from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Appointment, ClinicInformation, SlotOffer, WaitlistEntry


class ClinicInformationService:
    """S10 public clinic details, read by patient-facing views."""
    @staticmethod
    def get(db: Session) -> dict:
        row = db.query(ClinicInformation).first()
        return {"name": row.name if row else settings.clinic_name, "address": row.address if row else "", "phone": row.phone if row else settings.clinic_phone, "email": row.email if row else settings.clinic_email, "reminder_lead_minutes": row.reminder_lead_minutes if row else 1440}


class ClinicReportingService:
    """S10 reports use persisted appointment, offer and waitlist records only."""
    @staticmethod
    def report(db: Session, start: datetime, end: datetime) -> dict:
        appointments = db.query(Appointment).filter(Appointment.starts_at >= start, Appointment.starts_at <= end).all()
        statuses = {status: sum(1 for row in appointments if row.status == status) for status in ("confirmed", "cancelled", "attended", "missed")}
        offers = db.query(SlotOffer).join(Appointment, SlotOffer.appointment_id == Appointment.id).filter(Appointment.starts_at >= start, Appointment.starts_at <= end).all()
        cairo = ZoneInfo("Africa/Cairo")
        eligible = 0
        for appointment in appointments:
            if appointment.status != "cancelled":
                continue
            slot = appointment.starts_at.astimezone(cairo) if appointment.starts_at.tzinfo else appointment.starts_at.replace(tzinfo=cairo)
            candidates = db.query(WaitlistEntry).filter(
                WaitlistEntry.doctor_id == appointment.doctor_id,
                WaitlistEntry.status.in_(("active", "offered", "matched")),
                WaitlistEntry.date_from <= slot.date(),
                WaitlistEntry.date_to >= slot.date(),
            ).all()
            if any((not entry.time_from or slot.timetz().replace(tzinfo=None) >= entry.time_from) and (not entry.time_to or slot.timetz().replace(tzinfo=None) < entry.time_to) for entry in candidates):
                eligible += 1
        recovered = sum(1 for offer in offers if offer.status == "accepted")
        return {"bookings": len(appointments), "cancellations": statuses["cancelled"], "no_shows": statuses["missed"], "eligible_cancelled_slots": eligible, "offers": len(offers), "responses": sum(1 for offer in offers if offer.status in {"accepted", "declined", "expired", "lost_slot"}), "recovered_appointments": recovered, "recovery_rate": round(recovered / eligible, 4) if eligible else 0.0, "statuses": statuses}
