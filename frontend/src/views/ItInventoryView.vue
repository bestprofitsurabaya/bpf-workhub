<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import TabsNav from '../components/TabsNav.vue'
import SectionCard from '../components/SectionCard.vue'
import StatCard from '../components/StatCard.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import FilterBar from '../components/FilterBar.vue'
import Icon from '../components/Icon.vue'
import Modal from '../components/Modal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import EmptyState from '../components/EmptyState.vue'
import { formatDate, formatDateTime } from '../utils/format'
import {
  STATUS_LABEL, COND_META, EVENT_LABEL,
  assetTitle, categoryLabel, categoryIcon, downloadBlob,
  statusTone, condTone,
} from '../utils/itAssets'

const route = useRoute()
const router = useRouter()

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

// ---------------------------------------------------------------- state umum
const tab = ref(['dashboard', 'assets', 'discovery', 'labels', 'stocktake'].includes(route.query.tab)
  ? route.query.tab : 'dashboard')
const meta = ref({ categories: [], statuses: [], conditions: [], branch: '' })
const serverScanAllowed = computed(() => meta.value.server_scan?.allowed !== false)
const serverBranch = computed(() => meta.value.server_scan?.server_branch || 'SBY')
const summary = ref(null)
const warranty = ref([])
const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgType = ref('success')

function flash(text, type = 'success') {
  msg.value = text
  msgType.value = type
  window.clearTimeout(flash._t)
  flash._t = window.setTimeout(() => { msg.value = '' }, 6000)
}

// ------------------------------------------------------------------ daftar aset
const assets = ref([])
const total = ref(0)
const page = ref(1)
const perPage = ref(50)
const filters = reactive({ q: '', category: '', status: '', cond: '', room: '' })
const selected = ref([])

const allSelected = computed(() => assets.value.length > 0 && selected.value.length === assets.value.length)
function toggleAll(e) {
  selected.value = e.target.checked ? assets.value.map((a) => a.asset_tag) : []
}
function toggleOne(tag) {
  const i = selected.value.indexOf(tag)
  if (i >= 0) selected.value.splice(i, 1)
  else selected.value.push(tag)
}
const unlabeledOnPage = computed(() => assets.value.filter((a) => !a.label_printed_at))

async function loadMeta() {
  try { meta.value = await api('/api/it/meta') } catch { /* biarkan */ }
}
async function loadSummary() {
  try { summary.value = await api('/api/it/summary') } catch { summary.value = null }
}
async function loadWarranty() {
  try { warranty.value = (await api('/api/it/reports/warranty', { params: { days: 30 } })).data || [] } catch { warranty.value = [] }
}
async function loadAssets() {
  loading.value = true; err.value = ''
  try {
    const res = await api('/api/it/assets', {
      params: { ...filters, page: page.value, per_page: perPage.value },
    })
    assets.value = res.data || []
    total.value = res.total || 0
    selected.value = selected.value.filter((t) => assets.value.some((a) => a.asset_tag === t))
  } catch (e) {
    err.value = e.message
  } finally {
    loading.value = false
  }
}
async function searchAssets() {
  page.value = 1
  await loadAssets()
}
function resetFilters() {
  Object.assign(filters, { q: '', category: '', status: '', cond: '', room: '' })
  searchAssets()
}
const pageCount = computed(() => Math.max(1, Math.ceil(total.value / perPage.value)))
function goPage(p) {
  page.value = Math.min(pageCount.value, Math.max(1, p))
  loadAssets()
}

// -------------------------------------------------------------- tambah aset
const addModal = ref(false)
const saving = ref(false)
function blankAsset() {
  return {
    category: 'pc', brand: '', model: '', serial_number: '', status: 'aktif', cond: 'baik',
    location_room: '', location_detail: '', assigned_to: '', vendor: '',
    purchase_date: '', purchase_price: '', warranty_until: '',
    hostname: '', ip_address: '', mac_address: '', os_name: '', notes: '',
  }
}
const addForm = ref(blankAsset())
function openAdd(category = '') {
  addForm.value = blankAsset()
  if (category) addForm.value.category = category
  addModal.value = true
}
async function saveAsset() {
  if (!addForm.value.category) { flash('Kategori wajib dipilih', 'error'); return }
  saving.value = true
  try {
    const res = await api('/api/it/assets', { method: 'POST', body: addForm.value })
    flash(res.msg)
    addModal.value = false
    await Promise.all([loadSummary(), loadAssets()])
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    saving.value = false
  }
}

// ------------------------------------------------------------------- impor
const importModal = ref(false)
const importFile = ref(null)
const importPreview = ref(null)
const importBusy = ref(false)
function openImport() {
  importFile.value = null
  importPreview.value = null
  importModal.value = true
}
async function postImport(commit) {
  if (!importFile.value) { flash('Pilih berkas CSV/XLSX dulu', 'error'); return }
  importBusy.value = true
  try {
    const fd = new FormData()
    fd.append('file', importFile.value)
    const csrf = localStorage.getItem('bpf_csrf') || sessionStorage.getItem('bpf_csrf') || ''
    const r = await fetch(`/api/it/assets/import${commit ? '?commit=1' : ''}`, {
      method: 'POST',
      headers: { Accept: 'application/json', 'X-CSRF-Token': csrf },
      body: fd,
    })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(data.msg || data.error || `HTTP ${r.status}`)
    if (!commit) {
      importPreview.value = data
      flash(`Pratinjau: ${data.valid.length} baris siap, ${data.errors.length} error`)
    } else {
      flash(`${data.created} aset diimpor${data.errors.length ? `, ${data.errors.length} gagal` : ''}`)
      importModal.value = false
      await Promise.all([loadSummary(), loadAssets()])
    }
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    importBusy.value = false
  }
}

// ------------------------------------------------------------------- ekspor
async function exportCsv() {
  try {
    const blob = await api('/api/it/assets/export.csv', { raw: true })
    downloadBlob(blob, `inventaris_it_${meta.value.branch || 'SBY'}_${new Date().toISOString().slice(0, 10)}.csv`)
  } catch (e) {
    flash('Gagal ekspor: ' + e.message, 'error')
  }
}
async function downloadReport() {
  try {
    const blob = await api('/api/it/reports/assets.pdf', {
      raw: true,
      params: {
        category: filters.category, status: filters.status, cond: filters.cond, room: filters.room,
      },
    })
    downloadBlob(blob, `laporan_inventaris_it_${meta.value.branch || 'SBY'}_${new Date().toISOString().slice(0, 10)}.pdf`)
  } catch (e) {
    flash('Gagal membuat laporan: ' + e.message, 'error')
  }
}

// -------------------------------------------------------------------- label
const labelLayout = ref('a4-24')
const labelBusy = ref(false)
async function printLabels(tags = null, layout = null) {
  const chosen = tags || (selected.value.length ? selected.value : null)
  labelBusy.value = true
  try {
    const blob = await api('/api/it/assets/labels.pdf', {
      method: 'POST',
      raw: true,
      body: { tags: chosen || [], layout: layout || labelLayout.value },
    })
    downloadBlob(blob, `label_aset_${new Date().toISOString().slice(0, 10)}.pdf`)
    flash('PDF label diunduh — cetak pada stiker A4, uji 1 label dulu')
    await Promise.all([loadAssets(), loadSummary()])
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    labelBusy.value = false
  }
}
async function printSingle(tag) {
  try {
    const blob = await api(`/api/it/assets/${encodeURIComponent(tag)}/label.pdf`, { raw: true })
    downloadBlob(blob, `label_${tag}.pdf`)
  } catch (e) {
    flash(e.message, 'error')
  }
}

// ----------------------------------------------------------------- discovery
const candidates = ref([])
const runs = ref([])
const discLoading = ref(false)
const scanning = ref(false)
const discState = ref('new')
const adopting = ref(null)
const adoptForm = reactive({ category: '', brand: '', model: '', location_room: '', assigned_to: '' })

async function loadDiscovery() {
  discLoading.value = true
  try {
    const [c, r] = await Promise.all([
      api('/api/it/discovery/candidates', { params: { state: discState.value } }),
      api('/api/it/discovery/runs'),
    ])
    candidates.value = c.data || []
    runs.value = r.data || []
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    discLoading.value = false
  }
}
async function triggerScan() {
  scanning.value = true
  try {
    const res = await api('/api/it/discovery/scan', { method: 'POST', body: {} })
    flash(res.msg)
    window.setTimeout(loadDiscovery, 4000)
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    scanning.value = false
  }
}
function openAdopt(c) {
  adopting.value = c
  adoptForm.category = c.category_suggest || 'other'
  adoptForm.brand = c.vendor || ''
  adoptForm.model = ''
  adoptForm.location_room = ''
  adoptForm.assigned_to = ''
}
async function confirmAdopt() {
  if (!adopting.value) return
  try {
    const res = await api(`/api/it/discovery/candidates/${adopting.value.id}/adopt`, {
      method: 'POST', body: { ...adoptForm },
    })
    flash(res.msg)
    adopting.value = null
    await Promise.all([loadDiscovery(), loadSummary()])
  } catch (e) {
    flash(e.message, 'error')
  }
}
async function ignoreCandidate(c) {
  if (!await ask(`Abaikan perangkat ${c.ip}${c.mac ? ' (' + c.mac + ')' : ''}? Kandidat tidak akan mengganggu daftar.`, { title: 'Abaikan kandidat' })) return
  try {
    await api(`/api/it/discovery/candidates/${c.id}/ignore`, { method: 'POST', body: { note: 'Diabaikan IT' } })
    await loadDiscovery()
  } catch (e) {
    flash(e.message, 'error')
  }
}
function confidenceTone(v) {
  const n = Number(v || 0)
  if (n >= 0.75) return 'success'
  if (n >= 0.5) return 'warning'
  return 'neutral'
}

// ------------------------------------------------------- cakupan agen (v2.79)
const coverage = ref(null)
const covLoading = ref(false)
const agents = ref([])
const agentTotal = ref(0)
const agentStatus = ref('')
const agentQuery = ref('')
const deployHelpOpen = ref(false)

const covPercent = computed(() => Number(coverage.value?.percent || 0))
const covBarWidth = computed(() => `${Math.min(100, Math.max(0, covPercent.value))}%`)

function agentTone(status) {
  return {
    installed: 'success', failed: 'danger', unreachable: 'warning',
    pending: 'neutral', ignored: 'neutral',
  }[status] || 'neutral'
}
function agentStatusLabel(status) {
  return {
    installed: 'terpasang', failed: 'gagal', unreachable: 'tak terjangkau',
    pending: 'menunggu', ignored: 'diabaikan',
  }[status] || status || '—'
}
async function loadCoverage() {
  covLoading.value = true
  try {
    const [cov, list] = await Promise.all([
      api('/api/it/agents/coverage'),
      api('/api/it/agents', { params: { status: agentStatus.value, q: agentQuery.value, per_page: 100 } }),
    ])
    coverage.value = cov
    agents.value = list.data || []
    agentTotal.value = list.total || 0
  } catch (e) {
    flash('Gagal memuat cakupan agen: ' + e.message, 'error')
  } finally {
    covLoading.value = false
  }
}
async function downloadTargetsCsv() {
  try {
    const blob = await api('/api/it/agents/targets.csv', { raw: true })
    const name = `target_agen_it_${meta.value.branch || 'SBY'}_${new Date().toISOString().slice(0, 10)}.csv`
    downloadBlob(blob, name)
    flash('Daftar target (allowlist) diunduh — tinjau isinya sebelum deploy')
  } catch (e) {
    flash('Gagal mengunduh daftar target: ' + e.message, 'error')
  }
}
function currentAppBaseUrl() {
  const origin = window.location.origin || 'https://nasbpfsby.duckdns.org'
  const match = (window.location.pathname || '').match(/^(.*?)\/app(?:\/|$)/)
  return origin + (match ? match[1] : '/workhub')
}
const publicBaseUrl = currentAppBaseUrl()
const deployCommand = computed(() => [
  '.\\deploy_it_agent.ps1',
  '-Targets .\\target_agen_it_' + (meta.value.branch || 'SBY') + '.csv',
  '-ApiUrl ' + publicBaseUrl,
  '-Branch ' + (meta.value.branch || 'SBY'),
  '-MaxHosts 25 -DryRun',
].join(' '))

// ---------------------------------------------------------------- stok opname
const stSessions = ref([])
const stDetail = ref(null)
const stRoom = ref('')
const stBusy = ref(false)
async function loadStocktake() {
  try { stSessions.value = (await api('/api/it/stocktake')).data || [] } catch (e) { flash(e.message, 'error') }
}
async function startStocktake() {
  stBusy.value = true
  try {
    const res = await api('/api/it/stocktake', { method: 'POST', body: { location_room: stRoom.value } })
    flash(`Sesi #${res.data.id} dimulai (${res.data.expected} aset)`)
    stRoom.value = ''
    await loadStocktake()
    await openStocktake(res.data.id)
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    stBusy.value = false
  }
}
async function openStocktake(id) {
  try { stDetail.value = (await api(`/api/it/stocktake/${id}`)).data } catch (e) { flash(e.message, 'error') }
}
async function closeStocktake() {
  if (!stDetail.value) return
  if (!await ask('Tutup sesi stok opname? Aset yang belum discan ditandai hilang.', { title: 'Tutup sesi', danger: true })) return
  try {
    const res = await api(`/api/it/stocktake/${stDetail.value.session.id}/close`, { method: 'POST', body: {} })
    flash(res.msg)
    stDetail.value = null
    await loadStocktake()
  } catch (e) {
    flash(e.message, 'error')
  }
}
const stFound = computed(() => (stDetail.value?.items || []).filter((i) => i.result === 'found').length)
const stMissing = computed(() => (stDetail.value?.items || []).filter((i) => i.result !== 'found').length)

// ------------------------------------------------------------- tab & tabel
const tabItems = computed(() => [
  { key: 'dashboard', label: 'Dashboard', hint: 'Ringkasan & aksi cepat', icon: 'dashboard' },
  { key: 'assets', label: 'Aset', hint: 'Daftar & filter', icon: 'list', count: total.value },
  { key: 'discovery', label: 'Jaringan', hint: 'Kandidat perangkat', icon: 'globe', count: summary.value?.candidates ?? 0 },
  { key: 'labels', label: 'Label & QR', hint: 'Prosedur cetak', icon: 'printer' },
  { key: 'stocktake', label: 'Stok Opname', hint: 'Per ruangan', icon: 'archive' },
])

const assetColumns = [
  { key: 'select', label: 'Pilih', width: '38px' },
  { key: 'tag', label: 'Tag' },
  { key: 'category', label: 'Kategori' },
  { key: 'title', label: 'Merek / Model' },
  { key: 'status', label: 'Status' },
  { key: 'cond', label: 'Kondisi' },
  { key: 'room', label: 'Ruangan' },
  { key: 'pic', label: 'PIC' },
  { key: 'network', label: 'Jaringan' },
  { key: 'label', label: 'Label' },
  { key: 'actions', label: 'Aksi', width: '58px', align: 'right' },
]

const agentColumns = [
  { key: 'host', label: 'Host' },
  { key: 'ip', label: 'IP' },
  { key: 'mac', label: 'MAC' },
  { key: 'asset', label: 'Aset' },
  { key: 'version', label: 'Versi' },
  { key: 'status', label: 'Status' },
  { key: 'last_report', label: 'Lapor terakhir' },
  { key: 'method', label: 'Metode' },
]

const candidateColumns = [
  { key: 'ip', label: 'IP' },
  { key: 'mac', label: 'MAC' },
  { key: 'hostname', label: 'Hostname' },
  { key: 'vendor', label: 'Vendor' },
  { key: 'ports', label: 'Port' },
  { key: 'suggest', label: 'Saran' },
  { key: 'confidence', label: 'Keyakinan' },
  { key: 'last_seen', label: 'Terakhir' },
  { key: 'actions', label: 'Aksi', align: 'right' },
]

const stockItemColumns = [
  { key: 'tag', label: 'Tag' },
  { key: 'category', label: 'Kategori' },
  { key: 'title', label: 'Merek/Model' },
  { key: 'room', label: 'Ruangan' },
  { key: 'result', label: 'Hasil' },
  { key: 'scanned', label: 'Waktu scan' },
]

const stockSessionColumns = [
  { key: 'id', label: '#', width: '58px' },
  { key: 'room', label: 'Ruangan' },
  { key: 'started_by', label: 'Oleh' },
  { key: 'started', label: 'Mulai' },
  { key: 'closed', label: 'Ditutup' },
  { key: 'found', label: 'Ditemukan' },
  { key: 'actions', label: 'Aksi', width: '80px', align: 'right' },
]

// --------------------------------------------------------------------- tab
async function switchTab(name) {
  tab.value = name
  router.replace({ query: { ...route.query, tab: name } })
  if (name === 'dashboard') await Promise.all([loadSummary(), loadWarranty(), loadAssets()])
  if (name === 'assets') await loadAssets()
  if (name === 'discovery') await Promise.all([loadDiscovery(), loadCoverage()])
  if (name === 'labels') await loadAssets()
  if (name === 'stocktake') await Promise.all([loadStocktake(), loadAssets()])
}

onMounted(async () => {
  await loadMeta()
  await Promise.all([loadSummary(), loadWarranty(), loadAssets()])
  if (tab.value === 'discovery') Promise.all([loadDiscovery(), loadCoverage()])
  if (tab.value === 'stocktake') loadStocktake()
})
</script>

<template>
  <div class="it-inv">
    <PageHeader icon="box" title="Inventaris IT"
                subtitle="Semua perangkat IT — termasuk yang tidak di jaringan — dengan label QR, kondisi, dan penemuan otomatis.">
      <button class="btn btn-primary" @click="openAdd()">
        <Icon name="plus" :size="16" /> Tambah Aset
      </button>
      <button class="btn" @click="openImport()">
        <Icon name="upload" :size="16" /> Impor
      </button>
      <button class="btn" @click="router.push('/it/scan')">
        <Icon name="camera" :size="16" /> Scan
      </button>
      <button class="btn" :disabled="labelBusy" @click="printLabels(null, 'a4-24')">
        <Icon name="printer" :size="16" /> Cetak Label
      </button>
    </PageHeader>

    <div v-if="msg" class="alert" :class="msgType === 'error' ? 'alert-error' : 'alert-success'"
         role="status" aria-live="polite">
      <Icon :name="msgType === 'error' ? 'alert-triangle' : 'check-circle'" :size="16" /> {{ msg }}
    </div>

    <TabsNav :items="tabItems" :model-value="tab" aria-label="Menu Inventaris IT"
             @update:model-value="switchTab" />

    <!-- ============================== DASHBOARD ============================== -->
    <section v-if="tab === 'dashboard'" id="panel-dashboard" class="workspace-section"
             role="tabpanel" aria-labelledby="tab-dashboard">
      <div class="stat-grid" style="margin-bottom:16px;">
        <StatCard icon="box" label="Total Aset" :value="summary?.total ?? '—'" color="#2563eb" :sub="'Cabang ' + (meta.branch || 'SBY')" />
        <StatCard icon="check-circle" label="Aktif" :value="summary?.by_status?.aktif ?? 0" color="#059669" />
        <StatCard icon="alert-triangle" label="Rusak Berat" :value="summary?.broken ?? 0" color="#dc2626" />
        <StatCard icon="printer" label="Belum Berlabel" :value="summary?.unlabeled ?? 0" color="#d97706" />
        <StatCard icon="globe" label="Kandidat Baru" :value="summary?.candidates ?? 0" color="#0891b2" />
        <StatCard icon="calendar" label="Garansi < 30 hari" :value="summary?.warranty_soon ?? 0" color="#7c3aed" />
      </div>

      <SectionCard title="Aksi Cepat" icon="settings">
        <div class="row">
          <button class="btn btn-primary" @click="openAdd()">
            <Icon name="plus" :size="16" /> Tambah Manual
          </button>
          <button class="btn" @click="switchTab('discovery')">
            <Icon name="globe" :size="16" /> Pindai Jaringan
          </button>
          <button class="btn" @click="switchTab('labels')">
            <Icon name="printer" :size="16" /> Cetak Label
          </button>
          <button class="btn" @click="router.push('/it/scan')">
            <Icon name="camera" :size="16" /> Scan / Ubah Kondisi
          </button>
          <button class="btn" @click="exportCsv">
            <Icon name="download" :size="16" /> Ekspor CSV
          </button>
          <button class="btn" @click="downloadReport">
            <Icon name="file" :size="16" /> Laporan PDF
          </button>
        </div>
      </SectionCard>

      <SectionCard title="Garansi Akan Habis (30 hari)" icon="calendar">
        <EmptyState v-if="!warranty.length" icon="check-circle"
                    message="Tidak ada garansi yang segera habis." />
        <ul v-else class="timeline">
          <li v-for="w in warranty" :key="w.id">
            <StatusBadge tone="warning" icon="calendar" :label="formatDate(w.warranty_until)" />
            <router-link :to="`/it/assets/${w.asset_tag}`" class="mono">{{ w.asset_tag }}</router-link>
            <span>{{ assetTitle(w) }}</span>
            <span class="muted">{{ w.location_room || '—' }}</span>
            <span class="when">{{ w.assigned_to || '—' }}</span>
          </li>
        </ul>
      </SectionCard>

      <SectionCard title="Aktivitas Terakhir" icon="history">
        <EmptyState v-if="!summary?.recent?.length" icon="history" message="Belum ada aktivitas." />
        <ul v-else class="timeline">
          <li v-for="(ev, i) in summary.recent" :key="i">
            <StatusBadge tone="neutral" :label="EVENT_LABEL[ev.kind] || ev.kind" />
            <router-link :to="`/it/assets/${ev.asset_tag}`" class="mono">{{ ev.asset_tag }}</router-link>
            <span class="muted">{{ ev.note || '' }}</span>
            <span class="when tnum">{{ formatDateTime(ev.created_at) }} · {{ ev.actor || '—' }}</span>
          </li>
        </ul>
      </SectionCard>
    </section>

    <!-- ================================ ASET ================================= -->
    <section v-else-if="tab === 'assets'" id="panel-assets" class="workspace-section"
             role="tabpanel" aria-labelledby="tab-assets">
      <FilterBar :result-count="total" unit="aset">
        <input class="input grow" v-model="filters.q" aria-label="Cari aset"
               placeholder="Cari tag / merek / model / serial / hostname / PIC…"
               @keyup.enter="searchAssets" />
        <select class="select" v-model="filters.category" aria-label="Filter kategori" @change="searchAssets">
          <option value="">Semua kategori</option>
          <option v-for="c in meta.categories" :key="c.code" :value="c.code">{{ c.label }}</option>
        </select>
        <select class="select" v-model="filters.status" aria-label="Filter status" @change="searchAssets">
          <option value="">Semua status</option>
          <option v-for="s in meta.statuses" :key="s" :value="s">{{ STATUS_LABEL[s] || s }}</option>
        </select>
        <select class="select" v-model="filters.cond" aria-label="Filter kondisi" @change="searchAssets">
          <option value="">Semua kondisi</option>
          <option v-for="c in meta.conditions" :key="c" :value="c">{{ COND_META[c]?.label || c }}</option>
        </select>
        <input class="input" v-model="filters.room" aria-label="Filter ruangan"
               placeholder="Ruangan" style="max-width:150px;" @keyup.enter="searchAssets" />
        <button class="btn" @click="searchAssets">
          <Icon name="search" :size="15" /> Terapkan
        </button>
        <button class="btn" @click="resetFilters">
          <Icon name="refresh" :size="15" /> Reset
        </button>
        <template #meta>
          <span class="muted tiny tnum">Menampilkan {{ assets.length }} dari {{ total }}</span>
        </template>
      </FilterBar>

      <div class="action-row">
        <div class="row">
          <button class="btn btn-sm" :disabled="!selected.length" @click="printLabels(selected)">
            <Icon name="printer" :size="15" /> Cetak label terpilih ({{ selected.length }})
          </button>
          <button class="btn btn-sm" :disabled="!unlabeledOnPage.length"
                  @click="printLabels(unlabeledOnPage.map(a => a.asset_tag))">
            <Icon name="printer" :size="15" /> Label yang belum tercetak ({{ unlabeledOnPage.length }})
          </button>
          <button class="btn btn-sm" @click="exportCsv">
            <Icon name="download" :size="15" /> CSV
          </button>
          <button class="btn btn-sm" @click="downloadReport">
            <Icon name="file" :size="15" /> Laporan PDF
          </button>
        </div>
      </div>

      <DataTable :columns="assetColumns" :rows="assets" row-key="asset_tag"
                 :loading="loading" :error="err" caption="Daftar aset IT"
                 :page="page" :page-count="pageCount" :total="total" unit="aset"
                 @update:page="goPage" @retry="loadAssets">
        <template #header-select>
          <input type="checkbox" :checked="allSelected" :disabled="!assets.length"
                 aria-label="Pilih semua aset di halaman ini" @change="toggleAll" />
        </template>
        <template #cell-select="{ row }">
          <input type="checkbox" :checked="selected.includes(row.asset_tag)"
                 :aria-label="'Pilih ' + row.asset_tag" @change="toggleOne(row.asset_tag)" />
        </template>
        <template #cell-tag="{ row }">
          <router-link :to="`/it/assets/${row.asset_tag}`" class="mono strong">{{ row.asset_tag }}</router-link>
        </template>
        <template #cell-category="{ row }">
          <span class="cat-cell"><Icon :name="categoryIcon(row.category)" :size="14" /> {{ categoryLabel(row.category) }}</span>
        </template>
        <template #cell-title="{ row }">
          {{ assetTitle(row) }}
          <div v-if="row.serial_number" class="muted tiny">SN {{ row.serial_number }}</div>
        </template>
        <template #cell-status="{ row }">
          <StatusBadge :tone="statusTone(row.status)" :label="STATUS_LABEL[row.status] || row.status" />
        </template>
        <template #cell-cond="{ row }">
          <StatusBadge :tone="condTone(row.cond)" :icon="COND_META[row.cond]?.icon || 'info'"
                       :label="COND_META[row.cond]?.label || row.cond" />
        </template>
        <template #cell-room="{ row }">{{ row.location_room || '—' }}</template>
        <template #cell-pic="{ row }">{{ row.assigned_to || '—' }}</template>
        <template #cell-network="{ row }">
          <span class="tiny">{{ row.hostname || row.ip_address || '—' }}</span>
        </template>
        <template #cell-label="{ row }">
          <StatusBadge v-if="row.label_printed_at" tone="success" label="tercetak"
                       :title="formatDate(row.label_printed_at)" />
          <StatusBadge v-else tone="warning" label="belum" />
        </template>
        <template #cell-actions="{ row }">
          <button class="btn-icon" :aria-label="`Cetak label ${row.asset_tag}`"
                  :title="`Cetak label ${row.asset_tag}`" @click="printSingle(row.asset_tag)">
            <Icon name="printer" :size="16" />
          </button>
        </template>
        <template #empty>
          <EmptyState icon="box" message="Belum ada aset"
                      hint="Tambah manual, impor CSV/XLSX, atau pindai jaringan untuk menemukan kandidat." />
        </template>
      </DataTable>
    </section>

    <!-- ============================== JARINGAN =============================== -->
    <section v-else-if="tab === 'discovery'" id="panel-discovery" class="workspace-section"
             role="tabpanel" aria-labelledby="tab-discovery">
      <!-- Cakupan agen: ukuran keberhasilan rollout, bukan sekadar daftar kandidat -->
      <SectionCard title="Cakupan Agen" icon="users"
                   description="Deployment terkontrol: hanya PC di allowlist (targets.csv) yang menerima agen. Angka di bawah berasal dari laporan agen, bukan perkiraan.">
        <template #actions>
          <button class="btn" :disabled="covLoading" @click="loadCoverage">
            <Icon name="refresh" :size="16" /> Muat ulang
          </button>
          <button class="btn" @click="downloadTargetsCsv">
            <Icon name="download" :size="16" /> Unduh targets.csv
          </button>
          <button class="btn btn-primary" @click="deployHelpOpen = true">
            <Icon name="upload" :size="16" /> Cara Deploy
          </button>
        </template>

        <div v-if="coverage">
          <div class="cov-head">
            <strong>{{ coverage.covered }}/{{ coverage.targets }} PC tercakup</strong>
            <span class="muted tiny tnum">
              {{ covPercent }}% · {{ coverage.missing }} belum ·
              {{ coverage.hosts_stale }} basi · {{ coverage.hosts_failed }} gagal ·
              {{ coverage.hosts_outdated }} versi lama · {{ coverage.discovered_windows }} kandidat Windows
            </span>
          </div>
          <div class="cov-bar" role="progressbar" :aria-label="`Cakupan agen ${covPercent}%`"
               :aria-valuenow="covPercent" aria-valuemin="0" aria-valuemax="100">
            <span :style="{ width: covBarWidth }"></span>
          </div>
          <div v-if="!coverage.targets" class="muted tiny" style="margin-top:8px;">
            Belum ada aset kategori PC/laptop. Tambahkan aset atau adopsi kandidat dulu agar target terhitung.
          </div>
          <details v-if="coverage.missing_hosts?.length" style="margin-top:10px;">
            <summary class="muted tiny" style="cursor:pointer;">
              {{ coverage.missing }} target belum tercakup (menampilkan maks 50)
            </summary>
            <ul class="tiny" style="margin:6px 0 0 18px;line-height:1.6;">
              <li v-for="(m, i) in coverage.missing_hosts" :key="i">
                <span class="mono">{{ m.host || m.ip || '—' }}</span>
                <span class="muted"> · {{ m.ip || '—' }}{{ m.asset_tag ? ' · ' + m.asset_tag : '' }}</span>
              </li>
            </ul>
          </details>
        </div>
        <div v-else class="muted tiny">Memuat ringkasan cakupan…</div>

        <div class="row coverage-filters">
          <input class="input" v-model="agentQuery" aria-label="Cari host agen"
                 placeholder="Cari host / IP / MAC / tag" style="max-width:260px;"
                 @keyup.enter="loadCoverage" />
          <select class="select" v-model="agentStatus" aria-label="Filter status agen"
                  @change="loadCoverage" style="max-width:180px;">
            <option value="">Semua status</option>
            <option value="installed">Terpasang</option>
            <option value="pending">Menunggu</option>
            <option value="failed">Gagal</option>
            <option value="unreachable">Tak terjangkau</option>
            <option value="ignored">Diabaikan</option>
          </select>
          <span class="muted tiny tnum">{{ agentTotal }} host di registry</span>
        </div>

        <DataTable :columns="agentColumns" :rows="agents" row-key="id"
                   :loading="covLoading" caption="Daftar host agen IT">
          <template #cell-host="{ row }">{{ row.hostname || row.host_key }}</template>
          <template #cell-ip="{ row }"><span class="mono tiny">{{ row.ip || '—' }}</span></template>
          <template #cell-mac="{ row }"><span class="mono tiny">{{ row.mac || '—' }}</span></template>
          <template #cell-asset="{ row }"><span class="mono tiny">{{ row.asset_tag || '—' }}</span></template>
          <template #cell-version="{ row }">
            <span class="tiny">{{ row.agent_version || '—' }}</span>
            <StatusBadge v-if="row.outdated" tone="warning" label="lama" style="margin-left:4px;" />
          </template>
          <template #cell-status="{ row }">
            <StatusBadge :tone="agentTone(row.deploy_status)" :label="agentStatusLabel(row.deploy_status)" />
            <StatusBadge v-if="row.is_stale" tone="warning" label="basi" style="margin-left:4px;" />
          </template>
          <template #cell-last_report="{ row }">
            <span class="tiny tnum">
              {{ row.last_report_at || '—' }}
              <span v-if="row.days_since_report !== null && row.days_since_report !== undefined" class="muted">
                ({{ row.days_since_report }} hr)
              </span>
            </span>
          </template>
          <template #cell-method="{ row }"><span class="tiny">{{ row.install_method || '—' }}</span></template>
          <template #empty>
            <EmptyState icon="users" message="Belum ada host yang melapor"
                        hint="Jalankan deploy lewat Cara Deploy; host akan muncul di sini setelah laporan pertama." />
          </template>
        </DataTable>
      </SectionCard>

      <SectionCard title="Sapuan Jaringan" icon="search"
                   description="Kandidat tidak pernah menjadi aset otomatis. Tinjau bukti (port, OUI, hostname) lalu pilih Jadikan Aset atau Abaikan.">
        <div class="row" style="margin-bottom:10px;">
          <button v-if="serverScanAllowed" class="btn btn-primary" :disabled="scanning" @click="triggerScan">
            <Icon :name="scanning ? 'clock' : 'search'" :size="16" />
            {{ scanning ? 'Memindai…' : 'Pindai Jaringan Sekarang' }}
          </button>
          <select class="select" v-model="discState" aria-label="Filter state kandidat"
                  @change="loadDiscovery" style="max-width:160px;">
            <option value="new">Kandidat baru</option>
            <option value="ignored">Diabaikan</option>
            <option value="adopted">Sudah jadi aset</option>
            <option value="all">Semua</option>
          </select>
          <button class="btn" @click="loadDiscovery">
            <Icon name="refresh" :size="16" /> Muat ulang
          </button>
          <span class="muted tiny">
            Agen host: <code>scripts/it_discovery_agent.py</code> · agen WMI: <code>scripts/it_inventory_agent.ps1</code>
          </span>
        </div>

        <div v-if="!serverScanAllowed" class="discovery-agent-guide">
          <strong>Sapuan server hanya untuk cabang {{ serverBranch }}</strong>
          <p class="muted tiny" style="margin:4px 0 8px;">
            Untuk cabang {{ meta.branch || 'ini' }}, pasang agen discovery di PC Linux atau Windows
            yang berada di LAN cabang. Hasil sapuan masuk ke Riwayat Sapuan cabang sesuai konfigurasi
            <code>branch</code> pada agen.
          </p>
          <p class="tiny" style="margin:0 0 4px;">
            <strong>Linux:</strong>
            <code>sudo bash scripts/install_it_discovery_agent.sh --branch {{ meta.branch || 'KODE' }} --subnets &lt;CIDR&gt; --url {{ publicBaseUrl }} --token-file &lt;berkas token&gt;</code>
          </p>
          <p class="tiny" style="margin:0 0 4px;">
            <strong>Windows:</strong>
            <code>.\install_it_discovery_agent.ps1 -Branch {{ meta.branch || 'KODE' }} -Subnets &lt;CIDR&gt; -ApiUrl {{ publicBaseUrl }} -TokenFile &lt;berkas token&gt;</code>
          </p>
          <p class="muted tiny" style="margin:8px 0 0;">
            Jika installer menulis <strong>Python 3 tidak terdeteksi</strong>, pasang Python 3.8 atau
            lebih baru lalu jalankan ulang installer (panduan ada di
            <code>docs/internal/IT_DISCOVERY_AGENT.md</code>). Uji agen dengan opsi
            <code>--dry-run</code>, lalu periksa log agen dan Riwayat Sapuan.
          </p>
        </div>

        <DataTable :columns="candidateColumns" :rows="candidates" row-key="id"
                   :loading="discLoading" caption="Kandidat perangkat jaringan">
          <template #cell-ip="{ row }"><span class="mono">{{ row.ip || '—' }}</span></template>
          <template #cell-mac="{ row }"><span class="mono tiny">{{ row.mac || '—' }}</span></template>
          <template #cell-hostname="{ row }">{{ row.hostname || '—' }}</template>
          <template #cell-vendor="{ row }">{{ row.vendor || '—' }}</template>
          <template #cell-ports="{ row }"><span class="tiny">{{ row.open_ports || '—' }}</span></template>
          <template #cell-suggest="{ row }">{{ categoryLabel(row.category_suggest) }}</template>
          <template #cell-confidence="{ row }">
            <StatusBadge :tone="confidenceTone(row.confidence)"
                         :label="`${Math.round(Number(row.confidence || 0) * 100)}%`" />
            <div v-if="row.reasons?.length" class="muted tiny">{{ row.reasons.join(' · ') }}</div>
          </template>
          <template #cell-last_seen="{ row }">
            <span class="tiny tnum">{{ formatDateTime(row.last_seen) }}</span>
          </template>
          <template #cell-actions="{ row }">
            <div class="row actions-cell">
              <template v-if="row.state === 'new'">
                <button class="btn btn-sm btn-primary" @click="openAdopt(row)">Jadikan Aset</button>
                <button class="btn btn-sm" @click="ignoreCandidate(row)">Abaikan</button>
              </template>
              <StatusBadge v-else tone="neutral" :label="row.state" />
            </div>
          </template>
          <template #empty>
            <EmptyState icon="globe" message="Belum ada kandidat"
                        hint="Jalankan sapuan dari tombol di atas, atau pasang agen host agar hasil otomatis masuk." />
          </template>
        </DataTable>
      </SectionCard>

      <SectionCard title="Riwayat Sapuan" icon="history">
        <EmptyState v-if="!runs.length" icon="history" message="Belum ada sapuan." />
        <ul v-else class="timeline">
          <li v-for="r in runs" :key="r.id">
            <StatusBadge :tone="r.status === 'ok' ? 'success' : (r.status === 'error' ? 'danger' : 'warning')"
                         :label="r.status" />
            <strong class="tnum">#{{ r.id }}</strong> {{ r.method }} · {{ r.subnet || '—' }}
            <span class="muted tnum">ditemukan {{ r.found }}, baru {{ r.new_count }}</span>
            <span class="when tnum">{{ formatDateTime(r.started_at) }}</span>
            <div v-if="r.error" class="muted tiny">{{ r.error }}</div>
          </li>
        </ul>
      </SectionCard>
    </section>

    <!-- =============================== LABEL ================================= -->
    <section v-else-if="tab === 'labels'" id="panel-labels" class="workspace-section"
             role="tabpanel" aria-labelledby="tab-labels">
      <SectionCard title="Cetak Label QR" icon="printer">
        <div class="form-grid">
          <div class="field">
            <label for="label-layout">Layout stiker</label>
            <select id="label-layout" class="select" v-model="labelLayout">
              <option value="a4-24">A4 · 3×8 (24 label 63×35 mm) — standar</option>
              <option value="a4-16">A4 · 2×8 (16 label lebih besar)</option>
              <option value="a4-12">A4 · 2×6 (12 label besar)</option>
            </select>
          </div>
          <div class="field">
            <span class="field-title">Cakupan</span>
            <div class="muted scope-note">
              {{ selected.length ? selected.length + ' aset terpilih' : 'semua aset yang belum pernah dicetak (maks 120)' }}
            </div>
          </div>
        </div>
        <div class="row" style="margin-top:8px;">
          <button class="btn btn-primary" :disabled="labelBusy" @click="printLabels(selected.length ? selected : null)">
            <Icon :name="labelBusy ? 'clock' : 'printer'" :size="16" />
            {{ labelBusy ? 'Membuat PDF…' : 'Unduh PDF Label' }}
          </button>
          <router-link class="btn" to="/it/inventory?tab=assets">Pilih aset dulu</router-link>
        </div>
      </SectionCard>

      <SectionCard title="Prosedur Baku Pelabelan" icon="list">
        <ol class="procedure">
          <li><strong>Data minimum</strong> — kategori, merek/model, nomor seri, ruangan, PIC sudah terisi.</li>
          <li><strong>Cetak</strong> pada stiker vinyl A4 tahan air; gunakan layout 3×8 (24 label) untuk perangkat biasa.</li>
          <li><strong>Uji scan satu label</strong> dengan kamera HP sebelum mencetak banyak.</li>
          <li><strong>Tempel</strong> sesuai jenis perangkat:
            <ul>
              <li>PC desktop: panel depan kanan atas casing (jangan menutup tombol/daya).</li>
              <li>Laptop: alas bawah dekat nomor seri; jangan menutup baut/garansi.</li>
              <li>Monitor: pangkal belakang, menghadap ke bawah.</li>
              <li>Printer: panel depan kanan.</li>
              <li>Switch/router/AP: panel depan kanan; di rack pakai label gantung.</li>
              <li>UPS: panel depan atas. Proyektor/TV: sisi belakang, tidak menutup ventilasi.</li>
              <li>Kabel/adaptor: label mini pada konektor.</li>
            </ul>
          </li>
          <li><strong>Foto perangkat berlabel</strong> lalu unggah lewat detail aset (riwayat tercatat).</li>
          <li><strong>Cetak ulang</strong> wajib mengisi alasan; cabut label lama agar tidak ganda.</li>
        </ol>
        <p class="muted tiny">Isi QR: URL publik aplikasi menuju detail aset. Bila perangkat tanpa akses internet, tag tetap bisa dicari manual di halaman Scan.</p>
      </SectionCard>
    </section>

    <!-- ============================ STOK OPNAME ============================== -->
    <section v-else-if="tab === 'stocktake'" id="panel-stocktake" class="workspace-section"
             role="tabpanel" aria-labelledby="tab-stocktake">
      <SectionCard title="Mulai Sesi Stok Opname" icon="archive">
        <div class="row">
          <input class="input" v-model="stRoom" aria-label="Ruangan stok opname"
                 placeholder="Ruangan (kosongkan = semua aset cabang)" style="max-width:340px;" />
          <button class="btn btn-primary" :disabled="stBusy" @click="startStocktake">
            <Icon name="check-circle" :size="16" /> Mulai Sesi
          </button>
        </div>
        <p class="muted tiny" style="margin-top:8px;">Setiap aset pada ruangan otomatis masuk daftar perkiraan; scan QR di halaman Scan (atau pilih sesi) menandai ditemukan.</p>
      </SectionCard>

      <SectionCard v-if="stDetail" icon="archive"
                   :title="`Sesi #${stDetail.session.id} — ${stDetail.session.location_room || 'Semua ruangan'}`">
        <template #actions>
          <StatusBadge tone="success" icon="check-circle" :label="`${stFound} ditemukan`" />
          <StatusBadge tone="danger" icon="alert-triangle" :label="`${stMissing} belum`" />
          <button class="btn btn-sm" @click="stDetail = null">Tutup tampilan</button>
          <button v-if="!stDetail.session.closed_at" class="btn btn-sm btn-danger" @click="closeStocktake">Akhiri Sesi</button>
        </template>
        <DataTable :columns="stockItemColumns" :rows="stDetail.items || []" row-key="id"
                   caption="Aset dalam sesi stok opname">
          <template #cell-tag="{ row }"><span class="mono">{{ row.asset_tag }}</span></template>
          <template #cell-category="{ row }">{{ categoryLabel(row.category) }}</template>
          <template #cell-title="{ row }">{{ assetTitle(row) }}</template>
          <template #cell-room="{ row }">{{ row.location_room || '—' }}</template>
          <template #cell-result="{ row }">
            <StatusBadge :tone="row.result === 'found' ? 'success' : 'danger'" :label="row.result" />
          </template>
          <template #cell-scanned="{ row }">
            <span class="tiny tnum">{{ row.result === 'found' ? formatDateTime(row.scanned_at) : '—' }}</span>
          </template>
        </DataTable>
      </SectionCard>

      <SectionCard title="Riwayat Sesi" icon="history">
        <EmptyState v-if="!stSessions.length" icon="archive" message="Belum ada sesi stok opname" />
        <DataTable v-else :columns="stockSessionColumns" :rows="stSessions" row-key="id"
                   caption="Riwayat sesi stok opname">
          <template #cell-id="{ row }"><span class="tnum">#{{ row.id }}</span></template>
          <template #cell-room="{ row }">{{ row.location_room || 'Semua ruangan' }}</template>
          <template #cell-started_by="{ row }">{{ row.started_by }}</template>
          <template #cell-started="{ row }"><span class="tiny tnum">{{ formatDateTime(row.started_at) }}</span></template>
          <template #cell-closed="{ row }">
            <span class="tiny tnum">{{ row.closed_at ? formatDateTime(row.closed_at) : '—' }}</span>
          </template>
          <template #cell-found="{ row }"><span class="tnum">{{ row.total_found }} / {{ row.total_expected }}</span></template>
          <template #cell-actions="{ row }">
            <button class="btn btn-sm" @click="openStocktake(row.id)">Lihat</button>
          </template>
        </DataTable>
      </SectionCard>
    </section>

    <!-- ============================== MODAL TAMBAH =========================== -->
    <Modal v-if="addModal" title="Tambah Aset IT" wide @close="addModal = false">
      <div class="form-grid">
        <div class="field">
          <label for="add-category">Kategori <span class="req">*</span></label>
          <select id="add-category" class="select" v-model="addForm.category">
            <option v-for="c in meta.categories" :key="c.code" :value="c.code">{{ c.label }}</option>
          </select>
        </div>
        <div class="field"><label for="add-brand">Merek</label><input id="add-brand" class="input" v-model="addForm.brand" placeholder="cth: Dell" /></div>
        <div class="field"><label for="add-model">Model</label><input id="add-model" class="input" v-model="addForm.model" placeholder="cth: OptiPlex 7080" /></div>
        <div class="field"><label for="add-serial">Nomor Seri</label><input id="add-serial" class="input" v-model="addForm.serial_number" placeholder="SN perangkat" /></div>
        <div class="field">
          <label for="add-status">Status</label>
          <select id="add-status" class="select" v-model="addForm.status">
            <option v-for="s in meta.statuses" :key="s" :value="s">{{ STATUS_LABEL[s] || s }}</option>
          </select>
        </div>
        <div class="field">
          <label for="add-cond">Kondisi</label>
          <select id="add-cond" class="select" v-model="addForm.cond">
            <option v-for="c in meta.conditions" :key="c" :value="c">{{ COND_META[c]?.label || c }}</option>
          </select>
        </div>
        <div class="field"><label for="add-room">Ruangan</label><input id="add-room" class="input" v-model="addForm.location_room" placeholder="cth: Lantai 2 - Trading" /></div>
        <div class="field"><label for="add-location">Detail Lokasi</label><input id="add-location" class="input" v-model="addForm.location_detail" placeholder="cth: Meja TRD02" /></div>
        <div class="field"><label for="add-pic">PIC / Pemakai</label><input id="add-pic" class="input" v-model="addForm.assigned_to" placeholder="Nama karyawan" /></div>
        <div class="field"><label for="add-vendor">Vendor / Toko</label><input id="add-vendor" class="input" v-model="addForm.vendor" /></div>
        <div class="field"><label for="add-purchase-date">Tanggal Beli</label><input id="add-purchase-date" class="input" type="date" v-model="addForm.purchase_date" /></div>
        <div class="field"><label for="add-price">Harga Beli (Rp)</label><input id="add-price" class="input" type="number" min="0" v-model="addForm.purchase_price" /></div>
        <div class="field"><label for="add-warranty">Garansi Sampai</label><input id="add-warranty" class="input" type="date" v-model="addForm.warranty_until" /></div>
        <div class="field"><label for="add-hostname">Hostname</label><input id="add-hostname" class="input" v-model="addForm.hostname" placeholder="cth: PC-TRD02" /></div>
        <div class="field"><label for="add-ip">IP Address</label><input id="add-ip" class="input" v-model="addForm.ip_address" placeholder="192.168.2.10" /></div>
        <div class="field"><label for="add-mac">MAC Address</label><input id="add-mac" class="input" v-model="addForm.mac_address" placeholder="AA:BB:CC:DD:EE:FF" /></div>
        <div class="field"><label for="add-os">OS</label><input id="add-os" class="input" v-model="addForm.os_name" placeholder="cth: Windows 11 Pro" /></div>
      </div>
      <div class="field"><label for="add-notes">Catatan</label><textarea id="add-notes" class="textarea" rows="2" v-model="addForm.notes"></textarea></div>
      <p class="muted tiny">Tag inventaris dibuat otomatis: <code>{{ meta.branch }}-IT-{{ (addForm.category || 'pc').toUpperCase() }}-0001</code> dst.</p>
      <div class="row" style="justify-content:flex-end;margin-top:10px;">
        <button class="btn" @click="addModal = false">Batal</button>
        <button class="btn btn-primary" :disabled="saving" @click="saveAsset">
          <Icon name="save" :size="16" /> {{ saving ? 'Menyimpan…' : 'Simpan Aset' }}
        </button>
      </div>
    </Modal>

    <!-- =============================== MODAL IMPOR =========================== -->
    <Modal v-if="importModal" title="Impor Massal Aset" wide @close="importModal = false">
      <p class="muted" style="font-size:12px;">
        Unggah CSV atau XLSX. Kolom yang dikenali: <code>kategori, merek, model, serial, status, kondisi,
        ruangan, detail_lokasi, pic, hostname, ip, mac, os, tanggal_beli, garansi, harga, vendor, catatan</code>.
        Kolom <code>asset_tag</code> opsional — kosong berarti dibuat otomatis.
      </p>
      <div class="field">
        <label for="import-file">Berkas</label>
        <input id="import-file" class="input" type="file" accept=".csv,.xlsx,.xlsm"
               @change="e => { importFile = e.target.files[0]; importPreview = null }" />
      </div>
      <div v-if="importPreview" style="margin-top:10px;">
        <div class="row" style="margin-bottom:8px;">
          <StatusBadge tone="success" :label="`${importPreview.valid.length} baris siap`" />
          <StatusBadge tone="danger" :label="`${importPreview.errors.length} error`" />
          <span class="muted tnum">dari {{ importPreview.total }} baris</span>
        </div>
        <div v-if="importPreview.errors.length" class="table-wrap" style="max-height:180px;">
          <table class="tbl">
            <caption class="sr-only">Kesalahan baris impor</caption>
            <thead>
              <tr><th scope="col">Baris</th><th scope="col">Masalah</th></tr>
            </thead>
            <tbody>
              <tr v-for="e in importPreview.errors" :key="e.row">
                <td class="tnum">{{ e.row }}</td><td>{{ e.msg }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <details style="margin-top:8px;">
          <summary class="muted tiny">Lihat contoh baris valid</summary>
          <pre class="tiny" style="overflow:auto;max-height:160px;">{{ JSON.stringify(importPreview.valid.slice(0, 5), null, 2) }}</pre>
        </details>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="importModal = false">Batal</button>
        <button class="btn" :disabled="importBusy || !importFile" @click="postImport(false)">
          <Icon name="search" :size="15" /> Pratinjau
        </button>
        <button class="btn btn-primary" :disabled="importBusy || !importPreview || !importPreview.valid.length" @click="postImport(true)">
          <Icon name="check-circle" :size="15" /> Impor {{ importPreview?.valid.length || 0 }} baris
        </button>
      </div>
    </Modal>

    <!-- =============================== MODAL ADOPSI ========================= -->
    <Modal v-if="adopting" :title="`Jadikan Aset — ${adopting.ip || adopting.mac}`" @close="adopting = null">
      <p class="muted" style="font-size:12px;">
        {{ adopting.hostname || 'tanpa hostname' }} · {{ adopting.vendor || 'vendor tidak dikenal' }}
        · port {{ adopting.open_ports || '—' }}
      </p>
      <div v-if="adopting.reasons?.length" class="muted tiny" style="margin-bottom:10px;">Bukti: {{ adopting.reasons.join(' · ') }}</div>
      <div class="form-grid">
        <div class="field">
          <label for="adopt-category">Kategori</label>
          <select id="adopt-category" class="select" v-model="adoptForm.category">
            <option v-for="c in meta.categories" :key="c.code" :value="c.code">{{ c.label }}</option>
          </select>
        </div>
        <div class="field"><label for="adopt-brand">Merek</label><input id="adopt-brand" class="input" v-model="adoptForm.brand" /></div>
        <div class="field"><label for="adopt-model">Model</label><input id="adopt-model" class="input" v-model="adoptForm.model" /></div>
        <div class="field"><label for="adopt-room">Ruangan</label><input id="adopt-room" class="input" v-model="adoptForm.location_room" /></div>
        <div class="field"><label for="adopt-pic">PIC</label><input id="adopt-pic" class="input" v-model="adoptForm.assigned_to" /></div>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:10px;">
        <button class="btn" @click="adopting = null">Batal</button>
        <button class="btn btn-primary" @click="confirmAdopt">Buat Aset</button>
      </div>
    </Modal>

    <Modal v-if="deployHelpOpen" title="Deploy Agen Terkontrol" wide @close="deployHelpOpen = false">
      <ol class="procedure" style="margin-top:0;">
        <li>
          <strong>Unduh allowlist</strong> — tombol <em>Unduh targets.csv</em>. Isinya hanya PC yang sudah
          dikenal (kandidat Windows + aset PC/laptop). Tinjau dan hapus baris yang tidak berhak; jangan
          menambahkan rentang atau subnet.
        </li>
        <li>
          <strong>Siapkan PC operator (Windows)</strong> — letakkan <code>scripts/deploy_it_agent.ps1</code>
          dan <code>scripts/it_inventory_agent.ps1</code> dalam satu folder.
        </li>
        <li>
          <strong>Uji rencana</strong> (tidak membuka koneksi, tidak butuh token):
          <pre class="cmd">{{ deployCommand }}</pre>
        </li>
        <li>
          <strong>Jalankan</strong> tanpa <code>-DryRun</code>, dengan kredensial admin WinRM:
          <pre class="cmd">{{ deployCommand.replace(' -DryRun', '') }} -Credential (Get-Credential)</pre>
        </li>
        <li>
          <strong>Token</strong> diminta secara tersembunyi; nilainya <code>IT_DISCOVERY_TOKEN</code> di
          <code>.env</code>. Jangan menempelkan token ke chat, email, atau tiket.
        </li>
      </ol>
      <p class="muted tiny">
        Batas bawaan 25 PC per eksekusi. Skrip menolak baris CIDR/rentang/wildcard dan tidak punya opsi
        “semua host”. PC yang tergabung domain sebaiknya memakai GPO/Intune; WinRM hanya untuk
        workgroup/standalone.
      </p>
      <div class="row" style="justify-content:flex-end;margin-top:10px;">
        <button class="btn" @click="deployHelpOpen = false">Tutup</button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.it-inv { display: flex; flex-direction: column; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.strong { font-weight: 700; }
.tiny { font-size: 11px; }
.action-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.cat-cell { display: inline-flex; align-items: center; gap: 6px; }
.actions-cell { justify-content: flex-end; gap: 6px; flex-wrap: nowrap; }
.coverage-filters { margin-top: 12px; gap: 8px; }
.scope-note { font-size: 12px; }
.field-title { font-size: 11px; font-weight: 600; color: var(--text-2); }
.timeline { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.timeline li { display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap; font-size: 12.5px; padding-bottom: 8px; border-bottom: 1px dashed var(--border); }
.timeline li:last-child { border-bottom: none; }
.timeline .when { margin-left: auto; color: var(--text-3); font-size: 11px; }
.procedure { font-size: 13px; line-height: 1.7; padding-left: 18px; }
.procedure ul { margin-top: 4px; }
.cov-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.cov-bar { height: 10px; border-radius: 999px; background: var(--surface-2); overflow: hidden; margin-top: 6px; }
.cov-bar span { display: block; height: 100%; background: var(--success); transition: width .3s ease; }
.cmd { background: var(--surface-2); border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; font-size: 12px; white-space: pre-wrap; word-break: break-all; margin: 6px 0; }
.discovery-agent-guide { border: 1px solid var(--border); border-radius: 8px; background: var(--surface-2); padding: 10px 12px; margin-bottom: 12px; }
.discovery-agent-guide code { word-break: break-word; }
</style>
