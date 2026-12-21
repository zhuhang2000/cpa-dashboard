<template>
  <section id="honors" class="card honors" aria-labelledby="honor-heading">
    <div class="showcase" aria-live="polite">
      <div class="crest">
        <HonorMedal v-if="wornBadge" :key="wornBadge.id" class="medal" :kind="wornBadge.id" />
        <Icon v-else name="user" :size="46" :stroke="1.2" />
      </div>
      <div class="identity">
        <div class="truncate">{{ sessionStore.user?.username }}</div>
        <div v-if="wornTitle" :key="wornTitle.id" class="inscription">
          <span aria-hidden="true">✦</span>{{ wornTitle.title }}<span aria-hidden="true">✦</span>
        </div>
        <div v-else class="no-title">未佩戴称号</div>
        <div class="current">{{ wornBadge ? `勋章 · ${wornBadge.name}` : '未佩戴勋章' }}</div>
      </div>
    </div>

    <div class="cabinet">
      <h2 id="honor-heading" class="card-title">
        我的勋章 <span v-if="earned" class="count">{{ earned.size }} / {{ honors.length }}</span>
      </h2>
      <div v-if="error" class="row-between" role="alert">
        {{ error }}
        <button type="button" class="btn btn-sm" @click="load">重试</button>
      </div>
      <div v-else-if="!earned" class="skeleton" style="height: 160px" aria-label="正在加载勋章" />
      <div v-else class="collection" role="group" aria-label="选择勋章查看详情">
        <button
          v-for="item in honors"
          :key="item.id"
          type="button"
          class="tile"
          :class="{ locked: !earned.has(item.id) }"
          :aria-pressed="selected === item"
          :aria-label="`${item.name}，${status(item)}`"
          aria-controls="honor-details"
          @click="selected = item"
        >
          <HonorMedal class="miniature" :kind="item.id" />
          <span>{{ item.name }}</span>
          <Icon v-if="!earned.has(item.id)" class="corner" name="lock" :size="13" />
          <Icon v-else-if="item === wornBadge" class="corner worn" name="check" :size="16" :stroke="3" />
        </button>
      </div>
      <div v-if="earned" id="honor-details" class="row-between wrap details">
        <div aria-live="polite">
          <div class="row wrap">
            <span class="rarity" :class="selected.id">{{ selected.rarity }}</span>
            <strong>称号「{{ selected.title }}」</strong>
            <span v-if="earned.has(selected.id)" class="muted"
              >{{ earnedDate.format(earned.get(selected.id)) }} 获得</span
            >
            <span v-else class="muted">{{ status(selected) }}</span>
          </div>
          <p v-if="selected.rule" class="card-sub">{{ selected.rule }}</p>
        </div>
        <div v-if="earned.has(selected.id)" class="row actions">
          <button
            type="button"
            class="btn btn-sm equip-btn"
            :class="{ active: wornBadge === selected }"
            :aria-pressed="wornBadge === selected"
            :disabled="saving"
            @click="toggle('equipped_badge')"
          >
            <Icon :name="wornBadge === selected ? 'check' : 'plus'" :size="14" />
            {{ wornBadge === selected ? '勋章佩戴中' : '佩戴勋章' }}
          </button>
          <button
            type="button"
            class="btn btn-sm equip-btn"
            :class="{ active: wornTitle === selected }"
            :aria-pressed="wornTitle === selected"
            :disabled="saving"
            @click="toggle('equipped_title')"
          >
            <Icon :name="wornTitle === selected ? 'check' : 'plus'" :size="14" />
            {{ wornTitle === selected ? '称号佩戴中' : '佩戴称号' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { accountsApi } from '@/api/accounts'
import Icon from '@/components/base/Icon.vue'
import { sessionStore } from '@/stores'
import { toast } from '@/toast'
import HonorMedal from './HonorMedal.vue'
import { honors, wornBadge, wornTitle } from './honors'

const earnedDate = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai' })
const earned = shallowRef(null)
const saving = ref(false)
const error = ref('')
const selected = shallowRef(wornBadge.value ?? wornTitle.value ?? honors[0])

function status(item) {
  if (!earned.value.has(item.id)) return item.rule ? '未解锁' : '暂未开放'
  return item === wornBadge.value ? '勋章佩戴中' : '已获得'
}

const userId = sessionStore.user.id
function applyHonors({ items, equipped_badge, equipped_title }) {
  if (sessionStore.user?.id !== userId) return
  earned.value = new Map(items.map((item) => [item.id, item.earned_at]))
  Object.assign(sessionStore.user, { equipped_badge, equipped_title })
}

async function load() {
  error.value = ''
  try {
    applyHonors(await accountsApi.getHonors())
  } catch (e) {
    error.value = e.message
  }
}

async function toggle(field) {
  if (saving.value) return
  saving.value = true
  try {
    const id = selected.value.id
    applyHonors(await accountsApi.updateHonors({ [field]: sessionStore.user[field] === id ? null : id }))
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.honors {
  container-type: inline-size;
  overflow: hidden;
  scroll-margin-top: calc(var(--topbar-h) + 16px);
}
.showcase {
  position: relative;
  isolation: isolate;
  display: flex;
  align-items: center;
  gap: clamp(24px, 4cqw, 46px);
  height: 172px;
  padding: 0 clamp(34px, 6cqw, 80px);
  color: #fff9e6;
  background:
    radial-gradient(ellipse at 12% 115%, #28735b, transparent 62%),
    linear-gradient(115deg, #0c4139, #082f30 55%, #0d4147);
}
.showcase::before,
.showcase::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: -1;
}
.showcase::before {
  left: auto;
  width: min(64%, 540px);
  background: url('./winter.svg') right bottom / auto 100% no-repeat;
  mask-image: linear-gradient(to right, transparent, black min(70%, 330px));
}
.showcase::after {
  background-image:
    radial-gradient(circle at 15px 33px, #fff8c7 1px, transparent 1.6px),
    radial-gradient(circle at 43px 12px, #ffffdd99 0.7px, transparent 1.3px),
    radial-gradient(circle at 64px 47px, #fff7c555 1px, transparent 1.7px);
  background-size:
    173px 117px,
    79px 75px,
    113px 81px;
}
.crest {
  position: relative;
  display: grid;
  flex: none;
  width: 124px;
  aspect-ratio: 1;
  place-items: center;
  border-radius: 50%;
  color: #ffe3a2;
  background: radial-gradient(#eec77b7a, #eec77b14 67%, transparent 70%);
  border: 1px solid #f3d89656;
  box-shadow: 0 0 42px #ffde8730;
}
.crest::before {
  content: '';
  position: absolute;
  inset: -7px;
  border: 1px dashed #f4db9666;
  border-radius: inherit;
}
.crest .medal {
  width: 94%;
  filter: drop-shadow(0 6px 6px #08251c80);
}
.identity {
  min-width: 0;
  max-width: 58%;
  text-shadow: 0 1px 6px #0d2b28;
}
.identity .truncate {
  font-weight: 600;
  font-size: 16px;
}
.inscription,
.no-title {
  margin: 4px 0 8px;
  color: #ffdf95;
  font:
    bold 30px/1.35 'Songti SC',
    'STSong',
    serif;
  letter-spacing: 0.12em;
}
.inscription span {
  display: inline-block;
  vertical-align: middle;
  font-size: 15px;
  margin: 0 9px 4px 0;
}
.inscription span:last-child {
  margin: 0 0 4px 6px;
}
.current {
  color: #d2eae0;
  font-size: 13px;
  letter-spacing: 0.06em;
}
.cabinet {
  padding: 18px 20px;
}
.muted,
.count {
  font-size: 12px;
}
.count {
  color: var(--accent-text);
  font-weight: 500;
  margin-left: 5px;
}
.collection {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(8px, 1.6cqw, 20px);
  margin: 14px 0 18px;
}
.tile {
  position: relative;
  cursor: pointer;
  display: grid;
  place-items: center;
  padding: 12px 0 10px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: linear-gradient(to top, var(--surface-2), var(--surface));
  gap: 6px;
  color: var(--text-2);
  font-weight: 500;
  font-size: 13px;
}
.tile:hover {
  border-color: var(--accent);
}
.tile[aria-pressed='true'] {
  border-color: var(--accent);
  background: linear-gradient(to top, var(--accent-soft), var(--surface));
  box-shadow: inset 0 0 0 1px var(--accent);
  color: var(--accent-text);
  font-weight: 600;
}
.miniature {
  width: min(73%, 84px);
  filter: drop-shadow(0 3px 3px #59360f21);
}
.locked {
  color: var(--muted);
}
.locked .miniature {
  filter: saturate(0.1);
  opacity: 0.52;
}
.corner {
  position: absolute;
  right: 7px;
  top: 7px;
}
.worn {
  color: var(--on-accent);
  background: var(--accent);
  border-radius: 50%;
  padding: 2px;
}
.details {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px 16px;
  gap: 12px 16px;
}
.equip-btn {
  --btn-bg: var(--surface);
  --btn-color: var(--text-2);
  --btn-border: var(--border-strong);
  --btn-shadow: none;
  border-radius: 999px;
}
.equip-btn.active {
  --btn-bg: var(--accent-soft);
  --btn-color: var(--accent-text);
  --btn-border: color-mix(in srgb, var(--accent) 42%, var(--border));
  --btn-hover-bg: color-mix(in srgb, var(--accent) 16%, var(--surface));
  --btn-hover-border: var(--accent);
  --btn-active-bg: color-mix(in srgb, var(--accent) 22%, var(--surface));
}
.rarity {
  background: var(--surface-3);
  color: var(--text-2);
  padding: 1px 7px;
  font-size: 12px;
  font-weight: 600;
  border-radius: 4px;
}
.tree {
  color: var(--success);
  background: var(--success-soft);
}
.star {
  color: var(--info);
  background: var(--info-soft);
}
.card-sub {
  margin-top: 6px;
}
@media (max-width: 860px) {
  /* 留出右侧悬浮的联系管理员按钮的位置 */
  .cabinet {
    padding-right: 24px;
  }
}
@container (min-width: 566px) and (max-width: 680px) {
  .showcase::before {
    background-position: right -48px bottom;
  }
}
@container (max-width: 565px) {
  .showcase {
    height: 142px;
    padding: 0 22px;
    gap: 20px;
  }
  .showcase::before {
    width: 52%;
    background-size: auto 80%;
    background-position: right -48px bottom;
    mask-image: linear-gradient(to right, transparent, black 70%), linear-gradient(transparent 20%, black 35%);
    mask-composite: intersect;
    opacity: 0.72;
  }
  .crest {
    width: clamp(68px, 22cqw, 94px);
  }
  .inscription,
  .no-title {
    font-size: clamp(18px, 5.9cqw, 25px);
    letter-spacing: 0.06em;
  }
  .inscription span {
    font-size: 11px;
    margin-right: 5px;
  }
  .current {
    font-size: 12px;
  }
  .cabinet {
    padding: 14px 24px 14px 12px;
  }
  .collection {
    gap: 4px;
    margin: 12px 0;
  }
  .tile {
    font-size: clamp(11px, 3.2cqw, 13px);
    padding: 14px 0 7px;
  }
  .corner {
    right: 2px;
    top: 2px;
    width: 12px;
    height: 12px;
  }
  .details {
    padding: 12px;
  }
  .actions {
    width: 100%;
  }
  .actions button {
    flex: 1;
  }
}
@media (prefers-reduced-motion: no-preference) {
  .miniature {
    transition: transform 0.25s ease;
  }
  .tile:hover .miniature {
    transform: translateY(-3px) scale(1.05);
  }
  .crest svg,
  .inscription {
    animation: equip 0.5s ease-out;
  }
}
@keyframes equip {
  0% {
    transform: scale(0.85);
    opacity: 0;
  }
  60% {
    transform: scale(1.07);
  }
}
</style>
