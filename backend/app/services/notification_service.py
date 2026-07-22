from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.models.entities import EmbyJob, MediaItem, StrmJob, WebhookEvent


SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")


def format_shanghai_time(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(SHANGHAI_TZ).strftime("%Y-%m-%d %H:%M:%S")


def _strm_title(job: StrmJob | None) -> str:
    if job is None:
        return "⏭️ STRM 处理已跳过"
    titles = {
        "strm_ready": "✅ STRM 生成成功",
        "strm_failed": "❌ STRM 生成失败",
    }
    return titles.get(job.status, f"ℹ️ STRM 状态：{job.status}")


def _emby_status(job: EmbyJob | None) -> str:
    if job is None:
        return "未配置"
    labels = {"completed": "刷新成功", "failed": "刷新失败"}
    return labels.get(job.status, job.status)


def format_strm_notification(
    event: WebhookEvent,
    media_item: MediaItem,
    strm_job: StrmJob | None,
    emby_job: EmbyJob | None,
) -> str:
    media_name = media_item.title or media_item.filename or "未知媒体"
    sections = [
        _strm_title(strm_job),
        "\n".join([
            f"🎬 媒体：{media_name}",
            f"📺 类型：{media_item.media_type or '未知'}",
            "📥 入库路径：",
            media_item.input_path or "-",
        ]),
    ]
    if strm_job and strm_job.output_path:
        sections.append("\n".join(["📄 STRM 文件：", strm_job.output_path]))
    if strm_job and strm_job.error_message:
        sections.append("\n".join(["⚠️ 错误：", strm_job.error_message]))

    footer = []
    if strm_job and strm_job.status == "strm_ready":
        footer.append(f"🔄 Emby：{_emby_status(emby_job)}")
    footer.append(f"🕒 时间：{format_shanghai_time(event.received_at)}")
    sections.append("\n".join(footer))
    return "\n\n".join(sections)


def format_telegram_test_notification(now: datetime | None = None) -> str:
    return "\n".join([
        "🧪 Telegram 测试通知",
        "",
        "✅ MP Sync Strm 通知配置可用",
        f"🕒 时间：{format_shanghai_time(now)}",
    ])
