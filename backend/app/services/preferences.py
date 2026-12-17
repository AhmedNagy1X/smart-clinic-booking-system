from sqlalchemy.orm import Session

from app.models.entities import NotificationPreference


class PreferenceService:
    """S7: patient-controlled non-essential reminder preferences."""
    @staticmethod
    def get(db: Session, user_id: str) -> NotificationPreference:
        row = db.query(NotificationPreference).filter_by(user_id=user_id).one_or_none()
        if not row:
            row = NotificationPreference(user_id=user_id)
            db.add(row)
            db.flush()
        return row

    @classmethod
    def update(cls, db: Session, user_id: str, values: dict) -> NotificationPreference:
        row = cls.get(db, user_id)
        for key in ("email_reminders", "sms_reminders", "in_app_reminders"):
            if key in values:
                setattr(row, key, bool(values[key]))
        return row
