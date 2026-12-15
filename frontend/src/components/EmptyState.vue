<script setup>
/**
 * EmptyState — keadaan kosong standar.
 *
 * `icon` menerima nama registri ikon (`inbox`, `search`, …) atau emoji lama
 * agar halaman yang belum dimigrasikan tidak berubah.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { ICON_PATHS } from '../config/icons'

const props = defineProps({
  message: { type: String, default: 'Tidak ada data' },
  hint: { type: String, default: '' },
  icon: { type: String, default: '' },
  iconName: { type: String, default: 'inbox' },
})

const isIconName = computed(() => !!props.icon && props.icon in ICON_PATHS)
const name = computed(() => {
  if (isIconName.value) return props.icon
  return props.icon ? '' : props.iconName
})
const emoji = computed(() => (isIconName.value ? '' : props.icon))
</script>

<template>
  <div class="empty" role="status">
    <div class="empty-icon">
      <Icon v-if="name" :name="name" :size="32" />
      <span v-else aria-hidden="true">{{ emoji }}</span>
    </div>
    <div class="empty-title">{{ message }}</div>
    <div v-if="hint" class="muted empty-hint">{{ hint }}</div>
  </div>
</template>

<style scoped>
.empty { display:flex; flex-direction:column; align-items:center; gap:8px; padding:40px 16px; text-align:center; }
.empty-icon { color: var(--text-3); display:flex; }
.empty-title { font-weight:600; }
.empty-hint { font-size:12px; }
</style>
