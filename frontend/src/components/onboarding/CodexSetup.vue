<template>
  <SetupPanel v-model="selectedId" :keys="keys" :reveal="reveal">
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
          <p>
            在同一目录下新建 <code>config.toml</code>，点击下方按钮复制配置，粘贴到文件中，保存后<strong
              >重启 Codex</strong
            >。
          </p>
          <div class="row wrap config-actions">
            <CopyButton :key="selected.id" :text="() => copyConfig(selected)" primary label="复制 config.toml" />
            <span class="muted">配置含完整密钥，请勿分享。</span>
          </div>
        </li>
      </ol>
      <div class="row-between tools">
        <span class="row"><Icon name="arrow-right-left" />需要在 API 和 ChatGPT 订阅账号间切换？</span>
        <a
          class="row nowrap"
          href="https://apiguide.tomtromino.workers.dev/guidance/api-guide#tool-intro"
          target="_blank"
          rel="noopener"
        >
          Cockpit Tools 教程<Icon name="external" :size="14" />
        </a>
      </div>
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
.config-actions {
  margin-top: 12px;
}
.config-actions .muted {
  font-size: 13px;
}
.tools {
  padding: 12px 16px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  font-weight: 600;
}
.tools svg {
  flex: none;
  color: var(--accent-text);
}
@media (max-width: 540px) {
  .config-actions .btn {
    padding-inline: 8px;
    font-size: 13px;
  }
  .tools {
    padding: 12px;
    gap: 8px;
    font-size: 13px;
    text-wrap: balance;
  }
}
@media (max-width: 360px) {
  .config-actions .muted {
    font-size: 12px;
  }
  .tools {
    padding-inline: 8px;
    font-size: 12px;
  }
  .tools span svg {
    display: none;
  }
  .tools a {
    gap: 4px;
  }
}
</style>
