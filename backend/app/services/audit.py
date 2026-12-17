from sqlalchemy.orm import Session

from app.models.entities import AuditEvent


class AuditService:
    """S11: append-only application audit trail."""
    def record(self, db: Session, actor_id: str, event: str, record_type: str, record_id: str, details: str = "") -> AuditEvent:
        row = AuditEvent(actor_id=actor_id, event_type=event, record_type=record_type, record_id=record_id, details=details)
        db.add(row)
        return row
