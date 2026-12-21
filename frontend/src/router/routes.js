import AppLayout from '@/layouts/AppLayout.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import Login from '@/views/auth/Login.vue'
import Register from '@/views/auth/Register.vue'
import Dashboard from '@/views/user/Dashboard.vue'

const consolePages = [
  { path: '', component: Dashboard, meta: { title: '概览', icon: 'grid' } },
  { path: 'keys', component: () => import('@/views/user/Keys.vue'), meta: { title: 'API 密钥', icon: 'key' } },
  { path: 'usage', component: () => import('@/views/user/Usage.vue'), meta: { title: '用量明细', icon: 'activity' } },
  {
    path: 'billing',
    component: () => import('@/views/user/Billing.vue'),
    meta: { title: '充值中心', icon: 'wallet' },
  },
  { path: 'pricing', component: () => import('@/views/user/Pricing.vue'), meta: { title: '模型价格', icon: 'tag' } },
  {
    path: 'invite',
    component: () => import('@/views/user/Invite.vue'),
    meta: { title: '邀请好友', icon: 'user-plus' },
  },
  {
    path: 'settings',
    component: () => import('@/views/user/Settings.vue'),
    meta: { title: '个人设置', icon: 'settings' },
  },
]

const adminPages = [
  { path: '', component: () => import('@/views/admin/Overview.vue'), meta: { title: '运营概况', icon: 'trend' } },
  {
    path: 'routing',
    component: () => import('@/views/admin/Routing.vue'),
    meta: { title: '节点分流', icon: 'split' },
  },
  {
    path: 'users',
    component: () => import('@/views/admin/Users.vue'),
    meta: { title: '用户管理', icon: 'users', staff: true },
  },
  { path: 'codes', component: () => import('@/views/admin/Codes.vue'), meta: { title: '兑换码', icon: 'ticket' } },
  { path: 'prices', component: () => import('@/views/admin/Prices.vue'), meta: { title: '模型定价', icon: 'coins' } },
  {
    path: 'settings',
    component: () => import('@/views/admin/Settings.vue'),
    meta: { title: '系统设置', icon: 'sliders' },
  },
]

export const routes = [
  {
    path: '/',
    component: AppLayout,
    meta: { auth: true },
    children: [
      { path: '', meta: { section: '控制台' }, children: consolePages },
      { path: 'admin', meta: { section: '管理后台', admin: true }, children: adminPages },
    ],
  },
  {
    path: '/',
    component: AuthLayout,
    meta: { guest: true },
    children: [
      { path: 'login', component: Login, meta: { title: '登录' } },
      { path: 'register', component: Register, meta: { title: '注册' } },
    ],
  },
  {
    path: '/register/christmas',
    component: () => import('@/views/auth/ChristmasRegister.vue'),
    meta: { guest: true, title: '圣诞邀请注册' },
  },
  { path: '/:pathMatch(.*)*', component: () => import('@/views/NotFound.vue'), meta: { title: '页面不存在' } },
]
