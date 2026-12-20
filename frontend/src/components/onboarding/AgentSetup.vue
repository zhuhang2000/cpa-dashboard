<template>
  <section id="codex" class="card card-body agent-setup" aria-labelledby="agent-title">
    <div class="row-between">
      <h2 id="agent-title">Agent 接入</h2>
      <a
        v-if="active === 'codex'"
        class="row docs"
        href="https://help.tromino.wiki/guidance/codex"
        target="_blank"
        rel="noopener"
      >
        Codex 文档<Icon name="external" :size="14" />
      </a>
    </div>
    <div class="agent-tabs" role="tablist" aria-labelledby="agent-title">
      <button
        v-for="(agent, index) in agents"
        :id="`tab-${agent.id}`"
        :key="agent.id"
        type="button"
        role="tab"
        :aria-selected="active === agent.id"
        :aria-controls="`panel-${agent.id}`"
        :tabindex="active === agent.id ? 0 : -1"
        @click="active = agent.id"
        @keydown.left.prevent="focusTab(index - 1)"
        @keydown.right.prevent="focusTab(index + 1)"
        @keydown.home.prevent="focusTab(0)"
        @keydown.end.prevent="focusTab(agents.length - 1)"
      >
        <img v-if="agent.logo" :src="agent.logo" :class="agent.id" alt="" />
        <ModelLogo v-else model="codex" />
        {{ agent.name }}
      </button>
    </div>
    <div
      v-for="agent in agents"
      v-show="active === agent.id"
      :id="`panel-${agent.id}`"
      :key="agent.id"
      role="tabpanel"
      :aria-labelledby="`tab-${agent.id}`"
    >
      <slot v-if="active === agent.id" :name="agent.id" />
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import deepseekLogo from '@/assets/deepseek.svg'
import workbuddyLogo from '@/assets/workbuddy.svg'
import Icon from '@/components/base/Icon.vue'
import ModelLogo from '@/components/shared/ModelLogo.vue'

const agents = [
  { id: 'codex', name: 'Codex' },
  { id: 'deepseek', name: 'DeepSeek Harness', logo: deepseekLogo },
  { id: 'workbuddy', name: 'WorkBuddy', logo: workbuddyLogo },
]
const active = ref('codex')

function focusTab(index) {
  active.value = agents[(index + agents.length) % agents.length].id
  document.getElementById(`tab-${active.value}`)?.focus()
}
</script>

<style scoped>
.agent-setup {
  scroll-margin-top: calc(var(--topbar-h) + 16px);
}
#agent-title {
  font-size: 18px;
}
.agent-setup [role='tabpanel']:empty {
  min-height: 80px;
}
.docs {
  gap: 5px;
  font-weight: 600;
}
.agent-tabs {
  display: flex;
  gap: 36px;
  overflow-x: auto;
  margin-top: 6px;
  border-bottom: 1px solid var(--border);
}
.agent-tabs button {
  display: flex;
  align-items: center;
  gap: 9px;
  flex: none;
  padding: 14px 4px;
  border: 0;
  border-bottom: 3px solid transparent;
  background: transparent;
  color: var(--text-2);
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  outline-offset: -3px;
}
.agent-tabs button:hover,
.agent-tabs button[aria-selected='true'] {
  color: var(--accent-text);
}
.agent-tabs button[aria-selected='true'] {
  border-color: var(--accent);
  font-weight: 600;
}
.agent-tabs .model-logo {
  background: none;
  border: 0;
  color: var(--text);
}
.agent-tabs img,
.agent-tabs .model-logo,
.agent-tabs :deep(svg) {
  width: 24px;
  height: 24px;
}
.agent-tabs .deepseek {
  transform: scale(1.2);
}
@media (max-width: 860px) {
  .agent-setup {
    padding-right: 26px;
  }
  .agent-tabs {
    gap: 18px;
  }
  .agent-tabs button {
    padding-inline: 0;
    font-size: 14px;
    gap: 6px;
  }
}
@media (max-width: 500px) {
  .agent-tabs {
    justify-content: space-between;
    gap: 4px;
  }
  .agent-tabs button {
    flex-direction: column;
    font-size: 13px;
    padding-block: 10px;
  }
}
</style>
