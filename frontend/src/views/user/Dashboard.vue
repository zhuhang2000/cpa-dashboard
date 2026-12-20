<template>
  <div class="stack">
    <CheckinCalendar
      v-for="event in siteStore.activeEvents"
      :key="`${event.event_id}/${siteStore.status.checkin.today}`"
      :event-id="event.event_id"
    />
    <div v-if="summary?.total.requests === 0" class="card onboarding" data-tour="key">
      <div class="row wrap">
        <h2 class="card-title">新手引导</h2>
        <span class="muted">{{ needsKey ? '创建 API 密钥并配置 Codex' : '配置 Codex，开始首次调用' }}</span>
      </div>
      <div class="onboarding-cta">
        <ClaudeGuide class="onboarding-guide" />
        <RouterLink :to="needsKey ? '/keys?create=1' : '/keys#codex'" class="btn btn-primary" data-tour="connect">
          立即配置<Icon name="chevron-right" :size="16" />
        </RouterLink>
      </div>
    </div>

    <div class="grid grid-4">
      <StatCard
        data-tour="balance"
        label="账户余额"
        icon="wallet"
        :value="money(sessionStore.user?.balance)"
        :value-class="(sessionStore.user?.balance ?? 1) <= 0 ? 'text-danger' : ''"
        :sub="balanceSub"
      >
        <template #action>
          <RouterLink to="/billing" class="btn btn-sm btn-primary">充值</RouterLink>
        </template>
      </StatCard>
      <StatCard
        label="今日消费"
        icon="zap"
        tone="amber"
        :loading="!summary"
        :value="money(summary?.today.cost || 0)"
        :sub="`${num(summary?.today.requests || 0)} 次请求 · ${tokens(summary?.today.tokens || 0)} tokens`"
      />
      <StatCard
        label="本月消费"
        icon="receipt"
        tone="blue"
        :loading="!summary"
        :value="money(summary?.month.cost || 0)"
        :sub="`${num(summary?.month.requests || 0)} 次请求 · ${tokens(summary?.month.tokens || 0)} tokens`"
      />
      <StatCard
        label="累计调用"
        icon="activity"
        tone="green"
        :loading="!summary"
        :value="num(summary?.total.requests || 0)"
        :sub="`累计消费 ${money(summary?.total.cost || 0)}`"
      />
    </div>

    <div class="card" data-tour="usage">
      <div class="card-header">
        <div>
          <div class="card-title">消费趋势</div>
          <div class="card-sub">
            近 {{ days }} 天 · {{ money(trend?.range.cost || 0) }} · {{ num(trend?.range.requests || 0) }} 次请求
          </div>
        </div>
        <div class="row wrap">
          <div class="tabs">
            <button
              v-for="m in metrics"
              :key="m.key"
              class="tab"
              :class="{ active: metric === m.key }"
              @click="metric = m.key"
            >
              {{ m.label }}
            </button>
          </div>
          <div class="tabs">
            <button v-for="d in [7, 30]" :key="d" class="tab" :class="{ active: days === d }" @click="setDays(d)">
              {{ d }} 天
            </button>
          </div>
        </div>
      </div>
      <div class="card-body">
        <div v-if="!trend" class="skeleton" style="height: 240px" />
        <BarChart
          v-else
          :data="trend.daily"
          :series="chartSeries"
          :format="currentMetric.format"
          :axis-format="currentMetric.axis"
          :label-format="dayLabel"
          :integer="metric !== 'cost'"
          :height="250"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, onMounted, ref } from 'vue'
import BarChart from '@/components/base/BarChart.vue'
import Icon from '@/components/base/Icon.vue'
import StatCard from '@/components/base/StatCard.vue'
import ClaudeGuide from '@/components/onboarding/ClaudeGuide.vue'
import { usageApi } from '@/api/usage'
import { siteStore, sessionStore } from '@/stores'
import { currency, dayLabel, money, num, tokens } from '@/utils/format'
import { toast } from '@/toast'

const CheckinCalendar = defineAsyncComponent(() => import('@/components/events/CheckinCalendar.vue'))
const summary = ref(null)
const days = ref(30)
const needsKey = computed(() => sessionStore.keyCount === 0)
const trend = computed(() => (summary.value?.days === days.value ? summary.value : null))

const balanceSub = computed(() => {
  if ((sessionStore.user?.balance ?? 1) > 0) return `累计充值 ${money(sessionStore.user?.total_recharge || 0)}`
  return sessionStore.keyCount > 0 ? '余额不足，密钥已暂停调用' : '充值后即可开始调用'
})
const metric = ref('cost')

const metrics = [
  { key: 'cost', label: '费用', format: (v) => money(v), axis: (v) => `${currency()}${trimNum(v)}` },
  { key: 'requests', label: '请求数', format: (v) => `${num(v)} 次`, axis: (v) => trimNum(v) },
  { key: 'tokens', label: 'Tokens', format: (v) => tokens(v), axis: (v) => tokens(v) },
]
const currentMetric = computed(() => metrics.find((m) => m.key === metric.value))
const chartSeries = computed(() => [{ key: metric.value, label: currentMetric.value.label, color: 'var(--chart-1)' }])

function trimNum(v) {
  return Number(v.toFixed(v < 1 ? 3 : 2)).toLocaleString('zh-CN')
}

async function load() {
  try {
    const data = await usageApi.usageSummary({ days: days.value })
    if (data.days === days.value) summary.value = data
  } catch (e) {
    toast.error(e.message)
  }
}
function setDays(d) {
  if (days.value === d) return
  days.value = d
  load()
}

onMounted(load)
</script>

<style scoped>
.onboarding {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 20px;
  flex-wrap: wrap;
  background: linear-gradient(120deg, var(--accent-soft), var(--surface) 70%);
}
.onboarding-cta {
  display: flex;
  align-items: center;
  gap: 12px;
}
/* Taller than the button: drawn into the card's padding so the card keeps its height. */
.onboarding-guide {
  margin: -12px 0;
}
:root[data-theme='christmas'] .onboarding {
  background:
    radial-gradient(240px 120px at 88% 20%, rgba(200, 155, 72, 0.13), transparent 70%),
    linear-gradient(120deg, #f1f8f3 0%, #fcf8ef 58%, #ffffff 100%);
  border-color: #d8e3db;
}
</style>
