from datetime import datetime, timezone

import pytest

from app.models.entities import EmbyJob, MediaItem, StrmJob, WebhookEvent
from app.services.notification_service import format_strm_notification, format_telegram_test_notification


EVENT_TIME = datetime(2026, 7, 10, 7, 20, 30, tzinfo=timezone.utc)


def make_event() -> WebhookEvent:
    return WebhookEvent(received_at=EVENT_TIME)


def make_media(**overrides) -> MediaItem:
    values = {
        "title": "星际传奇",
        "media_type": "电影",
        "input_path": "/emby/星际传奇.mkv",
        "filename": "星际传奇.mkv",
    }
    values.update(overrides)
    return MediaItem(**values)


def test_formats_success_notification() -> None:
    message = format_strm_notification(
        make_event(),
        make_media(),
        StrmJob(status="strm_ready", output_path="/data/strm/星际传奇.strm"),
        EmbyJob(status="completed"),
    )

    assert message == "\n".join([
        "✅ STRM 生成成功",
        "",
        "🎬 媒体：星际传奇",
        "📺 类型：电影",
        "📥 入库路径：",
        "/emby/星际传奇.mkv",
        "",
        "📄 STRM 文件：",
        "/data/strm/星际传奇.strm",
        "",
        "🔄 Emby：刷新成功",
        "🕒 时间：2026-07-10 15:20:30",
    ])


def test_formats_failure_notification_with_fallbacks() -> None:
    message = format_strm_notification(
        make_event(),
        make_media(title=None, media_type=None, input_path="", filename="Fallback.mkv"),
        StrmJob(status="strm_failed", error_message="strm.base_url is required"),
        EmbyJob(status="completed"),
    )

    assert message == "\n".join([
        "❌ STRM 生成失败",
        "",
        "🎬 媒体：Fallback.mkv",
        "📺 类型：未知",
        "📥 入库路径：",
        "-",
        "",
        "⚠️ 错误：",
        "strm.base_url is required",
        "",
        "🕒 时间：2026-07-10 15:20:30",
    ])
    assert "Emby" not in message


def test_formats_skipped_notification() -> None:
    message = format_strm_notification(make_event(), make_media(), None, None)

    assert message.startswith("⏭️ STRM 处理已跳过\n")
    assert "📄 STRM 文件" not in message
    assert "🔄 Emby" not in message


def test_formats_unknown_strm_status() -> None:
    message = format_strm_notification(make_event(), make_media(), StrmJob(status="queued"), None)

    assert message.startswith("ℹ️ STRM 状态：queued\n")


@pytest.mark.parametrize(
    ("emby_status", "expected"),
    [("completed", "刷新成功"), ("failed", "刷新失败"), ("queued", "queued"), (None, "未配置")],
)
def test_formats_emby_status(emby_status: str | None, expected: str) -> None:
    emby_job = EmbyJob(status=emby_status) if emby_status is not None else None
    message = format_strm_notification(make_event(), make_media(), StrmJob(status="strm_ready"), emby_job)

    assert f"🔄 Emby：{expected}" in message


def test_formats_telegram_test_notification() -> None:
    assert format_telegram_test_notification(EVENT_TIME) == "\n".join([
        "🧪 Telegram 测试通知",
        "",
        "✅ MP Sync Strm 通知配置可用",
        "🕒 时间：2026-07-10 15:20:30",
    ])
