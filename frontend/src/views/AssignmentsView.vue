<script setup>
import { onBeforeUnmount, onMounted, ref, computed } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import StatCard from '../components/StatCard.vue'
import TabsNav from '../components/TabsNav.vue'
import DataTable from '../components/DataTable.vue'
import RowMenu from '../components/RowMenu.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Modal from '../components/Modal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import Icon from '../components/Icon.vue'

const auth = useAuthStore()
const active = ref([])
const unassigned = ref([])
const drivers = ref([])
const swaps = ref([])
const loading = ref(false)
const refreshing = ref(false)
const partialErr = ref('')
const lastLoadedAt = ref(null)
const msg = ref('')
const msgOk = ref(true)
const form = ref({ nopol: '', driver_name: '' })
const busy = ref(false)

function notify(text, ok = true) {
  msg.value = text
  msgOk.value = ok
}

// v2.73.0 — tukar driver (fitur swap yang dulu terbenam)
const tab = ref('aktif') // 'aktif' | 'pengajuan' | 'swap'
const swapOpen = ref(false)
const swapForm = ref({ nopol: '', new_driver: '', category: 'driver_request', reason: '' })
const CATEGORIES = [
  { value: 'driver_request', label: 'Permintaan driver' },
  { value: 'vehicle_issue', label: 'Masalah kendaraan' },
  { value: 'mutasi', label: 'Mutasi / rotasi' },
  { value: 'other', label: 'Lainnya' },
]
function categoryLabel(c) {
  return (CATEGORIES.find((x) => x.value === c) || {}).label || c || '-'
}
const gaName = computed(() => auth.user?.full_name || 'GA Officer')

// v2.73.0 — catatan GA per penugasan (driver_notes, dibaca PDF cross-check)
const remarkTarget = ref(null)
const remarkText = ref('')

// v2.73.0 — antrean konfirmasi serah terima (confirmed_by_driver = 0)
const pendingCount = computed(() => active.value.filter((a) => !a.confirmed_by_driver).length)

// v2.132.0 — pengajuan tukar / pindah kendaraan dari driver
const swapRequests = ref([])
const reqBusy = ref(false)
const reqModal = ref(null)      // { mode: 'approve' | 'reject', row }
const reqNote = ref('')
const reqConflict = ref(null)
const ackSupersede = ref(false)
const pendingRequests = computed(() => swapRequests.value.filter((r) => r.status === 'pending'))

const REQ_STATUS = {
  pending: { label: 'Menunggu', tone: 'warning' },
  approved: { label: 'Disetujui', tone: 'success' },
  completed: { label: 'Selesai', tone: 'success' },
  rejected: { label: 'Ditolak', tone: 'danger' },
  cancelled: { label: 'Dibatalkan', tone: 'neutral' },
  superseded: { label: 'Ditutup', tone: 'neutral' },
}
function reqStatusLabel(status) {
  return (REQ_STATUS[status] || {}).label || status || '-'
}
function reqStatusTone(status) {
  return (REQ_STATUS[status] || {}).tone || 'neutral'
}
function requestTarget(row) {
  return row.swap_type === 'move' ? 'kosong' : `${row.target_driver} · ${row.target_nopol}`
}

function openApprove(row) {
  reqModal.value = { mode: 'approve', row }
  reqConflict.value = null
  ackSupersede.value = false
  reqNote.value = ''
  msg.value = ''
}

function openReject(row) {
  reqModal.value = { mode: 'reject', row }
  reqConflict.value = null
  reqNote.value = ''
  msg.value = ''
}

async function submitDecision() {
  const modal = reqModal.value
  if (!modal) return
  if (modal.mode === 'reject' && !reqNote.value.trim()) {
    notify('Catatan penolakan wajib diisi', false)
    return
  }
  reqBusy.value = true
  msg.value = ''
  try {
    if (modal.mode === 'approve') {
      const r = await api(`/api/assignments/swap-requests/${modal.row.id}/approve`, {
        method: 'POST',
        body: { acknowledge_supersede: ackSupersede.value },
      })
      notify(r.msg || 'Pengajuan disetujui')
    } else {
      const r = await api(`/api/assignments/swap-requests/${modal.row.id}/reject`, {
        method: 'POST',
        body: { note: reqNote.value.trim() },
      })
      notify(r.msg || 'Pengajuan ditolak')
    }
    reqModal.value = null
    reqConflict.value = null
    await load({ silent: true })
  } catch (e) {
    notify(e.message, false)
    if (e.data && e.data.code === 'supersede_required') {
      reqConflict.value = e.data
      ackSupersede.value = false
    }
  } finally {
    reqBusy.value = false
  }
}

async function load({ silent = false } = {}) {
  if (loading.value || refreshing.value) return
  if (silent) refreshing.value = true
  else loading.value = true
  partialErr.value = ''
  let failures = 0
  const get = async (path) => {
    try {
      const r = await api(path)
      return Array.isArray(r) ? r : []
    } catch {
      failures += 1
      return []
    }
  }
  const [a, u, d, s, q] = await Promise.all([
    get('/api/assignments/active'),
    get('/api/assignments/unassigned'),
    get('/api/drivers'),
    get('/api/assignments/swap-history'),
    get('/api/assignments/swap-requests'),
  ])
  active.value = a
  unassigned.value = u
  drivers.value = d
  swaps.value = s
  swapRequests.value = q
  if (failures) partialErr.value = 'Sebagian data gagal dimuat. Periksa koneksi lalu coba lagi.'
  lastLoadedAt.value = new Date()
  loading.value = false
  refreshing.value = false
}

async function assign() {
  if (!form.value.nopol || !form.value.driver_name) return
  busy.value = true; msg.value = ''
  try {
    const r = await api('/api/assignments/create', { method: 'POST', body: { driver_name: form.value.driver_name, nopol: form.value.nopol } })
    notify(r.msg || 'Assign berhasil'); form.value.nopol = ''; form.value.driver_name = ''; await load({ silent: true })
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

async function release(a) {
  const reason = await ask(`Lepas kendaraan ${a.nopol} dari ${a.driver_name}?`, {
    title: 'Lepas kendaraan',
    input: true,
    required: true,
    danger: true,
    confirmText: 'Ya, lepas',
    value: 'Dilepas',
    placeholder: 'Alasan pelepasan, cth: kendaraan masuk bengkel…',
  })
  if (reason === null || reason === false) return
  busy.value = true; msg.value = ''
  try {
    const r = await api('/api/assignments/release', { method: 'POST', body: { nopol: a.nopol, reason: reason || 'Dilepas', ga_name: gaName.value } })
    notify(r.msg || 'Kendaraan dilepas'); await load({ silent: true })
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

function openSwap(a) {
  swapForm.value = { nopol: a ? a.nopol : '', new_driver: '', category: 'driver_request', reason: '' }
  swapOpen.value = true
}

async function submitSwap() {
  const f = swapForm.value
  if (!f.nopol || !f.new_driver || !f.reason) return
  busy.value = true; msg.value = ''
  try {
    const r = await api('/api/assignments/swap', {
      method: 'POST',
      body: { nopol: f.nopol, new_driver: f.new_driver, category: f.category, reason: f.reason, ga_name: gaName.value },
    })
    notify(r.msg || 'Tukar driver berhasil'); swapOpen.value = false; tab.value = 'aktif'; await load({ silent: true })
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

function openRemark(a) {
  remarkTarget.value = a
  remarkText.value = a.driver_notes || ''
}

async function saveRemark() {
  if (!remarkTarget.value || !remarkText.value.trim()) return
  busy.value = true; msg.value = ''
  try {
    await api('/api/assignment-remark', {
      method: 'POST',
      body: { nopol: remarkTarget.value.nopol, driver_name: remarkTarget.value.driver_name, remark: remarkText.value },
    })
    notify('Catatan disimpan'); remarkTarget.value = null; await load({ silent: true })
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const tabs = computed(() => [
  { key: 'aktif', label: 'Saat ini', icon: 'car', count: active.value.length },
  { key: 'pengajuan', label: 'Pengajuan', icon: 'inbox', badge: pendingRequests.value.length },
  { key: 'swap', label: 'Riwayat Tukar Driver', icon: 'refresh', count: swaps.value.length },
])

const ACTIVE_COLUMNS = [
  { key: 'driver_name', label: 'Driver' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'vehicle_type', label: 'Tipe' },
  { key: 'bbm_type', label: 'BBM' },
  { key: 'handover', label: 'Serah Terima' },
  { key: 'driver_notes', label: 'Catatan' },
  { key: 'actions', label: 'Aksi' },
]

const REQUEST_COLUMNS = [
  { key: 'created_at', label: 'Waktu' },
  { key: 'swap_type', label: 'Jenis' },
  { key: 'requester', label: 'Pengaju' },
  { key: 'target', label: 'Tujuan' },
  { key: 'category', label: 'Kategori' },
  { key: 'reason', label: 'Alasan' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Aksi' },
]

const SWAP_COLUMNS = [
  { key: 'created_at', label: 'Waktu' },
  { key: 'nopol', label: 'Nopol' },
  { key: 'change', label: 'Perubahan' },
  { key: 'category', label: 'Kategori' },
  { key: 'reason', label: 'Alasan' },
  { key: 'ga_name', label: 'GA' },
]

const lastLoadedLabel = computed(() => {
  if (!lastLoadedAt.value) return ''
  const jam = lastLoadedAt.value.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })
  return `Diperbarui ${jam}`
})

let pollTimer = null
onMounted(() => {
  load()
  // Pengajuan driver bisa masuk kapan saja — segarkan diam-diam tiap 60 detik.
  pollTimer = setInterval(() => load({ silent: true }), 60000)
})
onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = null
})
</script>

<template>
  <div>
    <PageHeader icon="car" title="Penugasan Driver" subtitle="Assign, tukar driver, konfirmasi serah terima & catatan kendaraan">
      <span v-if="lastLoadedLabel" class="muted" style="font-size:11px;">{{ lastLoadedLabel }}</span>
      <button class="btn" :disabled="!active.length" title="Tukar pengemudi sebuah kendaraan aktif" @click="openSwap(null)">
        <Icon name="refresh" :size="14" /> Tukar Driver
      </button>
    </PageHeader>

    <div v-if="msg" class="alert" :class="msgOk ? 'alert-success' : 'alert-error'"
         style="margin-bottom:16px;" role="status" aria-live="polite">{{ msg }}</div>

    <div v-if="partialErr" class="alert alert-error" role="status"
         style="margin-bottom:16px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
      <span style="flex:1;">{{ partialErr }}</span>
      <button class="btn btn-sm" @click="load()">Coba lagi</button>
    </div>

    <div class="stat-grid" style="margin-bottom:16px;">
      <StatCard icon="car" label="Penugasan aktif" :value="active.length" color="#2563eb" />
      <StatCard icon="clock" label="Belum konfirmasi" :value="pendingCount" color="#d97706" />
      <StatCard icon="inbox" label="Pengajuan menunggu" :value="pendingRequests.length" color="#7c3aed" />
    </div>

    <SectionCard title="Assign kendaraan" icon="car" description="Pasangkan kendaraan kosong dengan driver aktif.">
      <div class="row" style="align-items:flex-end;gap:10px;">
        <label class="filter-field" style="flex:1;min-width:200px;">
          <span class="filter-label">Kendaraan kosong</span>
          <select class="select" v-model="form.nopol">
            <option value="">Pilih kendaraan kosong…</option>
            <option v-for="v in unassigned" :key="v.nopol || v.id" :value="v.nopol">{{ v.nopol }} · {{ v.vehicle_type }}</option>
          </select>
        </label>
        <label class="filter-field" style="flex:1;min-width:160px;">
          <span class="filter-label">Driver</span>
          <select class="select" v-model="form.driver_name">
            <option value="">Pilih driver…</option>
            <option v-for="dr in drivers.filter((x) => x.is_active)" :key="dr.name" :value="dr.name">{{ dr.name }}</option>
          </select>
        </label>
        <button class="btn btn-primary" :disabled="busy || !form.nopol || !form.driver_name" @click="assign">
          <Icon name="plus" :size="14" /> Assign
        </button>
      </div>
    </SectionCard>

    <TabsNav v-model="tab" :items="tabs" aria-label="Penugasan driver" />

    <div v-if="tab === 'aktif'" class="card">
      <DataTable :columns="ACTIVE_COLUMNS" :rows="active" row-key="id"
                 :loading="loading" loading-label="Memuat penugasan…"
                 caption="Penugasan aktif" empty-text="Tidak ada penugasan aktif."
                 @retry="load()">
        <template #cell-driver_name="{ row: a }"><b>{{ a.driver_name }}</b></template>
        <template #cell-handover="{ row: a }">
          <StatusBadge :tone="a.confirmed_by_driver ? 'success' : 'warning'"
                       :label="a.confirmed_by_driver ? 'Sudah dikonfirmasi' : 'Belum dikonfirmasi'" />
        </template>
        <template #cell-driver_notes="{ row: a }">{{ a.driver_notes || '—' }}</template>
        <template #cell-actions="{ row: a }">
          <span class="row-actions">
            <button class="btn btn-sm" @click="openSwap(a)">Tukar driver</button>
            <RowMenu label="Aksi lain penugasan">
              <button class="row-menu-item" type="button" @click="openRemark(a)">
                <Icon name="edit" :size="14" /> Catatan kendaraan
              </button>
              <button class="row-menu-item danger" type="button" :disabled="busy" @click="release(a)">
                <Icon name="arrow-left" :size="14" /> Lepas kendaraan
              </button>
            </RowMenu>
          </span>
        </template>
      </DataTable>
    </div>

    <div v-else-if="tab === 'pengajuan'" class="card">
      <DataTable :columns="REQUEST_COLUMNS" :rows="swapRequests" row-key="id"
                 :loading="loading" loading-label="Memuat penugasan…"
                 caption="Pengajuan tukar dan pindah kendaraan"
                 empty-text="Belum ada pengajuan driver."
                 @retry="load()">
        <template #cell-created_at="{ row: r }">
          {{ r.created_at }}<br><span class="muted">{{ r.request_code }}</span>
        </template>
        <template #cell-swap_type="{ row: r }">{{ r.swap_type === 'move' ? 'Pindah' : 'Tukar' }}</template>
        <template #cell-requester="{ row: r }">
          <b>{{ r.requester_driver }}</b><br><span class="muted">{{ r.requester_nopol }}</span>
        </template>
        <template #cell-target="{ row: r }">
          <template v-if="r.swap_type === 'move'"><span class="muted">kosong</span></template>
          <template v-else><b>{{ r.target_driver }}</b><br><span class="muted">{{ r.target_nopol }}</span></template>
        </template>
        <template #cell-category="{ row: r }">{{ categoryLabel(r.category) }}</template>
        <template #cell-status="{ row: r }">
          <StatusBadge :tone="reqStatusTone(r.status)" :label="reqStatusLabel(r.status)" />
        </template>
        <template #cell-actions="{ row: r }">
          <span class="row-actions">
            <template v-if="r.status === 'pending'">
              <button class="btn btn-sm btn-primary" @click="openApprove(r)">Setujui</button>
              <button class="btn btn-sm btn-danger" @click="openReject(r)">Tolak</button>
            </template>
            <span v-else class="muted">{{ r.ga_name || '—' }}</span>
          </span>
        </template>
      </DataTable>
    </div>

    <div v-else class="card">
      <DataTable :columns="SWAP_COLUMNS" :rows="swaps" row-key="id"
                 :loading="loading" loading-label="Memuat penugasan…"
                 caption="Riwayat tukar driver" empty-text="Belum ada riwayat tukar driver."
                 @retry="load()">
        <template #cell-created_at="{ row: s }">{{ s.created_at }}</template>
        <template #cell-nopol="{ row: s }"><b>{{ s.nopol }}</b></template>
        <template #cell-change="{ row: s }">
          {{ s.old_driver || '—' }} → <b>{{ s.new_driver || '—' }}</b>
        </template>
        <template #cell-category="{ row: s }">{{ categoryLabel(s.category) }}</template>
        <template #cell-reason="{ row: s }">{{ s.reason || '—' }}</template>
        <template #cell-ga_name="{ row: s }">{{ s.ga_name || '—' }}</template>
      </DataTable>
    </div>

    <!-- Modal Tukar Driver (v2.73.0) -->
    <Modal v-if="swapOpen" title="Tukar Driver" @close="swapOpen = false">
      <div class="field" style="margin-bottom:8px;">
        <label>Nopol (kendaraan aktif)</label>
        <select class="select" v-model="swapForm.nopol">
          <option value="">— Pilih kendaraan —</option>
          <option v-for="a in active" :key="a.nopol" :value="a.nopol">{{ a.nopol }} · {{ a.driver_name }}</option>
        </select>
      </div>
      <div class="field" style="margin-bottom:8px;">
        <label>Driver baru</label>
        <select class="select" v-model="swapForm.new_driver">
          <option value="">— Pilih driver —</option>
          <option v-for="dr in drivers.filter((x) => x.is_active)" :key="dr.name" :value="dr.name">{{ dr.name }}</option>
        </select>
      </div>
      <div class="field" style="margin-bottom:8px;">
        <label>Kategori</label>
        <select class="select" v-model="swapForm.category">
          <option v-for="c in CATEGORIES" :key="c.value" :value="c.value">{{ c.label }}</option>
        </select>
      </div>
      <div class="field" style="margin-bottom:10px;">
        <label>Alasan <span class="req">*</span></label>
        <input class="input" v-model="swapForm.reason" placeholder="cth: driver lama cuti, kendaraan bermasalah…" />
      </div>
      <div class="row" style="justify-content:flex-end;gap:6px;">
        <button class="btn" @click="swapOpen = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy || !swapForm.nopol || !swapForm.new_driver || !swapForm.reason" @click="submitSwap">{{ busy ? 'Menyimpan…' : 'Tukar' }}</button>
      </div>
    </Modal>

    <!-- Modal keputusan pengajuan driver (v2.132.0) -->
    <Modal v-if="reqModal" title="Keputusan pengajuan" @close="reqModal = null">
      <p class="muted" style="font-size:12px;margin-top:2px;">
        {{ reqModal.row.request_code || ('#' + reqModal.row.id) }} ·
        {{ reqModal.row.swap_type === 'move' ? 'Pindah kendaraan' : 'Tukar kendaraan' }} ·
        <b>{{ reqModal.row.requester_driver }}</b> ({{ reqModal.row.requester_nopol }})
        → {{ requestTarget(reqModal.row) }}
      </p>
      <p style="font-size:12px;">Alasan: {{ reqModal.row.reason }}</p>

      <template v-if="reqModal.mode === 'approve'">
        <p class="muted" style="font-size:12px;">
          <template v-if="reqModal.row.swap_type === 'move'">
            Kendaraan {{ reqModal.row.requester_nopol }} akan masuk pool dan
            {{ reqModal.row.requester_driver }} menerima {{ reqModal.row.target_nopol }}.
          </template>
          <template v-else>
            Kedua kendaraan langsung bertukar pengemudi setelah disetujui.
          </template>
        </p>
        <div v-if="reqConflict" class="alert alert-error" style="font-size:12px;">
          Ada serah terima lain yang belum selesai:
          <b>{{ (reqConflict.conflicts || []).join(', ') }}</b>.
          Pengajuan lama akan ditutup bila Anda lanjutkan.
        </div>
        <label v-if="reqConflict" style="display:flex;gap:8px;align-items:center;font-size:12px;margin:8px 0;">
          <input type="checkbox" v-model="ackSupersede" />
          Ya, tutup serah terima sebelumnya dan setujui pengajuan ini
        </label>
      </template>
      <template v-else>
        <div class="field" style="margin-bottom:10px;">
          <label>Catatan penolakan <span class="req">*</span></label>
          <textarea class="textarea" rows="3" v-model="reqNote"
                    placeholder="cth: kendaraan masih dipakai untuk shift malam…"></textarea>
        </div>
        <p v-if="!reqNote.trim()" class="alert alert-error" role="status"
           style="font-size:12px;margin:0 0 10px;">Catatan penolakan wajib diisi</p>
      </template>

      <div class="row" style="justify-content:flex-end;gap:6px;">
        <button class="btn" @click="reqModal = null">Batal</button>
        <button v-if="reqModal.mode === 'approve'" class="btn btn-primary"
                :disabled="reqBusy || (reqConflict && !ackSupersede)" @click="submitDecision">
          {{ reqBusy ? 'Memproses…' : 'Setujui' }}
        </button>
        <button v-else class="btn btn-danger"
                :disabled="reqBusy || !reqNote.trim()" @click="submitDecision">
          {{ reqBusy ? 'Memproses…' : 'Tolak' }}
        </button>
      </div>
    </Modal>

    <!-- Modal Catatan (v2.73.0) -->
    <Modal v-if="remarkTarget" :title="'Catatan Kendaraan — ' + remarkTarget.nopol" @close="remarkTarget = null">
      <p class="muted" style="font-size:12px;margin-top:2px;">Catatan GA untuk <b>{{ remarkTarget.driver_name }}</b> — dibaca di laporan PDF cross-check.</p>
      <textarea class="textarea" v-model="remarkText" rows="4" placeholder="cth: kaca depan retak, tarik periksa bengkel…" style="margin-bottom:10px;"></textarea>
      <div class="row" style="justify-content:flex-end;gap:6px;">
        <button class="btn" @click="remarkTarget = null">Batal</button>
        <button class="btn btn-primary" :disabled="busy || !remarkText.trim()" @click="saveRemark">{{ busy ? 'Menyimpan…' : 'Simpan' }}</button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
.row-actions { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
</style>
