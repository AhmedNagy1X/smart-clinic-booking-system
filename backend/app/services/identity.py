from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.entities import User


class IdentityService:
    """S1: account creation, login verification and profile ownership."""
    @staticmethod
    def authenticate(db: Session, email: str, password: str) -> User | None:
        user = db.query(User).filter_by(email=email.lower()).one_or_none()
        return user if user and user.active and verify_password(password, user.password_hash) else None
