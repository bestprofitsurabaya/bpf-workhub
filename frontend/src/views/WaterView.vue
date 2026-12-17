<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import { useStepupStore } from '../stores/stepup'
import Modal from '../components/Modal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PageHeader from '../components/PageHeader.vue'
import TabsNav from '../components/TabsNav.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import RowMenu from '../components/RowMenu.vue'
import StatusBadge from '../components/StatusBadge.vue'
import EmptyState from '../components/EmptyState.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import Icon from '../components/Icon.vue'

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const stepup = useStepupStore()

const auth = useAuthStore()
const isOB = auth.role === 'ob'
const isFinance = ['finance', 'admin'].includes(auth.role)
const activeTab = ref('pengajuan')

const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgOk = ref(true)
const busy = ref(false)

function notify(text, ok = true) {
  msg.value = text
  msgOk.value = ok
}

// ---- Fitur edit/hapus transaksi (v2.37.0) — di-enable Admin per cabang ----
const editEnabled = ref(false)
const showEditModal = ref(false)
const editForm = ref({ id: null, display_id: '', purchase_date: '', remark: '', note: '', items: [] })

const canEditDelete = computed(() => isFinance && editEnabled.value)
const canEditRow = (p) => canEditDelete.value && ['pending', 'verified'].includes(p.status)

// ---- Master merk (dropdown) ----
const types = ref([])          // [{id, name, brands: [...]}]
const typeOptions = computed(() => types.value.map((t) => t.name))

// ---- Form pengajuan OB ----
const showForm = ref(false)
const form = ref({ purchase_date: new Date().toISOString().slice(0, 10), items: [] })
const fotoBefore = ref(null)
const fotoAfter = ref(null)
const fotoBeforeUrl = ref('')
const fotoAfterUrl = ref('')

// ---- Daftar pengajuan ----
const purchases = ref([])
const selected = ref(null)     // detail
const verifyModal = ref(null)  // { kind: 'verify'|'reject', id }
const verifyForm = ref({ remark: '', note: '', reason: '' })
const verifyErr = ref('')

// ---- Filter rentang tanggal (v2.37.4) — default: bulan berjalan ----
const _fmt = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const _now = new Date()
const fFrom = ref(_fmt(new Date(_now.getFullYear(), _now.getMonth(), 1)))
const fTo = ref(_fmt(new Date(_now.getFullYear(), _now.getMonth() + 1, 0)))
const fStatus = ref('all')
const fQ = ref('')

// ---- Bukti foto + preview (v2.37.2) ----
// Finance menilai bukti foto di dalam modal verifikasi, klik untuk memperbesar
// (lightbox). Backend /uploads/ kini 200 setelah fix NameError session.
const verifyDetail = ref(null)             // detail pengajuan yang diverifikasi
const previewUrl = ref('')                 // lightbox: URL foto yang diperbesar
const brokenImgs = reactive(new Set())     // nama file foto yang gagal dimuat
const imgSrc = (fname) => '/uploads/' + fname

// ---- Kelola merk (finance) ----
const brandModal = ref(false)
const brandForm = ref({ type_id: null, brand: '' })
const brandErr = ref('')

const STATUS_TONE = { pending: 'warning', verified: 'success', rejected: 'danger' }
const STATUS_LABEL = { pending: 'Menunggu Verifikasi', verified: 'Terverifikasi', rejected: 'Ditolak' }
const statusTone = (s) => STATUS_TONE[s] || 'neutral'
const statusLabel = (s) => STATUS_LABEL[s] || s || '—'

// Tanggal dari sheet/API bisa berupa ISO ("2026-11-02"), GMT
// ("Mon, 02 Nov 2026 00:00:00 GMT"), atau datetime penuh. Semua dinormalisasi
// agar tidak lagi tampil terpotong seperti "Mon, 02 No".
function parseDateValue(d) {
  if (!d) return null
  const s = String(d).trim()
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})/)
  if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]))
  const dt = new Date(s)
  return Number.isNaN(dt.getTime()) ? null : dt
}
const toIsoDate = (d) => {
  const dt = parseDateValue(d)
  if (!dt) return ''
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`
}
const fmtDate = (d) => {
  const dt = parseDateValue(d)
  return dt ? dt.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' }) : '-'
}
const fmtDateTime = (d) => {
  if (!d) return '-'
  const dt = new Date(String(d).replace(' ', 'T'))
  if (Number.isNaN(dt.getTime())) return String(d)
  return dt.toLocaleString('id-ID', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
const brandsOf = (typeName) => {
  const t = types.value.find((x) => x.name === typeName)
  return t ? t.brands : []
}
const itemTotal = (p) => (p.items || []).reduce((s, i) => s + Number(i.quantity || 0), 0)

const tabs = computed(() => [
  { key: 'pengajuan', label: 'Pengajuan', hint: 'Verifikasi & riwayat', icon: 'list',
    count: purchases.value.length, testid: 'water-tab-pengajuan' },
  { key: 'master', label: 'Master Merk', hint: 'Jenis & merk air minum', icon: 'archive',
    count: types.value.length, testid: 'water-tab-master' },
])

function newItem() {
  return { drink_type: 'Galon', brand: '', satuan: 'pcs', quantity: 1 }
}
function addItem() { form.value.items.push(newItem()) }
function removeItem(i) { form.value.items.splice(i, 1) }

function onPickFoto(e, which) {
  const f = e.target.files?.[0]
  if (!f) return
  if (which === 'before') { fotoBefore.value = f; fotoBeforeUrl.value = URL.createObjectURL(f) }
  else { fotoAfter.value = f; fotoAfterUrl.value = URL.createObjectURL(f) }
}

async function loadMaster() {
  try {
    const d = await api('/api/water/brands')
    types.value = Array.isArray(d?.types) ? d.types : []
  } catch { /* noop */ }
}

async function load() {
  loading.value = true; err.value = ''
  try {
    await loadMaster()
    if (isFinance) {
      // Status fitur edit/hapus (v2.37.0) — gagal = dianggap nonaktif (aman).
      api('/api/water/edit-enabled').then((d) => { editEnabled.value = !!d?.enabled }).catch(() => { editEnabled.value = false })
    }
    const list = await api('/api/water/purchases', {
      params: { from: fFrom.value, to: fTo.value, status: fStatus.value, q: fQ.value.trim() },
    })
    // v2.37.4: backend kirim { purchases, range, filters }; array = backend lama
    purchases.value = Array.isArray(list) ? list : (list?.purchases || [])
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

function resetFilter() {
  const n = new Date()
  fFrom.value = _fmt(new Date(n.getFullYear(), n.getMonth(), 1))
  fTo.value = _fmt(new Date(n.getFullYear(), n.getMonth() + 1, 0))
  fStatus.value = 'all'
  fQ.value = ''
  load()
}

// ---- Export rekap (v2.37.5) — PDF/Excel landscape resmi, TTD Kepala Cabang & Finance ----
const exporting = ref(false)
async function exportReport(format) {
  exporting.value = true
  try {
    const qs = new URLSearchParams({
      format, from: fFrom.value, to: fTo.value, status: fStatus.value, q: fQ.value.trim(),
    })
    const blob = await api(`/api/water/purchases/export?${qs}`, { raw: true })
    const ext = format === 'pdf' ? 'pdf' : 'xlsx'
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `Rekap_AirMinum_${fFrom.value}_sd_${fTo.value}.${ext}`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  } catch (e) { notify(e.message, false) }
  finally { exporting.value = false }
}

async function submitForm() {
  if (!form.value.purchase_date) { notify('Tanggal pengiriman wajib diisi', false); return }
  if (!form.value.items.length) { notify('Minimal satu item', false); return }
  for (const it of form.value.items) {
    if (!it.brand || !(Number(it.quantity) > 0)) { notify('Setiap item wajib: merk & kuantitas > 0', false); return }
  }
  if (!fotoBefore.value || !fotoAfter.value) { notify('Foto sebelum & sesudah diisi wajib diunggah', false); return }
  busy.value = true; msg.value = ''
  try {
    const fd = new FormData()
    fd.append('purchase_date', form.value.purchase_date)
    fd.append('items', JSON.stringify(form.value.items.map((i) => ({
      drink_type: i.drink_type, brand: i.brand, satuan: i.satuan, quantity: Number(i.quantity),
    }))))
    fd.append('foto_before', fotoBefore.value)
    fd.append('foto_after', fotoAfter.value)
    const csrf = localStorage.getItem('bpf_csrf') || sessionStorage.getItem('bpf_csrf') || ''
    const r = await fetch('/api/water/purchases', {
      method: 'POST',
      headers: { Accept: 'application/json', 'X-CSRF-Token': csrf },
      body: fd,
    })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(data.msg || data.error || `HTTP ${r.status}`)
    notify(data.msg || 'Pengajuan terkirim')
    showForm.value = false
    form.value = { purchase_date: new Date().toISOString().slice(0, 10), items: [] }
    form.value.items.push(newItem())
    fotoBefore.value = fotoAfter.value = null
    fotoBeforeUrl.value = fotoAfterUrl.value = ''
    load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

async function openDetail(p) {
  selected.value = null
  try {
    selected.value = await api(`/api/water/purchases/${p.id}`)
  } catch (e) { notify(e.message, false) }
}

function openVerify(kind, p) {
  verifyForm.value = { remark: '', note: '', reason: '' }
  verifyErr.value = ''
  verifyModal.value = { kind, id: p.id, display_id: p.display_id }
  verifyDetail.value = null
  // v2.37.2: tarik detail (termasuk foto bukti) agar finance bisa menilai
  // bukti langsung di modal verifikasi — tidak perlu buka Detail terpisah.
  api(`/api/water/purchases/${p.id}`)
    .then((d) => { if (verifyModal.value && verifyModal.value.id === p.id) verifyDetail.value = d })
    .catch(() => {}) // foto tidak wajib — verifikasi tetap bisa jalan tanpa detail
}

async function submitVerify() {
  const v = verifyModal.value
  if (!v) return
  if (v.kind === 'verify' && !verifyForm.value.remark.trim()) {
    verifyErr.value = 'Remark verifikasi wajib diisi'
    return
  }
  if (v.kind === 'reject' && !verifyForm.value.reason.trim()) {
    verifyErr.value = 'Alasan penolakan wajib diisi'
    return
  }
  verifyErr.value = ''
  busy.value = true
  try {
    const ep = v.kind === 'verify' ? `/api/water/purchases/${v.id}/verify` : `/api/water/purchases/${v.id}/reject`
    const body = v.kind === 'verify' ? { remark: verifyForm.value.remark, note: verifyForm.value.note } : { reason: verifyForm.value.reason }
    // Step-up (ISO/IEC 27001 A.8.5): verifikasi pengajuan = menyetujui
    // pengeluaran. Hanya aksi verify yang wajib PIN ulang, tolak tidak.
    const run = () => api(ep, { method: 'POST', body })
    const d = v.kind === 'verify'
      ? await stepup.require(run, `verifikasi ${v.display_id || v.id}`)
      : await run()
    notify(d?.msg || 'Berhasil')
    verifyModal.value = null
    load()
  } catch (e) {
    notify(e.message, false)
  }
  finally { busy.value = false }
}

function openBrandModal() {
  brandForm.value = { type_id: types.value[0]?.id ?? null, brand: '' }
  brandErr.value = ''
  brandModal.value = true
}

async function addBrand() {
  if (!brandForm.value.type_id || !brandForm.value.brand.trim()) {
    brandErr.value = 'Pilih tipe dan isi merk'
    return
  }
  brandErr.value = ''
  busy.value = true
  try {
    const d = await api('/api/water/brands', { method: 'POST', body: { type_id: brandForm.value.type_id, brand: brandForm.value.brand.trim() } })
    notify(d?.msg || 'Merk disimpan')
    brandModal.value = false
    loadMaster(); load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

async function deleteBrand(b) {
  if (!(await ask(`Nonaktifkan merk "${b.brand}"? Merk tidak lagi muncul di pilihan pengajuan.`, { title: 'Nonaktifkan merk', confirmText: 'Ya, nonaktifkan', danger: true }))) return
  busy.value = true
  try {
    const d = await api(`/api/water/brands/${b.id}`, { method: 'DELETE' })
    notify(d?.msg || 'Merk dinonaktifkan')
    loadMaster(); load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

function downloadPdf(p) {
  window.open(`/api/water/purchases/${p.id}/pdf`, '_blank')
}

// ---- Edit transaksi (v2.37.0) — koreksi tanggal/item/remark via step-up PIN ----
function openEdit(p) {
  editForm.value = {
    id: p.id,
    display_id: p.display_id,
    purchase_date: toIsoDate(p.purchase_date),
    remark: p.remark || '',
    note: p.note || '',
    items: (p.items || []).map((i) => ({ drink_type: i.drink_type, brand: i.brand, satuan: i.satuan, quantity: Number(i.quantity || 1) })),
  }
  showEditModal.value = true
}

function addEditItem() { editForm.value.items.push({ drink_type: typeOptions.value[0] || 'Galon', brand: '', satuan: 'pcs', quantity: 1 }) }
function removeEditItem(i) { editForm.value.items.splice(i, 1) }

async function submitEdit() {
  const f = editForm.value
  if (!f.purchase_date) { notify('Tanggal pengiriman wajib diisi', false); return }
  if (!f.items.length) { notify('Minimal satu item', false); return }
  for (const it of f.items) {
    if (!it.brand || !(Number(it.quantity) > 0)) { notify('Setiap item wajib: merk & kuantitas > 0', false); return }
  }
  busy.value = true; msg.value = ''
  try {
    const body = {
      purchase_date: f.purchase_date, remark: f.remark, note: f.note,
      items: f.items.map((i) => ({ drink_type: i.drink_type, brand: i.brand, satuan: i.satuan, quantity: Number(i.quantity) })),
    }
    // Step-up (A.8.5): edit = mengubah dokumen pengeluaran yang mungkin sudah
    // terverifikasi — wajib PIN ulang.
    const d = await stepup.require(
      () => api(`/api/water/purchases/${f.id}`, { method: 'PUT', body }),
      `edit ${f.display_id || f.id}`)
    notify(d?.msg || 'Pengajuan diperbarui')
    showEditModal.value = false
    load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

async function deletePurchase(p) {
  if (!(await ask(`Hapus permanen pengajuan ${p.display_id}?\n\nBaris + item + foto bukti akan dihapus. Snapshot lengkap tetap tercatat di audit log.`, { title: 'Hapus pengajuan', confirmText: 'Ya, lanjutkan', danger: true }))) return
  busy.value = true; msg.value = ''
  try {
    const d = await stepup.require(
      () => api(`/api/water/purchases/${p.id}`, { method: 'DELETE' }),
      `hapus ${p.display_id || p.id}`)
    notify(d?.msg || 'Pengajuan dihapus')
    load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

onMounted(() => { form.value.items.push(newItem()); load() })
</script>

<template>
  <div>
    <PageHeader icon="droplet" title="Tanda Terima Air Minum"
                :subtitle="isOB ? 'Ajukan pengiriman air minum — Finance akan memverifikasi' : 'Verifikasi pengajuan & kelola merk air minum'">
      <RowMenu v-if="!isOB" label="Ekspor laporan">
        <button class="row-menu-item" type="button" :disabled="exporting" @click="exportReport('pdf')">
          <Icon name="download" :size="14" /> Ekspor PDF
        </button>
        <button class="row-menu-item" type="button" :disabled="exporting" @click="exportReport('xlsx')">
          <Icon name="download" :size="14" /> Ekspor Excel
        </button>
      </RowMenu>
      <button v-if="isOB" class="btn btn-primary" @click="showForm = true">
        <Icon name="plus" :size="14" /> Ajukan pengiriman
      </button>
      <button v-else-if="activeTab === 'master'" class="btn btn-primary" @click="openBrandModal">
        <Icon name="plus" :size="14" /> Tambah merk
      </button>
    </PageHeader>

    <div v-if="msg" class="alert" :class="msgOk ? 'alert-success' : 'alert-error'"
         role="status" aria-live="polite" style="margin-bottom:16px;">{{ msg }}</div>

    <TabsNav v-if="isFinance" :items="tabs" :model-value="activeTab"
             aria-label="Menu Air Minum" @update:model-value="activeTab = $event" />

    <div v-if="loading"><LoadingState :rows="5" label="Memuat data air minum…" /></div>
    <div v-else-if="err"><ErrorState :message="err" @retry="load" /></div>
    <template v-else>
      <!-- Tab Pengajuan — filter rentang tanggal + daftar pengajuan -->
      <section v-if="!isFinance || activeTab === 'pengajuan'" id="panel-pengajuan"
               role="tabpanel" aria-labelledby="tab-pengajuan">
        <FilterBar :result-count="purchases.length" unit="pengajuan" show-reset
                   reset-label="Bulan ini" @reset="resetFilter">
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Dari</span>
            <input class="input" type="date" v-model="fFrom" @change="load" />
          </label>
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Sampai</span>
            <input class="input" type="date" v-model="fTo" @change="load" />
          </label>
          <label class="filter-field" style="min-width:140px;">
            <span class="filter-label">Status</span>
            <select class="select" v-model="fStatus" @change="load">
              <option value="all">Semua</option>
              <option value="pending">Menunggu</option>
              <option value="verified">Terverifikasi</option>
              <option value="rejected">Ditolak</option>
            </select>
          </label>
          <label class="filter-field grow" style="min-width:200px;">
            <span class="filter-label">Cari</span>
            <input class="input" v-model="fQ" placeholder="No. dokumen / nama OB / merk…" @keyup.enter="load" />
          </label>
          <button class="btn btn-primary" :disabled="loading" @click="load">Tampilkan</button>
        </FilterBar>

        <SectionCard title="Pengajuan air minum" icon="list"
                     :description="isOB ? 'Riwayat pengajuan yang Anda kirim ke Finance.' : 'Verifikasi pengajuan OB dan pantau riwayatnya.'">
          <template #actions>
            <StatusBadge tone="info" :label="`${purchases.length} pengajuan`" />
          </template>
          <EmptyState v-if="!purchases.length" icon="inbox" message="Belum ada pengajuan."
                      hint="Pengajuan baru muncul setelah OB mengirim tanda terima." />
          <div v-for="p in purchases" :key="p.id" class="cash-item">
            <div class="row" style="align-items:center;flex-wrap:wrap;gap:8px;">
              <div class="grow">
                <div class="row" style="gap:8px;align-items:center;">
                  <b>{{ p.display_id }}</b>
                  <StatusBadge :tone="statusTone(p.status)" :label="statusLabel(p.status)" />
                </div>
                <div class="muted" style="font-size:12px;margin-top:4px;">
                  {{ fmtDate(p.purchase_date) }} · {{ p.ob_name }} · {{ itemTotal(p) }} item
                </div>
              </div>
              <div class="row" style="gap:6px;">
                <button v-if="isFinance && p.status === 'pending'" class="btn btn-sm btn-primary"
                        @click="openVerify('verify', p)">Verifikasi</button>
                <button v-else class="btn btn-sm" @click="openDetail(p)">Detail</button>
                <RowMenu label="Aksi lain pengajuan">
                  <button class="row-menu-item" type="button" @click="openDetail(p)">
                    <Icon name="eye" :size="14" /> Detail
                  </button>
                  <button v-if="canEditRow(p)" class="row-menu-item" type="button" @click="openEdit(p)">
                    <Icon name="edit" :size="14" /> Edit
                  </button>
                  <button v-if="isFinance && p.status === 'pending'" class="row-menu-item danger"
                          type="button" @click="openVerify('reject', p)">
                    <Icon name="x" :size="14" /> Tolak
                  </button>
                  <button v-if="p.status === 'verified'" class="row-menu-item" type="button" @click="downloadPdf(p)">
                    <Icon name="file" :size="14" /> PDF
                  </button>
                  <button v-if="canEditDelete" class="row-menu-item danger" type="button" @click="deletePurchase(p)">
                    <Icon name="trash" :size="14" /> Hapus
                  </button>
                </RowMenu>
              </div>
            </div>
          </div>
        </SectionCard>
      </section>

      <!-- Tab Master Merk (finance) -->
      <section v-else id="panel-master" role="tabpanel" aria-labelledby="tab-master">
        <SectionCard title="Master Merk Air Minum" icon="archive"
                     description="Jenis dan merk yang tersedia untuk pengajuan OB.">
          <template #actions>
            <StatusBadge tone="info" :label="`${types.length} tipe`" />
            <button class="btn btn-primary btn-sm" @click="openBrandModal">
              <Icon name="plus" :size="14" /> Tambah merk
            </button>
          </template>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;">
            <div v-for="t in types" :key="t.id" class="brand-group">
              <b style="color:var(--accent);">{{ t.name }}</b>
              <div v-if="!t.brands.length" class="muted" style="font-size:12px;margin-top:4px;">Belum ada merk.</div>
              <div v-for="b in t.brands" :key="b.id" class="row"
                   style="justify-content:space-between;align-items:center;gap:6px;margin-top:4px;">
                <span style="font-size:13px;">{{ b.brand }}</span>
                <button class="btn btn-sm btn-danger" :disabled="busy" @click="deleteBrand(b)">Nonaktifkan</button>
              </div>
            </div>
          </div>
        </SectionCard>
      </section>
    </template>

    <!-- Modal detail -->
    <Modal v-if="selected" :title="'Detail ' + (selected.display_id || 'pengajuan')" @close="selected = null" wide>
      <template v-if="selected">
        <div class="row" style="gap:8px;align-items:center;">
          <b>{{ selected.display_id }}</b>
          <StatusBadge :tone="statusTone(selected.status)" :label="statusLabel(selected.status)" />
          <StatusBadge v-if="selected.verified_by" tone="success"
                       :label="`Diverifikasi ${selected.verified_by}`" />
        </div>
        <p class="muted" style="font-size:12px;">
          {{ fmtDate(selected.purchase_date) }} · {{ selected.ob_name }} · dibuat {{ fmtDateTime(selected.created_at) }}
        </p>
        <table class="tbl" style="margin-top:8px;">
          <caption class="sr-only">Rincian item tanda terima air minum</caption>
          <thead><tr><th scope="col">Jenis</th><th scope="col">Merk</th><th scope="col">Satuan</th><th scope="col">Qty</th></tr></thead>
          <tbody>
            <tr v-for="(it, i) in selected.items" :key="i">
              <td>{{ it.drink_type }}</td><td><b>{{ it.brand }}</b></td><td>{{ it.satuan }}</td>
              <td class="tnum">{{ it.quantity }}</td>
            </tr>
          </tbody>
        </table>
        <div v-if="selected.status === 'verified'" style="margin-top:10px;padding:10px;background:var(--success-soft);border:1px solid var(--success);border-radius:8px;">
          <StatusBadge tone="success" label="Terverifikasi" />
          <div style="font-size:13px;margin-top:4px;"><b>Remark:</b> {{ selected.remark || '-' }}</div>
          <div v-if="selected.note" style="font-size:13px;margin-top:2px;"><b>Catatan:</b> {{ selected.note }}</div>
          <div class="muted" style="font-size:11px;margin-top:4px;">Oleh {{ selected.verified_by }} · {{ fmtDateTime(selected.verified_at) }}</div>
        </div>
        <div v-if="selected.status === 'rejected'" style="margin-top:10px;padding:10px;background:var(--danger-soft);border:1px solid var(--danger);border-radius:8px;">
          <StatusBadge tone="danger" label="Ditolak" />
          <div style="font-size:13px;margin-top:4px;">{{ selected.rejection_reason || '-' }}</div>
        </div>
        <div class="row" style="gap:12px;margin-top:12px;">
          <div v-if="selected.foto_before" style="flex:1;">
            <img v-if="!brokenImgs.has(selected.foto_before)" :src="imgSrc(selected.foto_before)" @click="previewUrl = imgSrc(selected.foto_before)" @error="brokenImgs.add(selected.foto_before)" style="width:100%;border-radius:8px;border:1px solid var(--border);cursor:zoom-in;" alt="Sebelum" />
            <div v-else class="muted photo-missing">
              <Icon name="alert-triangle" :size="16" /> Foto gagal dimuat
            </div>
            <div class="muted" style="font-size:11px;text-align:center;">Sebelum diisi · klik untuk perbesar</div>
          </div>
          <div v-if="selected.foto_after" style="flex:1;">
            <img v-if="!brokenImgs.has(selected.foto_after)" :src="imgSrc(selected.foto_after)" @click="previewUrl = imgSrc(selected.foto_after)" @error="brokenImgs.add(selected.foto_after)" style="width:100%;border-radius:8px;border:1px solid var(--border);cursor:zoom-in;" alt="Sesudah" />
            <div v-else class="muted photo-missing">
              <Icon name="alert-triangle" :size="16" /> Foto gagal dimuat
            </div>
            <div class="muted" style="font-size:11px;text-align:center;">Sesudah diisi · klik untuk perbesar</div>
          </div>
        </div>
        <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
          <button v-if="selected.status === 'verified'" class="btn btn-primary" @click="downloadPdf(selected)">
            <Icon name="download" :size="14" /> Unduh PDF tanda terima
          </button>
          <button class="btn" @click="selected = null">Tutup</button>
        </div>
      </template>
    </Modal>

    <!-- Modal form pengajuan (OB) -->
    <Modal v-if="showForm" title="Ajukan pengiriman air minum" @close="showForm = false" wide>
      <div class="field"><label>Tanggal pengiriman <span class="req">*</span></label>
        <input class="input" type="date" v-model="form.purchase_date" /></div>
      <div class="row" style="justify-content:space-between;align-items:center;margin-top:10px;">
        <b style="font-size:13px;">Item pengiriman</b>
        <button class="btn btn-sm" @click="addItem">
          <Icon name="plus" :size="14" /> Tambah item
        </button>
      </div>
      <div v-for="(it, i) in form.items" :key="i" class="row" style="gap:6px;margin-top:6px;align-items:flex-end;flex-wrap:wrap;">
        <div class="field" style="min-width:110px;">
          <label>Jenis</label>
          <select class="select" v-model="it.drink_type">
            <option v-for="t in typeOptions" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
        <div class="field grow">
          <label>Merk <span class="req">*</span></label>
          <select class="select" v-model="it.brand">
            <option value="" disabled>— pilih merk —</option>
            <option v-for="b in brandsOf(it.drink_type)" :key="b.id" :value="b.brand">{{ b.brand }}</option>
          </select>
        </div>
        <div class="field" style="width:100px;">
          <label>Satuan</label>
          <select class="select" v-model="it.satuan">
            <option value="pcs">pcs</option><option value="dus">dus</option><option value="karton">karton</option>
            <option value="botol">botol</option><option value="gelas">gelas</option><option value="galon">galon</option>
          </select>
        </div>
        <div class="field" style="width:90px;">
          <label>Qty <span class="req">*</span></label>
          <input class="input" type="number" min="1" v-model="it.quantity" />
        </div>
        <button class="btn btn-sm btn-danger" style="margin-bottom:6px;" @click="removeItem(i)"
                :disabled="form.items.length === 1" aria-label="Hapus item" title="Hapus item">
          <Icon name="trash" :size="14" />
        </button>
      </div>
      <div class="muted" style="font-size:11px;margin-top:6px;">Merk berasal dari master Finance — jika belum ada, hubungi Finance.</div>

      <div class="row" style="gap:12px;margin-top:14px;">
        <div class="field grow">
          <label>Foto sebelum diisi (wajib) <span class="req">*</span></label>
          <input class="input" type="file" accept="image/*" @change="onPickFoto($event, 'before')" />
          <img v-if="fotoBeforeUrl" :src="fotoBeforeUrl" style="width:100%;max-height:160px;object-fit:cover;border-radius:8px;margin-top:6px;border:1px solid var(--border);" />
        </div>
        <div class="field grow">
          <label>Foto sesudah diisi (wajib) <span class="req">*</span></label>
          <input class="input" type="file" accept="image/*" @change="onPickFoto($event, 'after')" />
          <img v-if="fotoAfterUrl" :src="fotoAfterUrl" style="width:100%;max-height:160px;object-fit:cover;border-radius:8px;margin-top:6px;border:1px solid var(--border);" />
        </div>
      </div>
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
        <button class="btn" @click="showForm = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy" @click="submitForm">Kirim ke finance</button>
      </div>
    </Modal>

    <!-- Modal verifikasi (finance) -->
    <Modal v-if="verifyModal" :title="(verifyModal.kind === 'verify' ? 'Verifikasi ' : 'Tolak ') + verifyModal.display_id" @close="verifyModal = null" wide>
      <!-- v2.37.2: bukti foto tampil dalam proses verifikasi/tolak -->
      <div v-if="verifyDetail && (verifyDetail.foto_before || verifyDetail.foto_after)" class="row" style="gap:12px;margin-bottom:14px;">
        <div v-if="verifyDetail.foto_before" style="flex:1;text-align:center;">
          <img v-if="!brokenImgs.has(verifyDetail.foto_before)" :src="imgSrc(verifyDetail.foto_before)" @click="previewUrl = imgSrc(verifyDetail.foto_before)" @error="brokenImgs.add(verifyDetail.foto_before)" style="width:100%;max-height:150px;object-fit:cover;border-radius:8px;border:1px solid var(--border);cursor:zoom-in;" alt="Bukti sebelum diisi" />
          <div v-else class="muted photo-missing">
            <Icon name="alert-triangle" :size="16" /> Foto gagal dimuat
          </div>
          <div class="muted" style="font-size:11px;">Sebelum diisi · klik untuk perbesar</div>
        </div>
        <div v-if="verifyDetail.foto_after" style="flex:1;text-align:center;">
          <img v-if="!brokenImgs.has(verifyDetail.foto_after)" :src="imgSrc(verifyDetail.foto_after)" @click="previewUrl = imgSrc(verifyDetail.foto_after)" @error="brokenImgs.add(verifyDetail.foto_after)" style="width:100%;max-height:150px;object-fit:cover;border-radius:8px;border:1px solid var(--border);cursor:zoom-in;" alt="Bukti sesudah diisi" />
          <div v-else class="muted photo-missing">
            <Icon name="alert-triangle" :size="16" /> Foto gagal dimuat
          </div>
          <div class="muted" style="font-size:11px;">Sesudah diisi · klik untuk perbesar</div>
        </div>
      </div>
      <div v-else-if="!verifyDetail" class="muted" style="font-size:11px;margin-bottom:10px;">Memuat bukti foto…</div>
      <template v-if="verifyModal.kind === 'verify'">
        <div class="field"><label>Remark <span class="req">*</span></label>
          <textarea class="textarea" v-model="verifyForm.remark" rows="3" placeholder="Ringkasan hasil verifikasi..." @input="verifyErr = ''"></textarea></div>
        <div class="field"><label>Catatan tambahan (opsional)</label>
          <textarea class="textarea" v-model="verifyForm.note" rows="2" placeholder="Catatan tambahan bila diperlukan..."></textarea></div>
      </template>
      <template v-else>
        <div class="field"><label>Alasan penolakan <span class="req">*</span></label>
          <textarea class="textarea" v-model="verifyForm.reason" rows="3" placeholder="Alasan penolakan..." @input="verifyErr = ''"></textarea></div>
      </template>
      <p v-if="verifyErr" class="alert alert-error" role="status" style="margin:8px 0 0;padding:6px 10px;">{{ verifyErr }}</p>
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
        <button class="btn" @click="verifyModal = null">Batal</button>
        <button class="btn" :class="verifyModal.kind === 'verify' ? 'btn-primary' : 'btn-danger'"
                :disabled="busy" @click="submitVerify">
          {{ verifyModal.kind === 'verify' ? 'Verifikasi' : 'Tolak' }}
        </button>
      </div>
    </Modal>

    <!-- Modal edit transaksi (v2.37.0, finance bila fitur aktif) -->
    <Modal v-if="showEditModal" :title="'Edit Pengajuan ' + editForm.display_id" @close="showEditModal = false" wide>
      <div class="field"><label>Tanggal pengiriman <span class="req">*</span></label>
        <input class="input" type="date" v-model="editForm.purchase_date" /></div>
      <div class="row" style="justify-content:space-between;align-items:center;margin-top:10px;">
        <b style="font-size:13px;">Item pengiriman</b>
        <button class="btn btn-sm" @click="addEditItem">
          <Icon name="plus" :size="14" /> Tambah item
        </button>
      </div>
      <div v-for="(it, i) in editForm.items" :key="i" class="row" style="gap:6px;margin-top:6px;align-items:flex-end;flex-wrap:wrap;">
        <div class="field" style="min-width:110px;">
          <label>Jenis</label>
          <select class="select" v-model="it.drink_type">
            <option v-for="t in typeOptions" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
        <div class="field grow">
          <label>Merk <span class="req">*</span></label>
          <select class="select" v-model="it.brand">
            <option value="" disabled>— pilih merk —</option>
            <option v-for="b in brandsOf(it.drink_type)" :key="b.id" :value="b.brand">{{ b.brand }}</option>
          </select>
        </div>
        <div class="field" style="width:100px;">
          <label>Satuan</label>
          <select class="select" v-model="it.satuan">
            <option value="pcs">pcs</option><option value="dus">dus</option><option value="karton">karton</option>
            <option value="botol">botol</option><option value="gelas">gelas</option><option value="galon">galon</option>
          </select>
        </div>
        <div class="field" style="width:90px;">
          <label>Qty <span class="req">*</span></label>
          <input class="input" type="number" min="1" v-model="it.quantity" />
        </div>
        <button class="btn btn-sm btn-danger" style="margin-bottom:6px;" @click="removeEditItem(i)"
                :disabled="editForm.items.length === 1" aria-label="Hapus item" title="Hapus item">
          <Icon name="trash" :size="14" />
        </button>
      </div>
      <div class="field" style="margin-top:10px;"><label>Remark verifikasi</label>
        <textarea class="textarea" v-model="editForm.remark" rows="2" placeholder="Koreksi ini dicatat di audit log..."></textarea></div>
      <div class="field"><label>Catatan tambahan</label>
        <textarea class="textarea" v-model="editForm.note" rows="2"></textarea></div>
      <div class="muted" style="font-size:11px;margin-top:6px;">Edit tercatat penuh di audit log (data lama &amp; baru) dan wajib verifikasi PIN. Foto bukti OB tidak berubah.</div>
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
        <button class="btn" @click="showEditModal = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy" @click="submitEdit">Simpan perubahan</button>
      </div>
    </Modal>

    <!-- Modal kelola merk (finance) -->
    <Modal v-if="brandModal" title="Tambah merk air minum" @close="brandModal = false">
      <div class="field"><label>Jenis</label>
        <select class="select" v-model="brandForm.type_id">
          <option v-for="t in types" :key="t.id" :value="t.id">{{ t.name }}</option>
        </select>
      </div>
      <div class="field"><label>Nama merk <span class="req">*</span></label>
        <input class="input" v-model="brandForm.brand" placeholder="mis. AQUA / Le Minerale / VIT" @input="brandErr = ''" /></div>
      <p v-if="brandErr" class="alert alert-error" role="status" style="margin:8px 0 0;padding:6px 10px;">{{ brandErr }}</p>
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
        <button class="btn" @click="brandModal = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy || !brandForm.brand.trim()" @click="addBrand">Simpan</button>
      </div>
    </Modal>

    <!-- Lightbox preview bukti (v2.37.2) — klik backdrop/tombol untuk menutup -->
    <div v-if="previewUrl" @click="previewUrl = ''" style="position:fixed;inset:0;background:rgba(0,0,0,.85);display:flex;align-items:center;justify-content:center;z-index:1000;cursor:zoom-out;padding:24px;">
      <img :src="previewUrl" style="max-width:100%;max-height:100%;border-radius:8px;box-shadow:0 8px 40px rgba(0,0,0,.5);" alt="Preview bukti" />
      <button class="btn btn-sm" style="position:absolute;top:16px;right:16px;" @click.stop="previewUrl = ''">Tutup</button>
    </div>
  </div>
  <ConfirmDialog ref="confirmRef" />
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
.cash-item { padding: 14px; border-bottom: 1px solid var(--border); }
.cash-item:last-child { border-bottom: none; }
.photo-missing {
  font-size: 12px; padding: 32px 0; text-align: center;
  border: 1px dashed var(--border); border-radius: 8px;
  display: flex; align-items: center; justify-content: center; gap: 6px;
}
.brand-group {
  padding: 12px; border: 1px solid var(--border); border-radius: 10px;
  background: var(--surface-2);
}
</style>
