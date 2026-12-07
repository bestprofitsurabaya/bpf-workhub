<script setup>
/**
 * FormField — label, bantuan, error, dan required dalam satu struktur.
 * Slot diberi `id`/`describedby` agar input bisa dihubungkan ke label dan
 * pesan error untuk pembaca layar.
 */
import { computed, useId } from 'vue'

const props = defineProps({
  label: { type: String, default: '' },
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
  required: { type: Boolean, default: false },
  fieldId: { type: String, default: '' },
})

const uid = useId()
const id = computed(() => props.fieldId || `ff-${uid}`)
const hintId = computed(() => `${id.value}-hint`)
const errorId = computed(() => `${id.value}-error`)
const describedBy = computed(() => {
  const ids = []
  if (props.hint) ids.push(hintId.value)
  if (props.error) ids.push(errorId.value)
  return ids.length ? ids.join(' ') : undefined
})
</script>

<template>
  <div class="form-field" :class="{ 'has-error': !!error }">
    <label :for="id">
      {{ label }}
      <span v-if="required" aria-hidden="true" class="form-field-req">*</span>
      <span v-if="required" class="sr-only">(wajib)</span>
    </label>
    <slot :id="id" :describedby="describedBy" />
    <p v-if="hint" :id="hintId" class="muted form-field-hint">{{ hint }}</p>
    <p v-if="error" :id="errorId" class="form-field-error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.form-field { display: flex; flex-direction: column; gap: 4px; }
.form-field label { font-size: 12px; font-weight: 600; color: var(--text-2); }
.form-field-req { color: var(--danger); }
.form-field-hint { font-size: 10.5px; margin: 0; }
.form-field-error { font-size: 11px; margin: 0; color: var(--danger); }
.form-field.has-error :deep(input),
.form-field.has-error :deep(select),
.form-field.has-error :deep(textarea) { border-color: var(--danger); }
</style>
