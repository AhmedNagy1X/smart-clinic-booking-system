from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def issue_token(user_id: str, role: str) -> tuple[str, str, datetime]:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    token_id = str(uuid4())
    token = jwt.encode({"sub": user_id, "role": role, "jti": token_id, "exp": expires}, settings.jwt_secret, algorithm="HS256")
    return token, token_id, expires
