<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { csvLine, downloadCsv } from '../utils/csv.js'
import { useAuthStore } from '../stores/auth'
import Modal from '../components/Modal.vue'
import StatCard from '../components/StatCard.vue'
import PageHeader from '../components/PageHeader.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import FormField from '../components/FormField.vue'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import LoadingState from '../components/LoadingState.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import RowMenu from '../components/RowMenu.vue'
import Icon from '../components/Icon.vue'

const auth = useAuthStore()
const users = ref([])
const loading = ref(true)
const err = ref('')

// Search & Filter
const search = ref('')
const filterRole = ref('')
const filterStatus = ref('')
const filterBranch = ref('')

// Bulk Actions
const selected = ref([])
const selectAll = ref(false)
const bulkBusy = ref(false)

// Modals
const showForm = ref(false)
const showResetPin = ref(false)
const showAuditLog = ref(false)
const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)
const showBulkConfirm = ref(false)
const showBulkResetPin = ref(false)

const form = ref({ username: '', full_name: '', role: 'ga', pin: '', team_name: '', branch_code: '', is_active: true })
const resetPinData = ref({ username: '', pin: '' })
const auditLogUser = ref(null)
const auditLogs = ref([])
const auditLoading = ref(false)
const auditError = ref('')
const bulkAction = ref('')
const bulkResetPinValue = ref('')

const busy = ref(false)
const msg = ref('')
const noticeTone = ref('')
function setNotice(text, tone) {
  msg.value = text
  noticeTone.value = tone
}

const ROLES = [
  ['admin', 'Admin'], ['ga', 'GA Officer'], ['finance', 'Finance'],
  ['marketing', 'Marketing'], ['chief_driver', 'Chief Driver'], ['ob', 'OB'],
  ['security', 'Security'],
  ['receptionist', 'Receptionist'], ['traineer', 'Traineer'], ['ga_hr', 'GA HR'],
  ['content_creator', 'Content Creator'],
  ['driver', 'Driver'],
  ['it_sby', 'IT Surabaya'],
  ['it_hu', 'IT Jakarta HO'],
  ['it_jkt2', 'IT Jakarta 2'],
  ['it_bdg', 'IT Bandung'],
  ['it_smg', 'IT Semarang'],
  ['it_mlg', 'IT Malang'],
  ['it_mdn', 'IT Medan'],
  ['it_bjm', 'IT Banjarmasin'],
  ['it_plm', 'IT Palembang'],
  ['it_lpg', 'IT Lampung'],
]
const roleLabel = (r) => (ROLES.find((x) => x[0] === r) || [r, r])[1]

// v2.78.0: akun driver kini terikat ke profil driver (drivers.user_id).
const isDriverRole = (r) => r === 'driver' || r === 'chief_driver'
const driverProfile = (u) => u?.driver_profile || null

const branches = ref([])
const branchName = (code) => {
  if (!code || !Array.isArray(branches.value)) return code || '—'
  const b = branches.value.find(x => x.code === code)
  return b ? b.name : code
}

// Konvensi username v2.29.7: {divisi}_{cabang} (+ nama bila >1 orang per cabang).
// Helper text di form — contoh saja, tanpa validasi keras.
const DIVISI_TOKEN = {
  ga: 'ga', finance: 'finance', marketing: 'marketing', chief_driver: 'chief_driver',
  ob: 'ob', security: 'security', receptionist: 'receptionist', traineer: 'traineer', ga_hr: 'gahr',
}
const usernameHint = computed(() => {
  const role = form.value.role
  const branch = (form.value.branch_code || auth.user?.branch_code || '').toLowerCase()
  let hint = ''
  if (role === 'admin') {
    hint = 'Admin Pusat: biarkan \u201cadmin\u201d · Admin cabang: admin_kode (mis. admin_mlg) — terkunci ke cabang itu'
  } else if (role === 'driver') {
    hint = 'Driver: username = nama driver (huruf kecil), mis. akhad — dibuat otomatis dari tabel drivers'
  } else if (role.startsWith('it_')) {
    hint = `Username biasanya mengikuti role — contoh: ${role}`
  } else {
    const token = DIVISI_TOKEN[role] || role
    const cab = branch || 'sby'
    hint = `contoh: ${token}_${cab}`
    if (role === 'ob' || role === 'marketing' || role === 'ga' || role === 'finance') {
      hint += ` — bila >1 orang per cabang: ${token}_nama_${cab} (mis. ob_faisol_sby)`
    }
  }
  return (form.value.id ? 'Mengganti username = mengganti nama login. ' : '') + hint
})

// Computed
const filteredUsers = computed(() => {
  return users.value.filter(u => {
    const matchSearch = !search.value || 
      u.username.toLowerCase().includes(search.value.toLowerCase()) ||
      u.full_name.toLowerCase().includes(search.value.toLowerCase())
    const matchRole = !filterRole.value || u.role === filterRole.value
    const matchStatus = filterStatus.value === '' || 
      (filterStatus.value === 'active' && u.is_active) ||
      (filterStatus.value === 'inactive' && !u.is_active)
    const matchBranch = !filterBranch.value || (u.branch_code || '') === filterBranch.value
    return matchSearch && matchRole && matchStatus && matchBranch
  })
})

// v2.129.0 — daftar user bisa ratusan (74 saat ini); tampilkan 20 per halaman
// agar tabel tidak menjadi sangat panjang. Pencarian/CSV tetap memakai seluruh
// hasil filter (filteredUsers), bukan hanya halaman yang terlihat.
const PER_PAGE = 20
const page = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(filteredUsers.value.length / PER_PAGE)))
const pagedUsers = computed(() => filteredUsers.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE))
watch([search, filterRole, filterStatus, filterBranch], () => { page.value = 1 })
// Setelah data menyusut (mis. akun dinonaktifkan), jangan biarkan halaman basi.
watch(pageCount, (n) => { if (page.value > n) page.value = n })

const COLUMNS = [
  { key: 'select', label: 'Pilih', srOnly: true, width: '40px' },
  { key: 'user', label: 'User (nama & login)' },
  { key: 'role', label: 'Role' },
  { key: 'team', label: 'Tim' },
  { key: 'branch', label: 'Cabang' },
  { key: 'driver', label: 'Driver & Kendaraan' },
  { key: 'status', label: 'Status' },
  { key: 'last', label: 'Terakhir Login' },
  { key: 'actions', label: 'Aksi', width: '140px' },
]
const hasActiveFilter = computed(() =>
  !!search.value || !!filterRole.value || !!filterStatus.value || !!filterBranch.value)
function resetFilters() {
  search.value = ''; filterRole.value = ''; filterStatus.value = ''; filterBranch.value = ''
}

const stats = computed(() => {
  const total = users.value.length
  const active = users.value.filter(u => u.is_active).length
  const inactive = total - active
  const byRole = {}
  ROLES.forEach(r => { byRole[r[0]] = users.value.filter(u => u.role === r[0]).length })
  return { total, active, inactive, byRole }
})

const selectedUsers = computed(() => users.value.filter(u => selected.value.includes(u.id)))
const selectedCount = computed(() => selected.value.length)

// Methods
async function load() {
  loading.value = true; err.value = ''
  try {
    const [u, b] = await Promise.all([
      api('/api/users'),
      api('/api/branches').catch(() => [])
    ])
    users.value = u || []
    branches.value = (b && b.branches) ? b.branches : (Array.isArray(b) ? b : [])
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

function toggleSelectAll() {
  if (selectAll.value) {
    selected.value = filteredUsers.value.map(u => u.id)
  } else {
    selected.value = []
  }
}

function toggleSelect(id) {
  const idx = selected.value.indexOf(id)
  if (idx >= 0) selected.value.splice(idx, 1)
  else selected.value.push(id)
  selectAll.value = selected.value.length === filteredUsers.value.length
}

function openForm(u) {
  form.value = u ? { 
    id: u.id, username: u.username, full_name: u.full_name, role: u.role, 
    pin: '', team_name: u.team_name || '', branch_code: u.branch_code || '', 
    manager_username: u.manager_username || '', 
    is_active: !!u.is_active 
  } : { id: null, username: '', full_name: '', role: 'ga', pin: '', team_name: '', branch_code: auth.user?.branch_code || '', manager_username: '', is_active: true }
  showForm.value = true
}

async function save() {
  busy.value = true; msg.value = ''
  try {
    const body = { ...form.value }
    if (!body.pin) delete body.pin
    if (!body.id) delete body.id
    delete body.driver_profile
    const r = await api('/api/users/sync', { method: 'POST', body })
    msg.value = (r?.msg || 'User berhasil disimpan'); noticeTone.value = 'success'
    showForm.value = false; load()
  } catch (e) { msg.value = e.message; noticeTone.value = 'error' }
  finally { busy.value = false }
}

function openResetPin(u) {
  resetPinData.value = { username: u.username, pin: '' }
  showResetPin.value = true
}

async function doResetPin() {
  busy.value = true; msg.value = ''
  try {
    await api('/api/users/reset-pin', {
      method: 'POST',
      body: { username: resetPinData.value.username, new_pin: resetPinData.value.pin },
    })
    msg.value = 'PIN berhasil direset'; noticeTone.value = 'success'
    showResetPin.value = false; load()
  } catch (e) { msg.value = e.message; noticeTone.value = 'error' }
  finally { busy.value = false }
}

async function deactivateUser(u) {
  const ok = await ask(
    `Nonaktifkan user ${u.username} (${u.full_name})? User tidak bisa login sampai diaktifkan kembali.`,
    { title: 'Nonaktifkan user', confirmText: 'Ya, nonaktifkan', danger: true },
  )
  if (!ok) return
  busy.value = true; msg.value = ''
  try {
    await api('/api/users/sync', { method: 'POST', body: {
      username: u.username, full_name: u.full_name,
      role: u.role, is_active: false, team_name: u.team_name || '',
    }})
    setNotice('User dinonaktifkan', 'success')
    load()
  } catch (e) { setNotice(e.message, 'error') }
  finally { busy.value = false }
}

async function toggleUser(u) {
  busy.value = true; msg.value = ''
  try {
    await api('/api/users/sync', { method: 'POST', body: { 
      username: u.username, full_name: u.full_name, role: u.role, 
      is_active: !u.is_active, team_name: u.team_name || '' 
    }})
    msg.value = `User ${u.username} ${u.is_active ? 'dinonaktifkan' : 'diaktifkan'}`; noticeTone.value = 'success'
    load()
  } catch (e) { msg.value = e.message; noticeTone.value = 'error' }
  finally { busy.value = false }
}

async function loadAuditLog() {
  const u = auditLogUser.value
  if (!u) return
  auditLoading.value = true
  auditError.value = ''
  try {
    auditLogs.value = await api('/api/audit-logs', {
      params: { user_name: u.username, limit: 50 },
    }) || []
  } catch (e) {
    auditLogs.value = []
    auditError.value = e.message || 'Gagal memuat riwayat audit.'
  } finally { auditLoading.value = false }
}

function openAuditLog(u) {
  auditLogUser.value = u
  showAuditLog.value = true
  loadAuditLog()
}

// Bulk Actions
function openBulkAction(action) {
  if (!selectedCount.value) { msg.value = 'Pilih user terlebih dahulu'; noticeTone.value = 'info'; return }
  bulkAction.value = action
  showBulkConfirm.value = true
}

async function doBulkAction() {
  bulkBusy.value = true; msg.value = ''
  try {
    const promises = selectedUsers.value.map(u => {
      if (bulkAction.value === 'activate') {
        return api('/api/users/sync', { method: 'POST', body: { 
          username: u.username, full_name: u.full_name, role: u.role, is_active: true, team_name: u.team_name || '' 
        }})
      } else if (bulkAction.value === 'deactivate') {
        return api('/api/users/sync', { method: 'POST', body: { 
          username: u.username, full_name: u.full_name, role: u.role, is_active: false, team_name: u.team_name || '' 
        }})
      }
    })
    await Promise.all(promises)
    msg.value = `${selectedCount.value} user berhasil diproses`; noticeTone.value = 'success'
    selected.value = []; selectAll.value = false
    showBulkConfirm.value = false; load()
  } catch (e) { msg.value = e.message; noticeTone.value = 'error' }
  finally { bulkBusy.value = false }
}

function openBulkResetPin() {
  if (!selectedCount.value) { msg.value = 'Pilih user terlebih dahulu'; noticeTone.value = 'info'; return }
  bulkResetPinValue.value = ''
  showBulkResetPin.value = true
}

async function doBulkResetPin() {
  bulkBusy.value = true; msg.value = ''
  try {
    const promises = selectedUsers.value.map(u => 
      api('/api/users/reset-pin', { method: 'POST', body: { username: u.username, new_pin: bulkResetPinValue.value } })
    )
    await Promise.all(promises)
    msg.value = `PIN ${selectedCount.value} user berhasil direset`; noticeTone.value = 'success'
    selected.value = []; selectAll.value = false
    showBulkResetPin.value = false; load()
  } catch (e) { msg.value = e.message; noticeTone.value = 'error' }
  finally { bulkBusy.value = false }
}

// Export
function exportCsv() {
  const headers = ['Username', 'Nama Lengkap', 'Role', 'Tim', 'Branch', 'Status', 'Terakhir Login']
  const rows = filteredUsers.value.map(u => [
    u.username, u.full_name, roleLabel(u.role), u.team_name || '-', u.branch_code || '-', 
    u.is_active ? 'Aktif' : 'Nonaktif', u.last_login || '-'
  ])
  // v2.113.2: escaping CSV bersama — nama dengan tanda kutip tidak lagi
  // merusak kolom (sebelumnya semua sel dibungkus kutip tanpa escape).
  const lines = [csvLine(headers), ...rows.map(csvLine)]
  downloadCsv(`users_${new Date().toISOString().slice(0, 10)}.csv`, lines)
}

onMounted(load)
</script>

<template>
  <div>
    <!-- Header -->
    <PageHeader icon="users" title="Manajemen User"
                subtitle="Khusus Admin — pengelolaan akun & hak akses per peran (ISO/IEC 27001 · A.8.2)">
      <button class="btn btn-primary" @click="openForm(null)">
        <Icon name="plus" :size="16" /> Tambah User
      </button>
      <button class="btn" @click="exportCsv" title="Ekspor daftar user ke CSV">
        <Icon name="download" :size="16" /> Ekspor CSV
      </button>
    </PageHeader>

    <!-- Statistics -->
    <div class="stat-grid user-stats" style="margin-bottom:16px;">
      <StatCard icon="users" label="Total User" :value="stats.total" color="#2563eb" />
      <StatCard icon="check-circle" label="Aktif" :value="stats.active" color="#059669" />
      <StatCard icon="alert-triangle" label="Nonaktif" :value="stats.inactive" color="#dc2626" />
      <StatCard icon="shield" label="Admin" :value="stats.byRole.admin || 0" color="#7c3aed" />
      <StatCard icon="id-card" label="GA" :value="stats.byRole.ga || 0" color="#0891b2" />
      <StatCard icon="credit-card" label="Finance" :value="stats.byRole.finance || 0" color="#d97706" />
    </div>

    <!-- Search & Filter -->
    <FilterBar :result-count="filteredUsers.length" unit="user" :show-reset="hasActiveFilter"
               @reset="resetFilters">
      <label class="filter-field" style="flex:1;min-width:200px;">
        <span class="filter-label">Cari user</span>
        <input class="input" v-model="search" placeholder="Username atau nama…" />
      </label>
      <label class="filter-field" style="min-width:150px;">
        <span class="filter-label">Role</span>
        <select class="select" v-model="filterRole">
          <option value="">Semua role</option>
          <option v-for="r in ROLES" :key="r[0]" :value="r[0]">{{ r[1] }}</option>
        </select>
      </label>
      <label class="filter-field" style="min-width:130px;">
        <span class="filter-label">Status</span>
        <select class="select" v-model="filterStatus">
          <option value="">Semua status</option>
          <option value="active">Aktif</option>
          <option value="inactive">Nonaktif</option>
        </select>
      </label>
      <label v-if="branches.length" class="filter-field" style="min-width:150px;">
        <span class="filter-label">Cabang</span>
        <select class="select" v-model="filterBranch">
          <option value="">Semua cabang</option>
          <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }}</option>
        </select>
      </label>
      <template #meta>
        <button class="btn btn-sm" type="button" :disabled="!filteredUsers.length"
                @click="selectAll = !selectAll; toggleSelectAll()">
          {{ selectAll ? 'Batal pilih semua' : 'Pilih semua' }}
        </button>
      </template>
    </FilterBar>

    <!-- Bulk Actions -->
    <div v-if="selectedCount" class="card card-pad" style="margin-bottom:16px;background:var(--info-bg, #eff6ff);">
      <div class="row" style="gap:8px;align-items:center;flex-wrap:wrap;">
        <span class="badge badge-blue">{{ selectedCount }} dipilih</span>
        <button class="btn btn-sm" @click="openBulkAction('activate')">
          <Icon name="check-circle" :size="14" /> Aktifkan
        </button>
        <button class="btn btn-sm" @click="openBulkAction('deactivate')">
          <Icon name="power" :size="14" /> Nonaktifkan
        </button>
        <button class="btn btn-sm" @click="openBulkResetPin">
          <Icon name="key" :size="14" /> Reset PIN
        </button>
        <button class="btn btn-sm" style="margin-left:auto;"
                @click="selected = []; selectAll = false">
          <Icon name="x" :size="14" /> Batal pilih
        </button>
      </div>
    </div>

    <!-- Message -->
    <div v-if="msg" class="alert" :class="`alert-${noticeTone || 'info'}`"
         style="margin-bottom:16px;" role="status" aria-live="polite">
      {{ msg }}
    </div>

    <!-- User Table -->
    <div class="card">
      <DataTable :columns="COLUMNS" :rows="pagedUsers" row-key="id"
                 :loading="loading" :error="err" loading-label="Memuat daftar user…"
                 :page="page" :page-count="pageCount" :total="filteredUsers.length" unit="user"
                 :row-class="(u) => (u.is_active ? '' : 'row-inactive')"
                 caption="Daftar akun pengguna"
                 @retry="load" @update:page="page = $event">
        <template #cell-select="{ row: u }">
          <input type="checkbox" :checked="selected.includes(u.id)" :aria-label="`Pilih ${u.username}`"
                 @change="toggleSelect(u.id)" />
        </template>
        <template #cell-user="{ row: u }">
          <b>{{ u.full_name }}</b><div class="muted" style="font-size:11px;">{{ u.username }}</div>
        </template>
        <template #cell-role="{ row: u }">
          <StatusBadge tone="accent" :label="roleLabel(u.role)" />
        </template>
        <template #cell-team="{ row: u }">{{ u.team_name || '—' }}</template>
        <template #cell-branch="{ row: u }">
          <StatusBadge v-if="u.branch_code" tone="info" :label="branchName(u.branch_code)" />
          <span v-else class="muted">—</span>
        </template>
        <template #cell-driver="{ row: u }">
          <template v-if="isDriverRole(u.role)">
            <template v-if="driverProfile(u)">
              <b>{{ driverProfile(u).nopol || 'Tanpa kendaraan' }}</b>
              <div class="muted" style="font-size:11px;">
                {{ driverProfile(u).vehicle_type || 'Tanpa tipe' }} ·
                <Icon name="link" :size="11" /> terhubung
              </div>
            </template>
            <StatusBadge v-else tone="danger" label="Belum terhubung"
                         title="Simpan ulang akun ini agar profil driver dibuat otomatis" />
          </template>
          <span v-else class="muted">—</span>
        </template>
        <template #cell-status="{ row: u }">
          <StatusBadge :tone="u.is_active ? 'success' : 'danger'" dot
                       :label="u.is_active ? 'Aktif' : 'Nonaktif'" />
        </template>
        <template #cell-last="{ row: u }">
          <span class="muted tnum" style="font-size:12px;">
            {{ u.last_login ? new Date(u.last_login).toLocaleString('id-ID') : '—' }}
          </span>
        </template>
        <template #cell-actions="{ row: u }">
          <span class="row-actions">
            <button class="btn btn-sm" :disabled="busy" @click="openForm(u)">Ubah</button>
            <button class="btn btn-sm" :disabled="busy" @click="openResetPin(u)">Reset PIN</button>
            <RowMenu label="Aksi lain user">
              <button class="row-menu-item" type="button" @click="openAuditLog(u)">
                <Icon name="history" :size="14" /> Riwayat audit
              </button>
              <button v-if="u.is_active" class="row-menu-item danger" type="button"
                      :disabled="busy" @click="deactivateUser(u)">
                <Icon name="power" :size="14" /> Nonaktifkan user
              </button>
              <button v-else class="row-menu-item" type="button" :disabled="busy" @click="toggleUser(u)">
                <Icon name="check-circle" :size="14" /> Aktifkan user
              </button>
            </RowMenu>
          </span>
        </template>
        <template #empty>
          <EmptyState icon="users" message="Tidak ada user ditemukan"
                      hint="Ubah kata pencarian atau reset filter untuk melihat akun lain." />
        </template>
        <template #footer>
          Centang beberapa baris untuk aksi massal (aktifkan, nonaktifkan, reset PIN).
        </template>
      </DataTable>
    </div>

    <!-- Modal: Add/Edit User -->
    <Modal v-if="showForm" :title="form.username ? 'Ubah user' : 'Tambah user'" @close="showForm = false">
      <div class="form-grid">
        <FormField label="Username" required field-id="user-username" :hint="usernameHint">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" v-model="form.username"
                   required placeholder=" huruf kecil, tanpa spasi" />
          </template>
        </FormField>
        <FormField label="Nama Lengkap" required field-id="user-fullname"
                   :hint="isDriverRole(form.role) ? 'Nama ini otomatis menjadi nama driver; username menjadi identitas driver (huruf besar).' : ''">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" v-model="form.full_name" required />
          </template>
        </FormField>
        <FormField label="Role" required field-id="user-role">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="form.role"><option v-for="r in ROLES" :key="r[0]" :value="r[0]">{{ r[1] }}</option></select>
          </template>
        </FormField>
        <FormField :label="`PIN ${form.username && !form.pin ? '(kosong = tidak diubah)' : '(wajib untuk akun baru)'}`"
                   field-id="user-pin"
                   :error="form.pin && form.pin.length < 6 ? 'PIN harus 6 digit' : ''">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" v-model="form.pin"
                   maxlength="6" inputmode="numeric" placeholder="6 digit, bukan 123456" />
          </template>
        </FormField>
        <FormField label="Tim Marketing" field-id="user-team">
          <template #default="{ id }">
            <input :id="id" class="input" v-model="form.team_name" placeholder="mis. Tim Yusie" />
          </template>
        </FormField>
        <FormField label="Cabang" field-id="user-branch">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="form.branch_code">
              <option value="">Pusat</option>
              <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }}</option>
            </select>
          </template>
        </FormField>
        <FormField label="Atasan (ACC berjenjang)" field-id="user-manager"
                   hint="Kosong = atasan default (driver → Chief Driver, OB → GA HR)">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" v-model="form.manager_username"
                   placeholder="kosong = atasan default role" />
          </template>
        </FormField>
        <FormField label="Status" field-id="user-active">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="form.is_active"><option :value="true">Aktif</option><option :value="false">Nonaktif</option></select>
          </template>
        </FormField>
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="showForm = false">Batal</button>
        <button class="btn btn-primary"
                :disabled="busy || !form.username || !form.full_name || (!!form.pin && form.pin.length !== 6)"
                @click="save">
          <Icon name="save" :size="16" /> Simpan
        </button>
      </div>
    </Modal>

    <!-- Modal: Reset PIN -->
    <Modal v-if="showResetPin" title="Reset PIN" @close="showResetPin = false">
      <p class="muted" style="font-size:12px;margin-bottom:10px;">
        User: <b style="color:var(--text);">{{ resetPinData.username }}</b>
      </p>
      <FormField label="PIN baru (6 digit)" field-id="reset-pin">
        <template #default="{ id }">
          <input :id="id" class="input" v-model="resetPinData.pin" maxlength="6"
                 inputmode="numeric" placeholder="6 digit, bukan 123456" />
        </template>
      </FormField>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="showResetPin = false">Batal</button>
        <button class="btn btn-primary" :disabled="busy || resetPinData.pin.length !== 6"
                @click="doResetPin">
          <Icon name="key" :size="16" /> Reset PIN
        </button>
      </div>
    </Modal>

    <!-- Modal: Bulk Action Confirm -->
    <Modal v-if="showBulkConfirm" :title="bulkAction === 'activate' ? 'Aktifkan user' : 'Nonaktifkan user'" @close="showBulkConfirm = false">
      <p style="margin:0 0 12px;">Yakin ingin {{ bulkAction === 'activate' ? 'mengaktifkan' : 'menonaktifkan' }} <b>{{ selectedCount }} user</b>?</p>
      <ul style="margin:0 0 12px;padding-left:18px;font-size:13px;">
        <li v-for="u in selectedUsers.slice(0, 10)" :key="u.id">{{ u.username }} — {{ u.full_name }}</li>
        <li v-if="selectedCount > 10" class="muted">...dan {{ selectedCount - 10 }} lainnya</li>
      </ul>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="showBulkConfirm = false">Batal</button>
        <button class="btn" :class="bulkAction === 'activate' ? 'btn-primary' : 'btn-danger'" :disabled="bulkBusy" @click="doBulkAction">Konfirmasi</button>
      </div>
    </Modal>

    <!-- Modal: Bulk Reset PIN -->
    <Modal v-if="showBulkResetPin" title="Reset PIN massal" @close="showBulkResetPin = false">
      <p style="margin:0 0 12px;">Reset PIN <b>{{ selectedCount }} user</b> ke PIN yang sama.</p>
      <FormField label="PIN baru (6 digit)" field-id="bulk-reset-pin">
        <template #default="{ id }">
          <input :id="id" class="input" v-model="bulkResetPinValue" maxlength="6"
                 inputmode="numeric" placeholder="6 digit, bukan 123456" />
        </template>
      </FormField>
      <div class="row" style="justify-content:flex-end;margin-top:12px;gap:8px;">
        <button class="btn" @click="showBulkResetPin = false">Batal</button>
        <button class="btn btn-primary" :disabled="bulkBusy || bulkResetPinValue.length !== 6"
                @click="doBulkResetPin">
          <Icon name="key" :size="16" /> Reset semua
        </button>
      </div>
    </Modal>

    <!-- Modal: Audit Log -->
    <Modal v-if="showAuditLog" :title="'Riwayat audit — ' + (auditLogUser?.username || '')"
           @close="showAuditLog = false" wide>
      <LoadingState v-if="auditLoading" :rows="3" label="Memuat riwayat audit…" />
      <ErrorState v-else-if="auditError" :message="auditError" @retry="loadAuditLog" />
      <EmptyState v-else-if="!auditLogs.length" icon="history"
                  message="Belum ada aktivitas" hint="Aksi user ini akan tercatat di sini." />
      <div v-else class="table-wrap" style="max-height:400px;overflow-y:auto;">
        <table class="tbl" style="font-size:12px;">
          <caption class="sr-only">Riwayat audit aktivitas user</caption>
          <thead><tr><th scope="col">Waktu</th><th scope="col">Aksi</th><th scope="col">Detail</th></tr></thead>
          <tbody>
            <tr v-for="log in auditLogs" :key="log.id">
              <td class="muted tnum" style="white-space:nowrap;">
                {{ new Date(log.created_at).toLocaleString('id-ID') }}
              </td>
              <td><span class="badge badge-blue">{{ log.action }}</span></td>
              <td style="font-size:11px;max-width:300px;overflow:hidden;text-overflow:ellipsis;">
                {{ log.new_data ? JSON.stringify(log.new_data) : '—' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
.row-actions { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
/* Enam kartu: tiga kolom di layar lebar agar tidak menyisakan satu kartu
   menggantung di baris kedua. */
.user-stats { grid-template-columns: repeat(3, minmax(160px, 1fr)); }
@media (max-width: 900px) {
  .user-stats { grid-template-columns: repeat(2, minmax(150px, 1fr)); }
}
@media (max-width: 520px) {
  .user-stats { grid-template-columns: 1fr; }
}
</style>
