<template>
  <Modal open :title="isSingle ? '设置标签' : '批量设置标签'" :persistent="saving" @close="close">
    <form id="tag-form" @submit.prevent="saveTags">
      <p class="muted" style="margin-bottom: 14px">
        <template v-if="isSingle">
          为用户 <b style="color: var(--text)">{{ users[0].username }}</b> 设置标签，支持添加多个标签。
        </template>
        <template v-else>
          为已选的 <b style="color: var(--text)">{{ users.length }}</b> 位用户设置标签，支持添加或移除多个标签。
        </template>
      </p>

      <div v-if="!isSingle" class="field">
        <span class="field-label">操作方式</span>
        <div class="tabs" role="tablist" aria-label="标签操作方式">
          <button type="button" class="tab" :class="{ active: mode === 'add' }" @click="setMode('add')">
            追加标签
          </button>
          <button type="button" class="tab" :class="{ active: mode === 'replace' }" @click="setMode('replace')">
            替换标签
          </button>
          <button type="button" class="tab" :class="{ active: mode === 'remove' }" @click="setMode('remove')">
            移除标签
          </button>
        </div>
        <div class="field-hint">{{ modeHint }}</div>
      </div>

      <div class="field">
        <label for="tag-name">标签</label>
        <div v-if="selectedTags.length" class="tag-chips" aria-label="已选标签">
          <span v-for="t in selectedTags" :key="t" class="tag-chip">
            <Icon name="tag" :size="12" />
            <span>{{ t }}</span>
            <button
              type="button"
              class="chip-remove"
              :aria-label="`移除标签 ${t}`"
              @click="removeTag(t)"
            >
              <Icon name="x" :size="12" />
            </button>
          </span>
        </div>
        <div class="tag-input-row">
          <SuggestInput
            id="tag-name"
            v-model="tagName"
            :options="options"
            maxlength="20"
            :aria-invalid="draftError ? 'true' : undefined"
            :aria-describedby="draftError ? 'tag-error' : 'tag-help'"
            placeholder="选择已有标签或输入新标签，回车添加"
            @select="onSelectTag"
            @enter="onDraftEnter"
            @input="draftError = ''"
          />
          <button type="button" class="btn btn-sm tag-add-btn" :disabled="!tagName.trim()" @click="addDraft">
            添加
          </button>
        </div>
        <div v-if="draftError" id="tag-error" class="field-error" role="alert">{{ draftError }}</div>
        <div v-else id="tag-help" class="field-hint">
          单个标签最多 {{ MAX_TAG_LEN }} 字，每个用户最多 {{ MAX_USER_TAGS }} 个标签。
        </div>
        <div v-if="quickTags.length" class="tag-suggestions" aria-label="已有标签快捷选择">
          <button
            v-for="t in quickTags"
            :key="t.tag"
            type="button"
            class="tag-suggestion"
            :title="`${t.users} 位用户`"
            @click="addTag(t.tag)"
          >
            <Icon name="plus" :size="12" />{{ t.tag }}
          </button>
        </div>
      </div>
    </form>
    <template #footer>
      <button type="button" class="btn" :disabled="saving" @click="close">取消</button>
      <button type="submit" class="btn btn-primary" form="tag-form" :disabled="submitDisabled">
        {{ submitLabel }}
      </button>
    </template>
  </Modal>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import Icon from '@/components/base/Icon.vue'
import Modal from '@/components/base/Modal.vue'
import SuggestInput from '@/components/base/SuggestInput.vue'
import { accountsApi } from '@/api/accounts'
import { toast } from '@/toast'

const MAX_TAG_LEN = 20
const MAX_USER_TAGS = 20

// Single-user edits replace the full tag list; batch edits default to appending.
const props = defineProps({ users: { type: Array, required: true } })
const emit = defineEmits(['close', 'saved'])

const isSingle = computed(() => props.users.length === 1)
const mode = ref(isSingle.value ? 'replace' : 'add')
const selectedTags = ref(isSingle.value ? [...(props.users[0].tags || [])] : [])
const tagName = ref('')
const draftError = ref('')
const tags = ref([])
const saving = ref(false)

function normalizeTag(raw) {
  const cleaned = raw.replace(/\s+/g, ' ').trim()
  if (!cleaned) return ''
  return tags.value.find((t) => t.tag.toLowerCase() === cleaned.toLowerCase())?.tag || cleaned
}

const selectedLower = computed(() => new Set(selectedTags.value.map((t) => t.toLowerCase())))

const options = computed(() =>
  tags.value
    .filter((t) => !selectedLower.value.has(t.tag.toLowerCase()))
    .map((t) => ({ value: t.tag, hint: `${t.users} 位用户` })),
)

const quickTags = computed(() => tags.value.filter((t) => !selectedLower.value.has(t.tag.toLowerCase())))

const effectiveTags = computed(() => {
  const draft = normalizeTag(tagName.value)
  if (!draft || selectedLower.value.has(draft.toLowerCase())) return selectedTags.value
  return [...selectedTags.value, draft]
})

const submitDisabled = computed(() => {
  if (saving.value) return true
  if ((mode.value === 'add' || mode.value === 'remove') && effectiveTags.value.length === 0) return true
  return false
})

const submitLabel = computed(() => {
  if (mode.value === 'replace' && effectiveTags.value.length === 0) return '清除全部标签'
  if (mode.value === 'add') return '确认追加'
  if (mode.value === 'remove') return '确认移除'
  return '确认设置'
})

const modeHint = computed(() => {
  if (mode.value === 'add') return '在保留用户原有标签的基础上，追加上方选中的标签。'
  if (mode.value === 'remove') return '仅移除上方选中的标签，保留用户的其他标签。'
  return effectiveTags.value.length
    ? '用上方列出的标签替换所选用户原有的全部标签。'
    : '未添加任何标签将清除所选用户的全部标签。'
})

function setMode(next) {
  mode.value = next
  draftError.value = ''
}

function addTag(raw) {
  draftError.value = ''
  const tag = normalizeTag(raw)
  if (!tag) return false
  if (tag.length > MAX_TAG_LEN) {
    draftError.value = `单个标签最多 ${MAX_TAG_LEN} 个字符`
    return false
  }
  if (selectedLower.value.has(tag.toLowerCase())) {
    tagName.value = ''
    return true
  }
  if (selectedTags.value.length >= MAX_USER_TAGS) {
    draftError.value = `单个用户最多设置 ${MAX_USER_TAGS} 个标签`
    return false
  }
  selectedTags.value.push(tag)
  tagName.value = ''
  return true
}

function addDraft() {
  if (!tagName.value.trim()) return true
  return addTag(tagName.value)
}

function onSelectTag(value) {
  addTag(value)
}

function onDraftEnter(e) {
  e.preventDefault()
  if (tagName.value.trim()) addDraft()
}

function removeTag(tag) {
  selectedTags.value = selectedTags.value.filter((t) => t !== tag)
  draftError.value = ''
}

async function saveTags() {
  if (saving.value) return
  if (tagName.value.trim() && !addDraft()) return
  if ((mode.value === 'add' || mode.value === 'remove') && !selectedTags.value.length) {
    draftError.value = '请至少添加一个标签'
    return
  }
  saving.value = true
  try {
    const body = {
      ids: props.users.map((u) => u.id),
      tags: selectedTags.value,
      mode: mode.value,
    }
    const { updated } = await accountsApi.adminTagUsers(body)
    if (mode.value === 'add') {
      toast.success(`已为 ${updated} 位用户追加 ${selectedTags.value.length} 个标签`)
    } else if (mode.value === 'remove') {
      toast.success(`已从 ${updated} 位用户移除所选标签`)
    } else {
      toast.success(selectedTags.value.length ? `已为 ${updated} 位用户设置标签` : `已清除 ${updated} 位用户的全部标签`)
    }
    emit('saved')
    emit('close')
  } catch (e) {
    toast.error(e.message)
  } finally {
    saving.value = false
  }
}

// The dialog stays open until a submitted change returns, so its result is never lost.
function close() {
  if (!saving.value) emit('close')
}

// A failed load only loses the suggestions.
onMounted(async () => {
  try {
    tags.value = (await accountsApi.adminListTags()).items
  } catch {
    tags.value = []
  }
})
</script>

<style scoped>
.tag-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 4px;
}
.tag-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  padding: 0 6px 0 9px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-text);
  font-size: 12px;
  font-weight: 500;
}
.chip-remove {
  display: inline-grid;
  place-items: center;
  width: 18px;
  height: 18px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: currentColor;
  cursor: pointer;
}
.chip-remove:hover {
  background: var(--surface);
  color: var(--danger);
}
.chip-remove:focus-visible,
.tag-suggestion:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.tag-input-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.tag-input-row :deep(.input-group) {
  flex: 1;
  min-width: 0;
}
.tag-add-btn {
  flex: none;
  height: 38px;
  padding: 0 14px;
}
.field-error {
  font-size: 12px;
  color: var(--danger);
}
.tag-suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 2px;
}
.tag-suggestion {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 24px;
  padding: 0 8px;
  border: 1px dashed var(--border-strong);
  border-radius: 999px;
  background: var(--surface-2);
  color: var(--text-2);
  font: inherit;
  font-size: 12px;
  cursor: pointer;
}
.tag-suggestion:hover {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--accent-text);
}
</style>
