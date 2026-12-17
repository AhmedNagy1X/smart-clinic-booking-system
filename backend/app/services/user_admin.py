from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import DoctorProfile, Specialty, User
from app.services.audit import AuditService


class UserAdministrationService:
    """S9: supported clinic role assignment and account suspension."""
    ROLES = {"patient", "doctor", "clinic_staff", "clinic_admin"}

    def create(self, db: Session, actor: User, email: str, password: str, full_name: str, phone: str, role: str) -> User:
        if role not in self.ROLES or role == "patient":
            raise HTTPException(422, "Only supported clinic staff roles may be assigned here")
        if db.query(User).filter_by(email=email.lower()).first():
            raise HTTPException(409, "Email is already registered")
        user = User(email=email.lower(), password_hash=hash_password(password), role=role, full_name=full_name, phone=phone)
        db.add(user)
        db.flush()
        if role == "doctor":
            specialty = db.query(Specialty).filter_by(active=True).order_by(Specialty.name).first()
            if not specialty:
                raise HTTPException(422, "Create a specialty before adding a doctor account")
            db.add(DoctorProfile(user_id=user.id, specialty_id=specialty.id))
        AuditService().record(db, actor.id, "user.created", "user", user.id, role)
        return user

    def change(self, db: Session, actor: User, target: User, role: str, active: bool | None = None) -> User:
        if role not in self.ROLES:
            raise HTTPException(422, "Role is not supported")
        if target.id == actor.id and (active is False or role != "clinic_admin"):
            raise HTTPException(409, "You cannot suspend or demote your own administrator account")
        target.role = role
        if active is not None:
            target.active = active
        AuditService().record(db, actor.id, "user.updated", "user", target.id, f"role={role}; active={target.active}")
        return target
