<script setup>
// v2.54.0 — Fase-2 design system: komponen PageHeader standar semua halaman.
// `icon` menerima nama registri ikon (mis. "users") atau emoji lama selama
// halaman lain belum dimigrasikan.
import { computed } from 'vue'
import Icon from './Icon.vue'
import { ICON_PATHS } from '../config/icons'

const props = defineProps({
  icon: { type: String, default: '' },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})

const iconIsName = computed(() => !!props.icon && props.icon in ICON_PATHS)
</script>

<template>
  <div class="card card-pad page-header">
    <div class="ph-main">
      <span v-if="iconIsName" class="ph-icon"><Icon :name="icon" :size="24" /></span>
      <span v-else-if="icon" class="ph-icon" aria-hidden="true">{{ icon }}</span>
      <div>
        <h2 class="ph-title">{{ title }}</h2>
        <div v-if="subtitle" class="ph-sub">{{ subtitle }}</div>
      </div>
    </div>
    <div class="ph-actions">
      <slot />
    </div>
  </div>
</template>
