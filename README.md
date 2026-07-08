# MP Sync Strm

MP Sync Strm 是基于 FastAPI + Vue 3 的 MoviePilot webhook 采集与 115 STRM 自动入库服务。它接收 MoviePilot `transfer.complete` webhook，读取入库路径、文件名和 `target_item.pickcode`，生成 `.strm` 文件，并记录 Webhook 日志、入库记录、STRM 任务、Emby 刷新和 Telegram 通知结果。

## 特性

- 单容器一体化部署，FastAPI 同时托管 API 和 Vue 管理后台。
- SQLite 持久化，默认路径 `/data/db/app.db`。
- JWT 密钥首次启动随机生成并持久化到 `/data/db/secret.key`。
- 默认登录账号密码为 `admin/admin`，请登录后在后台修改。
- 只处理 MoviePilot `transfer.complete`，其他事件鉴权通过后忽略且不入库。
- STRM URL 模板可配置，默认 `{base_url}/{encoded_filename}?pickcode={encoded_pickcode}`。
- Webhook 日志与入库日志删除互不影响，任何日志删除都不会删除已生成的 `.strm` 文件。
- 支持 Emby 自动刷新与 Telegram 通知。

## 非目标

本项目不实现：

- 115 登录。
- 115 目录枚举。
- 115 真实取链。
- 播放代理。
- 302 跳转播放。
- 手动 STRM 生成入口。

STRM 文件内容只按模板写入 URL，实际播放由你配置的 `strm.base_url` 所指向的外部服务或播放器环境负责。

## Docker 部署

```bash
docker compose up -d --build
```

默认只暴露一个端口：

```text
http://服务器IP:8000/
```

默认挂载：

```text
./data:/data
```

容器内关键路径：

```text
/data/db/app.db      SQLite 数据库
/data/db/secret.key  JWT 随机密钥
/data/strm           默认 STRM 输出目录
```

## 首次使用

1. 打开 `http://服务器IP:8000/`。
2. 使用默认账号登录：
   ```text
   用户名：admin
   密码：admin
   ```
3. 在“系统配置”中修改管理员用户名和密码。
4. 配置 `webhook.token`、`strm.base_url`、`strm.output_dir`、`115.root_path`。
5. 在 MoviePilot 中配置 webhook 地址：
   ```text
   http://服务器IP:8000/api/webhooks/moviepilot?token=<后台配置的 webhook.token>
   ```

也可以使用请求头：

```text
X-Webhook-Token: <后台配置的 webhook.token>
```

## STRM 路径映射

示例配置：

```text
115.root_path=/emby
strm.output_dir=/data/strm
```

MoviePilot 入库路径：

```text
/emby/影视/电影/Novembre (2022)/Novembre.2022.mkv
```

生成 STRM：

```text
/data/strm/影视/电影/Novembre (2022)/Novembre.2022.strm
```

默认 STRM 内容模板：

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

`strm.base_url` 必填。为空时，Webhook 会记录失败的 STRM 任务，不生成 `.strm` 文件。

## 本地开发

后端使用 Python 3.13 和 uv：

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
```

前端：

```bash
cd frontend
npm install
npm run dev
npm run build
```

## 验证

```bash
cd backend
uv run pytest -v

cd ../frontend
npm run build

cd ..
docker compose build
```
