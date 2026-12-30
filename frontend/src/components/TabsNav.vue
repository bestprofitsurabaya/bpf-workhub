<script setup>
/**
 * TabsNav — menu tab tersegmentasi yang aksesibel untuk meja kerja modul.
 *
 * Memakai kembali gaya `.workspace-tabs` yang sudah ada (satu bahasa visual
 * dengan Batch 1). Item selalu berupa tombol teks; ikon dekoratif.
 *
 * Panel yang dikendalikan memberi `id="panel-<key>"`.
 */
import { nextTick, ref } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  items: { type: Array, default: () => [] },
  modelValue: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const tabRefs = ref([])

function setTabRef(el, index) {
  if (el) tabRefs.value[index] = el
}

function isActive(item) {
  return item.key === props.modelValue
}

function badgeValue(item) {
  const value = item.badge ?? item.count
  if (value === null || value === undefined || value === '') return ''
  return Number(value) > 0 ? String(value) : ''
}

function select(key) {
  if (key !== props.modelValue) emit('update:modelValue', key)
}

async function onKey(event, index) {
  const last = props.items.length - 1
  let next = null
  if (event.key === 'ArrowRight') next = index === last ? 0 : index + 1
  else if (event.key === 'ArrowLeft') next = index === 0 ? last : index - 1
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = last
  else return
  event.preventDefault()
  const item = props.items[next]
  if (!item) return
  emit('update:modelValue', item.key)
  await nextTick()
  tabRefs.value[next]?.focus()
}
</script>

<template>
  <div class="tabs-nav workspace-tabs" role="tablist" :aria-label="ariaLabel" aria-orientation="horizontal">
    <button
      v-for="(item, index) in items"
      :id="`tab-${item.key}`"
      :key="item.key"
      :ref="(el) => setTabRef(el, index)"
      type="button"
      role="tab"
      class="tab-btn"
      :class="{ active: isActive(item) }"
      :aria-selected="isActive(item)"
      :aria-controls="`panel-${item.key}`"
      :tabindex="isActive(item) ? 0 : -1"
      :data-tab="item.key"
      :data-active="isActive(item) ? 'true' : 'false'"
      :data-testid="item.testid"
      @click="select(item.key)"
      @keydown="onKey($event, index)"
    >
      <span v-if="item.icon" class="workspace-tab-icon">
        <Icon :name="item.icon" :size="16" />
      </span>
      <span class="workspace-tab-text">
        {{ item.label }}
        <small v-if="item.hint">{{ item.hint }}</small>
      </span>
      <span v-if="badgeValue(item)" class="tab-count workspace-tab-count">{{ badgeValue(item) }}</span>
    </button>
  </div>
</template>
