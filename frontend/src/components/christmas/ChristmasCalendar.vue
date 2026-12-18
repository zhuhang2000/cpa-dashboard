<template>
  <section v-if="today" class="calendar" :class="{ folded }" aria-label="圣诞倒计时">
    <header>
      <div class="eyebrow">✦ MERRY CHRISTMAS ✦</div>
      <h2>圣诞奇遇记</h2>
      <p v-if="today < 25">
        距圣诞节还有 <b>{{ 25 - today }}</b> 天
      </p>
      <p v-else>圣诞快乐！</p>
      <div v-if="preview" class="controls">
        <button aria-label="预览前一天" :disabled="today === 19 || busy" @click="move(-1)">
          <Icon name="chevron-left" :size="14" />
        </button>
        模拟 {{ `12/${today}` }}
        <button aria-label="预览后一天" :disabled="today === 25 || busy" @click="move(1)">
          <Icon name="chevron-right" :size="14" />
        </button>
      </div>
    </header>
    <div v-show="!folded" class="days" ref="days">
      <button
        v-for="(gift, day) in gifts"
        :key="day"
        class="day"
        :class="{ today: available(+day), claimed: claimed.has(+day), finale: +day === 25 }"
        :aria-label="`12月${day}日，${gift.name}，${label(+day)}`"
        :title="+day > today ? `12 月 ${day} 日解锁` : canReview(+day) ? '查看优惠' : label(+day)"
        :disabled="busy || !(available(+day) || canReview(+day))"
        @click="open($event, +day)"
      >
        <span class="date">12 月 {{ day }} 日</span>
        <GiftArt class="art" :day="+day" :golden="+day === 25 && fullAttendance" :opened="claimed.has(+day)" />
        <span class="state">
          <Icon v-if="+day > today" name="lock" :size="12" />
          <Icon v-else-if="claimed.has(+day)" name="check" :size="14" />
          {{ label(+day) }}
        </span>
      </button>
    </div>
    <button class="fold" :aria-expanded="!folded" :aria-label="folded ? '展开日历' : '收起日历'" @click="toggleFold">
      <Icon :name="folded ? 'chevron-down' : 'chevron-up'" :size="16" />
    </button>
    <GiftDialog
      ref="dialog"
      :day="selected.day"
      :gift="selected"
      :golden="selected.tree"
      :preview="preview"
      @sending="busy = true"
      @collect="collect"
    />
  </section>
</template>
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { christmasApi } from '@/api/christmas'
import Icon from '@/components/base/Icon.vue'
import { refreshUser } from '@/stores'
import { toast } from '@/toast'
import { money } from '@/utils/format'
import GiftArt from './GiftArt.vue'
import GiftDialog from './GiftDialog.vue'
import { bonus } from './preview'

const preview = import.meta.env.MODE === 'christmas-preview'
const gifts = {
  19: { name: '圣诞糖果', wish: '愿今天的每一段回复，都带一点甜。' },
  20: {
    name: '姜饼人',
    label: '模型 5 折',
    headline: '全模型 5 折',
    wish: '领取即生效，至 12 月 25 日结束。按官方价五折计费。',
  },
  21: { name: '小雪人', wish: '愿你的每一次请求，都有温暖的回应。' },
  22: { name: '圣诞袜', wish: '愿你醒来时，袜子里装满好消息。' },
  23: {
    name: '驯鹿充值优惠券',
    label: '查看充值券',
    headline: '充多少送多少',
    wish: `你已获得充值优惠券，最高赠送 ${money(50)}。可在 12 月 25 日结束前联系管理员充值。`,
  },
  24: { name: '平安夜苹果', wish: '愿你今晚平安喜乐，安心下班。' },
  25: { name: '圣诞大礼包', wish: '圣诞快乐，愿新的一年也有写不完的好点子。' },
}
// Only the offline demo uses local amounts. Live balances and claims come from the server.
const previewAmounts = [2.88, 0, 3.88, 5.88, 0, 5.2, 12.25]
const today = ref(preview ? 21 : null)
const claimed = ref(new Map())
if (preview) {
  claimed.value.set(19, previewAmounts[0])
  claimed.value.set(20, 0)
  bonus.value = previewAmounts[0]
}
const fullAttendance = computed(() => claimed.value.size === 7)
const selected = ref({ day: 19, ...gifts[19] })
const days = ref(null)
const folded = ref(false)
const dialog = ref(null)
const busy = ref(false)
let calendar
let frame
let rollover
let disposed = false
function available(day) {
  return today.value === day && !claimed.value.has(day)
}
function canReview(day) {
  return claimed.value.has(day) && !!gifts[day].headline
}
function label(day) {
  if (available(day)) return '立即领取'
  if (claimed.value.has(day)) return gifts[day].label || money(claimed.value.get(day))
  if (day < today.value) return '已错过'
  return day === 25 ? '圣诞大奖' : '未解锁'
}
function toggleFold() {
  folded.value = !folded.value
  centerDay()
}
async function centerDay() {
  await nextTick()
  const row = days.value
  if (!row || folded.value) return
  const el = row.children[today.value - 19]
  row.scrollLeft = el.offsetLeft - (row.clientWidth - el.offsetWidth) / 2
}
function setCalendar(data) {
  if (disposed) return
  clearTimeout(rollover)
  calendar = data
  today.value = data.active && !data.simulated ? Number(data.today.slice(-2)) : null
  claimed.value = new Map(
    data.days.filter((d) => d.status === 'claimed').map((d) => [Number(d.gift_id.slice(-2)), d.amount]),
  )
  if (!data.simulated && data.today <= data.days.at(-1).gift_id) {
    rollover = setTimeout(load, data.next_day_in_ms + 100)
  }
  centerDay()
}
async function load() {
  try {
    setCalendar(await christmasApi.status())
  } catch (e) {
    today.value = null
    toast.error(e.message)
  }
}
function move(step) {
  today.value += step
  if (step < 0) {
    for (const [day, amount] of claimed.value) {
      if (day >= today.value) {
        claimed.value.delete(day)
        bonus.value -= amount
      }
    }
    bonus.value = Math.round(bonus.value * 100) / 100
  }
  folded.value = false
  centerDay()
}
async function open(event, day) {
  if (busy.value) return
  const origin = event.currentTarget.querySelector('.art')
  const review = canReview(day)
  if (!preview && !review) {
    busy.value = true
    try {
      const result = await christmasApi.claim(calendar.event_id, calendar.days[day - 19].gift_id)
      setCalendar(result.calendar)
      refreshUser()
      if (result.already_claimed || !today.value) return
    } catch (e) {
      toast.error(e.message)
      await load()
      return
    } finally {
      busy.value = false
    }
  }
  if (!dialog.value) return
  selected.value = {
    ...gifts[day],
    day,
    review,
    amount: preview ? previewAmounts[day - 19] : claimed.value.get(day),
    tree: day === 25 && (preview ? claimed.value.size === 6 : calendar.christmas_tree),
  }
  await nextTick()
  dialog.value?.open(origin)
}
function collect(reduced) {
  const { day, amount, review } = selected.value
  if (!preview || review) {
    busy.value = false
    return
  }
  claimed.value.set(day, amount)
  const previous = bonus.value
  const start = performance.now()
  function tick(now) {
    const t = reduced ? 1 : Math.max(0, Math.min(1, (now - start) / 550))
    bonus.value = Math.round((previous + amount * (1 - (1 - t) ** 3)) * 100) / 100
    if (t < 1) frame = requestAnimationFrame(tick)
    else busy.value = false
  }
  tick(start)
}
onMounted(() => (preview ? centerDay() : load()))
onBeforeUnmount(() => {
  disposed = true
  clearTimeout(rollover)
  cancelAnimationFrame(frame)
  if (preview) bonus.value = 0
})
</script>
<style scoped>
.calendar {
  --gold: #ffe3a0;
  position: relative;
  display: flex;
  align-items: center;
  background:
    radial-gradient(ellipse at 0 100%, #286759, transparent 55%), linear-gradient(114deg, #0f443a, #0b382f 58%, #144d3e);
  border: 1px solid #af9255;
  border-radius: var(--radius);
  color: #fffae8;
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  container-type: inline-size;
}
.calendar:before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(circle at 11px 30px, #fff9 1px, transparent 1.6px) 0 0/77px 63px,
    radial-gradient(circle at 31px 19px, #ffe6b59c 0.85px, transparent 1.5px) 0 0/47px 57px,
    radial-gradient(circle at 38px 39px, #fff6 0.8px, transparent 1.4px) 0 0/53px 87px;
}
button {
  border: 0;
  background: none;
  color: inherit;
  padding: 0;
  cursor: pointer;
}
button:disabled {
  cursor: default;
}
button:focus-visible {
  outline: 2px solid #ffda75;
  outline-offset: -2px;
}
header {
  position: relative;
  text-align: center;
  flex: 0 0 clamp(185px, 23%, 282px);
  height: 178px;
  padding-top: 15px;
  background: url('./village.svg') center bottom / 100% 57px no-repeat;
  mask-image: linear-gradient(90deg, black 85%, transparent);
}
.eyebrow {
  color: var(--gold);
  font:
    bold 10px Georgia,
    serif;
  letter-spacing: 1.8px;
}
h2 {
  font:
    700 clamp(23px, 2.6cqw, 31px)/1.35 'Songti SC',
    'STSong',
    'Noto Serif SC',
    serif;
  letter-spacing: 2px;
  margin: 5px 0 1px;
  text-shadow: 0 2px 5px #052b23;
}
header p {
  color: #e3eee5;
  font-size: 13px;
}
header b {
  color: var(--gold);
  font-size: 16px;
}
.controls,
.fold,
.controls button,
.state {
  display: flex;
  align-items: center;
  justify-content: center;
}
.controls {
  margin: 5px auto 0;
  width: max-content;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: #dcece3;
  background: #082d29a1;
  border-radius: 15px;
}
.controls button,
.fold {
  width: 26px;
  height: 24px;
  border-radius: 50%;
}
.controls button:disabled {
  opacity: 0.35;
}
.controls button:enabled:hover,
.fold:hover {
  background: #ffffff26;
}
.fold {
  position: absolute;
  top: 4px;
  right: 3px;
  color: var(--gold);
}
.days {
  position: relative;
  display: grid;
  grid-template-columns: repeat(7, minmax(76px, 1fr));
  gap: clamp(6px, 1cqw, 15px);
  flex: 1;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
  padding: 16px 10px;
  margin-right: 21px;
}
.day {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  gap: 3px;
  height: 140px;
  padding: 12px 0 10px;
  background: linear-gradient(160deg, #316152e8, #164439f5);
  border: 1px solid #bed7ab54;
  border-radius: 46% 46% 12px 12px / 25px 25px 12px 12px;
  box-shadow:
    inset 0 0 0 3px #0d3b3044,
    0 4px 9px #00261c4d;
}
.date {
  font-size: 12px;
  color: #f5efda;
  font-weight: 500;
}
.art {
  width: min(74%, 65px);
  height: 65px;
  filter: drop-shadow(0 4px 3px #072e26a6);
  opacity: 0.82;
}
.state {
  font-size: 12px;
  gap: 4px;
  height: 24px;
  color: #c9dcd3;
}
.claimed .state,
.finale .state,
.finale .date {
  color: var(--gold);
}
.claimed .art {
  opacity: 0.65;
}
.finale {
  border-color: #c7a769;
  background: radial-gradient(ellipse at center, #94652f88, transparent 66%), linear-gradient(140deg, #42593b, #204736);
}
.finale .art {
  transform: scale(1.1);
  opacity: 1;
}
.today {
  border-color: #ffdb82;
  background: radial-gradient(ellipse at center, #fff3c8, #ffe8ba 62%, #efbd66);
  box-shadow:
    0 0 14px #ffc96160,
    inset 0 0 0 3px #fff2cd;
  transition: transform 0.2s;
}
.today:hover {
  transform: translateY(-3px);
}
.today .date {
  color: #80421c;
  font-weight: 700;
}
.today .state {
  background: linear-gradient(#dd443f, #b8192f);
  box-shadow: 0 2px 4px #a7342544;
  color: #fff8de;
  border-radius: 20px;
  width: min(90%, 82px);
  font-weight: 600;
}
.today .art {
  opacity: 1;
  filter: drop-shadow(0 4px 2px #a64e1744);
}
.today:before,
.today:after {
  content: '✦';
  position: absolute;
  left: 8%;
  top: 28%;
  color: #de9020;
  font-size: 17px;
}
.today:after {
  left: auto;
  right: 8%;
  top: 52%;
  font-size: 13px;
}
@media (prefers-reduced-motion: no-preference) {
  .today .art {
    animation: wiggle 3s ease-in-out infinite;
    transform-origin: 50% 85%;
  }
  .today:before,
  .today:after {
    animation: twinkle 1.6s infinite alternate;
  }
  .today:after {
    animation-delay: -1s;
  }
  @keyframes wiggle {
    0%,
    65%,
    100% {
      transform: rotate(0);
    }
    74%,
    88% {
      transform: rotate(-7deg);
    }
    81%,
    94% {
      transform: rotate(6deg);
    }
  }
  @keyframes twinkle {
    to {
      opacity: 0.35;
      transform: scale(0.6);
    }
  }
}
@container (max-width: 810px) {
  header {
    position: absolute;
    top: 0;
    left: 0;
    right: 30px;
    height: 44px;
    display: flex;
    align-items: center;
    padding: 0 0 0 13px;
    gap: 10px;
    mask-image: none;
    background: none;
  }
  .eyebrow {
    display: none;
  }
  h2 {
    font-size: 18px;
    letter-spacing: 0;
    margin: 0;
  }
  header p {
    font-size: 12px;
  }
  .controls {
    margin: 0 0 0 auto;
  }
  .days {
    margin: 40px 0 0;
    padding: 4px 12px 13px;
    grid-template-columns: repeat(7, minmax(82px, 1fr));
    gap: 9px;
  }
  .day {
    height: 128px;
    padding: 9px 0 7px;
  }
  .fold {
    top: 10px;
  }
}
@container (max-width: 365px) {
  header {
    gap: 5px;
    padding-left: 8px;
  }
  h2 {
    font-size: 15px;
  }
  header p {
    font-size: 10px;
  }
  header b {
    font-size: 12px;
  }
  .controls button {
    width: 20px;
  }
}
@container (max-width: 310px) {
  header p {
    display: none;
  }
}
.folded header {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  flex: auto;
  background: none;
  mask: none;
  height: 46px;
  padding: 0 38px 0 14px;
  right: auto;
}
.folded .eyebrow {
  display: none;
}
.folded h2 {
  font-size: 16px;
  margin: 0;
  letter-spacing: 0;
}
.folded .controls {
  margin: 0 0 0 auto;
}
.folded .fold {
  top: 11px;
}
</style>
