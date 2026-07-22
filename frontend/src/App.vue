<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BarChart3, FileClock, LogOut, ScrollText, ServerCog, Settings, UserRound, X } from '@lucide/vue'
import { api, clearToken, getToken } from './api/client'

const route = useRoute()
const router = useRouter()
const authStateVersion = ref(0)
const isAuthed = computed(() => {
  authStateVersion.value
  return Boolean(getToken())
})
const profile = reactive({ username: '' })
const password = reactive({ current_password: '', new_password: '' })
const accountMenuRef = ref(null)
const accountMenuOpen = ref(false)
const profileDialogOpen = ref(false)
const accountMessage = ref('')
const accountError = ref('')
const navItems = [
  { path: '/', label: '仪表盘', icon: BarChart3 },
  { path: '/media-items', label: '入库记录', icon: FileClock },
  { path: '/webhook-events', label: 'Webhook 日志', icon: ScrollText },
  { path: '/settings', label: '系统配置', icon: Settings },
  { path: '/system', label: '系统状态', icon: ServerCog }
]

async function loadProfile() {
  if (!isAuthed.value) return
  try {
    const me = await api.me()
    profile.username = me.username
  } catch (err) {
    accountError.value = err.message
  }
}

function refreshAuthState() {
  authStateVersion.value += 1
}

function logout() {
  clearToken()
  refreshAuthState()
  accountMenuOpen.value = false
  profile.username = ''
  router.push('/login')
}

function toggleAccountMenu() {
  accountMenuOpen.value = !accountMenuOpen.value
}

function handleDocumentClick(event) {
  if (!accountMenuOpen.value) return
  if (accountMenuRef.value?.contains(event.target)) return
  accountMenuOpen.value = false
}

function openProfileDialog() {
  accountMenuOpen.value = false
  accountMessage.value = ''
  accountError.value = ''
  profileDialogOpen.value = true
}

function closeProfileDialog() {
  profileDialogOpen.value = false
  password.current_password = ''
  password.new_password = ''
}

async function saveProfile() {
  accountError.value = ''
  accountMessage.value = ''
  try {
    const result = await api.updateProfile({ username: profile.username })
    profile.username = result.username
    accountMessage.value = '用户名已保存'
  } catch (err) {
    accountError.value = err.message
  }
}

async function savePassword() {
  accountError.value = ''
  accountMessage.value = ''
  try {
    await api.updatePassword({ current_password: password.current_password, new_password: password.new_password })
    password.current_password = ''
    password.new_password = ''
    accountMessage.value = '密码已修改'
  } catch (err) {
    accountError.value = err.message
  }
}

onMounted(() => {
  loadProfile()
  document.addEventListener('click', handleDocumentClick)
})
onBeforeUnmount(() => document.removeEventListener('click', handleDocumentClick))
watch(() => route.path, () => {
  refreshAuthState()
  accountMenuOpen.value = false
  if (route.path !== '/login') loadProfile()
})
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
    </aside>
    <div class="app-content">
      <header class="topbar">
        <div class="topbar-spacer"></div>
        <div v-if="isAuthed" ref="accountMenuRef" class="global-user-menu">
          <button class="avatar-button" type="button" aria-label="账号菜单" @click.stop="toggleAccountMenu"><UserRound :size="18" /></button>
          <div v-if="accountMenuOpen" class="account-menu-panel">
            <div class="account-summary">
              <div class="avatar-large"><UserRound :size="23" /></div>
              <div><strong>{{ profile.username || '用户' }}</strong><span>用户 · default</span></div>
            </div>
            <button class="account-menu-item" type="button" @click="openProfileDialog"><UserRound :size="18" />个人资料</button>
            <button class="account-menu-item danger" type="button" @click="logout"><LogOut :size="18" />登出</button>
          </div>
        </div>
      </header>
      <main class="main-panel">
        <RouterView />
      </main>
    </div>

    <div v-if="profileDialogOpen" class="modal-backdrop" @click.self="closeProfileDialog">
      <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="profile-dialog-title">
        <div class="modal-head">
          <div class="modal-title-block"><h2 id="profile-dialog-title">账号设置</h2><p>管理当前管理员账号与登录密码。</p></div>
          <button class="modal-close" type="button" aria-label="关闭" @click="closeProfileDialog"><X :size="17" /></button>
        </div>
        <div v-if="accountMessage" class="message">{{ accountMessage }}</div><div v-if="accountError" class="error">{{ accountError }}</div>
        <div class="modal-section">
          <div class="section-copy"><strong>个人资料</strong><span>用于后台登录和菜单显示。</span></div>
          <div class="section-form">
            <label class="setting-field">
              <span class="field-label-row"><span class="field-name">用户名</span></span>
              <input v-model="profile.username" autocomplete="username" />
            </label>
            <div class="modal-actions"><button class="ghost" type="button" @click="saveProfile">保存用户名</button></div>
          </div>
        </div>
        <div class="modal-section">
          <div class="section-copy"><strong>修改密码</strong><span>输入当前密码后设置新的登录密码。</span></div>
          <div class="section-form">
            <label class="setting-field">
              <span class="field-label-row"><span class="field-name">当前密码</span></span>
              <input v-model="password.current_password" type="password" autocomplete="current-password" />
            </label>
            <label class="setting-field">
              <span class="field-label-row"><span class="field-name">新密码</span></span>
              <input v-model="password.new_password" type="password" autocomplete="new-password" />
            </label>
            <div class="modal-actions"><button class="ghost" type="button" @click="savePassword">保存密码</button></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
