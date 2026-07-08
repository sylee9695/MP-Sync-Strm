from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.entities import Setting

VISIBLE_SECRET_KEYS = {"webhook.token"}
SECRET_MASK = "********"


def get_setting_value(session: Session, key: str, default: str = "") -> str:
    item = session.get(Setting, key)
    return item.value if item is not None else default


def list_settings(session: Session) -> list[Setting]:
    return list(session.exec(select(Setting).order_by(Setting.key)).all())


def upsert_settings(session: Session, values: list[dict[str, object]]) -> list[Setting]:
    for entry in values:
        key = str(entry["key"])
        value = str(entry.get("value", ""))
        is_secret = bool(entry.get("is_secret", False))
        item = session.get(Setting, key)
        if item is None:
            item = Setting(key=key, value=value, is_secret=is_secret)
            session.add(item)
        else:
            if not (item.is_secret and value == SECRET_MASK):
                item.value = value
            item.is_secret = is_secret
            item.updated_at = datetime.now(timezone.utc)
    session.commit()
    return list_settings(session)


def serialize_setting(item: Setting) -> dict[str, object]:
    value = item.value
    if item.is_secret and item.key not in VISIBLE_SECRET_KEYS and value:
        value = SECRET_MASK
    return {"key": item.key, "value": value, "is_secret": item.is_secret}
