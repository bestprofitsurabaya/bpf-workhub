<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import EmptyState from '../components/EmptyState.vue'
import PageHeader from '../components/PageHeader.vue'
import ReportMeta from '../components/ReportMeta.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatCard from '../components/StatCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Icon from '../components/Icon.vue'
import { formatDateTime, formatRupiah, transactionStatusLabel } from '../utils/format.js'
import { csvLine, csvMeta, downloadCsv } from '../utils/csv.js'
import { BASIS_VERSION, REPORT_BASIS } from '../content/reportBasis.js'

function localISO(d) {
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd}`
}

// Fase 3 (v2.102.0): periode datang dari context bar /cash agar Rekap,
// Realisasi, dan Analisis memakai rentang yang sama.
const props = defineProps({ scope: { type: Object, default: null } })
const auth = useAuthStore()
const today = localISO(new Date())
const start = ref(props.scope?.start || localISO(new Date(Date.now() - 29 * 864e5)))
const end = ref(props.scope?.end || today)
const driver = ref('')
const nopol = ref('')
const txType = ref('')
const rows = ref([])
const summary = ref(null)
const total = ref(0)
const totalPages = ref(1)
const page = ref(1)
const PER_PAGE = 50
const loading = ref(true)
const err = ref('')
const notice = ref('')
const generatedAt = ref('')

const COLUMNS = [
  { key: 'display_id', label: 'ID' },
  { key: 'driver_name', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'bbm_type', label: 'BBM' },
  { key: 'jenis', label: 'Jenis' },
  { key: 'nominal', label: 'Nominal' },
  { key: 'liter', label: 'Liter' },
  { key: 'created_at', label: 'Tanggal' },
  { key: 'status', label: 'Status' },
]

const fmt = formatRupiah
const num = (n) => Number(n || 0).toLocaleString('id-ID')
const typeLabel = (t) => (t === 'CASH_LPJ' ? 'LPJ Kasbon' : 'Klaim BBM')

const STATUS_TONE = {
  pending: 'warning',
  modified: 'neutral',
  verified_ga: 'info',
  os_finance: 'accent',
  archived: 'success',
  rejected: 'danger',
}

async function load(resetPage = true) {
  loading.value = true; err.value = ''; notice.value = ''
  if (resetPage) page.value = 1
  try {
    const d = await api('/api/transactions/archive', {
      params: {
        start_date: start.value, end_date: end.value,
        driver: driver.value, nopol: nopol.value, type: txType.value,
        limit: PER_PAGE, page: page.value,
      },
    })
    rows.value = d.data || []
    summary.value = d.summary
    total.value = d.total || 0
    totalPages.value = d.total_pages || 1
    generatedAt.value = new Date().toLocaleString('id-ID')
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

watch(() => props.scope, (s) => {
  if (!s?.start || !s?.end) return
  if (s.start === start.value && s.end === end.value) return
  start.value = s.start
  end.value = s.end
  load(true)
})

function changePage(p) {
  page.value = p
  load(false)
}

function pdfParams() {
  const p = new URLSearchParams({
    start_date: start.value, end_date: end.value,
    driver: driver.value, nopol: nopol.value, type: txType.value,
  })
  return p.toString()
}

function openPdf(dl) {
  if (!total.value) { notice.value = 'Tidak ada data pada filter ini — PDF tidak dibuat.'; return }
  window.open('/admin/rekap/pdf?' + pdfParams() + (dl ? '&dl=1' : ''), dl ? '_self' : '_blank')
}

async function exportCsv() {
  notice.value = ''
  try {
    const d = await api('/api/transactions/archive', {
      params: {
        start_date: start.value, end_date: end.value,
        driver: driver.value, nopol: nopol.value, type: txType.value,
        limit: 5000, page: 1,
      },
    })
    const data = d.data || []
    if (!data.length) { notice.value = 'Tidak ada data pada filter ini — CSV tidak dibuat.'; return }
    const header = ['ID', 'Driver', 'Nopol', 'BBM', 'Jenis', 'Nominal', 'Liter', 'km/L', 'Tanggal', 'Status']
    // v2.104.0: CSV membawa meta yang sama dengan PDF & UI (periode, cabang,
    // dasar hitung, waktu dibuat) — file export bisa diaudit sendiri.
    // v2.113.2: dasar hitung & format file memakai helper bersama.
    const lines = [
      csvMeta('Rekap Klaim BBM', header.length),
      csvMeta(`Periode ${start.value} s/d ${end.value}`, header.length),
      csvMeta(`Cabang ${(auth.user?.branch_code || '-').toUpperCase()}`, header.length),
      csvMeta(`Dasar hitung (${BASIS_VERSION}): ${REPORT_BASIS.rekap}`, header.length),
      csvMeta(`Dibuat: ${generatedAt.value}`, header.length),
      csvLine(header),
      ...data.map((t) => csvLine([
        t.display_id, t.driver_name, t.nopol, t.bbm_type, typeLabel(t.transaction_type),
        Number(t.nominal || 0), Number(t.liter || 0).toFixed(2),
        Number(t.km_per_liter || 0).toFixed(2), t.created_at, transactionStatusLabel(t.status),
      ])),
    ]
    downloadCsv(`rekap_klaim_bbm_${start.value}_${end.value}.csv`, lines)
    if ((d.total || 0) > data.length) {
      notice.value = `CSV berisi ${data.length} dari ${d.total} baris (batas ekspor 5.000). Persempit periode untuk data lengkap.`
    }
  } catch (e) { notice.value = e.message || 'Gagal mengekspor CSV.' }
}

const kpi = computed(() => ({
  rows: total.value,
  nominal: summary.value?.total_nominal ?? 0,
  liter: summary.value?.total_liter ?? 0,
  kml: summary.value?.avg_kml ?? 0,
}))

onMounted(load)
</script>

<template>
  <div>
    <PageHeader icon="receipt" title="Rekap Klaim BBM" subtitle="Klaim final: sudah dibayar/diarsipkan + LPJ kasbon yang sah — nilai, liter, dan efisiensi per periode" />

    <ReportMeta
      title="Rekap Klaim BBM"
      question="Berapa biaya BBM yang sudah final pada periode ini (klaim dibayar/diarsipkan + LPJ sah), berapa nilainya, dan seberapa efisien pemakaiannya?"
      :period="`${start} s/d ${end}`"
      scope="Cabang aktif sesuai sesi login"
      source="Tabel transactions (klaim BBM & LPJ kasbon)"
      :basis="`${BASIS_VERSION} — ${REPORT_BASIS.rekap}`"
      exclusions="Klaim pending/verified_ga (belum dibayar) dan rejected tidak dihitung"
      :generated-at="generatedAt"
      :rows="total"
    />

    <FilterBar :result-count="total" unit="entri">
      <div class="field" style="margin:0;min-width:140px;"><label>Driver</label><input class="input" v-model="driver" placeholder="Semua driver" @keyup.enter="load(true)" /></div>
      <div class="field" style="margin:0;min-width:140px;"><label>Nopol</label><input class="input" v-model="nopol" placeholder="Semua nopol" @keyup.enter="load(true)" /></div>
      <div class="field" style="margin:0;min-width:140px;"><label>Jenis</label>
        <select class="select" v-model="txType">
          <option value="">Semua</option>
          <option value="CLAIM">Klaim BBM</option>
          <option value="CASH_LPJ">LPJ Kasbon</option>
        </select>
      </div>
      <button class="btn btn-primary" @click="load(true)">
        <Icon name="search" :size="14" /> Tampilkan
      </button>
      <template #meta>
        <button class="btn btn-sm" @click="exportCsv"><Icon name="download" :size="14" /> Ekspor CSV</button>
        <button class="btn btn-sm" @click="openPdf(false)"><Icon name="file" :size="14" /> Pratinjau PDF</button>
        <button class="btn btn-sm btn-primary" @click="openPdf(true)"><Icon name="download" :size="14" /> Unduh PDF</button>
      </template>
    </FilterBar>

    <p class="muted" style="font-size:11px;margin:-6px 0 12px;">
      Periode: {{ start }} s/d {{ end }} (dari bar di atas).
    </p>

    <div v-if="notice" class="alert alert-info" role="status" style="margin-bottom:12px;">{{ notice }}</div>

    <div v-if="!loading && !err && summary" class="stat-grid" style="margin-bottom:16px;">
      <StatCard icon="receipt" color="#2563eb" label="Klaim Final" :value="num(kpi.rows)" />
      <StatCard icon="wallet" color="#059669" label="Total Nominal" :value="fmt(kpi.nominal)" />
      <StatCard icon="fuel" color="#d97706" label="Total Liter" :value="`${num(kpi.liter)} L`" />
      <StatCard icon="chart" color="#8b5cf6" label="Rata-rata km/L" :value="kpi.kml" />
    </div>

    <DataTable :columns="COLUMNS" :rows="rows" :loading="loading" :error="err"
               :page="page" :page-count="totalPages" :total="total" unit="entri"
               caption="Rekap klaim BBM final" @update:page="changePage" @retry="load(true)">
      <template #cell-display_id="{ row }"><b>{{ row.display_id }}</b></template>
      <template #cell-jenis="{ row }">
        <span class="badge badge-gray">{{ typeLabel(row.transaction_type) }}</span>
      </template>
      <template #cell-nominal="{ row }">{{ fmt(row.nominal) }}</template>
      <template #cell-liter="{ row }">{{ Number(row.liter || 0).toFixed(2) }}</template>
      <template #cell-created_at="{ row }">
        <span class="muted">{{ formatDateTime(row.created_at) }}</span>
      </template>
      <template #cell-status="{ row }">
        <StatusBadge :tone="STATUS_TONE[row.status] || 'neutral'" :label="transactionStatusLabel(row.status)" />
      </template>
      <template #empty>
        <EmptyState message="Tidak ada data pada filter ini. Coba longgarkan periode atau kosongkan driver/nopol."
                    icon="search" />
      </template>
    </DataTable>
  </div>
</template>
