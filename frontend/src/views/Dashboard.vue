<script setup>
import { onMounted, ref } from 'vue'
import { RefreshCw } from '@lucide/vue'
import { api } from '../api/client'

const stats = ref(null)
const error = ref('')
const loading = ref(false)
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

async function load() {
  loading.value = true
  error.value = ''
  try {
    stats.value = await api.dashboard()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <section>
    <div class="page-head">
      <div><h1>仪表盘</h1><div class="muted">Webhook 与 STRM 入库状态</div></div>
      <button class="ghost" @click="load" :disabled="loading"><RefreshCw :size="17" />刷新</button>
    </div>
    <div v-if="error" class="card error">{{ error }}</div>
    <div class="grid stats-grid">
      <div class="card"><div class="muted">今日 Webhook</div><div class="stat-value">{{ stats?.webhook_today ?? 0 }}</div></div>
      <div class="card"><div class="muted">总 Webhook</div><div class="stat-value">{{ stats?.webhook_total ?? 0 }}</div></div>
      <div class="card"><div class="muted">STRM 成功</div><div class="stat-value status-ok">{{ stats?.strm_ready ?? 0 }}</div></div>
      <div class="card"><div class="muted">STRM 失败</div><div class="stat-value status-error">{{ stats?.strm_failed ?? 0 }}</div></div>
    </div>
    <div class="grid two-col section-gap">
      <div class="card"><h2>最近入库</h2><div class="table-wrap"><table><thead><tr><th>媒体标题</th><th>状态</th></tr></thead><tbody><tr v-for="item in stats?.recent_media || []" :key="item.id"><td>{{ item.title || '-' }}</td><td><span :class="['status-badge', `status-${displayStatus(item.status).tone}`]">{{ displayStatus(item.status).label }}</span></td></tr><tr v-if="!stats?.recent_media?.length"><td colspan="2" class="muted">暂无记录</td></tr></tbody></table></div></div>
      <div class="card"><h2>最近错误</h2><div class="table-wrap"><table><thead><tr><th>媒体标题</th><th>错误</th></tr></thead><tbody><tr v-for="item in stats?.recent_errors || []" :key="item.id"><td>{{ item.media_title || '-' }}</td><td class="error">{{ item.error_message || '-' }}</td></tr><tr v-if="!stats?.recent_errors?.length"><td colspan="2" class="muted">暂无错误</td></tr></tbody></table></div></div>
    </div>
  </section>
</template>
