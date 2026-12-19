<template>
  <div class="stack invite-page">
    <h1 class="page-title">邀请好友</h1>
    <div class="grid rewards">
      <StatCard icon="user-plus" label="成功邀请" :value="ready ? `${num(invites.total)} 人` : '—'" :loading="loading">
        <template v-if="siteStore.status?.invite_bonus" #sub>
          好友用邀请码注册，双方各得 <strong>${{ siteStore.status.invite_bonus }}</strong> 赠金
        </template>
      </StatCard>
      <StatCard
        icon="coins"
        tone="amber"
        label="累计充值返利"
        :value="ready ? money(invites.total_rebate) : '—'"
        :loading="loading"
      >
        <template v-if="siteStore.status?.invite_rebate_percent" #sub>
          你可获得好友首充金额的 <strong>{{ siteStore.status.invite_rebate_percent }}%</strong> 作为赠金
        </template>
      </StatCard>
    </div>
    <section class="card card-body stack">
      <div class="row-between wrap">
        <div>
          <div class="row">
            <h2 class="card-title">我的邀请码</h2>
            <strong v-if="inviteCode" class="mono invite-code">{{ inviteCode }}</strong>
          </div>
          <p class="card-sub">邀请码生成后固定不变，可邀请多位好友。</p>
        </div>
        <button v-if="!inviteCode" class="btn btn-primary" :disabled="generating" @click="generateInviteCode">
          {{ generating ? '生成中…' : '生成邀请码' }}
        </button>
      </div>
      <div v-if="inviteCode">
        <label class="field-label" for="invite-link">邀请链接</label>
        <div class="invite-link">
          <input id="invite-link" class="input" readonly :value="inviteLink" @focus="$event.target.select()" />
          <CopyButton primary :text="inviteLink" label="复制邀请链接" />
        </div>
      </div>
    </section>
    <section class="card">
      <div class="card-header">
        <h2 class="card-title">邀请记录</h2>
      </div>
      <div v-if="loading" class="card-body">
        <div class="skeleton" style="height: 44px" />
      </div>
      <EmptyState v-else-if="!ready" icon="alert" title="邀请记录加载失败">
        <button class="btn btn-sm" @click="invites.load()">重新加载</button>
      </EmptyState>
      <EmptyState v-else-if="!invites.total" icon="users" title="暂无成功邀请的好友" />
      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>用户名</th>
              <th class="right">注册日期</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="friend in invites.items" :key="friend.username">
              <td class="cell-main">{{ friend.username }}</td>
              <td class="right num nowrap">{{ date(friend.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="invites.total > invites.page_size" class="card-footer">
        <Pagination :page="invites.page" :total="invites.total" :page-size="invites.page_size" @change="invites.load" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import CopyButton from '@/components/base/CopyButton.vue'
import EmptyState from '@/components/base/EmptyState.vue'
import Pagination from '@/components/base/Pagination.vue'
import StatCard from '@/components/base/StatCard.vue'
import { accountsApi } from '@/api/accounts'
import { usePagedList } from '@/composables/usePagedList'
import { sessionStore, siteStore } from '@/stores'
import { toast } from '@/toast'
import { date, money, num } from '@/utils/format'

const invites = usePagedList(accountsApi.listInvites)
const ready = computed(() => invites.total_rebate != null)
const loading = computed(() => !ready.value && invites.loading)
const inviteCode = computed(() => sessionStore.user?.invite_code)
const inviteLink = computed(() => `${window.location.origin}/register?invite=${encodeURIComponent(inviteCode.value)}`)
const generating = ref(false)

onMounted(() => invites.load())

async function generateInviteCode() {
  const userId = sessionStore.user.id
  generating.value = true
  try {
    const data = await accountsApi.generateInviteCode()
    if (sessionStore.user?.id === userId) sessionStore.user.invite_code = data.invite_code
  } catch (e) {
    toast.error(e.message)
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.invite-page {
  max-width: 800px;
  gap: 16px;
}
.rewards {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr));
}
.rewards strong {
  color: var(--accent-text);
}
.cell-main {
  overflow-wrap: anywhere;
}
.invite-code {
  padding: 3px 10px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-text);
  font-size: 17px;
  letter-spacing: 0.08em;
  user-select: all;
}
.invite-link {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 140px;
  gap: 10px;
  margin-top: 6px;
}
.invite-link .input {
  background: var(--surface-2);
  text-overflow: ellipsis;
}
.invite-link .btn {
  height: 38px;
}
@media (max-width: 560px) {
  .invite-link {
    grid-template-columns: minmax(0, 1fr);
  }
  .invite-page .btn {
    width: 100%;
    height: 42px;
  }
}
</style>
