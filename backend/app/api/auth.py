from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import bearer, current_user, get_db
from app.api.schemas import LoginIn, ProfileIn, RegisterIn
from app.core.config import settings
from app.core.security import hash_password, issue_token
from app.models.entities import AuthSession, NotificationPreference, User
from app.services.identity import IdentityService

router = APIRouter(prefix="/api/auth", tags=["S1 Identity"])


@router.post("/register", status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password), role="patient", full_name=payload.full_name.strip(), phone=payload.phone.strip())
    db.add(user)
    db.flush()
    db.add(NotificationPreference(user_id=user.id))
    db.commit()
    return {"message": "Registration complete. Sign in to continue.", "id": user.id}


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = IdentityService.authenticate(db, payload.email.lower(), payload.password)
    if not user:
        raise HTTPException(401, "Email or password is incorrect")
    token, token_id, expires = issue_token(user.id, user.role)
    db.add(AuthSession(token_id=token_id, user_id=user.id, expires_at=expires))
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "name": user.full_name, "email": user.email, "role": user.role}}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.full_name, "email": user.email, "phone": user.phone, "role": user.role}


@router.patch("/me")
def update_profile(payload: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "patient":
        raise HTTPException(403, "Patient profile editing is limited to patient accounts")
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()
    db.commit()
    return {"id": user.id, "name": user.full_name, "email": user.email, "phone": user.phone}


@router.post("/logout")
def logout(user: User = Depends(current_user), credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    import jwt
    if credentials:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        session = db.query(AuthSession).filter_by(token_id=payload.get("jti"), user_id=user.id).one_or_none()
        if session:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
    return {"message": "Session ended"}
