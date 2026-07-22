# Webhook 日志状态标签 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Webhook 日志中的原始状态值统一转换为中文彩色标签，并覆盖列表、筛选、重解析提示和详情状态。

**Architecture:** 在 `WebhookLogs.vue` 内集中定义状态元数据和解析函数，所有页面状态展示通过同一函数获取文字与样式类型。共享 CSS 增加紧凑状态标签样式，不修改后端 API 或状态存储。

**Tech Stack:** Vue 3 `<script setup>`、Vite、CSS

---

## 文件结构

- Modify: `frontend/src/views/WebhookLogs.vue` — 状态元数据、解析函数和统一状态展示。
- Modify: `frontend/src/styles.css` — 成功、失败、处理中、已跳过和未知状态标签样式。

### Task 1: 集中定义状态映射

**Files:**
- Modify: `frontend/src/views/WebhookLogs.vue:6`

- [ ] **Step 1: 添加状态元数据**

在响应式状态定义之后添加：

```js
const statusMeta = {
  strm_ready: { label: '成功', tone: 'success' },
  strm_failed: { label: '失败', tone: 'error' },
  parsed: { label: '处理中', tone: 'pending' },
  skipped: { label: '已跳过', tone: 'muted' }
}
```

- [ ] **Step 2: 添加状态解析函数**

```js
function displayStatus(status) {
  if (!status) return { label: '-', tone: 'muted' }
  return statusMeta[status] || { label: status, tone: 'muted' }
}
```

该函数对未知状态保留原始值，对空状态显示 `-`。

- [ ] **Step 3: 添加列表状态选择函数**

```js
function rowStatus(row) {
  return row.process_status || row.parse_status
}
```

保持当前优先使用 `process_status`、缺失时回退 `parse_status` 的逻辑。

### Task 2: 统一页面状态文案

**Files:**
- Modify: `frontend/src/views/WebhookLogs.vue:25-34`

- [ ] **Step 1: 修改重解析完成提示**

将原始状态值替换为中文状态：

```js
async function reparse() {
  if (!detail.value) return
  const result = await api.reparseWebhook(detail.value.id)
  message.value = `重解析完成：${displayStatus(result.process_status).label}`
  await load()
  detail.value = await api.webhookEvent(detail.value.id)
}
```

- [ ] **Step 2: 统一筛选下拉框文案**

保留提交给 API 的原始值，只修改用户可见文字：

```vue
<select v-model="filters.status" @change="load">
  <option value="">全部状态</option>
  <option value="parsed">处理中</option>
  <option value="strm_ready">成功</option>
  <option value="strm_failed">失败</option>
  <option value="skipped">已跳过</option>
</select>
```

- [ ] **Step 3: 将列表状态列改为彩色标签**

```vue
<td>
  <span :class="['status-badge', `status-${displayStatus(rowStatus(row)).tone}`]">
    {{ displayStatus(rowStatus(row)).label }}
  </span>
</td>
```

- [ ] **Step 4: 将详情关联状态改为彩色标签**

```vue
<div>
  <strong>关联入库记录状态</strong>
  <p>
    <span :class="['status-badge', `status-${displayStatus(detail.linked_media_status).tone}`]">
      {{ displayStatus(detail.linked_media_status).label }}
    </span>
  </p>
</div>
```

### Task 3: 增加状态标签样式

**Files:**
- Modify: `frontend/src/styles.css:75`

- [ ] **Step 1: 添加基础标签样式**

```css
.status-badge { display: inline-flex; align-items: center; min-height: 24px; border: 1px solid transparent; border-radius: 999px; padding: 2px 9px; font-size: 12px; font-weight: 700; line-height: 1; white-space: nowrap; }
```

- [ ] **Step 2: 添加四种语义配色**

```css
.status-success { border-color: #b7dfc4; background: #edf8f0; color: #19733a; }
.status-error { border-color: #f0c0bd; background: #fff1f0; color: #b42318; }
.status-pending { border-color: #bad7f2; background: #edf5fd; color: #175a96; }
.status-muted { border-color: #d8dee4; background: #f3f5f7; color: #5f6973; }
```

### Task 4: 验证源码、构建与部署

**Files:**
- Verify: `frontend/src/views/WebhookLogs.vue`
- Verify: `frontend/src/styles.css`

- [ ] **Step 1: 检查状态映射覆盖**

Run:

```bash
rg -n "strm_ready:.*成功|strm_failed:.*失败|parsed:.*处理中|skipped:.*已跳过|function displayStatus|function rowStatus" frontend/src/views/WebhookLogs.vue
```

Expected: 四种映射和两个函数均存在。

- [ ] **Step 2: 检查页面不再直接插值原始状态**

Run:

```bash
! rg '\{\{ row\.process_status \|\| row\.parse_status \}\}|\{\{ detail\.linked_media_status \|\| .- .\}\}|重解析完成：\$\{r\.process_status\}' frontend/src/views/WebhookLogs.vue
```

Expected: 命令退出码为 `0`。

- [ ] **Step 3: 检查标签样式**

Run:

```bash
rg -n 'status-badge|status-success|status-error|status-pending|status-muted' frontend/src/styles.css
```

Expected: 基础样式和四种语义配色均存在。

- [ ] **Step 4: 运行前端生产构建**

Run:

```bash
npm --prefix frontend run build
```

Expected: Vite 输出 `built in`，命令退出码为 `0`。

- [ ] **Step 5: 重新构建 Docker 服务**

Run:

```bash
docker compose up -d --build
```

Expected: 镜像构建成功，`mp-sync-strm` 容器处于 `Up` 状态。

- [ ] **Step 6: 验证页面静态资源和构建文案**

Run:

```bash
curl -fsS http://127.0.0.1:8000/webhook-events -o /tmp/mpsync-webhook-events.html
asset=$(rg -o '/assets/[^" ]+\.js' /tmp/mpsync-webhook-events.html | head -n1)
curl -fsS "http://127.0.0.1:8000${asset}" -o /tmp/mpsync-app.js
rg -o '成功|失败|处理中|已跳过' /tmp/mpsync-app.js | sort -u
docker compose ps
```

Expected: 页面与 JS 请求成功，四个中文状态均存在于打包产物，容器保持运行。

## 约束说明

- 仓库没有前端测试框架，不为本次展示调整额外引入测试依赖。
- 不修改后端原始状态值、查询参数或 API 响应。
- 不自动创建 Git 提交。
