<template>
  <div class="empty">
    <div class="empty-icon"><Icon :name="icon" :size="22" /></div>
    <div class="empty-title">{{ title }}</div>
    <div v-if="desc">{{ desc }}</div>
    <div v-if="$slots.default" style="margin-top: 8px"><slot /></div>
  </div>
</template>

<script setup>
import Icon from './Icon.vue'

defineProps({
  title: { type: String, default: '暂无数据' },
  desc: { type: String, default: '' },
  icon: { type: String, default: 'box' },
})
</script>

<style scoped>
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 48px 20px;
  color: var(--muted);
  text-align: center;
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: var(--surface-3);
  color: var(--faint);
  margin-bottom: 6px;
}

.empty-title {
  color: var(--text);
  font-weight: 600;
  font-size: 15px;
}
</style>
