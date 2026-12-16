<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api } from '../api'
import { buildMapModel, resultLabel } from '../utils/opsMap'
import PageHeader from '../components/PageHeader.vue'
import TabsNav from '../components/TabsNav.vue'
import StatCard from '../components/StatCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import Icon from '../components/Icon.vue'

const today = new Date().toISOString().slice(0, 10)
const date = ref(today)
const driver = ref('')
const nopol = ref('')
const payload = ref({ date: today, routes: [], unassigned: [] })
const loading = ref(true)
const err = ref('')
const tab = ref('peta')

const histRows = ref([])
const histLoading = ref(false)
const histErr = ref('')
const histNopol = ref('')
const histTo = ref(today)
const histFrom = ref(new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10))

// Filter lapisan riwayat kunjungan pada peta (terpisah dari tab Riwayat rute).
const showHistory = ref(true)
const histMarketing = ref('')
const histResult = ref('')
const histQ = ref('')
// Rentang riwayat mengikuti tanggal peta selama pengguna belum mengubahnya.
const histAutoRange = ref(true)
const vehicleFilterActive = computed(
  () => !!(driver.value.trim() || nopol.value.trim()))

const routes = computed(() => payload.value.routes || [])
const stopCount = computed(
  () => routes.value.reduce((n, r) => n + (r.stops || []).length, 0))
const checkinCount = computed(
  () => routes.value.reduce(
    (n, r) => n + (r.stops || []).filter((s) => checkinState(s)).length, 0))
const historyCount = computed(() => (payload.value.history || []).length)

const tabs = computed(() => [
  { key: 'peta', label: 'Peta', icon: 'map' },
  { key: 'riwayat', label: 'Riwayat', icon: 'history', count: histRows.value.length },
])

watch(date, (value) => {
  if (!histAutoRange.value) return
  const base = new Date(`${value}T00:00:00Z`)
  if (Number.isNaN(base.getTime())) return
  histTo.value = value
  base.setUTCDate(base.getUTCDate() - 6)
  histFrom.value = base.toISOString().slice(0, 10)
})

const mapEl = ref(null)
let map = null
let markerLayer = null
let lineLayer = null

function ensureMap() {
  if (map || !mapEl.value) return
  map = L.map(mapEl.value).setView([-7.2575, 112.7521], 11)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap',
  }).addTo(map)
  lineLayer = L.layerGroup().addTo(map)
  markerLayer = L.layerGroup().addTo(map)
}

function renderMap() {
  if (!mapEl.value) return
  ensureMap()
  if (!map) return
  markerLayer.clearLayers()
  lineLayer.clearLayers()

  const model = buildMapModel(payload.value, {
    includeHistory: showHistory.value,
  })
  for (const line of model.lines) {
    L.polyline(line, { color: '#2563eb', weight: 4, opacity: 0.7 }).addTo(lineLayer)
  }

  const bounds = []
  const historyBounds = []
  let plannedNo = 0
  for (const m of model.markers) {
    if (m.kind === 'planned') plannedNo += 1
    const html = m.kind === 'planned' ? String(plannedNo) : ''
    const icon = L.divIcon({
      className: 'ops-pin ops-pin-' + m.kind,
      html,
      iconSize: [26, 26],
      iconAnchor: [13, 13],
    })
    // Popup dibangun lewat DOM + textContent: nama nasabah berasal dari input
    // marketing, jangan sampai HTML-nya dieksekusi di browser chief/GA/admin.
    L.marker([m.lat, m.lng], { icon })
      .bindPopup(buildPopup(m))
      .addTo(markerLayer)
    if (m.kind === 'planned') bounds.push([m.lat, m.lng])
    if (m.kind === 'history') historyBounds.push([m.lat, m.lng])
  }

  const focus = bounds.length ? bounds : historyBounds
  if (focus.length) {
    const box = L.latLngBounds(focus)
    if (box.isValid()) map.fitBounds(box.pad(0.2))
  }
  map.invalidateSize()
}

function addRow(parent, label, value) {
  if (value === null || value === undefined || value === '') return
  const row = document.createElement('div')
  row.style.fontSize = '12px'
  const strong = document.createElement('strong')
  strong.textContent = `${label}: `
  const span = document.createElement('span')
  span.textContent = String(value)
  row.append(strong, span)
  parent.append(row)
}

function clockText(value) {
  if (!value) return ''
  const text = String(value)
  return text.length >= 16 ? text.slice(11, 16) : text.slice(0, 5)
}

function fmtCheckins(checkins) {
  const parts = []
  for (const kind of ['arrive', 'done']) {
    const c = (checkins || {})[kind]
    if (!c) continue
    let part = `${kind === 'done' ? 'Selesai' : 'Tiba'} ${clockText(c.recorded_at)}`.trim()
    if (c.accuracy !== null && c.accuracy !== undefined && c.accuracy !== '') {
      part += ` (${c.accuracy} m)`
    }
    if (c.note) part += ` — ${c.note}`
    parts.push(part)
  }
  return parts.join(' · ')
}

function fmtLegacy(legacy) {
  if (!legacy) return ''
  const parts = []
  if (legacy.hasil) parts.push(`HASIL ${legacy.hasil}`)
  if (legacy.catatan) parts.push(`CATAT ${legacy.catatan}`)
  if (legacy.jalur) parts.push(`JALUR ${legacy.jalur}`)
  return parts.join(' · ')
}

function statusLabel(value) {
  if (value === 'completed') return 'Selesai'
  if (value === 'assigned') return 'Ditugaskan'
  if (value === 'scheduled') return 'Terjadwal'
  if (value === 'cancelled') return 'Dibatalkan'
  return value || ''
}

function buildPopup(m) {
  const d = m.detail || {}
  const popup = document.createElement('div')
  const title = document.createElement('strong')
  if (m.kind === 'actual') {
    const prefix = d.checkin_kind === 'done' ? 'Selesai' : 'Tiba'
    title.textContent = `${prefix} ${d.display_id || m.label || ''}`.trim()
  } else {
    title.textContent = d.nasabah_name || d.display_id || m.label || ''
  }
  popup.append(title)

  if (m.kind === 'history') addRow(popup, 'Riwayat', 'Kunjungan selesai')
  addRow(popup, 'ID', d.display_id)
  const schedule = [
    d.appointment_date,
    d.visit_time,
    d.sesi ? `Sesi ${d.sesi}` : '',
  ].filter(Boolean).join(' · ')
  addRow(popup, 'Jadwal', schedule)
  addRow(popup, 'Alamat', d.alamat)
  addRow(popup, 'Marketing',
    d.marketing_name || d.marketing_username || d.marketing_member)
  addRow(popup, 'Driver', [d.driver_name, d.nopol].filter(Boolean).join(' · '))
  addRow(popup, 'Status', statusLabel(d.status))
  addRow(popup, 'Hasil', resultLabel(d.visit_result))
  addRow(popup, 'Catatan', d.visit_note)
  if (m.kind === 'actual') {
    const actual = [
      clockText(d.checkin_recorded_at),
      (d.checkin_accuracy !== null && d.checkin_accuracy !== undefined
        && d.checkin_accuracy !== '') ? `Akurasi ${d.checkin_accuracy} m` : '',
      d.checkin_note,
    ].filter(Boolean).join(' · ')
    addRow(popup, 'Aktual', actual)
  }
  addRow(popup, 'Check-in', fmtCheckins(d.checkins))
  addRow(popup, 'Data lama', fmtLegacy(d.legacy))
  addRow(popup, 'Koordinat', `${m.lat.toFixed(5)}, ${m.lng.toFixed(5)}`)
  return popup
}


async function load() {
  loading.value = true
  err.value = ''
  try {
    payload.value = await api('/api/ops/map', {
      params: {
        date: date.value, driver: driver.value, nopol: nopol.value,
        history_from: histFrom.value, history_to: histTo.value,
        history_marketing: histMarketing.value,
        history_result: histResult.value,
        history_q: histQ.value,
      },
    })
  } catch (e) {
    err.value = e.message
  } finally {
    loading.value = false
  }
  await nextTick()
  renderMap()
}

function resetFilters() {
  driver.value = ''
  nopol.value = ''
  histMarketing.value = ''
  histResult.value = ''
  histQ.value = ''
  load()
}

async function loadHistory() {
  histLoading.value = true
  histErr.value = ''
  try {
    const d = await api('/api/ops/route-history', {
      params: { nopol: histNopol.value, from: histFrom.value, to: histTo.value },
    })
    histRows.value = d.data || []
  } catch (e) {
    histErr.value = e.message
  } finally {
    histLoading.value = false
  }
}

function switchTab(next) {
  tab.value = next
  if (next === 'riwayat' && !histRows.value.length && !histLoading.value) loadHistory()
}

function fmtKm(value) {
  return Number(value || 0).toLocaleString('id-ID') + ' km'
}

function tripKm(trip) {
  if (!trip || trip.km_akhir == null) return ''
  return `${Number(trip.km_akhir) - Number(trip.km_awal || 0)} km`
}

function hasCoord(stop) {
  return stop.lat !== null && stop.lat !== undefined && stop.lat !== ''
    && stop.lng !== null && stop.lng !== undefined && stop.lng !== ''
}

function checkinState(stop) {
  const c = stop.checkins || {}
  if (c.done) return { label: 'Selesai', tone: 'success' }
  if (c.arrive) return { label: 'Tiba', tone: 'info' }
  return null
}

const HISTORY_COLUMNS = [
  { key: 'date', label: 'Tanggal' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'driver_name', label: 'Driver' },
  { key: 'display_id', label: 'Perjalanan' },
  { key: 'km', label: 'KM' },
  { key: 'stops', label: 'Stop' },
  { key: 'checked_in', label: 'Check-in' },
]

onMounted(load)
onUnmounted(() => {
  if (map) { map.remove(); map = null }
})
</script>

<template>
  <div>
    <PageHeader icon="map" title="Peta Rute"
      subtitle="Rencana kunjungan vs posisi aktual driver per tanggal" />

    <TabsNav :items="tabs" :model-value="tab" aria-label="Peta rute dan riwayat"
             @update:model-value="switchTab" />

    <!-- Tab Peta -->
    <section v-show="tab === 'peta'" id="panel-peta" role="tabpanel" aria-labelledby="tab-peta">
      <FilterBar :result-count="routes.length" unit="rute" show-reset @reset="resetFilters">
        <label class="filter-field" style="min-width:150px;">
          <span class="filter-label">Tanggal</span>
          <input class="input" type="date" v-model="date" />
        </label>
        <label class="filter-field" style="min-width:160px;">
          <span class="filter-label">Driver</span>
          <input class="input" data-field="driver" v-model="driver" placeholder="Semua driver" />
        </label>
        <label class="filter-field" style="min-width:160px;">
          <span class="filter-label">Nopol</span>
          <input class="input" data-field="nopol" v-model="nopol" placeholder="Semua kendaraan" />
        </label>
        <button class="btn btn-primary" @click="load">Tampilkan</button>
        <template #meta>
          <span class="muted" style="font-size:12px;">
            <span class="tnum">{{ stopCount }}</span> stop ·
            <span class="tnum">{{ checkinCount }}</span> check-in ·
            <span class="tnum">{{ historyCount }}</span> riwayat
          </span>
        </template>
      </FilterBar>

      <div class="card card-pad filter-layer" style="margin-bottom:16px;">
        <div class="row" style="align-items:flex-end;">
          <label class="muted" style="display:flex;gap:6px;align-items:center;">
            <input type="checkbox" data-field="show-history"
              v-model="showHistory" :disabled="vehicleFilterActive"
              @change="renderMap" />
            Tampilkan riwayat kunjungan
          </label>
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Dari</span>
            <input class="input" type="date" data-field="hist-from"
              v-model="histFrom" @change="histAutoRange = false" />
          </label>
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Sampai</span>
            <input class="input" type="date" data-field="hist-to"
              v-model="histTo" @change="histAutoRange = false" />
          </label>
          <label class="filter-field" style="min-width:150px;">
            <span class="filter-label">Marketing</span>
            <input class="input" data-field="hist-marketing" v-model="histMarketing"
              placeholder="Semua marketing" />
          </label>
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Hasil</span>
            <select class="input" data-field="hist-result" v-model="histResult">
              <option value="">Semua hasil</option>
              <option value="ditemui">Ditemui</option>
              <option value="prospek">Prospek</option>
              <option value="gagal">Gagal</option>
              <option value="none">Belum ada hasil</option>
            </select>
          </label>
          <label class="filter-field" style="min-width:180px;">
            <span class="filter-label">Cari</span>
            <input class="input" data-field="hist-q" v-model="histQ"
              placeholder="Nasabah / alamat / ID" />
          </label>
        </div>
        <div class="muted" style="font-size:11px;margin-top:8px;">
          Maks. 31 hari · hanya kunjungan selesai berkoordinat.
          <span v-if="vehicleFilterActive">
            Riwayat disembunyikan saat filter driver/nopol aktif.
          </span>
        </div>
      </div>

      <LoadingState v-if="loading" />
      <ErrorState v-else-if="err" :message="err" @retry="load" />
      <template v-else>
        <div class="stat-grid" style="margin-bottom:16px;">
          <StatCard icon="truck" label="Rute" :value="routes.length" color="#2563eb" />
          <StatCard icon="pin" label="Stop" :value="stopCount" color="#0891b2" />
          <StatCard icon="check-circle" label="Check-in" :value="checkinCount" color="#059669" />
          <StatCard icon="inbox" label="Belum ditugaskan"
                    :value="(payload.unassigned || []).length" color="#d97706" />
          <StatCard icon="history" label="Riwayat" :value="historyCount" color="#6b7280" />
        </div>

        <div class="ops-layout">
          <div class="card ops-map-card">
            <div class="map-legend" aria-label="Legenda peta">
              <span class="lg-item"><i class="lg-dot lg-planned"></i>Rencana</span>
              <span class="lg-item"><i class="lg-dot lg-actual"></i>Realisasi</span>
              <span class="lg-item"><i class="lg-dot lg-history"></i>Riwayat</span>
              <span class="lg-item"><i class="lg-line"></i>Garis rute</span>
            </div>
            <div ref="mapEl" class="ops-map" role="img" aria-label="Peta rute operasional"></div>
          </div>

          <div class="ops-side">
            <div v-if="!routes.length" class="card card-pad muted">
              Belum ada rute untuk tanggal ini.
            </div>
            <div v-for="route in routes" :key="route.driver_name + '|' + route.nopol"
              class="card card-pad" style="margin-bottom:12px;">
              <div class="row" style="justify-content:space-between;">
                <h4 class="ops-route-title">
                  <Icon name="truck" :size="15" />
                  {{ route.driver_name || 'Tanpa driver' }}
                </h4>
                <StatusBadge tone="info" :label="route.nopol || 'Tanpa kendaraan'" />
              </div>
              <div v-if="route.trip" class="muted" style="font-size:12px;margin:2px 0 8px;">
                {{ route.trip.display_id }} · {{ tripKm(route.trip) }}
              </div>
              <div v-if="!(route.stops || []).length" class="muted" style="font-size:12px;">
                Tidak ada kunjungan.
              </div>
              <div v-for="(stop, i) in route.stops || []" :key="stop.id || i" class="ops-stop">
                <span class="ops-stop-no">{{ i + 1 }}</span>
                <div style="min-width:0;">
                  <strong>{{ stop.nasabah_name || stop.display_id }}</strong>
                  <StatusBadge v-if="checkinState(stop)" style="margin-left:6px;"
                               :tone="checkinState(stop).tone" :label="checkinState(stop).label" />
                  <StatusBadge v-if="!hasCoord(stop)" tone="neutral" style="margin-left:6px;"
                               label="Tanpa koordinat" />
                  <div class="muted" style="font-size:11px;">
                    {{ stop.display_id }} · Sesi {{ stop.sesi || '-' }} {{ stop.visit_time || '' }}
                  </div>
                  <div style="font-size:12px;">{{ stop.alamat }}</div>
                </div>
              </div>
            </div>

            <div v-if="(payload.unassigned || []).length" class="card card-pad">
              <h4 class="ops-route-title" style="margin-bottom:8px;">
                <Icon name="inbox" :size="15" />
                Belum ditugaskan ({{ payload.unassigned.length }})
              </h4>
              <div v-for="a in payload.unassigned" :key="a.id" class="muted" style="font-size:12px;">
                {{ a.display_id }} · {{ a.nasabah_name || '-' }}
              </div>
            </div>
          </div>
        </div>
      </template>
    </section>

    <!-- Tab Riwayat -->
    <section v-show="tab === 'riwayat'" id="panel-riwayat" role="tabpanel" aria-labelledby="tab-riwayat">
      <div class="card card-pad" style="margin-bottom:16px;">
        <div class="row" style="align-items:flex-end;">
          <label class="filter-field" style="min-width:170px;">
            <span class="filter-label">Nopol</span>
            <input class="input" data-field="hist-nopol" v-model="histNopol" placeholder="Semua kendaraan" />
          </label>
          <label class="filter-field" style="min-width:150px;">
            <span class="filter-label">Dari</span>
            <input class="input" type="date" v-model="histFrom" />
          </label>
          <label class="filter-field" style="min-width:150px;">
            <span class="filter-label">Sampai</span>
            <input class="input" type="date" v-model="histTo" />
          </label>
          <button class="btn btn-primary" @click="loadHistory">Muat</button>
        </div>
      </div>

      <div class="card">
        <DataTable :columns="HISTORY_COLUMNS" :rows="histRows"
                   row-key="display_id" :loading="histLoading" :error="histErr"
                   loading-label="Memuat riwayat rute…"
                   caption="Riwayat rute per kendaraan"
                   empty-text="Belum ada riwayat rute pada rentang ini."
                   @retry="loadHistory">
          <template #cell-date="{ row }"><span class="tnum">{{ row.date }}</span></template>
          <template #cell-nopol="{ row }"><b>{{ row.nopol }}</b></template>
          <template #cell-driver_name="{ row }">{{ row.driver_name || '—' }}</template>
          <template #cell-display_id="{ row }">{{ row.display_id || '—' }}</template>
          <template #cell-km="{ row }"><span class="tnum">{{ fmtKm(row.km_total) }}</span></template>
          <template #cell-stops="{ row }"><span class="tnum">{{ row.stops }}</span></template>
          <template #cell-checked_in="{ row }">
            <span class="tnum">{{ row.checked_in }} / {{ row.stops }}</span>
          </template>
        </DataTable>
      </div>
    </section>
  </div>
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
.filter-layer { margin-bottom: 16px; }
.ops-layout {
  display: grid;
  grid-template-columns: minmax(320px, 1fr) minmax(300px, 420px);
  gap: 16px;
  align-items: start;
}
@media (max-width: 900px) {
  .ops-layout { grid-template-columns: 1fr; }
}
.ops-map-card { padding: 8px; }
.ops-map {
  width: 100%;
  height: 520px;
  border-radius: 10px;
  overflow: hidden;
}
.map-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
  padding: 4px 6px 10px;
  font-size: 12px;
  color: var(--text-2);
}
.lg-item { display: inline-flex; align-items: center; gap: 6px; }
.lg-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
  border: 2px solid #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}
.lg-planned { background: #2563eb; }
.lg-actual { background: #16a34a; }
.lg-history { background: #6b7280; }
.lg-line {
  width: 18px;
  height: 3px;
  border-radius: 2px;
  display: inline-block;
  background: #2563eb;
  opacity: 0.7;
}
.ops-side { min-width: 0; }
.ops-route-title {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 14px;
  font-weight: 700;
}
.ops-stop {
  display: flex;
  gap: 10px;
  padding: 8px 0;
  border-top: 1px solid var(--border, #e5e7eb);
}
.ops-stop:first-of-type { border-top: 0; }
.ops-stop-no {
  flex: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #2563eb;
  color: #fff;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 600;
}
</style>

<style>
.ops-pin {
  background: #2563eb;
  color: #fff;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 700;
  border: 2px solid #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.35);
}
.ops-pin-actual { background: #16a34a; }
.ops-pin-history { background: #6b7280; }
</style>
