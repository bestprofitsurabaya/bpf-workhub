<script setup>
import { computed, ref } from 'vue'
import TkdBankPanel from './TkdBankPanel.vue'
import TkdResultsPanel from './TkdResultsPanel.vue'
import TkdSettingsPanel from './TkdSettingsPanel.vue'
import TabsNav from '../components/TabsNav.vue'

// Dipakai sebagai tab di hub rekrutmen: PageHeader tidak dirender di sini.
defineProps({ embedded: { type: Boolean, default: false } })

const TABS = [
  { id: 'bank', label: 'Bank Soal' },
  { id: 'hasil', label: 'Hasil' },
  { id: 'pengaturan', label: 'Pengaturan' },
]

const PANELS = {
  bank: TkdBankPanel,
  hasil: TkdResultsPanel,
  pengaturan: TkdSettingsPanel,
}

const activeTab = ref('bank')
const tabItems = TABS.map((t) => ({ key: t.id, label: t.label }))
const activePanel = computed(() => PANELS[activeTab.value] || TkdBankPanel)
</script>

<template>
  <div class="tkd-shell">
    <TabsNav :items="tabItems" v-model="activeTab" aria-label="Sub-tab TKD" />
    <section :id="`panel-${activeTab}`" role="tabpanel" :aria-labelledby="`tab-${activeTab}`" tabindex="0">
      <component :is="activePanel" />
    </section>
  </div>
</template>

<style scoped>
/* Hub-scoped styles tidak menembus komponen ini, jadi tab didefinisikan ulang. */
.tkd-tabs {
  display: flex; gap: 6px; align-items: center;
  overflow-x: auto; -webkit-overflow-scrolling: touch;
  margin-bottom: 12px; padding-bottom: 4px;
}
.tkd-tabs .hub-tab { white-space: nowrap; flex-shrink: 0; }
.tkd-tabs .hub-tab.active { border-color: var(--primary); color: var(--primary); font-weight: 700; }
</style>
