# 系统配置页 Webhook 布局优化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 删除系统配置页的配置分组菜单，将 Webhook Token 与 MoviePilot Webhook URL 按指定顺序合并到全宽的“Webhook认证”卡片。

**Architecture:** 保持现有设置数据、API 调用和业务函数不变，仅调整 `Settings.vue` 的分组定义与模板结构，并清理 `styles.css` 中不再使用的侧栏布局样式。Webhook 专用卡片复用现有字段说明和输入控件风格，其他配置分组继续由 `groups` 数组循环渲染。

**Tech Stack:** Vue 3 `<script setup>`、Vite、CSS、Lucide Vue

---

## 文件结构

- Modify: `frontend/src/views/Settings.vue` — 定义非 Webhook 配置分组，渲染合并后的 Webhook认证卡片和其余配置卡片。
- Modify: `frontend/src/styles.css` — 删除侧栏布局样式，增加 Webhook 操作行和全宽单列响应式样式。

### Task 1: 调整配置分组数据

**Files:**
- Modify: `frontend/src/views/Settings.vue:8`

- [ ] **Step 1: 从通用分组数组移除 Webhook 分组**

将 `groups` 定义改为只包含通用配置卡片，避免 Webhook Token 被通用循环重复渲染：

```js
const groups = [
  { id: 'strm', name: 'STRM 生成', description: '配置 STRM 文件写入位置和媒体播放地址模板。', keys: ['strm.base_url', 'strm.output_dir', 'strm.url_template'] },
  { id: 'path-map', name: '115 路径映射', description: '声明 115 网盘中媒体文件所在的根路径。', keys: ['115.root_path'] },
  { id: 'emby', name: 'Emby', description: '用于刷新媒体库和连接 Emby 服务。', keys: ['emby.server_url', 'emby.api_key', 'emby.library_id'], test: 'emby' },
  { id: 'telegram', name: 'Telegram', description: '用于发送入库结果与异常通知。', keys: ['telegram.bot_token', 'telegram.chat_id', 'telegram.proxy_url'], test: 'telegram' },
  { id: 'logs', name: '日志策略', description: '控制 webhook 与任务日志保留时间。', keys: ['logs.retention_days'] }
]
```

- [ ] **Step 2: 保持 Webhook 数据逻辑不变**

确认以下现有计算属性和函数继续直接使用 `webhook.token`，不修改 API 数据结构：

```js
const webhookToken = computed(() => settings.value.find(item => item.key === 'webhook.token')?.value || '')
const webhookUrl = computed(() => `${window.location.origin}/api/webhooks/moviepilot?token=${webhookToken.value}`)
function regenerateToken() { const item = byKey('webhook.token'); if (item) item.value = randomToken() }
```

### Task 2: 合并 Webhook认证卡片

**Files:**
- Modify: `frontend/src/views/Settings.vue:76`

- [ ] **Step 1: 删除配置分组菜单和双栏外壳**

移除 `<aside class="settings-nav">`，并将配置卡片直接放入单列容器：

```vue
<div class="settings-content">
  <!-- Webhook认证卡片和其他配置卡片 -->
</div>
```

- [ ] **Step 2: 将 Webhook Token 渲染为第一行**

新增标题为“Webhook认证”的首张卡片，并复用字段元数据：

```vue
<section id="webhook" class="settings-panel webhook-panel">
  <div class="panel-head">
    <div>
      <h2>Webhook认证</h2>
      <p>配置 MoviePilot 回调入口的访问凭证和 Webhook 地址。</p>
    </div>
  </div>
  <div class="settings-rows">
    <label v-if="byKey('webhook.token')" class="setting-row">
      <span class="setting-copy">
        <span class="field-label-row">
          <span class="field-name">{{ metaFor('webhook.token').label }}</span>
        </span>
        <span class="field-help">{{ metaFor('webhook.token').help }}</span>
        <span class="field-key">webhook.token</span>
      </span>
      <span class="setting-control webhook-control">
        <input v-model="byKey('webhook.token').value" type="text" />
        <button class="ghost" type="button" @click.prevent="regenerateToken">
          <RefreshCw :size="17" />重新生成
        </button>
      </span>
    </label>
```

- [ ] **Step 3: 将 MoviePilot Webhook URL 渲染为第二行**

在同一卡片中紧接 Token 行添加 URL 行：

```vue
    <label class="setting-row">
      <span class="setting-copy">
        <span class="field-label-row">
          <span class="field-name">MoviePilot Webhook URL</span>
        </span>
        <span class="field-help">复制到 MoviePilot 的 Webhook 配置中。</span>
      </span>
      <span class="setting-control webhook-control">
        <input :value="webhookUrl" readonly />
        <button class="ghost" type="button" @click.prevent="copyText(webhookUrl)">
          <Copy :size="17" />复制
        </button>
      </span>
    </label>
  </div>
</section>
```

- [ ] **Step 4: 保留其他分组循环**

在 Webhook认证卡片后继续使用原有 `v-for="group in groups"` 卡片结构，保留 Emby、Telegram 测试按钮及所有输入类型判断。

### Task 3: 优化全宽与响应式样式

**Files:**
- Modify: `frontend/src/styles.css:94`

- [ ] **Step 1: 删除侧栏布局样式**

移除 `.settings-layout`、`.settings-nav`、`.settings-nav-title` 以及对应媒体查询规则，避免残留无效宽度和 sticky 布局。

- [ ] **Step 2: 让配置内容使用全宽单列**

设置统一的卡片间距：

```css
.settings-content { display: grid; gap: 16px; }
.settings-panel { overflow: hidden; border: 1px solid #e1e6eb; border-radius: 8px; background: #ffffff; box-shadow: 0 1px 2px rgba(31, 41, 51, .04); }
```

- [ ] **Step 3: 增加 Webhook 输入框操作布局**

```css
.webhook-control { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; }
.webhook-control input { min-width: 0; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; }
.webhook-control button { justify-content: center; white-space: nowrap; }
```

- [ ] **Step 4: 调整窄屏布局**

在现有 `max-width: 640px` 媒体查询中增加：

```css
.webhook-control { grid-template-columns: 1fr; }
.webhook-control button { width: 100%; }
```

并从 `max-width: 980px`、`max-width: 560px` 查询中删除 `.settings-layout`、`.settings-nav` 和 `.webhook-toolbar` 的旧规则。

### Task 4: 验证页面结构与生产构建

**Files:**
- Verify: `frontend/src/views/Settings.vue`
- Verify: `frontend/src/styles.css`

- [ ] **Step 1: 检查旧侧栏和旧标题已删除**

Run:

```bash
! rg 'settings-nav|settings-layout|认证与 Webhook|id="webhook-url"' frontend/src/views/Settings.vue frontend/src/styles.css
```

Expected: 命令退出码为 `0`，表示未找到旧布局标识。

- [ ] **Step 2: 检查新结构和顺序存在**

Run:

```bash
rg -n 'Webhook认证|webhook\.token|MoviePilot Webhook URL|webhook-control' frontend/src/views/Settings.vue frontend/src/styles.css
```

Expected: `Settings.vue` 中 Webhook Token 模板位于 MoviePilot Webhook URL 模板之前，且样式文件包含 `webhook-control`。

- [ ] **Step 3: 运行前端生产构建**

Run:

```bash
cd frontend && npm run build
```

Expected: Vite 输出 `built in`，命令退出码为 `0`。

- [ ] **Step 4: 重新构建并启动 Docker 服务**

Run:

```bash
docker compose up -d --build
```

Expected: 镜像构建完成，`mp-sync-strm` 容器状态为 `Up`，端口映射为 `0.0.0.0:8000->8000/tcp`。

- [ ] **Step 5: 验证页面与静态资源**

Run:

```bash
curl -fsS http://127.0.0.1:8000/settings -o /tmp/mpsync-settings.html
asset=$(rg -o '/assets/[^" ]+\.js' /tmp/mpsync-settings.html | head -n1)
curl -fsS -o /dev/null "http://127.0.0.1:8000${asset}"
docker compose ps
```

Expected: 页面和 JS 静态资源请求成功，容器保持运行。

## 约束说明

- 仓库没有前端测试框架，且仓库规范要求不要为无测试项目额外引入测试体系，因此本次使用结构检查、Vite 生产构建和运行时 HTTP 验证。
- 不修改后端接口或数据库结构。
- 不自动创建 Git 提交；提交由用户明确要求后执行。
