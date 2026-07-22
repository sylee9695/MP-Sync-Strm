# Telegram 通知格式优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 STRM 处理和 Telegram 测试通知改为清晰的 Emoji 分区纯文本，并统一状态中文化与北京时间格式。

**Architecture:** 新增独立的通知格式化服务，仅负责将领域实体转换为纯文本消息；Webhook 路由和 Telegram 服务分别调用格式化函数，继续复用现有发送、代理与通知日志逻辑。格式化服务使用标准库 `zoneinfo` 转换 Asia/Shanghai 时区，便于独立单元测试。

**Tech Stack:** Python 3.13、FastAPI、SQLModel、pytest、pytest-asyncio、zoneinfo

---

## 文件结构

- Create: `backend/app/services/notification_service.py` — STRM 通知和测试通知的纯文本格式化。
- Create: `backend/tests/test_notification_service.py` — 成功、失败、跳过、未知状态、字段回退、Emby 状态和时区单元测试。
- Modify: `backend/app/api/routes.py` — 使用格式化服务替换内联 `_notification_message`。
- Modify: `backend/app/services/telegram_service.py` — 测试通知使用统一格式化函数。
- Modify: `backend/tests/test_webhook_flow.py` — 验证 Webhook 发送的新消息格式。

### Task 1: 为 STRM 通知格式编写失败测试

**Files:**
- Create: `backend/tests/test_notification_service.py`

- [ ] **Step 1: 编写成功通知测试**

创建固定 UTC 时间和实体，断言消息完整等于：

```text
✅ STRM 生成成功

🎬 媒体：星际传奇
📺 类型：电影
📥 入库路径：
/emby/星际传奇.mkv

📄 STRM 文件：
/data/strm/星际传奇.strm

🔄 Emby：刷新成功
🕒 时间：2026-07-10 15:20:30
```

测试调用：

```python
message = format_strm_notification(event, media_item, strm_job, emby_job)
```

- [ ] **Step 2: 编写失败通知测试**

断言失败标题、媒体标题回退到文件名、类型回退为“未知”、空路径显示 `-`、错误信息独占一行，且失败消息不显示 Emby。

- [ ] **Step 3: 编写跳过与未知状态测试**

断言无 STRM 任务显示 `⏭️ STRM 处理已跳过`；未知状态显示 `ℹ️ STRM 状态：queued`。

- [ ] **Step 4: 编写 Emby 状态参数化测试**

覆盖：

```python
[("completed", "刷新成功"), ("failed", "刷新失败"), ("queued", "queued"), (None, "未配置")]
```

- [ ] **Step 5: 编写测试通知格式测试**

固定当前时间，断言：

```text
🧪 Telegram 测试通知

✅ MP Sync Strm 通知配置可用
🕒 时间：2026-07-10 15:20:30
```

- [ ] **Step 6: 运行测试确认失败**

Run:

```bash
cd backend && uv run pytest tests/test_notification_service.py -v
```

Expected: FAIL，原因是 `app.services.notification_service` 尚不存在。

### Task 2: 实现通知格式化服务

**Files:**
- Create: `backend/app/services/notification_service.py`

- [ ] **Step 1: 实现北京时间格式化**

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")

def format_shanghai_time(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(SHANGHAI_TZ).strftime("%Y-%m-%d %H:%M:%S")
```

- [ ] **Step 2: 实现状态标题和 Emby 文案**

```python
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
```

- [ ] **Step 3: 实现 STRM 通知格式化**

使用段落列表拼接，媒体基本信息同段，路径、STRM 文件和错误各自独立成段；仅 `strm_ready` 显示 Emby 状态，最后追加北京时间。

- [ ] **Step 4: 实现测试通知格式化**

```python
def format_telegram_test_notification(now: datetime | None = None) -> str:
    return "\n".join([
        "🧪 Telegram 测试通知",
        "",
        "✅ MP Sync Strm 通知配置可用",
        f"🕒 时间：{format_shanghai_time(now)}",
    ])
```

- [ ] **Step 5: 运行单元测试确认通过**

Run:

```bash
cd backend && uv run pytest tests/test_notification_service.py -v
```

Expected: 所有通知格式单元测试 PASS。

### Task 3: 接入 Webhook 和测试通知链路

**Files:**
- Modify: `backend/app/api/routes.py:45-125`
- Modify: `backend/app/services/telegram_service.py:1-7`
- Modify: `backend/tests/test_webhook_flow.py:45-75`

- [ ] **Step 1: 更新 Webhook 流程测试捕获消息**

在 `fake_send` 中将 `message` 保存到列表，并在请求后断言消息包含：

```python
assert sent_messages[0].startswith("✅ STRM 生成成功\n")
assert "🎬 媒体：Replay" in sent_messages[0]
assert "📄 STRM 文件：\n" in sent_messages[0]
assert "🔄 Emby：刷新成功" in sent_messages[0]
assert "strm_ready" not in sent_messages[0]
```

- [ ] **Step 2: 运行流程测试确认旧格式失败**

Run:

```bash
cd backend && uv run pytest tests/test_webhook_flow.py::test_transfer_complete_creates_records_and_strm -v
```

Expected: FAIL，因为路由仍使用旧消息格式。

- [ ] **Step 3: 路由接入格式化服务**

从 `app.services.notification_service` 导入 `format_strm_notification`，删除路由内 `_notification_message`，将调用替换为：

```python
await _send_notification(session, format_strm_notification(event, media_item, strm_job, emby_job))
```

- [ ] **Step 4: Telegram 测试通知接入格式化服务**

在 `TelegramNotifier.test` 中调用：

```python
return await self.send(bot_token, chat_id, format_telegram_test_notification(), proxy_url)
```

- [ ] **Step 5: 运行目标测试确认通过**

Run:

```bash
cd backend && uv run pytest tests/test_notification_service.py tests/test_webhook_flow.py::test_transfer_complete_creates_records_and_strm -v
```

Expected: 所有目标测试 PASS。

### Task 4: 完整验证与部署

**Files:**
- Verify: `backend/app/services/notification_service.py`
- Verify: `backend/app/api/routes.py`
- Verify: `backend/app/services/telegram_service.py`
- Verify: `backend/tests/test_notification_service.py`
- Verify: `backend/tests/test_webhook_flow.py`

- [ ] **Step 1: 运行后端完整测试**

Run:

```bash
cd backend && uv run pytest -v
```

Expected: 全部测试通过，0 failures。

- [ ] **Step 2: 检查旧格式函数和内部状态文案已移除**

Run:

```bash
! rg 'def _notification_message|f"STRM: \{strm_job\.status' backend/app
rg -n 'format_strm_notification|format_telegram_test_notification|Asia/Shanghai' backend/app backend/tests
```

Expected: 旧格式函数不存在，新格式函数及测试存在。

- [ ] **Step 3: 重新构建 Docker 服务**

Run:

```bash
docker compose up -d --build
```

Expected: 镜像构建成功，容器处于 `Up` 状态。

- [ ] **Step 4: 验证服务运行**

Run:

```bash
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/
docker compose ps
docker compose logs --tail=50 mp-sync-strm
```

Expected: 首页返回 `200`，容器正常运行，日志无启动异常。

## 约束说明

- 通知继续使用普通文本，不设置 Telegram `parse_mode`。
- 不修改通知日志表、Telegram 配置或 API 请求结构。
- 不自动创建 Git 提交。
