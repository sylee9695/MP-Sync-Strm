<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { LogIn } from '@lucide/vue'
import { api, setToken } from '../api/client'

const router = useRouter()
const username = ref('admin')
const password = ref('admin')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const result = await api.login({ username: username.value, password: password.value })
    setToken(result.access_token)
    router.push('/')
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <form class="card login-card form-grid" @submit.prevent="submit">
      <div>
        <h1>MP Sync Strm</h1>
        <div class="muted">管理 webhook、STRM 和入库链路</div>
      </div>
      <label>用户名<input v-model="username" autocomplete="username" /></label>
      <label>密码<input v-model="password" type="password" autocomplete="current-password" /></label>
      <button class="primary" type="submit" :disabled="loading"><LogIn :size="17" />登录</button>
      <div v-if="error" class="error">{{ error }}</div>
    </form>
  </div>
</template>
