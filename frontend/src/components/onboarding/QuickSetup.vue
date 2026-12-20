<template>
  <SetupPanel v-model="selectedId" :keys="keys" :reveal="reveal">
    <section class="quick-start" aria-labelledby="quick-start-title">
      <div class="row-between">
        <h3 id="quick-start-title">快速接入</h3>
        <TutorialSteps :steps="steps" />
      </div>
      <slot />
    </section>
  </SetupPanel>
</template>

<script setup>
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
