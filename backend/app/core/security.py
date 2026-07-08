from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def load_or_create_secret_key(path: Path | None = None) -> str:
    secret_path = path or settings.secret_key_path
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    if secret_path.exists():
        value = secret_path.read_text(encoding="utf-8").strip()
        if value:
            return value
    value = secrets.token_urlsafe(48)
    secret_path.write_text(value, encoding="utf-8")
    secret_path.chmod(0o600)
    return value


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(subject: str, secret_key: str | None = None) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "exp": expires}
    return jwt.encode(payload, secret_key or load_or_create_secret_key(), algorithm=ALGORITHM)


def decode_access_token(token: str, secret_key: str | None = None) -> str | None:
    try:
        payload = jwt.decode(token, secret_key or load_or_create_secret_key(), algorithms=[ALGORITHM])
    except JWTError:
        return None
    subject = payload.get("sub")
    return str(subject) if subject else None
