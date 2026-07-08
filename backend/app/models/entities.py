from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)


class Setting(SQLModel, table=True):
    __tablename__ = "settings"
    key: str = Field(primary_key=True)
    value: str = ""
    is_secret: bool = False
    updated_at: datetime = Field(default_factory=now_utc)


class WebhookEvent(SQLModel, table=True):
    __tablename__ = "webhook_events"
    id: Optional[int] = Field(default=None, primary_key=True)
    received_at: datetime = Field(default_factory=now_utc, index=True)
    source_ip: str | None = None
    event_type: str | None = Field(default=None, index=True)
    headers_json: str = "{}"
    raw_body: str = ""
    parse_status: str = Field(default="parsed", index=True)
    process_status: str | None = Field(default=None, index=True)
    media_title: str | None = Field(default=None, index=True)
    input_path: str | None = None
    parsed_payload_json: str = "{}"
    error_message: str | None = None


class MediaItem(SQLModel, table=True):
    __tablename__ = "media_items"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    webhook_event_id: int | None = Field(default=None, index=True)
    title: str | None = Field(default=None, index=True)
    media_type: str | None = None
    input_path: str
    filename: str
    basename: str | None = None
    pickcode: str | None = None
    status: str = Field(default="strm_failed", index=True)


class StrmJob(SQLModel, table=True):
    __tablename__ = "strm_jobs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    media_item_id: int | None = Field(default=None, index=True)
    input_path: str | None = None
    output_path: str | None = None
    status: str = Field(default="strm_failed", index=True)
    error_message: str | None = None
    file_count: int = 0
    template_snapshot: str | None = None
    base_url_snapshot: str | None = None


class StrmFile(SQLModel, table=True):
    __tablename__ = "strm_files"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    strm_job_id: int | None = Field(default=None, index=True)
    output_path: str
    source_path: str | None = None
    pickcode: str | None = None
    playback_url: str | None = None


class EmbyJob(SQLModel, table=True):
    __tablename__ = "emby_jobs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    trigger: str | None = None
    status: str
    error_message: str | None = None


class NotificationLog(SQLModel, table=True):
    __tablename__ = "notification_logs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    channel: str = "telegram"
    status: str
    message: str | None = None
    error_message: str | None = None
