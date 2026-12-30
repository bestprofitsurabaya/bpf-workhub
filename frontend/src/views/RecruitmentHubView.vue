<script setup>
import { computed, onMounted, ref, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import PageHeader from '../components/PageHeader.vue'
import TabsNav from '../components/TabsNav.vue'
import ReceptionistView from './dashboard/ReceptionistView.vue'
import RecruitmentCasesView from './RecruitmentCasesView.vue'
import CvOnlineView from './CvOnlineView.vue'
import FirstWorkView from './FirstWorkView.vue'
import TkdView from './TkdView.vue'
import RecruitmentLinksView from './RecruitmentLinksView.vue'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

// Satu pintu masuk rekrutmen. Setiap tab mempertahankan batas peran lama
// (lihat router/index.js); tab yang tidak diizinkan tidak dirender sama sekali.
const TABS = [
  { id: 'pelamar', label: 'Pelamar', roles: ['receptionist', 'traineer', 'admin'], component: ReceptionistView },
  { id: 'kasus', label: 'Kasus', roles: ['traineer', 'ga_hr', 'admin'], component: RecruitmentCasesView },
  { id: 'cv', label: 'CV Online', roles: ['traineer', 'ga_hr', 'admin'], component: CvOnlineView, badge: 'cv_online_pending' },
  { id: 'firstwork', label: 'FirstWork', roles: ['traineer', 'finance', 'ga_hr', 'admin'], component: FirstWorkView, badge: 'first_work_pending' },
  { id: 'tkd', label: 'TKD', roles: ['traineer', 'ga_hr', 'admin'], component: TkdView },
  { id: 'tautan', label: 'Tautan', roles: ['receptionist', 'traineer', 'ga_hr', 'admin'], component: RecruitmentLinksView },
]

const availableTabs = computed(() => TABS.filter((t) => t.roles.includes(auth.role)))
const currentTab = computed(() => {
  const asked = String(route.query.tab || '')
  return availableTabs.value.some((t) => t.id === asked)
    ? asked
    : (availableTabs.value[0]?.id || '')
})
const activeComponent = computed(() =>
  availableTabs.value.find((t) => t.id === currentTab.value)?.component || null)

// Query adalah sumber tautan: bila ?tab= tidak ada/terlarang, normalisasi ke tab
// pertama yang diizinkan supaya URL selalu bisa dibagikan.
watchEffect(() => {
  if (route.query.tab !== currentTab.value) {
    router.replace({ query: { ...route.query, tab: currentTab.value } })
  }
})

const badges = ref({})
onMounted(async () => {
  try {
    const d = await api('/api/nav/badges')
    badges.value = d?.badges || {}
  } catch { /* badge bersifat opsional */ }
})
function badgeFor(tab) {
  if (!tab.badge) return ''
  const n = Number(badges.value[tab.badge] || 0)
  if (!n) return ''
  return n > 99 ? '99+' : String(n)
}
const tabItems = computed(() => availableTabs.value.map((t) => ({
  key: t.id, label: t.label, badge: badgeFor(t) || undefined,
})))
function selectTab(id) {
  router.replace({ query: { ...route.query, tab: id } })
}
</script>

<template>
  <div class="hub-view">
    <PageHeader icon="id-card" title="Rekrutmen"
      subtitle="Pelamar, kasus, CV Online, FirstWork, TKD, dan tautan form dalam satu halaman." />

    <template v-if="availableTabs.length">
      <TabsNav :items="tabItems" :model-value="currentTab" aria-label="Tab Rekrutmen" @update:model-value="selectTab" />
      <section :id="`panel-${currentTab}`" role="tabpanel" :aria-labelledby="`tab-${currentTab}`" tabindex="0">
        <component :is="activeComponent" embedded />
      </section>
    </template>
    <div v-else class="card card-pad">Tidak ada modul rekrutmen untuk peran ini.</div>
  </div>
</template>

<style scoped>
.hub-view { display: grid; gap: 12px; }
</style>
