<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import PageHeader from '../components/PageHeader.vue'
import ReportMeta from '../components/ReportMeta.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatCard from '../components/StatCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Icon from '../components/Icon.vue'
import { csvLine, csvMeta, downloadCsv } from '../utils/csv.js'
import { BASIS_VERSION, REPORT_BASIS } from '../content/reportBasis.js'

// Rilis B: chart.js sengaja tidak di-import statis. Library ~216 kB ini
// dimuat malas saat komponen mount agar tidak masuk bundle driver PWA.
let ChartCtor = null
const chartReady = ref(false)
const chartError = ref('')

async function loadChartLib() {
  try {
    const m = await import('chart.js')
    ChartCtor = m.Chart
    ChartCtor.register(...(m.registerables || []))
    chartReady.value = true
    maybeDraw()
  } catch (e) {
    chartError.value = 'Gagal memuat library grafik: ' + (e?.message || 'tidak diketahui')
  }
}

function localISO(d) {
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd}`
}

// Fase 3 (v2.102.0): periode datang dari context bar /cash.
const props = defineProps({ scope: { type: Object, default: null } })
const today = localISO(new Date())
const start = ref(props.scope?.start || localISO(new Date(Date.now() - 29 * 864e5)))
const end = ref(props.scope?.end || today)
const d = ref(null)
const loading = ref(true)
const err = ref('')
const notice = ref('')
const generatedAt = ref('')
const cMonthly = ref(null)
const cFreq = ref(null)
const cEff = ref(null)
let ch1 = null
let ch2 = null
let ch3 = null

// Fleet Health
const vehicleHealth = ref(null)
const vehicleHealthLoading = ref(false)

async function loadVehicleHealth() {
  vehicleHealthLoading.value = true
  try {
    vehicleHealth.value = await api('/api/vehicle-health', {
      params: { start_date: start.value, end_date: end.value },
    })
  } catch { vehicleHealth.value = null }
  finally { vehicleHealthLoading.value = false }
}

const fmt = (n) => 'Rp ' + Number(n || 0).toLocaleString('id-ID')
const num = (n) => Number(n || 0).toLocaleString('id-ID')
const axis = () => (document.documentElement.classList.contains('dark') ? '#94a3b8' : '#64748b')

function drawChart(canvas, type, labels, values, color, label) {
  if (!canvas || !ChartCtor) return null
  return new ChartCtor(canvas, {
    type,
    data: {
      labels: labels || [],
      datasets: [{
        label, data: values || [],
        borderColor: color,
        backgroundColor: type === 'line' ? color + '26' : color + '59',
        fill: type === 'line', tension: .35, borderRadius: 6, pointRadius: 3,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: axis(), boxWidth: 12 } },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${type === 'bar' && label.includes('km') ? ctx.parsed.y + ' km/L' : fmt(ctx.parsed.y)}`,
          },
        },
      },
      scales: {
        x: { ticks: { color: axis(), maxTicksLimit: 10 }, grid: { color: axis() + '22' } },
        y: { ticks: { color: axis(), callback: (v) => (v >= 1e6 ? (v / 1e6).toFixed(1) + 'jt' : v >= 1e3 ? (v / 1e3).toFixed(0) + 'rb' : v) }, grid: { color: axis() + '22' } },
      },
    },
  })
}

function draw() {
  ;[ch1, ch2, ch3].forEach((c) => c && c.destroy())
  const fin = d.value?.finance || {}
  const ga = d.value?.ga || {}
  const fl = d.value?.fleet || {}
  ch1 = drawChart(cMonthly.value, 'line', fin.monthly_labels, fin.monthly_amounts, '#2563eb', 'Nominal (Rp)')
  ch2 = drawChart(cFreq.value, 'bar', ga.freq_labels, ga.freq_values, '#8b5cf6', 'Jumlah klaim')
  ch3 = drawChart(cEff.value, 'bar', fl.eff_labels, fl.eff_values, '#059669', 'km/liter')
}

// Gambar hanya setelah data sudah ada DAN library grafik sudah siap.
// Dipanggil dari load() maupun loadChartLib() sehingga urutan resolusi
// keduanya tidak penting dan grafik tetap dibuat tepat sekali.
// drawScheduled mencegah dua jalur menjadwalkan nextTick(draw) pada tick
// yang sama (mis. API dan library resolve bersamaan) → destroy/recreate boros.
let drawScheduled = false
function maybeDraw() {
  if (drawScheduled) return
  if (chartReady.value && d.value && !loading.value) {
    drawScheduled = true
    nextTick(() => {
      drawScheduled = false
      draw()
    })
  }
}

async function load() {
  loading.value = true; err.value = ''; notice.value = ''
  try {
    d.value = await api('/api/analytics/data', { params: { start_date: start.value, end_date: end.value } })
    generatedAt.value = new Date().toLocaleString('id-ID')
  } catch (e) { err.value = e.message }
  finally {
    loading.value = false
    maybeDraw()
    loadVehicleHealth()
  }
}

watch(() => props.scope, (s) => {
  if (!s?.start || !s?.end) return
  if (s.start === start.value && s.end === end.value) return
  start.value = s.start
  end.value = s.end
  load()
})

function exportCsv() {
  notice.value = ''
  if (!d.value) { notice.value = 'Belum ada data untuk diekspor.'; return }
  const fin = d.value.finance || {}
  // v2.113.2: kop CSV sama dengan kartu meta di layar — periode, cakupan,
  // dasar hitung (versi bbm_scope), dan waktu dibuat.
  const lines = [
    csvMeta('Analisis BBM & Armada', 3),
    csvMeta(`Periode ${start.value} s/d ${end.value}`, 3),
    csvMeta('Cakupan cabang aktif sesuai sesi login', 3),
    csvMeta(`Dasar hitung (${BASIS_VERSION}): ${REPORT_BASIS.analisis}`, 3),
    csvMeta(`Dibuat: ${generatedAt.value}`, 3),
    csvLine(['Ringkasan', '', '']),
    csvLine(['Total Nominal', 'Jumlah Klaim', 'Rata-rata/Hari', 'Rata-rata/Klaim']),
    csvLine([fin.total_month, fin.total_tx, fin.avg_per_day, fin.avg_per_tx]),
    '',
    csvLine(['Top 5 Driver (Nominal)', 'Nopol', 'Nominal', 'Transaksi']),
    ...(fin.top_drivers || []).map((t) => csvLine([t.driver_name, t.nopol, t.total, t.tx_count])),
    '',
    csvLine(['Kendaraan', 'km/L']),
    ...((d.value.fleet?.eff_labels || []).map((nopol, i) => csvLine([nopol, d.value.fleet.eff_values?.[i] ?? 0]))),
    '',
    csvLine(['Fleet Health', 'Nopol', 'Kendaraan', 'Driver', 'km/L', 'Transaksi', 'Nominal', 'Skor', 'Status']),
    ...((vehicleHealth.value?.units || []).map((u) => csvLine([
      '', u.nopol, u.vehicle_type, u.current_driver || '', u.avg_kml || 0,
      u.total_tx, u.total_nominal, u.health_score, u.status,
    ]))),
  ]
  downloadCsv(`analisis_bbm_${start.value}_${end.value}.csv`, lines)
}

const FLEET_COLUMNS = [
  { key: 'nopol', label: 'Nopol' },
  { key: 'vehicle_type', label: 'Kendaraan' },
  { key: 'current_driver', label: 'Driver' },
  { key: 'avg_kml', label: 'Avg KM/L' },
  { key: 'total_tx', label: 'Transaksi' },
  { key: 'total_nominal', label: 'Nominal' },
  { key: 'health_score', label: 'Health' },
  { key: 'status', label: 'Status' },
]
const TOP_COLUMNS = [
  { key: 'rank', label: '#' },
  { key: 'driver_name', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'total', label: 'Nominal' },
  { key: 'tx_count', label: 'Transaksi' },
]
const healthTone = (s) => (s === 'good' ? 'success' : s === 'warning' ? 'warning' : 'danger')
const healthLabel = (s) => (s === 'good' ? 'Baik' : s === 'warning' ? 'Perlu perhatian' : 'Kritis')

onMounted(() => {
  loadChartLib()
  load()
})
onBeforeUnmount(() => { [ch1, ch2, ch3].forEach((c) => c && c.destroy()) })
</script>

<template>
  <div>
    <PageHeader icon="chart" title="Analisis BBM &amp; Armada" subtitle="Tren biaya, frekuensi klaim, efisiensi kendaraan, dan kesehatan armada" />

    <div v-if="chartError" class="alert alert-error" role="status" style="margin-bottom:12px;">{{ chartError }}</div>
    <div v-else-if="!chartReady" data-testid="chart-loading" class="card card-pad muted" style="margin-bottom:16px;font-size:12px;">Memuat library grafik…</div>

    <ReportMeta
      title="Analisis BBM & Armada"
      question="Bagaimana pola biaya BBM, siapa yang paling sering mengklaim, kendaraan mana yang efisien, dan unit mana yang perlu perhatian?"
      :period="`${start} s/d ${end}`"
      scope="Cabang aktif sesuai sesi login"
      source="transactions (archived), drivers, vehicle_assignments, fuel_cash_requests"
      :basis="`${BASIS_VERSION} — ${REPORT_BASIS.analisis}`"
      exclusions="Klaim pending/rejected dan data demo tidak dihitung"
      :generated-at="generatedAt"
      :rows="num(d?.finance?.total_tx || 0) + ' klaim'"
    />

    <FilterBar :result-count="d?.finance?.total_tx || 0" unit="klaim">
      <span class="muted" style="font-size:12px;">Periode: {{ start }} s/d {{ end }} (dari bar di atas).</span>
      <template #meta>
        <button class="btn btn-sm" @click="load"><Icon name="refresh" :size="14" /> Muat ulang</button>
        <button class="btn btn-sm" @click="exportCsv"><Icon name="download" :size="14" /> Ekspor CSV</button>
      </template>
    </FilterBar>

    <div v-if="notice" class="alert alert-info" role="status" style="margin-bottom:12px;">{{ notice }}</div>

    <div v-if="loading"><LoadingState :rows="4" label="Memuat analitik…" /></div>
    <div v-else-if="err"><ErrorState :message="err" @retry="load" /></div>
    <template v-else>
      <!-- Finance -->
      <div class="stat-grid" style="margin-bottom:16px;">
        <StatCard icon="wallet" color="#2563eb" label="Total Nominal (Periode)" :value="fmt(d?.finance?.total_month)" />
        <StatCard icon="receipt" color="#059669" label="Klaim Terarsip" :value="num(d?.finance?.total_tx)" />
        <StatCard icon="calendar" color="#d97706" :label="`Rata-rata / Hari (${d?.finance?.days || 30} hari)`" :value="fmt(d?.finance?.avg_per_day)" />
        <StatCard icon="chart" color="#8b5cf6" label="Rata-rata / Klaim" :value="fmt(d?.finance?.avg_per_tx)" />
      </div>

      <!-- GA + Cash + Fleet -->
      <div class="stat-grid" style="margin-bottom:16px;">
        <StatCard icon="users" color="#0ea5e9" label="Driver Aktif (master)" :value="num(d?.ga?.total_drivers)" />
        <StatCard icon="megaphone" color="#f97316" label="Driver Paling Sering Klaim" :value="d?.ga?.top_driver || '—'" />
        <StatCard icon="calendar" color="#65a30d" label="Total Appointment" :value="num(d?.ga?.total_appt)" />
        <StatCard icon="credit-card" color="#10b981" :label="`Kasbon BBM Cair (${num(d?.cash?.total)} pengajuan)`" :value="fmt(d?.cash?.amount)" />
        <StatCard icon="car" color="#ec4899" label="Kendaraan Paling Efisien" :value="d?.fleet?.best_vehicle || '—'" />
        <StatCard icon="fuel" color="#64748b" label="Rata-rata Efisiensi (km/L)" :value="d?.fleet?.avg_kml || 0" />
      </div>

      <SectionCard title="Tren Nominal per Bulan" icon="chart"
                   description="Hanya klaim berstatus archived pada periode terpilih.">
        <div style="height:240px;"><canvas ref="cMonthly"></canvas></div>
      </SectionCard>

      <div class="stat-grid" style="margin-bottom:16px;">
        <SectionCard title="Frekuensi Klaim per Driver (Top 5)" icon="users"
                     description="Diurutkan berdasarkan jumlah klaim, bukan nominal.">
          <div style="height:220px;"><canvas ref="cFreq"></canvas></div>
        </SectionCard>
        <SectionCard title="Efisiensi per Kendaraan (periode)" icon="fuel"
                     description="Rata-rata km/L klaim archived pada periode terpilih.">
          <div style="height:220px;"><canvas ref="cEff"></canvas></div>
        </SectionCard>
      </div>

      <!-- Fleet Health -->
      <SectionCard v-if="vehicleHealth" title="Fleet Health (periode)" icon="truck"
                   description="Skor 0–100: 60% efisiensi + 20% kebaruan aktivitas + 20% volume. km/L kosong dianggap 10; unit dengan data = nopol yang punya klaim archived pada periode.">
        <template #actions>
          <StatusBadge tone="info" :label="`${vehicleHealth.total_units_with_data ?? vehicleHealth.total_active_units} unit dengan data`" />
          <StatusBadge :tone="vehicleHealth.avg_fleet_health >= 70 ? 'success' : vehicleHealth.avg_fleet_health >= 40 ? 'warning' : 'danger'"
                       :label="`Avg: ${vehicleHealth.avg_fleet_health}/100`" />
        </template>
        <DataTable :columns="FLEET_COLUMNS" :rows="vehicleHealth.units || []" row-key="nopol"
                   unit="unit" caption="Kesehatan armada"
                   empty-text="Tidak ada klaim archived pada periode ini.">
          <template #cell-nopol="{ row }"><b>{{ row.nopol }}</b></template>
          <template #cell-current_driver="{ row }">{{ row.current_driver || '—' }}</template>
          <template #cell-avg_kml="{ row }">{{ row.avg_kml || 0 }}</template>
          <template #cell-total_tx="{ row }">{{ num(row.total_tx) }}</template>
          <template #cell-total_nominal="{ row }">{{ fmt(row.total_nominal) }}</template>
          <template #cell-health_score="{ row }">
            <b :style="{ color: row.health_score >= 70 ? 'var(--success)' : row.health_score >= 40 ? 'var(--warning)' : 'var(--danger)' }">{{ row.health_score }}</b>/100
          </template>
          <template #cell-status="{ row }">
            <StatusBadge :tone="healthTone(row.status)" :label="healthLabel(row.status)" />
          </template>
        </DataTable>
      </SectionCard>
      <div v-else-if="vehicleHealthLoading" class="card card-pad muted" style="margin-bottom:16px;font-size:12px;">Memuat fleet health…</div>

      <SectionCard title="Top 5 Driver (Nominal)" icon="chart">
        <DataTable :columns="TOP_COLUMNS" :rows="d?.finance?.top_drivers || []" row-key="driver_name"
                   unit="driver" caption="Top 5 driver berdasarkan nominal"
                   empty-text="Tidak ada data pada rentang tanggal ini.">
          <template #cell-rank="{ index }"><b>{{ index + 1 }}</b></template>
          <template #cell-total="{ row }">{{ fmt(row.total) }}</template>
          <template #cell-tx_count="{ row }">{{ num(row.tx_count) }}</template>
        </DataTable>
      </SectionCard>
    </template>
  </div>
</template>
