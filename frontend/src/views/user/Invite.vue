<template>
  <div class="stack" style="max-width: 640px">
    <div>
      <h1 class="page-title">邀请好友</h1>
      <p v-if="siteStore.status?.invite_bonus" class="page-desc">
        好友使用邀请码注册后，你们各得 {{ siteStore.status.invite_bonus }} 美元赠金。
      </p>
    </div>
    <section class="card">
      <div class="card-header">
        <h2 class="card-title">我的邀请码</h2>
        <strong v-if="inviteCode" class="mono">{{ inviteCode }}</strong>
      </div>
      <div class="card-body">
        <template v-if="inviteCode">
          <div class="row-between wrap">
            <label class="field-label" for="invite-link">邀请链接</label>
            <CopyButton :text="inviteLink" label="复制邀请链接" />
          </div>
          <input id="invite-link" class="input" readonly :value="inviteLink" @focus="$event.target.select()" />
        </template>
        <button v-else class="btn btn-primary" :disabled="generating" @click="generateInviteCode">
          {{ generating ? '生成中…' : '生成邀请码' }}
        </button>
        <p class="field-hint" style="margin-top: 10px">邀请码生成后固定不变，可邀请多位好友。</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import CopyButton from '@/components/base/CopyButton.vue'
import { accountsApi } from '@/api/accounts'
import { sessionStore, siteStore } from '@/stores'
import { toast } from '@/toast'

const inviteCode = computed(() => sessionStore.user?.invite_code)
const inviteLink = computed(() => `${window.location.origin}/register?invite=${encodeURIComponent(inviteCode.value)}`)
const generating = ref(false)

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
