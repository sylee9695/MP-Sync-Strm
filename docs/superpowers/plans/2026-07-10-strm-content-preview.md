# STRM 内容预览 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在系统配置页的 STRM 生成分组中增加随 `strm.base_url` 和 `strm.url_template` 实时更新的只读 STRM 内容预览。

**Architecture:** 在 `Settings.vue` 中使用纯前端计算属性复刻后端模板变量替换规则，示例媒体参数填充无法从配置确定的变量。预览作为 STRM 卡片的额外设置行渲染，错误与正常结果共享统一结构但使用不同样式，不增加 API 请求或后端改动。

**Tech Stack:** Vue 3 `<script setup>`、Vite、JavaScript、CSS

---

## 文件结构

- Modify: `frontend/src/views/Settings.vue` — 示例变量、模板解析、实时计算属性和预览设置行。
- Modify: `frontend/src/styles.css` — 预览只读框和错误状态样式。

### Task 1: 定义预览模板数据

**Files:**
- Modify: `frontend/src/views/Settings.vue:30`

- [ ] **Step 1: 添加默认模板和示例媒体常量**

在 `fieldMeta` 后添加：

```js
const defaultStrmTemplate = '{base_url}/{encoded_filename}?pickcode={encoded_pickcode}'
const strmPreviewSample = {
  filename: 'Example.Movie.2024.mkv',
  pickcode: 'samplepickcode',
  path: '/115/Movies/Example.Movie.2024.mkv',
  basename: 'Example.Movie.2024'
}
const supportedStrmFields = new Set([
  'url',
  'base_url',
  'filename',
  'encoded_filename',
  'pickcode',
  'encoded_pickcode',
  'path',
  'basename'
])
```

- [ ] **Step 2: 添加配置值读取函数**

```js
function settingValue(key) {
  return byKey(key)?.value || ''
}
```

复用现有 `byKey`，避免在计算属性内重复查找逻辑。

### Task 2: 实现实时预览计算

**Files:**
- Modify: `frontend/src/views/Settings.vue:35-55`

- [ ] **Step 1: 添加模板变量解析函数**

```js
function templateFields(template) {
  return Array.from(template.matchAll(/\{([^{}]+)\}/g), match => match[1])
}
```

- [ ] **Step 2: 添加预览计算属性**

```js
const strmPreview = computed(() => {
  const baseUrl = settingValue('strm.base_url').trim().replace(/\/+$/, '')
  if (!baseUrl) return { value: '请先填写媒体访问基础地址', error: true }

  const template = settingValue('strm.url_template').trim() || defaultStrmTemplate
  const unsupportedField = templateFields(template).find(field => !supportedStrmFields.has(field))
  if (unsupportedField) {
    return { value: `无法预览：不支持的模板变量 {${unsupportedField}}`, error: true }
  }

  const encodedFilename = encodeURIComponent(strmPreviewSample.filename)
  const encodedPickcode = encodeURIComponent(strmPreviewSample.pickcode)
  const defaultUrl = `${baseUrl}/${encodedFilename}?pickcode=${encodedPickcode}`
  const values = {
    url: defaultUrl,
    base_url: baseUrl,
    filename: strmPreviewSample.filename,
    encoded_filename: encodedFilename,
    pickcode: strmPreviewSample.pickcode,
    encoded_pickcode: encodedPickcode,
    path: strmPreviewSample.path,
    basename: strmPreviewSample.basename
  }

  const value = template.replace(/\{([^{}]+)\}/g, (_, field) => values[field])
  return { value, error: false }
})
```

该计算属性直接依赖两个设置项的响应式 `value`，输入变化后 Vue 自动重新计算。

### Task 3: 渲染 STRM 内容预览

**Files:**
- Modify: `frontend/src/views/Settings.vue:105-135`

- [ ] **Step 1: 在 STRM 分组字段循环后添加预览行**

在通用 `label v-for` 结束后、`.settings-rows` 关闭前添加：

```vue
<div v-if="group.id === 'strm'" class="setting-row strm-preview-row">
  <span class="setting-copy">
    <span class="field-label-row">
      <span class="field-name">STRM 内容预览</span>
    </span>
    <span class="field-help">使用示例文件名和 pickcode 实时生成，不会写入文件。</span>
  </span>
  <span class="setting-control">
    <input
      :class="['strm-preview-input', { 'strm-preview-error': strmPreview.error }]"
      :value="strmPreview.value"
      readonly
    />
  </span>
</div>
```

- [ ] **Step 2: 确认预览位于三个 STRM 配置项之后**

保持 `groups` 中 STRM keys 顺序不变：`strm.base_url`、`strm.output_dir`、`strm.url_template`。预览不是设置项，不进入保存请求。

### Task 4: 添加预览样式

**Files:**
- Modify: `frontend/src/styles.css:104`

- [ ] **Step 1: 添加预览区域样式**

```css
.strm-preview-row { background: #fbfcfd; }
.strm-preview-input { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; color: #174f88; background: #f7fafc; }
.strm-preview-input[readonly] { cursor: text; }
.strm-preview-input.strm-preview-error { border-color: #f0c0bd; background: #fff7f6; color: #b42318; }
```

- [ ] **Step 2: 保持现有响应式布局**

预览复用 `.setting-row` 和 `.setting-control`，无需增加新的媒体查询；在 `max-width: 640px` 时自动变为上下排列。

### Task 5: 验证源码、构建和部署

**Files:**
- Verify: `frontend/src/views/Settings.vue`
- Verify: `frontend/src/styles.css`

- [ ] **Step 1: 检查默认模板、支持变量和预览计算存在**

Run:

```bash
rg -n "defaultStrmTemplate|strmPreviewSample|supportedStrmFields|function templateFields|const strmPreview = computed" frontend/src/views/Settings.vue
```

Expected: 所有预览计算单元均存在。

- [ ] **Step 2: 检查预览只在 STRM 分组渲染**

Run:

```bash
rg -n "group\.id === 'strm'|STRM 内容预览|strm-preview-input|readonly" frontend/src/views/Settings.vue
```

Expected: 预览条件、标题、只读框均存在。

- [ ] **Step 3: 检查样式**

Run:

```bash
rg -n 'strm-preview-row|strm-preview-input|strm-preview-error' frontend/src/styles.css
```

Expected: 正常和错误状态样式均存在。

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

- [ ] **Step 6: 验证页面和打包产物**

Run:

```bash
curl -fsS http://127.0.0.1:8000/settings -o /tmp/mpsync-settings-preview.html
asset=$(rg -o '/assets/[^" ]+\.js' /tmp/mpsync-settings-preview.html | head -n1)
curl -fsS "http://127.0.0.1:8000${asset}" -o /tmp/mpsync-preview-app.js
rg -o 'STRM 内容预览|Example\.Movie\.2024\.mkv|samplepickcode|请先填写媒体访问基础地址|无法预览' /tmp/mpsync-preview-app.js | sort -u
docker compose ps
```

Expected: 页面与静态资源请求成功，预览标题、示例值和错误提示均存在于打包产物，容器保持运行。

## 约束说明

- 仓库没有前端测试框架，不为本次计算型 UI 功能额外引入测试依赖。
- 前端实现必须覆盖后端当前支持的八个模板变量。
- 不修改后端 STRM 生成逻辑、设置 API 或数据库。
- 不自动创建 Git 提交。
