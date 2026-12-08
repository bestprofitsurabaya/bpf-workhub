<script setup>
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api } from '../api'
import { buildMapModel } from '../utils/opsMap'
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

  const model = buildMapModel(payload.value)
  for (const line of model.lines) {
    L.polyline(line, { color: '#2563eb', weight: 4, opacity: 0.7 }).addTo(lineLayer)
  }

  const bounds = []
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
    L.marker([m.lat, m.lng], { icon })
      .bindPopup(`${m.label}<br><span style="font-size:11px;">${m.lat.toFixed(5)}, ${m.lng.toFixed(5)}</span>`)
      .addTo(markerLayer)
    if (m.kind === 'planned') bounds.push([m.lat, m.lng])
  }

  if (bounds.length) {
    const box = L.latLngBounds(bounds)
    if (box.isValid()) map.fitBounds(box.pad(0.2))
  }
  map.invalidateSize()
}

async function load() {
  loading.value = true
  err.value = ''
  try {
    payload.value = await api('/api/ops/map', {
      params: { date: date.value, driver: driver.value, nopol: nopol.value },
    })
  } catch (e) {
    err.value = e.message
  } finally {
    loading.value = false
  }
  await nextTick()
  renderMap()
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

    <LoadingState v-if="loading" />
    <ErrorState v-else-if="err" :message="err" @retry="load" />
    <template v-else>
      <div class="card card-pad" style="margin-bottom:16px;display:flex;gap:18px;flex-wrap:wrap;">
        <span>🧭 {{ (payload.routes || []).length }} rute</span>
        <span>📍 {{ (payload.routes || []).reduce((n, r) => n + (r.stops || []).length, 0) }} stop</span>
        <span>✅ {{ (payload.routes || []).reduce((n, r) => n + (r.stops || []).filter((s) => checkinBadge(s)).length, 0) }} check-in</span>
        <span>🕓 {{ (payload.unassigned || []).length }} belum ditugaskan</span>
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
</template>

<style scoped>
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
</style>
