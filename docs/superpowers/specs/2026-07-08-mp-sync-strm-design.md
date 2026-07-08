# MP Sync Strm 设计文档

日期：2026-07-08

## 目标

MP Sync Strm 是一个基于 FastAPI + Vue 3 的 MoviePilot webhook 采集与 115 STRM 自动入库服务。系统接收 MoviePilot `transfer.complete` webhook，解析入库路径、文件名和 `target_item.pickcode`，生成 `.strm` 文件，记录入库任务，并可触发 Emby 刷新与 Telegram 通知。

首版从零在当前目录实现完整系统，并提供 Docker 单容器部署。系统不依赖 115 目录枚举，不实现 115 登录、取链、播放代理或目录扫描。STRM 生成只依赖当前 MoviePilot webhook 与当前系统配置。

## 技术栈

后端：

- Python 3.13 最新稳定版本
- uv 管理 Python 环境、依赖和命令执行
- FastAPI
- SQLModel
- SQLite
- Pydantic Settings
- python-jose 或等价 JWT 库
- httpx
- pytest

前端：

- Vue 3
- Vite
- Vue Router
- 原生 CSS 或轻量工具样式
- lucide 图标库

部署：

- Dockerfile 多阶段构建
- docker compose 单服务
- 前端 build 后由 FastAPI 托管静态文件

## 部署模型

系统采用单容器一体化部署。FastAPI 同时提供 API 和 Vue 静态页面，只需要映射一个端口。

默认端口：

```yaml
ports:
  - "8000:8000"
```

默认挂载：

```yaml
volumes:
  - ./data:/data
```

容器内路径：

```text
/data/db/app.db      SQLite 数据库
/data/db/secret.key  JWT 随机密钥持久化文件
/data/strm           默认 STRM 输出目录
/app                 应用代码
```

数据库路径固定为 `/data/db/app.db`，不需要 `MP_SYNC_DB_URL` 环境变量。

JWT 密钥由系统首次启动时随机生成，保存到 `/data/db/secret.key`。后续重启复用该密钥，避免登录 token 因重启失效。如果 `/data` 被清空，系统会重新生成密钥，用户重新登录即可。不需要用户设置 `MP_SYNC_SECRET_KEY`。

## 初始化与认证

首次启动自动创建默认管理员：

```text
用户名：admin
密码：admin
```

后台提供修改登录用户名和密码的功能。

登录流程：

1. 用户在前端登录页输入用户名和密码。
2. 后端校验管理员账号。
3. 登录成功后签发 JWT。
4. 前端保存 JWT，并在访问管理 API 时通过 `Authorization: Bearer <token>` 携带。

MoviePilot webhook 不使用登录态，独立使用 `webhook.token` 鉴权。该 token 不通过环境变量配置，首次初始化写入数据库，后续在后台配置页查看、复制、重新生成和修改。

## 配置项

配置项存入 SQLite，并可在后台配置页修改。

首版配置项：

```text
webhook.token
strm.base_url
strm.output_dir
strm.url_template
115.root_path
emby.server_url
emby.api_key
emby.library_id
telegram.bot_token
telegram.chat_id
telegram.proxy_url
logs.retention_days
```

默认值：

```text
strm.output_dir=/data/strm
strm.url_template={base_url}/{encoded_filename}?pickcode={encoded_pickcode}
logs.retention_days=90
```

`strm.base_url` 必须由用户在后台配置。为空时，STRM 任务记录为失败，不生成 `.strm` 文件。

## 后端架构

后端采用轻量分层：

```text
backend/app/
  api/          路由与依赖
  core/         配置、安全、JWT、密钥初始化
  db/           SQLite session/init
  models/       SQLModel 数据表
  schemas/      API 请求/响应模型
  services/     MoviePilot 解析、STRM、配置、Emby、Telegram、日志清理
```

核心模块职责：

- `api/routes.py`：认证、配置、webhook、日志、入库记录、系统状态、测试接口。
- `services/moviepilot_parser.py`：解析 MoviePilot payload。
- `services/strm_service.py`：路径映射、安全写入和 STRM URL 模板渲染。
- `services/settings_service.py`：配置读写、敏感字段脱敏。
- `services/log_cleanup_service.py`：日志自动保留策略。
- `services/emby_service.py`：Emby 连接测试与自动刷新。
- `services/telegram_service.py`：Telegram 测试与通知发送。

## 数据模型

主要表：

```text
users
settings
webhook_events
media_items
strm_jobs
strm_files
emby_jobs
notification_logs
```

### webhook_events

保存 MoviePilot `transfer.complete` webhook 的原始 body、headers、来源 IP、事件类型、解析状态、媒体标题、入库路径、解析快照和错误信息。

非 `transfer.complete` 事件不写入该表。

### media_items

保存从 webhook 解析出的媒体入库记录，包括媒体标题、媒体类型、入库路径、文件名、basename、pickcode、处理状态等。

包含可空字段：

```text
webhook_event_id: int | null
```

该字段用于追溯来源 webhook。删除 webhook 日志时不级联删除入库记录，可以将该字段置空，或在查询时显示来源已删除。

### strm_jobs

保存 STRM 生成任务，包括 media item 关联、输入路径、输出路径、状态、错误信息、模板快照、base_url 快照等。

### strm_files

保存实际生成的 STRM 文件记录，包括输出路径、源路径、pickcode、播放 URL。

该记录只用于展示和审计，不参与未来生成决策。

## MoviePilot Webhook 流程

接口：

```text
POST /api/webhooks/moviepilot?token=<webhook.token>
X-Webhook-Token: <webhook.token>
```

鉴权规则：查询参数 `token` 或请求头 `X-Webhook-Token` 任一匹配即可。

处理流程：

1. 校验 webhook token。
2. 读取请求 body，并限制最大大小。
3. 解析 payload。
4. 如果 `type != transfer.complete`，返回 ignored，不写库。
5. 保存 `transfer.complete` 原始 body 到 `webhook_events`。
6. 解析 `raw.data.transferinfo.target_item`：
   - `path`
   - `name`
   - `basename`
   - `pickcode`
7. 创建 `media_items`。
8. 调用 STRM 服务生成 `.strm`。
9. 更新 webhook、media item、strm job 状态。
10. STRM 成功后，如果配置了 Emby，则自动刷新。
11. 如果配置了 Telegram，则发送成功或失败通知。

## STRM 生成

STRM 内容通过 `strm.url_template` 渲染，默认模板：

```text
{base_url}/{encoded_filename}?pickcode={encoded_pickcode}
```

支持变量：

```text
{url}
{base_url}
{filename}
{encoded_filename}
{pickcode}
{encoded_pickcode}
{path}
{basename}
```

`{url}` 表示默认 URL，即：

```text
{base_url}/{encoded_filename}?pickcode={encoded_pickcode}
```

失败规则：

- `strm.base_url` 为空：任务失败。
- `target_item.path` 缺失：任务失败。
- `target_item.name` 缺失：任务失败。
- `target_item.pickcode` 缺失：任务失败。
- 模板包含不支持的占位符：任务失败。
- 输出路径越界或非法：任务失败。

失败时记录 `strm_jobs.status=strm_failed` 和错误信息，不让 webhook 接口因为业务失败直接 500。

路径映射：

```text
115.root_path=/emby
strm.output_dir=/data/strm
```

示例：

```text
MoviePilot path:
/emby/影视/电影/Novembre (2022)/Novembre.2022.mkv

STRM path:
/data/strm/影视/电影/Novembre (2022)/Novembre.2022.strm
```

系统必须防止 `../`、绝对路径拼接、basename 注入等越界写入。生成时只写数据库记录和 `.strm` 文件，不实现播放代理、取链、302 跳转或 115 登录。

## Emby 刷新

STRM 成功后自动刷新 Emby。

需要配置：

```text
emby.server_url
emby.api_key
```

可选配置：

```text
emby.library_id
```

未配置 Emby URL 或 API Key 时跳过刷新。刷新结果记录到 `emby_jobs`。

前端系统状态页提供 Emby 连接测试按钮。

## Telegram 通知

首版只支持 Telegram。

配置项：

```text
telegram.bot_token
telegram.chat_id
telegram.proxy_url
```

未配置 bot token 或 chat id 时静默跳过通知。配置后，STRM 成功或失败都会发送入库结果通知。通知结果记录到 `notification_logs`。

前端系统状态页提供 Telegram 测试按钮。

## 日志与删除边界

Webhook 日志和入库/STRM 日志采用“可追溯，但删除解耦”的设计。

核心原则：

- 日志关系用于追溯，不作为生成依赖。
- 每次新的 `transfer.complete` webhook 都基于当前请求体和当前配置生成 STRM。
- 后续 STRM 生成不依赖历史 `webhook_events`、`media_items`、`strm_jobs` 或 `strm_files`。
- 删除任意日志都不影响后续 STRM 文件生成。
- 任何日志删除操作都不删除磁盘上已生成的 `.strm` 文件。

Webhook 日志删除：

- 删除单条或多条 `webhook_events`。
- 清空时删除全部 `webhook_events`。
- 不删除 `media_items`、`strm_jobs`、`strm_files`。
- 不删除任何 `.strm` 文件。

入库日志删除：

- 删除单条或多条 `media_items` 及其关联数据库记录 `strm_jobs`、`strm_files`。
- 清空时删除全部 `media_items`、`strm_jobs`、`strm_files`。
- 不删除 `webhook_events`。
- 不删除任何 `.strm` 文件。

重解析例外：

- 重解析 webhook 只在对应 `webhook_events` 仍存在时可用。
- 如果 webhook 日志已删除，该条日志不能重解析。
- 这不影响新的 webhook 入库和 STRM 生成。

## 日志保留策略

统一配置：

```text
logs.retention_days
```

该策略同时覆盖：

```text
webhook_events
media_items + strm_jobs + strm_files
```

自动清理规则：

- 应用启动时执行一次。
- 后台每天执行一次。
- 删除超过保留天数的数据库日志。
- Webhook 日志和入库日志分别清理，互不级联。
- 自动清理不删除任何 `.strm` 文件。

前端不提供“按保留策略清理”按钮。

## API 设计

认证：

```text
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
PUT  /api/auth/profile
PUT  /api/auth/password
```

配置：

```text
GET /api/settings
PUT /api/settings
```

Webhook：

```text
POST /api/webhooks/moviepilot
GET  /api/webhook-events
GET  /api/webhook-events/{id}
POST /api/webhook-events/{id}/reparse
DELETE /api/webhook-events/{id}
POST /api/webhook-events/bulk-delete
POST /api/webhook-events/clear
```

入库记录：

```text
GET  /api/media-items
GET  /api/media-items/{id}
DELETE /api/media-items/{id}
POST /api/media-items/bulk-delete
POST /api/media-items/clear
```

状态与测试：

```text
GET  /api/dashboard
GET  /api/system/status
POST /api/emby/test
POST /api/telegram/test
```

## 前端设计

前端采用 Vue 3 + Vite，布局为左侧固定导航。整体风格是紧凑、清晰、偏运维工具的管理后台。

页面：

```text
/login             登录页
/                  仪表盘
/media-items       入库记录
/webhook-events    Webhook 日志
/settings          系统配置
/system            系统状态
```

### 登录页

- 用户名密码登录。
- 默认账号密码为 `admin/admin`。
- 登录成功后进入仪表盘。

### 仪表盘

展示：

- 今日 Webhook 数
- 总 Webhook 数
- STRM 成功数
- STRM 失败数
- 最近错误
- 最近入库记录
- 最近 Webhook 摘要

### 入库记录页

表格主列：

```text
创建时间
媒体标题
入库路径
输出路径
STRM 生成状态（成功/失败）
```

交互：

- 关键词搜索
- 状态筛选
- 分页
- 勾选单条或多条
- 删除所选
- 清空日志
- 展开行查看详情

展开详情展示：

```text
关联 STRM 文件记录
pickcode
播放 URL
STRM 任务 ID
错误信息
原始文件名
媒体类型
```

“删除所选”和“清空日志”都需要弹窗确认。任何删除操作都不删除 `.strm` 文件。

### Webhook 日志页

表格主列：

```text
接收时间
媒体标题
入库路径
来源 IP
解析状态
```

交互：

- 关键词搜索
- 解析状态筛选
- 分页
- 勾选单条或多条
- 删除所选
- 清空日志
- 查看详情
- 重解析当前 webhook

详情展示：

```text
event type
headers
原始 body
解析快照
错误信息
关联入库记录状态（如果仍可追溯）
```

“删除所选”和“清空日志”都需要弹窗确认。删除 webhook 日志不影响入库记录和后续 STRM 生成。

### 系统配置页

配置分组：

```text
认证与 Webhook
STRM
115 路径映射
Emby
Telegram
日志策略
```

功能：

- 修改管理员用户名。
- 修改管理员密码。
- 查看、复制、重新生成和保存 `webhook.token`。
- 显示 MoviePilot webhook URL。
- 配置 `strm.base_url`，该项必填。
- 配置 `strm.output_dir`。
- 配置 `strm.url_template`。
- 配置 `115.root_path`。
- 配置 Emby。
- 配置 Telegram。
- 配置 `logs.retention_days`。

### 系统状态页

展示：

- 服务版本
- Python 版本
- 数据库路径
- STRM 输出目录
- 当前配置摘要
- JWT secret 是否已初始化

操作：

- 测试 Emby 连接。
- 测试 Telegram 通知。

不提供手动 STRM 生成入口。STRM 生成只由 MoviePilot `transfer.complete` webhook 触发。

## 测试策略

后端使用 pytest 覆盖核心流程：

```text
webhook token 鉴权
非 transfer.complete 忽略且不入库
transfer.complete 解析
strm.base_url 必填失败
STRM 路径映射与安全写入
STRM 模板变量与错误占位符
Telegram 未配置跳过
Telegram 配置后调用
Emby 配置后自动刷新
Webhook 日志删除不影响入库日志
入库日志删除不影响 Webhook 日志
任意日志删除不删除 .strm 文件
删除任意日志不影响后续 STRM 生成
logs.retention_days 自动清理 webhook 日志
logs.retention_days 自动清理入库日志
```

前端首版做构建验证：

```bash
npm run build
```

后端本地命令：

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
```

Docker 验证：

```bash
docker compose build
docker compose up
```

## 非目标

首版不实现：

- 115 登录。
- 115 目录枚举。
- 115 真实取链。
- 播放代理。
- 302 跳转播放。
- 手动 STRM 生成入口。
- 多用户权限体系。
- PostgreSQL 支持。
- 前端 e2e 测试。

## 设计检查

本设计明确约束：

- 只在当前项目目录实现。
- 单容器一体化，只映射一个端口。
- SQLite 固定使用 `/data/db/app.db`。
- JWT 密钥系统随机生成并持久化。
- 默认账号密码为 `admin/admin`，后台可修改。
- webhook token 只在后台配置，不使用环境变量。
- Python 使用 3.13，依赖使用 uv 管理。
- webhook 日志与入库日志删除互不影响。
- 所有日志删除都不删除已生成 `.strm` 文件。
- 后续 STRM 生成不依赖历史日志。
