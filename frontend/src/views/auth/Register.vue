<template>
  <template v-if="!christmas">
    <h1 class="auth-title">创建账号</h1>
    <p class="auth-sub">注册后按新手指引接入Codex</p>
  </template>

  <div v-if="!siteStore.status?.allow_register" class="alert alert-warning">
    <Icon name="lock" :size="16" />
    <div class="alert-body">当前未开放注册，请联系管理员开通账号。</div>
  </div>

  <form v-else novalidate @submit.prevent="submit">
    <div class="field">
      <label for="reg-user">用户名</label>
      <input
        id="reg-user"
        v-model.trim="form.username"
        class="input"
        autocomplete="username"
        placeholder="3-32 位字母、数字、下划线"
        :autofocus="!christmas"
      />
    </div>
    <div class="field">
      <label for="reg-email">邮箱 <span class="faint">（选填）</span></label>
      <input
        id="reg-email"
        v-model.trim="form.email"
        class="input"
        type="email"
        autocomplete="email"
        placeholder="name@example.com"
      />
    </div>
    <div class="field">
      <label for="reg-pass">密码</label>
      <PasswordInput
        id="reg-pass"
        v-model="form.password"
        v-model:visible="showPassword"
        autocomplete="new-password"
        placeholder="至少 8 位"
      />
      <div class="strength">
        <span v-for="i in 4" :key="i" :class="{ on: strength >= i }" :data-level="strength" />
      </div>
    </div>
    <div class="field">
      <label for="reg-pass2">确认密码</label>
      <input
        id="reg-pass2"
        v-model="form.confirm"
        class="input"
        :type="showPassword ? 'text' : 'password'"
        autocomplete="new-password"
        placeholder="再次输入密码"
      />
    </div>
    <div class="field">
      <label for="reg-invite">
        <template v-if="christmas">圣诞邀请码</template>
        <template v-else>邀请码 <span class="faint">（选填）</span></template>
      </label>
      <input
        id="reg-invite"
        v-model.trim="form.inviteCode"
        class="input"
        autocomplete="off"
        :placeholder="christmas && offer ? `${offer.prefix}-XXXXXX` : '请输入邀请码'"
        :required="christmas"
        :aria-describedby="inviteHint ? 'reg-invite-hint' : undefined"
      />
      <div v-if="inviteHint" id="reg-invite-hint" class="field-hint">{{ inviteHint }}</div>
    </div>
    <div v-if="error" class="alert alert-danger" style="margin-bottom: 16px">
      <Icon name="alert" :size="16" />
      <div class="alert-body">{{ error }}</div>
    </div>
    <button class="btn btn-primary btn-lg btn-block" :disabled="loading || !!unavailable">
      <Icon v-if="loading" name="loader" :size="16" />
      {{ loading ? '注册中…' : unavailable || (christmas ? '注册并领取赠金' : '注册并登录') }}
    </button>
  </form>
  <p class="auth-foot">已有账号？<RouterLink to="/login">直接登录</RouterLink></p>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '@/components/base/Icon.vue'
import PasswordInput from '@/components/base/PasswordInput.vue'
import { accountsApi } from '@/api/accounts'
import { setUser, siteStore } from '@/stores'
import { toast } from '@/toast'
import { isChristmasInvite } from '@/utils/format'

const props = defineProps({ christmas: Boolean })
const router = useRouter()
const route = useRoute()
const form = reactive({ username: '', email: '', password: '', confirm: '', inviteCode: '' })
const loading = ref(false)
const error = ref('')
// The confirmation field shows and hides together with the password.
const showPassword = ref(false)
const offer = computed(() => siteStore.christmasInvite)
const unavailable = computed(() => {
  if (!props.christmas) return ''
  if (!offer.value) return '圣诞邀请暂不可用'
  const today = siteStore.status.checkin.today
  if (today < offer.value.valid_on) return '圣诞邀请尚未开始'
  if (today > offer.value.expires_on) return '圣诞邀请已结束'
  return ''
})
const inviteHint = computed(() => {
  const base = siteStore.status?.invite_bonus
  if (props.christmas) return offer.value ? `有效期至 ${offer.value.expires_on} 当天结束（站点时间）。` : ''
  if (isChristmasInvite(form.inviteCode)) {
    return `有效期至 ${offer.value.expires_on}，注册成功后双方各得 ${base + offer.value.bonus} 美元赠金。`
  }
  return base ? `使用邀请码注册，你和邀请人各得 ${base} 美元赠金。` : ''
})

watch(
  () => route.query.invite,
  (code) => {
    form.inviteCode = typeof code === 'string' ? code.trim() : ''
  },
  { immediate: true },
)

const strength = computed(() => {
  const p = form.password
  if (!p) return 0
  let score = p.length >= 8 ? 1 : 0
  if (p.length >= 12) score++
  if (/[a-z]/.test(p) && /[A-Z]/.test(p)) score++
  if (/\d/.test(p) && /[^A-Za-z0-9]/.test(p)) score++
  return Math.max(1, score)
})

async function submit() {
  if (loading.value || unavailable.value) return
  error.value = ''
  if (!/^[A-Za-z0-9_-]{3,32}$/.test(form.username)) {
    error.value = '用户名需为 3-32 位字母、数字、下划线或短横线'
    return
  }
  if (form.password.length < 8) {
    error.value = '密码至少 8 位'
    return
  }
  if (form.password !== form.confirm) {
    error.value = '两次输入的密码不一致'
    return
  }
  if (props.christmas && !isChristmasInvite(form.inviteCode)) {
    error.value = '请输入圣诞邀请码，或切换到普通注册'
    return
  }
  loading.value = true
  try {
    const data = await accountsApi.register({
      username: form.username,
      email: form.email,
      password: form.password,
      invite_code: form.inviteCode,
    })
    setUser(data.user)
    toast.success('注册成功，欢迎加入！')
    router.replace('/')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.strength {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
  margin-top: 2px;
}
.strength span {
  height: 4px;
  border-radius: 2px;
  background: var(--chart-track);
}
.strength span.on[data-level='1'] {
  background: var(--danger);
}
.strength span.on[data-level='2'] {
  background: var(--warning);
}
.strength span.on[data-level='3'],
.strength span.on[data-level='4'] {
  background: var(--success);
}
</style>
