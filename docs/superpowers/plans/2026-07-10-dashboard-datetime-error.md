# 仪表盘时间比较与错误响应优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复仪表盘 UTC 时间比较异常，并让前端正确展示后端非 JSON 错误文本。

**Architecture:** 后端在路由层增加小型 UTC 归一化函数，统一 SQLite 返回的 naive datetime 和带时区 datetime 后再做今日统计。前端 API 客户端按响应 `Content-Type` 选择 JSON 或纯文本解析，并按统一优先级生成错误消息。

**Tech Stack:** Python 3.13、FastAPI、SQLModel、pytest、Vue 3、Vite、Fetch API

---

## 文件结构

- Modify: `backend/app/api/routes.py` — UTC 时间归一化和仪表盘统计比较。
- Create: `backend/tests/test_dashboard.py` — naive datetime 仪表盘回归测试。
- Modify: `frontend/src/api/client.js` — 基于 Content-Type 的响应解析与非 JSON 错误处理。

### Task 1: 编写仪表盘回归测试

**Files:**
- Create: `backend/tests/test_dashboard.py`

- [ ] **Step 1: 写入 naive datetime 测试数据**

使用 `session` fixture 写入两条 `WebhookEvent`：

```python
today_event = WebhookEvent(received_at=datetime.now(timezone.utc).replace(tzinfo=None), event_type="transfer.complete")
yesterday_event = WebhookEvent(received_at=(datetime.now(timezone.utc) - timedelta(days=1)).replace(tzinfo=None), event_type="transfer.complete")
session.add(today_event)
session.add(yesterday_event)
session.commit()
```

- [ ] **Step 2: 调用仪表盘并断言统计**

通过 `TestClient` 登录后请求 `/api/dashboard`：

```python
assert response.status_code == 200
assert response.json()["webhook_today"] == 1
assert response.json()["webhook_total"] == 2
```

- [ ] **Step 3: 运行测试确认失败**

Run:

```bash
cd backend && uv run pytest tests/test_dashboard.py -v
```

Expected: FAIL，接口返回 `500`，日志包含 `can't compare offset-naive and offset-aware datetimes`。

### Task 2: 修复后端时间比较

**Files:**
- Modify: `backend/app/api/routes.py:1-50`
- Modify: `backend/app/api/routes.py:323-330`

- [ ] **Step 1: 添加 UTC 归一化函数**

```python
def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
```

- [ ] **Step 2: 仪表盘比较前归一化**

```python
today_count = len([event for event in all_events if _as_utc(event.received_at) >= today_start])
```

- [ ] **Step 3: 运行回归测试确认通过**

Run:

```bash
cd backend && uv run pytest tests/test_dashboard.py -v
```

Expected: PASS，`webhook_today` 为 1，`webhook_total` 为 2。

### Task 3: 增强前端响应解析容错

**Files:**
- Modify: `frontend/src/api/client.js:14-29`

- [ ] **Step 1: 读取响应类型并按类型解析**

```js
const text = await response.text()
const contentType = response.headers.get('content-type') || ''
const isJson = contentType.includes('application/json')
const data = text ? (isJson ? JSON.parse(text) : text) : null
```

- [ ] **Step 2: 调整错误消息优先级**

```js
if (!response.ok) {
  const message = isJson
    ? data?.detail || data?.message || `HTTP ${response.status}`
    : data || `HTTP ${response.status}`
  throw new Error(message)
}
```

- [ ] **Step 3: 源码断言非 JSON 文本不会直接 JSON.parse**

Run:

```bash
rg -n "content-type|includes\('application/json'\)|isJson \? JSON\.parse\(text\) : text|data \|\| `HTTP" frontend/src/api/client.js
```

Expected: Content-Type 分支和纯文本错误回退均存在。

- [ ] **Step 4: 运行前端生产构建**

Run:

```bash
npm --prefix frontend run build
```

Expected: Vite 输出 `built in`，命令退出码为 `0`。

### Task 4: 完整测试与部署

**Files:**
- Verify: `backend/app/api/routes.py`
- Verify: `backend/tests/test_dashboard.py`
- Verify: `frontend/src/api/client.js`

- [ ] **Step 1: 运行后端完整测试**

Run:

```bash
cd backend && uv run pytest -v
```

Expected: 全部测试通过，0 failures。

- [ ] **Step 2: 检查格式与源码**

Run:

```bash
git diff --check -- backend/app/api/routes.py backend/tests/test_dashboard.py frontend/src/api/client.js
rg -n '_as_utc\(event\.received_at\)' backend/app/api/routes.py
```

Expected: 无空白错误，仪表盘使用 UTC 归一化函数。

- [ ] **Step 3: 重新构建 Docker 服务**

Run:

```bash
docker compose up -d --build
```

Expected: 镜像构建成功，容器处于 `Up` 状态。

- [ ] **Step 4: 验证生产仪表盘接口**

先登录获取 Token，再调用接口：

```bash
token=$(curl -fsS http://127.0.0.1:8000/api/auth/login -H 'Content-Type: application/json' -d '{"username":"admin","password":"admin"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -fsS -H "Authorization: Bearer $token" http://127.0.0.1:8000/api/dashboard
docker compose logs --tail=80 mp-sync-strm
```

Expected: 仪表盘返回 JSON，日志不再出现 naive/aware datetime 比较异常。

- [ ] **Step 5: 验证页面与资源**

Run:

```bash
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/
docker compose ps
```

Expected: 首页返回 `200`，容器持续运行。

## 约束说明

- 数据库存储时间继续按 UTC 语义处理，不改为本地时区统计。
- 不修改仪表盘响应结构或 UI。
- 不增加前端测试框架。
- 不自动创建 Git 提交。
