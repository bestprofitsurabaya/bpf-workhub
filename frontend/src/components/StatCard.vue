<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'
import { ICON_PATHS } from '../config/icons'

const props = defineProps({
  icon: { type: String, default: 'chart' },
  label: { type: String, required: true },
  value: { type: [String, Number], default: '—' },
  color: { type: String, default: '#2563eb' },
  sub: { type: String, default: '' },
})

const iconIsName = computed(() => !!props.icon && props.icon in ICON_PATHS)
</script>

<template>
  <div class="stat-card">
    <span class="s-icon" :style="{ background: color + '1a', color }">
      <Icon v-if="iconIsName" :name="icon" :size="20" />
      <span v-else aria-hidden="true">{{ icon }}</span>
    </span>
    <div class="s-value tnum" :style="{ color }">{{ value }}</div>
    <div class="s-label">{{ label }}</div>
    <div v-if="sub" class="s-label">{{ sub }}</div>
    <div class="s-bar" :style="{ background: color }"></div>
  </div>
</template>
