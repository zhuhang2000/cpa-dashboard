<template>
  <QuickSetup :steps="steps">
    <ol class="setup-steps compact">
      <li>
        <h4>添加模型</h4>
        <p>用户头像 → 设置 → 模型 <span class="nowrap">→ 添加模型</span></p>
      </li>
      <li>
        <h4>配置 API 并测试连接</h4>
        <p>
          在供应商列表底部选择<strong>「自定义」</strong>，填入上方的接入地址和密钥。从<RouterLink
            to="/pricing"
            target="_blank"
            rel="noopener"
            >「模型价格」</RouterLink
          >复制模型名称，粘贴后点击「测试连接」。
        </p>
      </li>
      <li>
        <h4>设置思考强度</h4>
        <p>在「高级配置」中勾选「思考模式」，选择默认思考强度，点击「保存」。</p>
      </li>
    </ol>
  </QuickSetup>
</template>

<script setup>
import QuickSetup from './QuickSetup.vue'

const steps = [
  {
    title: '打开设置',
    description: '点击 WorkBuddy 左下角的用户头像，选择「设置」。',
    image: 'https://image.tromino.wiki/wb-01.png',
  },
  {
    title: '添加模型',
    description: '在左侧选择「模型」，点击「自定义模型」右侧的「添加模型」。',
    image: 'https://image.tromino.wiki/wb-02.png',
  },
  {
    title: '配置 API 并测试连接',
    description: '在「供应商」列表底部选择「自定义」。填入「接口地址」「API Key」和「模型名称」，点击「测试连接」。',
    note: '图中仅为示例。',
    link: { to: '/pricing', label: '从「模型价格」复制模型名称' },
    image: 'https://image.tromino.wiki/wb-03.png',
  },
  {
    title: '设置思考强度',
    description: '在「高级配置」中勾选「思考模式」，选择「默认思考强度」，勾选模型支持的思考强度后点击「保存」。',
    image: 'https://image.tromino.wiki/wb-04.png',
  },
]
</script>

<style scoped src="./setup-steps.css"></style>
