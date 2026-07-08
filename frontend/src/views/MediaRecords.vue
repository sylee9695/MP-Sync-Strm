<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RefreshCw, Trash2 } from '@lucide/vue'
import { api } from '../api/client'

const rows = ref([])
const selected = ref([])
const expanded = ref(null)
const total = ref(0)
const message = ref('')
const error = ref('')
const filters = reactive({ keyword: '', status: '', page: 1, page_size: 20 })

async function load() {
  error.value = ''
  const params = { page: filters.page, page_size: filters.page_size }
  if (filters.keyword) params.keyword = filters.keyword
  if (filters.status) params.status = filters.status
  try {
    const result = await api.mediaItems(params)
    rows.value = result.items
    total.value = result.total
    selected.value = []
  } catch (err) { error.value = err.message }
}
function toggleAll(event) { selected.value = event.target.checked ? rows.value.map(row => row.id) : [] }
async function deleteSelected() { if (!selected.value.length || !confirm('确认删除所选日志？')) return; const r = await api.bulkDeleteMedia(selected.value); message.value = `已删除 ${r.deleted} 条日志`; await load() }
async function clearAll() { if (!confirm('确认清空日志？')) return; const r = await api.clearMedia(); message.value = `已清空 ${r.deleted} 条日志`; await load() }
onMounted(load)
</script>

<template>
  <section>
    <div class="page-head"><div><h1>入库记录</h1><div class="muted">STRM 生成日志与文件记录</div></div><button class="ghost" @click="load"><RefreshCw :size="17" />刷新</button></div>
    <div class="toolbar"><input v-model="filters.keyword" placeholder="搜索媒体标题或路径" @keyup.enter="load" /><select v-model="filters.status" @change="load"><option value="">全部状态</option><option value="strm_ready">成功</option><option value="strm_failed">失败</option></select><button class="ghost" :disabled="!selected.length" @click="deleteSelected"><Trash2 :size="17" />删除所选</button><button class="ghost" @click="clearAll"><Trash2 :size="17" />清空日志</button></div>
    <div v-if="message" class="message">{{ message }}</div><div v-if="error" class="error">{{ error }}</div>
    <div class="table-wrap"><table><thead><tr><th><input type="checkbox" :checked="rows.length && selected.length === rows.length" @change="toggleAll" /></th><th>创建时间</th><th>媒体标题</th><th>入库路径</th><th>输出路径</th><th>STRM 生成状态</th></tr></thead><tbody><template v-for="row in rows" :key="row.id"><tr><td><input v-model="selected" type="checkbox" :value="row.id" /></td><td>{{ new Date(row.created_at).toLocaleString() }}</td><td><button class="link-button" @click="expanded = expanded === row.id ? null : row.id">{{ row.title || '-' }}</button></td><td class="path-cell">{{ row.input_path }}</td><td class="path-cell">{{ row.output_path || '-' }}</td><td :class="row.status === 'strm_ready' ? 'status-ok' : 'status-error'">{{ row.status === 'strm_ready' ? '成功' : '失败' }}</td></tr><tr v-if="expanded === row.id"><td></td><td colspan="5"><div class="detail-grid"><div><strong>pickcode</strong><p>{{ row.pickcode || '-' }}</p></div><div><strong>STRM 任务</strong><p>{{ row.strm_job_id || '-' }}</p></div><div><strong>原始文件名</strong><p>{{ row.filename || '-' }}</p></div><div><strong>媒体类型</strong><p>{{ row.media_type || '-' }}</p></div><div class="wide"><strong>错误信息</strong><p class="error">{{ row.error_message || '-' }}</p></div><div class="wide"><strong>关联 STRM 文件记录</strong><div class="nested-list" v-for="file in row.strm_files" :key="file.id"><div>{{ file.output_path }}</div><div>{{ file.playback_url }}</div></div><p v-if="!row.strm_files?.length" class="muted">暂无文件记录</p></div></div></td></tr></template><tr v-if="!rows.length"><td colspan="6" class="muted">暂无记录</td></tr></tbody></table></div>
    <div class="muted pager">共 {{ total }} 条</div>
  </section>
</template>
