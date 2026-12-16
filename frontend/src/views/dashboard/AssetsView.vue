<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../../api'
import StatCard from '../../components/StatCard.vue'
import Modal from '../../components/Modal.vue'
import ConfirmDialog from '../../components/ConfirmDialog.vue'
import PageHeader from '../../components/PageHeader.vue'
import TabsNav from '../../components/TabsNav.vue'
import SectionCard from '../../components/SectionCard.vue'
import FilterBar from '../../components/FilterBar.vue'
import DataTable from '../../components/DataTable.vue'
import RowMenu from '../../components/RowMenu.vue'
import StatusBadge from '../../components/StatusBadge.vue'
import Icon from '../../components/Icon.vue'

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const tab = ref('ac') // ac | vehicles | recommendations | components
const summary = ref(null)
const summaryErr = ref('')
const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgOk = ref(true)

function notify(text, ok = true) {
  msg.value = text
  msgOk.value = ok
}

// Filter
const f = ref({ search: '', status: '' })

// ---- Data tab ----
const acList = ref([])
const vehList = ref([])
const recList = ref([])
const compList = ref([])

async function loadSummary() {
  summaryErr.value = ''
  try {
    summary.value = await api('/api/assets/summary')
  } catch {
    summary.value = null
    summaryErr.value = 'Ringkasan gagal dimuat. Angka ringkas dan rekomendasi mendesak belum tersedia.'
  }
}

async function loadTab() {
  loading.value = true; err.value = ''
  try {
    if (tab.value === 'ac') {
      acList.value = (await api('/api/assets/ac', { params: { ...f.value } })).data || []
    } else if (tab.value === 'vehicles') {
      vehList.value = (await api('/api/assets/vehicles')).data || []
    } else if (tab.value === 'recommendations') {
      recList.value = (await api('/api/assets/recommendations')).data || []
    } else {
      compList.value = (await api('/api/assets/components')).data || []
    }
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

function switchTab(t) {
  tab.value = t; f.value = { search: '', status: '' }; loadTab()
}

function resetAcFilter() {
  f.value = { search: '', status: '' }
  loadTab()
}

// ---- Modal AC ----
const acModal = ref(false)
const acForm = ref({})
function openAcModal(a) {
  acModal.value = true
  acForm.value = a ? { ...a } : { asset_id: '', merk: '', tipe: '', kapasitas: '', lokasi: '', refrigerant: '', status: 'Aktif', installation_date: '', warranty_until: '', last_maintenance: '' }
}
async function saveAc() {
  try {
    const body = { ...acForm.value }
    if (acForm.value.id) {
      await api(`/api/assets/ac/${encodeURIComponent(acForm.value.asset_id)}`, { method: 'PATCH', body })
    } else {
      await api('/api/assets/ac', { method: 'POST', body })
    }
    notify('Data AC disimpan')
    acModal.value = false; loadTab(); loadSummary()
  } catch (e) { notify(e.message, false) }
}
async function delAc(a) {
  if (!(await ask(`Hapus AC ${a.asset_id} beserta seluruh log servisnya?`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    const r = await api(`/api/assets/ac/${encodeURIComponent(a.asset_id)}`, { method: 'DELETE' })
    notify(r.msg || 'Dihapus'); loadTab(); loadSummary()
  } catch (e) { notify(e.message, false) }
}

// ---- Modal Log Servis AC ----
const acLogModal = ref(false)
const acLogTarget = ref(null)
const acLogList = ref([])
const acLogForm = ref({})
async function openAcLog(a) {
  acLogTarget.value = a
  acLogForm.value = { tanggal: new Date().toISOString().slice(0, 10), teknisi: '', v_supply: '', amp_kompresor: '', low_p: '', high_p: '', temp_ret: '', temp_sup: '', temp_outdoor: '', delta_t: '', drainage: '', test_run: '', sparepart_cost: '', catatan: '', next_service_date: '' }
  acLogList.value = (await api(`/api/assets/ac/${encodeURIComponent(a.asset_id)}/logs`)).data || []
  acLogModal.value = true
}
async function saveAcLog() {
  try {
    const r = await api(`/api/assets/ac/${encodeURIComponent(acLogTarget.value.asset_id)}/logs`, { method: 'POST', body: acLogForm.value })
    notify((r.msg || 'Log tercatat') + (r.health_score != null ? ` (health: ${r.health_score}/100)` : ''))
    openAcLog(acLogTarget.value) // reload list
  } catch (e) { notify(e.message, false) }
}
async function delAcLog(log) {
  if (!(await ask('Hapus log servis ini?', { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    await api(`/api/assets/ac-logs/${log.id}`, { method: 'DELETE' })
    openAcLog(acLogTarget.value)
  } catch (e) { notify(e.message, false) }
}

// ---- Modal Kendaraan ----
const vehModal = ref(false)
const vehForm = ref({})
function openVehModal(v) {
  vehModal.value = true
  vehForm.value = v ? { ...v } : { nopol: '', vehicle_type: '', brand: 'Toyota', model: '', year: '', color: '', fuel_type: 'Bensin', status: 'Aktif', last_odometer: 0 }
}
async function saveVeh() {
  try {
    const body = { ...vehForm.value }
    if (vehForm.value.id) {
      await api(`/api/assets/vehicles/${vehForm.value.id}`, { method: 'PATCH', body })
    } else {
      await api('/api/assets/vehicles', { method: 'POST', body })
    }
    notify('Data kendaraan disimpan')
    vehModal.value = false; loadTab(); loadSummary()
  } catch (e) { notify(e.message, false) }
}
async function delVeh(v) {
  if (!(await ask(`Hapus kendaraan ${v.nopol} beserta seluruh log servisnya?`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    const r = await api(`/api/assets/vehicles/${v.id}`, { method: 'DELETE' })
    notify(r.msg || 'Dihapus'); loadTab(); loadSummary()
  } catch (e) { notify(e.message, false) }
}

// ---- Modal Log Servis Kendaraan ----
const vehSvcModal = ref(false)
const vehSvcTarget = ref(null)
const vehSvcList = ref([])
const vehSvcForm = ref({})
async function openVehSvc(v) {
  vehSvcTarget.value = v
  vehSvcForm.value = { service_date: new Date().toISOString().slice(0, 10), odometer: v.last_odometer || 0, service_type: 'Servis Rutin', component_name: '', cost: '', mechanic_name: '', parts_replaced: '', invoice_number: '', notes: '' }
  vehSvcList.value = (await api(`/api/assets/vehicles/${v.id}/services`)).data || []
  vehSvcModal.value = true
}
async function saveVehSvc() {
  try {
    const r = await api(`/api/assets/vehicles/${vehSvcTarget.value.id}/services`, { method: 'POST', body: vehSvcForm.value })
    notify(r.msg || 'Log tercatat')
    openVehSvc(vehSvcTarget.value); loadTab()
  } catch (e) { notify(e.message, false) }
}
async function delVehSvc(svc) {
  if (!(await ask('Hapus log servis ini?', { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    await api(`/api/assets/vehicle-services/${svc.id}`, { method: 'DELETE' })
    openVehSvc(vehSvcTarget.value); loadTab()
  } catch (e) { notify(e.message, false) }
}

// ---- Rekomendasi ----
async function refreshRecs() {
  busy.value = true
  try {
    const r = await api('/api/assets/recommendations/refresh', { method: 'POST' })
    notify(r.msg || 'Rekomendasi diperbarui'); loadTab(); loadSummary()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}
async function setRecStatus(rec, status) {
  try {
    await api(`/api/assets/recommendations/${rec.id}`, { method: 'PATCH', body: { status } })
    loadTab()
  } catch (e) { notify(e.message, false) }
}

// ---- Komponen ----
const compModal = ref(false)
const compForm = ref({})
function openCompModal(c) {
  compModal.value = true
  compForm.value = c ? { ...c } : { component_name: '', standard_life_km: '', standard_life_months: '', category: '', priority: 1, estimated_cost: '', is_active: true }
}
async function saveComp() {
  try {
    const body = { ...compForm.value }
    if (compForm.value.id) {
      await api(`/api/assets/components/${compForm.value.id}`, { method: 'PATCH', body })
    } else {
      await api('/api/assets/components', { method: 'POST', body })
    }
    notify('Komponen disimpan'); compModal.value = false; loadTab()
  } catch (e) { notify(e.message, false) }
}

// ---- PDF ----
function reportUrl(kind) {
  return `/api/assets/report?kind=${kind}`
}

const busy = ref(false)

const tabs = computed(() => [
  { key: 'ac', label: 'AC', icon: 'wrench', count: acList.value.length },
  { key: 'vehicles', label: 'Kendaraan', icon: 'car', count: vehList.value.length },
  {
    key: 'recommendations',
    label: 'Rekomendasi',
    icon: 'chart',
    badge: summary.value?.pending ?? recList.value.filter((r) => r.status === 'Pending').length,
  },
  { key: 'components', label: 'Komponen', icon: 'box', count: compList.value.length },
])

const AC_COLUMNS = [
  { key: 'asset_id', label: 'Asset ID' },
  { key: 'merk', label: 'Merk / Tipe' },
  { key: 'kapasitas', label: 'Kapasitas' },
  { key: 'lokasi', label: 'Lokasi' },
  { key: 'last_maintenance', label: 'Servis Terakhir' },
  { key: 'health', label: 'Health' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Aksi', width: '170px' },
]

const VEHICLE_COLUMNS = [
  { key: 'nopol', label: 'Nopol' },
  { key: 'vehicle_type', label: 'Tipe' },
  { key: 'model', label: 'Merk / Model' },
  { key: 'year', label: 'Tahun' },
  { key: 'odometer', label: 'Odometer' },
  { key: 'last_service', label: 'Servis Terakhir' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Aksi', width: '170px' },
]

const REC_COLUMNS = [
  { key: 'priority', label: 'Prioritas' },
  { key: 'asset_ref', label: 'Aset' },
  { key: 'actions', label: 'Tindakan' },
  { key: 'urgency_days', label: 'Batas (hari)' },
  { key: 'status', label: 'Status' },
  { key: 'row_actions', label: 'Aksi' },
]

const COMP_COLUMNS = [
  { key: 'component_name', label: 'Komponen' },
  { key: 'category', label: 'Kategori' },
  { key: 'life', label: 'Umur Standar' },
  { key: 'estimated_cost', label: 'Estimasi Biaya' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Aksi' },
]

const STATUS_TONE = { Aktif: 'success', Rusak: 'danger', Maintenance: 'warning', Nonaktif: 'neutral' }
const statusTone = (s) => STATUS_TONE[s] || 'neutral'
const healthTone = (score) => (score >= 70 ? 'success' : score >= 50 ? 'warning' : 'danger')
const healthLabel = (score) => (score >= 70 ? 'Sehat' : score >= 50 ? 'Perlu servis' : 'Kritis')
const REC_TONE = { Kritis: 'danger', Tinggi: 'warning', Sedang: 'warning', Rutin: 'neutral' }
const recTone = (p) => REC_TONE[p] || 'neutral'
const recStatusTone = (s) => (s === 'Pending' ? 'warning' : s === 'Selesai' ? 'success' : 'neutral')
const fmtMoney = (v) => v ? 'Rp ' + Number(v).toLocaleString('id-ID') : '—'
const fmtDate = (v) => v ? String(v).slice(0, 10) : '—'

onMounted(() => { loadSummary(); loadTab() })
</script>

<template>
  <div>
    <PageHeader icon="wrench" title="Aset & Pemeliharaan" subtitle="Pemeliharaan unit AC kantor & kendaraan — data hasil migrasi dari sistem aset lama.">
      <StatusBadge v-if="summary" tone="info"
                   :label="`${summary.ac_total} AC · ${summary.vehicle_total} kendaraan`" />
      <StatusBadge v-if="summary && summary.urgent" tone="danger" icon="alert-triangle"
                   :label="`${summary.urgent} rekomendasi mendesak`" />
      <RowMenu v-if="tab === 'ac' || tab === 'vehicles'" label="Ekspor laporan">
        <a class="row-menu-item" :href="reportUrl(tab === 'ac' ? 'ac' : 'vehicle')" target="_blank" rel="noopener">
          Ekspor PDF
        </a>
      </RowMenu>
      <button v-if="tab === 'ac'" class="btn btn-primary" @click="openAcModal(null)">
        <Icon name="plus" :size="14" /> Tambah AC
      </button>
      <button v-else-if="tab === 'vehicles'" class="btn btn-primary" @click="openVehModal(null)">
        <Icon name="plus" :size="14" /> Tambah kendaraan
      </button>
      <button v-else-if="tab === 'recommendations'" class="btn btn-primary" :disabled="busy" @click="refreshRecs">
        <Icon name="refresh" :size="14" /> {{ busy ? 'Memperbarui…' : 'Perbarui rekomendasi' }}
      </button>
      <button v-else class="btn btn-primary" @click="openCompModal(null)">
        <Icon name="plus" :size="14" /> Tambah komponen
      </button>
    </PageHeader>

    <TabsNav :items="tabs" :model-value="tab" aria-label="Modul aset dan pemeliharaan"
             @update:model-value="switchTab" />

    <div v-if="summaryErr" class="alert alert-error" role="status"
         style="margin-bottom:16px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
      <span style="flex:1;">{{ summaryErr }}</span>
      <button class="btn btn-sm" @click="loadSummary">Coba lagi</button>
    </div>

    <div v-if="msg" class="alert" :class="msgOk ? 'alert-success' : 'alert-error'"
         style="margin-bottom:16px;" role="status" aria-live="polite">{{ msg }}</div>

    <!-- ============ TAB AC ============ -->
    <section v-if="tab === 'ac'" id="panel-ac" role="tabpanel" aria-labelledby="tab-ac">
      <div class="stat-grid" style="margin-bottom:16px;" v-if="summary">
        <StatCard icon="wrench" label="Total unit AC" :value="summary.ac_total" color="#0891b2" />
        <StatCard icon="check-circle" label="Aktif" :value="summary.ac_aktif" color="#059669" />
        <StatCard icon="alert-triangle" label="Rusak / maintenance" :value="summary.ac_total - summary.ac_aktif" color="#dc2626" />
        <StatCard icon="chart" label="Rekomendasi tertunda" :value="summary.pending" color="#d97706" />
      </div>
      <FilterBar :result-count="acList.length" unit="unit AC" show-reset @reset="resetAcFilter">
        <label class="filter-field" style="flex:1;min-width:200px;">
          <span class="filter-label">Cari (ID/merk/lokasi)</span>
          <input class="input" v-model="f.search" placeholder="cth: AC-01 atau Lounge…" @keyup.enter="loadTab" />
        </label>
        <label class="filter-field" style="min-width:140px;">
          <span class="filter-label">Status</span>
          <select class="select" v-model="f.status" @change="loadTab">
            <option value="">Semua</option>
            <option v-for="s in ['Aktif','Rusak','Maintenance','Nonaktif']" :key="s" :value="s">{{ s }}</option>
          </select>
        </label>
        <button class="btn btn-sm" @click="loadTab">Terapkan</button>
      </FilterBar>
      <div class="card">
        <DataTable :columns="AC_COLUMNS" :rows="acList" row-key="asset_id"
                   :loading="loading" :error="err" loading-label="Memuat aset & pemeliharaan…"
                   caption="Daftar unit AC" empty-text="Belum ada unit AC dengan filter ini."
                   @retry="loadTab">
          <template #cell-asset_id="{ row: a }"><b>{{ a.asset_id }}</b></template>
          <template #cell-merk="{ row: a }">{{ a.merk }} · {{ a.tipe || '—' }}</template>
          <template #cell-kapasitas="{ row: a }">{{ a.kapasitas || '—' }}</template>
          <template #cell-last_maintenance="{ row: a }">
            <span class="muted tnum">{{ fmtDate(a.last_maintenance) }}</span>
          </template>
          <template #cell-health="{ row: a }">
            <StatusBadge v-if="a.last_log && a.last_log.health_score != null"
                         :tone="healthTone(a.last_log.health_score)"
                         :label="`${a.last_log.health_score} · ${healthLabel(a.last_log.health_score)}`" />
            <span v-else class="muted">—</span>
          </template>
          <template #cell-status="{ row: a }">
            <StatusBadge :tone="statusTone(a.status)" :label="a.status" />
          </template>
          <template #cell-actions="{ row: a }">
            <span class="row-actions">
              <button class="btn btn-sm" @click="openAcLog(a)">Log servis</button>
              <RowMenu label="Aksi lain unit AC">
                <button class="row-menu-item" type="button" @click="openAcModal(a)">
                  <Icon name="edit" :size="14" /> Edit
                </button>
                <button class="row-menu-item danger" type="button" @click="delAc(a)">
                  <Icon name="trash" :size="14" /> Hapus
                </button>
              </RowMenu>
            </span>
          </template>
        </DataTable>
      </div>
    </section>

    <!-- ============ TAB KENDARAAN ============ -->
    <section v-else-if="tab === 'vehicles'" id="panel-vehicles" role="tabpanel" aria-labelledby="tab-vehicles">
      <div class="stat-grid" style="margin-bottom:16px;" v-if="summary">
        <StatCard icon="car" label="Total kendaraan" :value="summary.vehicle_total" color="#2563eb" />
        <StatCard icon="check-circle" label="Aktif" :value="summary.vehicle_aktif" color="#059669" />
        <StatCard icon="wrench" label="Tidak aktif" :value="summary.vehicle_total - summary.vehicle_aktif" color="#dc2626" />
        <StatCard icon="chart" label="Rekomendasi tertunda" :value="summary.pending" color="#d97706" />
      </div>
      <div class="card">
        <DataTable :columns="VEHICLE_COLUMNS" :rows="vehList" row-key="id"
                   :loading="loading" :error="err" loading-label="Memuat aset & pemeliharaan…"
                   caption="Daftar kendaraan" empty-text="Belum ada kendaraan terdaftar."
                   @retry="loadTab">
          <template #cell-nopol="{ row: v }"><b>{{ v.nopol }}</b></template>
          <template #cell-vehicle_type="{ row: v }">{{ v.vehicle_type || '—' }}</template>
          <template #cell-model="{ row: v }">{{ v.brand || '—' }} {{ v.model || '' }}</template>
          <template #cell-year="{ row: v }">{{ v.year || '—' }}</template>
          <template #cell-odometer="{ row: v }">
            <span class="tnum">{{ Number(v.last_odometer || 0).toLocaleString('id-ID') }} km</span>
          </template>
          <template #cell-last_service="{ row: v }">
            <span class="muted">{{ fmtDate(v.last_service?.service_date) }} · {{ v.last_service?.component_name || '—' }}</span>
          </template>
          <template #cell-status="{ row: v }">
            <StatusBadge :tone="statusTone(v.status)" :label="v.status" />
          </template>
          <template #cell-actions="{ row: v }">
            <span class="row-actions">
              <button class="btn btn-sm" @click="openVehSvc(v)">Log servis</button>
              <RowMenu label="Aksi lain kendaraan">
                <button class="row-menu-item" type="button" @click="openVehModal(v)">
                  <Icon name="edit" :size="14" /> Edit
                </button>
                <button class="row-menu-item danger" type="button" @click="delVeh(v)">
                  <Icon name="trash" :size="14" /> Hapus
                </button>
              </RowMenu>
            </span>
          </template>
        </DataTable>
      </div>
    </section>

    <!-- ============ TAB REKOMENDASI ============ -->
    <section v-else-if="tab === 'recommendations'" id="panel-recommendations" role="tabpanel" aria-labelledby="tab-recommendations">
      <SectionCard title="Rekomendasi otomatis" icon="chart"
                   description="Aturan pemeliharaan: AC yang sudah lebih dari 90 hari tanpa servis, health score rendah, dan komponen kendaraan yang melewati umur pakai (km/bulan).">
        <DataTable :columns="REC_COLUMNS" :rows="recList" row-key="id"
                   :loading="loading" :error="err" loading-label="Memuat aset & pemeliharaan…"
                   caption="Daftar rekomendasi pemeliharaan"
                   empty-text="Belum ada rekomendasi. Klik Perbarui rekomendasi."
                   @retry="loadTab">
          <template #cell-priority="{ row: r }">
            <StatusBadge :tone="recTone(r.priority)" :label="r.priority" />
          </template>
          <template #cell-actions="{ row: r }">{{ r.actions }}</template>
          <template #cell-urgency_days="{ row: r }"><span class="tnum">{{ r.urgency_days }}</span></template>
          <template #cell-status="{ row: r }">
            <StatusBadge :tone="recStatusTone(r.status)" :label="r.status" />
          </template>
          <template #cell-row_actions="{ row: r }">
            <span class="row-actions">
              <button v-if="r.status === 'Pending'" class="btn btn-sm" @click="setRecStatus(r, 'Selesai')">Selesai</button>
              <RowMenu label="Aksi lain rekomendasi">
                <button v-if="r.status === 'Pending'" class="row-menu-item" type="button"
                        @click="setRecStatus(r, 'Dibatalkan')">Batalkan</button>
                <button v-else class="row-menu-item" type="button"
                        @click="setRecStatus(r, 'Pending')">Kembalikan ke pending</button>
              </RowMenu>
            </span>
          </template>
        </DataTable>
      </SectionCard>
    </section>

    <!-- ============ TAB KOMPONEN ============ -->
    <section v-else id="panel-components" role="tabpanel" aria-labelledby="tab-components">
      <div class="card">
        <DataTable :columns="COMP_COLUMNS" :rows="compList" row-key="id"
                   :loading="loading" :error="err" loading-label="Memuat aset & pemeliharaan…"
                   caption="Daftar komponen kendaraan" empty-text="Belum ada komponen."
                   @retry="loadTab">
          <template #cell-component_name="{ row: c }"><b>{{ c.component_name }}</b></template>
          <template #cell-category="{ row: c }">{{ c.category || '—' }}</template>
          <template #cell-life="{ row: c }">
            {{ c.standard_life_km ? c.standard_life_km.toLocaleString('id-ID') + ' km' : '—' }} / {{ c.standard_life_months || '—' }} bln
          </template>
          <template #cell-estimated_cost="{ row: c }"><span class="tnum">{{ fmtMoney(c.estimated_cost) }}</span></template>
          <template #cell-status="{ row: c }">
            <StatusBadge :tone="c.is_active ? 'success' : 'neutral'" :label="c.is_active ? 'Aktif' : 'Nonaktif'" />
          </template>
          <template #cell-actions="{ row: c }">
            <RowMenu label="Aksi komponen">
              <button class="row-menu-item" type="button" @click="openCompModal(c)">
                <Icon name="edit" :size="14" /> Edit
              </button>
            </RowMenu>
          </template>
        </DataTable>
      </div>
    </section>

    <!-- Modal AC -->
    <Modal v-if="acModal" :title="(acForm.id ? 'Edit' : 'Tambah') + ' Unit AC'" @close="acModal = false">
      <div class="form-grid">
        <div class="field"><label>Asset ID <span class="req">*</span></label><input class="input" v-model="acForm.asset_id" placeholder="cth: AC-01-R. BEST 8" :disabled="!!acForm.id" /></div>
        <div class="field"><label>Merk <span class="req">*</span></label><input class="input" v-model="acForm.merk" placeholder="cth: Daikin" /></div>
        <div class="field"><label>Tipe</label><input class="input" v-model="acForm.tipe" placeholder="cth: Split Duct" /></div>
        <div class="field"><label>Kapasitas</label><input class="input" v-model="acForm.kapasitas" placeholder="cth: 60.000 Btu/h" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Lokasi <span class="req">*</span></label><input class="input" v-model="acForm.lokasi" placeholder="cth: R. BEST 8" /></div>
        <div class="field"><label>Refrigerant</label><input class="input" v-model="acForm.refrigerant" /></div>
        <div class="field"><label>Status</label>
          <select class="select" v-model="acForm.status"><option v-for="s in ['Aktif','Rusak','Maintenance','Nonaktif']" :key="s" :value="s">{{ s }}</option></select></div>
        <div class="field"><label>Tgl Pasang</label><input class="input" type="date" v-model="acForm.installation_date" /></div>
        <div class="field"><label>Garansi s/d</label><input class="input" type="date" v-model="acForm.warranty_until" /></div>
        <div class="field"><label>Servis Terakhir</label><input class="input" type="date" v-model="acForm.last_maintenance" /></div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;margin-top:10px;">
        <button class="btn" @click="acModal = false">Batal</button>
        <button class="btn btn-primary" @click="saveAc">Simpan</button>
      </div>
    </Modal>

    <!-- Modal Log Servis AC -->
    <Modal v-if="acLogModal" :title="'Log Servis — ' + acLogTarget.asset_id" @close="acLogModal = false">
      <p class="muted" style="font-size:12px;margin-bottom:8px;">{{ acLogTarget.lokasi }} · servis terakhir {{ fmtDate(acLogTarget.last_maintenance) }}</p>
      <div class="form-grid">
        <div class="field"><label>Tanggal Servis</label><input class="input" type="date" v-model="acLogForm.tanggal" /></div>
        <div class="field"><label>Teknisi <span class="req">*</span></label><input class="input" v-model="acLogForm.teknisi" /></div>
        <div class="field"><label>V Supply</label><input class="input" type="number" step="0.1" v-model="acLogForm.v_supply" /></div>
        <div class="field"><label>Ampere Kompresor</label><input class="input" type="number" step="0.1" v-model="acLogForm.amp_kompresor" /></div>
        <div class="field"><label>Tekanan Rendah (low P)</label><input class="input" type="number" step="0.1" v-model="acLogForm.low_p" /></div>
        <div class="field"><label>Tekanan Tinggi (high P)</label><input class="input" type="number" step="0.1" v-model="acLogForm.high_p" /></div>
        <div class="field"><label>Temp Return</label><input class="input" type="number" step="0.1" v-model="acLogForm.temp_ret" /></div>
        <div class="field"><label>Temp Supply</label><input class="input" type="number" step="0.1" v-model="acLogForm.temp_sup" /></div>
        <div class="field"><label>Temp Outdoor</label><input class="input" type="number" step="0.1" v-model="acLogForm.temp_outdoor" /></div>
        <div class="field"><label>Delta T</label><input class="input" type="number" step="0.1" v-model="acLogForm.delta_t" /></div>
        <div class="field"><label>Drainage</label><input class="input" v-model="acLogForm.drainage" placeholder="cth: Lancar" /></div>
        <div class="field"><label>Test Run</label><input class="input" v-model="acLogForm.test_run" placeholder="cth: Normal" /></div>
        <div class="field"><label>Biaya Sparepart (Rp)</label><input class="input" type="number" v-model="acLogForm.sparepart_cost" /></div>
        <div class="field"><label>Servis Berikutnya</label><input class="input" type="date" v-model="acLogForm.next_service_date" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Catatan</label><textarea class="textarea" v-model="acLogForm.catatan" rows="2"></textarea></div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;margin-top:10px;">
        <button class="btn" @click="acLogModal = false">Tutup</button>
        <button class="btn btn-primary" @click="saveAcLog">Simpan log</button>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;" />
      <div class="att-edit-list">
        <div v-for="lg in acLogList" :key="lg.id" class="att-edit-row">
          <StatusBadge tone="info" :label="fmtDate(lg.tanggal)" />
          <span style="font-size:12px;">{{ lg.teknisi }}</span>
          <StatusBadge v-if="lg.health_score != null" :tone="healthTone(lg.health_score)"
                       :label="`Health ${lg.health_score}`" />
          <span v-if="lg.sparepart_cost" class="muted tnum" style="font-size:11px;">{{ fmtMoney(lg.sparepart_cost) }}</span>
          <div class="spacer"></div>
          <button class="btn btn-sm btn-danger" aria-label="Hapus log servis" title="Hapus log servis"
                  @click="delAcLog(lg)">Hapus</button>
        </div>
        <div v-if="!acLogList.length" class="empty">Belum ada log servis untuk unit ini.</div>
      </div>
    </Modal>

    <!-- Modal Kendaraan -->
    <Modal v-if="vehModal" :title="(vehForm.id ? 'Edit' : 'Tambah') + ' Kendaraan'" @close="vehModal = false">
      <div class="form-grid">
        <div class="field"><label>No. Polisi <span class="req">*</span></label><input class="input" v-model="vehForm.nopol" placeholder="cth: B 1126 DFC" /></div>
        <div class="field"><label>Tipe <span class="req">*</span></label><input class="input" v-model="vehForm.vehicle_type" placeholder="cth: AVANZA" /></div>
        <div class="field"><label>Merk</label><input class="input" v-model="vehForm.brand" /></div>
        <div class="field"><label>Model</label><input class="input" v-model="vehForm.model" /></div>
        <div class="field"><label>Tahun</label><input class="input" type="number" v-model="vehForm.year" /></div>
        <div class="field"><label>Warna</label><input class="input" v-model="vehForm.color" /></div>
        <div class="field"><label>Bahan Bakar</label>
          <select class="select" v-model="vehForm.fuel_type"><option value="Bensin">Bensin</option><option value="Solar">Solar</option></select></div>
        <div class="field"><label>Status</label>
          <select class="select" v-model="vehForm.status"><option v-for="s in ['Aktif','Rusak','Nonaktif']" :key="s" :value="s">{{ s }}</option></select></div>
        <div class="field"><label>KM Awal / Odometer (km)</label><input class="input" type="number" v-model="vehForm.last_odometer" />
          <div class="muted" style="font-size:10px;">Odometer kendaraan saat ini. Dipakai sebagai acuan ODO di form BBM/Trip driver.</div>
        </div>
        <div class="field"><label>Tgl Beli</label><input class="input" type="date" v-model="vehForm.purchase_date" /></div>
        <div class="field"><label>Asuransi s/d</label><input class="input" type="date" v-model="vehForm.insurance_until" /></div>
        <div class="field"><label>Pajak s/d</label><input class="input" type="date" v-model="vehForm.tax_until" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Catatan</label><textarea class="textarea" v-model="vehForm.notes" rows="2"></textarea></div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;margin-top:10px;">
        <button class="btn" @click="vehModal = false">Batal</button>
        <button class="btn btn-primary" @click="saveVeh">Simpan</button>
      </div>
    </Modal>

    <!-- Modal Log Servis Kendaraan -->
    <Modal v-if="vehSvcModal" :title="'Log Servis — ' + vehSvcTarget.nopol" @close="vehSvcModal = false">
      <p class="muted" style="font-size:12px;margin-bottom:8px;">{{ vehSvcTarget.vehicle_type }} · odometer {{ Number(vehSvcTarget.last_odometer || 0).toLocaleString('id-ID') }} km</p>
      <div class="form-grid">
        <div class="field"><label>Tanggal Servis</label><input class="input" type="date" v-model="vehSvcForm.service_date" /></div>
        <div class="field"><label>Odometer</label><input class="input" type="number" v-model="vehSvcForm.odometer" /></div>
        <div class="field"><label>Jenis Servis</label>
          <select class="select" v-model="vehSvcForm.service_type">
            <option>Servis Rutin</option><option>Perbaikan</option><option>Ganti Oli</option><option>Ganti Komponen</option><option>Lainnya</option>
          </select></div>
        <div class="field"><label>Komponen <span class="req">*</span></label>
          <input class="input" v-model="vehSvcForm.component_name" list="comp-list" placeholder="cth: Oli Mesin" />
          <datalist id="comp-list"><option v-for="c in compList" :key="c.id" :value="c.component_name" /></datalist></div>
        <div class="field"><label>Biaya (Rp)</label><input class="input" type="number" v-model="vehSvcForm.cost" /></div>
        <div class="field"><label>Montir</label><input class="input" v-model="vehSvcForm.mechanic_name" /></div>
        <div class="field"><label>No. Invoice</label><input class="input" v-model="vehSvcForm.invoice_number" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Komponen Diganti</label><input class="input" v-model="vehSvcForm.parts_replaced" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Catatan</label><textarea class="textarea" v-model="vehSvcForm.notes" rows="2"></textarea></div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;margin-top:10px;">
        <button class="btn" @click="vehSvcModal = false">Tutup</button>
        <button class="btn btn-primary" @click="saveVehSvc">Simpan log</button>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:14px 0;" />
      <div class="att-edit-list">
        <div v-for="svc in vehSvcList" :key="svc.id" class="att-edit-row">
          <StatusBadge tone="info" :label="fmtDate(svc.service_date)" />
          <span style="font-size:12px;">{{ svc.component_name }}</span>
          <span class="muted tnum" style="font-size:11px;">{{ Number(svc.odometer || 0).toLocaleString('id-ID') }} km</span>
          <span v-if="svc.cost" class="muted tnum" style="font-size:11px;">{{ fmtMoney(svc.cost) }}</span>
          <div class="spacer"></div>
          <button class="btn btn-sm btn-danger" aria-label="Hapus log servis" title="Hapus log servis"
                  @click="delVehSvc(svc)">Hapus</button>
        </div>
        <div v-if="!vehSvcList.length" class="empty">Belum ada log servis untuk kendaraan ini.</div>
      </div>
    </Modal>

    <!-- Modal Komponen -->
    <Modal v-if="compModal" :title="(compForm.id ? 'Edit' : 'Tambah') + ' Komponen'" @close="compModal = false">
      <div class="form-grid">
        <div class="field"><label>Nama Komponen <span class="req">*</span></label><input class="input" v-model="compForm.component_name" /></div>
        <div class="field"><label>Kategori</label><input class="input" v-model="compForm.category" placeholder="cth: Mesin" /></div>
        <div class="field"><label>Umur Standar (km)</label><input class="input" type="number" v-model="compForm.standard_life_km" /></div>
        <div class="field"><label>Umur Standar (bulan)</label><input class="input" type="number" v-model="compForm.standard_life_months" /></div>
        <div class="field"><label>Estimasi Biaya (Rp)</label><input class="input" type="number" v-model="compForm.estimated_cost" /></div>
        <div class="field"><label>Prioritas</label><input class="input" type="number" v-model="compForm.priority" /></div>
        <div class="field" style="grid-column:1/-1;"><label>Catatan</label><textarea class="textarea" v-model="compForm.notes" rows="2"></textarea></div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;margin-top:10px;">
        <button class="btn" @click="compModal = false">Batal</button>
        <button class="btn btn-primary" @click="saveComp">Simpan</button>
      </div>
    </Modal>
  </div>
  <ConfirmDialog ref="confirmRef" />
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
.row-actions { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.att-edit-list { display: grid; gap: 6px; }
.att-edit-row {
  display: flex; align-items: center; gap: 10px; padding: 8px 10px;
  border: 1px solid var(--border); border-radius: 10px; background: var(--bg);
}
.att-edit-row .spacer { flex: 1; }
</style>
