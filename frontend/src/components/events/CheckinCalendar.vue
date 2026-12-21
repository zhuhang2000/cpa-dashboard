<template>
  <section
    v-if="calendar?.active"
    class="calendar"
    :class="{ folded }"
    :aria-label="theme.label || calendar.name"
    :style="theme.headerArt && { '--header-art': `url(${theme.headerArt})` }"
  >
    <header>
      <div v-if="theme.eyebrow" class="eyebrow">{{ theme.eyebrow }}</div>
      <h2>{{ theme.title || calendar.name }}</h2>
      <p v-if="remaining > 0">
        距{{ theme.countdown || '活动最后一天' }}还有 <b>{{ remaining }}</b> 天
      </p>
      <p v-else>{{ theme.greeting || '活动最后一天' }}</p>
    </header>
    <div v-show="!folded" class="days" ref="days">
      <button
        v-for="gift in calendar.days"
        :key="gift.gift_id"
        class="day"
        :class="{ today: gift.status === 'available', claimed: gift.status === 'claimed', finale: isFinal(gift) }"
        :aria-label="`${giftDate(gift.gift_id)}，${gift.name}，${gift.status === 'claimed' ? '已领取' : label(gift)}`"
        :title="
          gift.status === 'locked'
            ? `${giftDate(gift.gift_id)}解锁`
            : gift.status === 'claimed'
              ? '查看已领取的礼物'
              : label(gift)
        "
        :disabled="busy || !['available', 'claimed'].includes(gift.status)"
        @click="open($event, gift)"
      >
        <span class="date">{{ giftDate(gift.gift_id) }}</span>
        <component
          v-if="theme.art"
          :is="theme.art"
          class="art"
          :art="gift.art"
          :golden="isFinal(gift) && !!honor"
          :opened="gift.status === 'claimed'"
        />
        <span v-else class="art fallback" aria-hidden="true">🎁</span>
        <span class="state">
          <Icon v-if="gift.status === 'locked'" name="lock" :size="12" />
          <Icon v-else-if="gift.status === 'claimed'" name="check" :size="14" />
          {{ label(gift) }}
        </span>
      </button>
    </div>
    <button class="fold" :aria-expanded="!folded" :aria-label="folded ? '展开日历' : '收起日历'" @click="toggleFold">
      <Icon :name="folded ? 'chevron-down' : 'chevron-up'" :size="16" />
    </button>
    <GiftDialog
      v-if="selected"
      ref="dialog"
      :gift="selected"
      :theme="theme"
      @sending="busy = true"
      @collect="busy = false"
    />
  </section>
</template>
<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { eventsApi } from '@/api/events'
import Icon from '@/components/base/Icon.vue'
import { honorById } from '@/components/honors/honors'
import { refreshUser } from '@/stores'
import { toast } from '@/toast'
import GiftDialog from './GiftDialog.vue'
import { giftDate, rewardDetails } from './rewards'
import christmas from './christmas'

const props = defineProps({ eventId: { type: String, required: true } })
const themes = { christmas }
const calendar = ref(null)
const theme = computed(() => themes[calendar.value.theme] || {})
const todayIndex = computed(() => calendar.value.days.findIndex((gift) => gift.gift_id === calendar.value.today))
const remaining = computed(() => calendar.value.days.length - todayIndex.value - 1)
const honor = computed(() => calendar.value.completed && honorById(calendar.value.completion_honor))
const selection = ref(null)
const selected = computed(() => {
  if (!selection.value) return null
  const { id, review } = selection.value
  const gift = calendar.value?.days.find((day) => day.gift_id === id)
  if (!gift) return null
  return {
    ...gift,
    ...rewardDetails(gift, calendar.value.ends_on),
    review,
    honor: isFinal(gift) && honor.value,
    attendance: calendar.value.days.length.toLocaleString('zh-CN-u-nu-hanidec'),
  }
})
const days = ref(null)
const folded = ref(false)
const dialog = ref(null)
const busy = ref(false)

function isFinal(gift) {
  return gift.gift_id === calendar.value.ends_on
}
function label(gift) {
  if (gift.status === 'available') return '立即领取'
  if (gift.status === 'claimed') return gift.name
  if (gift.status === 'missed') return '已错过'
  return isFinal(gift) ? gift.name : '未解锁'
}
function toggleFold() {
  folded.value = !folded.value
  centerDay()
}
async function centerDay() {
  await nextTick()
  const row = days.value
  if (!row || folded.value) return
  const el = row.children[todayIndex.value]
  if (el) row.scrollLeft = el.offsetLeft - (row.clientWidth - el.offsetWidth) / 2
}
async function load({ silent = false } = {}) {
  try {
    calendar.value = await eventsApi.status(props.eventId)
    if (!silent) centerDay()
  } catch (e) {
    if (silent) return
    calendar.value = null
    toast.error(e.message)
  }
}
async function open(event, gift) {
  if (busy.value) return
  const origin = event.currentTarget.querySelector('.art')
  const review = gift.status === 'claimed'
  if (!review) {
    busy.value = true
    try {
      const result = await eventsApi.claim(props.eventId, gift.gift_id)
      calendar.value = result.calendar
      refreshUser({ force: true })
      if (result.already_claimed || !calendar.value.active) return
    } catch (e) {
      toast.error(e.message)
      await load()
      return
    } finally {
      busy.value = false
    }
  }
  selection.value = { id: gift.gift_id, review }
  await nextTick()
  dialog.value?.open(origin)
  if (review && gift.reward.code) load({ silent: true })
}
onMounted(load)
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
  background: var(--header-art, none) center bottom / 100% 57px no-repeat;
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
.fold,
.state {
  display: flex;
  align-items: center;
  justify-content: center;
}
.fold {
  width: 26px;
  height: 24px;
  border-radius: 50%;
  position: absolute;
  top: 4px;
  right: 3px;
  color: var(--gold);
}
.fold:hover {
  background: #ffffff26;
}
.days {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(max-content, 1fr);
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
  min-width: 76px;
  padding: 12px 4px 10px;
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
.fallback {
  display: grid;
  place-items: center;
  font-size: 42px;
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
  .days {
    margin: 40px 0 0;
    padding: 4px 12px 13px;
    gap: 9px;
  }
  .day {
    height: 128px;
    min-width: 82px;
    padding: 9px 4px 7px;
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
.folded .fold {
  top: 11px;
}
</style>
