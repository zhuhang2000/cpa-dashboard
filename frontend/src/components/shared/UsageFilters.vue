<template>
  <div class="card-body usage-filters">
    <div class="tabs">
      <button
        v-for="p in PRESETS"
        :key="p.key"
        type="button"
        class="tab"
        :class="{ active: filters.range === p.key }"
        @click="set({ range: p.key })"
      >
        {{ p.label }}
      </button>
    </div>
    <template v-if="filters.range === 'custom'">
      <input
        :value="filters.from"
        class="input input-sm"
        type="date"
        aria-label="开始日期"
        @change="set({ from: $event.target.value })"
      />
      <span class="muted">至</span>
      <input
        :value="filters.to"
        class="input input-sm"
        type="date"
        aria-label="结束日期"
        @change="set({ to: $event.target.value })"
      />
    </template>
    <SelectMenu
      :model-value="filters.keyId"
      :options="keyOptions"
      class="input-sm"
      label="密钥"
      @change="set({ keyId: $event })"
    />
    <SelectMenu
      :model-value="filters.model"
      :options="modelOptions"
      class="input-sm"
      label="模型"
      @change="set({ model: $event })"
    />
    <SelectMenu
      :model-value="filters.status"
      :options="STATUS_OPTIONS"
      class="input-sm"
      label="状态"
      @change="set({ status: $event })"
    />
  </div>
</template>

<script>
import { rangeBounds, toInputDate } from '@/utils/format'

export function usageFilters(range = '7d') {
  return {
    range,
    from: toInputDate(Date.now() - 6 * 86400000),
    to: toInputDate(Date.now()),
    keyId: '',
    model: '',
    status: '',
  }
}

export function usageQuery(f) {
  return { ...rangeBounds(f.range, f.from, f.to), key_id: f.keyId, model: f.model, status: f.status }
}
</script>

<script setup>
import { computed } from 'vue'
import SelectMenu from '@/components/base/SelectMenu.vue'

const PRESETS = [
  { key: 'today', label: '今天' },
  { key: '7d', label: '近 7 天' },
  { key: '30d', label: '近 30 天' },
  { key: 'all', label: '全部' },
  { key: 'custom', label: '自定义' },
]

const filters = defineModel({ type: Object, required: true })
const props = defineProps({
  keys: { type: Array, default: () => [] },
  models: { type: Array, default: () => [] },
})
const emit = defineEmits(['change'])
const keyOptions = computed(() => [
  { value: '', label: '全部密钥' },
  ...props.keys.map((k) => ({ value: String(k.id), label: k.name })),
])
const modelOptions = computed(() => [
  { value: '', label: '全部模型' },
  ...props.models.map((model) => ({ value: model, label: model })),
])
const STATUS_OPTIONS = [
  { value: '', label: '全部状态' },
  { value: 'success', label: '成功' },
  { value: 'failed', label: '失败' },
]

function set(patch) {
  filters.value = { ...filters.value, ...patch }
  emit('change')
}
</script>

<style scoped>
.usage-filters {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding-bottom: 14px;
}
.usage-filters .input,
.usage-filters :deep(.select) {
  width: auto;
  min-width: 140px;
  max-width: 100%;
}
</style>
