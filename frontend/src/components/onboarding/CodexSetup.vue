<template>
  <section id="codex" class="card" aria-labelledby="codex-title">
    <div class="card-header">
      <div class="row">
        <h2 id="codex-title" class="card-title">Codex 配置</h2>
        <a href="https://help.tromino.wiki/guidance/codex" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">
          Codex 介绍<Icon name="external" :size="14" />
        </a>
      </div>
      <div class="tabs">
        <button class="tab" :class="{ active: !tools }" :aria-pressed="!tools" @click="tools = false">快速配置</button>
        <button class="tab" :class="{ active: tools }" :aria-pressed="tools" @click="tools = true">工具配置</button>
      </div>
    </div>

    <div class="card-body stack">
      <p v-if="!siteStore.apiBase" class="muted">接入地址尚未配置，请联系管理员。</p>
      <p v-else-if="!selected" class="muted">暂无可配置的密钥，请先启用、编辑或创建密钥。</p>
      <template v-else>
        <div v-if="tools" class="tool-intro row-between wrap">
          <h3 class="card-title">用 <strong>Cockpit Tools</strong> 在 API 和 ChatGPT 订阅账号间切换</h3>
          <a
            href="https://apiguide.tomtromino.workers.dev/guidance/api-guide#tool-intro"
            target="_blank"
            rel="noopener"
            class="btn btn-primary btn-sm"
          >
            Cockpit Tools教程<Icon name="external" :size="14" />
          </a>
        </div>
        <div class="row wrap">
          <label for="codex-key" class="field-label">API 密钥</label>
          <SelectMenu id="codex-key" v-model="selectedId" :options="keyOptions" label="API 密钥" />
          <CopyButton v-if="!tools" :key="selected.id" :text="copyConfig" primary label="复制 config.toml" />
          <CopyButton v-else :key="'tool-' + selected.id" :text="() => reveal(selected)" label="复制密钥" />
        </div>
        <template v-if="!tools">
          <ol class="setup-steps">
            <li>
              <h3>找到配置文件</h3>
              <dl class="config-paths">
                <dt>macOS</dt>
                <dd><code>~/.codex/config.toml</code></dd>
                <dt>Windows</dt>
                <dd>
                  <code>%USERPROFILE%\.codex\<wbr />config.toml</code>
                </dd>
              </dl>
            </li>
            <li>
              <h3>备份原配置</h3>
              <p>将原有的 <code>config.toml</code> 重命名为 <code>config.toml.bak</code>。没有原文件可跳过此步。</p>
            </li>
            <li>
              <h3>新建配置文件</h3>
              <p>在同一目录下新建 <code>config.toml</code>，粘贴上方复制的内容，保存后<strong>重启 Codex</strong>。</p>
            </li>
          </ol>
          <details>
            <summary>预览配置（密钥已隐藏）</summary>
            <pre>{{ config(selected.masked) }}</pre>
          </details>
          <p class="muted">复制的内容含完整密钥，请勿分享或提交到公开仓库。</p>
        </template>
        <div v-else class="row wrap">
          <span class="field-label">接入地址</span>
          <code>{{ siteStore.apiBase }}</code>
          <CopyButton :text="siteStore.apiBase" label="复制地址" />
        </div>
      </template>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import CopyButton from '@/components/base/CopyButton.vue'
import Icon from '@/components/base/Icon.vue'
import SelectMenu from '@/components/base/SelectMenu.vue'
import { KeyState, KeyStatus } from '@/constants'
import { siteStore } from '@/stores'

const props = defineProps({
  keys: { type: Array, required: true },
  reveal: { type: Function, required: true },
})
const selectedId = defineModel({ type: Number, default: null })
const tools = ref(false)
// 余额不足时仍可提前配置，充值后恢复调用。
const available = computed(() =>
  props.keys.filter((k) => k.state === KeyStatus.ACTIVE || k.state === KeyState.SUSPENDED),
)
const keyOptions = computed(() => available.value.map((k) => ({ value: k.id, label: `${k.name} · ${k.masked}` })))
const selected = computed(() => available.value.find((k) => k.id === selectedId.value))
watch(
  available,
  (keys) => {
    if (!selected.value) selectedId.value = keys[0]?.id ?? null
  },
  { immediate: true },
)

function config(key) {
  return `model_provider = "Tromino"
model = "gpt-6.3-astra"
web_search = "live"

model_reasoning_effort = "medium"

[model_providers.Tromino]
name = "Tromino"
base_url = ${JSON.stringify(siteStore.apiBase)}
wire_api = "responses"
requires_openai_auth = false
experimental_bearer_token = ${JSON.stringify(key)}
http_headers = { "x-openai-actor-authorization" = "local-image-extension" }
`
}

async function copyConfig() {
  const key = await props.reveal(selected.value)
  return key ? config(key) : ''
}
</script>

<style scoped>
#codex {
  scroll-margin-top: calc(var(--topbar-h) + 16px);
}
@media (max-width: 860px) {
  .card-header,
  .card-body {
    padding-right: 26px;
  }
}
.card-body {
  gap: 14px;
  font-size: 13px;
  overflow-wrap: anywhere;
}
.card-body :deep(#codex-key) {
  width: min(100%, 320px);
}
.tool-intro {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}
.tool-intro strong {
  color: var(--accent-text);
  white-space: nowrap;
}
.setup-steps {
  margin: 0;
  padding: 0;
  list-style: none;
  border-bottom: 1px solid var(--border);
}
.setup-steps li {
  position: relative;
  padding: 16px 0 16px 36px;
  border-top: 1px solid var(--border);
  color: var(--text-2);
  line-height: 1.8;
}
.setup-steps li::before {
  content: counter(list-item);
  position: absolute;
  left: 0;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: var(--accent-text);
  font-weight: 600;
}
.setup-steps h3 {
  margin-bottom: 8px;
  color: var(--text);
  font-size: 14px;
  line-height: 24px;
}
.setup-steps code {
  padding: 2px 6px;
  background: var(--surface-2);
  border-radius: 4px;
  color: var(--text);
}
.setup-steps p code,
.setup-steps strong {
  white-space: nowrap;
  color: var(--accent-text);
  font-weight: 600;
}
.config-paths {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 6px 16px;
  margin: 0;
}
.config-paths dd {
  margin: 0;
}
@media (max-width: 480px) {
  .config-paths {
    grid-template-columns: 1fr;
    gap: 2px;
  }
  .config-paths dd + dt {
    margin-top: 6px;
  }
}
summary {
  cursor: pointer;
  color: var(--accent-text);
}
pre {
  margin: 8px 0 0;
  padding: 12px;
  border-radius: var(--radius-sm);
  background: var(--surface-2);
  font: 12px/1.6 var(--mono);
  white-space: pre-wrap;
}
</style>
