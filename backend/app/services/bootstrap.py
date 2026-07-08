import secrets

from pathlib import Path

from sqlmodel import Session, select

from app.core.security import hash_password, load_or_create_secret_key
from app.models.entities import Setting, User

DEFAULT_SETTINGS: dict[str, tuple[str, bool]] = {
    "webhook.token": ("", True),
    "strm.base_url": ("", False),
    "strm.output_dir": ("/data/strm", False),
    "strm.url_template": ("{base_url}/{encoded_filename}?pickcode={encoded_pickcode}", False),
    "115.root_path": ("", False),
    "emby.server_url": ("", False),
    "emby.api_key": ("", True),
    "emby.library_id": ("", False),
    "telegram.bot_token": ("", True),
    "telegram.chat_id": ("", False),
    "telegram.proxy_url": ("", False),
    "logs.retention_days": ("90", False),
}


def bootstrap_defaults(session: Session, secret_key_path: Path | None = None) -> None:
    load_or_create_secret_key(secret_key_path)
    user = session.exec(select(User)).first()
    if user is None:
        session.add(User(username="admin", password_hash=hash_password("admin")))

    for key, (default_value, is_secret) in DEFAULT_SETTINGS.items():
        existing = session.get(Setting, key)
        value = secrets.token_urlsafe(24) if key == "webhook.token" and not default_value else default_value
        if existing is None:
            session.add(Setting(key=key, value=value, is_secret=is_secret))
    session.commit()
