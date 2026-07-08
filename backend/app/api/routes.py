import json
import platform
from datetime import date, datetime, time, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlmodel import Session, func, select

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_session
from app.models.entities import EmbyJob, MediaItem, NotificationLog, StrmFile, StrmJob, User, WebhookEvent
from app.schemas.api import (
    BulkDeleteRequest,
    DashboardStats,
    DeleteResponse,
    LoginRequest,
    MediaItemDetail,
    MediaItemSummary,
    PaginatedMediaItems,
    PaginatedWebhookEvents,
    PasswordUpdateRequest,
    ProfileUpdateRequest,
    SettingsPayload,
    SystemStatusResponse,
    StrmFileResponse,
    TestResponse,
    TokenResponse,
    UserResponse,
    WebhookEventDetail,
    WebhookEventSummary,
    WebhookIngestResponse,
)
from app.services.emby_service import EmbyClient
from app.services.log_cleanup_service import (
    clear_media_items,
    clear_webhook_events,
    delete_media_items,
    delete_webhook_events,
)
from app.services.moviepilot_parser import parse_moviepilot_payload
from app.services.settings_service import get_setting_value, list_settings, serialize_setting, upsert_settings
from app.services.strm_service import create_strm_from_transfer
from app.services.telegram_service import TelegramNotifier

router = APIRouter()


def _json_dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _json_loads(value: str, default: object) -> object:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default


def _latest_strm_job(session: Session, media_item_id: int) -> StrmJob | None:
    return session.exec(select(StrmJob).where(StrmJob.media_item_id == media_item_id).order_by(StrmJob.created_at.desc())).first()


def _strm_files(session: Session, job: StrmJob | None) -> list[StrmFileResponse]:
    if job is None or job.id is None:
        return []
    files = session.exec(select(StrmFile).where(StrmFile.strm_job_id == job.id).order_by(StrmFile.created_at.desc())).all()
    return [
        StrmFileResponse(
            id=file.id or 0,
            output_path=file.output_path,
            source_path=file.source_path,
            pickcode=file.pickcode,
            playback_url=file.playback_url,
        )
        for file in files
    ]


def _media_summary(item: MediaItem, session: Session) -> MediaItemSummary:
    job = _latest_strm_job(session, item.id or 0)
    return MediaItemSummary(
        id=item.id or 0,
        created_at=item.created_at,
        title=item.title,
        input_path=item.input_path,
        output_path=job.output_path if job else None,
        status=job.status if job else item.status,
        strm_job_id=job.id if job else None,
        error_message=job.error_message if job else None,
        pickcode=item.pickcode,
        filename=item.filename,
        media_type=item.media_type,
        strm_files=_strm_files(session, job),
    )


def _webhook_summary(event: WebhookEvent) -> WebhookEventSummary:
    return WebhookEventSummary(
        id=event.id or 0,
        received_at=event.received_at,
        media_title=event.media_title,
        input_path=event.input_path,
        source_ip=event.source_ip,
        parse_status=event.parse_status,
        process_status=event.process_status,
        error_message=event.error_message,
    )


def _notification_message(event: WebhookEvent, media_item: MediaItem, strm_job: StrmJob | None, emby_job: EmbyJob | None) -> str:
    parts = [
        f"媒体: {media_item.title or media_item.filename}",
        f"入库路径: {media_item.input_path}",
        f"STRM: {strm_job.status if strm_job else 'skipped'}",
    ]
    if strm_job and strm_job.output_path:
        parts.append(f"输出路径: {strm_job.output_path}")
    if strm_job and strm_job.error_message:
        parts.append(f"错误: {strm_job.error_message}")
    if emby_job:
        parts.append(f"Emby: {emby_job.status}")
    return "\n".join(parts)


async def _trigger_emby_refresh(session: Session, trigger: str) -> EmbyJob | None:
    server_url = get_setting_value(session, "emby.server_url", "")
    api_key = get_setting_value(session, "emby.api_key", "")
    library_id = get_setting_value(session, "emby.library_id", "")
    if not server_url or not api_key:
        return None
    result = await EmbyClient().refresh(server_url, api_key, library_id or None)
    job = EmbyJob(trigger=trigger, status="completed" if result.get("ok") else "failed", error_message=None if result.get("ok") else result.get("message"))
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


async def _send_notification(session: Session, message: str) -> NotificationLog | None:
    bot_token = get_setting_value(session, "telegram.bot_token", "")
    chat_id = get_setting_value(session, "telegram.chat_id", "")
    proxy_url = get_setting_value(session, "telegram.proxy_url", "")
    if not bot_token or not chat_id:
        return None
    result = await TelegramNotifier().send(bot_token, chat_id, message, proxy_url or None)
    log = NotificationLog(channel="telegram", status="completed" if result.get("ok") else "failed", message=message, error_message=None if result.get("ok") else result.get("message"))
    session.add(log)
    session.commit()
    session.refresh(log)
    return log


async def _process_transfer_event(event: WebhookEvent, parsed: dict, session: Session) -> None:
    transfer = parsed.get("transfer") or {}
    media_item = MediaItem(
        webhook_event_id=event.id,
        title=parsed.get("media_title"),
        media_type=parsed.get("media_type"),
        input_path=str(parsed.get("input_path") or transfer.get("target_path") or ""),
        filename=str(transfer.get("target_name") or ""),
        basename=transfer.get("target_basename"),
        pickcode=transfer.get("pickcode"),
        status="strm_failed",
    )
    session.add(media_item)
    session.commit()
    session.refresh(media_item)

    strm_job = create_strm_from_transfer(session, media_item.id, parsed)
    if strm_job is not None:
        media_item.status = strm_job.status
        event.process_status = strm_job.status
        if strm_job.error_message:
            event.error_message = strm_job.error_message
    else:
        event.process_status = "skipped"
    session.add(media_item)
    session.add(event)
    session.commit()
    session.refresh(event)
    session.refresh(media_item)

    emby_job = None
    if strm_job is not None and strm_job.status == "strm_ready":
        emby_job = await _trigger_emby_refresh(session, f"strm_job:{strm_job.id}")
    await _send_notification(session, _notification_message(event, media_item, strm_job, emby_job))


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Annotated[Session, Depends(get_session)]) -> TokenResponse:
    user = session.exec(select(User).where(User.username == payload.username)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return TokenResponse(access_token=create_access_token(user.username))


@router.post("/auth/logout")
def logout() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/auth/me", response_model=UserResponse)
def me(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse(id=user.id or 0, username=user.username)


@router.put("/auth/profile", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    existing = session.exec(select(User).where(User.username == payload.username, User.id != user.id)).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Username already exists")
    user.username = payload.username
    user.updated_at = datetime.now(timezone.utc)
    session.add(user)
    session.commit()
    session.refresh(user)
    return UserResponse(id=user.id or 0, username=user.username)


@router.put("/auth/password", response_model=UserResponse)
def update_password(
    payload: PasswordUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.now(timezone.utc)
    session.add(user)
    session.commit()
    return UserResponse(id=user.id or 0, username=user.username)


@router.get("/settings", response_model=SettingsPayload)
def get_settings(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> SettingsPayload:
    return SettingsPayload(settings=[serialize_setting(item) for item in list_settings(session)])


@router.put("/settings", response_model=SettingsPayload)
def put_settings(
    payload: SettingsPayload,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> SettingsPayload:
    items = upsert_settings(session, [item.model_dump() for item in payload.settings])
    return SettingsPayload(settings=[serialize_setting(item) for item in items])


@router.post("/webhooks/moviepilot", response_model=WebhookIngestResponse)
async def moviepilot_webhook(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    token: str | None = None,
    x_webhook_token: Annotated[str | None, Header()] = None,
) -> WebhookIngestResponse:
    expected_token = get_setting_value(session, "webhook.token", "")
    provided_token = x_webhook_token or token
    if not expected_token or provided_token != expected_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook token")

    body = await request.body()
    if len(body) > 1024 * 1024:
        raise HTTPException(status_code=413, detail="Webhook body too large")
    try:
        raw = json.loads(body.decode("utf-8") or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc

    parsed = parse_moviepilot_payload(raw)
    if parsed.get("event_type") != "transfer.complete":
        return WebhookIngestResponse(status="ignored", message="unsupported event type")

    event = WebhookEvent(
        source_ip=request.client.host if request.client else None,
        event_type=parsed.get("event_type"),
        headers_json=_json_dumps(dict(request.headers)),
        raw_body=body.decode("utf-8"),
        parse_status="parsed",
        process_status="parsed",
        media_title=parsed.get("media_title"),
        input_path=parsed.get("input_path"),
        parsed_payload_json=_json_dumps(parsed),
    )
    session.add(event)
    session.commit()
    session.refresh(event)

    await _process_transfer_event(event, parsed, session)
    return WebhookIngestResponse(status="processed", id=event.id, process_status=event.process_status)


@router.get("/webhook-events", response_model=PaginatedWebhookEvents)
def list_webhook_events(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
    keyword: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = 1,
    page_size: int = 20,
) -> PaginatedWebhookEvents:
    events = list(session.exec(select(WebhookEvent).order_by(WebhookEvent.received_at.desc())).all())
    if keyword:
        events = [event for event in events if keyword in (event.media_title or "") or keyword in (event.input_path or "")]
    if status_filter:
        events = [event for event in events if event.parse_status == status_filter or event.process_status == status_filter]
    total = len(events)
    start = max(page - 1, 0) * page_size
    return PaginatedWebhookEvents(items=[_webhook_summary(event) for event in events[start:start + page_size]], total=total, page=page, page_size=page_size)


@router.get("/media-items", response_model=PaginatedMediaItems)
def list_media_items(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
    keyword: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = 1,
    page_size: int = 20,
) -> PaginatedMediaItems:
    items = list(session.exec(select(MediaItem).order_by(MediaItem.created_at.desc())).all())
    if keyword:
        items = [item for item in items if keyword in (item.title or "") or keyword in item.input_path]
    if status_filter:
        items = [item for item in items if (_latest_strm_job(session, item.id or 0) or item).status == status_filter]
    total = len(items)
    start = max(page - 1, 0) * page_size
    return PaginatedMediaItems(items=[_media_summary(item, session) for item in items[start:start + page_size]], total=total, page=page, page_size=page_size)


@router.get("/dashboard", response_model=DashboardStats)
def dashboard(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> DashboardStats:
    today_start = datetime.combine(date.today(), time.min, tzinfo=timezone.utc)
    all_events = list(session.exec(select(WebhookEvent)).all())
    today_count = len([event for event in all_events if event.received_at >= today_start])
    ready_count = session.exec(select(func.count()).select_from(StrmJob).where(StrmJob.status == "strm_ready")).one()
    failed_count = session.exec(select(func.count()).select_from(StrmJob).where(StrmJob.status == "strm_failed")).one()
    errors = session.exec(select(WebhookEvent).where(WebhookEvent.error_message.is_not(None)).order_by(WebhookEvent.received_at.desc()).limit(5)).all()
    media = session.exec(select(MediaItem).order_by(MediaItem.created_at.desc()).limit(5)).all()
    return DashboardStats(
        webhook_today=today_count,
        webhook_total=len(all_events),
        strm_ready=ready_count,
        strm_failed=failed_count,
        recent_errors=[_webhook_summary(event) for event in errors],
        recent_media=[_media_summary(item, session) for item in media],
    )


@router.post("/emby/test", response_model=TestResponse)
async def test_emby(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> TestResponse:
    result = await EmbyClient().test(get_setting_value(session, "emby.server_url", ""), get_setting_value(session, "emby.api_key", ""))
    return TestResponse(**result)


@router.post("/telegram/test", response_model=TestResponse)
async def test_telegram(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> TestResponse:
    result = await TelegramNotifier().test(
        get_setting_value(session, "telegram.bot_token", ""),
        get_setting_value(session, "telegram.chat_id", ""),
        get_setting_value(session, "telegram.proxy_url", "") or None,
    )
    return TestResponse(**result)


@router.get("/webhook-events/{event_id}", response_model=WebhookEventDetail)
def get_webhook_event(event_id: int, _: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> WebhookEventDetail:
    event = session.get(WebhookEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Webhook event not found")
    linked = session.exec(select(MediaItem).where(MediaItem.webhook_event_id == event.id)).first()
    summary = _webhook_summary(event).model_dump()
    return WebhookEventDetail(
        **summary,
        event_type=event.event_type,
        headers=_json_loads(event.headers_json, {}),
        raw_body=event.raw_body,
        parsed_payload=_json_loads(event.parsed_payload_json, {}),
        linked_media_status=linked.status if linked else None,
    )


@router.post("/webhook-events/{event_id}/reparse", response_model=WebhookIngestResponse)
async def reparse_webhook_event(event_id: int, _: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> WebhookIngestResponse:
    event = session.get(WebhookEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Webhook event not found")
    try:
        raw = json.loads(event.raw_body or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid stored JSON: {exc}") from exc
    parsed = parse_moviepilot_payload(raw)
    event.parsed_payload_json = _json_dumps(parsed)
    event.media_title = parsed.get("media_title")
    event.input_path = parsed.get("input_path")
    await _process_transfer_event(event, parsed, session)
    return WebhookIngestResponse(status="processed", id=event.id, process_status=event.process_status)


@router.delete("/webhook-events/{event_id}", response_model=DeleteResponse)
def delete_webhook_event(
    event_id: int,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_webhook_events(session, [event_id]))


@router.post("/webhook-events/bulk-delete", response_model=DeleteResponse)
def bulk_delete_webhook_events(
    payload: BulkDeleteRequest,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_webhook_events(session, payload.ids))


@router.post("/webhook-events/clear", response_model=DeleteResponse)
def clear_webhook_logs(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=clear_webhook_events(session))


@router.get("/media-items/{item_id}", response_model=MediaItemDetail)
def get_media_item(item_id: int, _: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> MediaItemDetail:
    item = session.get(MediaItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Media item not found")
    job = _latest_strm_job(session, item.id or 0)
    summary = _media_summary(item, session).model_dump()
    return MediaItemDetail(**summary, webhook_event_id=item.webhook_event_id)


@router.delete("/media-items/{item_id}", response_model=DeleteResponse)
def delete_media_item(
    item_id: int,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_media_items(session, [item_id]))


@router.post("/media-items/bulk-delete", response_model=DeleteResponse)
def bulk_delete_media_items(
    payload: BulkDeleteRequest,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_media_items(session, payload.ids))


@router.post("/media-items/clear", response_model=DeleteResponse)
def clear_media_logs(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=clear_media_items(session))


@router.get("/system/status", response_model=SystemStatusResponse)
def system_status(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> SystemStatusResponse:
    summary_keys = ["strm.base_url", "strm.output_dir", "strm.url_template", "115.root_path", "logs.retention_days"]
    return SystemStatusResponse(
        app_name=settings.app_name,
        version="0.1.0",
        python_version=platform.python_version(),
        database_path=str(settings.db_path),
        strm_output_dir=get_setting_value(session, "strm.output_dir", "/data/strm"),
        secret_initialized=settings.secret_key_path.exists(),
        config_summary={key: get_setting_value(session, key, "") for key in summary_keys},
    )
