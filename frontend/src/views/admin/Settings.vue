<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">系统设置</h1>
        <p class="page-desc">
          修改后立即生效，覆盖 config.json 中的同名配置。连接类配置（CPA 地址、管理密钥）请在 config.json 中修改。
        </p>
      </div>
    </div>

    <div v-if="!form" class="card card-body stack" style="gap: 12px; max-width: 640px">
      <div v-for="i in 3" :key="i" class="skeleton" style="height: 38px" />
    </div>
    <form v-else class="card" style="max-width: 640px" @submit.prevent="save">
      <div class="card-header"><div class="card-title">站点</div></div>
      <div class="card-body">
        <div class="field">
          <label for="s-name">站点名称</label>
          <input id="s-name" v-model.trim="form.site_name" class="input" maxlength="40" />
        </div>
        <div class="field">
          <label for="s-base">API Base URL</label>
          <input
            id="s-base"
            v-model.trim="form.public_api_base"
            class="input mono"
            maxlength="200"
            placeholder="https://api.example.com"
          />
          <div class="field-hint">用户调用接口的地址（即 CLIProxyAPI 对外地址），用于「API 密钥」页的 Codex 配置</div>
        </div>
        <div class="field">
          <label for="s-shop">兑换码购买链接</label>
          <input
            id="s-shop"
            v-model.trim="form.redeem_shop_url"
            class="input mono"
            type="url"
            maxlength="300"
            placeholder="https://wzyp.cn/shop/TYQVB48P"
          />
          <div class="field-hint">显示在「充值中心」小提示中，留空则仅展示联系管理员</div>
        </div>
        <div class="field" style="margin-bottom: 0">
          <label class="toggle">
            <input v-model="form.allow_register" type="checkbox" />
            <span class="toggle-track" />
            开放注册
          </label>
        </div>
      </div>
      <div class="card-footer" style="justify-content: flex-end">
        <button class="btn btn-primary" :disabled="saving">{{ saving ? '保存中…' : '保存设置' }}</button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { settingsApi } from '@/api/settings'
import { refreshStatus } from '@/stores'
import { toast } from '@/toast'

const form = ref(null)
const saving = ref(false)

function fill(settings) {
  form.value = settings
}

async function save() {
  saving.value = true
  try {
    const data = await settingsApi.adminPutSettings(form.value)
    fill(data.settings)
    await refreshStatus()
    toast.success('设置已保存')
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    fill((await settingsApi.adminGetSettings()).settings)
  } catch (e) {
    toast.error(e.message)
  }
})
</script>
