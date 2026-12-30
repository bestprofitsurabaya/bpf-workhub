<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../../api'
import StatCard from '../../components/StatCard.vue'
import Modal from '../../components/Modal.vue'
import PageHeader from '../../components/PageHeader.vue'
import LoadingState from '../../components/LoadingState.vue'

const tab = ref('driver') // 'driver' | 'ob'
const loading = ref(true)
const err = ref('')
const notice = ref({ text: '', type: 'error' })
function setNotice(text, type = 'error') { notice.value = { text: String(text || ''), type } }
const stats = ref(null)

// Filter Driver
const dFrom = ref('')
const dTo = ref('')
const dSearch = ref('')
const dSource = ref('')  // '' | 'sheet' | 'form'
const dList = ref([])

// Pagination klien (v2.39.1): API kini mengirim hingga 20000 baris — tabel
// dirender per halaman supaya DOM tetap ringan. Reset ke halaman 1 tiap load.
const PAGE_SIZE = 100
const dPage = ref(1)
const dTotalPages = computed(() => Math.max(1, Math.ceil(dList.value.length / PAGE_SIZE)))
const dPageRows = computed(() =>
  dList.value.slice((dPage.value - 1) * PAGE_SIZE, dPage.value * PAGE_SIZE))
function dGo(p) { dPage.value = Math.min(Math.max(1, p), dTotalPages.value) }

// Filter OB/Security
const oFrom = ref('')
const oTo = ref('')
const oSearch = ref('')
const oPosisi = ref('')
const oSource = ref('')  // '' | 'sheet' | 'form' | 'migrasi'
const oList = ref([])

// Pagination klien tab OB/Security — pola sama dgn tab Driver.
const oPage = ref(1)
const oTotalPages = computed(() => Math.max(1, Math.ceil(oList.value.length / PAGE_SIZE)))
const oPageRows = computed(() =>
  oList.value.slice((oPage.value - 1) * PAGE_SIZE, oPage.value * PAGE_SIZE))
function oGo(p) { oPage.value = Math.min(Math.max(1, p), oTotalPages.value) }

// Jendela nomor halaman (maks 5 tombol angka) supaya pager ringkas.
function pageWindow(page, total) {
  const out = []
  for (let i = Math.max(1, page - 2); i <= Math.min(total, page + 2); i++) out.push(i)
  return out
}
const dPagesShown = computed(() => pageWindow(dPage.value, dTotalPages.value))
const oPagesShown = computed(() => pageWindow(oPage.value, oTotalPages.value))

// Viewer foto bukti overtime (mulai & selesai)
const fotoRow = ref(null) // baris yang sedang dilihat fotonya

function fotoUrl(v) {
  const s = String(v || '').trim()
  if (!s) return ''
  return /^https?:\/\//.test(s) ? s : '/' + s.replace(/^\//, '')
}

function openFoto(r) { fotoRow.value = r }

const refreshing = ref(false)
const refreshMsg = ref('')
const showConfig = ref(false)
const cfgUrl = ref('')
const cfgObUrl = ref('')
const cfgSaving = ref(false)

// v2.40.0 — batas waktu submit overtime (jam setelah jam selesai OT)
const deadlineHours = ref(24)
const deadlineHoursDraft = ref(24)
const deadlineSaving = ref(false)

// Penanda visual baris yang disubmit melewati batas waktu (kolom kiri merah)
function lateRowStyle(r) {
  return r.submit_late ? { borderLeft: '4px solid #ef4444', background: 'rgba(239,68,68,0.06)' } : {}
}

// Edit & hapus data overtime
const editModul = ref('driver')
const editing = ref(null)   // row asli
const editForm = ref({})    // salinan utk diedit
const savingEdit = ref(false)
const confirmDel = ref(null) // { modul, id, nama } utk konfirmasi hapus

// Nama autocomplete untuk filter & detail report
const allNames = ref([])

const formLink = window.location.origin + '/app/overtime-form'

// ============================================================
// v2.43.0 — Foto bukti duplikat (mulai = selesai): panel tindak lanjut
// Insiden Sep 2026: kedua slot foto berisi foto sama (tertimpa sejak
// unggah). Panel ini mendaftar baris terdampak per user + memudahkan
// penggantian foto setelah user mengirim foto aslinya.
// ============================================================
const fiPanel = ref(false)
const fiUsers = ref([])
const fiTotal = ref(0)
const fiLoaded = ref(false)
const fiLoading = ref(false)
const fiErr = ref('')
const fiDetail = ref(null)   // user terpilih { nama, posisi, records[] }
const fiReplace = ref(null)  // { row, slot }
const fiFile = ref(null)
const fiSaving = ref(false)
const fiCopied = ref(false)

function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(r.result)
    r.onerror = reject
    r.readAsDataURL(file)
  })
}

// Pesan siap kirim (WhatsApp/SMS) untuk user terdampak
function fiNoticeWA(u) {
  return `Halo ${u.nama}, kami dari GA HR. Dari pemeriksaan data overtime, ada ${u.total} pengajuan OT ${u.posisi} Anda yang foto bukti MULAI dan SELESAI-nya tercatat sama (kemungkinan foto yang sama terunggah di kedua slot saat pengisian form). Kami mohon kesediaan Anda mengunggah ulang FOTO MULAI OT yang asli (foto saat mulai bekerja) untuk pengajuan yang tertera — foto bisa dikirim via WhatsApp ke nomor ini atau langsung dibawa ke kantor GA HR. Terima kasih atas kerja samanya. — GA HR PT Bestprofit Futures`
}

function fiPeriode(u) {
  const t = (u.records || []).map(r => r.tanggal).filter(Boolean).sort()
  return t.length ? `${t[0]} s/d ${t[t.length - 1]}` : '—'
}

async function loadFotoIssues(force = false) {
  if (fiLoaded.value && !force) return
  fiLoading.value = true
  fiErr.value = ''
  try {
    const d = await api('/api/overtime/foto-issues')
    fiUsers.value = d.users || []
    fiTotal.value = d.total_issue || 0
    fiLoaded.value = true
  } catch (e) {
    fiErr.value = e.message || 'Gagal memuat daftar'
  } finally { fiLoading.value = false }
}

function fiOpenDetail(u) { fiDetail.value = u }

function fiReplaceOpen(r, slot) {
  fiReplace.value = { row: r, slot }
  fiFile.value = null
}

function fiReplaceFile(e) { fiFile.value = e.target.files?.[0] || null }

async function fiReplaceSave() {
  const rep = fiReplace.value
  if (!rep || !fiFile.value) return
  fiSaving.value = true
  try {
    const foto = await fileToDataUrl(fiFile.value)
    await api(`/api/overtime/${rep.row.modul || 'ob'}/${rep.row.id}/replace-foto`, {
      method: 'POST', body: { slot: rep.slot, foto },
    })
    fiReplace.value = null
    fotoRow.value = null
    await Promise.all([loadOb(), loadFotoIssues(true)])
    // Segarkan detail user yang sedang terbuka
    if (fiDetail.value) {
      const u = fiUsers.value.find(x => x.nama === fiDetail.value.nama)
      fiDetail.value = u || null
    }
  } catch (e) { setNotice(e.message) } finally { fiSaving.value = false }
}

async function fiCopyNotice() {
  try {
    await navigator.clipboard.writeText(fiNoticeWA(fiDetail.value))
    fiCopied.value = true
    setTimeout(() => { fiCopied.value = false }, 2000)
  } catch { setNotice('Gagal menyalin — salin manual dari kotak teks.') }
}

async function loadStats() {
  try { stats.value = await api('/api/overtime/stats') } catch { stats.value = null }
}

// Urutkan klien: tanggal terbaru di posisi teratas (pengaman — API juga sudah
// ORDER BY tanggal DESC, id DESC). Tanggal format ISO 'YYYY-MM-DD'.
function sortNewestFirst(list) {
  return [...(list || [])].sort((a, b) => {
    const ta = String(a.tanggal || ''), tb = String(b.tanggal || '')
    if (ta !== tb) return ta < tb ? 1 : -1
    return (Number(b.id) || 0) - (Number(a.id) || 0)
  })
}

async function loadDriver() {
  loading.value = true
  try {
    const d = await api('/api/overtime/driver', { params: { date_from: dFrom.value, date_to: dTo.value, search: dSearch.value, source: dSource.value } })
    dList.value = sortNewestFirst(d.data || [])
    dPage.value = 1
  } catch (e) { err.value = e.message } finally { loading.value = false }
}

async function loadOb() {
  loading.value = true
  try {
    const d = await api('/api/overtime/ob-security', { params: { date_from: oFrom.value, date_to: oTo.value, search: oSearch.value, posisi: oPosisi.value, source: oSource.value } })
    oList.value = sortNewestFirst(d.data || [])
    oPage.value = 1
  } catch (e) { err.value = e.message } finally { loading.value = false }
}

function loadTab() {
  err.value = ''
  if (tab.value === 'driver') loadDriver()
  else loadOb()
}

async function doRefresh() {
  refreshing.value = true
  refreshMsg.value = ''
  try {
    const endpoint = tab.value === 'ob' ? '/api/overtime/ob/refresh' : '/api/overtime/driver/refresh'
    // full:true — sinkronisasi penuh (bukan incremental) supaya perubahan
    // penghapusan di sheet lama ikut tertarik; data sumber ±9rb baris, aman.
    const d = await api(endpoint, { method: 'POST', body: { full: true } })
    refreshMsg.value = d.summary
    await Promise.all([loadTab(), loadStats()])
  } catch (e) {
    refreshMsg.value = ''
    err.value = e.message
  } finally {
    refreshing.value = false
  }
}

async function openConfig() {
  showConfig.value = true
  cfgSaving.value = false
  try {
    const d = await api('/api/overtime/config')
    cfgUrl.value = d.sheet_url || ''
    cfgObUrl.value = d.ob_sheet_url || ''
    deadlineHours.value = d.submit_deadline_hours || 24
    deadlineHoursDraft.value = deadlineHours.value
  } catch { cfgUrl.value = ''; cfgObUrl.value = '' }
}

async function saveConfigDriver() {
  cfgSaving.value = true
  try {
    await api('/api/overtime/config', { method: 'PATCH', body: { sheet_url: cfgUrl.value, modul: 'driver' } })
    showConfig.value = false
  } catch (e) { setNotice(e.message) } finally { cfgSaving.value = false }
}

async function saveConfigOb() {
  cfgSaving.value = true
  try {
    await api('/api/overtime/config', { method: 'PATCH', body: { sheet_url: cfgObUrl.value, modul: 'ob' } })
    showConfig.value = false
  } catch (e) { setNotice(e.message) } finally { cfgSaving.value = false }
}

// v2.40.0 — simpan batas waktu submit overtime
async function saveConfigDeadline() {
  const h = parseInt(deadlineHoursDraft.value, 10)
  if (!Number.isFinite(h) || h < 1 || h > 168) {
    setNotice('Batas waktu harus angka 1–168 jam')
    return
  }
  deadlineSaving.value = true
  try {
    const r = await api('/api/overtime/config', { method: 'PATCH', body: { submit_deadline_hours: h } })
    deadlineHours.value = h
    setNotice(r.msg || 'Batas waktu disimpan', 'success')
  } catch (e) { setNotice(e.message) } finally { deadlineSaving.value = false }
}

// v2.40.0 — jumlah baris terlambat-submit (per tab)
const dLateCount = computed(() => dList.value.filter(r => r.submit_late).length)
const oLateCount = computed(() => oList.value.filter(r => r.submit_late).length)

function downloadBlob(blob, fname) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fname
  a.click()
  URL.revokeObjectURL(url)
}

async function downloadDriverPdf() {
  try {
    const blob = await api('/api/overtime/report', {
      raw: true,
      params: { modul: 'driver', date_from: dFrom.value, date_to: dTo.value, nama: dSearch.value, source: dSource.value },
    })
    const suffix = dSource.value ? `_${dSource.value}` : ''
    downloadBlob(blob, `Laporan_Overtime_Driver${suffix}_${new Date().toISOString().slice(0, 10)}.pdf`)
  } catch (e) { err.value = '❌ Gagal unduh PDF: ' + e.message }
}

async function downloadObPdf() {
  try {
    const blob = await api('/api/overtime/report', {
      raw: true,
      params: { modul: 'ob', date_from: oFrom.value, date_to: oTo.value, posisi: oPosisi.value, nama: oSearch.value, source: oSource.value },
    })
    const suffix = oSource.value ? `_${oSource.value}` : ''
    downloadBlob(blob, `Laporan_Overtime_OB_Security${suffix}_${new Date().toISOString().slice(0, 10)}.pdf`)
  } catch (e) { err.value = '❌ Gagal unduh PDF: ' + e.message }
}

// === Detail Report per Driver/OB (File 2 format) ===
const detailModul = ref('driver')
const detailDriver = ref('')
const detailFrom = ref('')
const detailTo = ref('')
const showDetailModal = ref(false)

function openDetailModal(modul) {
  detailModul.value = modul || tab.value || 'driver'
  detailDriver.value = ''
  showDetailModal.value = true
}

async function downloadDetailPdf(nama) {
  const driverName = nama || detailDriver.value
  if (!driverName) { err.value = detailModul.value === 'ob' ? '⚠️ Pilih nama OB/Security' : '⚠️ Pilih nama driver'; return }
  try {
    const blob = await api('/api/overtime/detail-report', {
      raw: true,
      params: { nama: driverName, date_from: detailFrom.value, date_to: detailTo.value, format: 'pdf', modul: detailModul.value },
    })
    const suffix = detailModul.value === 'ob' ? '_OB' : ''
    downloadBlob(blob, `Overtime${suffix}_${driverName.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.pdf`)
  } catch (e) { err.value = '❌ Gagal unduh PDF: ' + e.message }
}

async function downloadDetailExcel(nama) {
  const driverName = nama || detailDriver.value
  if (!driverName) { err.value = detailModul.value === 'ob' ? '⚠️ Pilih nama OB/Security' : '⚠️ Pilih nama driver'; return }
  try {
    const blob = await api('/api/overtime/detail-report', {
      raw: true,
      params: { nama: driverName, date_from: detailFrom.value, date_to: detailTo.value, format: 'xlsx', modul: detailModul.value },
    })
    const suffix = detailModul.value === 'ob' ? '_OB' : ''
    downloadBlob(blob, `Overtime${suffix}_${driverName.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.xlsx`)
  } catch (e) { err.value = '❌ Gagal unduh Excel: ' + e.message }
}

function fmtWaktu(r) {
  const a = r.waktu_mulai || '—'
  const b = r.waktu_selesai || ''
  return b ? `${a} – ${b}` : a
}

// v2.40.0 — badge penanda submit melebihi batas waktu

function cetakForm(r, modul) {
  const id = r.id || r.display_id
  const m = modul || 'driver'
  window.open(`/api/overtime/form-pdf?id=${id}&modul=${m}`, '_blank')
}

async function loadNames() {
  try {
    const d = await api('/api/overtime/names')
    allNames.value = d.names || []
  } catch { allNames.value = [] }
}

function openEdit(r, modul) {
  editModul.value = modul
  editing.value = r
  editForm.value = {
    nama: r.nama || '',
    posisi: r.posisi || '',
    no_kendaraan: r.no_kendaraan || '',
    tanggal: r.tanggal || '',
    waktu_mulai: r.waktu_mulai || '',
    waktu_selesai: r.waktu_selesai || '',
    keterangan: r.keterangan || '',
    broker: r.broker || '',
    manager: r.manager || '',
    email: r.email || '',
  }
}

async function saveEdit() {
  if (!editing.value) return
  savingEdit.value = true
  try {
    const body = {}
    for (const k of ['nama', 'posisi', 'no_kendaraan', 'tanggal', 'waktu_mulai', 'waktu_selesai', 'keterangan', 'broker', 'manager', 'email']) {
      if (k in editForm.value) body[k] = editForm.value[k]
    }
    await api(`/api/overtime/${editModul.value}/${editing.value.id}`, { method: 'PATCH', body })
    editing.value = null
    await loadTab()
  } catch (e) { setNotice(e.message) } finally { savingEdit.value = false }
}

function askDelete(r, modul) {
  confirmDel.value = { modul, id: r.id, nama: r.nama || '', display: r.display_id || `#${r.id}` }
}

async function doDelete() {
  if (!confirmDel.value) return
  const { modul, id } = confirmDel.value
  try {
    await api(`/api/overtime/${modul}/${id}`, { method: 'DELETE' })
    confirmDel.value = null
    await Promise.all([loadTab(), loadStats()])
  } catch (e) { setNotice(e.message) }
}

onMounted(() => {
  loadStats()
  loadTab()
  loadNames()
  loadFotoIssues()  // v2.43.0
})

watch(tab, loadTab)
</script>

<template>
  <div class="page">
    <PageHeader icon="⏰" title="Data Overtime" subtitle="Overtime Driver (sinkronisasi Google Sheet) & OB/Security (form publik) — khusus GA HR">
      <a class="btn btn-primary" :href="formLink" target="_blank" rel="noopener">🔗 Form Publik OB/Security</a>
    </PageHeader>

    <div v-if="refreshMsg" class="alert alert-success">✅ Refresh selesai: {{ refreshMsg }}</div>
    <div v-if="err" class="alert alert-error" role="alert">{{ err }}</div>
    <div v-if="notice.text" class="alert" :class="notice.type === 'success' ? 'alert-success' : 'alert-error'" role="status">
      {{ notice.text }}
      <button class="btn btn-sm" type="button" style="margin-left:8px;" @click="notice.text = ''">Tutup</button>
    </div>

    <!-- v2.43.0 — strip ringkasan foto duplikat -->
    <div v-if="fiTotal > 0" class="alert" style="border:1px solid #f59e0b;background:rgba(245,158,11,0.08);display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
      <span>⚠️ <b>{{ fiTotal }} pengajuan overtime</b> terdeteksi foto MULAI = foto SELESAI ({{ fiUsers.length }} orang).</span>
      <button class="btn btn-xs" @click="fiPanel = true; loadFotoIssues(true)">🔎 Lihat daftar per user</button>
    </div>

    <div class="stat-grid" style="margin-bottom:16px;">
      <StatCard icon="🚗" label="Overtime Driver" :value="stats?.driver?.total ?? '—'" color="#2563eb" :sub="'Refresh terakhir: ' + (stats?.driver?.last_refresh || 'belum')" />
      <StatCard icon="🧑‍🔧" label="Overtime OB/Security" :value="stats?.ob_security?.total ?? '—'" color="#7e22ce" :sub="(stats?.ob_security?.by_position?.OB ?? 0) + ' OB · ' + (stats?.ob_security?.by_position?.Security ?? 0) + ' Security'" />
    </div>

    <div class="card card-pad">
      <div class="tabs">
        <button class="tab" :class="{ on: tab === 'driver' }" @click="tab = 'driver'">🚗 Driver</button>
        <button class="tab" :class="{ on: tab === 'ob' }" @click="tab = 'ob'">🧑‍🔧 OB &amp; Security</button>
      </div>

      <!-- ===== TAB DRIVER ===== -->
      <template v-if="tab === 'driver'">
        <div class="filters">
          <input class="input" type="date" v-model="dFrom" @change="loadDriver" />
          <span class="muted">s/d</span>
          <input class="input" type="date" v-model="dTo" @change="loadDriver" />
          <input class="input grow" v-model="dSearch" placeholder="🔍 Cari nama / kendaraan / broker / keterangan…" @keyup.enter="loadDriver" />
          <select class="select" v-model="dSource" @change="loadDriver" style="max-width:140px;">
            <option value="">Semua Sumber</option>
            <option value="sheet">📥 Google Sheet</option>
            <option value="form">📝 Aplikasi</option>
          </select>
          <button class="btn" @click="loadDriver">🔍 Cari</button>
          <button class="btn" :disabled="refreshing" @click="doRefresh">{{ refreshing ? '⏳ Menyinkronkan…' : '🔄 Refresh dari Google Sheet' }}</button>
          <button class="btn" @click="openConfig">⚙️ Sumber Data</button>
          <button class="btn" @click="downloadDriverPdf">📄 PDF</button>
          <button class="btn" @click="openDetailModal('driver')">📋 Detail/Excel</button>
        </div>

        <div v-if="loading"><LoadingState :rows="6" label="Memuat data overtime…" /></div>
        <div v-else>
          <div class="muted" style="font-size:12px;margin:8px 0;">{{ dList.length }} catatan ditampilkan</div>
          <div class="table-wrap">
            <table class="tbl tbl-stick">
      <caption class="sr-only">Daftar pengajuan overtime</caption>
              <thead><tr><th scope="col">Tanggal</th><th scope="col">Nama</th><th scope="col">No. Kendaraan</th><th scope="col">Waktu</th><th scope="col">Keterangan</th><th scope="col">Broker / Manager</th><th scope="col">Sumber</th><th scope="col"></th></tr></thead>
              <tbody>
                <tr v-for="r in dPageRows" :key="r.id" :data-id="r.id" :style="lateRowStyle(r)">
                  <td>
                    {{ r.tanggal || '—' }}
                    <span v-if="r.submit_late" class="badge" style="background:#ef4444;color:#fff;font-size:10px;margin-left:4px;"
                          :title="'Batas: ' + (r.submit_deadline || '?')">⏳ Lewat batas</span>
                  </td>
                  <td><b>{{ r.nama }}</b></td>
                  <td class="muted">{{ r.no_kendaraan || '—' }}</td>
                  <td>{{ fmtWaktu(r) }}</td>
                  <td class="muted">{{ r.keterangan || '—' }}</td>
                  <td class="muted">{{ (r.broker || r.manager) ? (r.broker || '—') + ' / ' + (r.manager || '—') : '—' }}</td>
                  <td><span class="badge badge-gray">{{ r.source === 'sheet' ? '📥 Sheet' : '📝 App' }}</span></td>
                  <td class="row-actions">
                    <button v-if="r.foto_mulai || r.foto_selesai" class="btn btn-xs" title="Lihat Foto Bukti" @click="openFoto(r)">📷</button>
                    <button class="btn btn-xs" title="Cetak Form Permohonan" @click="cetakForm(r, 'driver')">📄</button>
                    <button class="btn btn-xs" title="Edit" aria-label="Edit data" @click="openEdit(r, 'driver')">✏️</button>
                    <button class="btn btn-xs btn-danger" title="Hapus" aria-label="Hapus data" @click="askDelete(r, 'driver')">🗑️</button>
                  </td>
                </tr>
                <tr v-if="!dList.length"><td colspan="8" class="empty">Belum ada data — klik 🔄 Refresh untuk menarik data dari Google Sheet.</td></tr>
                <tr v-if="dLateCount"><td colspan="8" style="font-size:11px;color:#ef4444;padding:6px 8px;">⏳ {{ dLateCount }} pengajuan lewat batas submit ({{ deadlineHours }} jam setelah jam selesai OT)</td></tr>
              </tbody>
            </table>
          </div>
          <div v-if="dTotalPages > 1" class="row" style="justify-content:space-between;align-items:center;margin-top:8px;flex-wrap:wrap;gap:8px;">
            <span class="muted" style="font-size:12px;">Halaman {{ dPage }} dari {{ dTotalPages }} · {{ dList.length }} catatan · 100/halaman</span>
            <div class="row" style="gap:4px;align-items:center;">
              <button class="btn btn-xs" :disabled="dPage <= 1" @click="dGo(1)">«</button>
              <button class="btn btn-xs" :disabled="dPage <= 1" @click="dGo(dPage - 1)">‹ Prev</button>
              <button v-for="p in dPagesShown" :key="p" class="btn btn-xs" :class="{ 'btn-primary': p === dPage }" @click="dGo(p)">{{ p }}</button>
              <button class="btn btn-xs" :disabled="dPage >= dTotalPages" @click="dGo(dPage + 1)">Next ›</button>
              <button class="btn btn-xs" :disabled="dPage >= dTotalPages" @click="dGo(dTotalPages)">»</button>
            </div>
          </div>
        </div>
      </template>

      <!-- ===== TAB OB & SECURITY ===== -->
      <template v-else>
        <div class="filters">
          <select class="select" v-model="oPosisi" @change="loadOb">
            <option value="">Semua Posisi</option>
            <option value="OB">OB</option>
            <option value="Security">Security</option>
          </select>
          <select class="select" v-model="oSource" @change="loadOb" style="max-width:140px;">
            <option value="">Semua Sumber</option>
            <option value="sheet">📥 Google Sheet</option>
            <option value="form">📝 Aplikasi</option>
            <option value="migrasi">📦 Migrasi</option>
          </select>
          <input class="input" type="date" v-model="oFrom" @change="loadOb" />
          <span class="muted">s/d</span>
          <input class="input" type="date" v-model="oTo" @change="loadOb" />
          <input class="input grow" v-model="oSearch" placeholder="🔍 Cari nama / keterangan / nomor…" @keyup.enter="loadOb" list="ob-names" />
          <datalist id="ob-names">
            <option v-for="n in allNames" :key="n" :value="n" />
          </datalist>
          <button class="btn" @click="loadOb">🔍 Cari</button>
          <button class="btn" :disabled="refreshing" @click="doRefresh">{{ refreshing ? '⏳ Menyinkronkan…' : '🔄 Refresh' }}</button>
          <button class="btn" @click="openConfig">⚙️ Sumber Data</button>
          <button class="btn" @click="downloadObPdf">📄 PDF</button>
          <button class="btn" @click="openDetailModal('ob')">📋 Detail/Excel</button>
        </div>

        <div v-if="loading"><LoadingState :rows="6" label="Memuat data overtime…" /></div>
        <div v-else>
          <div class="muted" style="font-size:12px;margin:8px 0;">{{ oList.length }} catatan ditampilkan</div>
          <div class="table-wrap">
            <table class="tbl tbl-stick">
      <caption class="sr-only">Daftar pengajuan overtime</caption>
              <thead><tr><th scope="col">No.</th><th scope="col">Tanggal</th><th scope="col">Nama</th><th scope="col">Posisi</th><th scope="col">Waktu</th><th scope="col">Keterangan</th><th scope="col">Sumber</th><th scope="col"></th></tr></thead>
              <tbody>
                <tr v-for="r in oPageRows" :key="r.id" :style="lateRowStyle(r)">
                  <td class="muted">{{ r.display_id }}
                    <span v-if="r.foto_issue" class="badge" style="background:#f59e0b;color:#fff;font-size:10px;"
                          title="Foto mulai = foto selesai — buka 📷 lalu ganti foto">⚠️ Foto</span>
                  </td>
                  <td>
                    {{ r.tanggal || '—' }}
                    <span v-if="r.submit_late" class="badge" style="background:#ef4444;color:#fff;font-size:10px;margin-left:4px;"
                          :title="'Batas: ' + (r.submit_deadline || '?')">⏳ Lewat batas</span>
                  </td>
                  <td><b>{{ r.nama }}</b></td>
                  <td><span class="badge" :class="r.posisi === 'Security' ? 'badge-purple' : 'badge-cyan'">{{ r.posisi }}</span></td>
                  <td>{{ fmtWaktu(r) }}</td>
                  <td class="muted">{{ r.keterangan || '—' }}</td>
                  <td><span class="badge badge-gray">{{ r.source === 'migrasi' ? '📥 Migrasi' : '📝 Form' }}</span></td>
                  <td class="row-actions">
                    <button v-if="r.foto_mulai || r.foto_selesai" class="btn btn-xs" title="Lihat Foto Bukti" @click="openFoto(r)">📷</button>
                    <button class="btn btn-xs" title="Cetak Form Permohonan" @click="cetakForm(r, 'ob')">📄</button>
                    <button class="btn btn-xs" title="Edit" aria-label="Edit data" @click="openEdit(r, 'ob')">✏️</button>
                    <button class="btn btn-xs btn-danger" title="Hapus" aria-label="Hapus data" @click="askDelete(r, 'ob')">🗑️</button>
                  </td>
                </tr>
                <tr v-if="!oList.length"><td colspan="8" class="empty">Belum ada data overtime OB/Security.</td></tr>
                <tr v-if="oLateCount"><td colspan="8" style="font-size:11px;color:#ef4444;padding:6px 8px;">⏳ {{ oLateCount }} pengajuan lewat batas submit ({{ deadlineHours }} jam setelah jam selesai OT)</td></tr>
              </tbody>
            </table>
          </div>
          <div v-if="oTotalPages > 1" class="row" style="justify-content:space-between;align-items:center;margin-top:8px;flex-wrap:wrap;gap:8px;">
            <span class="muted" style="font-size:12px;">Halaman {{ oPage }} dari {{ oTotalPages }} · {{ oList.length }} catatan · 100/halaman</span>
            <div class="row" style="gap:4px;align-items:center;">
              <button class="btn btn-xs" :disabled="oPage <= 1" @click="oGo(1)">«</button>
              <button class="btn btn-xs" :disabled="oPage <= 1" @click="oGo(oPage - 1)">‹ Prev</button>
              <button v-for="p in oPagesShown" :key="p" class="btn btn-xs" :class="{ 'btn-primary': p === oPage }" @click="oGo(p)">{{ p }}</button>
              <button class="btn btn-xs" :disabled="oPage >= oTotalPages" @click="oGo(oPage + 1)">Next ›</button>
              <button class="btn btn-xs" :disabled="oPage >= oTotalPages" @click="oGo(oTotalPages)">»</button>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- Modal: Foto bukti overtime -->
    <Modal v-if="fotoRow" :title="'📷 Foto Overtime — ' + (fotoRow.nama || '')" @close="fotoRow = null">
      <div class="muted" style="font-size:12px;margin-bottom:10px;">
        {{ fotoRow.display_id ? 'No. ' + fotoRow.display_id + ' · ' : '' }}{{ fotoRow.tanggal || '' }} {{ fmtWaktu(fotoRow) }}
      </div>
      <template v-if="fotoUrl(fotoRow.foto_mulai) || fotoUrl(fotoRow.foto_selesai)">
        <div v-if="fotoUrl(fotoRow.foto_mulai)" class="field">
          <label>📸 Foto Mulai OT</label>
          <a :href="fotoUrl(fotoRow.foto_mulai)" target="_blank" rel="noopener">
            <img :src="fotoUrl(fotoRow.foto_mulai)" alt="Foto mulai overtime" loading="lazy"
                 style="width:100%;border-radius:8px;border:1px solid var(--border);" />
          </a>
        </div>
        <div v-if="fotoUrl(fotoRow.foto_selesai)" class="field">
          <label>📸 Foto Selesai OT</label>
          <a :href="fotoUrl(fotoRow.foto_selesai)" target="_blank" rel="noopener">
            <img :src="fotoUrl(fotoRow.foto_selesai)" alt="Foto selesai overtime" loading="lazy"
                 style="width:100%;border-radius:8px;border:1px solid var(--border);" />
          </a>
        </div>
      </template>
      <p v-else class="empty">Tidak ada foto tersimpan untuk catatan ini.</p>
      <!-- v2.43.0 — ganti foto langsung dari viewer -->
      <div class="row" style="gap:8px;margin-top:12px;flex-wrap:wrap;">
        <button v-if="fotoUrl(fotoRow.foto_mulai)" class="btn" @click="fiReplaceOpen(fotoRow, 'mulai')">🔄 Ganti Foto Mulai OT</button>
        <button v-if="fotoUrl(fotoRow.foto_selesai)" class="btn" @click="fiReplaceOpen(fotoRow, 'selesai')">🔄 Ganti Foto Selesai OT</button>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="fotoRow = null">Tutup</button>
      </div>
    </Modal>

    <Modal v-if="editing" :title="'✏️ Edit Overtime ' + (editModul === 'driver' ? 'Driver' : 'OB/Security')" @close="editing = null">
      <div class="field">
        <label>Nama</label>
        <input class="input" v-model="editForm.nama" placeholder="Nama karyawan" />
      </div>
      <div v-if="editModul === 'ob'" class="field">
        <label>Posisi</label>
        <select class="select" v-model="editForm.posisi">
          <option value="OB">OB</option>
          <option value="Security">Security</option>
        </select>
      </div>
      <div v-else class="field">
        <label>No. Kendaraan</label>
        <input class="input" v-model="editForm.no_kendaraan" placeholder="mis. W 6283 TV" />
      </div>
      <div class="field">
        <label>Tanggal</label>
        <input class="input" type="date" v-model="editForm.tanggal" />
      </div>
      <div class="row" style="gap:10px;">
        <div class="field grow">
          <label>Waktu Mulai</label>
          <input class="input" type="time" v-model="editForm.waktu_mulai" />
        </div>
        <div class="field grow">
          <label>Waktu Selesai</label>
          <input class="input" type="time" v-model="editForm.waktu_selesai" />
        </div>
      </div>
      <div class="field">
        <label>Keterangan</label>
        <input class="input" v-model="editForm.keterangan" placeholder="Keterangan…" />
      </div>
      <template v-if="editModul === 'driver'">
        <div class="row" style="gap:10px;">
          <div class="field grow">
            <label>Broker / Marketing</label>
            <input class="input" v-model="editForm.broker" />
          </div>
          <div class="field grow">
            <label>Manager / Team Leader</label>
            <input class="input" v-model="editForm.manager" />
          </div>
        </div>
      </template>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="editing = null">Batal</button>
        <button class="btn btn-primary" :disabled="savingEdit" @click="saveEdit">{{ savingEdit ? '⏳ Menyimpan…' : '💾 Simpan' }}</button>
      </div>
    </Modal>

    <Modal v-if="confirmDel" title="🗑️ Hapus Data Overtime" @close="confirmDel = null">
      <p style="font-size:13px;">Yakin ingin menghapus <b>{{ confirmDel.nama }}</b> ({{ confirmDel.display }})?<br />Tindakan ini tidak bisa dibatalkan.</p>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="confirmDel = null">Batal</button>
        <button class="btn btn-danger" @click="doDelete">🗑️ Hapus</button>
      </div>
    </Modal>

    <Modal v-if="showConfig" title="⚙️ Sumber Data Overtime" @close="showConfig = false">
      <p class="muted" style="font-size:12px;margin-bottom:10px;">
        URL yang dibaca server saat tombol <b>Refresh</b> ditekan. Mendukung:
      </p>
      <ul class="cfg-list">
        <li><b>CSV publik</b> — sheet di-share "Anyone with the link" → pakai URL <code>…/gviz/tq?tqx=out:csv</code></li>
        <li><b>Google Apps Script Web App</b> — sheet tetap private; cukup akun Google mana pun yang SUDAH punya akses ke sheet (termasuk view/read-only) membuat script standalone (<code>scripts/gas_bridge_overtime_driver_v3.gs</code>) dan mengembalikan <code>{"rows":[…]}</code> — tidak perlu akses pemilik</li>
      </ul>
      <!-- Driver -->
      <div class="cfg-section">
        <label style="font-weight:700;font-size:13px;">🚗 Driver</label>
        <div class="field" style="margin-top:4px;">
          <label style="font-size:11px;">URL sumber data Driver</label>
          <input class="input" v-model="cfgUrl" placeholder="https://…" />
        </div>
        <div class="row" style="justify-content:flex-end;margin-top:6px;">
          <button class="btn btn-primary" :disabled="cfgSaving" @click="saveConfigDriver">💾 Simpan Driver</button>
        </div>
      </div>
      <!-- OB/Security -->
      <div class="cfg-section" style="margin-top:16px;border-top:1px solid var(--border);padding-top:14px;">
        <label style="font-weight:700;font-size:13px;">🧑‍🔧 OB &amp; Security</label>
        <div class="field" style="margin-top:4px;">
          <label style="font-size:11px;">URL sumber data OB/Security</label>
          <input class="input" v-model="cfgObUrl" placeholder="https://…" />
        </div>
        <div class="row" style="justify-content:flex-end;margin-top:6px;">
          <button class="btn btn-primary" :disabled="cfgSaving" @click="saveConfigOb">💾 Simpan OB/Security</button>
        </div>
      </div>
      <!-- v2.40.0 — Batas waktu submit overtime -->
      <div class="cfg-section" style="margin-top:16px;border-top:1px solid var(--border);padding-top:14px;">
        <label style="font-weight:700;font-size:13px;">⏳ Batas Waktu Submit Overtime</label>
        <div class="field" style="margin-top:4px;">
          <label style="font-size:11px;">Maksimal jam setelah jam selesai overtime (1–168; default 24)</label>
          <input class="input" type="number" min="1" max="168" v-model="deadlineHoursDraft" style="max-width:120px;" />
        </div>
        <p class="muted" style="font-size:11px;margin:6px 0 0;">
          Contoh: jam selesai OT 23.00 + batas 24 jam → wajib submit sebelum besok 23.00.
          Pengajuan yang disubmit lewat batas ditandai 🔴 merah di daftar Driver &amp; OB/Security.
        </p>
        <div class="row" style="justify-content:flex-end;margin-top:6px;">
          <button class="btn btn-primary" :disabled="deadlineSaving" @click="saveConfigDeadline">💾 Simpan Batas Waktu</button>
        </div>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:16px;">
        <button class="btn" @click="showConfig = false">Tutup</button>
      </div>
    </Modal>

    <!-- Modal: Detail Report per Driver/OB -->
    <Modal v-if="showDetailModal" :title="detailModul === 'ob' ? '📋 Detail Report OB/Security' : '📋 Detail Report Driver'" @close="showDetailModal = false">
      <p style="font-size:13px;color:var(--text-2);margin-bottom:12px;">Generate report detail overtime per {{ detailModul === 'ob' ? 'OB/Security' : 'driver' }} (PDF atau Excel). Kolom Biaya kosong untuk diisi GA HR.</p>
      <div class="field">
        <label>{{ detailModul === 'ob' ? 'Nama OB/Security' : 'Nama Driver' }} *</label>
        <input class="input" v-model="detailDriver" :placeholder="detailModul === 'ob' ? 'Ketik nama OB/Security...' : 'Ketik nama untuk cari...'" list="all-driver-names" />
        <datalist id="all-driver-names">
          <option v-for="n in allNames" :key="n" :value="n" />
        </datalist>
      </div>
      <div class="row" style="gap:8px;">
        <div class="field grow"><label>Dari</label><input class="input" type="date" v-model="detailFrom" /></div>
        <div class="field grow"><label>Sampai</label><input class="input" type="date" v-model="detailTo" /></div>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="showDetailModal = false">Batal</button>
        <button class="btn" :disabled="!detailDriver" @click="downloadDetailPdf()">📄 PDF</button>
        <button class="btn btn-primary" :disabled="!detailDriver" @click="downloadDetailExcel()">📊 Excel</button>
      </div>
    </Modal>

    <!-- v2.43.0 — Panel tindak lanjut foto duplikat -->
    <Modal v-if="fiPanel" title="⚠️ Foto Overtime Duplikat (Mulai = Selesai)" @close="fiPanel = false">
      <p class="muted" style="font-size:12px;margin-bottom:10px;">
        Baris berikut tersimpan dengan foto bukti MULAI dan SELESAI yang sama — foto mulai asli tertimpa sejak unggah
        (insiden Sep 2026). Tindak lanjuti per user: minta foto mulai asli, lalu ganti lewat tombol 🔄.
      </p>
      <div v-if="fiLoading" class="empty skeleton">⏳ Memuat…</div>
      <div v-else-if="fiErr" class="alert alert-error">{{ fiErr }}</div>
      <div v-else-if="!fiUsers.length" class="empty">✅ Tidak ada baris dengan foto duplikat.</div>
      <div v-else class="table-wrap" style="max-height:380px;overflow:auto;">
        <table class="tbl">
      <caption class="sr-only">Daftar pengajuan overtime</caption>
          <thead><tr><th scope="col">User</th><th scope="col">Posisi</th><th scope="col">Jumlah OT</th><th scope="col">Periode</th><th scope="col"></th></tr></thead>
          <tbody>
            <tr v-for="u in fiUsers" :key="u.nama">
              <td><b>{{ u.nama }}</b></td>
              <td><span class="badge" :class="u.posisi === 'Security' ? 'badge-purple' : 'badge-cyan'">{{ u.posisi }}</span></td>
              <td><span class="badge" style="background:#f59e0b;color:#fff;">{{ u.total }}</span></td>
              <td class="muted">{{ fiPeriode(u) }}</td>
              <td class="row-actions">
                <button class="btn btn-xs" @click="fiOpenDetail(u)">📄 Detail</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;">
        <button class="btn" @click="fiPanel = false">Tutup</button>
      </div>
    </Modal>

    <!-- Modal: detail per user + pesan siap kirim -->
    <Modal v-if="fiDetail" :title="'⚠️ Foto Duplikat — ' + fiDetail.nama" @close="fiDetail = null">
      <p class="muted" style="font-size:12px;">
        {{ fiDetail.total }} pengajuan OT dengan foto mulai = selesai. Klik 🔄 untuk mengganti foto setelah user mengirim foto aslinya.
      </p>
      <div class="table-wrap" style="max-height:300px;overflow:auto;margin-top:8px;">
        <table class="tbl">
      <caption class="sr-only">Daftar pengajuan overtime</caption>
          <thead><tr><th scope="col">No.</th><th scope="col">Tanggal</th><th scope="col">Waktu</th><th scope="col"></th></tr></thead>
          <tbody>
            <tr v-for="r in fiDetail.records" :key="r.id">
              <td class="muted">{{ r.display_id }}</td>
              <td>{{ r.tanggal || '—' }}</td>
              <td>{{ fmtWaktu(r) }}</td>
              <td class="row-actions">
                <button class="btn btn-xs" @click="openFoto(r)">📷</button>
                <button v-if="r.foto_mulai" class="btn btn-xs" title="Ganti foto mulai OT" @click="fiReplaceOpen(r, 'mulai')">🔄 Mulai OT</button>
                <button v-if="r.foto_selesai" class="btn btn-xs" title="Ganti foto selesai OT" @click="fiReplaceOpen(r, 'selesai')">🔄 Selesai OT</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="field" style="margin-top:12px;">
        <label>📨 Pesan siap kirim untuk {{ fiDetail.nama }} (WhatsApp/SMS)</label>
        <textarea class="input" rows="5" readonly :value="fiNoticeWA(fiDetail)" style="font-size:12px;"></textarea>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:8px;gap:8px;">
        <button class="btn" @click="fiCopyNotice">{{ fiCopied ? '✅ Tersalin' : '📋 Salin Pesan' }}</button>
        <button class="btn" @click="fiDetail = null">Tutup</button>
      </div>
    </Modal>

    <!-- Modal: ganti foto bukti -->
    <Modal v-if="fiReplace" :title="'🔄 Ganti Foto ' + (fiReplace.slot === 'mulai' ? 'Mulai OT' : 'Selesai OT') + ' — ' + (fiReplace.row.display_id || fiReplace.row.nama || '')" @close="fiReplace = null">
      <p class="muted" style="font-size:12px;">
        Pilih file foto pengganti (JPG/PNG, maks 5MB). Foto lama pada record ini akan ditimpa.
        Pastikan foto berasal dari user yang bersangkutan.
      </p>
      <div class="field" style="margin-top:10px;">
        <input class="input" type="file" accept="image/*" @change="fiReplaceFile" />
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="fiReplace = null">Batal</button>
        <button class="btn btn-primary" :disabled="!fiFile || fiSaving" @click="fiReplaceSave">{{ fiSaving ? '⏳ Mengunggah…' : '💾 Ganti Foto' }}</button>
      </div>
    </Modal>
  </div>
</template>

<style scoped>
.tabs { display: flex; gap: 6px; margin-bottom: 14px; border-bottom: 1px solid var(--border); }
.tab {
  border: none; background: none; padding: 9px 16px; font-size: 13px; font-weight: 600;
  color: var(--text-2); border-bottom: 2px solid transparent; border-radius: 8px 8px 0 0;
}
.tab:hover { background: var(--surface-2); }
.tab.on { color: var(--primary); border-bottom-color: var(--primary); background: var(--primary-soft); }
.filters { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 12px; }
.filters .input, .filters .select { max-width: 180px; }
.cfg-list { margin: 6px 0 12px 18px; font-size: 12px; color: var(--text-2); display: grid; gap: 6px; }
.cfg-list code { background: var(--surface-2); padding: 1px 5px; border-radius: 5px; font-size: 11px; }
.row-actions { display: flex; gap: 4px; justify-content: flex-end; }
.btn-xs { padding: 3px 8px; font-size: 12px; }
</style>
