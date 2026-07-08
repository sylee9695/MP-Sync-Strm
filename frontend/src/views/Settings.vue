<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Copy, RefreshCw, Save } from '@lucide/vue'
import { api } from '../api/client'

const settings = ref([])
const profile = reactive({ username: '' })
const password = reactive({ current_password: '', new_password: '' })
const message = ref('')
const error = ref('')
const groups = [
  { name: '认证与 Webhook', keys: ['webhook.token'] },
  { name: 'STRM', keys: ['strm.base_url', 'strm.output_dir', 'strm.url_template'] },
  { name: '115 路径映射', keys: ['115.root_path'] },
  { name: 'Emby', keys: ['emby.server_url', 'emby.api_key', 'emby.library_id'] },
  { name: 'Telegram', keys: ['telegram.bot_token', 'telegram.chat_id', 'telegram.proxy_url'] },
  { name: '日志策略', keys: ['logs.retention_days'] }
]
const webhookToken = computed(() => settings.value.find(item => item.key === 'webhook.token')?.value || '')
const webhookUrl = computed(() => `${window.location.origin}/api/webhooks/moviepilot?token=${webhookToken.value}`)
function byKey(key) { return settings.value.find(item => item.key === key) }
function randomToken() { const bytes = new Uint8Array(24); crypto.getRandomValues(bytes); return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('') }
async function load() { const [me, result] = await Promise.all([api.me(), api.settings()]); profile.username = me.username; settings.value = result.settings }
async function saveSettings() { const result = await api.saveSettings(settings.value); settings.value = result.settings; message.value = '配置已保存' }
async function saveProfile() { const result = await api.updateProfile({ username: profile.username }); profile.username = result.username; message.value = '用户名已保存' }
async function savePassword() { await api.updatePassword({ current_password: password.current_password, new_password: password.new_password }); password.current_password = ''; password.new_password = ''; message.value = '密码已修改' }
function regenerateToken() { const item = byKey('webhook.token'); if (item) item.value = randomToken() }
async function copyText(value) { await navigator.clipboard.writeText(value); message.value = '已复制' }
onMounted(() => load().catch(err => { error.value = err.message }))
</script>

<template>
  <section>
    <div class="page-head"><div><h1>系统配置</h1><div class="muted">认证、Webhook、STRM、Emby、Telegram 与日志策略</div></div><button class="primary" @click="saveSettings"><Save :size="17" />保存配置</button></div>
    <div v-if="message" class="message">{{ message }}</div><div v-if="error" class="error">{{ error }}</div>
    <div class="grid two-col section-gap"><div class="card form-grid"><h2>管理员账号</h2><label>用户名<input v-model="profile.username" /></label><button class="ghost" @click="saveProfile">保存用户名</button></div><div class="card form-grid"><h2>修改密码</h2><label>当前密码<input v-model="password.current_password" type="password" /></label><label>新密码<input v-model="password.new_password" type="password" /></label><button class="ghost" @click="savePassword">保存密码</button></div></div>
    <div class="card section-gap"><h2>MoviePilot Webhook URL</h2><div class="input-row"><input :value="webhookUrl" readonly /><button class="ghost" @click="copyText(webhookUrl)"><Copy :size="17" />复制</button><button class="ghost" @click="regenerateToken"><RefreshCw :size="17" />重新生成 token</button></div></div>
    <div class="grid two-col section-gap"><div v-for="group in groups" :key="group.name" class="card form-grid"><h2>{{ group.name }}</h2><label v-for="key in group.keys" :key="key">{{ key }}<span v-if="key === 'strm.base_url'" class="required">必填</span><input v-if="byKey(key)" v-model="byKey(key).value" :type="byKey(key).is_secret && key !== 'webhook.token' ? 'password' : 'text'" /></label></div></div>
  </section>
</template>
