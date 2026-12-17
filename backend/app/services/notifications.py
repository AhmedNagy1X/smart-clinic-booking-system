from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.entities import Appointment, ClinicInformation, Notification, NotificationPreference


class DevelopmentNotificationGateway:
    """Persistent local inbox adapter; no external email/SMS is claimed."""
    def __init__(self, transport: Callable[..., None] | None = None) -> None:
        self.transport = transport

    @staticmethod
    def _utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=ZoneInfo("Africa/Cairo")).astimezone(timezone.utc)
        return value.astimezone(timezone.utc)

    def deliver(self, db: Session, user_id: str, kind: str, title: str, body: str, appointment_id: str | None = None) -> Notification:
        status = "in_app"
        if self.transport:
            try:
                self.transport(user_id, kind, title, body)
            except Exception:
                status = "failed"
        # Persist the result even when an optional provider transport fails.
        row = Notification(user_id=user_id, appointment_id=appointment_id, kind=kind, title=title, body=body, delivery_status=status)
        db.add(row)
        return row

    def schedule_reminder(self, db: Session, user_id: str, appointment_id: str, starts_at) -> Notification:
        clinic = db.query(ClinicInformation).first()
        lead_minutes = clinic.reminder_lead_minutes if clinic else 1440
        delivery_time = self._utc(starts_at) - timedelta(minutes=lead_minutes)
        row = Notification(user_id=user_id, appointment_id=appointment_id, kind="reminder", title="Appointment reminder", body=f"Your appointment is scheduled for {starts_at.isoformat()}.", delivery_status="scheduled", deliver_at=delivery_time)
        db.add(row)
        return row


class NotificationScheduler:
    """Persistent due-time reminder processor shared by API and worker."""
    def deliver_due(self, db: Session) -> int:
        now = datetime.now(timezone.utc)
        due = db.query(Notification).filter(Notification.kind == "reminder", Notification.delivery_status == "scheduled", Notification.deliver_at <= now).all()
        delivered = 0
        for reminder in due:
            appointment = db.get(Appointment, reminder.appointment_id) if reminder.appointment_id else None
            appointment_start = DevelopmentNotificationGateway._utc(appointment.starts_at) if appointment else None
            if not appointment or appointment.status != "confirmed" or appointment_start <= now:
                reminder.delivery_status = "suppressed"
                continue
            preferences = db.query(NotificationPreference).filter_by(user_id=reminder.user_id).one_or_none()
            if preferences and not preferences.in_app_reminders:
                reminder.delivery_status = "preference_disabled"
                continue
            reminder.delivery_status = "in_app"
            reminder.created_at = now
            delivered += 1
        db.commit()
        return delivered
