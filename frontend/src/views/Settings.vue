<script setup>
import { computed, onMounted, ref } from 'vue'
import { Copy, RefreshCw, Save, Send, ServerCog } from '@lucide/vue'
import { api } from '../api/client'

const settings = ref([])
const savedSettingsSnapshot = ref('')
const message = ref('')
const error = ref('')
const testing = ref('')
const testResults = ref({})
const groups = [
  { id: 'strm', name: 'STRM 生成', description: '配置 STRM 文件写入位置和媒体播放地址模板。', keys: ['strm.base_url', 'strm.output_dir', 'strm.url_template'] },
  { id: 'path-map', name: '115 路径映射', description: '声明 115 网盘中媒体文件所在的根路径。', keys: ['115.root_path'] },
  { id: 'emby', name: 'Emby', description: '用于刷新媒体库和连接 Emby 服务。', keys: ['emby.server_url', 'emby.api_key', 'emby.library_id'], test: 'emby' },
  { id: 'telegram', name: 'Telegram', description: '用于发送入库结果与异常通知。', keys: ['telegram.bot_token', 'telegram.chat_id', 'telegram.proxy_url'], test: 'telegram' },
  { id: 'logs', name: '日志策略', description: '控制 webhook 与任务日志保留时间。', keys: ['logs.retention_days'] }
]
const fieldMeta = {
  'webhook.token': { label: 'Webhook Token', help: 'MoviePilot 请求 webhook 时携带的访问凭证。' },
  'strm.base_url': { label: '媒体访问基础地址', help: 'STRM 文件中用于拼接播放地址的基础 URL。', required: true, placeholder: 'https://example.com/media' },
  'strm.output_dir': { label: 'STRM 输出目录', help: '生成的 .strm 文件保存到此目录。', placeholder: '/data/strm' },
  'strm.url_template': { label: '播放地址模板', help: '支持按服务端约定拼接路径变量，用于生成最终播放 URL。', multiline: true },
  '115.root_path': { label: '115 根路径', help: 'MoviePilot 上报路径对应的 115 网盘根目录。', placeholder: '/云下载/影视' },
  'emby.server_url': { label: 'Emby 服务地址', help: 'Emby API 的访问地址。', placeholder: 'http://emby:8096' },
  'emby.api_key': { label: 'Emby API Key', help: '用于调用媒体库刷新接口的密钥。' },
  'emby.library_id': { label: 'Emby 媒体库 ID', help: '需要刷新或扫描的目标媒体库。' },
  'telegram.bot_token': { label: 'Bot Token', help: 'Telegram BotFather 生成的机器人 token。' },
  'telegram.chat_id': { label: 'Chat ID', help: '接收通知的用户、群组或频道 ID。' },
  'telegram.proxy_url': { label: '代理地址', help: '可选。Telegram 网络受限时填写 HTTP/SOCKS 代理。', placeholder: 'http://127.0.0.1:7890' },
  'logs.retention_days': { label: '日志保留天数', help: '超过该天数的历史日志可被清理。', type: 'number', placeholder: '30' }
}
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
const webhookToken = computed(() => settings.value.find(item => item.key === 'webhook.token')?.value || '')
const webhookUrl = computed(() => `${window.location.origin}/api/webhooks/moviepilot?token=${webhookToken.value}`)
const settingsSignature = computed(() => JSON.stringify(settings.value.map(item => ({ key: item.key, value: item.value ?? '' })).sort((left, right) => left.key.localeCompare(right.key))))
const hasUnsavedChanges = computed(() => savedSettingsSnapshot.value !== '' && settingsSignature.value !== savedSettingsSnapshot.value)
function byKey(key) { return settings.value.find(item => item.key === key) }
function metaFor(key) { return fieldMeta[key] || { label: key, help: '系统配置项。' } }
function settingValue(key) { return byKey(key)?.value || '' }
function templateFields(template) { return Array.from(template.matchAll(/\{([^{}]+)\}/g), match => match[1]) }
const strmPreview = computed(() => {
  const baseUrl = settingValue('strm.base_url').trim().replace(/\/+$/, '')
  if (!baseUrl) return { value: '请先填写媒体访问基础地址', error: true }

  const template = settingValue('strm.url_template').trim() || defaultStrmTemplate
  const unsupportedField = templateFields(template).find(field => !supportedStrmFields.has(field))
  if (unsupportedField) return { value: `无法预览：不支持的模板变量 {${unsupportedField}}`, error: true }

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
  return { value: template.replace(/\{([^{}]+)\}/g, (_, field) => values[field]), error: false }
})
function randomToken() { const bytes = new Uint8Array(24); crypto.getRandomValues(bytes); return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('') }
function updateSavedSnapshot() { savedSettingsSnapshot.value = settingsSignature.value }
async function load() { const result = await api.settings(); settings.value = result.settings; updateSavedSnapshot() }
function normalizedSettings() {
  return settings.value.map(item => ({ ...item, value: item.value == null ? '' : String(item.value) }))
}
async function saveSettings() {
  error.value = ''
  message.value = ''
  try {
    const result = await api.saveSettings(normalizedSettings())
    settings.value = result.settings
    updateSavedSnapshot()
    message.value = '配置已保存'
  } catch (err) {
    error.value = err.message
  }
}
async function runTest(kind) {
  testing.value = kind
  testResults.value = { ...testResults.value, [kind]: null }
  try {
    const result = kind === 'emby' ? await api.testEmby() : await api.testTelegram()
    testResults.value = { ...testResults.value, [kind]: { type: 'success', text: result.message } }
  } catch (err) {
    testResults.value = { ...testResults.value, [kind]: { type: 'error', text: err.message } }
  } finally {
    testing.value = ''
  }
}
function regenerateToken() { const item = byKey('webhook.token'); if (item) item.value = randomToken(); message.value = ''; error.value = '' }
async function copyText(value) { await navigator.clipboard.writeText(value); message.value = '已复制'; error.value = '' }
onMounted(() => load().catch(err => { error.value = err.message }))
</script>

<template>
  <section class="settings-page">
    <div class="page-head">
      <div><h1>系统配置</h1><div class="muted">认证、Webhook、STRM、Emby、Telegram 与日志策略</div></div>
    </div>
    <div v-if="message && !hasUnsavedChanges" class="message settings-alert">{{ message }}</div><div v-if="error && !hasUnsavedChanges" class="error settings-alert">{{ error }}</div>

    <div class="settings-content">
      <section id="webhook" class="settings-panel webhook-panel">
        <div class="panel-head">
          <div><h2>Webhook认证</h2><p>配置 MoviePilot 回调入口的访问凭证和 Webhook 地址。</p></div>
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
              <button class="ghost" type="button" @click.prevent="regenerateToken"><RefreshCw :size="17" />重新生成</button>
            </span>
          </label>
          <label class="setting-row">
            <span class="setting-copy">
              <span class="field-label-row">
                <span class="field-name">MoviePilot Webhook URL</span>
              </span>
              <span class="field-help">复制到 MoviePilot 的 Webhook 配置中。</span>
            </span>
            <span class="setting-control webhook-control">
              <input :value="webhookUrl" readonly />
              <button class="ghost" type="button" @click.prevent="copyText(webhookUrl)"><Copy :size="17" />复制</button>
            </span>
          </label>
        </div>
      </section>

      <section v-for="group in groups" :id="group.id" :key="group.id" class="settings-panel">
        <div class="panel-head">
          <div><h2>{{ group.name }}</h2><p>{{ group.description }}</p></div>
          <div v-if="group.test" class="panel-actions">
            <span
              v-if="testResults[group.test]?.text"
              :class="['test-result', `test-result-${testResults[group.test].type}`]"
            >{{ testResults[group.test].text }}</span>
            <button v-if="group.test === 'emby'" class="ghost" type="button" :disabled="testing === 'emby'" @click="runTest('emby')"><ServerCog :size="17" />{{ testing === 'emby' ? '测试中' : '测试 Emby' }}</button>
            <button v-if="group.test === 'telegram'" class="ghost" type="button" :disabled="testing === 'telegram'" @click="runTest('telegram')"><Send :size="17" />{{ testing === 'telegram' ? '测试中' : '测试 Telegram' }}</button>
          </div>
        </div>
        <div class="settings-rows">
          <label v-for="key in group.keys" :key="key" class="setting-row">
            <template v-if="byKey(key)">
              <span class="setting-copy">
                <span class="field-label-row">
                  <span class="field-name">{{ metaFor(key).label }}</span>
                  <span v-if="metaFor(key).required" class="required">必填</span>
                </span>
                <span class="field-help">{{ metaFor(key).help }}</span>
                <span class="field-key">{{ key }}</span>
              </span>
              <span class="setting-control">
                <textarea
                  v-if="metaFor(key).multiline"
                  v-model="byKey(key).value"
                  :placeholder="metaFor(key).placeholder"
                  rows="3"
                ></textarea>
                <input
                  v-else
                  v-model="byKey(key).value"
                  :placeholder="metaFor(key).placeholder"
                  :type="byKey(key).is_secret && key !== 'webhook.token' ? 'password' : (metaFor(key).type || 'text')"
                />
              </span>
            </template>
          </label>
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
        </div>
      </section>
    </div>
    <div v-if="hasUnsavedChanges" class="settings-save-bar">
      <div class="settings-save-copy">
        <strong>配置有未保存的修改</strong>
        <span>{{ error || '保存后修改才会生效。' }}</span>
      </div>
      <button class="primary" type="button" @click="saveSettings"><Save :size="17" />保存配置</button>
    </div>
  </section>
</template>
