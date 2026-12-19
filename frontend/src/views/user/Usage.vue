<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">用量明细</h1>
        <p class="page-desc">每一次调用的模型、tokens 与费用。数据通常在请求完成后 15 秒内出现。</p>
      </div>
      <div class="page-actions">
        <button class="btn" :disabled="calls.loading" @click="calls.load()">
          <Icon name="refresh" :size="16" />刷新
        </button>
        <a class="btn" :href="exportHref" download><Icon name="download" :size="16" />导出 CSV</a>
      </div>
    </div>

    <div class="card">
      <UsageFilters v-model="filters" :keys="keys" :models="calls.models" @change="calls.load(1)" />
      <div class="summary-bar">
        <span
          >请求 <b class="num">{{ num(calls.total) }}</b> 次</span
        >
        <span
          >消费 <b class="num">{{ money(calls.sum_cost) }}</b></span
        >
        <span
          >Tokens <b class="num">{{ tokens(calls.sum_tokens) }}</b></span
        >
      </div>
      <UsageLogTable :list="calls" empty-desc="调整筛选条件，或使用 API 密钥发起一次调用" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import Icon from '@/components/base/Icon.vue'
import UsageFilters, { usageFilters, usageQuery } from '@/components/shared/UsageFilters.vue'
import UsageLogTable from '@/components/shared/UsageLogTable.vue'
import { keysApi } from '@/api/api_keys'
import { usageApi } from '@/api/usage'
import { usePagedList } from '@/composables/usePagedList'
import { money, num, tokens } from '@/utils/format'

const filters = ref(usageFilters())
const keys = ref([])
const calls = usePagedList(usageApi.usageLogs, () => ({ ...usageQuery(filters.value), page_size: 20 }), {
  sum_cost: 0,
  sum_tokens: 0,
  models: [],
})
const exportHref = computed(() => usageApi.usageExportUrl(usageQuery(filters.value)))

onMounted(async () => {
  calls.load()
  try {
    keys.value = (await keysApi.listKeys()).items
  } catch {
    /* filter list is optional */
  }
})
</script>
