<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import Modal from './Modal.vue'
import ConfirmDialog from './ConfirmDialog.vue'
import ClaimVerifyCard from './ClaimVerifyCard.vue'
import DataTable from './DataTable.vue'
import FilterBar from './FilterBar.vue'
import RowMenu from './RowMenu.vue'
import SectionCard from './SectionCard.vue'
import StatusBadge from './StatusBadge.vue'
import EmptyState from './EmptyState.vue'
import Icon from './Icon.vue'
import { useStepupStore } from '../stores/stepup'
import { useAuthStore } from '../stores/auth'
import { formatDateTime } from '../utils/format.js'

// Panel operasional BBM + Data SPBU (Subsidi Tepat). Dipakai halaman
// Kasbon / BBM supaya semua pekerjaan BBM Finance ada dalam satu tempat.
//
// v2.104.0: `focus` datang dari KPI/antrean — memerintahkan panel membuka
// tab + jenis transaksi tertentu ("Klaim dibayar" vs "LPJ sah"), supaya
// angka di laporan benar-benar bisa diklik ke daftar baris sumber.
const props = defineProps({
  activeSection: { type: String, default: 'bbm' },
  focus: { type: Object, default: null },
})

const stepup = useStepupStore()
const auth = useAuthStore()
const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const fmtRp = (n) => 'Rp ' + (Number(n) || 0).toLocaleString('id-ID')
const fmtNum = (n) => (Number(n) || 0).toLocaleString('id-ID')

const TX_STATUS_LABEL = {
  pending: 'Menunggu GA', modified: 'Perlu review', verified_ga: 'Disetujui GA',
  os_finance: 'Dibayar · menunggu LPJ', archived: 'Selesai', rejected: 'Ditolak',
}
const TX_STATUS_TONE = {
  pending: 'neutral', modified: 'warning', verified_ga: 'info',
  os_finance: 'warning', archived: 'success', rejected: 'danger',
}
const txStatusLabel = (t) => (
  t.transaction_type === 'CASH_LPJ' && t.status === 'verified_ga'
    ? 'Kasbon · LPJ selesai'
    : TX_STATUS_LABEL[t.status] || t.status
)

const bbm = ref({ incoming: 0, ready: 0, confirm: 0, history: 0, incomingPages: 1, readyPages: 1, historyPages: 1, incomingList: [], readyList: [], confirmList: [], historyList: [] })
const bbmSearch = ref('')
const bbmPage = ref(1)
const bbmTab = ref('incoming')
// v2.104.0: filter jenis (CLAIM / CASH_LPJ) — KPI "Klaim dibayar"
// vs "LPJ sah" membuka daftar yang benar-benar terpisah.
const bbmType = ref('')
const BBM_TABS = ['incoming', 'ready', 'confirm', 'history']
const BBM_COLUMNS = [
  { key: 'display_id', label: 'Nomor / Tanggal' },
  { key: 'jenis', label: 'Jenis' },
  { key: 'driver', label: 'Driver / Nopol' },
  { key: 'bbm', label: 'BBM' },
  { key: 'nominal', label: 'Nominal' },
  { key: 'status', label: 'Status' },
  { key: 'aksi', label: 'Aksi', align: 'right' },
]
const bbmBusy = ref(false)
const bbmUpload = ref(null)
const bbmUploadFile = ref(null)
const bbmUploadBusy = ref(false)
let bbmRefreshTimer = null
const arrLen = (v) => (Array.isArray(v) ? v.length : 0)
async function loadBbm() {
  bbmBusy.value = true
  try {
    const params = { search: bbmSearch.value, limit: 50, page: bbmPage.value }
    if (bbmType.value) params.type = bbmType.value
    const [incoming, ready, history] = await Promise.all(
      ['incoming', 'ready', 'history'].map((tab) => api('/api/finance/bbm', { params: { ...params, tab } }))
    )
    const counts = await api('/api/queue', { params: { tab: 'driver_confirm' } }).catch(() => [])
    bbm.value = {
      incoming: incoming.total || 0, ready: ready.total || 0,
      confirm: arrLen(counts), history: history.total || 0,
      incomingPages: incoming.total_pages || 1, readyPages: ready.total_pages || 1, historyPages: history.total_pages || 1,
      incomingList: incoming.data || [], readyList: ready.data || [],
      confirmList: Array.isArray(counts) ? counts : [], historyList: history.data || [],
    }
  } catch {
    bbm.value = { incoming: 0, ready: 0, confirm: 0, history: 0, incomingPages: 1, readyPages: 1, historyPages: 1, incomingList: [], readyList: [], confirmList: [], historyList: [] }
  } finally { bbmBusy.value = false }
}

// ============================================================
// Unified BBM workspace: incoming → ready → paid/completed history.
// ============================================================
const bbmMsg = ref('')
const bbmMsgOk = ref(true)
function setBbmMsg(text, ok = true) {
  bbmMsg.value = text
  bbmMsgOk.value = ok
}

const visibleBbm = computed(() => ({
  incoming: bbm.value.incomingList,
  ready: bbm.value.readyList,
  confirm: bbm.value.confirmList,
  history: bbm.value.historyList,
}[bbmTab.value] || []))

async function switchBbmTab(tab) {
  bbmPage.value = 1
  bbmTab.value = tab
  await loadBbm()
}

const bbmPageCount = computed(() => ({
  incoming: bbm.value.incomingPages, ready: bbm.value.readyPages,
  history: bbm.value.historyPages, confirm: 1,
}[bbmTab.value] || 1))

async function changeBbmPage(page) {
  if (page < 1 || page > bbmPageCount.value) return
  bbmPage.value = page
  await loadBbm()
}

function openTxPdf(tx) {
  // Vue passes the click event to handlers without arguments; use the selected
  // transaction in the detail modal in that case.
  const target = tx && typeof tx === 'object' && 'id' in tx ? tx : detailFor.value
  if (target?.id) window.open('/admin/report/' + target.id, '_blank')
}

function openMyPertaminaEvidence(tx) {
  if (tx?.foto_mypertamina_admin) window.open('/uploads/' + encodeURIComponent(tx.foto_mypertamina_admin), '_blank', 'noopener')
}

function openSubsidyUpload(tx) {
  bbmUpload.value = tx
  bbmUploadFile.value = null
}

async function saveSubsidyEvidence() {
  const tx = bbmUpload.value
  if (!tx || !bbmUploadFile.value || bbmUploadBusy.value) return
  bbmUploadBusy.value = true
  bbmMsg.value = ''
  try {
    const form = new FormData()
    form.append('file', bbmUploadFile.value)
    const csrf = localStorage.getItem('bpf_csrf') || sessionStorage.getItem('bpf_csrf')
    const response = await fetch(`/api/finance/bbm/${tx.id}/subsidy-evidence`, {
      method: 'POST', body: form,
      headers: csrf ? { 'X-CSRF-Token': csrf } : {},
    })
    const result = await response.json().catch(() => null)
    if (!response.ok) throw new Error(result?.msg || result?.error || `HTTP ${response.status}`)
    setBbmMsg(result?.msg || 'Lampiran tersimpan')
    bbmUpload.value = null
    bbmUploadFile.value = null
    await loadBbm()
    openDetail(tx)
  } catch (e) {
    setBbmMsg(e.message || 'Gagal menyimpan lampiran', false)
  } finally { bbmUploadBusy.value = false }
}

// Modal instrumen Detail — ClaimVerifyCard + jodohkan (link) / putuskan (unlink)
const detailFor = ref(null)
const cardRef = ref(null)
const cardSubsidy = ref(null)
const linkBusy = ref(false)

// ============================================================
// wave-18A: Verifikasi Finance BERTINGKAT — langkah aktif mengikuti
// rantai status klaim: verified_ga → Pencairan, os_finance → Arsip (LPJ).
// ============================================================
const cardDetail = ref(null)   // payload detail (status terbaru) dari ClaimVerifyCard
const detailMsg = ref('')      // hasil aksi server — ditampilkan di bawah modal
const detailMsgOk = ref(true)
const stageBusy = ref(false)

function setDetailMsg(text, ok = true) {
  detailMsg.value = text
  detailMsgOk.value = ok
}

// Urutan pipeline: 1 Verifikasi GA → 2 Pencairan → 3 LPJ/Arsip (+4 selesai)
const stageOn = computed(() => ({
  pending: 1, modified: 1, verified_ga: 2, os_finance: 3, archived: 4,
}[cardDetail.value?.status] || 0))

const detailStatus = computed(() => cardDetail.value?.status || detailFor.value?.status || '')
const detailIsCashLpj = computed(() =>
  (cardDetail.value?.transaction_type || detailFor.value?.transaction_type) === 'CASH_LPJ')

const STAGE_META = {
  verified_ga: {
    label: 'Pencairan (Finance)',
    hint: 'Klaim sudah ACC GA — jodohkan Subsidi Tepat (riwayat SPBU resmi) dulu bila belum, lalu cairkan.',
  },
  os_finance: {
    label: 'Menunggu LPJ',
    hint: 'Dana sudah dicairkan. LPJ driver tampil di daftar LPJ halaman ini.',
  },
  archived: {
    label: 'Selesai',
    hint: 'Transaksi selesai; tetap tersedia di daftar Sudah diproses dan PDF dapat diunduh.',
  },
  pending: {
    label: 'Verifikasi GA',
    hint: 'Klaim masih menunggu verifikasi GA — belum masuk kewenangan Finance.',
  },
}

const activeStageMeta = computed(() => {
  if (detailIsCashLpj.value && detailStatus.value === 'verified_ga') {
    return {
      label: 'LPJ disetujui',
      hint: 'LPJ kasbon sudah disetujui GA dan kasbon ditandai selesai. Ini bukan pencairan klaim baru.',
    }
  }
  return STAGE_META[detailStatus.value] || null
})

// Tombol PDF per transaksi — hanya bila status bukan 'pending'
const showPdf = computed(() => !!detailStatus.value && detailStatus.value !== 'pending')

// v2.106.0: arsip kini bisa diselesaikan dari UI (sebelumnya endpoint
// /api/queue/archive ada tetapi tidak pernah dipanggil frontend — arsip
// hanya bisa muncul dari data lama). Finance/admin menutup klaim yang sudah
// dibayar (os_finance) menjadi arsip final.
const canArchive = computed(() => ['finance', 'admin'].includes(auth.role))
const archiveBusy = ref(false)

async function archiveTx() {
  const tx = detailFor.value
  if (!tx?.id || archiveBusy.value) return
  const ok = await ask(
    `Arsipkan klaim ${tx.display_id || tx.id}? Status menjadi Selesai dan tidak bisa diubah lagi.`,
    { title: 'Arsipkan klaim', confirmText: 'Ya, arsipkan' },
  )
  if (!ok) return
  archiveBusy.value = true
  detailMsg.value = ''
  try {
    const result = await api(`/api/queue/archive/${tx.id}`, { method: 'POST' })
    setDetailMsg(result?.msg || 'Transaksi diarsipkan')
    if (cardRef.value?.reload) await cardRef.value.reload()
    await loadBbm()
  } catch (e) {
    setDetailMsg(e.message || 'Gagal mengarsipkan transaksi.', false)
  } finally {
    archiveBusy.value = false
  }
}

function openDetail(tx) {
  detailFor.value = tx
  cardSubsidy.value = null
  cardDetail.value = null
  detailMsg.value = ''
}

function onCardLoaded(payload) {
  cardSubsidy.value = payload?.subsidy || null
  cardDetail.value = payload?.detail || null
}

async function reloadAfterSubsidy(message) {
  setBbmMsg(message)
  if (cardRef.value?.reload) await cardRef.value.reload()
  await loadBbm()
}

async function linkSubsidy(candidate) {
  if (!detailFor.value || !candidate || linkBusy.value) return
  const ok = await ask(
    `Tautkan bukti ini ke transaksi SPBU ${candidate.transaction_id} (${fmtNum(candidate.volume)} L, ${fmtRp(candidate.amount)})?`,
    { title: 'Verifikasi Subsidi Tepat', confirmText: 'Ya, jodohkan' },
  )
  if (!ok) return
  linkBusy.value = true
  try {
    const result = await api(`/api/subsidy/link/${detailFor.value.id}`, {
      method: 'POST', body: { subsidy_transaction_id: candidate.id },
    })
    await reloadAfterSubsidy(result?.msg || 'Transaksi Subsidi Tepat tertaut')
  } catch (e) {
    setBbmMsg(e.message || 'Gagal menautkan bukti Subsidi Tepat', false)
  } finally { linkBusy.value = false }
}

async function unlinkSubsidy() {
  if (!detailFor.value || linkBusy.value) return
  const ok = await ask('Lepas tautan data SPBU Subsidi Tepat dari transaksi ini?', {
    title: 'Verifikasi Subsidi Tepat', confirmText: 'Lepas tautan', danger: true,
  })
  if (!ok) return
  linkBusy.value = true
  try {
    await api(`/api/subsidy/unlink/${detailFor.value.id}`, { method: 'POST' })
    await reloadAfterSubsidy('Tautan Subsidi Tepat dilepas')
  } catch (e) {
    setBbmMsg(e.message || 'Gagal melepas tautan Subsidi Tepat', false)
  } finally { linkBusy.value = false }
}

// wave-18A: langkah 2 — Disbursement (payout) via ask() + step-up PIN backend
async function doPayout() {
  const d = detailFor.value
  if (!d || stageBusy.value) return
  const ok = await ask(
    `Cairkan klaim ${d.display_id || d.id} (${fmtRp(d.nominal)}) untuk ${d.driver_name}? `
    + 'Klaim ber-flag anomali wajib di-clear GA dulu (sistem menolak bila belum).',
    {
      title: 'Disbursement — Pencairan klaim',
      confirmText: 'Ya, cairkan',
      input: true,
      required: false,
      placeholder: 'PIN/Catatan disbursement (opsional)',
    },
  )
  if (ok === null || ok === false) return
  stageBusy.value = true; detailMsg.value = ''
  try {
    const r = await stepup.require(
      () => api(`/api/queue/payout/${d.id}`, { method: 'POST' }),
      `pencairan klaim ${d.display_id || d.id}`,
    )
    setDetailMsg(r.msg || r.message || 'Dana dicairkan — lanjut ke tahap LPJ driver')
    if (cardRef.value?.reload) await cardRef.value.reload()
    loadBbm()
  } catch (e) {
    // 409: klaim anomali belum di-clear GA (disampaikan backend) / sudah diproses
    setDetailMsg((e.status === 409 ? 'Pencairan ditahan — ' : '') + (e.message || 'Gagal mencairkan.'), false)
  } finally { stageBusy.value = false }
}

// ------------------------------------------------------------
// v2.69.0 — Login ulang agen Subsidi Tepat langsung dari dashboard:
// Finance minta OTP (email akun) → agen host login → ketik OTP di sini →
// verify token baru + pull/import/auto-match otomatis (state dari agen).
// ------------------------------------------------------------
const otp = ref({ state: 'idle', msg: '' })
const otpCode = ref('')
const otpBusy = ref(false)
let otpTimer = null

const OTP_LABELS = {
  idle: 'Idle', starting: 'Browser login berjalan…', waiting_otp: 'Menunggu OTP',
  verifying: 'Memverifikasi OTP…', syncing: 'Sinkron data…', done: 'Selesai — token baru', error: 'Gagal',
}
const otpLabel = computed(() => OTP_LABELS[otp.value?.state] || 'Idle')
const otpInputShown = computed(() => ['starting', 'waiting_otp'].includes(otp.value?.state))
const otpReady = computed(() => /^\d{6}$/.test(otpCode.value))
const otpTone = computed(() => {
  if (otp.value?.error) return 'alert-error'
  if (otp.value?.state === 'done') return 'alert-success'
  return otp.value?.state === 'error' ? 'alert-error' : ''
})
// v2.77 — jangan minta OTP lagi sementara agen memproses (starting/verifying/
// syncing) atau menunggu. Resend hanya via backend (cooldown 180s) bila state
// masih waiting_otp — backend menolak cepat & mengingatkan inbox/spam.
const otpInProgress = computed(() => ['starting', 'verifying', 'syncing'].includes(otp.value?.state))
const otpRequestDisabled = computed(() => otpBusy.value || otpInProgress.value)

function otpPollStop() { if (otpTimer) { clearInterval(otpTimer); otpTimer = null } }

async function loadOtpStatus() {
  try {
    const st = await api('/api/subsidy/otp/status') || { state: 'idle' }
    const prev = otp.value?.state
    otp.value = st
    if (['starting', 'waiting_otp', 'verifying', 'syncing'].includes(st.state) && !otpTimer) {
      otpTimer = setInterval(loadOtpStatus, 4000)
    }
    if (st.state === 'done' || st.state === 'error') {
      otpPollStop()
      if (st.state === 'done' && prev && prev !== 'idle') {
        await Promise.all([loadSubsidy(), loadBbm()])
      }
    }
  } catch { /* gate belum ada — biarkan */ }
}

async function otpRequest() {
  if (otpBusy.value || otpInProgress.value) return
  otpBusy.value = true
  try {
    const r = await api('/api/subsidy/otp/request', { method: 'POST' })
    if (r?.status === 'success') {
      otp.value = { state: 'starting', msg: r.msg }
      otpPollStop()
      otpTimer = setInterval(loadOtpStatus, 4000)
    } else {
      otp.value = { state: otp.value?.state || 'idle', msg: r?.msg || 'Gagal meminta login' }
    }
  } catch (e) {
    otp.value = { state: otp.value?.state || 'idle', msg: e.message || 'Gagal meminta login', error: true }
  } finally { otpBusy.value = false }
}

async function otpSubmit() {
  if (otpBusy.value || !otpReady.value) return
  otpBusy.value = true
  try {
    const r = await api('/api/subsidy/otp/submit', { method: 'POST', body: { code: otpCode.value } })
    if (r?.status === 'success') {
      otpCode.value = ''
      otp.value = { state: 'verifying', msg: r.msg }
    } else {
      otp.value = { ...otp.value, msg: r?.msg || 'Kode OTP ditolak' }
    }
  } catch (e) {
    otp.value = { ...otp.value, msg: e.message || 'Kode OTP ditolak', error: true }
  } finally { otpBusy.value = false }
}

// ============================================================
// Data SPBU SubsidiTepat — agen menarik otomatis harian 06:15.
// Finance memantau kesegaran data, mencocokkan klaim (advisory), dan
// meminta OTP bila sesi agen kedaluwarsa.
// ============================================================
const subsidy = ref({ count: 0, last_pull: '', oldest: '', newest: '', coverage: {} })
const subsidyBusy = ref(false)
const subsidyMsg = ref('')
const subsidyMsgOk = ref(true)
function setSubsidyMsg(text, ok = true) {
  subsidyMsg.value = text
  subsidyMsgOk.value = ok
}

function parseDateTime(value) {
  if (!value) return null
  const d = new Date(String(value).replace(' ', 'T'))
  return Number.isNaN(d.getTime()) ? null : d
}

const subsidyStaleDays = computed(() => {
  const d = parseDateTime(subsidy.value?.last_pull)
  if (!d) return null
  return Math.max(0, Math.floor((Date.now() - d.getTime()) / 86_400_000))
})
const subsidyStale = computed(() => subsidyStaleDays.value !== null && subsidyStaleDays.value > 2)
const subsidyFreshness = computed(() => {
  if (!subsidy.value?.count) return 'Belum ada data'
  if (subsidyStaleDays.value === null) return 'Waktu tarik tidak diketahui'
  return subsidyStaleDays.value <= 2 ? 'Data segar' : `Basi ${subsidyStaleDays.value} hari`
})
const subsidyLastPullLabel = computed(() => (
  subsidy.value?.last_pull ? formatDateTime(subsidy.value.last_pull) : '—'
))

async function loadSubsidy() {
  try { subsidy.value = await api('/api/subsidy/status') }
  catch { subsidy.value = { count: 0, last_pull: '', oldest: '', newest: '', coverage: {} } }
}

async function autoMatch() {
  if (subsidyBusy.value) return
  subsidyBusy.value = true; subsidyMsg.value = ''
  try {
    const r = await api('/api/subsidy/auto-match', { method: 'POST' })
    setSubsidyMsg(r.msg || 'Pencocokan selesai')
    await Promise.all([loadSubsidy(), loadBbm()])
  } catch (e) {
    setSubsidyMsg(e.message || 'Gagal pencocokan otomatis', false)
  } finally { subsidyBusy.value = false }
}

const covLabel = { linked: 'Dijodohkan', match: 'Cocok', close: 'Hampir', mismatch: 'Selisih', no_record: 'Tanpa catatan', belum: 'Belum diproses' }
const covOrder = ['linked', 'match', 'close', 'mismatch', 'no_record', 'belum']
const covChips = computed(() =>
  covOrder.filter((k) => subsidy.value.coverage?.[k])
    .map((k) => ({ k, label: covLabel[k] || k, n: subsidy.value.coverage[k] })))

const otpCardRef = ref(null)
async function requestOtpFromBanner() {
  await otpRequest()
  await nextTick()
  otpCardRef.value?.scrollIntoView?.({ behavior: 'smooth', block: 'center' })
}

// ------------------------------------------------------------
// Berita Acara Rekonsiliasi — Subsidi Tepat (daftar BA + unduh PDF)
// ------------------------------------------------------------
const attestList = ref([])
const attestLoading = ref(false)
const ATTEST_COLUMNS = [
  { key: 'id', label: 'BA' },
  { key: 'period', label: 'Periode' },
  { key: 'record_count', label: 'Klaim' },
  { key: 'generated_by', label: 'Dibuat oleh' },
  { key: 'generated_at', label: 'Waktu' },
  { key: 'pdf', label: '', align: 'right' },
]

async function loadAttest() {
  attestLoading.value = true
  try { attestList.value = (await api('/api/subsidy/attest'))?.attestations || [] }
  catch { attestList.value = [] }
  finally { attestLoading.value = false }
}

function downloadAttest(a) {
  window.open(`/api/subsidy/attest/${a.id}/pdf`, '_blank')
}

watch(() => props.activeSection, (section) => {
  if (section === 'subsidy') {
    otpPollStop()
    loadSubsidy()
    loadAttest()
    loadOtpStatus()
  } else if (section === 'bbm') {
    otpPollStop()
    loadBbm()
  }
})

// v2.104.0: KPI/antrean membuka tab + jenis tertentu di panel ini.
watch(() => props.focus, async (f) => {
  if (!f) return
  let changed = false
  if (f.tab && BBM_TABS.includes(f.tab) && f.tab !== bbmTab.value) {
    bbmTab.value = f.tab
    changed = true
  }
  if (f.type && f.type !== bbmType.value) {
    bbmType.value = f.type
    changed = true
  }
  if (!changed) return
  bbmPage.value = 1
  await loadBbm()
}, { deep: true })

onBeforeUnmount(() => {
  otpPollStop()
  if (bbmRefreshTimer) clearInterval(bbmRefreshTimer)
})

onMounted(() => {
  if (props.activeSection === 'subsidy') {
    loadSubsidy()
    loadAttest()
    loadOtpStatus()
  } else {
    loadBbm()
  }
  bbmRefreshTimer = setInterval(() => {
    if (props.activeSection === 'bbm') loadBbm()
  }, 30_000)
})
</script>

<template>
  <div>
      <!-- BBM: all incoming, ready, and processed claims stay findable here -->
      <SectionCard v-if="props.activeSection === 'bbm'" data-testid="bbm-quick"
                   title="BBM &amp; Kasbon" icon="fuel"
                   description="Klaim masuk otomatis, transaksi tetap bisa dicari setelah dibayar, tanpa arsip terpisah.">
        <template #actions>
          <button class="btn" :disabled="bbmBusy" @click="loadBbm">
            <Icon name="refresh" :size="14" /> {{ bbmBusy ? 'Memuat…' : 'Segarkan' }}
          </button>
        </template>

        <div class="row" style="gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px;" data-testid="bbm-quick-figures">
          <button class="btn btn-sm" :class="bbmTab === 'incoming' ? 'btn-primary' : ''"
                  @click="switchBbmTab('incoming')">Masuk <b class="tnum">{{ bbm.incoming }}</b></button>
          <button class="btn btn-sm" :class="bbmTab === 'ready' ? 'btn-primary' : ''"
                  @click="switchBbmTab('ready')">Siap dicairkan <b class="tnum">{{ bbm.ready }}</b></button>
          <button class="btn btn-sm" :class="bbmTab === 'confirm' ? 'btn-primary' : ''"
                  @click="switchBbmTab('confirm')">Konfirmasi LPJ <b class="tnum">{{ bbm.confirm }}</b></button>
          <button class="btn btn-sm" :class="bbmTab === 'history' ? 'btn-primary' : ''"
                  @click="switchBbmTab('history')">Sudah diproses <b class="tnum">{{ bbm.history }}</b></button>
        </div>

        <FilterBar :result-count="bbm[bbmTab] || 0" unit="transaksi">
          <input v-model="bbmSearch" class="inp" type="search" aria-label="Cari transaksi BBM"
                 placeholder="Cari nomor, driver, atau nopol"
                 @keyup.enter="bbmPage = 1; loadBbm()" />
          <button class="btn btn-sm" @click="bbmPage = 1; loadBbm()">Cari</button>
          <template #meta>
            <StatusBadge v-if="bbmType" data-testid="bbm-type-filter" tone="info"
                         :label="bbmType === 'CASH_LPJ' ? 'LPJ Kasbon' : 'Klaim BBM'">
            </StatusBadge>
            <button v-if="bbmType" type="button" class="btn btn-sm" aria-label="Hapus filter jenis"
                    @click="bbmType = ''; bbmPage = 1; loadBbm()">Hapus filter</button>
          </template>
        </FilterBar>

        <p v-if="bbmMsg" class="alert" :class="bbmMsgOk ? 'alert-success' : 'alert-error'"
           role="status">{{ bbmMsg }}</p>

        <DataTable :columns="BBM_COLUMNS" :rows="visibleBbm" :loading="bbmBusy"
                   :page="bbmPage" :page-count="bbmPageCount" :total="bbm[bbmTab] || 0"
                   unit="transaksi" caption="Daftar transaksi BBM"
                   empty-text="Belum ada transaksi pada daftar ini."
                   @update:page="changeBbmPage">
          <template #cell-display_id="{ row }">
            <b>{{ row.display_id }}</b>
            <div class="muted" style="font-size:10px;">{{ formatDateTime(row.created_at) }}</div>
          </template>
          <template #cell-jenis="{ row }">
            {{ row.transaction_type === 'CASH_LPJ' ? 'Kasbon · LPJ' : 'Klaim BBM' }}
          </template>
          <template #cell-driver="{ row }">
            {{ row.driver_name }}
            <div class="muted" style="font-size:10px;">{{ row.nopol }}</div>
          </template>
          <template #cell-bbm="{ row }">
            {{ row.bbm_type }} · {{ fmtNum(row.liter) }} L
          </template>
          <template #cell-nominal="{ row }">{{ fmtRp(row.nominal) }}</template>
          <template #cell-status="{ row }">
            <StatusBadge v-if="row.ml_anomaly_flag" tone="warning" label="Anomali" />
            <StatusBadge :tone="TX_STATUS_TONE[row.status] || 'neutral'" :label="txStatusLabel(row)" />
            <div v-if="row.foto_mypertamina_admin" class="muted" style="font-size:10px;">
              Bukti MyPertamina tersimpan
            </div>
          </template>
          <template #cell-aksi="{ row }">
            <div class="row" style="gap:5px;flex-wrap:wrap;">
              <button v-if="bbmTab === 'ready'" class="btn btn-sm btn-primary" @click="openDetail(row)">
                Tinjau / cairkan
              </button>
              <button v-else-if="bbmTab === 'confirm'" class="btn btn-sm btn-primary" @click="openDetail(row)">
                Periksa LPJ
              </button>
              <button v-else class="btn btn-sm" @click="openDetail(row)">Detail</button>
              <RowMenu label="Aksi lain transaksi">
                <button class="row-menu-item" type="button" @click="openDetail(row)">
                  <Icon name="eye" :size="14" /> Detail
                </button>
                <button v-if="row.status !== 'pending' && row.status !== 'modified'"
                        class="row-menu-item" type="button" @click="openTxPdf(row)">
                  <Icon name="file" :size="14" /> PDF
                </button>
                <button v-if="row.foto_mypertamina_admin" class="row-menu-item" type="button"
                        @click="openMyPertaminaEvidence(row)">
                  <Icon name="eye" :size="14" /> Buka bukti
                </button>
                <button class="row-menu-item" type="button" @click="openSubsidyUpload(row)">
                  <Icon name="upload" :size="14" /> {{ row.foto_mypertamina_admin ? 'Ganti bukti' : 'Lampirkan bukti' }}
                </button>
              </RowMenu>
            </div>
          </template>
          <template #empty>
            <EmptyState :message="bbmBusy ? 'Memuat transaksi…' : 'Belum ada transaksi pada daftar ini.'"
                        hint="Klaim baru muncul sambil menunggu GA. Setelah dicairkan, transaksi tetap ada di tab Sudah diproses." />
            <button v-if="!bbmBusy && bbmTab !== 'history' && bbm.history" type="button"
                    class="btn btn-sm" style="margin-top:8px;" @click="switchBbmTab('history')">
              Buka Sudah diproses ({{ bbm.history }})
            </button>
          </template>
        </DataTable>

        <p class="muted" style="font-size:11px;margin:10px 0 0;">
          Klaim baru terlihat di sini (read-only) sambil menunggu GA. Setelah dicairkan,
          transaksi tetap ada di ‘Sudah diproses’; tidak perlu aksi arsip tambahan.
        </p>
      </SectionCard>

      <!-- Tab SubsidiTepat: kesiapan data SPBU, pencocokan advisory, OTP, dan Berita Acara. -->
      <section v-if="props.activeSection === 'subsidy'" class="workspace-section" aria-label="Data SPBU dan OTP SubsidiTepat">
        <div v-if="subsidyStale" class="alert alert-error subsidy-alert" data-testid="subsidy-stale-banner">
          <div class="row" style="align-items:center;gap:10px;">
            <div class="grow">
              <b>Data SPBU belum diperbarui {{ subsidyStaleDays }} hari.</b>
              <div style="font-size:12px;margin-top:2px;">
                Tarikan terakhir {{ subsidyLastPullLabel }}. Sesi agen kemungkinan kedaluwarsa —
                minta OTP untuk menarik data terbaru sebelum mencocokkan klaim.
              </div>
            </div>
            <button class="btn btn-sm btn-primary" :disabled="otpRequestDisabled" data-testid="subsidy-stale-otp"
                    @click="requestOtpFromBanner">Minta OTP Email</button>
          </div>
        </div>
        <div v-else-if="!subsidy.count" class="alert alert-info subsidy-alert" data-testid="subsidy-empty-banner">
          <b>Belum ada data SPBU terimpor.</b>
          <span style="font-size:12px;"> Jalankan login agen lewat OTP di bawah, lalu tarik data.</span>
        </div>

        <SectionCard data-testid="subsidy-data-card" title="Data SPBU — SubsidiTepat" icon="fuel"
                     description="Riwayat transaksi resmi MyPertamina untuk mencocokkan klaim BBM.">
          <template #actions>
            <StatusBadge v-if="subsidy.count" tone="info" :label="`${subsidy.count} transaksi`"
                         data-testid="subsidy-count" />
            <StatusBadge v-else tone="warning" label="Belum ada data" />
            <StatusBadge :tone="subsidyStale ? 'danger' : 'success'" :label="subsidyFreshness"
                         data-testid="subsidy-freshness" />
            <button class="btn btn-sm" :disabled="subsidyBusy" title="Muat ulang status data SPBU" @click="loadSubsidy">
              <Icon name="refresh" :size="14" />
            </button>
            <button class="btn btn-primary" :disabled="subsidyBusy" @click="autoMatch"
                    title="Bandingkan semua klaim BBM terbuka ke riwayat SPBU (advisory — putusan tetap saat verifikasi detail)">
              {{ subsidyBusy ? 'Mencocokkan…' : 'Cocokkan Klaim Otomatis' }}
            </button>
          </template>
          <div class="subsidy-meta">
            <span>Rentang data: <b>{{ subsidy.oldest || '—' }}</b> s/d <b>{{ subsidy.newest || '—' }}</b></span>
            <span>Tarik terakhir: <b>{{ subsidyLastPullLabel }}</b> <span class="muted">(otomatis harian 06:15)</span></span>
          </div>
          <div v-if="covChips.length" class="row" style="gap:6px;flex-wrap:wrap;margin-top:10px;" data-testid="subsidy-coverage">
            <StatusBadge v-for="c in covChips" :key="c.k" tone="neutral" :label="`${c.label}: ${c.n}`" />
          </div>
          <span v-if="subsidyMsg" class="alert" style="margin-top:10px;font-size:12px;display:inline-block;"
                :class="subsidyMsgOk ? 'alert-success' : 'alert-error'" role="status">{{ subsidyMsg }}</span>
          <div class="mini-tips" style="margin-top:10px;">
            Kandidat kecocokan terperinci (nopol, tanggal, liter) tampil di modal Detail klaim —
            tautkan di sana agar nomor transaksi resmi Pertamina ikut ke Berita Acara.
          </div>
        </SectionCard>

        <div ref="otpCardRef" class="card card-pad" data-testid="subsidy-otp-panel">
          <div data-testid="subsidy-otp">
          <div class="row subsidy-card-head">
            <div class="workspace-tab-icon" aria-hidden="true"><Icon name="key" :size="16" /></div>
            <div class="grow">
              <h3 style="margin:0;">Akses OTP SubsidiTepat</h3>
              <p class="muted" style="margin:3px 0 0;font-size:12px;">
                Login ulang hanya diperlukan bila sesi agen perlu diperbarui. Klaim dan kasbon tetap dikelola di tab BBM.
              </p>
            </div>
            <StatusBadge :tone="otp.state === 'done' ? 'success' : otp.state === 'error' ? 'danger' : 'neutral'"
                         :label="otpLabel" data-testid="otp-state" />
            <button class="btn btn-sm" data-testid="otp-request" :disabled="otpRequestDisabled"
                    :title="otpRequestDisabled
                      ? 'Browser login agen sedang diproses'
                      : (otp.value?.state === 'waiting_otp'
                        ? 'Cek inbox + spam email akun Subsidi Tepat — kode berlaku singkat'
                        : 'Browser login agen dijalankan — OTP dikirim ke email akun Subsidi Tepat')"
                    @click="otpRequest">Minta OTP Email</button>
          </div>
          <div v-if="otpInputShown" class="row" style="gap:6px;margin-top:10px;align-items:center;flex-wrap:wrap;"
               data-testid="otp-input">
            <input v-model="otpCode" class="inp" data-testid="otp-code" inputmode="numeric"
                   maxlength="6" placeholder="6 digit OTP dari email" style="width:190px;"
                   @keyup.enter="otpSubmit" />
            <button class="btn btn-sm btn-primary" data-testid="otp-submit"
                    :disabled="otpBusy || !otpReady" @click="otpSubmit">Kirim OTP</button>
            <span class="muted" style="font-size:11px;">Cek email akun Subsidi Tepat (cek juga folder spam) — kode berlaku singkat.</span>
          </div>
          <div v-if="otp.msg" class="alert" style="margin-top:8px;font-size:12px;display:inline-block;"
               :class="otpTone" data-testid="otp-msg">{{ otp.msg }}</div>
          </div>
        </div>

        <SectionCard data-testid="attest-card" title="Berita Acara Rekonsiliasi" icon="printer"
                     description="Klaim yang dijodohkan ke nomor transaksi resmi SPBU diikat per periode (root hash SHA-256).">
          <template #actions>
            <button class="btn btn-sm" @click="loadAttest" title="Muat ulang daftar BA">
              <Icon name="refresh" :size="14" />
            </button>
          </template>
          <DataTable :columns="ATTEST_COLUMNS" :rows="attestList" :loading="attestLoading"
                     unit="BA" caption="Daftar Berita Acara" empty-text="Belum ada BA diterbitkan.">
            <template #cell-id="{ row }"><b>#{{ row.id }}</b></template>
            <template #cell-period="{ row }">{{ row.period_start }} s/d {{ row.period_end }}</template>
            <template #cell-record_count="{ row }">{{ row.record_count }}</template>
            <template #cell-generated_by="{ row }">{{ row.generated_by }}</template>
            <template #cell-generated_at="{ row }">
              <span class="muted" style="font-size:11px;">{{ formatDateTime(row.generated_at) }}</span>
            </template>
            <template #cell-pdf="{ row }">
              <button class="btn btn-sm" :title="'Unduh PDF BA #' + row.id" @click="downloadAttest(row)">PDF</button>
            </template>
            <template #empty>
              <EmptyState message="Belum ada BA diterbitkan."
                          hint="Berita Acara per periode hanya diperlukan bila kantor pusat meminta dokumen konsolidasi." />
            </template>
          </DataTable>
        </SectionCard>
      </section>

    <!-- Modal instrumen Detail klaim — ClaimVerifyCard + penjodohan Subsidi Tepat -->
    <Modal v-if="props.activeSection === 'bbm' && detailFor" :title="'Detail klaim ' + (detailFor.display_id || detailFor.id)" @close="detailFor = null">
      <ClaimVerifyCard ref="cardRef" :tx-id="detailFor.id" can-link @loaded="onCardLoaded">
        <template #link="{ candidate }">
          <button class="btn btn-sm btn-primary" :disabled="linkBusy" :title="'Jodohkan ke SPBU ' + candidate.spbu_id"
                  @click="linkSubsidy(candidate)">Jodohkan</button>
        </template>
      </ClaimVerifyCard>

      <!-- wave-18A: verifikasi BERTINGKAT — chip sewarna pipeline, langkah aktif menyala -->
      <div v-if="stageOn" class="stage-chips" data-testid="bbm-stage-chips">
        <span class="stage-chip" :class="{ on: stageOn >= 1 }">1 Verifikasi GA</span>
        <span class="stage-chip" :class="{ on: stageOn >= 2 }">2 Pencairan</span>
        <span class="stage-chip" :class="{ on: stageOn >= 3 }">3 LPJ</span>
      </div>
      <p v-if="activeStageMeta" class="stage-active" data-testid="bbm-stage-active">
        Langkah aktif: <b>{{ activeStageMeta.label }}</b> — <span class="muted">{{ activeStageMeta.hint }}</span>
      </p>

      <!-- hasil aksi server langsung di bawah modal -->
      <div v-if="detailMsg" style="margin-top:10px;">
        <span class="alert" style="font-size:12px;" role="status"
              :class="detailMsgOk ? 'alert-success' : 'alert-error'">{{ detailMsg }}</span>
      </div>

      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;flex-wrap:wrap;">
        <button class="btn" @click="openSubsidyUpload({ ...detailFor, ...(cardDetail || {}) })">
          {{ cardDetail?.foto_mypertamina_admin ? 'Ganti lampiran MyPertamina' : 'Lampirkan bukti MyPertamina' }}
        </button>
        <button v-if="cardDetail?.foto_mypertamina_admin" class="btn" @click="openMyPertaminaEvidence(cardDetail)">
          Buka bukti MyPertamina
        </button>
        <!-- langkah aktif: aksi bertingkat berdasarkan detail.status -->
        <template v-if="detailStatus === 'verified_ga' && !detailIsCashLpj">
          <button class="btn btn-primary" :disabled="stageBusy" title="Cairkan dana klaim (Disbursement) — wajib step-up PIN"
                  @click="doPayout">Cairkan dana</button>
        </template>
        <template v-else-if="detailStatus === 'verified_ga' && detailIsCashLpj">
          <StatusBadge tone="success" label="LPJ kasbon disetujui · tidak ada pencairan tambahan" />
        </template>
        <template v-else-if="detailStatus === 'os_finance'">
          <StatusBadge tone="warning" label="Dana sudah cair · LPJ driver tampil di daftar LPJ halaman ini" />
          <button v-if="canArchive && !detailIsCashLpj" class="btn btn-success" :disabled="archiveBusy"
                  title="Tutup klaim yang sudah dibayar menjadi arsip final"
                  @click="archiveTx">{{ archiveBusy ? 'Mengarsipkan…' : 'Arsipkan klaim' }}</button>
        </template>
        <template v-else-if="detailStatus === 'archived'">
          <StatusBadge tone="success" label="Selesai — dokumen tetap tersimpan" data-testid="bbm-archived-chip" />
        </template>

        <!-- PDF per transaksi (tampil kecuali status pending) -->
        <button v-if="showPdf" class="btn" @click="openTxPdf" title="Unduh PDF laporan transaksi ini">PDF</button>

        <button v-if="cardSubsidy?.linked" class="btn btn-danger" :disabled="linkBusy" @click="unlinkSubsidy">Putuskan</button>
        <button class="btn" @click="detailFor = null">Tutup</button>
      </div>
    </Modal>

    <Modal v-if="props.activeSection === 'bbm' && bbmUpload" :title="'Lampiran MyPertamina · ' + (bbmUpload.display_id || bbmUpload.id)" @close="bbmUpload = null">
      <p class="muted">Unggah bukti verifikasi dari MyPertamina untuk transaksi BBM ini. Screenshot gambar ikut tercetak di PDF transaksi; berkas PDF sumber bisa dibuka dari tombol Buka bukti. Data transaksi SPBU resmi juga bisa dicocokkan dari Detail.</p>
      <p v-if="bbmUpload.foto_mypertamina_admin" class="alert alert-info" style="font-size:12px;">Bukti saat ini sudah tersimpan. Unggah file baru hanya jika ingin menggantinya.</p>
      <div class="field"><label>Screenshot atau PDF MyPertamina</label>
        <input type="file" accept="image/*,.pdf,application/pdf" @change="bbmUploadFile = $event.target.files?.[0] || null" />
      </div>
      <div class="row" style="justify-content:flex-end;gap:8px;">
        <button class="btn" @click="bbmUpload = null">Batal</button>
        <button class="btn btn-primary" :disabled="bbmUploadBusy || !bbmUploadFile" @click="saveSubsidyEvidence">{{ bbmUploadBusy ? 'Menyimpan…' : 'Simpan lampiran' }}</button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.row { display: flex; flex-wrap: wrap; }
.grow { flex: 1; min-width: 280px; }
.inp { padding: 6px 10px; border: 1px solid var(--border, #e2e8f0); border-radius: 8px; background: var(--card, #fff); color: var(--text, #0f172a); }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th, .table td { text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--border, #e2e8f0); }
.btn-sm { padding: 4px 10px; font-size: 12px; }
.mini-tips {
  margin-top: 10px; font-size: 12px; color: var(--text-2, #475569);
  border: 1px dashed var(--border, #e2e8f0); border-radius: var(--radius-sm, 8px);
  padding: 8px 10px; background: var(--surface-2, #f8fafc);
}
.subsidy-alert { margin-bottom: 14px; }
.subsidy-card { margin-bottom: 16px; }
.subsidy-card-head { gap: 8px; }
.subsidy-card-head .workspace-tab-icon { background: var(--primary-soft); }
.subsidy-meta { display: flex; gap: 18px; flex-wrap: wrap; margin-top: 10px; font-size: 12px; }
.spacer { flex: 1; }
.stage-chips { display: flex; gap: 7px; flex-wrap: wrap; margin-top: 14px; }
.stage-chip {
  font-size: 11px; font-weight: 600; padding: 4px 10px;
  border: 1px solid var(--border, #e2e8f0); border-radius: 999px;
  color: var(--text-3, #64748b); background: var(--surface-2, #f8fafc);
  opacity: .75;
}
.stage-chip.on {
  color: var(--surface, #fff);
  background: var(--primary, #2563eb);
  border-color: var(--primary, #2563eb);
  opacity: 1;
}
.stage-active { font-size: 12px; margin: 8px 0 0; }
</style>
