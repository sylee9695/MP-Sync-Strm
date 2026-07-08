<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BarChart3, FileClock, LogOut, ScrollText, ServerCog, Settings } from '@lucide/vue'
import { clearToken, getToken } from './api/client'

const route = useRoute()
const router = useRouter()
const isAuthed = computed(() => Boolean(getToken()))
const navItems = [
  { path: '/', label: '仪表盘', icon: BarChart3 },
  { path: '/media-items', label: '入库记录', icon: FileClock },
  { path: '/webhook-events', label: 'Webhook 日志', icon: ScrollText },
  { path: '/settings', label: '系统配置', icon: Settings },
  { path: '/system', label: '系统状态', icon: ServerCog }
]

function logout() {
  clearToken()
  router.push('/login')
}
</script>

<template>
  <RouterView v-if="route.path === '/login'" />
  <div v-else class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">MP</div>
        <div>
          <strong>MP Sync Strm</strong>
          <span>Webhook 入库</span>
        </div>
      </div>
      <nav class="nav-list">
        <RouterLink v-for="item in navItems" :key="item.path" :to="item.path" class="nav-link">
          <component :is="item.icon" :size="18" />
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>
      <button v-if="isAuthed" class="nav-link nav-button" type="button" @click="logout">
        <LogOut :size="18" />
        <span>退出登录</span>
      </button>
    </aside>
    <main class="main-panel">
      <RouterView />
    </main>
  </div>
</template>
