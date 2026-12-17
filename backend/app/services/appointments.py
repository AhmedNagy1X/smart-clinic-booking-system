from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import Appointment, DoctorProfile, ScheduleException, User
from app.services.availability import SlotAvailabilityService
from app.services.audit import AuditService
from app.services.notifications import DevelopmentNotificationGateway


class AppointmentService:
    """S6: transactional booking, cancellation, rescheduling and outcomes."""
    def __init__(self) -> None:
        self.availability = SlotAvailabilityService()
        self.audit = AuditService()
        self.gateway = DevelopmentNotificationGateway()

    @staticmethod
    def _reference() -> str:
        return f"HC-{uuid4().hex[:8].upper()}"

    @staticmethod
    def _utc(value: datetime) -> datetime:
        local_zone = ZoneInfo("Africa/Cairo")
        return value.replace(tzinfo=local_zone).astimezone(timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    def _is_available(self, db: Session, doctor_id: str, starts_at: datetime) -> bool:
        cairo = ZoneInfo("Africa/Cairo")
        candidate = starts_at.replace(tzinfo=cairo) if starts_at.tzinfo is None else starts_at.astimezone(cairo)
        local_date = candidate.date()
        return any(abs((slot - candidate).total_seconds()) < 1 for slot in self.availability.available(db, doctor_id, local_date, local_date))

    def book(self, db: Session, patient: User, doctor_id: str, starts_at: datetime) -> Appointment:
        if patient.role != "patient":
            raise HTTPException(403, "Only patients can book appointments")
        if not self._is_available(db, doctor_id, starts_at):
            raise HTTPException(409, "That slot is no longer available")
        appointment = Appointment(reference=self._reference(), patient_id=patient.id, doctor_id=doctor_id, starts_at=starts_at, status="confirmed")
        db.add(appointment)
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "That slot was booked by another request") from exc
        doctor = db.get(DoctorProfile, doctor_id)
        self.gateway.deliver(db, patient.id, "booking_confirmation", "Appointment confirmed", f"{doctor.user.full_name}: {starts_at.isoformat()} · reference {appointment.reference}", appointment.id)
        self.gateway.schedule_reminder(db, patient.id, appointment.id, starts_at)
        self.audit.record(db, patient.id, "appointment.booked", "appointment", appointment.id)
        db.commit()
        db.refresh(appointment)
        return appointment

    def cancel(self, db: Session, actor: User, appointment: Appointment, reason: str | None = None) -> Appointment:
        if appointment.status != "confirmed" or self._utc(appointment.starts_at) <= datetime.now(timezone.utc):
            raise HTTPException(409, "This appointment is not eligible for cancellation")
        if actor.role == "patient" and appointment.patient_id != actor.id:
            raise HTTPException(404, "Appointment not found")
        if actor.role not in {"patient", "clinic_staff", "clinic_admin"}:
            raise HTTPException(403, "Not permitted to cancel appointments")
        appointment.status = "cancelled"
        appointment.cancellation_reason = reason
        self.gateway.deliver(db, appointment.patient_id, "cancellation", "Appointment cancelled", f"{appointment.reference} has been cancelled. {reason or ''}", appointment.id)
        self.audit.record(db, actor.id, "appointment.cancelled", "appointment", appointment.id, reason or "")
        db.flush()
        from app.services.waitlist import WaitlistService
        WaitlistService().offer_next(db, appointment)
        db.commit()
        db.refresh(appointment)
        return appointment

    def reschedule(self, db: Session, actor: User, appointment: Appointment, new_slot: datetime) -> Appointment:
        if appointment.status != "confirmed" or self._utc(appointment.starts_at) <= datetime.now(timezone.utc):
            raise HTTPException(409, "This appointment is not eligible for rescheduling")
        if actor.role == "patient" and appointment.patient_id != actor.id:
            raise HTTPException(404, "Appointment not found")
        if actor.role not in {"patient", "clinic_staff", "clinic_admin"}:
            raise HTTPException(403, "Not permitted to reschedule appointments")
        if not self._is_available(db, appointment.doctor_id, new_slot) or new_slot == appointment.starts_at:
            raise HTTPException(409, "Replacement slot is not available")
        old = appointment.starts_at
        appointment.starts_at = new_slot
        from app.models.entities import Notification
        for reminder in db.query(Notification).filter_by(appointment_id=appointment.id, kind="reminder", delivery_status="scheduled").all():
            db.delete(reminder)
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Replacement slot was booked by another request") from exc
        self.gateway.deliver(db, appointment.patient_id, "rescheduled", "Appointment rescheduled", f"{appointment.reference} moved from {old.isoformat()} to {new_slot.isoformat()}", appointment.id)
        self.gateway.schedule_reminder(db, appointment.patient_id, appointment.id, new_slot)
        self.audit.record(db, actor.id, "appointment.rescheduled", "appointment", appointment.id, f"{old.isoformat()} -> {new_slot.isoformat()}")
        db.commit()
        db.refresh(appointment)
        return appointment

    def record_outcome(self, db: Session, actor: User, appointment: Appointment, outcome: str) -> Appointment:
        if actor.role not in {"clinic_staff", "clinic_admin"}:
            raise HTTPException(403, "Only clinic staff can record visit outcomes")
        if self._utc(appointment.starts_at) > datetime.now(timezone.utc) or outcome not in {"attended", "missed"}:
            raise HTTPException(422, "Outcome must be attended or missed after the appointment time")
        appointment.outcome = outcome
        appointment.status = outcome
        self.audit.record(db, actor.id, "appointment.outcome", "appointment", appointment.id, outcome)
        db.commit()
        return appointment
