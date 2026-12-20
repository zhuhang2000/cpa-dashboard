<template>
  <button type="button" class="btn btn-sm btn-ghost tutorial-link" aria-haspopup="dialog" @click="show(0)">
    <Icon name="image" :size="15" />查看图文教程
  </button>

  <Modal :open="open" :title="step.title" xwide @close="open = false">
    <p class="caption" aria-live="polite">{{ step.description }}</p>
    <p v-if="step.note || step.link" class="note">
      {{ step.note }}
      <RouterLink v-if="step.link" :to="step.link.to" target="_blank" rel="noopener">{{ step.link.label }}</RouterLink>
    </p>
    <div :key="index" class="viewer">
      <div v-if="failed" class="feedback" role="alert">
        示意图加载失败
        <button type="button" class="btn btn-sm" @click="show(index)">重试</button>
      </div>
      <template v-else>
        <div v-if="loading" class="feedback muted" role="status">加载中…</div>
        <button
          type="button"
          class="picture"
          :class="{ zoomed }"
          :aria-label="zoomed ? '缩小示意图' : '放大示意图'"
          :disabled="loading"
          @click="zoomed = !zoomed"
        >
          <img
            :src="step.image"
            :alt="step.title"
            referrerpolicy="no-referrer"
            @load="loading = false"
            @error="failed = true"
          />
        </button>
      </template>
    </div>
    <template #footer>
      <div class="row-between navigation">
        <button class="btn btn-sm" :disabled="index === 0" @click="show(index - 1)">
          <Icon name="chevron-left" :size="14" />上一步
        </button>
        <span class="muted num">{{ index + 1 }} / {{ steps.length }}</span>
        <button v-if="index < steps.length - 1" class="btn btn-primary btn-sm" @click="show(index + 1)">
          下一步<Icon name="chevron-right" :size="14" />
        </button>
        <button v-else class="btn btn-primary btn-sm" @click="open = false">完成</button>
      </div>
    </template>
  </Modal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import Icon from '@/components/base/Icon.vue'
import Modal from '@/components/base/Modal.vue'

const props = defineProps({ steps: { type: Array, required: true } })
const index = ref(0)
const step = computed(() => props.steps[index.value])
const open = ref(false)
const loading = ref(false)
const failed = ref(false)
const zoomed = ref(false)

function show(i) {
  if (i < 0 || i >= props.steps.length) return
  index.value = i
  loading.value = true
  failed.value = false
  zoomed.value = false
  open.value = true
}

watch(open, (visible, _, cleanup) => {
  if (!visible) return
  function navigate(event) {
    if (event.key === 'ArrowLeft') show(index.value - 1)
    if (event.key === 'ArrowRight') show(index.value + 1)
  }
  document.addEventListener('keydown', navigate)
  cleanup(() => document.removeEventListener('keydown', navigate))
})
</script>

<style scoped>
.tutorial-link,
.note {
  color: var(--accent-text);
}
.caption,
.note {
  margin-bottom: 8px;
}
.note,
.navigation {
  font-size: 13px;
}
.note a {
  text-decoration: underline;
}
.viewer {
  position: relative;
  width: 100%;
  aspect-ratio: 3 / 2;
  max-height: 65dvh;
  overflow: auto;
  overscroll-behavior: contain;
  background: white;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
}
.feedback {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: var(--surface-2);
}
.picture {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
  padding: 0;
  background: none;
  cursor: zoom-in;
}
.picture.zoomed {
  width: min(240%, 1536px);
  height: auto;
  cursor: zoom-out;
}
.picture img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.navigation {
  width: 100%;
}
</style>
