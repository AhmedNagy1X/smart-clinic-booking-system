from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, require_roles
from app.models.entities import Notification, NotificationPreference, User
from app.services.preferences import PreferenceService
from app.services.notifications import NotificationScheduler

router = APIRouter(prefix="/api", tags=["S7 Preferences", "S8 Notifications"])


@router.get("/notifications")
def inbox(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter_by(user_id=actor.id).order_by(Notification.created_at.desc()).limit(100).all()
    return [{"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "read": n.read, "delivery_status": n.delivery_status, "created_at": n.created_at.isoformat()} for n in rows]


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: str, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != actor.id:
        raise HTTPException(404, "Notification not found")
    row.read = True
    db.commit()
    return {"read": True}


@router.get("/preferences")
def get_preferences(actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "patient":
        raise HTTPException(403, "Patient preferences only")
    row = PreferenceService.get(db, actor.id)
    db.commit()
    return {"email_reminders": row.email_reminders, "sms_reminders": row.sms_reminders, "in_app_reminders": row.in_app_reminders, "essential_notices": True}


@router.put("/preferences")
def update_preferences(payload: dict, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    if actor.role != "patient":
        raise HTTPException(403, "Patient preferences only")
    row = PreferenceService.update(db, actor.id, payload)
    db.commit()
    return {"email_reminders": row.email_reminders, "sms_reminders": row.sms_reminders, "in_app_reminders": row.in_app_reminders, "essential_notices": True}


@router.post("/admin/run-reminders")
def run_due_reminders(actor: User = Depends(require_roles("clinic_admin", "clinic_staff")), db: Session = Depends(get_db)):
    """Called by the local scheduled worker; failures are recorded, appointment state is untouched."""
    count = NotificationScheduler().deliver_due(db)
    return {"reminders_created": count}
