<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import Modal from '../components/Modal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import FormField from '../components/FormField.vue'
import Icon from '../components/Icon.vue'
import DataTable from '../components/DataTable.vue'
import RowMenu from '../components/RowMenu.vue'
import EmptyState from '../components/EmptyState.vue'
import { identity } from '../stores/identity'
import { useAuthStore } from '../stores/auth'
import { useStepupStore } from '../stores/stepup'

// Fase 2 UX — satu komponen, dua rute: /settings (operasional) dan /system
// (kebijakan/teknis). Tab aktif dibawa di query `?tab=` agar bisa di-bookmark.
const props = defineProps({
  scope: { type: String, default: 'operational' },
})
const isSystemScope = computed(() => props.scope === 'system')
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)
// Nada notifikasi terakhir per kelompok pesan — template tidak lagi membaca emoji.
const NOTICE = reactive({})
function noticeClass(name) {
  if (NOTICE[name] === 'success') return 'alert-success'
  if (NOTICE[name] === 'warning') return 'alert-warning'
  return 'alert-error'
}

const drivers = ref([])
const vehicles = ref([])
const bbms = ref([])
const loading = ref(!isSystemScope.value)
const err = ref('')
const msg = ref('')
const busy = ref(false)

// Buat akun sekaligus (v2.19): semua driver + semua user di dropdown marketing
const bulkBusy = ref(false)
const bulkMsg = ref('')
const bulkResult = ref(null) // { scope, created: [], skipped: [] }
const showBulk = ref(false)

async function bulkCreate(scope) {
  const label = scope === 'driver' ? 'SEMUA driver aktif' : scope === 'marketing' ? 'SEMUA user di dropdown marketing' : 'semua akun'
  if (!(await ask(`Buat akun login (PIN acak aman) untuk ${label} yang belum punya akun?`, { confirmText: 'Ya, lanjutkan' }))) return
  bulkBusy.value = true; bulkMsg.value = ''; bulkResult.value = null
  try {
    const r = await api('/api/users/bulk-create', { method: 'POST', body: { scope } })
    bulkMsg.value = (r.msg || 'Akun dibuat'); NOTICE['bulkMsg'] = 'success'
    bulkResult.value = r
    showBulk.value = true
  } catch (e) { bulkMsg.value = e.message; NOTICE['bulkMsg'] = 'error' }
  finally { bulkBusy.value = false }
}

const showVehicleForm = ref(false)
const vehicleForm = ref({ nopol: '', vehicle_type: 'AVANZA', brand: 'Toyota', bbm_default: 'PERTALITE', initial_odo_km: 0 })

// Identitas perusahaan / cabang (v2.19.2) — multi-cabang
const identityForm = ref({ company_name: '', company_subtitle: '', system_name: '', system_version: '', company_address: '', company_phone: '', company_motto: '' })
const identityMsg = ref('')
const identityBusy = ref(false)

async function loadIdentityForm() {
  try {
    const d = await api('/api/system-config/identity')
    if (d && !d.error) {
      identityForm.value = {
        company_name: d.company_name || '',
        company_subtitle: d.company_subtitle || '',
        system_name: d.system_name || '',
        system_version: d.system_version || '',
        company_address: d.company_address || '',
        company_phone: d.company_phone || '',
        company_motto: d.company_motto || '',
      }
    }
  } catch { /* noop */ }
}

async function saveIdentity() {
  identityBusy.value = true; identityMsg.value = ''
  try {
    const r = await api('/api/system-config/identity', { method: 'PUT', body: { ...identityForm.value } })
    identityMsg.value = (r.msg || 'Identitas perusahaan disimpan'); NOTICE['identityMsg'] = 'success'
    Object.assign(identity, r.identity || identityForm.value)
    document.title = identity.system_name
  } catch (e) { identityMsg.value = e.message; NOTICE['identityMsg'] = 'error' }
  finally { identityBusy.value = false }
}

// Status deploy (v2.98.1) — versi image berjalan vs versi repo (CHANGELOG).
const deployStatus = ref(null)
const deployErr = ref('')
const deployBusy = ref(false)

async function loadDeployStatus() {
  deployBusy.value = true; deployErr.value = ''
  try { deployStatus.value = await api('/api/admin/deploy-status') }
  catch (e) { deployStatus.value = null; deployErr.value = e.message || 'Gagal memuat status deploy' }
  finally { deployBusy.value = false }
}

const deployBadge = computed(() => {
  if (!deployStatus.value) return { label: 'Tidak diketahui', cls: 'badge-gray' }
  if (deployStatus.value.stale) return { label: 'Tertinggal', cls: 'badge-red' }
  if (deployStatus.value.state === 'ok') return { label: 'Sinkron', cls: 'badge-green' }
  return { label: 'Tidak diketahui', cls: 'badge-gray' }
})
const deployTone = computed(() => {
  if (!deployStatus.value) return 'neutral'
  if (deployStatus.value.stale) return 'danger'
  return deployStatus.value.state === 'ok' ? 'success' : 'neutral'
})

const BRANCH_COLUMNS = [
  { key: 'code', label: 'Kode' },
  { key: 'name', label: 'Nama Cabang' },
  { key: 'db_name', label: 'Database' },
  { key: 'city', label: 'Kota' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Aksi' },
]
const DOCSEQ_COLUMNS = [
  { key: 'branch', label: 'Cabang' },
  { key: 'prefix_label', label: 'Jenis Dokumen' },
  { key: 'prefix', label: 'Prefix' },
  { key: 'date', label: 'Tanggal' },
  { key: 'seq', label: 'Nomor Terakhir' },
  { key: 'actions', label: '' },
]
const RETENTION_COLUMNS = [
  { key: 'label', label: 'Kelas Dokumen' },
  { key: 'retention_days', label: 'Masa Retensi' },
  { key: 'total', label: 'Total Baris' },
  { key: 'expired', label: 'Estimasi > Retensi' },
  { key: 'range', label: 'Rentang Data' },
]
const DOC_COLUMNS = [
  { key: 'created_at', label: 'Waktu Terbit' },
  { key: 'doc_type', label: 'Jenis' },
  { key: 'doc_no', label: 'No. Dokumen' },
  { key: 'branch_code', label: 'Cabang' },
  { key: 'signer', label: 'Penandatangan' },
  { key: 'sha256', label: 'Hash (SHA-256)' },
]
const MFA_COLUMNS = [
  { key: 'username', label: 'Username' },
  { key: 'full_name', label: 'Nama' },
  { key: 'role', label: 'Role' },
  { key: 'mfa', label: 'MFA' },
  { key: 'enrolled_at', label: 'Terdaftar' },
  { key: 'actions', label: '' },
]

// Cabang (v2.19.2) — multi-cabang: satu instalasi, banyak cabang (DB terpisah)
const branches = ref([])
const currentBranch = ref(null)
const branchBusy = ref(false)
const branchMsg = ref('')
const branchesLoading = ref(false)
const branchesErr = ref('')
const showBranchForm = ref(false)
const branchForm = ref({ id: null, code: '', name: '', db_name: '', city: '', address: '', phone: '', company_name: '', company_subtitle: '', system_name: '', system_version: '', is_active: true, ensure_db: true })

async function loadBranches() {
  branchesLoading.value = true
  branchesErr.value = ''
  try {
    const d = await api('/api/branches/current')
    currentBranch.value = d.current || null
    branches.value = Array.isArray(d.branches) ? d.branches : []
  } catch (e) {
    branchesErr.value = e.message || 'Gagal memuat daftar cabang.'
  } finally {
    branchesLoading.value = false
  }
  // v2.37.7: daftar dari /current tidak memuat field identitas (id, address,
  // phone, dst.) — lengkapi dari /api/branches agar tombol ✏️ Edit mengisi
  // form dengan nilai yang benar (bukan form Tambah kosong).
  try {
    const full = await api('/api/branches')
    if (Array.isArray(full.branches) && full.branches.length) {
      const byCode = Object.fromEntries(full.branches.map((b) => [b.code, b]))
      branches.value = branches.value.map((b) => ({ ...b, ...(byCode[b.code] || {}) }))
    }
  } catch { /* tetap pakai daftar /current */ }
}

function openBranchForm(b) {
  if (b && b.id) {
    branchForm.value = {
      id: b.id, code: b.code, name: b.name, db_name: b.db_name, city: b.city || '',
      address: b.address || '', phone: b.phone || '', company_name: b.company_name || '',
      company_subtitle: b.company_subtitle || '', system_name: b.system_name || '',
      system_version: b.system_version || '', is_active: !!b.is_active, ensure_db: false,
    }
  } else {
    branchForm.value = { id: null, code: '', name: '', db_name: '', city: '', address: '', phone: '', company_name: '', company_subtitle: '', system_name: '', system_version: '', is_active: true, ensure_db: true }
  }
  showBranchForm.value = true
}

async function saveBranch() {
  branchBusy.value = true; branchMsg.value = ''
  try {
    const body = { ...branchForm.value }
    body.code = (body.code || '').trim().toUpperCase()
    if (!body.code || !body.name || !body.db_name) { branchMsg.value = 'code, nama, dan db_name wajib'; NOTICE['branchMsg'] = 'error'; return }
    const r = await api('/api/branches/save', { method: 'POST', body })
    branchMsg.value = (r.msg || 'Cabang disimpan'); NOTICE['branchMsg'] = 'success'
    showBranchForm.value = false
    loadBranches()
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

async function toggleBranch(code, active) {
  branchBusy.value = true; branchMsg.value = ''
  try {
    const r = await api(`/api/branches/${encodeURIComponent(code)}/${active ? 'activate' : 'deactivate'}`, { method: 'POST' })
    branchMsg.value = (r.msg || 'Status cabang diperbarui'); NOTICE['branchMsg'] = 'success'
    loadBranches()
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

async function ensureDb(code) {
  branchBusy.value = true; branchMsg.value = ''
  try {
    const r = await api(`/api/branches/${encodeURIComponent(code)}/ensure-db`, { method: 'POST' })
    branchMsg.value = (r.msg || 'Database cabang siap'); NOTICE['branchMsg'] = 'success'
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

async function seedDemoBranch(code) {
  if (!(await ask(`Tanam data demo (rute + transaksi dummy) ke cabang ${code}? Idempoten — data asli aman.`, { confirmText: 'Ya, lanjutkan' }))) return
  branchBusy.value = true; branchMsg.value = ''
  try {
    const r = await api(`/api/branches/${encodeURIComponent(code)}/seed-demo`, { method: 'POST' })
    branchMsg.value = (r.msg || 'Data demo ditanam'); NOTICE['branchMsg'] = 'success'
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

// v2.108.2: pembersihan demo per cabang — pasangan tombol 🧪 Demo. Sebelumnya
// pembersihan hanya berlaku untuk cabang aktif, jadi Admin Pusat bisa menanam
// demo ke cabang lain tetapi tidak bisa membersihkannya dari sini.
async function cleanDemoBranch(code) {
  if (!(await ask(`Bersihkan data demo di cabang ${code} (rute DEMO-* + transaksi dummy)? Data asli tidak terpengaruh.`, { confirmText: 'Ya, bersihkan', danger: true }))) return
  branchBusy.value = true; branchMsg.value = ''
  try {
    const r = await api(`/api/branches/${encodeURIComponent(code)}/clean-demo`, { method: 'POST' })
    branchMsg.value = (r.msg || 'Data demo dibersihkan'); NOTICE['branchMsg'] = 'success'
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

async function switchBranch(code) {
  if (!code || code === currentBranch.value?.code) return
  branchBusy.value = true; branchMsg.value = ''
  try {
    const r = await api('/api/branches/switch', { method: 'POST', body: { code } })
    branchMsg.value = (r.msg || 'Cabang diganti'); NOTICE['branchMsg'] = 'success'
    setTimeout(() => window.location.reload(), 600)
  } catch (e) { branchMsg.value = e.message; NOTICE['branchMsg'] = 'error' }
  finally { branchBusy.value = false }
}

// Nomor dokumen (v2.29.11) — lihat & reset counter doc_sequences per cabang
const docseqs = ref([])
const docseqLoading = ref(false)
const docseqMsg = ref('')
const docseqFilter = ref('')
const docseqErr = ref('')

function fmtSeqDate(d) {
  if (!d || d.length !== 8) return d || '—'
  return `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}`
}

const docseqRows = computed(() => {
  const rows = []
  for (const b of docseqs.value) {
    for (const s of b.sequences || []) {
      rows.push({ ...s, branchName: b.name })
    }
  }
  if (docseqFilter.value) return rows.filter((r) => r.branch === docseqFilter.value)
  return rows
})

async function loadDocSequences() {
  docseqLoading.value = true
  docseqErr.value = ''
  try {
    const d = await api('/api/admin/doc-sequences')
    docseqs.value = Array.isArray(d?.branches) ? d.branches : []
  } catch (e) {
    docseqs.value = []
    docseqErr.value = e.message || 'Gagal memuat nomor dokumen.'
  } finally { docseqLoading.value = false }
}

async function resetSeq(row) {
  const scope = row.date ? `tanggal ${fmtSeqDate(row.date)}` : 'SEMUA tanggal'
  if (!(await ask(`Reset counter ${row.prefix} cabang ${row.branch} (${scope})?\n\nNomor berikutnya akan mulai dari 0001. HANYA lakukan bila belum ada dokumen dgn nomor tsb yang masih dipakai hari ini.`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  docseqMsg.value = ''
  try {
    const r = await api('/api/admin/doc-sequences/reset', {
      method: 'POST',
      body: { branch_code: row.branch, prefix: row.prefix, date: row.date || '' },
    })
    docseqMsg.value = (r.msg || 'Counter direset'); NOTICE['docseqMsg'] = 'success'
    loadDocSequences()
  } catch (e) { docseqMsg.value = e.message; NOTICE['docseqMsg'] = 'error' }
}

// Data demo (v2.19.2) — dibuat & dibersihkan Admin
const demoStatus = ref(null)
const demoBusy = ref(false)
const demoMsg = ref('')

async function loadDemoStatus() {
  try { demoStatus.value = await api('/api/demo/status') } catch { demoStatus.value = null }
}

async function demoSeed() {
  if (!(await ask('Buat data demo (rute appointment + transaksi dummy)? Aman — idempoten, tidak mengubah data asli.', { confirmText: 'Ya, lanjutkan' }))) return
  demoBusy.value = true; demoMsg.value = ''
  try {
    const r = await api('/api/demo/seed', { method: 'POST', body: { scope: 'all' } })
    demoMsg.value = (r.msg || 'Data demo dibuat') + (r.summary ? ` (rute baru ${r.summary.routes}, transaksi ${r.summary.transactions})` : ''); NOTICE['demoMsg'] = 'success'
    loadDemoStatus()
  } catch (e) { demoMsg.value = e.message; NOTICE['demoMsg'] = 'error' }
  finally { demoBusy.value = false }
}

async function demoClean() {
  if (!(await ask('BERSIHKAN semua data demo (rute appointment DEMO-* + transaksi dummy)? Data asli TIDAK terpengaruh.', { confirmText: 'Ya, lanjutkan', danger: true }))) return
  demoBusy.value = true; demoMsg.value = ''
  try {
    const r = await api('/api/demo/clean', { method: 'POST', body: { scope: 'all' } })
    demoMsg.value = (r.msg || 'Data demo dibersihkan') + (r.summary ? ` (rute ${r.summary.routes}, transaksi ${r.summary.transactions})` : ''); NOTICE['demoMsg'] = 'success'
    loadDemoStatus()
  } catch (e) { demoMsg.value = e.message; NOTICE['demoMsg'] = 'error' }
  finally { demoBusy.value = false }
}

// Tanda tangan tanda terima air minum (v2.6): Finance = penyerah, GA = penerima
const waterNames = ref({ ga: '', finance: '', head: '' })
const waterMsg = ref('')

// v2.107.0 — voucher rekanan: nilai per cabang + nama SPBU mitra default.
const voucherCfg = ref({ value: 130000, partner: '' })
const voucherMsg = ref('')
async function loadVoucherCfg() {
  try {
    const d = await api('/api/voucher/config')
    voucherCfg.value = { value: Number(d?.value) || 130000, partner: d?.partner || '' }
  } catch { /* biarkan default */ }
}
async function saveVoucherCfg() {
  voucherMsg.value = ''
  try {
    const r = await api('/api/voucher/config', {
      method: 'POST',
      body: { value: Number(voucherCfg.value.value) || 0, partner: voucherCfg.value.partner },
    })
    voucherMsg.value = (r?.msg || 'Pengaturan voucher disimpan'); NOTICE['voucherMsg'] = 'success'
  } catch (e) { voucherMsg.value = (e?.data?.msg || e.message); NOTICE['voucherMsg'] = 'error' }
}

// Fitur edit/hapus transaksi air minum (v2.37.0) — toggle Admin per cabang
const waterEditEnabled = ref(false)
const waterEditBusy = ref(false)
const waterEditMsg = ref('')

async function loadEditEnabled() {
  try {
    const d = await api('/api/water/edit-enabled')
    waterEditEnabled.value = !!d?.enabled
  } catch { waterEditEnabled.value = false }
}

async function toggleWaterEdit(e) {
  const enabled = e.target.checked
  const verb = enabled ? 'AKTIFKAN' : 'NONAKTIFKAN'
  if (!(await ask(`${verb} fitur edit/hapus transaksi air minum untuk cabang ini?\n\nBila aktif: Finance bisa mengedit & menghapus pengajuan (wajib PIN, tercatat di audit log).`, { confirmText: 'Ya, lanjutkan' }))) {
    e.target.checked = !enabled
    return
  }
  waterEditBusy.value = true; waterEditMsg.value = ''
  try {
    const r = await api('/api/water/edit-enabled', { method: 'PUT', body: { enabled } })
    waterEditEnabled.value = !!r.enabled
    waterEditMsg.value = (r.msg || 'Status fitur diperbarui'); NOTICE['waterEditMsg'] = 'success'
  } catch (err) {
    waterEditMsg.value = err.message; NOTICE['waterEditMsg'] = 'error'
    e.target.checked = !enabled
  } finally { waterEditBusy.value = false }
}

async function loadWaterNames() {
  try {
    const [ga, finance, head] = await Promise.all([
      api('/api/system-config/water_ga_name').catch(() => ({ value: '' })),
      api('/api/system-config/water_finance_name').catch(() => ({ value: '' })),
      api('/api/system-config/water_head_name').catch(() => ({ value: '' })),
    ])
    waterNames.value = { ga: ga.value || '', finance: finance.value || '', head: head.value || '' }
  } catch { /* noop */ }
}

// ---- URL sumber sheet Receptionist (v2.41.2) ----
const sheetUrls = ref({ applicants: '', inout: '' })
const sheetSyncMeta = ref({ applicants: '', inout: '' })
const sheetMsg = ref('')
const sheetBusy = ref(false)
const sheetTest = ref(null)
const sheetTestBusy = ref('')

async function loadSheetUrls() {
  try {
    const d = await api('/api/receptionist/sheet-urls')
    sheetUrls.value = { applicants: d.data?.applicants || '', inout: d.data?.inout || '' }
    sheetSyncMeta.value = {
      applicants: d.data?.last_sync?.applicants || '',
      inout: d.data?.last_sync?.inout || '',
    }
  } catch { /* noop */ }
}

async function saveSheetUrls() {
  sheetBusy.value = true; sheetMsg.value = ''
  try {
    const r = await api('/api/receptionist/sheet-urls', { method: 'POST', body: sheetUrls.value })
    sheetMsg.value = (r.msg || 'URL disimpan'); NOTICE['sheetMsg'] = 'success'
    loadSheetUrls()
  } catch (e) { sheetMsg.value = e.message; NOTICE['sheetMsg'] = 'error' }
  finally { sheetBusy.value = false }
}

async function testSheetUrl(modul) {
  const url = (sheetUrls.value[modul] || '').trim()
  if (!url) { sheetMsg.value = 'Isi URL dulu sebelum diuji.'; NOTICE['sheetMsg'] = 'warning'; return }
  sheetTestBusy.value = modul; sheetMsg.value = ''; sheetTest.value = null
  try {
    const r = await api('/api/receptionist/test-url', { method: 'POST', body: { modul, url } })
    sheetTest.value = { modul, ...r }
  } catch (e) {
    sheetTest.value = { modul, status: 'error', detail: e.message }
  } finally { sheetTestBusy.value = '' }
}

// ---- Mode In-Out + Webhook realtime (v2.42) ----
const inoutMode = ref('hybrid')
const inoutModeMsg = ref('')
const webhook = ref({ secret: '', revealed: false, url_hint: '', header: 'X-BPF-Token' })
const webhookMsg = ref('')
const webhookBusy = ref(false)

async function loadInOutMode() {
  try {
    const d = await api('/api/receptionist/inout-mode')
    inoutMode.value = d.mode || 'hybrid'
  } catch { /* noop */ }
}

async function saveInOutMode() {
  inoutModeMsg.value = ''
  try {
    const r = await api('/api/receptionist/inout-mode', { method: 'POST', body: { mode: inoutMode.value } })
    inoutModeMsg.value = (r.msg || 'Mode disimpan'); NOTICE['inoutModeMsg'] = 'success'
  } catch (e) { inoutModeMsg.value = e.message; NOTICE['inoutModeMsg'] = 'error' }
}

async function loadWebhook() {
  try {
    const d = await api('/api/receptionist/webhook-config')
    webhook.value = { ...webhook.value, secret: d.secret || '', url_hint: d.url_hint || '', header: d.header || 'X-BPF-Token' }
  } catch { /* noop */ }
}

async function rotateWebhook() {
  if (!(await ask('Buat secret webhook baru? Token lama di Apps Script langsung tidak berlaku.', { confirmText: 'Ya, lanjutkan' }))) return
  webhookBusy.value = true; webhookMsg.value = ''
  try {
    const r = await api('/api/receptionist/webhook-config', { method: 'POST' })
    webhook.value.secret = r.secret || ''
    webhook.value.revealed = true
    webhookMsg.value = (r.msg || 'Secret baru dibuat'); NOTICE['webhookMsg'] = 'success'
  } catch (e) { webhookMsg.value = e.message; NOTICE['webhookMsg'] = 'error' }
  finally { webhookBusy.value = false }
}

function copyWebhook() {
  const text = `${webhook.value.url_hint}\nHeader: ${webhook.value.header}\nSecret: ${webhook.value.secret}`
  navigator.clipboard?.writeText(text).then(
    () => { webhookMsg.value = 'URL + secret disalin ke clipboard'; NOTICE['webhookMsg'] = 'success' },
    () => { webhookMsg.value = 'Gagal menyalin — salin manual'; NOTICE['webhookMsg'] = 'warning' },
  )
}

async function saveWaterNames() {
  busy.value = true; waterMsg.value = ''
  try {
    await api('/api/system-config/water_ga_name', { method: 'PUT', body: { value: waterNames.value.ga } })
    await api('/api/system-config/water_finance_name', { method: 'PUT', body: { value: waterNames.value.finance } })
    await api('/api/system-config/water_head_name', { method: 'PUT', body: { value: waterNames.value.head } })
    waterMsg.value = 'Nama penandatangan air minum disimpan'; NOTICE['waterMsg'] = 'success'
  } catch (e) { waterMsg.value = e.message; NOTICE['waterMsg'] = 'error' }
  finally { busy.value = false }
}

const vehicleTypes = computed(() => ['AVANZA', ...[...new Set(vehicles.value.map((v) => (v.vehicle_type || '').trim()).filter(Boolean))].sort()].filter((v, i, a) => a.indexOf(v) === i).slice(0, 12))
const bbmNames = computed(() => bbms.value.map((b) => b.name).filter(Boolean))

async function load() {
  loading.value = true; err.value = ''
  try {
    const [d, v, b] = await Promise.all([
      api('/api/drivers').catch(() => []),
      api('/api/vehicles').catch(() => []),
      api('/api/bbm_types').catch(() => []),
    ])
    drivers.value = Array.isArray(d) ? d : []
    vehicles.value = Array.isArray(v) ? v : []
    bbms.value = Array.isArray(b) ? b : []
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

/** Reset PIN massal seluruh akun driver ke PIN acak aman (bukan 123456). */
async function resetDriverPinMassal() {
  if (!(await ask('Reset PIN SEMUA akun driver ke PIN acak aman? PIN hasil reset akan ditampilkan sekali — salin dan distribusikan.', { confirmText: 'Ya, lanjutkan', danger: true }))) return
  busy.value = true; msg.value = ''
  try {
    const r = await api('/api/drivers/pin-reset', { method: 'POST', body: {} })
    msg.value = (r.msg || 'PIN semua driver direset') + (r.pin ? ` PIN: ${r.pin}` : ''); NOTICE['msg'] = 'success'
  } catch (e) { msg.value = e.message; NOTICE['msg'] = 'error' }
  finally { busy.value = false }
}

async function addVehicle() {
  busy.value = true; msg.value = ''
  try {
    const body = { ...vehicleForm.value }
    body.nopol = body.nopol.trim().toUpperCase()
    if (!body.nopol) { msg.value = 'No. Polisi wajib diisi'; NOTICE['msg'] = 'error'; return }
    await api('/api/vehicles/add', { method: 'POST', body })
    msg.value = 'Kendaraan tersimpan'; NOTICE['msg'] = 'success'
    showVehicleForm.value = false
    vehicleForm.value = { nopol: '', vehicle_type: 'AVANZA', brand: 'Toyota', bbm_default: 'PERTALITE', initial_odo_km: 0 }
    load()
  } catch (e) { msg.value = e.message; NOTICE['msg'] = 'error' }
  finally { busy.value = false }
}

async function saveVehicleOdo(v) {
  const odo = Number(v.initial_odo_km)
  if (!Number.isFinite(odo) || odo < 0) { msg.value = 'KM awal tidak valid'; NOTICE['msg'] = 'error'; return }
  busy.value = true; msg.value = ''
  try {
    await api(`/api/vehicles/${v.id}`, { method: 'PATCH', body: { initial_odo_km: Math.round(odo) } })
    msg.value = `KM awal ${v.nopol || v.vehicle_type} disimpan`; NOTICE['msg'] = 'success'
    load()
  } catch (e) { msg.value = e.message; NOTICE['msg'] = 'error' }
  finally { busy.value = false }
}

// Retensi & arsip dokumen (v2.34.0, Tahap 5/6 ISO) — kebijakan per kelas + arsip audit trail
const retention = ref(null)
const retentionBusy = ref(false)
const retentionMsg = ref('')
const retentionErr = ref('')
const archiveDays = ref(1825)

const retentionRows = computed(() => (retention.value?.classes || []).map((c) => {
  const perDb = c.per_db || []
  const expired = perDb.reduce((s, d) => s + (d.expired || 0), 0)
  const olds = perDb.filter((d) => d.oldest).map((d) => d.oldest).sort()
  const news = perDb.filter((d) => d.newest).map((d) => d.newest).sort()
  return { ...c, total: c.total || 0, expired, oldest: olds[0] || '', newest: news[news.length - 1] || '' }
}))

function fmtDays(d) { return d == null ? 'Permanen' : `${Number(d).toLocaleString('id-ID')} hari` }

async function loadRetention() {
  retentionBusy.value = true
  retentionErr.value = ''
  try { retention.value = await api('/api/admin/retention/overview') } catch (e) {
    retention.value = null
    retentionErr.value = e.message || 'Gagal memuat inventaris retensi.'
  } finally { retentionBusy.value = false }
}

async function archiveAuditLogs() {
  const n = Number(archiveDays.value)
  if (!n || n < 30) { retentionMsg.value = 'Minimal 30 hari (anti salah-klik).'; NOTICE['retentionMsg'] = 'error'; return }
  if (!(await ask(`Arsipkan SEMUA jejak audit lebih tua dari ${n} hari di seluruh database (master + cabang)?\n\nBaris dipindah ke tabel arsip activity_logs_archive (tetap utuh & bisa dibuka), lalu dihapus dari tabel aktif. Tindakan ini dicatat di register retensi + audit log.`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  retentionBusy.value = true; retentionMsg.value = ''
  try {
    const r = await api('/api/admin/retention/archive-audit', { method: 'POST', body: { days: n } })
    retentionMsg.value = (r.msg || 'Audit trail diarsipkan'); NOTICE['retentionMsg'] = 'success'
    loadRetention()
  } catch (e) { retentionMsg.value = e.message; NOTICE['retentionMsg'] = 'error' }
  finally { retentionBusy.value = false }
}

// Verifikasi & registri dokumen (v2.35.0, Tahap 6/6 ISO) — integritas PDF via hash SHA-256
const docs = ref([])
const docsBusy = ref(false)
const docsErr = ref('')
const docFile = ref(null)
const docVerifyBusy = ref(false)
const docVerifyResult = ref(null)

async function loadDocs() {
  docsBusy.value = true
  docsErr.value = ''
  try {
    const d = await api('/api/admin/documents?limit=50')
    docs.value = Array.isArray(d?.documents) ? d.documents : []
  } catch (e) {
    docs.value = []
    docsErr.value = e.message || 'Gagal memuat registri dokumen.'
  } finally { docsBusy.value = false }
}

function onDocFile(e) { docFile.value = e.target.files?.[0] || null; docVerifyResult.value = null }

async function verifyDoc() {
  if (!docFile.value) { docVerifyResult.value = { error: 'Pilih file PDF dulu.' }; return }
  docVerifyBusy.value = true; docVerifyResult.value = null
  try {
    const fd = new FormData()
    fd.append('file', docFile.value)
    const csrf = localStorage.getItem('bpf_csrf') || sessionStorage.getItem('bpf_csrf')
    const headers = { Accept: 'application/json' }
    if (csrf) headers['X-CSRF-Token'] = csrf
    const r = await fetch('/api/documents/verify', { method: 'POST', headers, body: fd })
    const d = await r.json().catch(() => null)
    if (!r.ok) throw new Error((d && (d.msg || d.error)) || `HTTP ${r.status}`)
    docVerifyResult.value = d
    loadDocs()
  } catch (e) { docVerifyResult.value = { error: e.message } }
  finally { docVerifyBusy.value = false }
}

// ---- MFA TOTP (v2.112.0) — kebijakan admin ----
const stepup = useStepupStore()
const mfaCfg = ref({ policy: 'required_roles', required_roles: [], grace_days: 7 })
const mfaData = ref(null)
const mfaBusy = ref(false)
const mfaMsg = ref('')
const mfaErr = ref('')
const mfaLoading = ref(false)
const mfaSearch = ref('')

async function loadMfaSettings() {
  mfaLoading.value = true
  mfaErr.value = ''
  try {
    const d = await api('/api/security/mfa/settings')
    mfaData.value = d
    mfaCfg.value = {
      policy: d.policy,
      required_roles: [...(d.required_roles || [])],
      grace_days: d.grace_days,
    }
  } catch (e) {
    mfaErr.value = e.message || 'Gagal memuat pengaturan MFA.'
  } finally { mfaLoading.value = false }
}

function mfaRoleChecked(role) {
  return mfaCfg.value.required_roles.includes(role)
}

function toggleMfaRole(role) {
  const list = mfaCfg.value.required_roles
  const i = list.indexOf(role)
  if (i >= 0) list.splice(i, 1)
  else list.push(role)
}

async function saveMfaSettings() {
  mfaBusy.value = true
  mfaMsg.value = ''
  try {
    const d = await stepup.require(
      () => api('/api/security/mfa/settings', {
        method: 'PUT',
        body: {
          policy: mfaCfg.value.policy,
          required_roles: mfaCfg.value.required_roles,
          grace_days: Number(mfaCfg.value.grace_days) || 0,
        },
      }),
      'Simpan kebijakan MFA',
    )
    if (!d) return
    mfaMsg.value = (d.msg || 'Kebijakan MFA disimpan.'); NOTICE['mfaMsg'] = 'success'
    await loadMfaSettings()
  } catch (e) {
    mfaMsg.value = e.message; NOTICE['mfaMsg'] = 'error'
  } finally {
    mfaBusy.value = false
  }
}

async function resetMfaUser(username) {
  const ok = await ask(
    `Reset MFA untuk ${username}?\n\nRahasia TOTP & kode pemulihan dihapus. ` +
    'User akan mendaftar ulang saat login berikutnya (bila role-nya wajib MFA).',
    { confirmText: 'Ya, reset', danger: true },
  )
  if (!ok) return
  mfaBusy.value = true
  mfaMsg.value = ''
  try {
    const d = await stepup.require(
      () => api(`/api/security/mfa/users/${encodeURIComponent(username)}/reset`, { method: 'POST' }),
      `Reset MFA ${username}`,
    )
    if (!d) return
    mfaMsg.value = (d.msg || 'MFA direset.'); NOTICE['mfaMsg'] = 'success'
    await loadMfaSettings()
  } catch (e) {
    mfaMsg.value = e.message; NOTICE['mfaMsg'] = 'error'
  } finally {
    mfaBusy.value = false
  }
}

const mfaUsersFiltered = computed(() => {
  const q = mfaSearch.value.trim().toLowerCase()
  const rows = mfaData.value?.users || []
  if (!q) return rows.slice(0, 60)
  return rows.filter((u) =>
    (u.username || '').toLowerCase().includes(q) ||
    (u.full_name || '').toLowerCase().includes(q) ||
    (u.role || '').toLowerCase().includes(q)
  ).slice(0, 200)
})

function shortSha(s) { return s ? String(s).slice(0, 12) + '…' : '—' }
function fmtDT(s) {
  if (!s) return '—'
  const t = s.includes('T') ? s : s.replace(' ', 'T')
  return new Date(t).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })
}

// ---- Navigasi seksi (v2.37.0) — halaman panjang jadi terstruktur ----
// Fase 2 UX — seksi punya scope. Panel operasional tidak lagi memuat
// kebijakan/teknis; /system hanya memuat MFA/Deploy/Versi/Retensi/Demo.
// Retensi dan Demo menyentuh data global, jadi HO-only; IT hanya read-only
// pada Deploy & Versi.
const isIT = computed(() => String(auth.role || '').startsWith('it_'))
const ALL_SECTIONS = [
  { key: 'master', id: 'sec-master', icon: 'car', label: 'Data Master', scope: 'operational' },
  { key: 'air', id: 'sec-air', icon: 'droplet', label: 'Air Minum', scope: 'operational' },
  { key: 'voucher', id: 'sec-voucher', icon: 'credit-card', label: 'Voucher Rekanan', scope: 'operational' },
  { key: 'sheetsync', id: 'sec-sheetsync', icon: 'link', label: 'Sumber Sheet', scope: 'operational' },
  { key: 'receptionist-realtime', id: 'sec-receptionist-realtime', icon: 'refresh', label: 'Realtime Sheet', scope: 'operational' },
  { key: 'cabang', id: 'sec-cabang', icon: 'building', label: 'Cabang & Nomor', scope: 'operational' },
  { key: 'branding', id: 'sec-branding', icon: 'globe', label: 'Identitas', scope: 'operational' },
  { key: 'lainnya', id: 'sec-lainnya', icon: 'truck', label: 'Driver & Kendaraan', scope: 'operational' },
  { key: 'deploy', id: 'sec-deploy', icon: 'upload', label: 'Deploy', scope: 'system', itVisible: true },
  { key: 'versi', id: 'sec-versi', icon: 'info', label: 'Versi', scope: 'system', itVisible: true },
  { key: 'mfa', id: 'sec-mfa', icon: 'shield', label: 'MFA', scope: 'system', hoOnly: true },
  { key: 'kepatuhan', id: 'sec-kepatuhan', icon: 'archive', label: 'Retensi (ISO)', scope: 'system', hoOnly: true },
  { key: 'demo', id: 'sec-demo', icon: 'box', label: 'Data Demo', scope: 'system', hoOnly: true },
]
const SYSTEM_KEYS = ALL_SECTIONS.filter((s) => s.scope === 'system').map((s) => s.key)
const SECTIONS = computed(() => ALL_SECTIONS.filter((s) => {
  if (s.scope !== props.scope) return false
  if (s.hoOnly && !auth.isHoAdmin) return false
  if (isIT.value && !s.itVisible) return false
  return true
}))
const activeTab = ref('')
function tabFromQuery() {
  const q = String(route.query.tab || '')
  return SECTIONS.value.some((s) => s.key === q) ? q : (SECTIONS.value[0]?.key || '')
}
watch([() => route.query.tab, SECTIONS], () => { activeTab.value = tabFromQuery() }, { immediate: true })
const navRef = ref(null)
function selectTab(key) {
  activeTab.value = key
  if (route.query.tab !== key) router.replace({ query: { ...route.query, tab: key } })
}
// Panah kiri/kanan (dan Home/End) memindahkan fokus sekaligus memilih tab.
function moveTab(index, delta) {
  const tabs = SECTIONS.value
  if (!tabs.length) return
  const next = delta === 0 ? index : (index + delta + tabs.length) % tabs.length
  selectTab(tabs[next].key)
  nextTick(() => navRef.value?.querySelectorAll('[role="tab"]')[next]?.focus())
}

function loadScopeData() {
  if (isSystemScope.value) {
    loadIdentityForm()
    loadDeployStatus()
    if (auth.isHoAdmin) { loadMfaSettings(); loadRetention(); loadDocs(); loadDemoStatus() }
    return
  }
  load(); loadWaterNames(); loadVoucherCfg(); loadEditEnabled(); loadIdentityForm(); loadBranches(); loadDocSequences(); loadSheetUrls(); loadInOutMode(); loadWebhook()
}

onMounted(() => {
  // Bookmark lama /settings?tab=mfa (dan tab sistem lain) diarahkan ke /system.
  if (!isSystemScope.value && SYSTEM_KEYS.includes(String(route.query.tab || '')) && auth.isHoAdmin) {
    router.replace({ path: '/system', query: route.query })
    return
  }
  loadScopeData()
})
// Vue Router memakai komponen yang sama untuk /settings dan /system; saat
// scope berubah, instance tidak di-mount ulang, jadi muat data scope baru.
watch(() => props.scope, () => loadScopeData())
</script>

<template>
  <div>
    <PageHeader icon="settings" :title="isSystemScope ? 'Sistem & Tata Kelola' : 'Pengaturan'"
                :subtitle="isSystemScope ? 'Kebijakan, versi, dan teknis — Admin Pusat; IT read-only' : 'Konfigurasi operasional — data master, tarif & integrasi'" />
    <div v-if="msg" class="alert" role="status" aria-live="polite"
         :class="noticeClass('msg')">{{ msg }}</div>
    <div v-if="loading"><LoadingState :rows="4" label="Memuat pengaturan…" /></div>
    <div v-else-if="err"><ErrorState :message="err" @retry="load" /></div>
    <template v-else>
      <!-- Peta seksi: tab, URL `?tab=` bisa di-bookmark -->
      <nav ref="navRef" class="settings-nav" role="tablist" aria-label="Peta pengaturan">
        <button v-for="(s, i) in SECTIONS" :key="s.key" type="button" class="settings-nav-btn"
                :id="`tab-${s.key}`" role="tab"
                :aria-selected="activeTab === s.key ? 'true' : 'false'"
                :aria-controls="`panel-${s.key}`"
                :aria-current="activeTab === s.key ? 'page' : undefined"
                :tabindex="activeTab === s.key ? 0 : -1"
                :class="{ active: activeTab === s.key }"
                @click="selectTab(s.key)"
                @keydown.left.prevent="moveTab(i, -1)"
                @keydown.right.prevent="moveTab(i, 1)"
                @keydown.home.prevent="moveTab(0, 0)"
                @keydown.end.prevent="moveTab(SECTIONS.length - 1, 0)">
          <Icon :name="s.icon" :size="14" />
          <span>{{ s.label }}</span>
        </button>
      </nav>

      <div class="settings-panel" role="tabpanel" :id="`panel-${activeTab}`"
           :aria-labelledby="`tab-${activeTab}`" tabindex="0">

      <template v-if="activeTab === 'master'">
      <SectionCard id="sec-master" icon="car" title="Data Master"
                   description="Kendaraan & tipe BBM · data driver dikelola di Manajemen User (satu akun = satu driver)">
        <template #actions>
          <router-link class="btn btn-sm" to="/users"><Icon name="users" :size="14" /> User &amp; Driver</router-link>
          <button class="btn btn-sm" @click="showVehicleForm = true"><Icon name="plus" :size="14" /> Tambah Kendaraan</button>
          <button class="btn btn-sm" :disabled="busy" @click="resetDriverPinMassal" title="Reset PIN semua akun driver ke PIN acak aman"><Icon name="key" :size="14" /> Reset PIN Driver (acak)</button>
        </template>
      </SectionCard>

      <SectionCard icon="users" title="Buat Akun Sekaligus"
                   description="Buat akun login (role driver / marketing, PIN acak aman yang ditampilkan setelah dibuat) untuk semua driver aktif dan semua user di dropdown marketing yang belum punya akun. Akun yang sudah ada dilewati — idempoten.">
        <div class="row" style="gap:8px;">
          <button class="btn btn-primary btn-sm" :disabled="bulkBusy" @click="bulkCreate('driver')"><Icon name="users" :size="14" /> Buat Akun Semua Driver</button>
          <button class="btn btn-sm" :disabled="bulkBusy" @click="bulkCreate('marketing')"><Icon name="megaphone" :size="14" /> Buat Akun User Marketing</button>
          <span v-if="bulkMsg" class="alert" role="status" aria-live="polite"
                :class="noticeClass('bulkMsg')"
                style="margin:0;padding:6px 10px;">{{ bulkMsg }}</span>
        </div>
      </SectionCard>
      </template>

      <SectionCard v-if="activeTab === 'air'" id="sec-air" icon="droplet" title="Tanda Terima Air Minum"
                   description="Nama penandatangan dokumen PDF pembelian air minum — Finance selaku Menyerahkan & GA selaku Menerima.">
        <div class="form-grid" style="margin-top:12px;">
          <FormField label="Nama Finance (Menyerahkan)" field-id="water-finance">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="waterNames.finance" placeholder="mis. Rina Wijaya" />
            </template>
          </FormField>
          <FormField label="Nama GA (Menerima)" field-id="water-ga">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="waterNames.ga" placeholder="mis. Andi Prasetyo" />
            </template>
          </FormField>
          <FormField label="Nama Kepala Cabang (Mengetahui — export rekap)" field-id="water-head">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="waterNames.head" placeholder="mis. Budi Santoso" />
            </template>
          </FormField>
        </div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px;">
          <span v-if="waterMsg" class="muted" role="status" aria-live="polite" style="font-size:12px;">{{ waterMsg }}</span>
          <button class="btn btn-primary btn-sm" :disabled="busy" @click="saveWaterNames"><Icon name="save" :size="14" /> Simpan nama TTD</button>
        </div>
        <div class="water-toggle" style="margin-top:14px;padding-top:12px;border-top:1px solid var(--border);">
          <div class="row" style="align-items:flex-start;gap:10px;flex-wrap:wrap;">
            <div class="grow">
              <b style="font-size:13px;">Edit &amp; hapus transaksi oleh Finance</b>
              <p class="muted" style="font-size:11px;margin:4px 0 0;">
                Bila <b>AKTIF</b>: Finance boleh mengedit (tanggal/item/remark) pengajuan berstatus Menunggu &amp;
                Terverifikasi, dan menghapus pengajuan secara permanen. Setiap perubahan wajib verifikasi PIN (step-up)
                dan tercatat lengkap di Audit Log (data lama tersimpan sebagai snapshot). Status <b>Ditolak</b> tidak bisa diedit.
              </p>
            </div>
            <label class="switch" style="flex-shrink:0;">
              <input type="checkbox" role="switch" :aria-checked="waterEditEnabled ? 'true' : 'false'"
                     :checked="waterEditEnabled" :disabled="waterEditBusy" @change="toggleWaterEdit($event)" />
              <span class="slider"><span class="slider-label">{{ waterEditEnabled ? 'Aktif' : 'Nonaktif' }}</span></span>
            </label>
          </div>
          <span v-if="waterEditMsg" class="muted" style="font-size:12px;">{{ waterEditMsg }}</span>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'voucher'" id="sec-voucher" icon="credit-card" title="Voucher BBM Rekanan"
                   description="SPBU mitra memberi voucher + blanko ke driver; kantor membayar mitra per periode. Nilai voucher berlaku untuk cabang ini dan disimpan per transaksi saat dipakai, sehingga perubahan harga tidak mengubah histori.">
        <div class="form-grid" style="margin-top:12px;">
          <FormField label="Nilai Voucher (Rp)" field-id="voucher-value">
            <template #default="{ id }">
              <input :id="id" class="input" type="number" min="1" v-model.number="voucherCfg.value" data-testid="voucher-cfg-value" />
            </template>
          </FormField>
          <FormField label="Nama SPBU Mitra (default)" field-id="voucher-partner">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="voucherCfg.partner" placeholder="mis. SPBU 54.601.01" data-testid="voucher-cfg-partner" />
            </template>
          </FormField>
        </div>
        <div class="alert" style="padding:6px 10px;font-size:12px;margin-top:8px;">
          Nominal yang ditagihkan ke mitra = <b>nilai voucher + kode harian</b> cabang.
          Contoh: Rp {{ Number(voucherCfg.value || 0).toLocaleString('id-ID') }} + kode 700
          = Rp {{ (Number(voucherCfg.value || 0) + 700).toLocaleString('id-ID') }}.
        </div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px;">
          <span v-if="voucherMsg" class="muted" role="status" aria-live="polite" style="font-size:12px;">{{ voucherMsg }}</span>
          <button class="btn btn-primary btn-sm" :disabled="busy" @click="saveVoucherCfg">Simpan pengaturan</button>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'sheetsync'" id="sec-sheetsync" icon="link" title="Sumber Sheet Receptionist"
                   description="URL Google Sheet sumber data Pelamar & In-Out Karyawan (auto-sync tiap 30 menit). Bila sheet privat, deploy Google Apps Script Web App (JSON rows) dengan akun yang punya akses, lalu tempel URL /exec di sini — tanpa ubah kode.">
        <div class="form-grid" style="margin-top:12px;">
          <FormField label="Sheet Pelamar (kolom: Tanggal Interview, Jam, Nama, …)" field-id="sheet-applicants"
                     :hint="sheetSyncMeta.applicants ? `Sinkron terakhir: ${sheetSyncMeta.applicants}` : ''">
            <template #default="{ id, describedby }">
              <div class="row" style="gap:6px;">
                <input :id="id" :aria-describedby="describedby" class="input" v-model="sheetUrls.applicants"
                       placeholder="https://docs.google.com/…/gviz/tq?tqx=out:csv atau …/exec" style="flex:1;" />
                <button class="btn btn-sm" :disabled="sheetTestBusy === 'applicants'" @click="testSheetUrl('applicants')">{{ sheetTestBusy === 'applicants' ? 'Menguji…' : 'Uji' }}</button>
              </div>
            </template>
          </FormField>
          <FormField label="Sheet In-Out Karyawan (kolom: Nama, Jabatan, Pergi, …)" field-id="sheet-inout"
                     :hint="sheetSyncMeta.inout ? `Sinkron terakhir: ${sheetSyncMeta.inout}` : ''">
            <template #default="{ id, describedby }">
              <div class="row" style="gap:6px;">
                <input :id="id" :aria-describedby="describedby" class="input" v-model="sheetUrls.inout"
                       placeholder="https://docs.google.com/…/gviz/tq?tqx=out:csv atau …/exec" style="flex:1;" />
                <button class="btn btn-sm" :disabled="sheetTestBusy === 'inout'" @click="testSheetUrl('inout')">{{ sheetTestBusy === 'inout' ? 'Menguji…' : 'Uji' }}</button>
              </div>
            </template>
          </FormField>
        </div>
        <div v-if="sheetTest" class="alert" role="status" aria-live="polite"
             :class="sheetTest.status === 'success' && sheetTest.header_ok ? 'alert-success' : sheetTest.status === 'success' ? 'alert-warning' : 'alert-error'"
             style="margin-top:10px;font-size:12px;">
          <template v-if="sheetTest.status === 'success'">
            <Icon :name="sheetTest.header_ok ? 'check-circle' : 'alert-triangle'" :size="14" /> {{ sheetTest.rows }} baris terbaca.
            Header dikenali: {{ sheetTest.header_ok ? 'YA' : 'TIDAK' }}.
            <span v-if="sheetTest.sample_header">Contoh: {{ sheetTest.sample_header }}</span>
            <template v-if="!sheetTest.header_ok"> Periksa kembali pemetaan kolom / modul yang dipilih.</template>
          </template>
          <template v-else><Icon name="alert-triangle" :size="14" /> Gagal mengambil: {{ sheetTest.detail }}</template>
        </div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px;">
          <span v-if="sheetMsg" class="muted" role="status" aria-live="polite" style="font-size:12px;">{{ sheetMsg }}</span>
          <button class="btn btn-primary btn-sm" :disabled="sheetBusy" @click="saveSheetUrls">Simpan URL</button>
        </div>
      </SectionCard>

      <!-- Webhook realtime + mode in-out (v2.42) -->
      <SectionCard v-if="activeTab === 'receptionist-realtime'" id="sec-receptionist-realtime"
                   icon="refresh" title="Realtime Sheet Receptionist"
                   description="Data Pelamar & In-Out Karyawan bisa ter-update realtime: Google Apps Script (trigger onEdit) mendorong setiap edit langsung ke aplikasi lewat webhook di bawah — tanpa menunggu sync 30 menit. Template: scripts/gas_bridge_receptionist_v2.gs.">
        <div class="form-grid" style="margin-top:12px;">
          <FormField label="Mode pencatatan In-Out Karyawan" field-id="inout-mode">
            <template #default="{ id }">
              <div class="row" style="gap:6px;">
                <select :id="id" class="select" v-model="inoutMode" style="flex:1;">
                  <option value="hybrid">Hybrid — resepsionis catat dari aplikasi + sheet (disarankan)</option>
                  <option value="sheet">Sheet saja — aplikasi read-only</option>
                </select>
                <button class="btn btn-sm btn-primary" @click="saveInOutMode">
                  <Icon name="save" :size="14" /> Simpan
                </button>
              </div>
              <div v-if="inoutModeMsg" class="muted" role="status" aria-live="polite"
                   style="font-size:11px;margin-top:4px;">{{ inoutModeMsg }}</div>
            </template>
          </FormField>
          <FormField label="Webhook URL (dipakai Apps Script)" field-id="webhook-url">
            <template #default="{ id }">
              <input :id="id" class="input" :value="webhook.url_hint" readonly />
            </template>
          </FormField>
          <FormField :label="`Secret ${webhook.header} (${webhook.revealed ? 'terlihat' : 'disembunyikan'})`"
                     field-id="webhook-secret">
            <template #default="{ id }">
              <div class="row" style="gap:6px;">
                <input :id="id" class="input" :type="webhook.revealed ? 'text' : 'password'"
                       :value="webhook.secret" readonly style="flex:1;" />
                <button class="btn btn-sm" @click="webhook.revealed = !webhook.revealed">
                  <Icon :name="webhook.revealed ? 'eye-off' : 'eye'" :size="14" />
                  {{ webhook.revealed ? 'Sembunyikan' : 'Lihat' }}
                </button>
                <button class="btn btn-sm" @click="copyWebhook"><Icon name="file" :size="14" /> Salin</button>
                <button class="btn btn-sm btn-danger" :disabled="webhookBusy" @click="rotateWebhook">
                  <Icon name="refresh" :size="14" /> Rotasi
                </button>
              </div>
              <div class="muted" style="font-size:11px;margin-top:4px;">
                Ganti secret (rotasi) bila dicurigai bocor — token lama langsung mati;
                perbarui di Apps Script (REC_v2_setSecret).
              </div>
              <div v-if="webhookMsg" class="muted" role="status" aria-live="polite"
                   style="font-size:11px;margin-top:4px;">{{ webhookMsg }}</div>
            </template>
          </FormField>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'cabang'" id="sec-cabang" icon="building"
                   :title="auth.isHoAdmin ? 'Cabang (Multi-Cabang)' : 'Cabang Anda'"
                   :description="auth.isHoAdmin ? 'Satu instalasi melayani banyak cabang — setiap cabang punya database sendiri (isolasi data penuh). Alamat & telepon tiap cabang dipakai sebagai kop dokumen resmi (PDF/Excel export) — perbarui di sini bila kantor pindah.' : 'Anda login sebagai Admin Cabang — data dan operasional dibatasi ke cabang aktif. Perubahan identitas cabang, database, dan status aktif hanya dapat dilakukan Admin Pusat.'">
        <template #actions>
          <button v-if="auth.isHoAdmin" class="btn btn-primary btn-sm" @click="openBranchForm(null)"><Icon name="plus" :size="14" /> Tambah Cabang</button>
          <template v-if="auth.isHoAdmin">
            <label class="muted" for="settings-switch-branch" style="font-size:12px;">Ganti cabang (Admin Pusat):</label>
            <select id="settings-switch-branch" class="select" style="width:auto;" :value="currentBranch?.code"
                    :disabled="branchBusy" @change="switchBranch($event.target.value)">
              <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }} ({{ b.code }})</option>
            </select>
          </template>
          <StatusBadge v-else tone="neutral" icon="lock" label="Admin cabang — operasional cabang ini saja" />
          <span v-if="branchMsg" class="alert" role="status" aria-live="polite"
                :class="noticeClass('branchMsg')"
                style="margin:0;padding:6px 10px;">{{ branchMsg }}</span>
        </template>
        <p class="muted" style="font-size:11px;margin:0 0 10px;">Cabang aktif: <b>{{ currentBranch?.name || '—' }}</b></p>
        <DataTable :columns="BRANCH_COLUMNS" :rows="branches" row-key="code" caption="Daftar cabang"
                   :loading="branchesLoading" loading-label="Memuat cabang…"
                   :error="branchesErr" @retry="loadBranches">
          <template #cell-code="{ row: b }"><b>{{ b.code }}</b></template>
          <template #cell-city="{ row: b }">{{ b.city || '—' }}</template>
          <template #cell-status="{ row: b }">
            <StatusBadge :tone="b.is_active ? 'success' : 'danger'"
                         :label="b.is_active ? 'Aktif' : 'Nonaktif'" />
          </template>
          <template #cell-actions="{ row: b }">
            <template v-if="auth.isHoAdmin">
              <button class="btn btn-sm" @click="openBranchForm(b)"
                      title="Edit identitas cabang" aria-label="Edit identitas cabang">Edit</button>
              <RowMenu label="Aksi lain cabang">
                <button class="row-menu-item" type="button" @click="ensureDb(b.code)">
                  <Icon name="database" :size="14" /> Sinkronkan database
                </button>
                <button class="row-menu-item" type="button" @click="seedDemoBranch(b.code)">
                  <Icon name="box" :size="14" /> Tanam data demo
                </button>
                <button class="row-menu-item" type="button" @click="cleanDemoBranch(b.code)">
                  <Icon name="trash" :size="14" /> Bersihkan data demo
                </button>
                <button class="row-menu-item" type="button" :class="{ danger: b.is_active }"
                        :disabled="branchBusy" @click="toggleBranch(b.code, !b.is_active)">
                  <Icon name="power" :size="14" />
                  {{ b.is_active ? 'Nonaktifkan cabang' : 'Aktifkan cabang' }}
                </button>
              </RowMenu>
            </template>
            <span v-else class="muted" style="font-size:11px;">Read-only</span>
          </template>
          <template #empty>
            <EmptyState icon="building" message="Belum ada cabang"
                        hint="Tambahkan cabang untuk memulai isolasi data per kantor." />
          </template>
        </DataTable>
      </SectionCard>

      <SectionCard icon="list" title="Nomor Dokumen (Penomoran)"
                   description="Nomor urut harian per cabang & jenis dokumen — format PREFIX-CABANG-TANGGAL-0001 (mis. WTR-SBY-20260905-0001). Daftar ini hanya menampilkan counter yang sudah terpakai. Reset dipakai untuk memulai dari 0001 lagi — hati-hati: jangan reset bila masih ada dokumen dengan nomor tersebut hari ini.">
        <template #actions>
          <label class="muted" for="docseq-filter" style="font-size:12px;">Filter cabang:</label>
          <select id="docseq-filter" class="select" style="width:auto;" v-model="docseqFilter">
            <option value="">Semua cabang</option>
            <option v-for="b in docseqs" :key="b.code" :value="b.code">{{ b.name }} ({{ b.code }})</option>
          </select>
          <button class="btn btn-sm" :disabled="docseqLoading" @click="loadDocSequences">Muat ulang</button>
          <span v-if="docseqMsg" class="alert" role="status" aria-live="polite"
                :class="noticeClass('docseqMsg')"
                style="margin:0;padding:6px 10px;">{{ docseqMsg }}</span>
        </template>
        <DataTable :columns="DOCSEQ_COLUMNS" :rows="docseqRows" row-key="seq_key"
                   :loading="docseqLoading" loading-label="Memuat nomor dokumen…"
                   :error="docseqErr" @retry="loadDocSequences"
                   caption="Counter nomor dokumen per cabang">
          <template #cell-branch="{ row: r }">
            <b>{{ r.branch }}</b>
            <div class="muted" style="font-size:11px;">{{ r.branchName }}</div>
          </template>
          <template #cell-prefix="{ row: r }"><code>{{ r.prefix }}</code></template>
          <template #cell-date="{ row: r }">{{ fmtSeqDate(r.date) }}</template>
          <template #cell-seq="{ row: r }"><b>{{ String(r.seq).padStart(4, '0') }}</b></template>
          <template #cell-actions="{ row: r }">
            <button class="btn btn-sm" @click="resetSeq(r)">Reset</button>
          </template>
          <template #empty>
            <EmptyState icon="list" message="Belum ada nomor dokumen"
                        hint="Counter muncul setelah dokumen pertama diterbitkan." />
          </template>
        </DataTable>
      </SectionCard>

      <SectionCard v-if="activeTab === 'kepatuhan'" id="sec-kepatuhan" icon="archive"
                   title="Retensi & Arsip Dokumen"
                   description="Kebijakan retensi per kelas dokumen (detail: RETENTION_POLICY.md). Baris yang lewat masa retensi dihitung dari tanggal kolom masing-masing (tanggal transaksi / dibuat). TIDAK ada penghapusan otomatis — penghancuran data bisnis butuh persetujuan manajemen & dieksekusi manual. Satu-satunya tindakan di sini: arsipkan audit trail yang sudah lewat masa aktif (dipindah ke tabel arsip, bukan dihapus).">
        <template #actions>
          <StatusBadge tone="neutral" label="Tahap 5/6 ISO · A.8.2 · ISO 15489" />
          <button class="btn btn-sm" :disabled="retentionBusy" @click="loadRetention">Muat inventaris</button>
          <FormField label="Arsipkan audit log > (hari)" field-id="archive-days">
            <template #default="{ id }">
              <input :id="id" class="input" type="number" min="30" v-model.number="archiveDays"
                     style="width:90px;padding:3px 6px;" />
            </template>
          </FormField>
          <button class="btn btn-sm" :disabled="retentionBusy" @click="archiveAuditLogs">Arsipkan audit trail</button>
          <span v-if="retentionMsg" class="alert" role="status" aria-live="polite"
                :class="noticeClass('retentionMsg')"
                style="margin:0;padding:6px 10px;">{{ retentionMsg }}</span>
        </template>
        <DataTable :columns="RETENTION_COLUMNS" :rows="retentionRows" row-key="key"
                   :loading="retentionBusy" loading-label="Memuat inventaris retensi…"
                   :error="retentionErr" @retry="loadRetention"
                   caption="Inventaris retensi dokumen">
          <template #cell-label="{ row: c }">
            <b>{{ c.label }}</b>
            <div class="muted" style="font-size:11px;">{{ c.note }}</div>
          </template>
          <template #cell-retention_days="{ row: c }">{{ fmtDays(c.retention_days) }}</template>
          <template #cell-total="{ row: c }">{{ Number(c.total || 0).toLocaleString('id-ID') }}</template>
          <template #cell-expired="{ row: c }">
            <b v-if="c.expired" style="color:var(--warning);">{{ Number(c.expired).toLocaleString('id-ID') }}</b>
            <span v-else class="muted">0</span>
          </template>
          <template #cell-range="{ row: c }">
            <span class="muted" style="font-size:11px;">{{ c.oldest ? c.oldest.slice(0, 10) : '—' }} s/d {{ c.newest ? c.newest.slice(0, 10) : '—' }}</span>
          </template>
          <template #empty>
            <EmptyState icon="archive" message="Inventaris retensi belum dimuat"
                        hint="Muat inventaris untuk memeriksa jumlah dokumen per kelas." />
          </template>
        </DataTable>
        <details v-if="retention?.actions?.length" style="margin-top:8px;">
          <summary class="muted" style="font-size:12px;cursor:pointer;">Riwayat tindakan retensi ({{ retention.actions.length }})</summary>
          <div class="table-wrap" style="margin-top:6px;">
            <table class="tbl">
              <thead><tr><th>Waktu</th><th>Kelas</th><th>Aksi</th><th>DB</th><th>Baris</th><th>Oleh</th></tr></thead>
              <tbody>
                <tr v-for="a in retention.actions" :key="a.id">
                  <td style="font-size:11px;">{{ fmtDT(a.created_at) }}</td>
                  <td>{{ a.class_key }}</td>
                  <td>{{ a.action }}</td>
                  <td class="muted" style="font-size:11px;">{{ a.db_name }}</td>
                  <td>{{ a.rows_affected }}</td>
                  <td>{{ a.actor }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </details>
      </SectionCard>

      <SectionCard icon="shield" title="Verifikasi & Registri Dokumen"
                   description="Setiap PDF resmi (Tanda Terima Air Minum, Form Permohonan Overtime, dll.) dicatat hash SHA-256-nya + penandatangan + waktu terbit di registri. Unggah PDF untuk membuktikan dokumen utuh (tidak diubah sejak diterbitkan) dan melihat siapa yang menerbitkannya.">
        <template #actions>
          <StatusBadge tone="neutral" label="Tahap 6/6 ISO · A.8.2" />
          <FormField label="Berkas PDF" field-id="doc-file" class="doc-file-field">
            <template #default="{ id }">
              <input :id="id" type="file" accept=".pdf,application/pdf"
                     @change="onDocFile" style="font-size:12px;max-width:220px;" />
            </template>
          </FormField>
          <button class="btn btn-primary btn-sm" :disabled="docVerifyBusy || !docFile" @click="verifyDoc"><Icon name="search" :size="14" /> Verifikasi dokumen</button>
          <button class="btn btn-sm" @click="loadDocs">Muat registri</button>
        </template>
        <div v-if="docVerifyResult" class="alert" role="status" aria-live="polite" style="margin:0 0 10px;"
             :class="docVerifyResult.error ? 'alert-error' : (docVerifyResult.found ? 'alert-success' : 'alert-error')">
          <template v-if="docVerifyResult.error"><Icon name="alert-triangle" :size="14" /> {{ docVerifyResult.error }}</template>
          <template v-else-if="docVerifyResult.found">
            <Icon name="check-circle" :size="14" /> <b>{{ docVerifyResult.document.doc_type }} {{ docVerifyResult.document.doc_no }}</b>
            — diterbitkan {{ fmtDT(docVerifyResult.document.created_at) }} oleh
            <b>{{ docVerifyResult.document.signer_name || '—' }}</b> ({{ docVerifyResult.document.signer_role || '—' }}) ·
            cabang {{ docVerifyResult.document.branch_code || '—' }} ·
            SHA-256 <code>{{ shortSha(docVerifyResult.document.sha256) }}</code>
          </template>
          <template v-else>{{ docVerifyResult.msg }}</template>
        </div>
        <DataTable :columns="DOC_COLUMNS" :rows="docs" row-key="id"
                   :loading="docsBusy" loading-label="Memuat registri dokumen…"
                   :error="docsErr" @retry="loadDocs"
                   caption="Registri dokumen resmi">
          <template #cell-created_at="{ row: doc }">
            <span style="font-size:11px;">{{ fmtDT(doc.created_at) }}</span>
          </template>
          <template #cell-doc_no="{ row: doc }"><code>{{ doc.doc_no }}</code></template>
          <template #cell-branch_code="{ row: doc }">{{ doc.branch_code || '—' }}</template>
          <template #cell-signer="{ row: doc }">
            {{ doc.signer_name || '—' }}
            <span class="muted" style="font-size:11px;">({{ doc.signer_role || '—' }})</span>
          </template>
          <template #cell-sha256="{ row: doc }">
            <code style="font-size:11px;">{{ shortSha(doc.sha256) }}</code>
          </template>
          <template #empty>
            <EmptyState icon="file" message="Belum ada dokumen terdaftar"
                        hint="PDF resmi tercatat otomatis saat diunduh." />
          </template>
        </DataTable>
      </SectionCard>

      <!-- v2.112.0 — MFA TOTP (khusus Admin Pusat/HO) -->
      <SectionCard v-if="activeTab === 'mfa' && auth.isHoAdmin" id="sec-mfa" icon="shield"
                   title="Verifikasi Dua Langkah (MFA)"
                   description="Selain PIN, user memasukkan kode 6 digit dari aplikasi authenticator (Microsoft Authenticator, Google Authenticator, Authy, dsb.). Default: wajib untuk semua role kecuali marketing, ob, driver. Masa tenggang mencegah lockout massal saat kebijakan baru diaktifkan.">
        <template #actions>
          <StatusBadge tone="warning" label="HO-only" />
          <StatusBadge tone="info"
                       :label="`Terdaftar ${mfaData?.stats?.enrolled || 0} / ${mfaData?.stats?.total || 0} user aktif`" />
          <button class="btn btn-primary btn-sm" :disabled="mfaBusy"
                  @click="saveMfaSettings"><Icon name="save" :size="14" /> Simpan kebijakan MFA</button>
        </template>

        <p class="muted mfa-last-change" style="font-size:11px;margin:0 0 10px;">
          Perubahan terakhir:
          <template v-if="mfaData?.last_change">
            <b>{{ mfaData.last_change.by }}</b> · {{ mfaData.last_change.at }}
          </template>
          <template v-else>Belum ada perubahan tercatat.</template>
        </p>

        <div v-if="mfaMsg" class="alert" role="status" aria-live="polite"
             :class="noticeClass('mfaMsg')"
             style="margin:0 0 10px;">{{ mfaMsg }}</div>

        <div class="form-grid">
          <FormField label="Kebijakan MFA" field-id="mfa-policy">
            <template #default="{ id }">
              <select :id="id" class="select" v-model="mfaCfg.policy">
                <option value="off">Nonaktif — kill switch (tidak ada yang diminta)</option>
                <option value="optional">Opsional — user boleh mendaftar sendiri</option>
                <option value="required_roles">Wajib untuk role terpilih</option>
              </select>
            </template>
          </FormField>
          <FormField label="Masa tenggang (hari)" field-id="mfa-grace"
                     hint="Hanya berlaku untuk kebijakan Wajib: user yang belum mendaftar masih bisa login sampai tenggang habis. Set 0 untuk menegakkan segera.">
            <template #default="{ id, describedby }">
              <input :id="id" :aria-describedby="describedby" class="input" type="number" min="0" max="365"
                     v-model.number="mfaCfg.grace_days" />
            </template>
          </FormField>
        </div>
        <p v-if="mfaData?.grace_days_left > 0" class="muted" style="font-size:11px;margin:6px 0 0;">
          Sisa masa tenggang: <b>{{ Math.ceil(mfaData.grace_days_left) }} hari</b>.
        </p>

        <div v-if="mfaCfg.policy === 'required_roles'" style="margin-top:10px;">
          <b style="font-size:12px;">Role yang wajib MFA</b>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;">
            <label v-for="r in (mfaData?.roles || [])" :key="r.role"
                   style="display:flex;align-items:center;gap:6px;border:1px solid var(--border);border-radius:8px;padding:5px 9px;font-size:12px;cursor:pointer;">
              <input type="checkbox" :checked="mfaRoleChecked(r.role)"
                     @change="toggleMfaRole(r.role)" />
              {{ r.role }}
              <span class="muted" style="font-size:10px;">{{ r.enrolled }}/{{ r.total }}</span>
            </label>
          </div>
          <p class="muted" style="font-size:10px;margin-top:6px;">
            Angka = sudah mendaftar / total user aktif pada role tersebut.
            Role <b>marketing, ob, driver</b> default tidak dicentang.
          </p>
        </div>

        <div style="margin-top:16px;border-top:1px solid var(--border);padding-top:12px;">
          <div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap;">
            <b style="font-size:12px;">Status per user</b>
            <FormField label="Cari user" field-id="mfa-search" class="mfa-search-field">
              <template #default="{ id }">
                <input :id="id" class="input" style="max-width:240px;" v-model="mfaSearch"
                       placeholder="Cari username / nama / role…" />
              </template>
            </FormField>
          </div>
          <DataTable :columns="MFA_COLUMNS" :rows="mfaUsersFiltered" row-key="username"
                     table-class="tbl mfa-table" caption="Status MFA per user"
                     :loading="mfaLoading" loading-label="Memuat status MFA…"
                     :error="mfaErr" @retry="loadMfaSettings">
            <template #cell-username="{ row: u }"><code>{{ u.username }}</code></template>
            <template #cell-mfa="{ row: u }">
              <StatusBadge :tone="u.mfa_enabled ? 'success' : 'neutral'"
                           :label="u.mfa_enabled ? 'Aktif' : 'Belum aktif'" />
            </template>
            <template #cell-enrolled_at="{ row: u }">
              <span class="muted">{{ u.mfa_enrolled_at ? fmtDT(u.mfa_enrolled_at) : '—' }}</span>
            </template>
            <template #cell-actions="{ row: u }">
              <button class="btn btn-sm" :disabled="mfaBusy || !u.mfa_enabled"
                      @click="resetMfaUser(u.username)">Reset</button>
            </template>
            <template #empty>
              <EmptyState icon="users" message="Tidak ada user yang cocok"
                          hint="Ubah kata pencarian atau muat ulang data MFA." />
            </template>
          </DataTable>
          <p class="muted" style="font-size:10px;margin-top:6px;">
            Reset menghapus rahasia TOTP &amp; kode pemulihan user. Gunakan bila user
            kehilangan ponsel dan kode pemulihan. Tindakan ini memerlukan PIN ulang
            (step-up) dan tercatat di Audit Log.
          </p>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'deploy'" id="sec-deploy" icon="upload" title="Status Deploy"
                   description="Guard deploy membandingkan versi image yang berjalan dengan versi repo (CHANGELOG.md). Bila repo lebih baru, server menolak request non-health dengan 503 sampai image di-rebuild — mencegah perilaku lama tetap melayani pengguna.">
        <template #actions>
          <StatusBadge :tone="deployTone" :label="deployBadge.label" />
          <button class="btn btn-sm" :disabled="deployBusy" @click="loadDeployStatus">Muat ulang</button>
        </template>
        <div v-if="deployStatus" class="form-grid">
          <FormField label="Versi berjalan (image)" field-id="deploy-running">
            <template #default="{ id }">
              <input :id="id" class="input" :value="deployStatus.running_version || '—'" readonly />
            </template>
          </FormField>
          <FormField label="Versi repo (CHANGELOG)" field-id="deploy-repo">
            <template #default="{ id }">
              <input :id="id" class="input" :value="deployStatus.repo_version || '—'" readonly />
            </template>
          </FormField>
          <FormField label="Mode guard" field-id="deploy-mode">
            <template #default="{ id }">
              <input :id="id" class="input" :value="deployStatus.mode || '—'" readonly />
            </template>
          </FormField>
        </div>
        <p v-if="deployStatus?.stale" class="alert alert-error" role="status" aria-live="polite" style="margin-top:10px;">
          <Icon name="alert-triangle" :size="14" /> Image tertinggal dari repo. Jalankan <code>docker compose up -d --build web</code>.
        </p>
        <p v-else-if="deployStatus" class="alert alert-success" role="status" aria-live="polite" style="margin-top:10px;">
          <Icon name="check-circle" :size="14" /> Versi image dan repo sudah sinkron.
        </p>
        <p v-else-if="deployErr" class="alert alert-error" role="alert" style="margin-top:10px;">{{ deployErr }}</p>
      </SectionCard>

      <!-- Fase 2 UX — versi hanya bisa dibaca; berubah lewat rilis, bukan form. -->
      <SectionCard v-if="activeTab === 'versi'" id="sec-versi" icon="info" title="Versi Sistem"
                   description="Versi dipakai untuk stamp rilis dan guard deploy. Nilainya mengikuti rilis yang berjalan dan tidak dapat diubah dari halaman ini.">
        <FormField label="Versi aplikasi" field-id="system-version">
          <template #default="{ id }">
            <input :id="id" class="input" :value="identity.system_version || identityForm.system_version || '—'" readonly />
          </template>
        </FormField>
      </SectionCard>

      <SectionCard v-if="activeTab === 'branding'" id="sec-branding" icon="globe"
                   title="Identitas Perusahaan / Cabang"
                   description="Variabel branding dipakai di PDF (kop surat & footer), halaman login, sidebar & watermark foto — bisa diubah Admin saat aplikasi dipakai cabang lain (siap multi-cabang).">
        <div class="form-grid">
          <FormField label="Nama Perusahaan" field-id="brand-company">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="identityForm.company_name" placeholder="PT BESTPROFIT FUTURES" />
            </template>
          </FormField>
          <FormField label="Nama Sistem / Aplikasi" field-id="brand-system">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="identityForm.system_name" placeholder="BPF WorkHub" />
            </template>
          </FormField>
          <FormField label="Subjudul (kantor | kota)" field-id="brand-subtitle">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="identityForm.company_subtitle" placeholder="Kantor Pusat | Jakarta" />
            </template>
          </FormField>
          <FormField label="Motto Halaman Login" field-id="brand-motto"
                     hint="Tampil di bawah nama perusahaan pada halaman login (maks. 80 karakter).">
            <template #default="{ id, describedby }">
              <input :id="id" :aria-describedby="describedby" class="input" v-model="identityForm.company_motto"
                     placeholder="Satu Platform, Semua Operasional" maxlength="80" />
            </template>
          </FormField>
          <FormField label="Alamat Kantor" field-id="brand-address">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="identityForm.company_address" placeholder="Jl. Darmo 45, Surabaya" />
            </template>
          </FormField>
          <FormField label="Telepon" field-id="brand-phone">
            <template #default="{ id }">
              <input :id="id" class="input" v-model="identityForm.company_phone" placeholder="031-1234567" />
            </template>
          </FormField>
        </div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:8px;">
          <span v-if="identityMsg" class="muted" role="status" aria-live="polite" style="font-size:12px;">{{ identityMsg }}</span>
          <button class="btn btn-primary btn-sm" :disabled="identityBusy" @click="saveIdentity"><Icon name="save" :size="14" /> Simpan identitas</button>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'demo' && auth.isHoAdmin" id="sec-demo" icon="box" title="Data Demo"
                   description="Buat atau bersihkan data demo (rute appointment DEMO-* & transaksi dummy) — data asli tidak terpengaruh. Memudahkan gladi resik / pelatihan user baru.">
        <div class="row" style="margin-top:10px;gap:8px;align-items:center;flex-wrap:wrap;">
          <button class="btn btn-primary btn-sm" :disabled="demoBusy" @click="demoSeed"><Icon name="box" :size="14" /> Buat data demo</button>
          <button class="btn btn-sm btn-danger" :disabled="demoBusy" @click="demoClean"><Icon name="trash" :size="14" /> Bersihkan data demo</button>
          <span v-if="demoStatus" class="muted" style="font-size:12px;">Rute demo: <b>{{ demoStatus.demo_appointments }}</b> · Transaksi demo: <b>{{ demoStatus.demo_transactions }}</b></span>
          <span v-if="demoMsg" class="alert" :class="noticeClass('demoMsg')" role="status"
                aria-live="polite" style="margin:0;padding:6px 10px;">{{ demoMsg }}</span>
        </div>
      </SectionCard>

      <SectionCard v-if="activeTab === 'lainnya'" icon="user" title="Driver"
                   description="Sumber data: akun user ber-role driver.">
        <template #actions>
          <router-link class="btn btn-sm" to="/users"><Icon name="edit" :size="14" /> Kelola di Manajemen User</router-link>
        </template>
        <div class="table-wrap">
          <table class="tbl">
            <thead><tr><th>Nama Driver</th><th>Nopol</th><th>Tipe</th><th>BBM</th><th>Akun</th><th>Status</th></tr></thead>
            <tbody>
              <tr v-for="d in drivers" :key="d.name">
                <td><b>{{ d.display_name || d.name }}</b><div class="muted" style="font-size:11px;">{{ d.name }}</div></td>
                <td>{{ d.nopol || '—' }}</td><td>{{ d.vehicle_type }}</td>
                <td>{{ d.bbm_type }}</td>
                <td><StatusBadge :tone="d.has_account ? 'success' : 'danger'" :label="d.has_account ? 'Terhubung' : 'Tanpa akun'" /></td>
                <td><StatusBadge :tone="d.is_active ? 'success' : 'neutral'" :label="d.is_active ? 'Aktif' : 'Nonaktif'" /></td>
              </tr>
              <tr v-if="!drivers.length"><td colspan="6" class="empty">Belum ada driver.</td></tr>
            </tbody>
          </table>
        </div>
      </SectionCard>

      <div v-if="activeTab === 'lainnya'" class="stat-grid">
        <SectionCard icon="car" title="Kendaraan">
          <div class="table-wrap">
            <table class="tbl">
              <thead><tr><th>Nopol</th><th>Tipe</th><th>Merk</th><th>KM Awal</th><th>Status</th><th></th></tr></thead>
              <tbody>
                <tr v-for="v in vehicles" :key="v.id || v.nopol">
                  <td><b>{{ v.nopol || '—' }}</b></td><td>{{ v.vehicle_type }}</td><td>{{ v.brand }}</td>
                  <td>
                    <label class="sr-only" :for="`odo-${v.id || v.nopol}`">KM awal {{ v.nopol || v.vehicle_type }}</label>
                    <input :id="`odo-${v.id || v.nopol}`" class="input" style="width:96px;" type="number"
                           min="0" v-model.number="v.initial_odo_km" />
                    <div class="muted" style="font-size:9px;">km saat mulai dipakai</div>
                  </td>
                  <td><StatusBadge :tone="v.is_active ? 'success' : 'neutral'" :label="v.is_active ? 'Aktif' : 'Nonaktif'" /></td>
                  <td><button class="btn btn-sm btn-icon" :disabled="busy" title="Simpan KM awal" aria-label="Simpan KM awal" @click="saveVehicleOdo(v)"><Icon name="save" :size="14" /></button></td>
                </tr>
              </tbody>
            </table>
          </div>
        </SectionCard>
        <SectionCard icon="fuel" title="Tipe BBM">
          <div class="table-wrap">
            <table class="tbl">
              <thead><tr><th>Nama</th><th>Harga/L</th><th>Status</th></tr></thead>
              <tbody>
                <tr v-for="b in bbms" :key="b.id || b.name">
                  <td><b>{{ b.name }}</b></td><td>{{ 'Rp ' + Number(b.price_per_liter || 0).toLocaleString('id-ID') }}</td>
                  <td><StatusBadge :tone="b.is_active ? 'success' : 'neutral'" :label="b.is_active ? 'Aktif' : 'Nonaktif'" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>
      </div>
    </template>

    <Modal v-if="showBulk && bulkResult" title="Hasil Buat Akun Sekaligus" @close="showBulk = false">
      <p class="alert alert-info" style="font-size:12px;">{{ bulkResult.msg }}</p>
      <p v-if="bulkResult.pin" class="alert alert-warning" style="font-size:12px;">
        PIN akun baru: <b>{{ bulkResult.pin }}</b> — salin sekarang, PIN tidak ditampilkan lagi.
      </p>
      <h4 style="margin:10px 0 6px;">🆕 Akun dibuat ({{ bulkResult.created.length }})</h4>
      <div v-if="bulkResult.created.length" class="table-wrap">
        <table class="tbl">
          <thead><tr><th>Username</th><th>Role</th><th>Tim</th></tr></thead>
          <tbody>
            <tr v-for="c in bulkResult.created" :key="c.username">
              <td><b>{{ c.username }}</b></td><td>{{ c.role }}</td><td>{{ c.team || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="muted" style="font-size:12px;">Tidak ada akun baru (semua sudah ada / tidak ada data).</p>
      <h4 style="margin:12px 0 6px;">⏭ Dilewati ({{ bulkResult.skipped.length }})</h4>
      <ul v-if="bulkResult.skipped.length" style="font-size:11px;margin:0;padding-left:18px;">
        <li v-for="(s, i) in bulkResult.skipped" :key="i">{{ s.name }} — {{ s.reason }}</li>
      </ul>
      <p v-else class="muted" style="font-size:12px;">—</p>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn btn-primary" @click="showBulk = false">Tutup</button>
      </div>
    </Modal>

    <Modal v-if="showBranchForm" :title="branchForm.id ? `Edit Cabang ${branchForm.code}` : 'Tambah Cabang'" @close="showBranchForm = false">
      <div class="form-grid">
        <FormField label="Kode Cabang" field-id="branch-code" required>
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.code" placeholder="mis. MLG" :disabled="!!branchForm.id" />
          </template>
        </FormField>
        <FormField label="Nama Cabang" field-id="branch-name" required>
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.name" placeholder="mis. Cabang Malang" />
          </template>
        </FormField>
        <FormField label="Nama Database" field-id="branch-db" required>
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.db_name" placeholder="mis. bpf_branch_malang" :disabled="!!branchForm.id" />
          </template>
        </FormField>
        <FormField label="Kota" field-id="branch-city">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.city" placeholder="Malang" />
          </template>
        </FormField>
        <FormField label="Alamat" field-id="branch-address">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.address" />
          </template>
        </FormField>
        <FormField label="Telepon" field-id="branch-phone">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.phone" />
          </template>
        </FormField>
        <FormField label="Nama Perusahaan" field-id="branch-company">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.company_name" placeholder="PT BESTPROFIT FUTURES" />
          </template>
        </FormField>
        <FormField label="Subjudul (kantor | kota)" field-id="branch-subtitle">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.company_subtitle" placeholder="Sistem Operasional | Malang" />
          </template>
        </FormField>
        <FormField label="Nama Sistem" field-id="branch-system">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.system_name" placeholder="BPF WorkHub" />
          </template>
        </FormField>
        <FormField label="Versi" field-id="branch-version">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="branchForm.system_version" placeholder="v2.20.1" />
          </template>
        </FormField>
      </div>
      <label class="muted" style="font-size:12px;display:flex;align-items:center;gap:6px;margin-top:8px;">
        <input type="checkbox" v-model="branchForm.ensure_db" /> Buat database cabang langsung (salinan skema)
      </label>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="showBranchForm = false">Batal</button>
        <button class="btn btn-primary" :disabled="branchBusy" @click="saveBranch">Simpan Cabang</button>
      </div>
    </Modal>

    <Modal v-if="showVehicleForm" title="Tambah Kendaraan" @close="showVehicleForm = false">
      <div class="form-grid">
        <FormField label="No. Polisi" field-id="vehicle-nopol" required>
          <template #default="{ id }">
            <input :id="id" class="input" v-model="vehicleForm.nopol" placeholder="mis. L 1234 AB" />
          </template>
        </FormField>
        <FormField label="Tipe Kendaraan" field-id="vehicle-type">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="vehicleForm.vehicle_type">
              <option v-for="t in vehicleTypes" :key="t" :value="t">{{ t }}</option>
            </select>
          </template>
        </FormField>
        <FormField label="Merk" field-id="vehicle-brand">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="vehicleForm.brand" />
          </template>
        </FormField>
        <FormField label="BBM Default" field-id="vehicle-bbm">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="vehicleForm.bbm_default">
              <option v-for="b in bbmNames" :key="b" :value="b">{{ b }}</option>
            </select>
          </template>
        </FormField>
        <FormField label="KM Awal Kendaraan" field-id="vehicle-odo"
                   hint="Odometer saat kendaraan mulai dipakai. Menjadi acuan awal di aplikasi driver; riwayat transaksi tidak diubah.">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" type="number" min="0"
                   v-model.number="vehicleForm.initial_odo_km" placeholder="cth: 81441" />
          </template>
        </FormField>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="showVehicleForm = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy" @click="addVehicle">Simpan</button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
/* Peta seksi — satu baris bergulir; tidak menutupi konten saat halaman di-scroll. */
.settings-nav {
  display: flex;
  flex-wrap: nowrap;
  gap: 6px;
  overflow-x: auto;
  overscroll-behavior-x: contain;
  scroll-snap-type: x proximity;
  padding: 4px 2px 10px;
  margin-bottom: 12px;
  scrollbar-width: thin;
}
.settings-nav::-webkit-scrollbar { height: 6px; }
.settings-nav::-webkit-scrollbar-thumb { background: var(--border); border-radius: 999px; }
.settings-nav-btn {
  flex: 0 0 auto;
  scroll-snap-align: start;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-2);
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  line-height: 1.2;
  cursor: pointer;
  transition: background .15s, color .15s, border-color .15s;
}
.settings-nav-btn:hover { background: var(--surface-2); color: var(--text); }
.settings-nav-btn.active {
  background: var(--primary-soft);
  color: var(--primary);
  border-color: var(--primary);
  font-weight: 600;
}
.settings-nav-btn:focus-visible { outline: none; box-shadow: var(--focus-ring); }
.settings-panel:focus-visible { outline: none; box-shadow: var(--focus-ring); border-radius: var(--radius); }
@media (max-width: 767px) {
  .settings-nav-btn { white-space: normal; max-width: 9.5rem; text-align: left; }
}

/* Toggle switch standar (dipakai fitur edit/hapus air minum) */
.switch { position: relative; display: inline-flex; align-items: center; cursor: pointer; }
.switch input { position: absolute; opacity: 0; width: 0; height: 0; }
.switch .slider {
  display: inline-flex;
  align-items: center;
  width: 88px;
  height: 28px;
  border-radius: 999px;
  background: var(--border);
  transition: background .2s;
  padding: 0 10px;
  justify-content: flex-end;
}
.switch .slider-label { color: var(--text); font-size: 10px; font-weight: 700; letter-spacing: .3px; }
.switch input:checked + .slider { background: var(--success); justify-content: flex-start; }
.switch input:checked + .slider .slider-label { color: #fff; }
.switch input:disabled + .slider { opacity: .6; cursor: wait; }
.switch input:focus-visible + .slider { outline: 2px solid var(--primary); outline-offset: 2px; }
.switch .slider::before {
  content: '';
  position: absolute;
  top: 4px;
  left: 4px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--surface);
  box-shadow: var(--shadow);
  transition: transform .2s;
}
.switch input:checked + .slider::before { transform: translateX(60px); }
</style>
