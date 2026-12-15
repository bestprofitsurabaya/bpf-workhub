<script>
import { ICON_PATHS } from '../config/icons'
export { ICON_PATHS }
</script>

<script setup>
/**
 * Icon — satu set ikon garis 24×24, stroke 1,5 px.
 *
 * Semua ikon dekoratif (`aria-hidden`); tombol yang hanya berisi ikon wajib
 * memberi `aria-label` + `title` pada tombolnya. Nama yang tidak dikenal
 * tidak merender bentuk apa pun dan menandai `data-icon-missing` agar
 * kesalahan tertangkap tes.
 */
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: Number, default: 18 },
  strokeWidth: { type: Number, default: 1.5 },
})


const paths = computed(() => ICON_PATHS[props.name] || null)
</script>

<template>
  <svg
    class="icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="strokeWidth"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
    :data-icon="name"
    :data-icon-missing="paths ? undefined : 'true'"
  >
    <path v-for="(d, i) in paths || []" :key="i" :d="d" />
  </svg>
</template>
