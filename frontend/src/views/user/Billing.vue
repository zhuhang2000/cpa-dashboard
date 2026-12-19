<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">充值中心</h1>
        <p class="page-desc">为你的 AI 续航，随时接着用。</p>
      </div>
    </div>

    <div class="wallet">
      <section class="card balance-card" aria-label="账户额度">
        <div class="balance-main">
          <div class="balance-head">
            <div class="balance-label">当前可用额度</div>
            <div class="balance-value num" :class="{ 'text-danger': balance <= 0 }">
              {{ money(balance) }}
            </div>
            <span class="badge plain balance-tag"><Icon name="zap" :size="13" />按量扣费 · 余额不过期</span>
          </div>
          <SpendTrend class="balance-trend" />
          <div class="balance-stats">
            <div>
              <span>累计充值</span><b class="num">{{ money(user.total_recharge || 0) }}</b>
            </div>
            <div>
              <span>累计消费</span><b class="num">{{ money(user.total_spent || 0) }}</b>
            </div>
          </div>
        </div>
      </section>
      <RedeemCard class="wallet-redeem" @redeemed="onRedeemed" />
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-title">余额记录</div>
      </div>
      <TransactionTable :list="tx" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import Icon from '@/components/base/Icon.vue'
import TransactionTable from '@/components/shared/TransactionTable.vue'
import RedeemCard from '@/components/billing/RedeemCard.vue'
import SpendTrend from '@/components/billing/SpendTrend.vue'
import { billingApi } from '@/api/billing'
import { usePagedList } from '@/composables/usePagedList'
import { refreshUser, sessionStore } from '@/stores'
import { money } from '@/utils/format'

const user = computed(() => sessionStore.user || {})
const balance = computed(() => Number(user.value.balance) || 0)
const tx = usePagedList(billingApi.listTransactions)

// A redeemed code changes the balance and adds a ledger entry.
function onRedeemed() {
  refreshUser()
  tx.load(1)
}

onMounted(() => {
  refreshUser()
  tx.load(1)
})
</script>

<style scoped>
/* Balance on the left, recharge on the right, stretched to one height so their tops and bottoms line up. */
.wallet {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.balance-card {
  display: flex;
  flex-direction: column;
  container-type: inline-size;
}
/* Amount and usage-rule tag top-left, totals pinned to the bottom-left; the 7-day spend curve fills the
   full height on the right, so extra height from the row grows the chart. Stacked when the card is narrow. */
.balance-main {
  flex: 1;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  grid-template-rows: auto 1fr;
  grid-template-areas:
    'head trend'
    'stats trend';
  gap: 30px 32px;
  padding: 20px 24px;
}
.balance-head {
  grid-area: head;
}
.balance-trend {
  grid-area: trend;
}
@container (max-width: 460px) {
  .balance-main {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: none;
    grid-template-areas: 'head' 'trend' 'stats';
  }
}
.balance-label {
  color: var(--muted);
  font-size: 13px;
  font-weight: 500;
}
.balance-value {
  margin-top: 8px;
  font-size: 36px;
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}
.balance-tag {
  margin-left: -10px;
  margin-top: 10px;
}
.balance-stats {
  grid-area: stats;
  align-self: end;
  display: flex;
  flex-wrap: wrap;
  row-gap: 8px;
}
.balance-stats > div {
  padding-right: 20px;
}
.balance-stats > div + div {
  padding-left: 20px;
  border-left: 1px solid var(--border);
}
.balance-stats span {
  display: block;
  color: var(--muted);
  font-size: 12px;
}
.balance-stats b {
  display: block;
  margin-top: 2px;
  font-size: 15px;
  font-weight: 600;
}
@media (max-width: 900px) {
  .wallet {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 560px) {
  .balance-main {
    padding: 18px 16px 16px;
  }
  .balance-value {
    font-size: 30px;
  }
}
</style>
