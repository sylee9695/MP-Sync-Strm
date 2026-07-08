<script setup>
import { onMounted, ref } from 'vue'
import { Send, ServerCog } from '@lucide/vue'
import { api } from '../api/client'

const status = ref(null)
const message = ref('')
const error = ref('')
async function load() { status.value = await api.systemStatus() }
async function runTest(kind) { const result = kind === 'emby' ? await api.testEmby() : await api.testTelegram(); message.value = result.message }
onMounted(() => load().catch(err => { error.value = err.message }))
</script>

<template>
  <section>
    <div class="page-head"><div><h1>系统状态</h1><div class="muted">运行路径、版本与外部服务测试</div></div></div>
    <div v-if="message" class="message">{{ message }}</div><div v-if="error" class="error">{{ error }}</div>
    <div class="card detail-stack" v-if="status"><h2>当前状态</h2><div><strong>服务版本</strong><pre>{{ status.version }}</pre></div><div><strong>Python 版本</strong><pre>{{ status.python_version }}</pre></div><div><strong>数据库路径</strong><pre>{{ status.database_path }}</pre></div><div><strong>STRM 输出目录</strong><pre>{{ status.strm_output_dir }}</pre></div><div><strong>JWT secret</strong><pre>{{ status.secret_initialized ? '已初始化' : '未初始化' }}</pre></div><div><strong>配置摘要</strong><pre>{{ JSON.stringify(status.config_summary, null, 2) }}</pre></div><div class="toolbar"><button class="ghost" @click="runTest('emby')"><ServerCog :size="17" />测试 Emby</button><button class="ghost" @click="runTest('telegram')"><Send :size="17" />测试 Telegram</button></div></div>
  </section>
</template>
