<template>
  <div class="layout" :class="{ 'nav-open': navOpen }">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-logo"><Icon name="logo" :size="19" :stroke="2.4" /></span>
        <span class="truncate">{{ siteStore.siteName }}</span>
      </div>
      <nav class="nav" @click="navOpen = false">
        <template v-for="section in sections" :key="section.label">
          <div class="nav-section">{{ section.label }}</div>
          <RouterLink v-for="item in section.items" :key="item.to" :to="item.to" class="nav-link">
            <Icon :name="item.icon" :size="18" />
            {{ item.label }}
          </RouterLink>
        </template>
      </nav>
    </aside>
    <div class="backdrop" @click="navOpen = false" />

    <div class="main">
      <header class="topbar">
        <button class="btn btn-ghost btn-icon menu-btn" aria-label="打开菜单" @click="navOpen = !navOpen">
          <Icon name="menu" />
        </button>
        <div class="topbar-title truncate">{{ route.meta.title }}</div>
        <div class="topbar-right">
          <RouterLink to="/billing" class="balance-pill num" :class="{ low: lowBalance }" title="账户余额，点击充值">
            <Icon name="wallet" :size="16" />
            {{ money(Number(sessionStore.user?.balance || 0) + (bonus ?? 0)) }}
          </RouterLink>
          <GuideTour />
          <NoticeBell />
          <button class="btn btn-ghost btn-icon" :title="themeLabel" :aria-label="themeLabel" @click="toggleTheme">
            <Icon :name="isDark ? 'moon' : 'sun'" />
          </button>
          <button
            type="button"
            class="btn btn-ghost btn-icon christmas-btn"
            :title="christmasLabel"
            :aria-label="christmasLabel"
            :aria-pressed="isChristmas"
            @click="onChristmasClick"
          >
            <Icon name="christmas-bell" :size="19" :stroke="1.75" />
          </button>
          <div class="dropdown">
            <button
              class="user-btn"
              aria-label="用户菜单"
              aria-haspopup="menu"
              :aria-expanded="userMenu.open"
              @click="userMenu.toggle"
            >
              <span class="avatar">{{ initial }}</span>
              <span class="hide-sm">{{ sessionStore.user?.username }}</span>
              <HonorDisplay v-if="showHonors" />
              <Icon name="chevron-down" :size="16" class="hide-sm" />
            </button>
            <div v-if="userMenu.open" ref="userMenuPanel" class="dropdown-menu" role="menu" @click="userMenu.close()">
              <div class="dropdown-head">
                <div :class="{ row: showHonors }" style="font-weight: 600">
                  {{ sessionStore.user?.username }}
                  <HonorDisplay v-if="showHonors" placement="menu" />
                </div>
                <div class="muted" style="font-size: 12.5px">
                  {{ sessionStore.user?.email || ROLES[sessionStore.role]?.label }}
                </div>
              </div>
              <HonorDisplay v-if="showHonors" placement="link" />
              <RouterLink to="/settings" class="dropdown-item"><Icon name="user" :size="16" />个人设置</RouterLink>
              <RouterLink to="/billing" class="dropdown-item"><Icon name="wallet" :size="16" />充值中心</RouterLink>
              <button class="dropdown-item danger" @click="doLogout"><Icon name="logout" :size="16" />退出登录</button>
            </div>
          </div>
        </div>
      </header>
      <main class="content">
        <RouterView />
      </main>
    </div>
    <ContactAdmin />
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { bonus } from '@/components/christmas/preview'
import ContactAdmin from '@/components/support/ContactAdmin.vue'
import GuideTour from '@/components/onboarding/GuideTour.vue'
import Icon from '@/components/base/Icon.vue'
import NoticeBell from '@/components/notices/NoticeBell.vue'
import { usePopover } from '@/composables/usePopover'
import { ROLES } from '@/constants'
import {
  canOpen,
  logout,
  refreshUser,
  siteStore,
  sessionStore,
  themeStore,
  toggleChristmas,
  toggleTheme,
} from '@/stores'
import { money } from '@/utils/format'

const showHonors = computed(() => import.meta.env.MODE === 'christmas-preview' || sessionStore.user?.christmas_tree)
const HonorDisplay = defineAsyncComponent(() => import('@/components/honors/HonorDisplay.vue'))

const route = useRoute()
const router = useRouter()
const navOpen = ref(false)
const userMenuPanel = ref(null)
const userMenu = usePopover({ panel: userMenuPanel })

// 加载当前用户可见的侧边栏组件
const sections = computed(() =>
  route.matched[0].children
    .map((group) => ({
      label: group.meta.section,
      items: group.children
        .filter((page) => page.meta.icon && canOpen({ ...group.meta, ...page.meta }))
        .map((page) => ({
          to: `/${[group.path, page.path].filter(Boolean).join('/')}`,
          label: page.meta.title,
          icon: page.meta.icon,
        })),
    }))
    .filter((section) => section.items.length),
)
const initial = computed(() => (sessionStore.user?.username || '?').slice(0, 1).toUpperCase())
const lowBalance = computed(() => (sessionStore.user?.balance ?? 1) <= 0)
const isDark = computed(() => themeStore.theme === 'dark')
const themeLabel = computed(() => (isDark.value ? '切换到浅色模式' : '切换到深色模式'))
const isChristmas = computed(() => themeStore.theme === 'christmas')
const christmasLabel = computed(() => (isChristmas.value ? '关闭圣诞主题' : '开启圣诞主题'))

watch(
  () => route.fullPath,
  () => {
    navOpen.value = false
    refreshUser({ throttle: 8000 })
  },
)

async function doLogout() {
  await logout()
  router.replace('/login')
}

function onChristmasClick(e) {
  toggleChristmas()
  if (e.detail > 0) e.currentTarget?.blur()
}
</script>

<style scoped>
/* Topbar Christmas jingle-bell toggle button: frameless in all states */
.christmas-btn,
.christmas-btn[aria-pressed='true'] {
  --btn-bg: transparent;
  --btn-border: transparent;
  --btn-shadow: none;
  --btn-hover-bg: transparent;
  --btn-hover-border: transparent;
  --btn-active-bg: transparent;
  --btn-active-border: transparent;
  border-radius: 50%;
}

.christmas-btn :deep(.xmas-bell),
.christmas-btn :deep(.xmas-clapper),
.christmas-btn :deep(.xmas-bow),
.christmas-btn :deep(.xmas-knot) {
  transition:
    fill 0.2s ease,
    stroke 0.2s ease;
}

.christmas-btn :deep(.xmas-bell-shine) {
  stroke: transparent;
  transition: stroke 0.2s ease;
}

.christmas-btn:hover :deep(.xmas-bell),
.christmas-btn[aria-pressed='true'] :deep(.xmas-bell) {
  stroke: #a66510;
  fill: #f7c652;
}

.christmas-btn:hover :deep(.xmas-bell-shine),
.christmas-btn[aria-pressed='true'] :deep(.xmas-bell-shine) {
  stroke: #fffbeb;
}

.christmas-btn:hover :deep(.xmas-clapper),
.christmas-btn[aria-pressed='true'] :deep(.xmas-clapper) {
  stroke: #9a5c0d;
  fill: #d99626;
}

.christmas-btn:hover :deep(.xmas-bow),
.christmas-btn[aria-pressed='true'] :deep(.xmas-bow) {
  stroke: #b51f32;
  fill: #eb4055;
}

.christmas-btn:hover :deep(.xmas-knot),
.christmas-btn[aria-pressed='true'] :deep(.xmas-knot) {
  stroke: #9e192a;
  fill: #d1283c;
}

:root[data-theme='dark'] .christmas-btn:hover :deep(.xmas-bell),
:root[data-theme='dark'] .christmas-btn:hover :deep(.xmas-clapper) {
  stroke: #d99626;
}

:root[data-theme='dark'] .christmas-btn:hover :deep(.xmas-bow),
:root[data-theme='dark'] .christmas-btn:hover :deep(.xmas-knot) {
  stroke: #f25c6e;
}

.christmas-btn :deep(.xmas-bell-group) {
  transform-origin: 12px 3.5px;
}

@media (prefers-reduced-motion: no-preference) {
  .christmas-btn:hover :deep(.xmas-bell-group) {
    animation: xmas-bell-ring 0.6s ease-in-out;
  }
}

@keyframes xmas-bell-ring {
  0%,
  100% {
    transform: rotate(0deg);
  }
  22% {
    transform: rotate(-13deg);
  }
  48% {
    transform: rotate(11deg);
  }
  72% {
    transform: rotate(-6deg);
  }
  88% {
    transform: rotate(3deg);
  }
}
</style>
