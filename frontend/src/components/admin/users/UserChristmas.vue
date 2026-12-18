<template>
  <div class="stack">
    <div class="row-between">
      <h3 class="card-title">🎄 圣诞活动</h3>
      <button class="btn btn-sm" type="button" :disabled="busy" @click="load">
        <Icon name="refresh" :size="15" />刷新
      </button>
    </div>
    <div v-if="error" class="alert alert-danger" role="alert">{{ error }}</div>
    <div v-if="!calendar && busy" class="skeleton" style="height: 180px" aria-label="正在加载签到记录" />
    <div v-if="calendar" class="card card-body stack">
      <dl class="summary">
        <dt>签到进度</dt>
        <dd class="num">{{ calendar.claimed_days }} / {{ calendar.days.length }}</dd>
        <dt>累计奖励</dt>
        <dd class="num text-success">{{ money(calendar.total_amount) }}</dd>
        <dt>模型五折</dt>
        <dd>{{ !discount ? '未领取' : expired ? '已领取 · 已过期' : '已领取' }}</dd>
        <dt>充值优惠券</dt>
        <dd>{{ coupon ? '已领取' : '未领取' }}</dd>
        <dt>全勤勋章</dt>
        <dd>{{ calendar.christmas_tree ? '已获得 · 圣诞之树' : '未获得' }}</dd>
      </dl>
      <div class="days">
        <span
          v-for="day in calendar.days"
          :key="day.gift_id"
          :class="{ claimed: day.status === 'claimed' }"
          :title="day.claimed_at ? dateTime(day.claimed_at) : ''"
        >
          12.{{ day.gift_id.slice(-2) }}
          <b>{{ states[day.status] }}</b>
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { christmasApi } from '@/api/christmas'
import Icon from '@/components/base/Icon.vue'
import { dateTime, money } from '@/utils/format'

const props = defineProps({ user: { type: Object, required: true } })
const states = { claimed: '已签到', missed: '已错过', available: '未签到', locked: '未开放' }
const calendar = ref(null)
const error = ref('')
const busy = ref(false)
const expired = computed(() => calendar.value.today > calendar.value.days.at(-1).gift_id)
const claimed = (date) => calendar.value.days.some((day) => day.gift_id === date && day.status === 'claimed')
const discount = computed(() => claimed('2026-12-20'))
const coupon = computed(() => claimed('2026-12-23'))

async function load() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    calendar.value = await christmasApi.adminStatus(props.user.id)
  } catch (e) {
    calendar.value = null
    error.value = e.message
  } finally {
    busy.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 12px 24px;
  margin: 0;
}
dt {
  color: var(--muted);
}
dd {
  margin: 0;
  font-weight: 500;
}
.days {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}
.days span {
  text-align: center;
  font-size: 12px;
  padding: 8px 0;
  border-radius: 8px;
  color: var(--muted);
  background: var(--surface-3);
}
.days b {
  display: block;
  margin-top: 3px;
}
.days .claimed {
  color: var(--success);
  background: var(--success-soft);
}
@media (max-width: 560px) {
  .days {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
</style>
