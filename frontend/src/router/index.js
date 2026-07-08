import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '../api/client'
import Dashboard from '../views/Dashboard.vue'
import Login from '../views/Login.vue'
import MediaRecords from '../views/MediaRecords.vue'
import Settings from '../views/Settings.vue'
import SystemStatus from '../views/SystemStatus.vue'
import WebhookLogs from '../views/WebhookLogs.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Login, meta: { public: true } },
    { path: '/', component: Dashboard },
    { path: '/media-items', component: MediaRecords },
    { path: '/webhook-events', component: WebhookLogs },
    { path: '/settings', component: Settings },
    { path: '/system', component: SystemStatus }
  ]
})

router.beforeEach((to) => {
  if (!to.meta.public && !getToken()) return '/login'
  if (to.path === '/login' && getToken()) return '/'
  return true
})

export default router
