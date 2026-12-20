<template>
  <SetupPanel v-model="selectedId" :keys="keys">
    <template #action="{ selected }">
      <CopyButton :key="selected.id" :text="() => reveal(selected)" primary label="复制密钥" />
    </template>
    <template #default>
      <div class="row wrap">
        <span class="field-label">接入地址</span>
        <code>{{ siteStore.apiBase }}</code>
        <CopyButton :text="siteStore.apiBase" label="复制地址" />
      </div>
      <section class="quick-start" aria-labelledby="deepseek-quick-title">
        <div class="row-between">
          <h3 id="deepseek-quick-title">快速接入</h3>
          <TutorialSteps :steps="steps" />
        </div>
        <ol class="setup-steps">
          <li>
            <h4>添加提供商</h4>
            <p>用户头像 → 设置 → 模型 <span class="nowrap">→ 添加模型提供商</span></p>
          </li>
          <li>
            <h4>填写 API 配置</h4>
            <p>选择「自定义模型 API」，将协议设为 <strong>OpenAI Responses</strong>，填入上方的接入地址和密钥。</p>
          </li>
          <li>
            <h4>获取模型并创建</h4>
            <p>点击「获取可用模型」，设置推理等级后，点击「创建提供商」。</p>
          </li>
        </ol>
      </section>
    </template>
  </SetupPanel>
</template>

<script setup>
import CopyButton from '@/components/base/CopyButton.vue'
import { siteStore } from '@/stores'
import SetupPanel from './SetupPanel.vue'
import TutorialSteps from './TutorialSteps.vue'

defineProps({
  keys: { type: Array, required: true },
  reveal: { type: Function, required: true },
})
const selectedId = defineModel({ type: Number, default: null })
const steps = [
  {
    title: '打开设置',
    description: '点击左下角的用户头像，选择「设置」。',
    image: 'https://image.tromino.wiki/dsh-01.png',
  },
  {
    title: '添加模型提供商',
    description: '在「模型」中点击「添加模型提供商」。',
    image: 'https://image.tromino.wiki/dsh-02.png',
  },
  {
    title: '配置 API',
    description:
      '选择「自定义模型 API」，填写 Provider ID 和显示名称。协议选择「OpenAI Responses」，粘贴接入地址和密钥。',
    image: 'https://image.tromino.wiki/dsh-03.png',
    note: '图中地址仅为示例，请使用本页的接入地址。',
  },
  {
    title: '获取可用模型',
    description: '点击「获取可用模型」，在列表中展开模型配置「推理等级」。',
    image: 'https://image.tromino.wiki/dsh-04.png',
  },
  {
    title: '设置推理等级',
    description: '开启「推理等级」，添加 low、medium、high、xhigh 四个档位。设置完成后，点击「创建提供商」。',
    image: 'https://image.tromino.wiki/dsh-05.png',
  },
]
</script>

<style scoped src="./setup-steps.css"></style>
<style scoped>
.quick-start {
  border-top: 1px solid var(--border);
  padding-top: 14px;
}
.quick-start h3 {
  font-size: 16px;
}
.setup-steps {
  border-bottom: 0;
}
.setup-steps li {
  border-top: 0;
  padding-block: 14px 0;
}
.setup-steps h4 {
  margin-bottom: 3px;
  font-size: 14px;
  line-height: 24px;
  color: var(--text);
}
</style>
