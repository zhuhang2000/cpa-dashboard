<template>
  <SetupPanel v-model="selectedId" :keys="keys">
    <template #action="{ selected }">
      <CopyButton :key="selected.id" :text="() => reveal(selected)" primary label="复制密钥" />
    </template>
    <template #default>
      <div class="row wrap">
        <span class="field-label">接入地址</span>
        <code>{{ siteStore.apiBase }}</code>
        <CopyButton :text="siteStore.apiBase" label="复制地址" />
      </div>
      <section class="quick-start" aria-labelledby="quick-start-title">
        <div class="row-between">
          <h3 id="quick-start-title">快速接入</h3>
          <TutorialSteps :steps="steps" />
        </div>
        <slot />
      </section>
    </template>
  </SetupPanel>
</template>

<script setup>
import CopyButton from '@/components/base/CopyButton.vue'
import { siteStore } from '@/stores'
import SetupPanel from './SetupPanel.vue'
import TutorialSteps from './TutorialSteps.vue'

defineProps({
  steps: { type: Array, required: true },
  keys: { type: Array, required: true },
  reveal: { type: Function, required: true },
})
const selectedId = defineModel({ type: Number, default: null })
</script>

<style scoped>
.quick-start {
  border-top: 1px solid var(--border);
  padding-top: 14px;
}
.quick-start h3 {
  font-size: 16px;
}
</style>
