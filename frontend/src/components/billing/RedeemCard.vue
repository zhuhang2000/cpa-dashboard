<template>
  <div class="card redeem-card">
    <form class="pane" @submit.prevent="redeem">
      <div class="redeem-title">
        <div class="card-title">兑换码充值</div>
        <span class="badge badge-accent plain"
          ><Icon name="coins" :size="13" />充 ¥100 到账 {{ currency() }}{{ num(100 * ratio) }}</span
        >
      </div>
      <div class="redeem-row">
        <input
          v-model.trim="code"
          class="input mono"
          aria-label="兑换码"
          placeholder="XXXX-XXXX-XXXX-XXXX"
          autocomplete="off"
          spellcheck="false"
          style="letter-spacing: 0.06em; text-transform: uppercase"
        />
        <button class="btn btn-primary" :disabled="redeeming || !code">
          <Icon v-if="redeeming" name="loader" :size="16" />
          {{ redeeming ? '兑换中…' : '立即兑换' }}
        </button>
      </div>
    </form>
    <div class="pane help">
      <div class="bubble">
        <span class="bubble-tab">
          <svg viewBox="0 0 5 5" width="15" height="15" shape-rendering="crispEdges" aria-hidden="true">
            <path fill="#6b4f3a" d="M0 4h1v1H0zM1 3h1v1H1z" />
            <path fill="#e8b84a" d="M3 0h1v1H3zM2 1h1v1H2zM4 1h1v1H4zM3 2h1v1H3z" />
            <path fill="#fff3c4" d="M3 1h1v1H3z" />
          </svg>
          获取额度
        </span>
        <div class="bubble-choices">
          <a v-if="shopUrl" class="bubble-choice primary" :href="shopUrl" target="_blank" rel="noopener noreferrer">
            <svg
              class="choice-icon"
              viewBox="0 0 10 10"
              width="20"
              height="20"
              shape-rendering="crispEdges"
              aria-hidden="true"
            >
              <path
                fill="#2f2f2d"
                d="M3 0h4v1H3zM2 1h1v1H2zM7 1h1v1H7zM1 2h1v1H1zM8 2h1v1H8zM0 3h1v4H0zM9 3h1v4H9zM1 7h1v1H1zM8 7h1v1H8zM2 8h1v1H2zM7 8h1v1H7zM3 9h4v1H3z"
              />
              <path fill="#eab338" d="M3 1h4v1H3zM2 2h6v1H2zM1 3h8v4H1zM2 7h6v1H2zM3 8h4v1H3z" />
              <path fill="#fff3c4" d="M3 2h3v1H3zM2 3h1v3H2z" />
              <path fill="#c88a1e" d="M7 4h1v3H7zM4 7h3v1H4zM3 8h4v1H3z" />
              <path fill="#b47412" d="M4 3h2v4H4z" />
              <path fill="#fff3c4" d="M4 3h1v3H4z" opacity="0.6" />
            </svg>
            <span class="choice-text">
              <span class="choice-title">
                自助购买
                <svg
                  class="px-ext"
                  viewBox="0 0 7 7"
                  width="10"
                  height="10"
                  shape-rendering="crispEdges"
                  aria-hidden="true"
                >
                  <path d="M2 0h5v5H6V1H2zM5 1h1v1H5zM4 2h1v1H4zM3 3h1v1H3zM2 4h1v1H2zM1 5h1v1H1z" />
                </svg>
              </span>
              <span class="choice-sub">24h自动发货</span>
            </span>
          </a>
          <button
            type="button"
            class="bubble-choice"
            aria-haspopup="dialog"
            :aria-expanded="contactAdmin.open"
            @click="contactAdmin.toggle"
          >
            <svg
              class="choice-icon"
              viewBox="0 0 9 9"
              width="20"
              height="20"
              shape-rendering="crispEdges"
              aria-hidden="true"
            >
              <path fill="#2f2f2d" d="M1 0h7v1H1zM0 1h1v5H0zM8 1h1v5H8zM1 6h1v1H1zM3 6h5v1H3zM1 7h3v1H1z" />
              <path fill="#6ec498" d="M1 1h7v5H1z" />
              <path fill="#a8e8c6" d="M1 1h7v1H1zM1 2h1v3H1z" />
              <path fill="#4b9e74" d="M1 5h7v1H1zM2 6h1v1H2z" />
              <path fill="#2f2f2d" d="M2 3h1v1H2zM4 3h1v1H4zM6 3h1v1H6z" />
            </svg>
            <span class="choice-text">
              <span class="choice-title">人工直充</span>
              <span class="choice-sub">联系管理员</span>
            </span>
          </button>
        </div>
      </div>
      <ClaudeArt class="claude-art" />
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import Icon from '@/components/base/Icon.vue'
import ClaudeArt from './ClaudeArt.vue'
import { contactAdmin } from '@/components/support/ContactAdmin.vue'
import { billingApi } from '@/api/billing'
import { siteStore } from '@/stores'
import { currency, money, num } from '@/utils/format'
import { toast } from '@/toast'

const emit = defineEmits(['redeemed'])
// ¥1 buys credit_ratio units of credit.
const ratio = computed(() => Number(siteStore.status?.credit_ratio) || 1)
const shopUrl = computed(() => siteStore.shopUrl)
const code = ref('')
const redeeming = ref(false)

async function redeem() {
  redeeming.value = true
  try {
    const data = await billingApi.redeem({ code: code.value })
    toast.success(`兑换成功，到账 ${money(data.amount)}`)
    code.value = ''
    emit('redeemed')
  } catch (e) {
    toast.error(e.message)
  } finally {
    redeeming.value = false
  }
}
</script>

<style scoped>
/* Code entry on top, where to get one below. When the row stretches the card (a taller balance card beside
   it), the help pane takes the extra height and keeps its content centred. */
.redeem-card {
  display: flex;
  flex-direction: column;
  container-type: inline-size;
}
.pane {
  padding: 20px 24px;
}
.redeem-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
}
/* No visible field label: the card title already names it and the placeholder shows the format. */
.redeem-row {
  margin-top: 14px;
  display: flex;
  gap: 8px;
}
.redeem-row .input {
  min-width: 0;
}
.redeem-row .btn {
  height: 38px;
}

/* Help row: the dialog bubble (self-service purchase + contact-admin) and the mascot "speaking" it from the right. */
.pane.help {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 16px;
  padding: 14px 24px;
  border-top: 1px solid var(--border);
}
/* Transparent (switches sun/moon with the theme), 5:4 like its art, at 3px per art pixel: the bubble's grid.
   Its top and bottom rows are mostly sky, so they bleed into the pane padding and the bubble sets the row height. */
.claude-art {
  flex: none;
  width: 120px;
  height: 96px;
  margin: -6px 0;
}
/* Pixel dialog box on a --u grid, drawn as a raised pixel panel: a 1-pixel ink outline with two-step rounded
   corners and a 1-pixel bevel inside it (light top/left, shade bottom/right), all background layers of the box;
   the speckled panel is ::before, inset by that 2-pixel frame. Colours are the art's palette, one set per theme. */
.bubble {
  --u: 3px;
  --u2: calc(var(--u) * 2);
  --u4: calc(var(--u) * 4);
  --ink: #2f2f2d;
  --hi: #eef2f6;
  --lo: #a9b5c2;
  --panel: #d3dbe3;
  --dot-hi: #e6ebf0;
  --dot-lo: #bcc6d0;
  --title: #2a2030;
  --title-shadow: #b3a6c2;
  --body: #3a3f4c;
  --tab: #e9dfc5;
  --tab-hi: #f7f0dc;
  --tab-lo: #cdbf9c;
  --tab-text: #2f2f2d;
  --choice-hover: rgba(255, 255, 255, 0.48);
  --sep: rgba(74, 88, 108, 0.24);
  --choice-accent: #9a6b16;
  position: relative;
  isolation: isolate;
  /* Balances the tab sticking out above. */
  margin-top: var(--u2);
  padding: calc(var(--u2) + 12px) calc(var(--u2) + 4px) calc(var(--u2) + 4px);
  background:
    linear-gradient(var(--ink), var(--ink)) left var(--u) top var(--u) / var(--u) var(--u) no-repeat,
    linear-gradient(var(--ink), var(--ink)) right var(--u) top var(--u) / var(--u) var(--u) no-repeat,
    linear-gradient(var(--ink), var(--ink)) left var(--u) bottom var(--u) / var(--u) var(--u) no-repeat,
    linear-gradient(var(--ink), var(--ink)) right var(--u) bottom var(--u) / var(--u) var(--u) no-repeat,
    linear-gradient(var(--hi), var(--hi)) left var(--u2) top var(--u) / calc(100% - var(--u4)) var(--u) no-repeat,
    linear-gradient(var(--hi), var(--hi)) left var(--u) top var(--u2) / var(--u) calc(100% - var(--u4)) no-repeat,
    linear-gradient(var(--lo), var(--lo)) left var(--u2) bottom var(--u) / calc(100% - var(--u4)) var(--u) no-repeat,
    linear-gradient(var(--lo), var(--lo)) right var(--u) top var(--u2) / var(--u) calc(100% - var(--u4)) no-repeat,
    linear-gradient(var(--ink), var(--ink)) left var(--u2) top 0 / calc(100% - var(--u4)) var(--u) no-repeat,
    linear-gradient(var(--ink), var(--ink)) left var(--u2) bottom 0 / calc(100% - var(--u4)) var(--u) no-repeat,
    linear-gradient(var(--ink), var(--ink)) left 0 top var(--u2) / var(--u) calc(100% - var(--u4)) no-repeat,
    linear-gradient(var(--ink), var(--ink)) right 0 top var(--u2) / var(--u) calc(100% - var(--u4)) no-repeat;
}
:root[data-theme='dark'] .bubble {
  --ink: #4a4d57;
  --hi: #343c4f;
  --lo: #171b25;
  --panel: #232a38;
  --dot-hi: #2d3546;
  --dot-lo: #1b202b;
  --title: #f1ecf7;
  --title-shadow: #0a0b0f;
  --body: #b7bfce;
  --tab: #3b3528;
  --tab-hi: #4d4534;
  --tab-lo: #2a2519;
  --tab-text: #efe3c2;
  --choice-hover: rgba(255, 255, 255, 0.08);
  --sep: rgba(180, 198, 224, 0.16);
  --choice-accent: #eab338;
}
/* Panel: one-pixel speckles from three square-dot grids of different sizes, so they read as scattered. */
.bubble::before {
  content: '';
  position: absolute;
  inset: var(--u2);
  z-index: -1;
  background:
    conic-gradient(from 270deg at var(--u) var(--u), var(--dot-hi) 25%, transparent 0) 9px 6px / 57px 39px,
    conic-gradient(from 270deg at var(--u) var(--u), var(--dot-lo) 25%, transparent 0) 33px 24px / 69px 45px,
    conic-gradient(from 270deg at var(--u) var(--u), var(--dot-hi) 25%, transparent 0) 48px 30px / 81px 27px,
    var(--panel);
}
/* Tail toward the mascot, cut out of the frame itself: panel pixels open the shade and ink columns, and the
   ink outline steps out to a point. The pseudo-element is the root pixel on the ink column; each shadow adds
   one pixel:
     col  -1 0 1 2 3
     -3    ▒ █ · · ·      █ ink   ▒ shade   ░ panel
     -2    ░ ░ █ · ·
     -1    ░ ░ ░ █ ·
      0    ░ ░ ░ ░ █
      1    ░ ░ ░ █ ·
      2    ░ ░ █ · ·
      3    ▒ █ · · ·                                 */
.bubble::after {
  content: '';
  position: absolute;
  top: calc(50% - var(--u) / 2);
  left: calc(100% - var(--u));
  width: var(--u);
  height: var(--u);
  background: var(--panel);
  box-shadow:
    calc(var(--u) * -1) calc(var(--u) * -2) var(--panel),
    calc(var(--u) * -1) calc(var(--u) * -1) var(--panel),
    calc(var(--u) * -1) 0 var(--panel),
    calc(var(--u) * -1) var(--u) var(--panel),
    calc(var(--u) * -1) var(--u2) var(--panel),
    0 calc(var(--u) * -2) var(--panel),
    0 calc(var(--u) * -1) var(--panel),
    0 var(--u) var(--panel),
    0 var(--u2) var(--panel),
    var(--u) calc(var(--u) * -2) var(--ink),
    var(--u) calc(var(--u) * -1) var(--panel),
    var(--u) 0 var(--panel),
    var(--u) var(--u) var(--panel),
    var(--u) var(--u2) var(--ink),
    var(--u2) calc(var(--u) * -1) var(--ink),
    var(--u2) 0 var(--panel),
    var(--u2) var(--u) var(--ink),
    calc(var(--u) * 3) 0 var(--ink);
}
/* "获取额度" tab riding the top frame: one-pixel notched ink outline, bevelled cream face. */
.bubble-tab {
  position: absolute;
  top: calc(var(--u) * -1);
  left: var(--u4);
  display: flex;
  align-items: center;
  gap: 4px;
  height: calc(var(--u) * 6);
  padding: 0 var(--u2);
  background: var(--tab);
  box-shadow:
    0 calc(var(--u) * -1) var(--ink),
    0 var(--u) var(--ink),
    calc(var(--u) * -1) 0 var(--ink),
    var(--u) 0 var(--ink),
    inset 0 var(--u) var(--tab-hi),
    inset 0 calc(var(--u) * -1) var(--tab-lo);
  color: var(--tab-text);
  font-size: 12px;
  font-weight: 600;
}
.bubble-choices {
  display: flex;
  align-items: stretch;
  gap: 8px;
}
.bubble-choice {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  flex: 1 1 auto;
  min-block-size: 44px;
  padding: 6px 12px 6px 18px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--title);
  font-family: inherit;
  text-decoration: none;
  text-align: left;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color 0.18s ease;
}
.bubble-choice + .bubble-choice::before {
  content: '';
  position: absolute;
  left: -4.5px;
  top: 8px;
  bottom: 8px;
  width: 1px;
  background: linear-gradient(to bottom, transparent, var(--sep) 28%, var(--sep) 72%, transparent);
  pointer-events: none;
}
.bubble-choice:hover,
.bubble-choice:focus-visible {
  background: var(--choice-hover);
}
.bubble-choice:active {
  transform: translateY(1px);
}
.bubble-choice:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
.bubble-choice::after {
  content: '';
  position: absolute;
  left: 6px;
  top: 50%;
  width: 2px;
  height: 2px;
  margin-top: -1px;
  background: currentColor;
  box-shadow:
    0 -4px,
    0 -2px,
    0 2px,
    0 4px,
    2px -2px,
    2px 0,
    2px 2px,
    4px 0;
  opacity: 0;
  pointer-events: none;
}
.bubble-choice.primary::after,
.bubble-choice.primary .px-ext {
  color: var(--choice-accent);
}
.bubble-choice.primary::after,
.bubble-choice:is(:hover, :focus-visible)::after {
  opacity: 1;
}
@media (prefers-reduced-motion: no-preference) {
  .bubble-choice.primary::after,
  .bubble-choice:is(:hover, :focus-visible)::after {
    animation: rpg-cursor 1.1s steps(1) infinite;
  }
}
.bubble-choices:has(.bubble-choice:not(.primary):is(:hover, :focus-visible)) .bubble-choice.primary::after {
  opacity: 0;
  animation: none;
}
.choice-icon,
.px-ext {
  flex: none;
}
.choice-text {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.choice-title {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13.5px;
  font-weight: 700;
  line-height: 1.25;
  text-shadow: 1px 1px 0 var(--title-shadow);
}
.choice-sub {
  color: var(--body);
  font-size: 11px;
  font-weight: 500;
  line-height: 1.2;
}
.px-ext {
  fill: currentColor;
}
@keyframes rpg-cursor {
  50% {
    transform: translateX(var(--u));
  }
}
@media (pointer: coarse) {
  .bubble-choice {
    min-block-size: 48px;
    padding: 8px 14px 8px 20px;
  }
}
/* Too narrow: drop the decorative mascot and bubble tail, and let choices span full width. */
@container (max-width: 440px) {
  .pane.help {
    justify-content: stretch;
  }
  .bubble {
    flex: 1;
    min-width: 0;
  }
  .claude-art,
  .bubble::after {
    display: none;
  }
}
@container (max-width: 320px) {
  .bubble-choices {
    flex-direction: column;
  }
  .bubble-choice {
    justify-content: flex-start;
  }
  .bubble-choice + .bubble-choice::before {
    left: 10px;
    right: 10px;
    top: -4.5px;
    bottom: auto;
    width: auto;
    height: 1px;
    background: linear-gradient(to right, transparent, var(--sep) 20%, var(--sep) 80%, transparent);
  }
}
@media (max-width: 560px) {
  .pane {
    padding: 16px;
  }
}
</style>
