from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str


class ProfileUpdateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=1)


class SettingItem(BaseModel):
    key: str
    value: str
    is_secret: bool = False


class SettingsPayload(BaseModel):
    settings: list[SettingItem]


class TestResponse(BaseModel):
    ok: bool
    message: str
    details: dict = Field(default_factory=dict)


from datetime import datetime


class WebhookIngestResponse(BaseModel):
    status: str
    id: int | None = None
    process_status: str | None = None
    message: str | None = None


class WebhookEventSummary(BaseModel):
    id: int
    received_at: datetime
    media_title: str | None
    input_path: str | None
    source_ip: str | None
    parse_status: str
    process_status: str | None = None
    error_message: str | None = None


class PaginatedWebhookEvents(BaseModel):
    items: list[WebhookEventSummary]
    total: int
    page: int
    page_size: int


class StrmFileResponse(BaseModel):
    id: int
    output_path: str
    source_path: str | None
    pickcode: str | None
    playback_url: str | None


class MediaItemSummary(BaseModel):
    id: int
    created_at: datetime
    title: str | None
    input_path: str
    output_path: str | None
    status: str
    strm_files: list[StrmFileResponse] = Field(default_factory=list)
    strm_job_id: int | None = None
    error_message: str | None = None
    pickcode: str | None = None
    filename: str | None = None
    media_type: str | None = None


class PaginatedMediaItems(BaseModel):
    items: list[MediaItemSummary]
    total: int
    page: int
    page_size: int


class BulkDeleteRequest(BaseModel):
    ids: list[int]


class DeleteResponse(BaseModel):
    deleted: int


class DashboardStats(BaseModel):
    webhook_today: int
    webhook_total: int
    strm_ready: int
    strm_failed: int
    recent_errors: list[WebhookEventSummary] = Field(default_factory=list)
    recent_media: list[MediaItemSummary] = Field(default_factory=list)


class WebhookEventDetail(WebhookEventSummary):
    event_type: str | None = None
    headers: dict[str, object] = Field(default_factory=dict)
    raw_body: str
    parsed_payload: dict[str, object] = Field(default_factory=dict)
    linked_media_status: str | None = None


class MediaItemDetail(MediaItemSummary):
    webhook_event_id: int | None = None


class SystemStatusResponse(BaseModel):
    app_name: str
    version: str
    python_version: str
    database_path: str
    strm_output_dir: str
    secret_initialized: bool
    config_summary: dict[str, str] = Field(default_factory=dict)
