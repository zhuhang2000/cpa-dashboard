<template>
  <dialog ref="panel" :aria-label="gift.name" @click.self="panel.close()" @close="stopReveal">
    <div class="stage" :class="{ revealed }">
      <button type="button" class="close" aria-label="关闭" @click="panel.close()"><Icon name="x" /></button>
      <div class="sky" aria-hidden="true">
        <component :is="theme.pendants" v-if="theme.pendants" />
      </div>
      <div class="scene" ref="scene" aria-hidden="true">
        <component v-if="theme.box" :is="theme.box" :art="gift.art" :golden="!!gift.honor" :open="revealed" />
        <div v-else class="default-box">🎁</div>
        <template v-if="revealed && !reduced.matches">
          <i v-for="i in 32" :key="i" :style="confetti(i)" />
        </template>
      </div>
      <div class="result" aria-live="polite" :inert="!revealed">
        <h3>{{ gift.name }}</h3>
        <strong ref="reward" :class="{ offer: gift.headline }">{{
          gift.headline || money(gift.amount, { sign: !gift.review })
        }}</strong>
        <p v-if="gift.honor" class="medal">
          <HonorMedal :kind="gift.honor.id" />
          <span
            >{{ gift.attendance }}日全勤 · {{ gift.honor.rarity }}勋章<b>{{ gift.honor.name }}</b></span
          >
        </p>
        <template v-if="gift.invite">
          <div class="invite-box">
            <code class="invite-code">{{ gift.invite.code }}</code>
            <div class="invite-meta">
              {{ exhausted ? '已用完' : `有效至 ${gift.expiresOn}` }} · 已用 {{ gift.invite.used_count }} /
              {{ gift.invite.max_uses }} 次
            </div>
            <CopyButton
              v-if="!exhausted"
              class="invite-link-btn"
              :text="inviteLink(gift.invite.code)"
              label="复制邀请链接"
            />
          </div>
          <p class="invite-total">
            邀请新用户注册，双方各得 <b>{{ money(siteStore.status.invite_bonus + gift.invite.bonus) }}</b>
          </p>
        </template>
        <p v-else>{{ gift.wish }}</p>
        <button type="button" class="accept" @click="accept">{{ gift.review ? '珍藏这份祝福' : '收下祝福' }}</button>
      </div>
    </div>
  </dialog>
  <Teleport v-if="gift.amount" to="body"
    ><span ref="coin" class="coin" aria-hidden="true">{{ money(gift.amount, { sign: true }) }}</span></Teleport
  >
</template>
<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import CopyButton from '@/components/base/CopyButton.vue'
import Icon from '@/components/base/Icon.vue'
import HonorMedal from '@/components/honors/HonorMedal.vue'
import { siteStore } from '@/stores'
import { inviteLink, money } from '@/utils/format'

const props = defineProps({ gift: { type: Object, required: true }, theme: { type: Object, required: true } })
const exhausted = computed(() => props.gift.invite.used_count >= props.gift.invite.max_uses)
const emit = defineEmits(['sending', 'collect'])
const panel = ref(null)
const scene = ref(null)
const reward = ref(null)
const coin = ref(null)
const revealed = ref(false)
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
function confetti(i) {
  const distance = (75 + ((i * 37) % 118)) * (i % 2 ? -1 : 1)
  return {
    '--distance': `${distance}px`,
    '--height': `-${75 + ((i * 23) % 145)}px`,
    '--delay': `${(i % 6) * 24}ms`,
    '--duration': `${930 + (i % 7) * 85}ms`,
    '--spin': `${distance * 4}deg`,
  }
}
let entry
function offset(from, to) {
  const x = from.left + from.width / 2 - to.left - to.width / 2
  const y = from.top + from.height / 2 - to.top - to.height / 2
  return `translate(${x}px,${y}px)`
}
async function open(origin) {
  revealed.value = reduced.matches || props.gift.review
  await nextTick()
  if (!panel.value) return
  panel.value.showModal()
  if (revealed.value) return
  const el = scene.value
  const start = offset(origin.getBoundingClientRect(), el.getBoundingClientRect())
  const hold = 'translateY(28%) scale(1.3)'
  entry = el.animate(
    [
      { transform: `${start} scale(.3)`, easing: 'ease-out' },
      { transform: 'translateY(25%) scale(1.4)', offset: 0.4 },
      { transform: hold, offset: 0.52 },
      { transform: `${hold} rotate(-6deg)` },
      { transform: `${hold} rotate(6deg)` },
      { transform: `${hold} rotate(-4deg)` },
      { transform: 'translateY(30%) scale(1.32,1.19)', offset: 0.86, easing: 'ease-out' },
      { transform: 'none' },
    ],
    { duration: 1080 },
  )
  entry.onfinish = () => {
    revealed.value = true
  }
}
function accept() {
  if (props.gift.review) {
    panel.value.close()
    return
  }
  emit('sending')
  const from = reward.value.getBoundingClientRect()
  const target = document.querySelector('.balance-pill')
  panel.value.close()
  if (!props.gift.amount || !target || reduced.matches) {
    emit('collect')
    return
  }
  const to = target.getBoundingClientRect()
  const el = coin.value
  const center = el.getBoundingClientRect()
  const flight = el.animate(
    [
      { transform: offset(from, center), opacity: 1 },
      { transform: `${offset(to, center)} scale(.65)`, opacity: 1, offset: 0.9 },
      { transform: `${offset(to, center)} scale(.2)`, opacity: 0 },
    ],
    { duration: 560, easing: 'ease-in-out' },
  )
  flight.onfinish = () => {
    if (!panel.value) return
    target.animate(
      [{ transform: 'scale(1)' }, { transform: 'scale(1.12)', background: '#ffe7a9' }, { transform: 'scale(1)' }],
      380,
    )
    emit('collect')
  }
}
function stopReveal() {
  entry?.cancel()
  entry = null
  revealed.value = false
}
onBeforeUnmount(stopReveal)
defineExpose({ open })
</script>
<style scoped>
dialog {
  position: fixed;
  inset: 0;
  border: 0;
  margin: auto;
  padding: 0;
  background: transparent;
  overflow: visible;
  color: #fff7dc;
  width: min(380px, 92vw);
  max-height: 100dvh;
}
dialog:modal {
  overscroll-behavior: contain;
}
dialog::backdrop {
  background: rgba(4, 26, 23, 0.69);
  backdrop-filter: blur(6px);
  overflow: hidden;
  overscroll-behavior: contain;
}
.stage {
  isolation: isolate;
  position: relative;
  text-align: center;
  padding: 10px 0 21px;
  border: 1px solid #e4be78;
  border-radius: 26px;
  background: radial-gradient(ellipse at 50% 32%, #547249, #125349 36%, #093b35 62%, #062d2b);
  box-shadow:
    inset 0 0 0 5px #0e3a32,
    inset 0 0 0 6px #ffd89068,
    0 20px 70px #03161277;
}
.sky {
  z-index: -1;
  position: absolute;
  inset: 6px;
  overflow: hidden;
  border-radius: 20px;
  background:
    radial-gradient(circle at 11px 30px, #fff9 1px, transparent 1.5px) 0 0/77px 63px,
    radial-gradient(circle at 31px 19px, #ffe6b593 0.9px, transparent 1.5px) 0 0/47px 57px,
    radial-gradient(circle at 38px 39px, #fff6 0.8px, transparent 1.4px) 0 0/53px 87px;
  mask-image: linear-gradient(black 34%, transparent 59%);
}
.sky svg {
  width: 100%;
}
.close,
.accept {
  cursor: pointer;
  border: none;
  color: inherit;
}
.close {
  position: absolute;
  right: 14px;
  top: 14px;
  background: #05242166;
  border-radius: 50%;
  padding: 7px;
  display: flex;
  z-index: 1;
}
.close:hover {
  background: #ffffff25;
}
.scene {
  position: relative;
  pointer-events: none;
  width: min(100%, 54dvh);
  aspect-ratio: 360/250;
  margin: auto;
}
.default-box {
  display: grid;
  height: 100%;
  place-items: center;
  font-size: 88px;
}
.scene svg {
  width: 100%;
  display: block;
  overflow: visible;
}
.scene i {
  position: absolute;
  top: 57%;
  left: 50%;
  width: 6px;
  height: 12px;
  border-radius: 1px;
  background: linear-gradient(#ffad23, #fffac4, #ffbb31);
  opacity: 0;
}
.scene i:nth-child(3n) {
  background: linear-gradient(#f43842, #ffc5ac);
}
.scene i:nth-child(4n) {
  width: 15px;
  height: 15px;
  clip-path: polygon(50% 0, 62% 37%, 100% 50%, 62% 62%, 50% 100%, 37% 62%, 0 50%, 37% 37%);
}
.scene i:nth-child(5n) {
  width: 5px;
  height: 5px;
  background: white;
  border-radius: 50%;
}
.stage:not(.revealed) .result {
  visibility: hidden;
}
.result {
  padding: 0 18px;
}
.result h3 {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  color: #ffe5a7;
  font:
    700 20px/1.4 'Songti SC',
    'STSong',
    'Noto Serif SC',
    serif;
  letter-spacing: 3px;
}
.result h3::before,
.result h3::after {
  content: '';
  width: 53px;
  height: 8px;
  background:
    linear-gradient(90deg, transparent, #f1c477 83%, transparent 84%) left center / 100% 1px no-repeat,
    radial-gradient(circle, #ffe3a1 2px, transparent 3px) right center / 8px 8px no-repeat;
}
.result h3::after {
  transform: rotate(180deg);
}
.result strong {
  display: inline-block;
  font-size: 48px;
  line-height: 1.3;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(#fffadd 12%, #ffe9a7 52%, #ffbf5b 88%);
  background-clip: text;
  color: transparent;
  filter: drop-shadow(0 3px 3px #00242199);
}
.result strong.offer {
  font-size: clamp(26px, 8vw, 34px);
  margin: 6px 0;
}
.medal {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  text-align: left;
}
.medal svg {
  width: min(80px, 14dvh);
}
.medal b {
  display: block;
  color: #ffe5a7;
  font-size: 20px;
  letter-spacing: 3px;
}
.invite-box {
  margin: 8px 0 10px;
  padding: 10px 12px;
  border-radius: 14px;
  border: 1px solid #e4be7866;
  background: #04242099;
  display: grid;
  gap: 8px;
}
.invite-code {
  min-inline-size: 0;
  overflow-wrap: anywhere;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #ffe5a7;
  user-select: all;
}
.invite-meta {
  font-size: 12px;
  color: #d6ebe2;
}
.invite-link-btn {
  --btn-color: #fff7dc;
  --btn-bg: #145b4f;
  --btn-border: #e4be7880;
  --btn-hover-bg: #17685a;
  --btn-active-bg: #104b42;
  border-radius: 999px;
}
.result .invite-total {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0 6px;
  font-size: clamp(12px, 3.8vw, 16px);
  font-weight: 600;
}
.invite-total b {
  font-size: clamp(22px, 7.5vw, 32px);
  line-height: 1.3;
  color: #ffda80;
  text-shadow: 0 1px 12px #ffbb3538;
}
.result p {
  text-wrap: balance;
  font-size: 14px;
  margin: 4px 0 20px;
  color: #f4f1d9;
}
.result p:has(+ p) {
  margin-bottom: 8px;
}
.accept {
  position: relative;
  overflow: hidden;
  background: linear-gradient(#fff0bc, #ffcc71 80%, #edaf51);
  color: #643310;
  font-weight: bold;
  letter-spacing: 2px;
  border: 1px solid #ffefaf;
  border-radius: 24px;
  min-width: 202px;
  padding: 10px 32px;
  box-shadow:
    0 3px 0 #b57739,
    0 5px 18px #041d1a99;
}
.accept:hover {
  filter: brightness(1.09);
}
.coin {
  position: fixed;
  pointer-events: none;
  opacity: 0;
  left: 0;
  top: 0;
  z-index: 1000;
  color: #64330d;
  background: #ffdb79;
  border: 2px solid #fff2bc;
  border-radius: 24px;
  box-shadow: 0 0 24px #ffc76f;
  padding: 5px 14px;
  font-size: 20px;
  font-weight: bold;
}
@media (prefers-reduced-motion: no-preference) {
  .revealed .result > * {
    animation: appear 0.35s 0.46s ease-out both;
  }
  .revealed .result strong {
    animation: reveal 0.5s 0.58s both;
  }
  .revealed .result p,
  .revealed .result .invite-box {
    animation-delay: 0.73s;
  }
  .revealed .result .accept {
    animation-delay: 0.84s;
  }
  .revealed .accept::before {
    content: '';
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, transparent 36%, #fff8, transparent 61%);
    animation: shine 0.85s 1.22s both;
  }
  .scene i {
    animation:
      burst var(--duration) var(--delay) linear both,
      drift var(--duration) var(--delay) linear both;
  }
  @keyframes appear {
    from {
      opacity: 0;
      visibility: hidden;
      transform: translateY(8px);
    }
  }
  @keyframes reveal {
    from {
      opacity: 0;
      transform: scale(0.6);
    }
    64% {
      opacity: 1;
      transform: scale(1.12);
    }
  }
  @keyframes shine {
    from {
      transform: translateX(-100%);
    }
    to {
      transform: translateX(100%);
    }
  }
  @keyframes drift {
    from {
      transform: translateX(0) rotate(0deg);
    }
    to {
      transform: translateX(var(--distance)) rotate(var(--spin));
    }
  }
  @keyframes burst {
    0% {
      opacity: 0;
      translate: 0 0;
      animation-timing-function: ease-out;
    }
    9% {
      opacity: 1;
    }
    42% {
      opacity: 1;
      translate: 0 var(--height);
      animation-timing-function: ease-in;
    }
    100% {
      opacity: 0;
      translate: 0 110px;
    }
  }
}
@media (max-height: 480px) {
  .stage {
    padding: 6px 0 12px;
  }
  .scene {
    width: 45dvh;
  }
  .result strong {
    font-size: 32px;
  }
  .result p {
    font-size: 13px;
    margin: 0 0 8px;
  }
  .medal svg {
    width: 52px;
  }
  .invite-box {
    padding: 8px 10px;
    margin: 6px 0 8px;
  }
  .accept {
    padding: 6px 24px;
  }
}
@media (max-height: 700px) {
  .stage:has(.invite-box) .scene {
    width: min(100%, 36dvh);
  }
  dialog {
    overflow: auto;
  }
}
</style>
