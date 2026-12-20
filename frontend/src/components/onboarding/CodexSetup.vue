<template>
  <SetupPanel v-model="selectedId" :keys="keys">
    <template #action="{ selected }">
      <CopyButton :key="selected.id" :text="() => copyConfig(selected)" primary label="复制 config.toml" />
    </template>
    <template #default="{ selected }">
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
      <details class="preview">
        <summary>
          <span>预览配置（密钥已隐藏）</span>
          <span class="muted">配置含完整密钥，请勿分享。</span>
        </summary>
        <pre>{{ config(selected.masked) }}</pre>
      </details>
      <details class="tools">
        <summary class="row-between wrap">
          <span class="row"><Icon name="arrow-right-left" />需要在 API 和 ChatGPT 订阅账号间切换？</span>
          <span class="row">使用 Cockpit Tools<Icon name="chevron-down" :size="16" /></span>
        </summary>
        <div class="row-between wrap tools-content">
          <div class="row wrap">
            <span class="field-label">API 密钥</span>
            <code>{{ selected.masked }}</code>
            <CopyButton :key="selected.id" :text="() => reveal(selected)" label="复制密钥" />
          </div>
          <div class="row wrap">
            <span class="field-label">接入地址</span>
            <code>{{ siteStore.apiBase }}</code>
            <CopyButton :text="siteStore.apiBase" label="复制地址" />
          </div>
          <a
            class="row"
            href="https://apiguide.tomtromino.workers.dev/guidance/api-guide#tool-intro"
            target="_blank"
            rel="noopener"
          >
            Cockpit Tools 教程<Icon name="external" :size="14" />
          </a>
        </div>
      </details>
    </template>
  </SetupPanel>
</template>

<script setup>
import CopyButton from '@/components/base/CopyButton.vue'
import Icon from '@/components/base/Icon.vue'
import SetupPanel from './SetupPanel.vue'
import { siteStore } from '@/stores'

const props = defineProps({
  keys: { type: Array, required: true },
  reveal: { type: Function, required: true },
})
const selectedId = defineModel({ type: Number, default: null })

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

async function copyConfig(selected) {
  const key = await props.reveal(selected)
  return key ? config(key) : ''
}
</script>

<style scoped src="./setup-steps.css"></style>
<style scoped>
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
.preview .muted {
  display: inline-block;
  margin-left: 20px;
}
.tools summary {
  padding: 12px 16px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  font-weight: 600;
}
.tools summary::-webkit-details-marker {
  display: none;
}
.tools summary span:first-child {
  color: var(--text);
}
.tools summary svg {
  flex: none;
  color: var(--accent-text);
}
.tools[open] summary span:last-child svg {
  transform: rotate(180deg);
}
.tools-content {
  padding: 14px 4px 0;
}
@media (max-width: 540px) {
  .preview .muted {
    display: block;
    margin: 4px 0 0 14px;
  }
  .tools summary {
    padding: 12px;
    gap: 8px;
    text-wrap: balance;
  }
  .tools summary span:last-child {
    margin-left: 26px;
  }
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
