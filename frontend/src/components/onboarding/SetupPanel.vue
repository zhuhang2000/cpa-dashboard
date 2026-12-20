<template>
  <div class="stack setup-panel">
    <p v-if="!siteStore.apiBase" class="muted">接入地址尚未配置，请联系管理员。</p>
    <p v-else-if="!selected" class="muted">暂无可配置的密钥，请先启用、编辑或创建密钥。</p>
    <template v-else>
      <div class="row wrap">
        <label for="agent-key" class="field-label">API 密钥</label>
        <SelectMenu id="agent-key" v-model="selectedId" :options="keyOptions" label="API 密钥" />
        <CopyButton :key="selected.id" :text="() => reveal(selected)" primary label="复制密钥" />
      </div>
      <div class="row wrap">
        <span class="field-label">接入地址</span>
        <code>{{ siteStore.apiBase }}</code>
        <CopyButton :text="siteStore.apiBase" label="复制地址" />
      </div>
      <slot :selected="selected" />
    </template>
  </div>
</template>

<script setup>
import { computed, watch } from 'vue'
import CopyButton from '@/components/base/CopyButton.vue'
import SelectMenu from '@/components/base/SelectMenu.vue'
import { KeyState, KeyStatus } from '@/constants'
import { siteStore } from '@/stores'

const props = defineProps({
  keys: { type: Array, required: true },
  reveal: { type: Function, required: true },
})
const selectedId = defineModel({ type: Number, default: null })
// 余额不足时仍可提前配置，充值后恢复调用。
const available = computed(() =>
  props.keys.filter((k) => k.state === KeyStatus.ACTIVE || k.state === KeyState.SUSPENDED),
)
const keyOptions = computed(() => available.value.map((k) => ({ value: k.id, label: `${k.name} · ${k.masked}` })))
const selected = computed(() => available.value.find((k) => k.id === selectedId.value))
watch(
  available,
  (keys) => {
    if (!selected.value) selectedId.value = keys[0]?.id ?? null
  },
  { immediate: true },
)
</script>

<style scoped>
.setup-panel {
  padding-top: 20px;
  gap: 16px;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.setup-panel :deep(#agent-key) {
  width: min(100%, 320px);
}
</style>
