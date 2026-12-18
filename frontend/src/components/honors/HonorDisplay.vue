<template>
  <RouterLink v-if="visible && placement === 'link'" to="/settings#honors" class="dropdown-item">
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="9" r="7" />
      <path d="M7 14 5 22l7-4 7 4-2-8" />
    </svg>
    我的勋章
  </RouterLink>
  <template v-else-if="visible">
    <span v-if="wornBadge" class="emblem" :class="{ compact: placement === 'topbar' }" :title="wornBadge.name">
      <HonorMedal :kind="wornBadge.id" />
    </span>
    <span v-if="placement === 'menu' && wornTitle" class="honor-title">{{ wornTitle.title }}</span>
  </template>
</template>

<script setup>
import { computed } from 'vue'
import { sessionStore } from '@/stores'
import HonorMedal from './HonorMedal.vue'
import { preview, wornBadge, wornTitle } from './preview'

defineProps({ placement: { type: String, default: 'topbar' } })
const visible = computed(() => preview || sessionStore.user?.christmas_tree)
</script>

<style scoped>
.emblem {
  display: inline-flex;
  width: 26px;
  flex: none;
  margin-left: -4px;
}
.emblem > * {
  width: 100%;
}
.honor-title {
  flex: none;
  padding: 1px 8px;
  font-size: 12px;
  color: var(--warning);
  background: var(--warning-soft);
  border: 1px solid color-mix(in srgb, currentColor 32%, transparent);
  border-radius: 5px;
}
@media (max-width: 860px) {
  .compact {
    position: absolute;
    width: 19px;
    bottom: 0;
    right: 0;
    filter: drop-shadow(0 1px 1px #0003);
  }
}
</style>
