<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">节点分流</h1>
        <p class="page-desc">实时查看各 CPA 节点在线状态、活跃用户与密钥/用量同步详情（分流由动态白名单自动维护）。</p>
      </div>
      <div class="page-actions">
        <button class="btn" :disabled="syncing" @click="sync">
          <Icon :name="syncing ? 'loader' : 'refresh'" :size="16" />立即同步
        </button>
      </div>
    </div>

    <template v-if="data">
      <div v-if="!data.nginx.configured" class="alert alert-warning">
        <Icon name="alert" :size="16" />
        <div class="alert-body">
          未配置节点监控接口：看不到实时流量与在线状态。在 <code>backend/core/.env</code> 中填写
          <code>ROUTER_CONTROL_URL</code> 和 <code>ROUTER_CONTROL_TOKEN</code> 后重启 Portal。
        </div>
      </div>
      <div v-else-if="data.nginx.error" class="alert alert-danger">
        <Icon name="alert" :size="16" />
        <div class="alert-body">
          <b>无法读取 nginx 节点状态：</b>{{ data.nginx.error }}
        </div>
      </div>

      <template v-for="node in data.nodes" :key="node.id">
        <div v-if="node.cpamp.ok === false" class="alert alert-danger">
          <Icon name="alert" :size="16" />
          <div class="alert-body">
            <b>{{ node.id }} 用量同步失败：</b>{{ node.cpamp.error }}（数据库：<code>{{ node.usage_db }}</code
            >）
          </div>
        </div>
        <div v-if="!node.cpa_configured" class="alert alert-warning">
          <Icon name="alert" :size="16" />
          <div class="alert-body">
            {{ node.id }} 未配置 CPA 管理密钥：用户创建的密钥不会写入该节点，余额不足时也无法自动停用。请在
            <code>backend/core/.env</code> 中填写。
          </div>
        </div>
        <div v-else-if="node.cpa.ok === false" class="alert alert-danger">
          <Icon name="alert" :size="16" />
          <div class="alert-body">
            <b>{{ node.id }} 密钥同步失败：</b>{{ node.cpa.error }}
          </div>
        </div>
      </template>
    </template>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">节点实时状态</div>
          <div class="card-sub">实时数据每 {{ POLL_SECONDS }} 秒刷新</div>
        </div>
        <span v-if="data" class="badge" :class="statusBadge.tone">{{ statusBadge.label }}</span>
      </div>
      <div v-if="!data" class="card-body stack" style="gap: 12px">
        <div v-for="i in 3" :key="i" class="skeleton" style="height: 38px" />
      </div>
      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>节点</th>
              <th>当前活跃用户</th>
              <th class="right">活跃密钥</th>
              <th class="right">处理中</th>
              <th class="right">今日请求</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="node in data.nodes" :key="node.id">
              <td>
                <div class="cell-main">{{ node.id }}</div>
                <div class="cell-sub">
                  <span v-if="live(node.id)?.down" class="text-danger">故障中，已切备用节点</span>
                  <span v-else-if="live(node.id)">在线</span>
                  <span v-else>—</span>
                </div>
              </td>
              <td class="bound-users">
                {{ live(node.id) ? live(node.id).usernames.join('、') || '暂无' : '—' }}
              </td>
              <td class="right num">{{ stat(node.id, 'users') }}</td>
              <td class="right num">{{ stat(node.id, 'inflight') }}</td>
              <td class="right num">{{ stat(node.id, 'today') }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header"><div class="card-title">同步状态</div></div>
      <div v-if="!data" class="card-body">
        <div class="skeleton" style="height: 160px" />
      </div>
      <div v-else class="card-body grid grid-2" style="align-items: start">
        <div v-for="node in data.nodes" :key="node.id" class="sync-block">
          <div class="row-between">
            <b><Icon name="box" :size="15" /> {{ node.id }}</b>
            <span class="row">
              <span class="badge" :class="badge(node.cpamp.ok)">用量 {{ label(node.cpamp.ok) }}</span>
              <span class="badge" :class="node.cpa_configured ? badge(node.cpa.ok) : ''">
                密钥 {{ node.cpa_configured ? label(node.cpa.ok) : '未配置' }}
              </span>
            </span>
          </div>
          <dl class="kv">
            <dt>CPA 地址</dt>
            <dd class="mono" style="font-size: 12px">{{ node.cpa_base_url || '—' }}</dd>
            <dt>用量库</dt>
            <dd class="mono" style="font-size: 12px">{{ node.usage_db }}</dd>
            <dt>最新事件</dt>
            <dd>{{ dateTime(node.cpamp.last_event_at, { seconds: true }) }}</dd>
            <dt>已计费请求</dt>
            <dd class="num">{{ num(node.cpamp.billed_events) }}（本次运行）</dd>
            <dt>读取游标</dt>
            <dd class="num">{{ node.cpamp.cursor ?? '—' }}</dd>
            <dt>上次密钥同步</dt>
            <dd>{{ dateTime(node.cpa.last_sync_at, { seconds: true }) }}</dd>
            <dt>可用密钥</dt>
            <dd class="num">{{ num(node.cpa.active_keys) }}</dd>
            <dt>密钥增 / 删</dt>
            <dd class="num">+{{ node.cpa.added }} / -{{ node.cpa.removed }}（本次运行）</dd>
          </dl>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import Icon from '@/components/base/Icon.vue'
import { routingApi } from '@/api/routing'
import { settingsApi } from '@/api/settings'
import { dateTime, num } from '@/utils/format'
import { toast } from '@/toast'

const POLL_SECONDS = 5

const data = ref(null)
const syncing = ref(false)
let timer = null

const statusBadge = computed(() => {
  const nginx = data.value.nginx
  if (!nginx.configured) return { label: '未接入 nginx', tone: '' }
  if (nginx.error) return { label: '无法连接 nginx', tone: 'badge-danger' }
  return { label: '实时监控中', tone: 'badge-success' }
})

function live(id) {
  return data.value?.nginx.nodes[id]
}
function stat(id, key) {
  const item = live(id)
  return item ? num(item[key]) : '—'
}

function badge(ok) {
  return ok === true ? 'badge-success' : ok === false ? 'badge-danger' : ''
}
function label(ok) {
  return ok === true ? '正常' : ok === false ? '异常' : '等待中'
}

async function load({ quiet = false } = {}) {
  try {
    data.value = await routingApi.adminGetRouting()
  } catch (e) {
    if (!quiet) toast.error(e.message)
  }
}

async function sync() {
  syncing.value = true
  try {
    await settingsApi.adminRunSync()
    await load()
    toast.success('同步完成')
  } catch (e) {
    toast.error(e.message)
  } finally {
    syncing.value = false
  }
}

onMounted(() => {
  load()
  timer = setInterval(() => {
    if (document.visibilityState === 'visible') load({ quiet: true })
  }, POLL_SECONDS * 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.bound-users {
  max-width: 24em;
  white-space: normal;
  overflow-wrap: anywhere;
}
.sync-block {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.sync-block b {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
</style>
