from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.models.entities import MediaItem, StrmFile, StrmJob, WebhookEvent
from app.services.settings_service import get_setting_value


def retention_days(session: Session) -> int:
    try:
        return int(get_setting_value(session, "logs.retention_days", "90"))
    except ValueError:
        return 90


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def delete_webhook_events(session: Session, ids: list[int] | None = None, older_than: datetime | None = None) -> int:
    events = session.exec(select(WebhookEvent)).all()
    count = 0
    id_set = set(ids or [])
    for event in events:
        if ids is not None and event.id not in id_set:
            continue
        if older_than is not None and _as_utc(event.received_at) >= older_than:
            continue
        session.delete(event)
        count += 1
    session.commit()
    return count


def delete_media_items(session: Session, ids: list[int] | None = None, older_than: datetime | None = None) -> int:
    items = session.exec(select(MediaItem)).all()
    count = 0
    id_set = set(ids or [])
    for item in items:
        if ids is not None and item.id not in id_set:
            continue
        if older_than is not None and _as_utc(item.created_at) >= older_than:
            continue
        jobs = session.exec(select(StrmJob).where(StrmJob.media_item_id == item.id)).all()
        for job in jobs:
            files = session.exec(select(StrmFile).where(StrmFile.strm_job_id == job.id)).all()
            for file in files:
                session.delete(file)
            session.delete(job)
        session.delete(item)
        count += 1
    session.commit()
    return count


def clear_webhook_events(session: Session) -> int:
    return delete_webhook_events(session)


def clear_media_items(session: Session) -> int:
    return delete_media_items(session)


def cleanup_expired_logs(session: Session) -> dict[str, int]:
    days = retention_days(session)
    if days <= 0:
        return {"deleted_webhook_events": 0, "deleted_media_items": 0}
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    return {
        "deleted_webhook_events": delete_webhook_events(session, older_than=cutoff),
        "deleted_media_items": delete_media_items(session, older_than=cutoff),
    }
