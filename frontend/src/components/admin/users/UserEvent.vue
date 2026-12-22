<template>
  <div class="stack">
    <div class="row-between">
      <h3 class="card-title">{{ event.icon }} {{ event.name }}</h3>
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
        <template v-for="day in offers" :key="day.gift_id">
          <dt>{{ day.name }}</dt>
          <dd v-if="day.status !== 'claimed'">未领取</dd>
          <dd v-else-if="day.reward.type === 'model_discount'">
            {{ expired ? '已领取 · 已过期' : '已领取' }} · {{ discount(day.reward.rate) }}
          </dd>
          <dd v-else-if="day.reward.type === 'recharge_match'">
            {{ voucherStatus(day.reward.expires_on) }} · 加赠 {{ day.reward.percent }}%
          </dd>
          <dd v-else-if="day.reward.type === 'special_invite'">
            <span class="mono">{{ day.reward.code }}</span> · 已用 {{ day.reward.used_count }} /
            {{ day.reward.max_uses }}
            <template v-if="expired"> · 已过期</template>
            <template v-else> · 有效至 {{ giftDate(calendar.ends_on) }}</template>
          </dd>
        </template>
        <template v-if="calendar.completion_honor">
          <dt>全勤勋章</dt>
          <dd>{{ calendar.completed ? `已获得 · ${honor?.name || calendar.completion_honor}` : '未获得' }}</dd>
        </template>
      </dl>
      <div class="days">
        <span
          v-for="day in calendar.days"
          :key="day.gift_id"
          :class="{ claimed: day.status === 'claimed' }"
          :title="day.claimed_at ? dateTime(day.claimed_at) : ''"
        >
          {{ day.gift_id.slice(5).replace('-', '.') }}
          <b>{{ states[day.status] }}</b>
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { eventsApi } from '@/api/events'
import Icon from '@/components/base/Icon.vue'
import { giftDate } from '@/components/events/rewards'
import { honorById } from '@/components/honors/honors'
import { dateTime, discount, money } from '@/utils/format'

const props = defineProps({ user: { type: Object, required: true }, event: { type: Object, required: true } })
const states = { claimed: '已签到', missed: '已错过', available: '未签到', locked: '未开放' }
const calendar = ref(null)
const error = ref('')
const busy = ref(false)
const expired = computed(() => calendar.value.today > calendar.value.ends_on)
const offers = computed(() => calendar.value.days.filter((day) => day.reward.type !== 'credit'))
const honor = computed(() => honorById(calendar.value.completion_honor))

function voucherStatus(until) {
  return calendar.value.today > until ? '已领取 · 已过期' : `已领取 · 至 ${giftDate(until)}`
}

async function load() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    calendar.value = await eventsApi.adminStatus(props.user.id, props.event.event_id)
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
  grid-template-columns: repeat(auto-fit, minmax(66px, 1fr));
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
