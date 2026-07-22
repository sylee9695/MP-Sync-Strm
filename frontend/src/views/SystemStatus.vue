<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api/client'

const status = ref(null)
const error = ref('')
async function load() { status.value = await api.systemStatus() }
onMounted(() => load().catch(err => { error.value = err.message }))
</script>

<template>
  <section>
    <div class="page-head"><div><h1>系统状态</h1><div class="muted">运行路径与版本信息</div></div></div>
    <div v-if="error" class="error">{{ error }}</div>
    <div class="card detail-stack" v-if="status"><h2>当前状态</h2><div><strong>服务版本</strong><pre>{{ status.version }}</pre></div><div><strong>Python 版本</strong><pre>{{ status.python_version }}</pre></div><div><strong>数据库路径</strong><pre>{{ status.database_path }}</pre></div><div><strong>STRM 输出目录</strong><pre>{{ status.strm_output_dir }}</pre></div></div>
  </section>
</template>
