# 仪表盘时间比较与错误响应优化设计

## 目标

修复仪表盘接口比较 SQLite 无时区时间与 UTC 有时区时间时触发的 `TypeError`，并增强前端 API 客户端对非 JSON 错误响应的容错，避免向用户显示误导性的 JSON 解析错误。

## 后端根因修复

SQLite 通过 SQLModel 读取 `datetime` 字段时可能返回无 `tzinfo` 的时间，而应用生成的今日 UTC 起点带 `timezone.utc`。Python 禁止比较无时区和有时区时间。

新增统一 UTC 归一化函数：

- 输入时间带时区时，转换为 UTC。
- 输入时间不带时区时，按数据库约定视为 UTC，并补充 `timezone.utc`。
- 仪表盘统计“今日 Webhook”时，先归一化每条 `received_at` 再比较。
- 今日起点继续使用 UTC，保持数据库写入和现有统计语义一致。

## 后端测试

- 新增仪表盘接口回归测试。
- 在测试数据库写入一条无时区的今日 Webhook 事件和一条无时区的昨日事件。
- 调用 `/api/dashboard`，断言返回 `200`。
- 断言 `webhook_today` 只统计今日事件，`webhook_total` 统计两条事件。
- 测试应在修复前稳定复现 `500`，修复后通过。

## 前端错误响应容错

当前 API 客户端对所有非空响应直接执行 `JSON.parse`。当 FastAPI 返回纯文本 `Internal Server Error` 时，前端会抛出 `Unexpected token 'I'`，覆盖真正的服务器错误。

修改响应处理规则：

- 响应体为空时返回 `null`。
- `Content-Type` 包含 `application/json` 时解析 JSON。
- 其他响应类型保留原始文本，不执行 JSON 解析。
- 非成功响应的错误信息优先级：
  1. JSON 响应中的 `detail`
  2. JSON 响应中的 `message`
  3. 非 JSON 响应的非空文本
  4. `HTTP {状态码}`
- 成功但响应声明为 JSON 且内容损坏时，仍抛出明确的解析异常，不静默吞掉数据错误。

## 前端验证

仓库没有前端测试框架，本次不引入新依赖。通过源码结构检查和 Vite 生产构建验证：

- API 客户端读取响应 `content-type`。
- 非 JSON 文本不会进入 `JSON.parse`。
- Vite 生产构建成功。

## 实现范围

- 在后端路由模块增加 UTC 时间归一化辅助函数并用于仪表盘统计。
- 在后端测试中增加仪表盘回归测试。
- 修改前端 `request` 函数的响应解析和错误消息选择。
- 不修改数据库结构、API 响应结构或仪表盘 UI 布局。

## 验收标准

- `/api/dashboard` 不再出现 `can't compare offset-naive and offset-aware datetimes`。
- 仪表盘页面能正常加载统计数据。
- 后端纯文本 500 响应在前端显示 `Internal Server Error`，不再显示 `Unexpected token`。
- 后端完整测试通过。
- 前端生产构建通过。
- Docker 服务重建后首页和仪表盘接口正常响应。
