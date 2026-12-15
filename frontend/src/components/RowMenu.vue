<script setup>
/**
 * RowMenu — menu aksi sekunder per baris tabel.
 *
 * Memakai <details> native agar keyboard dan Escape bekerja tanpa JavaScript
 * tambahan; item tetap berupa <button> teks (bukan ikon tanpa label).
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'

defineProps({ label: { type: String, default: 'Lainnya' } })

const root = ref(null)

function close() {
  if (root.value) root.value.open = false
}
function onDocumentClick(event) {
  if (root.value && !root.value.contains(event.target)) close()
}
function onKeydown(event) {
  if (event.key !== 'Escape') return
  const wasOpen = root.value?.open
  close()
  if (wasOpen) root.value?.querySelector('summary')?.focus()
}

onMounted(() => {
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <details ref="root" class="row-menu">
    <summary class="btn btn-sm" :aria-label="label">
      <slot name="label">{{ label }}</slot>
    </summary>
    <div class="row-menu-list" @click="close">
      <slot />
    </div>
  </details>
</template>
