<script setup>
/**
 * SectionCard — panel berjudul dengan deskripsi, aksi, isi, dan footer.
 * `icon` menerima nama registri ikon atau emoji lama.
 */
import { computed } from 'vue'
import Icon from './Icon.vue'
import { ICON_PATHS } from '../config/icons'

const props = defineProps({
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  icon: { type: String, default: '' },
  id: { type: String, default: undefined },
})

const iconIsName = computed(() => !!props.icon && props.icon in ICON_PATHS)
</script>

<template>
  <section :id="id" class="card card-pad section-card">
    <header class="section-card-head">
      <div class="section-card-copy">
        <h2 class="section-card-title">
          <Icon v-if="iconIsName" :name="icon" :size="18" />
          <span v-else-if="icon" aria-hidden="true">{{ icon }}</span>
          {{ title }}
        </h2>
        <p v-if="description" class="section-card-desc">{{ description }}</p>
      </div>
      <div v-if="$slots.actions" class="section-card-actions">
        <slot name="actions" />
      </div>
    </header>
    <div class="section-card-body"><slot /></div>
    <footer v-if="$slots.footer" class="section-card-foot"><slot name="footer" /></footer>
  </section>
</template>

<style scoped>
.section-card { margin-bottom: 16px; }
.section-card-head { display: flex; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.section-card-copy { flex: 1; min-width: 200px; }
.section-card-title { margin: 0; font-size: 15px; font-weight: 700; display: flex; align-items: center; gap: 6px; }
.section-card-desc { margin: 4px 0 0; font-size: 11.5px; color: var(--text-3); }
.section-card-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.section-card-body { margin-top: 12px; }
.section-card-foot { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border); font-size: 11.5px; color: var(--text-3); }
</style>
