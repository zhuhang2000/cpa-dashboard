<template>
  <Modal open title="设置标签" :persistent="saving" @close="close">
    <form id="tag-form" @submit.prevent="saveTags">
      <p class="muted" style="margin-bottom: 14px">
        <template v-if="isSingle">
          为用户 <b style="color: var(--text)">{{ users[0].username }}</b> 设置标签，支持添加或移除多个标签。
        </template>
        <template v-else>
          为已选的 <b style="color: var(--text)">{{ users.length }}</b> 位用户设置标签，支持添加或点击 × 移除标签。
        </template>
      </p>

      <div class="field">
        <label for="tag-name">标签</label>
        <div v-if="fullTags.length || partialTags.length" class="tag-chips" aria-label="当前标签">
          <span v-for="t in fullTags" :key="`full-${t}`" class="tag-chip">
            <Icon name="tag" :size="12" />
            <span>{{ t }}</span>
            <button
              type="button"
              class="chip-remove"
              :aria-label="`移除标签 ${t}`"
              @click="removeChip(t)"
            >
              <Icon name="x" :size="12" />
            </button>
          </span>
          <span v-for="item in partialTags" :key="`partial-${item.tag}`" class="tag-chip partial">
            <button
              type="button"
              class="chip-promote"
              :title="`当前 ${item.count}/${users.length} 位用户拥有，点击为全部所选用户添加`"
              :aria-label="`为全部所选用户添加标签 ${item.tag}（当前 ${item.count}/${users.length}）`"
              @click="addTag(item.tag)"
            >
              <Icon name="tag" :size="12" />
              <span>{{ item.tag }}</span>
              <span class="chip-count num">{{ item.count }}/{{ users.length }}</span>
            </button>
            <button
              type="button"
              class="chip-remove"
              :aria-label="`从全部所选用户移除标签 ${item.tag}`"
              @click="removeChip(item.tag)"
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
            placeholder="选择已有标签或输入新标签，回车添加"
            @select="addTag"
            @enter="onDraftEnter"
          />
          <button type="button" class="btn btn-sm tag-add-btn" :disabled="!tagName.trim()" @click="addTag(tagName)">
            添加
          </button>
        </div>
        <div class="field-hint">单个标签最多 20 字，每个用户最多 20 个标签。</div>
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
        确认保存
      </button>
    </template>
  </Modal>
</template>

<script setup>
import { computed, ref } from 'vue'
import Icon from '@/components/base/Icon.vue'
import Modal from '@/components/base/Modal.vue'
import SuggestInput from '@/components/base/SuggestInput.vue'
import { accountsApi } from '@/api/accounts'
import { toast } from '@/toast'

// Shared single/batch tag editor: fullTags are held by every selected user; partialTags (batch only)
// can be promoted to all selected users by clicking the label, or removed from all via ×.
const props = defineProps({
  users: { type: Array, required: true },
  tags: { type: Array, default: () => [] },
})
const emit = defineEmits(['close', 'saved'])

const isSingle = props.users.length === 1
const initial = []
const initialByKey = new Map()
for (const user of props.users) {
  for (const tag of user.tags || []) {
    const key = tag.toLowerCase()
    const entry = initialByKey.get(key)
    if (entry) entry.count += 1
    else {
      const next = { key, tag, count: 1 }
      initialByKey.set(key, next)
      initial.push(next)
    }
  }
}

// Diff against the initial state: tags to add to all selected users, and tags to remove from all.
const added = ref([])
const removed = ref([])
const tagName = ref('')
const saving = ref(false)

function normalizeTag(raw) {
  const cleaned = raw.replace(/\s+/g, ' ').trim()
  if (!cleaned) return ''
  const lower = cleaned.toLowerCase()
  return (
    props.tags.find((t) => t.tag.toLowerCase() === lower)?.tag ||
    initialByKey.get(lower)?.tag ||
    cleaned
  )
}

const addedKeys = computed(() => new Set(added.value.map((t) => t.toLowerCase())))
const removedKeys = computed(() => new Set(removed.value.map((t) => t.toLowerCase())))

const fullTags = computed(() => [
  ...initial
    .filter((item) => item.count === props.users.length && !removedKeys.value.has(item.key))
    .map((item) => item.tag),
  ...added.value,
])
const partialTags = computed(() =>
  initial.filter(
    (item) =>
      item.count < props.users.length &&
      !addedKeys.value.has(item.key) &&
      !removedKeys.value.has(item.key),
  ),
)

const fullKeys = computed(() => new Set(fullTags.value.map((t) => t.toLowerCase())))
const partialKeys = computed(() => new Set(partialTags.value.map((item) => item.key)))

const options = computed(() =>
  props.tags
    .filter((t) => !fullKeys.value.has(t.tag.toLowerCase()))
    .map((t) => ({ value: t.tag, hint: `${t.users} 位用户` })),
)

const quickTags = computed(() =>
  props.tags.filter((t) => {
    const key = t.tag.toLowerCase()
    return !fullKeys.value.has(key) && !partialKeys.value.has(key)
  }),
)

const hasDraft = computed(() => {
  const draft = normalizeTag(tagName.value)
  return Boolean(draft && !fullKeys.value.has(draft.toLowerCase()))
})
const submitDisabled = computed(
  () => saving.value || (!added.value.length && !removed.value.length && !hasDraft.value),
)

function addTag(raw) {
  const tag = normalizeTag(raw)
  if (!tag) return
  const key = tag.toLowerCase()
  if (!fullKeys.value.has(key)) {
    if (initialByKey.get(key)?.count !== props.users.length) {
      added.value = [...added.value, tag]
    }
    removed.value = removed.value.filter((t) => t.toLowerCase() !== key)
  }
  tagName.value = ''
}

function onDraftEnter(e) {
  e.preventDefault()
  if (tagName.value.trim()) addTag(tagName.value)
}

function removeChip(tag) {
  const key = tag.toLowerCase()
  added.value = added.value.filter((t) => t.toLowerCase() !== key)
  if (initialByKey.has(key) && !removedKeys.value.has(key)) {
    removed.value = [...removed.value, tag]
  }
}

async function saveTags() {
  if (saving.value) return
  if (tagName.value.trim()) addTag(tagName.value)
  if (!added.value.length && !removed.value.length) {
    emit('close')
    return
  }
  saving.value = true
  try {
    const { updated } = await accountsApi.adminTagUsers({
      ids: props.users.map((u) => u.id),
      add: added.value,
      remove: removed.value,
    })
    toast.success(`已更新 ${updated} 位用户的标签`)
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
.tag-chip.partial {
  padding-left: 2px;
  border: 1px dashed var(--border-strong);
  background: var(--surface-2);
  color: var(--text-2);
}
.chip-promote {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 22px;
  padding: 0 4px 0 7px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.chip-promote:hover {
  color: var(--accent-text);
}
.chip-count {
  font-size: 11px;
  color: var(--muted);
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
.chip-promote:focus-visible,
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
