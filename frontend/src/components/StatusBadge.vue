<script setup>
/**
 * StatusBadge — satu sumber warna/label status (Fase 3 UX).
 * Tone tak dikenal sengaja jatuh ke netral agar status baru tidak pernah
 * tampil tanpa warna. Komponen ini presentasional; tidak menentukan izin.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { ICON_PATHS } from '../config/icons'

const props = defineProps({
  tone: { type: String, default: 'neutral' },
  label: { type: String, default: '' },
  icon: { type: String, default: '' },
  dot: { type: Boolean, default: false },
})

const TONE_CLASS = {
  success: 'badge-green',
  warning: 'badge-amber',
  danger: 'badge-red',
  info: 'badge-blue',
  accent: 'badge-purple',
  neutral: 'badge-gray',
}
const toneClass = computed(() => TONE_CLASS[props.tone] || TONE_CLASS.neutral)
const toneKey = computed(() => (TONE_CLASS[props.tone] ? props.tone : 'neutral'))
const iconIsName = computed(() => !!props.icon && props.icon in ICON_PATHS)
</script>

<template>
  <span class="badge status-badge" :class="toneClass" :data-tone="toneKey">
    <span v-if="dot" class="status-dot" aria-hidden="true"></span>
    <Icon v-if="iconIsName" :name="icon" :size="12" />
    <span v-else-if="icon" aria-hidden="true">{{ icon }}</span>
    <slot>{{ label }}</slot>
  </span>
</template>

<style scoped>
.status-badge { display: inline-flex; align-items: center; gap: 4px; line-height: 1.3; }
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; flex: none; }
</style>
