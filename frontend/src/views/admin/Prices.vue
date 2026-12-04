<template>
  <div class="stack">
    <div class="page-header">
      <div>
        <h1 class="page-title">模型定价</h1>
        <p class="page-desc">
          默认按官方价计费，可单独或勾选多个模型批量设置折扣（含缓存与长上下文分档）。售价单位：{{ currency() }} /
          百万 tokens。
        </p>
      </div>
      <div class="page-actions">
        <PriceTiers :tier="tier" />
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <SearchInput v-model="q" placeholder="搜索模型" />
        <div v-if="selected.length" class="row wrap batch-bar">
          <span class="muted">已选 {{ selected.length }} 个</span>
          <button type="button" class="btn btn-sm btn-primary" :disabled="saving" @click="openBatch">批量设折扣</button>
          <button v-if="hasSelectedDiscount" type="button" class="btn btn-sm" :disabled="saving" @click="resetBatch">
            恢复原价
          </button>
          <button type="button" class="btn btn-sm btn-ghost" @click="selected = []">取消选择</button>
        </div>
        <span v-else class="muted">{{ filtered.length }} 个模型 · CPAMP 价格库 {{ cpampCount }} 条</span>
      </div>
      <EmptyState
        v-if="!loading && !filtered.length"
        icon="tag"
        title="暂无模型"
        desc="等待同步官方价格库，或用户调用过模型后会自动出现在这里"
      />
      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th class="select-col">
                <input
                  type="checkbox"
                  :checked="allSelected"
                  :indeterminate="selected.length > 0 && !allSelected"
                  :disabled="!selectableModels.length"
                  aria-label="选择全部有官方价的模型"
                  @change="selectAll($event.target.checked)"
                />
              </th>
              <th>模型</th>
              <th>价格来源</th>
              <th class="right">售价 输入 / 输出</th>
              <th>前台显示</th>
              <th class="actions">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in filtered" :key="m.model">
              <td class="select-col">
                <input
                  v-if="m.cpamp"
                  v-model="selected"
                  type="checkbox"
                  :value="m.model"
                  :aria-label="`选择 ${m.model}`"
                />
              </td>
              <td class="nowrap">
                <div class="row" style="gap: 10px">
                  <ModelLogo :model="m.model" />
                  <div>
                    <div class="mono cell-main">{{ m.model }}</div>
                    <div class="cell-sub">
                      <template v-if="m.note">{{ m.note }} · </template>
                      {{ m.calls ? `调用 ${num(m.calls)} 次 · ${relative(m.last_seen_ms)}` : '暂无调用' }}
                    </div>
                    <div v-if="tier.note(m.price)" class="cell-sub">{{ tier.note(m.price) }}</div>
                  </div>
                </div>
              </td>
              <td class="nowrap">
                <span v-if="m.source === 'discount'" class="badge badge-accent">
                  {{ m.discount === 0 ? '免费' : discount(m.discount) }}
                </span>
                <StatusBadge v-else :map="PRICE_SOURCES" :value="m.source" />
                <div v-if="m.cpamp" class="cell-sub num" title="CPA Manager Plus 官方价（美元 / 百万 tokens）">
                  官方 {{ usd(tier.rates(m.cpamp).input) }} / {{ usd(tier.rates(m.cpamp).output) }}
                </div>
              </td>
              <td class="right num nowrap">
                <template v-if="m.price">
                  <b>{{ price(tier.rates(m.price).input) }} / {{ price(tier.rates(m.price).output) }}</b>
                  <div class="cell-sub">
                    缓存 {{ price(tier.rates(m.price).cache_read) }} / {{ price(tier.rates(m.price).cache_write) }}
                  </div>
                </template>
                <b v-else>—</b>
              </td>
              <td>
                <label class="toggle">
                  <input type="checkbox" :checked="!m.hidden" @change="setHidden(m, !$event.target.checked)" />
                  <span class="toggle-track" />
                </label>
              </td>
              <td class="actions">
                <template v-if="m.cpamp">
                  <button class="link-btn" @click="openEdit(m)">
                    {{ m.discount !== null ? '修改折扣' : '设置折扣' }}
                  </button>
                  <button v-if="m.discount !== null" class="link-btn danger" @click="resetDiscount(m)">恢复原价</button>
                </template>
                <span v-else class="faint">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <Modal :open="formOpen" :title="`设置折扣：${editingModel}`" @close="!saving && (formOpen = false)">
      <form id="price-form" @submit.prevent="save">
        <div class="field">
          <label for="p-discount">折扣</label>
          <div class="input-group">
            <input
              id="p-discount"
              v-model="form.discount"
              class="input"
              type="number"
              min="0"
              max="10"
              step="any"
              required
            />
            <span class="input-suffix">折</span>
          </div>
          <div class="field-hint">
            10 为原价不打折，85 折填 8.5，5 折填 5，0 为免费。缓存与长上下文分档同步按此折扣计算。
          </div>
        </div>
        <div class="field">
          <label for="p-note">说明 <span class="faint">（选填，前台可见）</span></label>
          <input
            id="p-note"
            v-model.trim="form.note"
            class="input"
            maxlength="100"
            placeholder="例如：限时半价 / 支持 1M 上下文"
          />
        </div>
        <div v-if="editingRow?.cpamp" class="alert alert-info">
          <Icon name="info" :size="16" />
          <div class="alert-body">
            <div>
              CPAMP 官方价（美元 / 百万 tokens）：输入 {{ usd(editingRow.cpamp.input) }}，输出
              {{ usd(editingRow.cpamp.output) }}，缓存读 {{ usd(editingRow.cpamp.cache_read) }}，缓存写
              {{ usd(editingRow.cpamp.cache_write) }}
            </div>
            <div v-if="previewFactor !== null" style="margin-top: 4px">
              折后售价：输入 {{ price(editingRow.cpamp.input * previewFactor) }}，输出
              {{ price(editingRow.cpamp.output * previewFactor) }}，缓存读
              {{ price(editingRow.cpamp.cache_read * previewFactor) }}，缓存写
              {{ price(editingRow.cpamp.cache_write * previewFactor) }}
            </div>
            <div v-if="editingRow.cpamp.tiers.length" style="margin-top: 4px">
              官方价另有长上下文分档，将按相同折扣同步计算。
            </div>
          </div>
        </div>
      </form>
      <template #footer>
        <button class="btn" :disabled="saving" @click="formOpen = false">取消</button>
        <button class="btn btn-primary" form="price-form" :disabled="saving">保存</button>
      </template>
    </Modal>

    <Modal :open="batchOpen" title="批量设置折扣" @close="!saving && (batchOpen = false)">
      <form id="batch-discount-form" @submit.prevent="saveBatch">
        <p class="muted" style="margin-bottom: 14px">
          将为已选的 <b style="color: var(--text)">{{ selected.length }}</b> 个模型统一设置官方价折扣。
        </p>
        <div class="field" style="margin-bottom: 0">
          <label for="b-discount">折扣</label>
          <div class="input-group">
            <input
              id="b-discount"
              v-model="batchDiscount"
              class="input"
              type="number"
              min="0"
              max="10"
              step="any"
              placeholder="例如 8（8 折）、5（半价）、10（原价）"
              required
            />
            <span class="input-suffix">折</span>
          </div>
          <div class="field-hint">
            10 为恢复官方原价，85 折填 8.5，5 折填 5，0 为免费；各模型原有说明保持不变。
          </div>
        </div>
      </form>
      <template #footer>
        <button class="btn" :disabled="saving" @click="batchOpen = false">取消</button>
        <button class="btn btn-primary" form="batch-discount-form" :disabled="saving">保存</button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import EmptyState from '@/components/base/EmptyState.vue'
import Icon from '@/components/base/Icon.vue'
import Modal from '@/components/base/Modal.vue'
import SearchInput from '@/components/base/SearchInput.vue'
import ModelLogo from '@/components/shared/ModelLogo.vue'
import PriceTiers, { usePriceTiers } from '@/components/shared/PriceTiers.vue'
import StatusBadge from '@/components/base/StatusBadge.vue'
import { pricingApi } from '@/api/pricing'
import { PRICE_SOURCES } from '@/constants'
import { currency, discount, num, price, relative } from '@/utils/format'
import { toast } from '@/toast'

const items = ref([])
const cpampCount = ref(0)
const loading = ref(false)
const saving = ref(false)
const q = ref('')
const tier = usePriceTiers(() => items.value.map((m) => m.price))
const selected = ref([])
const formOpen = ref(false)
const editingModel = ref('')
const form = reactive({ discount: 10, note: '' })
const batchOpen = ref(false)
const batchDiscount = ref('')

const filtered = computed(() => {
  const term = q.value.toLowerCase()
  return term ? items.value.filter((m) => m.model.toLowerCase().includes(term)) : items.value
})
const selectableModels = computed(() => filtered.value.filter((m) => m.cpamp).map((m) => m.model))
const allSelected = computed(
  () => selectableModels.value.length > 0 && selectableModels.value.every((name) => selected.value.includes(name)),
)
const hasSelectedDiscount = computed(() =>
  items.value.some((m) => selected.value.includes(m.model) && m.discount !== null),
)
const editingRow = computed(() => items.value.find((m) => m.model === editingModel.value))
const previewFactor = computed(() => toDiscountRatio(form.discount))

watch(selectableModels, (names) => {
  selected.value = selected.value.filter((name) => names.includes(name))
})

function selectAll(checked) {
  selected.value = checked ? [...selectableModels.value] : []
}

function toDiscountRatio(value) {
  if (value === '' || value === null || value === undefined) return null
  const numValue = Number(value)
  if (!Number.isFinite(numValue) || numValue < 0 || numValue > 10) return null
  return Number((numValue / 10).toFixed(6))
}

async function load() {
  loading.value = true
  try {
    const prices = await pricingApi.adminListPrices()
    items.value = prices.items
    cpampCount.value = prices.cpamp_models
  } catch (e) {
    toast.error(e.message)
  } finally {
    loading.value = false
  }
}

function openEdit(m) {
  editingModel.value = m.model
  form.discount = m.discount !== null && m.discount !== undefined ? Number((m.discount * 10).toFixed(2)) : 10
  form.note = m.note || ''
  formOpen.value = true
}

function openBatch() {
  batchDiscount.value = ''
  batchOpen.value = true
}

function usd(v) {
  if (v === null || v === undefined) return '—'
  return `$${Number(v).toLocaleString('en-US', { maximumFractionDigits: 4 })}`
}

async function save() {
  const factor = toDiscountRatio(form.discount)
  if (factor === null) return
  saving.value = true
  try {
    await pricingApi.adminUpsertPrice({
      model: editingModel.value,
      discount: factor >= 1 ? null : factor,
      note: form.note || null,
    })
    toast.success('折扣已保存，新的调用将按此价格计费')
    formOpen.value = false
    await load()
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

async function saveBatch() {
  const factor = toDiscountRatio(batchDiscount.value)
  if (factor === null || !selected.value.length) return
  const value = factor >= 1 ? null : factor
  saving.value = true
  try {
    const { updated } = await pricingApi.adminSetDiscounts({
      models: [...selected.value],
      discount: value,
    })
    toast.success(
      value === null
        ? `已将 ${updated} 个模型恢复官方原价`
        : `已将 ${updated} 个模型设为 ${value === 0 ? '免费' : discount(value)}`,
    )
    selected.value = []
    batchOpen.value = false
    await load()
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

async function resetDiscount(m) {
  try {
    await pricingApi.adminSetDiscounts({ models: [m.model], discount: null })
    toast.success('已恢复官方原价')
    await load()
  } catch (e) {
    toast.error(e.message)
  }
}

async function resetBatch() {
  if (saving.value || !selected.value.length) return
  saving.value = true
  try {
    const { updated } = await pricingApi.adminSetDiscounts({
      models: [...selected.value],
      discount: null,
    })
    toast.success(`已将 ${updated} 个模型恢复官方原价`)
    selected.value = []
    await load()
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

async function setHidden(m, hidden) {
  try {
    await pricingApi.adminSetVisibility({ model: m.model, hidden })
    m.hidden = hidden
    toast.success(hidden ? '已在前台价格页隐藏' : '已在前台价格页显示')
  } catch (e) {
    toast.error(e.message)
  }
}

onMounted(load)
</script>

<style scoped>
.select-col {
  width: 1%;
  padding-right: 0;
}
.select-col input {
  display: block;
  accent-color: var(--accent);
  cursor: pointer;
}
.batch-bar {
  gap: 8px;
}
</style>
