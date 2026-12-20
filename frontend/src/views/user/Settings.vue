<template>
  <div class="stack">
    <div class="page-header" style="margin-bottom: 0">
      <div>
        <h1 class="page-title">个人设置</h1>
        <p class="page-desc">管理称号、勋章、账号资料与登录密码。</p>
      </div>
    </div>

    <HonorCollection v-if="sessionStore.user" :key="sessionStore.user.id" />

    <section class="card account" aria-labelledby="account-title">
      <div class="card-header">
        <h2 id="account-title" class="card-title">账号资料</h2>
        <div class="row">
          <button class="btn btn-sm" @click="passwordOpen = true"><Icon name="lock" :size="15" />修改密码</button>
          <button class="btn btn-sm btn-ghost" @click="doLogout"><Icon name="logout" :size="15" />退出登录</button>
        </div>
      </div>
      <div class="card-body account-body">
        <dl class="account-info">
          <div>
            <dt>用户名</dt>
            <dd>{{ sessionStore.user?.username }}</dd>
          </div>
          <div>
            <dt>账号类型</dt>
            <dd><StatusBadge class="plain" :map="ROLES" :value="sessionStore.role" /></dd>
          </div>
          <div>
            <dt>注册日期</dt>
            <dd>{{ date(sessionStore.user?.created_at) }}</dd>
          </div>
        </dl>
        <form @submit.prevent="saveProfile">
          <label for="email">邮箱</label>
          <div class="row">
            <input id="email" v-model.trim="email" class="input input-sm" type="email" placeholder="用于登录，可留空" />
            <button
              class="btn btn-sm btn-primary"
              :disabled="savingProfile || email === (sessionStore.user?.email || '')"
            >
              保存
            </button>
          </div>
        </form>
      </div>
    </section>

    <Modal
      :open="passwordOpen"
      title="修改密码"
      :persistent="savingPassword"
      @close="!savingPassword && closePassword()"
    >
      <form id="password-form" @submit.prevent="changePassword">
        <div class="field">
          <label for="old-pass">当前密码</label>
          <input id="old-pass" v-model="pw.old" class="input" type="password" autocomplete="current-password" />
        </div>
        <div class="field">
          <label for="new-pass">新密码</label>
          <input
            id="new-pass"
            v-model="pw.next"
            class="input"
            type="password"
            autocomplete="new-password"
            placeholder="至少 8 位"
          />
        </div>
        <div class="field">
          <label for="new-pass2">确认新密码</label>
          <input id="new-pass2" v-model="pw.confirm" class="input" type="password" autocomplete="new-password" />
        </div>
        <p class="field-hint">修改后其他设备上的登录会失效</p>
      </form>
      <template #footer>
        <button class="btn" :disabled="savingPassword" @click="closePassword">取消</button>
        <button class="btn btn-primary" form="password-form" :disabled="savingPassword">修改密码</button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '@/components/base/Icon.vue'
import Modal from '@/components/base/Modal.vue'
import StatusBadge from '@/components/base/StatusBadge.vue'
import HonorCollection from '@/components/honors/HonorCollection.vue'
import { accountsApi } from '@/api/accounts'
import { ROLES } from '@/constants'
import { logout, setUser, sessionStore } from '@/stores'
import { date } from '@/utils/format'
import { toast } from '@/toast'

const router = useRouter()
const email = ref(sessionStore.user?.email || '')
const savingProfile = ref(false)
const passwordOpen = ref(false)
const savingPassword = ref(false)
const pw = reactive({ old: '', next: '', confirm: '' })

async function saveProfile() {
  savingProfile.value = true
  try {
    const data = await accountsApi.updateProfile({ email: email.value })
    setUser(data.user)
    toast.success('资料已保存')
  } catch (e) {
    toast.error(e.message)
  } finally {
    savingProfile.value = false
  }
}

function closePassword() {
  passwordOpen.value = false
  Object.assign(pw, { old: '', next: '', confirm: '' })
}

async function changePassword() {
  if (pw.next.length < 8) return toast.error('新密码至少 8 位')
  if (pw.next !== pw.confirm) return toast.error('两次输入的新密码不一致')
  savingPassword.value = true
  try {
    await accountsApi.changePassword({ old_password: pw.old, new_password: pw.next })
    closePassword()
    toast.success('密码已修改')
  } catch (e) {
    toast.error(e.message)
  } finally {
    savingPassword.value = false
  }
}

async function doLogout() {
  await logout()
  router.replace('/login')
}
</script>

<style scoped>
.account {
  container-type: inline-size;
}
.account-body,
.account-info {
  display: grid;
  gap: 16px;
}
.account-body {
  grid-template-columns: 3fr 2fr;
}
.account-info {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 0;
}
.account-info dt,
.account-body label {
  display: block;
  margin-bottom: 4px;
  font-size: 13px;
  color: var(--muted);
}
.account-info dd {
  display: flex;
  align-items: center;
  min-height: 32px;
  margin: 0;
  overflow-wrap: anywhere;
}
.account-body input {
  min-width: 0;
}
@container (max-width: 720px) {
  .account-body {
    grid-template-columns: 1fr;
  }
}
@container (max-width: 440px) {
  .account-info {
    grid-template-columns: 1fr;
    gap: 10px;
  }
  .account-info > div {
    display: grid;
    grid-template-columns: 80px 1fr;
    align-items: center;
  }
  .account-info dt {
    margin: 0;
  }
  .account-info dd {
    min-height: 0;
  }
}
</style>
