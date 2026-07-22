<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RefreshCw, RotateCcw, Trash2 } from '@lucide/vue'
import { api } from '../api/client'

const rows = ref([])
const selected = ref([])
const detail = ref(null)
const total = ref(0)
const message = ref('')
const error = ref('')
const filters = reactive({ keyword: '', status: '', page: 1, page_size: 20 })
const statusMeta = {
  strm_ready: { label: '成功', tone: 'success' },
  strm_failed: { label: '失败', tone: 'error' },
  parsed: { label: '处理中', tone: 'pending' },
  skipped: { label: '已跳过', tone: 'muted' }
}

function displayStatus(status) {
  if (!status) return { label: '-', tone: 'muted' }
  return statusMeta[status] || { label: status, tone: 'muted' }
}

function rowStatus(row) {
  return row.process_status || row.parse_status
}

async function load() {
  error.value = ''
  const params = { page: filters.page, page_size: filters.page_size }
  if (filters.keyword) params.keyword = filters.keyword
  if (filters.status) params.status = filters.status
  try { const result = await api.webhookEvents(params); rows.value = result.items; total.value = result.total; selected.value = [] } catch (err) { error.value = err.message }
}
async function showDetail(row) { detail.value = await api.webhookEvent(row.id) }
function toggleAll(event) { selected.value = event.target.checked ? rows.value.map(row => row.id) : [] }
async function deleteSelected() { if (!selected.value.length || !confirm('确认删除所选日志？')) return; const r = await api.bulkDeleteWebhooks(selected.value); message.value = `已删除 ${r.deleted} 条日志`; detail.value = null; await load() }
async function clearAll() { if (!confirm('确认清空日志？')) return; const r = await api.clearWebhooks(); message.value = `已清空 ${r.deleted} 条日志`; detail.value = null; await load() }
async function reparse() { if (!detail.value) return; const result = await api.reparseWebhook(detail.value.id); message.value = `重解析完成：${displayStatus(result.process_status).label}`; await load(); detail.value = await api.webhookEvent(detail.value.id) }
onMounted(load)
</script>

<template>
  <section>
    <div class="page-head"><div><h1>Webhook 日志</h1><div class="muted">仅保存 transfer.complete 原始日志</div></div><button class="ghost" @click="load"><RefreshCw :size="17" />刷新</button></div>
    <div class="toolbar"><input v-model="filters.keyword" placeholder="搜索媒体标题或路径" @keyup.enter="load" /><select v-model="filters.status" @change="load"><option value="">全部状态</option><option value="parsed">处理中</option><option value="strm_ready">成功</option><option value="strm_failed">失败</option><option value="skipped">已跳过</option></select><button class="ghost" :disabled="!selected.length" @click="deleteSelected"><Trash2 :size="17" />删除所选</button><button class="ghost" @click="clearAll"><Trash2 :size="17" />清空日志</button></div>
    <div v-if="message" class="message">{{ message }}</div><div v-if="error" class="error">{{ error }}</div>
    <div class="split-layout"><div class="table-wrap"><table><thead><tr><th><input type="checkbox" :checked="rows.length && selected.length === rows.length" @change="toggleAll" /></th><th>接收时间</th><th>媒体标题</th><th>入库路径</th><th>来源 IP</th><th>解析状态</th></tr></thead><tbody><tr v-for="row in rows" :key="row.id"><td><input v-model="selected" type="checkbox" :value="row.id" /></td><td>{{ new Date(row.received_at).toLocaleString() }}</td><td><button class="link-button" @click="showDetail(row)">{{ row.media_title || '-' }}</button></td><td class="path-cell">{{ row.input_path || '-' }}</td><td>{{ row.source_ip || '-' }}</td><td><span :class="['status-badge', `status-${displayStatus(rowStatus(row)).tone}`]">{{ displayStatus(rowStatus(row)).label }}</span></td></tr><tr v-if="!rows.length"><td colspan="6" class="muted">暂无记录</td></tr></tbody></table></div><aside class="card detail-panel"><div class="page-head compact"><h2>详情</h2><button v-if="detail" class="ghost" @click="reparse"><RotateCcw :size="17" />重解析</button></div><div v-if="detail" class="detail-stack"><div><strong>event type</strong><pre>{{ detail.event_type || '-' }}</pre></div><div><strong>headers</strong><pre>{{ JSON.stringify(detail.headers, null, 2) }}</pre></div><div><strong>原始 body</strong><pre>{{ detail.raw_body }}</pre></div><div><strong>解析快照</strong><pre>{{ JSON.stringify(detail.parsed_payload, null, 2) }}</pre></div><div><strong>错误信息</strong><pre>{{ detail.error_message || '-' }}</pre></div><div><strong>关联入库记录状态</strong><p><span :class="['status-badge', `status-${displayStatus(detail.linked_media_status).tone}`]">{{ displayStatus(detail.linked_media_status).label }}</span></p></div></div><p v-else class="muted">选择一条日志查看详情</p></aside></div>
    <div class="muted pager">共 {{ total }} 条</div>
  </section>
</template>
