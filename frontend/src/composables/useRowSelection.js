import { computed, ref, watch } from 'vue'

export function useRowSelection(selectableIds) {
  const selected = ref([])
  const allSelected = computed(
    () => selectableIds.value.length > 0 && selectableIds.value.every((id) => selected.value.includes(id)),
  )

  // Keep only rows still visible and selectable after a reload or filter change.
  watch(selectableIds, (ids) => {
    selected.value = selected.value.filter((id) => ids.includes(id))
  })

  function selectAll(checked) {
    selected.value = checked ? [...selectableIds.value] : []
  }

  return { selected, allSelected, selectAll }
}
