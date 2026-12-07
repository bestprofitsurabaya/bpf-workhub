<script setup>
/**
 * FilterBar — deretan kontrol filter + jumlah hasil.
 * Jumlah hasil diumumkan pembaca layar saat filter berubah (aria-live).
 */
import { computed } from 'vue'

const props = defineProps({
  resultCount: { type: Number, default: 0 },
  unit: { type: String, default: 'hasil' },
  showReset: { type: Boolean, default: false },
  resetLabel: { type: String, default: 'Reset' },
})
defineEmits(['reset'])

const resultText = computed(() => `${props.resultCount} ${props.unit}`)
</script>

<template>
  <div class="filter-bar card card-pad">
    <div class="filter-bar-controls"><slot /></div>
    <div class="filter-bar-meta">
      <span class="muted filter-count" role="status" aria-live="polite">{{ resultText }}</span>
      <button v-if="showReset" type="button" class="btn btn-sm" @click="$emit('reset')">
        {{ resetLabel }}
      </button>
      <slot name="meta" />
    </div>
  </div>
</template>

<style scoped>
.filter-bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 16px; }
.filter-bar-controls { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 220px; }
.filter-bar-meta { display: flex; align-items: center; gap: 8px; margin-left: auto; }
.filter-count { font-size: 12px; white-space: nowrap; }
</style>
