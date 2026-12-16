<script setup>
/**
 * Voucher Rekanan (v2.107.0) — meja kerja finance untuk alur BBM ketiga.
 *
 * Voucher BUKAN klaim (driver tidak menalangi) dan BUKAN kasbon (kantor tidak
 * menyerahkan uang ke driver): SPBU mitra memberi voucher + blanko, driver
 * memakainya, lalu kantor membayar mitra per periode. Karena itu:
 *   - pemakaian diverifikasi GA (beban BBM dihitung sekali),
 *   - tagihan periode mengunci voucher (settlement_id) agar tidak ditagih dua kali,
 *   - pembayaran tagihan adalah kas keluar, bukan beban baru.
 */
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import Modal from './Modal.vue'
import SectionCard from './SectionCard.vue'
import DataTable from './DataTable.vue'
import FilterBar from './FilterBar.vue'
import RowMenu from './RowMenu.vue'
import StatusBadge from './StatusBadge.vue'
import ConfirmDialog from './ConfirmDialog.vue'
import EmptyState from './EmptyState.vue'
import Icon from './Icon.vue'
import { useStepupStore } from '../stores/stepup'
import { useAuthStore } from '../stores/auth'
import { formatDateTime } from '../utils/format.js'

const stepup = useStepupStore()
const auth = useAuthStore()

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const fmtRp = (n) => 'Rp ' + (Number(n) || 0).toLocaleString('id-ID')
const fmtDate = (v) => (v ? String(v).slice(0, 10).split('-').reverse().join('-') : '-')
const localISO = (d) => {
  const p = (x) => String(x).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

const loading = ref(true)
const busy = ref(false)
const msg = ref('')
const err = ref('')

const PENDING_COLUMNS = [
  { key: 'display_id', label: 'No.' },
  { key: 'created_at', label: 'Tanggal' },
  { key: 'driver', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'partner', label: 'SPBU / Nota' },
  { key: 'nominal', label: 'Nilai' },
  { key: 'liter', label: 'Liter' },
  { key: 'foto', label: 'Foto' },
  { key: 'aksi', label: '', align: 'right' },
]
const UNSETTLED_COLUMNS = [
  { key: 'select', label: '' },
  { key: 'created_at', label: 'Tanggal' },
  { key: 'driver', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'partner', label: 'SPBU / Nota' },
  { key: 'voucher_value', label: 'Nilai' },
  { key: 'daily_code', label: 'Kode' },
  { key: 'nominal', label: 'Total' },
  { key: 'pdf', label: 'PDF', align: 'right' },
]
const SETTLEMENT_COLUMNS = [
  { key: 'display_id', label: 'No.' },
  { key: 'period', label: 'Periode' },
  { key: 'partner', label: 'SPBU Mitra' },
  { key: 'invoice_no', label: 'Invoice' },
  { key: 'voucher_count', label: 'Voucher' },
  { key: 'total_amount', label: 'Total' },
  { key: 'status', label: 'Status' },
  { key: 'aksi', label: 'Aksi', align: 'right' },
]
const DETAIL_COLUMNS = [
  { key: 'display_id', label: 'No.' },
  { key: 'created_at', label: 'Tanggal' },
  { key: 'driver_name', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'nota_no', label: 'Nota' },
  { key: 'nominal', label: 'Total' },
]

const summary = ref(null)
const pending = ref([])
const unsettled = ref([])
const settlements = ref([])
const selectedIds = ref([])
const detail = ref(null)
const detailLoading = ref(false)

const start = ref(localISO(new Date(Date.now() - 29 * 864e5)))
const end = ref(localISO(new Date()))
const form = ref({ invoice_no: '', notes: '', partner: '' })

const isFinance = computed(() => ['finance', 'admin'].includes(auth.role))
const isGa = computed(() => ['ga', 'admin'].includes(auth.role))
const selectedTotal = computed(() =>
  unsettled.value.filter((r) => selectedIds.value.includes(r.id))
    .reduce((s, r) => s + Number(r.nominal || 0), 0))
const allSelected = computed(() =>
  unsettled.value.length > 0 && selectedIds.value.length === unsettled.value.length)

function toggleAll(e) {
  selectedIds.value = e.target.checked ? unsettled.value.map((r) => r.id) : []
}
function toggle(id) {
  selectedIds.value = selectedIds.value.includes(id)
    ? selectedIds.value.filter((x) => x !== id)
    : [...selectedIds.value, id]
}

async function loadSummary() {
  summary.value = await api('/api/voucher/summary')
}
async function loadPending() {
  const r = await api('/api/voucher/pending')
  pending.value = r?.data || []
}
async function loadUnsettled() {
  const r = await api('/api/voucher/unsettled', { params: { start: start.value, end: end.value } })
  unsettled.value = r?.data || []
  selectedIds.value = selectedIds.value.filter((id) => unsettled.value.some((r) => r.id === id))
}
async function loadSettlements() {
  settlements.value = await api('/api/voucher/settlements')
}

async function reload() {
  loading.value = true
  err.value = ''
  try {
    await Promise.all([loadSummary(), loadPending(), loadUnsettled(), loadSettlements()])
  } catch (e) {
    err.value = e?.data?.error || e.message || 'Gagal memuat data voucher'
  } finally {
    loading.value = false
  }
}

async function verify(row) {
  if (row.ml_anomaly_flag) { await verifyFull(row); return }
  if (busy.value) return
  const ok = await ask(
    `Verifikasi voucher ${row.display_id}? Pastikan foto ODO, nota + ODO, dan struk sesuai.`,
    { title: 'Verifikasi voucher', confirmText: 'Ya, verifikasi' },
  )
  if (!ok) return
  busy.value = true
  msg.value = ''
  try {
    // v2.121.0: verifikasi voucher kini butuh step-up PIN (keputusan bernilai
    // uang). Bila grant belum ada, modal PIN terbuka lalu aksi diulang.
    const r = await stepup.require(
      () => api(`/api/voucher/verify/${row.id}`, { method: 'POST' }),
      `memverifikasi voucher ${row.display_id || row.id}`,
    )
    if (!r) return
    msg.value = r?.msg || 'Voucher diverifikasi'
    await reload()
  } catch (e) {
    msg.value = ''
    err.value = e?.data?.msg || e.message
  } finally {
    busy.value = false
  }
}

/**
 * v2.108.0 (audit F1): voucher ber-flag anomali tidak boleh buntu.
 * GA memeriksa foto, lalu satu klik menjalankan dua langkah:
 *   1. POST /api/queue/anomaly-clear/<id> — wajib step-up PIN, mencatat
 *      siapa yang menyaksikan pemeriksaan (anomaly_cleared_by).
 *   2. POST /api/voucher/verify/<id> — baru boleh lanjut setelah bersih.
 * Bila user membatalkan PIN, tidak ada perubahan status.
 */
async function verifyFull(row) {
  if (busy.value) return
  const ok = await ask(
    `Verifikasi penuh voucher ${row.display_id}? Voucher ini ditandai anomali. `
    + 'Periksa foto ODO, nota + ODO, dan struk. Setelah Anda konfirmasi dengan PIN, '
    + 'anomali dicatat sebagai diperiksa dan voucher diverifikasi.',
    { title: 'Verifikasi penuh voucher', confirmText: 'Ya, verifikasi penuh' },
  )
  if (!ok) return
  busy.value = true
  msg.value = ''
  err.value = ''
  try {
    const cleared = await stepup.require(
      () => api(`/api/queue/anomaly-clear/${row.id}`, { method: 'POST' }),
      'memeriksa anomali voucher')
    if (!cleared) return
    const r = await api(`/api/voucher/verify/${row.id}`, { method: 'POST' })
    msg.value = r?.msg || 'Voucher diverifikasi'
    await reload()
  } catch (e) {
    msg.value = ''
    err.value = e?.data?.msg || e.message
  } finally {
    busy.value = false
  }
}

async function createSettlement() {
  if (!selectedIds.value.length) {
    err.value = 'Pilih minimal satu voucher yang akan ditagihkan.'
    return
  }
  busy.value = true
  msg.value = ''
  err.value = ''
  try {
    const body = {
      period_start: start.value,
      period_end: end.value,
      invoice_no: form.value.invoice_no,
      notes: form.value.notes,
      partner: form.value.partner,
      tx_ids: selectedIds.value,
    }
    const r = await stepup.require(
      () => api('/api/voucher/settlements', { method: 'POST', body }),
      'membuat tagihan voucher')
    if (r) {
      msg.value = r.msg || 'Tagihan dibuat'
      form.value = { invoice_no: '', notes: '', partner: '' }
      await reload()
    }
  } catch (e) {
    err.value = e?.data?.msg || e.message
  } finally {
    busy.value = false
  }
}

async function pay(row) {
  const ok = await ask(
    `Tandai tagihan ${row.display_id} sudah dibayar ke ${row.partner || 'SPBU mitra'}?`,
    { title: 'Bayar tagihan', confirmText: 'Ya, bayar' },
  )
  if (!ok) return
  busy.value = true
  msg.value = ''
  err.value = ''
  try {
    const r = await stepup.require(
      () => api(`/api/voucher/settlements/${row.id}/pay`, { method: 'POST' }),
      'menandai tagihan voucher dibayar')
    if (r) {
      msg.value = r.msg || 'Tagihan dibayar'
      await reload()
    }
  } catch (e) {
    err.value = e?.data?.msg || e.message
  } finally {
    busy.value = false
  }
}

async function cancelSettlement(row) {
  const ok = await ask(
    `Batalkan tagihan ${row.display_id}? Voucher kembali ke daftar belum ditagih.`,
    { title: 'Batalkan tagihan', confirmText: 'Ya, batalkan', danger: true },
  )
  if (!ok) return
  busy.value = true
  msg.value = ''
  err.value = ''
  try {
    const r = await stepup.require(
      () => api(`/api/voucher/settlements/${row.id}/cancel`, { method: 'POST' }),
      'membatalkan tagihan voucher')
    if (r) {
      msg.value = r.msg || 'Tagihan dibatalkan'
      await reload()
    }
  } catch (e) {
    err.value = e?.data?.msg || e.message
  } finally {
    busy.value = false
  }
}

function openUsagePdf(row) {
  window.open(`/api/voucher/${row.id}/pdf`, '_blank', 'noopener')
}
function openSettlementPdf(row) {
  window.open(`/api/voucher/settlements/${row.id}/pdf`, '_blank', 'noopener')
}
function openPhoto(row, field) {
  if (row?.[field]) window.open('/uploads/' + encodeURIComponent(row[field]), '_blank', 'noopener')
}

async function openDetail(row) {
  detailLoading.value = true
  detail.value = { settlement: row, items: [] }
  try {
    detail.value = await api(`/api/voucher/settlements/${row.id}`)
  } catch (e) {
    err.value = e?.data?.error || e.message
    detail.value = null
  } finally {
    detailLoading.value = false
  }
}

onMounted(reload)
</script>

<template>
  <div class="voucher-panel" data-testid="voucher-panel">
    <div v-if="msg" class="alert alert-success" role="status" style="margin-bottom:10px;">{{ msg }}</div>
    <div v-if="err" class="alert alert-error" role="status" style="margin-bottom:10px;">{{ err }}</div>

    <SectionCard title="Voucher Rekanan" icon="credit-card"
                 description="SPBU mitra memberi voucher + blanko, driver memakai, lalu finance menagih per periode.">
      <template #actions>
        <StatusBadge tone="neutral" :label="`Nilai cabang: ${fmtRp(summary?.config?.value)}`" />
      </template>
      <div v-if="loading" class="muted" style="font-size:12px;">Memuat…</div>
      <div v-else class="row" style="gap:10px;flex-wrap:wrap;">
        <div class="card card-pad" style="flex:1 1 180px;">
          <div class="muted" style="font-size:12px;">Menunggu verifikasi GA</div>
          <b style="font-size:20px;" class="tnum">{{ summary?.pending?.count || 0 }}</b>
          <div class="muted" style="font-size:11px;">{{ fmtRp(summary?.pending?.amount) }}</div>
        </div>
        <div class="card card-pad" style="flex:1 1 180px;">
          <div class="muted" style="font-size:12px;">Belum ditagih</div>
          <b style="font-size:20px;" class="tnum">{{ summary?.open?.count || 0 }}</b>
          <div class="muted" style="font-size:11px;">{{ fmtRp(summary?.open?.amount) }}</div>
        </div>
        <div class="card card-pad" style="flex:1 1 180px;">
          <div class="muted" style="font-size:12px;">Sudah masuk tagihan</div>
          <b style="font-size:20px;" class="tnum">{{ summary?.settled?.count || 0 }}</b>
          <div class="muted" style="font-size:11px;">{{ fmtRp(summary?.settled?.amount) }}</div>
        </div>
      </div>
    </SectionCard>

    <!-- 1. Verifikasi GA -->
    <SectionCard v-if="pending.length" title="Menunggu verifikasi GA" icon="clock"
                 :description="`${pending.length} voucher menunggu. Periksa foto ODO, nota + ODO, dan struk; verifikasi membuat voucher masuk hitungan beban BBM. Voucher ber-flag anomali wajib memakai Verifikasi penuh (PIN ulang).`">
      <DataTable :columns="PENDING_COLUMNS" :rows="pending" unit="voucher"
                 caption="Voucher menunggu verifikasi GA">
        <template #cell-display_id="{ row }">{{ row.display_id }}</template>
        <template #cell-created_at="{ row }">{{ formatDateTime(row.created_at) }}</template>
        <template #cell-driver="{ row }">
          {{ row.driver_name }}
          <div v-if="row.ml_anomaly_flag" class="badge badge-amber" style="font-size:10px;"
               title="Pola pemakaian tidak wajar — perlu pemeriksaan penuh">Anomali</div>
        </template>
        <template #cell-nopol="{ row }">{{ row.nopol }}</template>
        <template #cell-partner="{ row }">
          {{ row.voucher_partner || '-' }}
          <div class="muted" style="font-size:11px;">{{ row.nota_no }}</div>
        </template>
        <template #cell-nominal="{ row }">
          {{ fmtRp(row.nominal) }}
          <div class="muted" style="font-size:11px;">+ kode {{ row.daily_code }}</div>
        </template>
        <template #cell-liter="{ row }">{{ Number(row.liter || 0).toFixed(2) }} L</template>
        <template #cell-foto="{ row }">
          <button v-if="row.foto_odo_sebelum" class="btn btn-sm" @click="openPhoto(row, 'foto_odo_sebelum')">ODO</button>
          <button v-if="row.foto_nota_odo_sesudah" class="btn btn-sm" @click="openPhoto(row, 'foto_nota_odo_sesudah')">Nota</button>
          <button v-if="row.foto_struk" class="btn btn-sm" @click="openPhoto(row, 'foto_struk')">Struk</button>
        </template>
        <template #cell-aksi="{ row }">
          <button v-if="isGa" class="btn btn-sm btn-success" :disabled="busy"
                  :data-testid="'voucher-verify-' + row.id" @click="verify(row)">
            {{ row.ml_anomaly_flag ? 'Verifikasi penuh' : 'Verifikasi' }}
          </button>
        </template>
        <template #empty>
          <EmptyState message="Tidak ada voucher menunggu verifikasi." icon="inbox" />
        </template>
      </DataTable>
    </SectionCard>

    <!-- 2. Belum ditagih + buat tagihan -->
    <SectionCard title="Voucher terverifikasi belum ditagih" icon="receipt"
                 :description="`${unsettled.length} voucher siap ditagihkan pada periode terpilih.`">
      <FilterBar :result-count="unsettled.length" unit="voucher">
        <label class="field" style="margin:0;">
          <span style="font-size:11px;">Dari</span>
          <input v-model="start" type="date" class="input" aria-label="Tanggal awal" />
        </label>
        <label class="field" style="margin:0;">
          <span style="font-size:11px;">Sampai</span>
          <input v-model="end" type="date" class="input" aria-label="Tanggal akhir" />
        </label>
        <button class="btn btn-sm" :disabled="loading" @click="loadUnsettled">
          <Icon name="refresh" :size="14" /> Muat ulang
        </button>
        <label class="row" style="gap:6px;align-items:center;margin:0;font-size:12px;">
          <input type="checkbox" :checked="allSelected" @change="toggleAll($event)" />
          Pilih semua
        </label>
      </FilterBar>

      <DataTable :columns="UNSETTLED_COLUMNS" :rows="unsettled" unit="voucher"
                 caption="Voucher terverifikasi belum ditagih">
        <template #cell-select="{ row }">
          <input type="checkbox" :checked="selectedIds.includes(row.id)"
                 :aria-label="'Pilih voucher ' + row.display_id" @change="toggle(row.id)" />
        </template>
        <template #cell-created_at="{ row }">{{ fmtDate(row.created_at) }}</template>
        <template #cell-driver="{ row }">
          {{ row.driver_name }}
          <div v-if="row.ml_anomaly_flag" class="badge badge-amber" style="font-size:10px;"
               title="Pola pemakaian tidak wajar — perlu pemeriksaan penuh">Anomali</div>
        </template>
        <template #cell-nopol="{ row }">{{ row.nopol }}</template>
        <template #cell-partner="{ row }">
          {{ row.voucher_partner || '-' }}
          <div class="muted" style="font-size:11px;">{{ row.nota_no }}</div>
        </template>
        <template #cell-voucher_value="{ row }">{{ fmtRp(row.voucher_value) }}</template>
        <template #cell-daily_code="{ row }">{{ row.daily_code }}</template>
        <template #cell-nominal="{ row }"><b>{{ fmtRp(row.nominal) }}</b></template>
        <template #cell-pdf="{ row }">
          <button class="btn btn-sm" :aria-label="'PDF voucher ' + row.display_id"
                  title="Unduh PDF voucher" @click="openUsagePdf(row)">PDF</button>
        </template>
        <template #table-footer>
          <tr v-if="unsettled.length">
            <th colspan="7" style="text-align:right;">Dipilih: {{ selectedIds.length }} voucher</th>
            <th colspan="2">{{ fmtRp(selectedTotal) }}</th>
          </tr>
        </template>
        <template #empty>
          <EmptyState message="Tidak ada voucher terverifikasi pada periode ini." icon="inbox" />
        </template>
      </DataTable>

      <div v-if="isFinance" class="form-grid" style="margin-top:10px;">
        <div class="field"><label>No. Invoice SPBU</label>
          <input class="input" v-model="form.invoice_no" placeholder="cth: INV/SPBU/XI/2026/001" />
        </div>
        <div class="field"><label>SPBU Mitra (opsional)</label>
          <input class="input" v-model="form.partner" placeholder="otomatis dari voucher bila kosong" />
        </div>
        <div class="field" style="grid-column:1/-1;"><label>Catatan</label>
          <input class="input" v-model="form.notes" placeholder="catatan rekonsiliasi (opsional)" />
        </div>
      </div>
      <div v-if="isFinance" style="margin-top:8px;">
        <button class="btn btn-primary" :disabled="busy || !selectedIds.length" @click="createSettlement">
          Buat tagihan {{ selectedIds.length ? '(' + selectedIds.length + ' voucher)' : '' }}
        </button>
        <span class="muted" style="font-size:11px;margin-left:8px;">
          Voucher yang masuk tagihan terkunci dan tidak muncul lagi di periode berikutnya.
        </span>
      </div>
    </SectionCard>

    <!-- 3. Riwayat tagihan -->
    <SectionCard title="Riwayat tagihan SPBU mitra" icon="archive"
                 :description="`${settlements.length} tagihan tercatat.`">
      <DataTable :columns="SETTLEMENT_COLUMNS" :rows="settlements" unit="tagihan"
                 caption="Riwayat tagihan SPBU mitra">
        <template #cell-display_id="{ row }">{{ row.display_id }}</template>
        <template #cell-period="{ row }">{{ fmtDate(row.period_start) }} — {{ fmtDate(row.period_end) }}</template>
        <template #cell-partner="{ row }">{{ row.partner || '-' }}</template>
        <template #cell-invoice_no="{ row }">{{ row.invoice_no || '-' }}</template>
        <template #cell-voucher_count="{ row }">{{ row.voucher_count }}</template>
        <template #cell-total_amount="{ row }"><b>{{ fmtRp(row.total_amount) }}</b></template>
        <template #cell-status="{ row }">
          <StatusBadge :tone="row.status === 'paid' ? 'success' : row.status === 'cancelled' ? 'danger' : 'warning'"
                       :label="row.status === 'paid' ? 'Dibayar' : row.status === 'cancelled' ? 'Dibatalkan' : 'Menunggu bayar'" />
          <div v-if="row.paid_at" class="muted" style="font-size:11px;">
            {{ row.paid_by }} · {{ formatDateTime(row.paid_at) }}
          </div>
        </template>
        <template #cell-aksi="{ row }">
          <div class="row" style="gap:5px;flex-wrap:wrap;justify-content:flex-end;">
            <button class="btn btn-sm" @click="openDetail(row)">Detail</button>
            <RowMenu label="Aksi lain tagihan">
              <button class="row-menu-item" type="button" @click="openDetail(row)">
                <Icon name="eye" :size="14" /> Detail
              </button>
              <button class="row-menu-item" type="button" @click="openSettlementPdf(row)">
                <Icon name="file" :size="14" /> PDF BA
              </button>
              <button v-if="isFinance && row.status === 'draft'" class="row-menu-item" type="button"
                      :disabled="busy" @click="pay(row)">
                <Icon name="wallet" :size="14" /> Bayar
              </button>
              <button v-if="isFinance && row.status === 'draft'" class="row-menu-item danger" type="button"
                      :disabled="busy" @click="cancelSettlement(row)">
                <Icon name="x" :size="14" /> Batalkan
              </button>
            </RowMenu>
          </div>
        </template>
        <template #empty>
          <EmptyState message="Belum ada tagihan voucher." icon="inbox" />
        </template>
      </DataTable>
    </SectionCard>

    <Modal v-if="detail" :title="'Tagihan ' + (detail.settlement?.display_id || '')" @close="detail = null">
      <div v-if="detailLoading" class="muted">Memuat rincian…</div>
      <div v-else>
        <div class="form-grid">
          <div class="field"><label>SPBU Mitra</label><input class="input" :value="detail.settlement?.partner || '-'" disabled /></div>
          <div class="field"><label>Periode</label>
            <input class="input" :value="fmtDate(detail.settlement?.period_start) + ' — ' + fmtDate(detail.settlement?.period_end)" disabled />
          </div>
          <div class="field"><label>Invoice</label><input class="input" :value="detail.settlement?.invoice_no || '-'" disabled /></div>
          <div class="field"><label>Total</label><input class="input" :value="fmtRp(detail.settlement?.total_amount)" disabled /></div>
        </div>
        <DataTable :columns="DETAIL_COLUMNS" :rows="detail.items || []" style="margin-top:10px;"
                   unit="voucher" caption="Rincian voucher dalam tagihan"
                   empty-text="Tagihan ini belum memiliki voucher.">
          <template #cell-display_id="{ row }">{{ row.display_id }}</template>
          <template #cell-created_at="{ row }">{{ fmtDate(row.created_at) }}</template>
          <template #cell-driver_name="{ row }">{{ row.driver_name }}</template>
          <template #cell-nopol="{ row }">{{ row.nopol }}</template>
          <template #cell-nota_no="{ row }">{{ row.nota_no }}</template>
          <template #cell-nominal="{ row }">{{ fmtRp(row.nominal) }}</template>
        </DataTable>
        <div style="margin-top:12px;text-align:right;">
          <button class="btn" @click="openSettlementPdf(detail.settlement)">
            <Icon name="download" :size="14" /> Unduh Berita Acara
          </button>
        </div>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>
