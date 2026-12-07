<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import EmptyState from '../components/EmptyState.vue'
import Modal from '../components/Modal.vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import FormField from '../components/FormField.vue'
import { formatDateTime } from '../utils/format.js'
import { csvLine, csvMeta, downloadCsv } from '../utils/csv.js'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
// v2.116.0 — audit lintas cabang hanya untuk Admin Pusat.
const isHoAdmin = computed(() => auth.isHoAdmin)

const logs = ref([])
const loading = ref(true)
const err = ref('')
const fAction = ref('all')
const fRole = ref('all')
const fActor = ref('')
const fFrom = ref('')
const fTo = ref('')
const branches = ref([])
const fBranch = ref('current')
const page = ref(1)
const PER_PAGE = 25
const crossInfo = ref(null)   // ringkasan fan-out saat "Semua cabang"
const crossErrors = ref([])

async function loadBranches() {
  try {
    const d = await api('/api/branches/current')
    branches.value = (d && d.branches) || []
  } catch { branches.value = [] }
}

async function loadLogs() {
  loading.value = true; err.value = ''
  crossInfo.value = null; crossErrors.value = []
  try {
    if (fBranch.value === 'all') {
      const d = await api('/api/admin/audit-logs/all', {
        params: { days: 7, per_branch: 50 },
      })
      logs.value = d?.logs || []
      crossInfo.value = d?.summary || null
      crossErrors.value = d?.errors || []
    } else {
      logs.value = await api('/api/audit-logs', {
        params: fBranch.value === 'current' ? {} : { branch: fBranch.value },
      }) || []
    }
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

const actions = computed(() => ['all', ...[...new Set(logs.value.map((l) => l.action).filter(Boolean))].sort()])
const roles = computed(() => ['all', ...[...new Set(logs.value.map((l) => l.user_type).filter(Boolean))].sort()])
/** Tanggal lokal YYYY-MM-DD; '' bila tidak valid. */
function dayOf(value) {
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

const filtered = computed(() => {
  const actor = fActor.value.trim().toLowerCase()
  return logs.value.filter((l) => {
    if (fAction.value !== 'all' && l.action !== fAction.value) return false
    if (fRole.value !== 'all' && l.user_type !== fRole.value) return false
    if (actor && !String(l.user_name || '').toLowerCase().includes(actor)) return false
    const day = dayOf(l.created_at)
    if (fFrom.value && (!day || day < fFrom.value)) return false
    if (fTo.value && (!day || day > fTo.value)) return false
    return true
  })
})
const pageCount = computed(() => Math.max(1, Math.ceil(filtered.value.length / PER_PAGE)))
const paged = computed(() => filtered.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE))
watch(pageCount, (n) => { if (page.value > n) page.value = n })
const todayCount = computed(() =>
  logs.value.filter((l) => new Date(l.created_at).toDateString() === new Date().toDateString()).length)

const LOG_COLUMNS = [
  { key: 'created_at', label: 'Waktu' },
  { key: 'user_name', label: 'User' },
  { key: 'user_type', label: 'Tipe' },
  { key: 'action', label: 'Aksi' },
  { key: 'transaction_id', label: 'Ref' },
  { key: 'branch_code', label: 'Cabang' },
  { key: 'ip_address', label: 'IP' },
  { key: 'actions', label: '', align: 'center', width: '56px' },
]

const hasActiveFilter = computed(() =>
  fBranch.value !== 'current' || fAction.value !== 'all' || fRole.value !== 'all' ||
  !!fActor.value.trim() || !!fFrom.value || !!fTo.value)
function resetFilters() {
  fBranch.value = 'current'
  fAction.value = 'all'
  fRole.value = 'all'
  fActor.value = ''
  fFrom.value = ''
  fTo.value = ''
  page.value = 1
  loadLogs()
  loadPkReport()
}

const actionLabel = (a) => (a || '—').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())

// ---- Ekspor CSV (Fase 4) — hanya baris yang sedang tampil ----
function exportCsv() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  const file = `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}_${pad(d.getHours())}${pad(d.getMinutes())}`
  const label = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  const scope = fBranch.value === 'all' ? 'Semua cabang (Pusat)'
    : (fBranch.value === 'current' ? 'Cabang aktif' : fBranch.value)
  const active = [
    fActor.value.trim() ? `aktor=${fActor.value.trim()}` : '',
    fAction.value !== 'all' ? `aksi=${fAction.value}` : '',
    fRole.value !== 'all' ? `peran=${fRole.value}` : '',
    fFrom.value ? `dari=${fFrom.value}` : '',
    fTo.value ? `sampai=${fTo.value}` : '',
  ].filter(Boolean).join('; ') || 'tanpa filter'
  const lines = [
    csvMeta('Audit Log — bukti aktivitas (ISO/IEC 27001 A.8.15)', 7),
    csvMeta(`Dibuat: ${label} · Cakupan: ${scope} · Filter: ${active} · ${filtered.value.length} entri`, 7),
    csvMeta('Snapshot data (old/new) tidak disertakan; buka detail di aplikasi bila perlu.', 7),
    csvLine(['Waktu', 'User', 'Tipe', 'Aksi', 'Ref', 'Cabang', 'IP']),
    ...filtered.value.map((l) => csvLine([
      formatDateTime(l.created_at), l.user_name || '—', l.user_type || '—',
      actionLabel(l.action), l.transaction_id || '—',
      l.branch_code || l.branch || '—', l.ip_address || '—',
    ])),
  ]
  downloadCsv(`audit_log_${file}.csv`, lines)
}

// ---- Detail snapshot (v2.37.3): klik baris → old_data/new_data ----
const detail = ref(null)
const detailLoading = ref(false)
const detailErr = ref('')

async function openDetail(l) {
  detailErr.value = ''; detail.value = null; detailLoading.value = true
  try {
    if (fBranch.value === 'all') {
      const code = l.branch || l.branch_code
      detail.value = await api(`/api/admin/audit-logs/all/${encodeURIComponent(code)}/${l.id}`)
    } else {
      const q = fBranch.value !== 'current' ? `?branch=${encodeURIComponent(fBranch.value)}` : ''
      detail.value = await api(`/api/audit-logs/${l.id}${q}`)
    }
  } catch (e) { detailErr.value = e.message }
  finally { detailLoading.value = false }
}

const snapshotKeys = (snap) => Object.keys(snap || {}).sort()
const fmtVal = (v) => (v === null || v === undefined || v === '') ? '—'
  : (typeof v === 'object' ? JSON.stringify(v) : String(v))

function applyFilters() { page.value = 1 }

// ---- Laporan pemakaian PDF Kit (v2.47.0) — agregat dari activity_logs ----
const pk = ref(null)          // {per_user, totals, recent, meta}
const pkLoading = ref(true)
const pkErr = ref('')
const pkFrom = ref('')
const pkTo = ref('')
const pkOpen = ref(true)

async function loadPkReport() {
  pkLoading.value = true; pkErr.value = ''
  try {
    const d = await api('/api/pdfkit/report', {
      params: {
        ...(pkFrom.value ? { date_from: pkFrom.value } : {}),
        ...(pkTo.value ? { date_to: pkTo.value } : {}),
        ...(fBranch.value !== 'current' && fBranch.value !== 'all'
            ? { branch: fBranch.value } : {}),
      },
    })
    pk.value = (d && d.data) || null
  } catch (e) { pkErr.value = e.message; pk.value = null }
  finally { pkLoading.value = false }
}

const PK_COLUMNS = [
  { key: 'user', label: 'User' },
  { key: 'role', label: 'Peran' },
  { key: 'jobs', label: 'Job' },
  { key: 'files', label: 'Berkas' },
  { key: 'size_before', label: 'Sebelum' },
  { key: 'size_after', label: 'Sesudah' },
  { key: 'saved_bytes', label: 'Hemat' },
  { key: 'last_at', label: 'Terakhir' },
]

const fmtBytes = (b) => {
  const n = Number(b) || 0
  if (!n) return '–'
  if (n < 1024) return n + ' B'
  if (n < 1024 * 1024) return (n / 1024).toFixed(0) + ' KB'
  if (n < 1024 * 1024 * 1024) return (n / 1024 / 1024).toFixed(2) + ' MB'
  return (n / 1024 / 1024 / 1024).toFixed(2) + ' GB'
}

async function applyPkRange() {
  page.value = 1
  await loadPkReport()
}

async function resetPkRange() {
  pkFrom.value = ''; pkTo.value = ''
  await loadPkReport()
}

onMounted(async () => {
  loadBranches()
  loadLogs()
  loadPkReport()
})
</script>

<template>
  <div>
    <PageHeader icon="📝" title="Audit Log" subtitle="Jejak digital seluruh aktivitas (ISO/IEC 27001 · A.8.15 logging & monitoring) · Khusus Admin">
      <button class="btn" @click="exportCsv" title="Unduh audit log yang sedang tampil (CSV)">📥 Export CSV</button>
      <span class="badge badge-blue">📅 Hari ini: {{ todayCount }}</span>
      <span class="badge badge-gray">Total: {{ filtered.length }} / {{ logs.length }}</span>
    </PageHeader>

    <!-- 📄 Laporan pemakaian PDF Kit (v2.47.0) — sumber: activity_logs -->
    <SectionCard icon="📄" title="Pemakaian PDF Kit"
                 description="Berapa berkas PDF dikompres tim IT dan berapa byte yang dihemat (dari riwayat aksi sistem — tetap ada walau hasil job sudah kedaluwarsa)">
      <template #actions>
        <FormField label="Dari" field-id="pk-from">
          <template #default="{ id }">
            <input :id="id" class="input" type="date" v-model="pkFrom" />
          </template>
        </FormField>
        <FormField label="Sampai" field-id="pk-to">
          <template #default="{ id }">
            <input :id="id" class="input" type="date" v-model="pkTo" />
          </template>
        </FormField>
        <button class="btn btn-sm" @click="applyPkRange">🔎 Terapkan</button>
        <button class="btn btn-sm" @click="resetPkRange">↺ Semua</button>
        <button class="btn btn-sm" @click="pkOpen = !pkOpen">{{ pkOpen ? '▾ Tutup' : '▸ Buka' }}</button>
      </template>

      <div v-if="pkOpen">
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
          <StatusBadge tone="info" :label="`🗜️ ${pk?.totals?.jobs || 0} job`" />
          <StatusBadge tone="neutral" :label="`📄 ${pk?.totals?.files || 0} berkas`" />
          <StatusBadge tone="success" :label="`✅ ${pk?.totals?.done || 0} berhasil dikompres`" />
          <StatusBadge tone="neutral" :label="`➖ ${pk?.totals?.skipped || 0} dilewati/dilindungi`" />
          <StatusBadge tone="info" :label="`📉 Hemat ${fmtBytes(pk?.totals?.saved_bytes)} (${pk?.totals?.ratio_pct || 0}%)`" />
        </div>
        <DataTable :columns="PK_COLUMNS" :rows="pk?.per_user || []" row-key="user"
                   :loading="pkLoading" :error="pkErr" loading-label="Memuat laporan PDF Kit…"
                   table-class="tbl tbl-pk" caption="Pemakaian PDF Kit per user"
                   @retry="loadPkReport">
          <template #cell-user="{ row: u }"><b>{{ u.user }}</b></template>
          <template #cell-role="{ row: u }">
            <StatusBadge tone="neutral" :label="u.role || '—'" />
          </template>
          <template #cell-size_before="{ row: u }"><span class="muted">{{ fmtBytes(u.size_before) }}</span></template>
          <template #cell-size_after="{ row: u }"><span class="muted">{{ fmtBytes(u.size_after) }}</span></template>
          <template #cell-saved_bytes="{ row: u }">
            <b style="color:var(--success);">{{ fmtBytes(u.saved_bytes) }}</b>
            <span class="muted">({{ u.ratio_pct }}%)</span>
          </template>
          <template #cell-last_at="{ row: u }"><span class="muted">{{ u.last_at || '—' }}</span></template>
          <template #empty>
            <EmptyState message="Belum ada pemakaian PDF Kit pada filter ini." icon="📄" />
          </template>
        </DataTable>
      </div>
    </SectionCard>

    <FilterBar :result-count="filtered.length" unit="entri" :show-reset="hasActiveFilter"
               @reset="resetFilters">
      <label class="sr-only" for="log-branch">Filter Cabang</label>
      <select id="log-branch" class="select" v-model="fBranch"
              @change="applyFilters(); loadLogs(); loadPkReport()">
        <option value="current">Cabang aktif</option>
        <option v-if="isHoAdmin" value="all">🌐 Semua cabang (Pusat)</option>
        <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }} ({{ b.code }})</option>
      </select>
      <label class="sr-only" for="log-action">Filter Aksi</label>
      <select id="log-action" class="select" v-model="fAction" @change="applyFilters">
        <option v-for="a in actions" :key="a" :value="a">{{ a === 'all' ? 'Semua Aksi' : actionLabel(a) }}</option>
      </select>
      <label class="sr-only" for="log-role">Filter Peran</label>
      <select id="log-role" class="select" v-model="fRole" @change="applyFilters">
        <option v-for="r in roles" :key="r" :value="r">{{ r === 'all' ? 'Semua Peran' : r.toUpperCase() }}</option>
      </select>
      <input class="input" v-model="fActor" aria-label="Cari aktor"
             placeholder="🔍 Cari aktor…" style="min-width:160px;" @input="applyFilters" />
      <label class="sr-only" for="log-from">Dari tanggal</label>
      <input id="log-from" class="input" type="date" v-model="fFrom"
             aria-label="Audit dari tanggal" @change="applyFilters" />
      <label class="sr-only" for="log-to">Sampai tanggal</label>
      <input id="log-to" class="input" type="date" v-model="fTo"
             aria-label="Audit sampai tanggal" @change="applyFilters" />
    </FilterBar>

    <div v-if="crossInfo" class="alert" role="status"
         style="margin-bottom:12px;background:#f0f9ff;border-color:#bae6fd;">
      🌐 Menggabungkan <b>{{ crossInfo.branches }} cabang</b> · {{ crossInfo.returned }} entri
      ({{ crossInfo.days }} hari terakhir, maks. {{ crossInfo.per_branch }}/cabang) ·
      dibuat {{ crossInfo.generated_at }}.
      <span v-if="crossErrors.length" style="color:#b45309;">
        {{ crossErrors.length }} cabang tidak terbaca: {{ crossErrors.map((e) => e.branch).join(', ') }}.
      </span>
    </div>

    <div class="card">
      <DataTable :columns="LOG_COLUMNS" :rows="paged" row-key="id"
                 :loading="loading" :error="err" loading-label="Memuat audit log…"
                 table-class="tbl tbl-logs tbl-stick" caption="Jejak audit aktivitas"
                 :page="page" :page-count="pageCount" :total="filtered.length" unit="entri"
                 @retry="loadLogs" @update:page="page = $event">
        <template #cell-created_at="{ row: l }">
          <span class="muted">{{ formatDateTime(l.created_at) }}</span>
        </template>
        <template #cell-user_name="{ row: l }"><b>{{ l.user_name }}</b></template>
        <template #cell-user_type="{ row: l }">
          <StatusBadge tone="neutral" :label="l.user_type" />
        </template>
        <template #cell-action="{ row: l }">{{ actionLabel(l.action) }}</template>
        <template #cell-transaction_id="{ row: l }">{{ l.transaction_id || '—' }}</template>
        <template #cell-branch_code="{ row: l }">
          <span v-if="l.branch_code" class="branch-chip">🏢 {{ l.branch_code }}</span>
          <span v-else class="muted">—</span>
        </template>
        <template #cell-ip_address="{ row: l }">
          <span class="muted">{{ l.ip_address || '—' }}</span>
        </template>
        <template #cell-actions="{ row: l }">
          <button class="btn btn-sm" style="padding:1px 8px;font-size:11px;"
                  title="Lihat detail snapshot" :aria-label="`Lihat detail log ${l.id}`"
                  @click="openDetail(l)">🔍</button>
        </template>
        <template #empty>
          <EmptyState message="Tidak ada data dengan filter ini." icon="🔍" />
        </template>
      </DataTable>
    </div>

    <p class="muted" style="font-size:12px;margin:8px 2px;">
      ℹ️ Mode <b>Semua cabang</b> memuat <b>7 hari terakhir</b> dengan <b>maks.</b> 50 entri
      per cabang. Audit disimpan sesuai <b>retensi</b> 5 tahun, lalu dipindahkan ke arsip
      (bukan dihapus). Ekspor CSV hanya memuat baris yang sedang tampil.
    </p>

    <!-- Modal detail snapshot (v2.37.3) -->
    <Modal v-if="detail || detailLoading || detailErr" :title="'🔍 Detail Log #' + (detail ? detail.id : '…')" @close="detail = null; detailErr = ''">
      <div v-if="detailLoading" class="muted" role="status" aria-live="polite" style="padding:20px;text-align:center;">⏳ Memuat detail…</div>
      <div v-else-if="detailErr" class="alert alert-error" role="alert">{{ detailErr }}</div>
      <template v-else-if="detail">
        <div class="row" style="gap:8px;align-items:center;flex-wrap:wrap;">
          <StatusBadge tone="neutral" :label="detail.user_type" />
          <b>{{ detail.user_name || '—' }}</b>
          <StatusBadge tone="info" :label="actionLabel(detail.action)" />
          <span v-if="detail.branch_code" class="branch-chip">🏢 {{ detail.branch_code }}</span>
        </div>
        <p class="muted" style="font-size:12px;margin-top:6px;">
          🕐 {{ formatDateTime(detail.created_at) }} · 🌐 {{ detail.ip_address || '—' }} · Ref: {{ detail.transaction_id || '—' }}
        </p>
        <p v-if="detail.user_agent" class="muted" style="font-size:11px;word-break:break-all;">🖥️ {{ detail.user_agent }}</p>
        <div v-if="detail.old_data" style="margin-top:12px;">
          <b style="font-size:12px;color:#b45309;">📥 Data Lama (sebelum aksi)</b>
          <div class="card card-pad" style="margin-top:6px;background:var(--bg-alt,#fffbeb);">
            <table class="tbl">
              <tbody>
                <tr v-for="k in snapshotKeys(detail.old_data)" :key="'o'+k">
                  <td class="muted" style="width:30%;">{{ k }}</td>
                  <td style="word-break:break-word;">{{ fmtVal(detail.old_data[k]) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div v-if="detail.new_data" style="margin-top:12px;">
          <b style="font-size:12px;color:#15803d;">📤 Data Baru (setelah aksi)</b>
          <div class="card card-pad" style="margin-top:6px;background:var(--bg-alt,#f0fdf4);">
            <table class="tbl">
              <tbody>
                <tr v-for="k in snapshotKeys(detail.new_data)" :key="'n'+k">
                  <td class="muted" style="width:30%;">{{ k }}</td>
                  <td style="word-break:break-word;">{{ fmtVal(detail.new_data[k]) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div v-if="!detail.old_data && !detail.new_data" class="muted" style="margin-top:12px;font-size:12px;">
          Entri ini tidak menyimpan snapshot data.
        </div>
        <div class="row" style="justify-content:flex-end;margin-top:12px;">
          <button class="btn" @click="detail = null">Tutup</button>
        </div>
      </template>
    </Modal>
  </div>
</template>
