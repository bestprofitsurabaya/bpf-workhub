<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api } from '../api'
import { buildMapModel, resultLabel } from '../utils/opsMap'
import PageHeader from '../components/PageHeader.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'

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
    const html = m.kind === 'planned' ? String(plannedNo) : '✓'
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

function checkinBadge(stop) {
  const c = stop.checkins || {}
  if (c.done) return '✅ Selesai'
  if (c.arrive) return '📍 Tiba'
  return ''
}

onMounted(load)
onUnmounted(() => {
  if (map) { map.remove(); map = null }
})
</script>

<template>
  <div>
    <PageHeader icon="🗺️" title="Peta Rute"
      subtitle="Rencana kunjungan vs posisi aktual driver per tanggal" />

    <div class="ops-tabs">
      <button class="btn" :class="{ 'btn-primary': tab === 'peta' }" @click="switchTab('peta')">🗺️ Peta</button>
      <button class="btn" :class="{ 'btn-primary': tab === 'riwayat' }" @click="switchTab('riwayat')">🕘 Riwayat</button>
    </div>

    <!-- Tab Peta -->
    <div v-show="tab === 'peta'">
      <div class="card card-pad" style="margin-bottom:16px;">
        <div class="row">
          <div class="field" style="margin:0;"><label>Tanggal</label>
            <input class="input" type="date" v-model="date" />
          </div>
          <div class="field" style="margin:0;"><label>Driver</label>
            <input class="input" data-field="driver" v-model="driver" placeholder="Semua driver" />
          </div>
          <div class="field" style="margin:0;"><label>Nopol</label>
            <input class="input" data-field="nopol" v-model="nopol" placeholder="Semua kendaraan" />
          </div>
          <button class="btn btn-primary" @click="load">Tampilkan</button>
        </div>
      </div>

      <div class="card card-pad" style="margin-bottom:16px;">
        <div class="row" style="align-items:flex-end;">
          <label class="muted" style="display:flex;gap:6px;align-items:center;">
            <input type="checkbox" data-field="show-history"
              v-model="showHistory" :disabled="vehicleFilterActive"
              @change="renderMap" />
            Tampilkan riwayat kunjungan
          </label>
          <div class="field" style="margin:0;"><label>Dari</label>
            <input class="input" type="date" data-field="hist-from"
              v-model="histFrom" @change="histAutoRange = false" />
          </div>
          <div class="field" style="margin:0;"><label>Sampai</label>
            <input class="input" type="date" data-field="hist-to"
              v-model="histTo" @change="histAutoRange = false" />
          </div>
          <div class="field" style="margin:0;"><label>Marketing</label>
            <input class="input" data-field="hist-marketing" v-model="histMarketing"
              placeholder="Semua marketing" />
          </div>
          <div class="field" style="margin:0;"><label>Hasil</label>
            <select class="input" data-field="hist-result" v-model="histResult">
              <option value="">Semua hasil</option>
              <option value="ditemui">Ditemui</option>
              <option value="prospek">Prospek</option>
              <option value="gagal">Gagal</option>
              <option value="none">Belum ada hasil</option>
            </select>
          </div>
          <div class="field" style="margin:0;"><label>Cari</label>
            <input class="input" data-field="hist-q" v-model="histQ"
              placeholder="Nasabah / alamat / ID" />
          </div>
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
        <div class="card card-pad" style="margin-bottom:16px;display:flex;gap:18px;flex-wrap:wrap;">
          <span>🧭 {{ (payload.routes || []).length }} rute</span>
          <span>📍 {{ (payload.routes || []).reduce((n, r) => n + (r.stops || []).length, 0) }} stop</span>
          <span>✅ {{ (payload.routes || []).reduce((n, r) => n + (r.stops || []).filter((s) => checkinBadge(s)).length, 0) }} check-in</span>
          <span>🕓 {{ (payload.unassigned || []).length }} belum ditugaskan</span>
          <span>🕘 {{ (payload.history || []).length }} riwayat</span>
        </div>

        <div class="ops-layout">
          <div class="card ops-map-card">
            <div ref="mapEl" class="ops-map" role="img" aria-label="Peta rute operasional"></div>
          </div>

          <div class="ops-side">
            <div v-if="!(payload.routes || []).length" class="card card-pad muted">
              Belum ada rute untuk tanggal ini.
            </div>
            <div v-for="route in payload.routes || []" :key="route.driver_name + '|' + route.nopol"
              class="card card-pad" style="margin-bottom:12px;">
              <div class="row" style="justify-content:space-between;">
                <h4 style="margin:0;">🚛 {{ route.driver_name || 'Tanpa driver' }}</h4>
                <span class="badge badge-blue">{{ route.nopol || 'Tanpa kendaraan' }}</span>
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
                  <span v-if="checkinBadge(stop)" class="badge badge-green" style="margin-left:6px;">{{ checkinBadge(stop) }}</span>
                  <span v-if="!hasCoord(stop)" class="badge" style="margin-left:6px;">Tanpa koordinat</span>
                  <div class="muted" style="font-size:11px;">
                    {{ stop.display_id }} · Sesi {{ stop.sesi || '-' }} {{ stop.visit_time || '' }}
                  </div>
                  <div style="font-size:12px;">📍 {{ stop.alamat }}</div>
                </div>
              </div>
            </div>

            <div v-if="(payload.unassigned || []).length" class="card card-pad">
              <h4 style="margin:0 0 8px;">🕓 Belum ditugaskan ({{ payload.unassigned.length }})</h4>
              <div v-for="a in payload.unassigned" :key="a.id" class="muted" style="font-size:12px;">
                {{ a.display_id }} · {{ a.nasabah_name || '-' }}
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- Tab Riwayat -->
    <div v-show="tab === 'riwayat'">
      <div class="card card-pad" style="margin-bottom:16px;">
        <div class="row">
          <div class="field" style="margin:0;"><label>Nopol</label>
            <input class="input" data-field="hist-nopol" v-model="histNopol" placeholder="Semua kendaraan" />
          </div>
          <div class="field" style="margin:0;"><label>Dari</label>
            <input class="input" type="date" v-model="histFrom" />
          </div>
          <div class="field" style="margin:0;"><label>Sampai</label>
            <input class="input" type="date" v-model="histTo" />
          </div>
          <button class="btn btn-primary" @click="loadHistory">Muat</button>
        </div>
      </div>

      <LoadingState v-if="histLoading" />
      <ErrorState v-else-if="histErr" :message="histErr" @retry="loadHistory" />
      <div v-else class="card card-pad">
        <div v-if="!histRows.length" class="muted">Belum ada riwayat rute pada rentang ini.</div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Tanggal</th><th>Nopol</th><th>Driver</th><th>Perjalanan</th>
              <th>KM</th><th>Stop</th><th>Check-in</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in histRows" :key="row.display_id || i">
              <td>{{ row.date }}</td>
              <td>{{ row.nopol }}</td>
              <td>{{ row.driver_name }}</td>
              <td>{{ row.display_id }}</td>
              <td>{{ fmtKm(row.km_total) }}</td>
              <td>{{ row.stops }}</td>
              <td>{{ row.checked_in }} / {{ row.stops }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ops-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}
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
.ops-side { min-width: 0; }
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
