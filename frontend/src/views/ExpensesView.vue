<script setup>
/**
 * Realisasi Pengeluaran (v2.99.0).
 *
 * Menjawab: berapa uang yang benar-benar terpakai tahun ini, terdiri dari apa,
 * dan berapa sisa kasbon yang belum dipertanggungjawabkan?
 *
 * Jembatan: Kasbon cair − Realisasi LPJ = Sisa dana di driver.
 * Total realisasi = Realisasi LPJ + voucher rekanan + klaim tunai.
 * Ketiganya beban BBM yang sama; dipisah hanya agar transaksi bisa ditelusuri.
 * Kasbon BUKAN pengeluaran final (hanya dana muka) — lihat routes_expense.py.
 */
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import PageHeader from '../components/PageHeader.vue'
import ReportMeta from '../components/ReportMeta.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import Modal from '../components/Modal.vue'
import Icon from '../components/Icon.vue'
import { csvLine, csvMeta, downloadCsv } from '../utils/csv.js'
import { BASIS_VERSION, REPORT_BASIS } from '../content/reportBasis.js'

const auth = useAuthStore()
const loading = ref(true)
const err = ref('')
const notice = ref('')
const generatedAt = ref('')

// Fase 3 (v2.102.0): periode datang dari context bar /cash (rentang tanggal),
// dipetakan ke tahun + bulan karena rekap pengeluaran dihitung per tahun.
const props = defineProps({ scope: { type: Object, default: null } })
const emit = defineEmits(['open-tab'])

function monthsFromScope(scope) {
  if (!scope?.start || !scope?.end) return null
  const y = Number(scope.end.slice(0, 4))
  const sy = Number(scope.start.slice(0, 4))
  const mf = sy === y ? Number(scope.start.slice(5, 7)) : 1
  const mt = Math.min(12, Math.max(mf, Number(scope.end.slice(5, 7))))
  return { year: y, monthFrom: mf, monthTo: mt, clipped: sy !== y }
}

const NAMA_BULAN = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
const now = new Date()
const _initial = monthsFromScope(props.scope)
const year = ref(_initial?.year ?? now.getFullYear())
const branch = ref(auth.role === 'admin' ? 'ALL' : (auth.user?.branch_code || ''))
// Server menentukan cakupan (v2.99.1): hanya Admin Pusat / Finance HO yang
// boleh memilih "Semua Cabang". Finance cabang terkunci ke cabangnya.
const allBranches = ref(auth.role === 'admin')
const monthFrom = ref(_initial?.monthFrom ?? 1)
const monthTo = ref(_initial?.monthTo ?? (now.getFullYear() === year.value ? now.getMonth() + 1 : 12))
const clipped = ref(!!_initial?.clipped)
const branches = ref([])

const recap = ref(null)
const display = ref(null)
const outstanding = ref({ total: 0, count: 0 })
const perBranchRaw = ref({})
const errors = ref({})

const zeros = () => Array(12).fill(0)
const vec = (obj, key) => (Array.isArray(obj?.[key]) ? obj[key] : zeros())
const sumSlice = (arr, from = monthFrom.value, to = monthTo.value) =>
  arr.slice(from - 1, to).reduce((a, b) => a + (Number(b) || 0), 0)

const fmtRupiah = (n) => 'Rp ' + new Intl.NumberFormat('id-ID').format(Math.round(Number(n) || 0))
const pct = (part, whole) => (whole > 0 ? ((part / whole) * 100).toFixed(1) + '%' : '—')

const rowsBulan = computed(() => {
  const kasbon = vec(display.value, 'kasbon')
  const lpj = vec(display.value, 'lpj')
  const voucher = vec(display.value, 'voucher')
  const klaim = vec(display.value, 'klaim')
  return Array.from({ length: monthTo.value - monthFrom.value + 1 }, (_, k) => {
    const i = monthFrom.value - 1 + k
    return {
      month: i + 1,
      label: NAMA_BULAN[i],
      kasbon: kasbon[i] || 0,
      lpj: lpj[i] || 0,
      voucher: voucher[i] || 0,
      klaim: klaim[i] || 0,
      sisa: (kasbon[i] || 0) - (lpj[i] || 0),
      total: (lpj[i] || 0) + (voucher[i] || 0) + (klaim[i] || 0),
    }
  })
})

const totals = computed(() => {
  const kasbon = sumSlice(vec(display.value, 'kasbon'))
  const lpj = sumSlice(vec(display.value, 'lpj'))
  const voucher = sumSlice(vec(display.value, 'voucher'))
  const klaim = sumSlice(vec(display.value, 'klaim'))
  return { kasbon, lpj, voucher, klaim, sisa: kasbon - lpj, total: lpj + voucher + klaim }
})

const perBranch = computed(() => {
  const whole = totals.value.total
  return Object.entries(perBranchRaw.value).map(([code, v]) => {
    const kasbon = sumSlice(vec(v, 'kasbon'))
    const lpj = sumSlice(vec(v, 'lpj'))
    const voucher = sumSlice(vec(v, 'voucher'))
    const klaim = sumSlice(vec(v, 'klaim'))
    const total = lpj + voucher + klaim
    return { code, name: v.name, kasbon, lpj, voucher, klaim, total, share: pct(total, whole) }
  }).sort((a, b) => b.total - a.total)
})

const periodLabel = computed(() =>
  `${NAMA_BULAN[monthFrom.value - 1]}–${NAMA_BULAN[monthTo.value - 1]} ${year.value}`)

const isYtd = computed(() =>
  year.value === now.getFullYear() && monthTo.value === now.getMonth() + 1 && monthFrom.value === 1)

const scopeLabel = computed(() => {
  if (branch.value === 'ALL') return 'Semua cabang aktif'
  const b = branches.value.find((x) => x.code === branch.value)
  return b ? `${b.code} — ${b.name}` : branch.value
})

const pesanErrCabang = computed(() =>
  Object.entries(errors.value).map(([c, e]) => `${c}: ${e}`).join(' · '))

async function load() {
  loading.value = true
  err.value = ''
  try {
    const d = await api(`/api/expenses/recap?year=${year.value}&branch=${branch.value}`)
    recap.value = d
    display.value = d.display || { name: '—', kasbon: [], lpj: [], voucher: [], klaim: [], total: [] }
    branches.value = d.branches || []
    perBranchRaw.value = branch.value === 'ALL' ? (d.per_branch || {}) : {}
    errors.value = d.errors || {}
    allBranches.value = d.scope?.all_branches ?? (auth.role === 'admin')
    if (!allBranches.value && d.selected && d.selected !== 'ALL') branch.value = d.selected
    outstanding.value = d.outstanding || { total: 0, count: 0 }
    generatedAt.value = new Date().toLocaleString('id-ID')
  } catch (e) {
    err.value = e?.data?.error || e?.message || 'Gagal memuat rekap pengeluaran'
  } finally {
    loading.value = false
  }
}

watch(() => props.scope, (s) => {
  const m = monthsFromScope(s)
  if (!m) return
  if (m.year === year.value && m.monthFrom === monthFrom.value && m.monthTo === monthTo.value) return
  year.value = m.year
  monthFrom.value = m.monthFrom
  monthTo.value = m.monthTo
  clipped.value = m.clipped
  load()
})

// === Drill-down ===
const detail = ref({ open: false, month: null, loading: false, error: '', sections: [] })
const DETAIL_CATS = [['kasbon', 'Kasbon Cair'], ['lpj', 'Realisasi LPJ'], ['voucher', 'Voucher Rekanan'], ['klaim', 'Klaim Tunai']]

const BULAN_COLUMNS = [
  { key: 'label', label: 'Bulan' },
  { key: 'kasbon', label: 'Kasbon Cair', align: 'right' },
  { key: 'lpj', label: 'Realisasi LPJ', align: 'right' },
  { key: 'voucher', label: 'Voucher BBM', align: 'right' },
  { key: 'klaim', label: 'Klaim Tunai', align: 'right' },
  { key: 'sisa', label: 'Sisa', align: 'right' },
  { key: 'total', label: 'Total Realisasi', align: 'right' },
  { key: 'aksi', label: '', align: 'right' },
]
const BRANCH_COLUMNS = [
  { key: 'cabang', label: 'Cabang' },
  { key: 'kasbon', label: 'Kasbon Cair', align: 'right' },
  { key: 'lpj', label: 'Realisasi LPJ', align: 'right' },
  { key: 'voucher', label: 'Voucher BBM', align: 'right' },
  { key: 'klaim', label: 'Klaim Tunai', align: 'right' },
  { key: 'total', label: 'Total Realisasi', align: 'right' },
  { key: 'share', label: 'Porsi', align: 'right' },
]
const DETAIL_COLUMNS = [
  { key: 'branch_code', label: 'Cabang' },
  { key: 'date', label: 'Tanggal' },
  { key: 'ref', label: 'Referensi' },
  { key: 'description', label: 'Keterangan' },
  { key: 'amount', label: 'Nilai', align: 'right' },
]
const bulanRowClass = (r) => (r.total > 0 || r.kasbon > 0 ? 'bulan-aktif' : '')

async function openDetail(month) {
  detail.value = { open: true, month, loading: true, error: '', sections: [] }
  try {
    const results = await Promise.all(DETAIL_CATS.map(([category]) =>
      api('/api/expenses/detail', { params: { year: year.value, month, branch: branch.value, category } })
    ))
    detail.value.sections = results.map((r, i) => ({
      key: DETAIL_CATS[i][0],
      label: DETAIL_CATS[i][1],
      rows: r.rows || [],
      total: r.total || 0,
      errors: r.errors || {},
    }))
  } catch (e) {
    detail.value.error = e?.data?.error || e?.message || 'Gagal memuat rincian'
  } finally {
    detail.value.loading = false
  }
}

function closeDetail() { detail.value.open = false }

// === CSV ===
function exportCsv() {
  notice.value = ''
  if (!rowsBulan.value.length) { notice.value = 'Tidak ada data untuk diekspor.'; return }
  const header = ['Bulan', 'Kasbon Cair', 'Realisasi LPJ', 'Voucher Rekanan', 'Klaim Tunai', 'Sisa Kasbon', 'Total Realisasi']
  // v2.113.2: kop CSV sama dengan PDF & kartu meta (periode, cakupan, dasar
  // hitung, waktu dibuat) — file ekspor bisa diaudit tanpa membuka layar.
  const lines = [
    csvMeta(`Realisasi Pengeluaran — ${scopeLabel.value}`, header.length),
    csvMeta(`Periode ${periodLabel.value}${isYtd.value ? ' (YTD)' : ''}`, header.length),
    csvMeta(`Cakupan ${scopeLabel.value}`, header.length),
    csvMeta(`Dasar hitung (${BASIS_VERSION}): ${REPORT_BASIS.realisasi}`, header.length),
    csvMeta(`Dibuat: ${generatedAt.value}`, header.length),
    csvLine(header),
    ...rowsBulan.value.map((r) => csvLine([r.label, r.kasbon, r.lpj, r.voucher, r.klaim, r.sisa, r.total])),
    csvLine(['TOTAL', totals.value.kasbon, totals.value.lpj, totals.value.voucher, totals.value.klaim, totals.value.sisa, totals.value.total]),
  ]
  downloadCsv(`realisasi_pengeluaran_${branch.value}_${year.value}_${monthFrom.value}-${monthTo.value}.csv`, lines)
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader icon="chart" title="Realisasi Pengeluaran"
                subtitle="Uang yang benar-benar terpakai: LPJ BBM + voucher rekanan + klaim tunai, dengan jembatan kasbon">
      <div v-if="allBranches" class="field" style="width:190px;">
        <select class="select" v-model="branch" aria-label="Cabang" @change="load">
          <option value="ALL">Semua Cabang</option>
          <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }}</option>
        </select>
      </div>
      <div v-else class="field" style="width:190px;">
        <label>Cabang</label>
        <input class="input" :value="scopeLabel" disabled />
      </div>
    </PageHeader>

    <div v-if="notice" class="alert alert-info" role="status" style="margin-bottom:12px;">{{ notice }}</div>

    <div v-if="loading"><LoadingState :rows="5" label="Memuat rekap pengeluaran…" /></div>
    <div v-else-if="err"><ErrorState :message="err" @retry="load" /></div>
    <template v-else>
      <ReportMeta
        title="Realisasi Pengeluaran"
        question="Berapa uang yang benar-benar terpakai pada periode ini, terdiri dari apa, dan berapa kasbon yang belum dipertanggungjawabkan?"
        :period="periodLabel + (isYtd ? ' (YTD)' : '')"
        :scope="scopeLabel"
        source="fuel_cash_requests, transactions (CASH_LPJ, CLAIM voucher, CLAIM tunai)"
        :basis="`${BASIS_VERSION} — ${REPORT_BASIS.realisasi}`"
        exclusions="Air minum & overtime belum menyimpan nominal; kasbon bukan pengeluaran final; kanal cash/klaim/voucher tidak dihitung dua kali"
        :generated-at="generatedAt"
        :rows="rowsBulan.length + ' bulan'"
      />

      <FilterBar :result-count="rowsBulan.length" unit="bulan">
        <div class="row" style="gap:10px;align-items:center;">
          <b>{{ periodLabel }}</b>
          <span v-if="clipped" class="muted" style="font-size:11px;color:var(--danger);">
            Rekap pengeluaran dihitung per tahun; rentang lintas tahun dipotong ke {{ year }}.
          </span>
        </div>
        <template #meta>
          <button class="btn btn-sm" @click="exportCsv"><Icon name="download" :size="14" /> Ekspor CSV</button>
          <button class="btn btn-sm" @click="load"><Icon name="refresh" :size="14" /> Muat ulang</button>
        </template>
      </FilterBar>

      <div v-if="pesanErrCabang" class="alert alert-error" style="margin-bottom:12px;">
        Sebagian cabang gagal dihitung: {{ pesanErrCabang }}
      </div>

      <!-- Jembatan kas + kartu realisasi. v2.104.0: tiap angka bisa diklik ke
           daftar baris sumber di tab operasional (bukan sekadar angka). -->
      <div class="row" style="gap:12px;flex-wrap:wrap;margin-bottom:12px;">
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             data-testid="open-kasbon-cair"
             @click="emit('open-tab', { tab: 'kasbon', filters: { kasbon: 'cair' }, label: 'Kasbon cair' })">
          <div class="muted aq-label"><Icon name="wallet" :size="14" /> Kasbon BBM Cair</div>
          <b style="font-size:21px;" class="tnum">{{ fmtRupiah(totals.kasbon) }}</b>
          <div class="muted" style="font-size:10px;">Dana muka — belum tentu terpakai · klik untuk lihat baris</div>
        </button>
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             data-testid="open-lpj-sah"
             @click="emit('open-tab', { tab: 'bbm', filters: { bbmTab: 'history', bbmType: 'CASH_LPJ' }, label: 'LPJ sah' })">
          <div class="muted aq-label"><Icon name="receipt" :size="14" /> Realisasi LPJ</div>
          <b style="font-size:21px;" class="tnum">{{ fmtRupiah(totals.lpj) }}</b>
          <div class="muted" style="font-size:10px;">Dipertanggungjawabkan driver · klik untuk lihat baris</div>
        </button>
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             data-testid="open-voucher"
             @click="emit('open-tab', { tab: 'voucher', label: 'Voucher rekanan' })">
          <div class="muted aq-label"><Icon name="credit-card" :size="14" /> Voucher Rekanan</div>
          <b style="font-size:21px;" class="tnum">{{ fmtRupiah(totals.voucher) }}</b>
          <div class="muted" style="font-size:10px;">Pemakaian voucher sah · klik untuk buka tagihan</div>
        </button>
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             data-testid="open-klaim"
             @click="emit('open-tab', { tab: 'bbm', filters: { bbmTab: 'history', bbmType: 'CLAIM' }, label: 'Klaim tunai' })">
          <div class="muted aq-label"><Icon name="fuel" :size="14" /> Klaim Tunai</div>
          <b style="font-size:21px;" class="tnum">{{ fmtRupiah(totals.klaim) }}</b>
          <div class="muted" style="font-size:10px;">Driver menalangi, kantor mengganti · klik untuk lihat baris</div>
        </button>
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             :style="totals.sisa < 0 ? 'border-color:var(--danger)' : ''"
             data-testid="open-sisa-kasbon"
             @click="emit('open-tab', { tab: 'kasbon', filters: { kasbon: 'cair' }, label: 'Sisa Kasbon' })">
          <div class="muted aq-label"><Icon name="chart" :size="14" /> Sisa Kasbon</div>
          <b style="font-size:21px;" :style="totals.sisa < 0 ? 'color:var(--danger)' : ''" class="tnum">{{ fmtRupiah(totals.sisa) }}</b>
          <div class="muted" style="font-size:10px;">Kasbon cair − LPJ · klik untuk lihat baris</div>
        </button>
        <button type="button" class="card card-pad grow aq-link" style="min-width:190px;text-align:left;"
             :style="outstanding.total > 0 ? 'border-color:var(--warning)' : ''"
             data-testid="open-kasbon-queue"
             @click="emit('open-tab', { tab: 'kasbon', filters: { kasbon: 'outstanding' }, label: 'Dana di Driver' })">
          <div class="muted aq-label"><Icon name="truck" :size="14" /> Dana di Driver</div>
          <b style="font-size:21px;color:var(--warning);" class="tnum">{{ fmtRupiah(outstanding.total) }}</b>
          <div class="muted" style="font-size:10px;">{{ outstanding.count }} kasbon belum LPJ · klik untuk buka antrean</div>
        </button>
      </div>

      <div class="row" style="gap:12px;flex-wrap:wrap;margin-bottom:16px;">
        <div class="card card-pad grow" style="min-width:200px;background:var(--primary-soft, rgba(25,103,210,.08));">
          <div class="muted aq-label">Total Realisasi {{ year }}</div>
          <b style="font-size:24px;" class="tnum">{{ fmtRupiah(totals.total) }}</b>
          <div class="muted" style="font-size:10px;">LPJ sah + voucher rekanan + klaim tunai (bukan kasbon)</div>
        </div>
      </div>

      <!-- Tabel bulanan -->
      <SectionCard title="Per Bulan" icon="calendar"
                   :description="`${display?.name || '—'} · ${periodLabel}. Klik Rincian untuk melihat transaksi sumber.`">
        <DataTable :columns="BULAN_COLUMNS" :rows="rowsBulan" row-key="label"
                   :row-class="bulanRowClass" unit="bulan" caption="Realisasi pengeluaran per bulan">
          <template #cell-kasbon="{ row }">{{ row.kasbon ? fmtRupiah(row.kasbon) : '—' }}</template>
          <template #cell-lpj="{ row }">{{ row.lpj ? fmtRupiah(row.lpj) : '—' }}</template>
          <template #cell-voucher="{ row }">{{ row.voucher ? fmtRupiah(row.voucher) : '—' }}</template>
          <template #cell-klaim="{ row }">{{ row.klaim ? fmtRupiah(row.klaim) : '—' }}</template>
          <template #cell-sisa="{ row }">
            <span :style="row.sisa < 0 ? 'color:var(--danger)' : ''">{{ row.sisa ? fmtRupiah(row.sisa) : '—' }}</span>
          </template>
          <template #cell-total="{ row }"><b>{{ row.total ? fmtRupiah(row.total) : '—' }}</b></template>
          <template #cell-aksi="{ row }">
            <button class="btn btn-sm" @click="openDetail(row.month)">Rincian</button>
          </template>
          <template #table-footer>
            <tr style="font-weight:700;">
              <td>Total {{ periodLabel }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.kasbon) }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.lpj) }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.voucher) }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.klaim) }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.sisa) }}</td>
              <td style="text-align:right;">{{ fmtRupiah(totals.total) }}</td>
              <td></td>
            </tr>
          </template>
        </DataTable>
      </SectionCard>

      <!-- Per cabang -->
      <SectionCard v-if="perBranch.length" title="Per Cabang" icon="building"
                   :description="`${periodLabel} — porsi dihitung dari total realisasi semua cabang.`">
        <DataTable :columns="BRANCH_COLUMNS" :rows="perBranch" row-key="code" unit="cabang"
                   caption="Realisasi pengeluaran per cabang">
          <template #cell-cabang="{ row }"><b>{{ row.code }}</b> — {{ row.name }}</template>
          <template #cell-kasbon="{ row }">{{ fmtRupiah(row.kasbon) }}</template>
          <template #cell-lpj="{ row }">{{ fmtRupiah(row.lpj) }}</template>
          <template #cell-voucher="{ row }">{{ fmtRupiah(row.voucher) }}</template>
          <template #cell-klaim="{ row }">{{ fmtRupiah(row.klaim) }}</template>
          <template #cell-total="{ row }"><b>{{ fmtRupiah(row.total) }}</b></template>
          <template #cell-share="{ row }">{{ row.share }}</template>
        </DataTable>
      </SectionCard>

      <!-- Definisi & pengecualian -->
      <SectionCard title="Cara membaca laporan ini" icon="info">
        <ul class="muted explain-list">
          <li><b>Kasbon cair</b> = uang muka yang sudah diserahkan ke driver (handover_at terisi). Bukan pengeluaran final.</li>
          <li><b>Realisasi LPJ</b> = LPJ kasbon yang sah (verified_ga/archived).</li>
          <li><b>Voucher rekanan</b> = pemakaian di SPBU mitra yang ditagihkan ke kantor, dihitung sekali saat pemakaian.</li>
          <li><b>Klaim tunai</b> = driver menalangi pembelian lalu kantor mengganti. Bukan voucher, bukan LPJ.</li>
          <li><b>Total realisasi</b> = LPJ sah + voucher rekanan + klaim tunai. Tiga kanal, satu beban — tidak dihitung dua kali.</li>
          <li><b>Sisa kasbon</b> = kasbon cair − LPJ. Nilai negatif berarti LPJ melebihi dana muka dan perlu ditelusuri.</li>
          <li>Air minum dan overtime belum masuk karena sistem belum menyimpan nominalnya — bukan dianggap nol.</li>
        </ul>
      </SectionCard>
    </template>

    <!-- Modal drill-down -->
    <Modal v-if="detail.open" wide
           :title="`Rincian ${NAMA_BULAN[detail.month - 1]} ${year} — ${scopeLabel}`"
           @close="closeDetail">
      <div v-if="detail.loading" class="muted" style="font-size:12px;">Memuat rincian…</div>
      <div v-else-if="detail.error" class="alert alert-error">{{ detail.error }}</div>
      <template v-else>
        <div v-for="s in detail.sections" :key="s.key" style="margin-bottom:14px;">
          <div class="row" style="gap:8px;margin-bottom:6px;">
            <b style="font-size:13px;">{{ s.label }}</b>
            <div class="spacer"></div>
            <b style="font-size:13px;" class="tnum">{{ fmtRupiah(s.total) }}</b>
          </div>
          <div v-if="Object.keys(s.errors).length" class="muted" style="font-size:11px;color:var(--danger);">
            Gagal: {{ Object.entries(s.errors).map(([c, e]) => `${c}: ${e}`).join(' · ') }}
          </div>
          <DataTable :columns="DETAIL_COLUMNS" :rows="s.rows" row-key="ref" unit="baris"
                     :caption="`Rincian ${s.label}`" empty-text="Tidak ada baris.">
            <template #cell-branch_code="{ row }">{{ row.branch_code }}</template>
            <template #cell-date="{ row }"><span class="muted" style="font-size:11px;">{{ row.date }}</span></template>
            <template #cell-ref="{ row }"><b>{{ row.ref }}</b></template>
            <template #cell-description="{ row }">
              {{ row.description }}<span v-if="row.party"> · {{ row.party }}</span>
            </template>
            <template #cell-amount="{ row }">{{ fmtRupiah(row.amount) }}</template>
          </DataTable>
        </div>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
/* Kartu KPI yang bisa diklik → daftar baris sumber (v2.104.0). */
.aq-link {
  cursor: pointer; text-align: left; font-size: inherit; color: inherit;
  transition: border-color .15s ease, transform .15s ease;
}
.aq-link:hover { transform: translateY(-1px); border-color: var(--primary, #2563eb); }
.aq-link:focus-visible { outline: 2px solid var(--primary, #2563eb); outline-offset: 2px; }
.aq-label { font-size: 12px; display: flex; align-items: center; gap: 6px; }
.bulan-aktif td { background: var(--primary-soft, rgba(25,103,210,.05)); }
.explain-list { font-size: 12px; margin: 0; padding-left: 18px; line-height: 1.7; }
</style>
