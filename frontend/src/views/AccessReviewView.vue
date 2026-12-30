<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import Modal from '../components/Modal.vue'
import StatCard from '../components/StatCard.vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'

const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgType = ref('success')
function flashMsg(text, type = 'success') { msg.value = text; msgType.value = type }
const busy = ref(false)

const data = ref(null)      // { users, summary, review, stale_days }
const search = ref('')
const filterStatus = ref('')
const filterRole = ref('')
const filterBranch = ref('')

const showDeactivate = ref(null)   // user yang akan dinonaktifkan
const branches = ref([])

const ACCOUNT_TONE = {
  ok: 'success', stale: 'warning', never_login: 'danger', inactive: 'neutral',
}
const ACCOUNT_ICON = {
  ok: '', stale: '', never_login: '', inactive: '',
}
const ACCOUNT_LABEL = {
  ok: 'OK', stale: 'Basi', never_login: 'Belum Login', inactive: 'Nonaktif',
}
const COLUMNS = [
  { key: 'user', label: 'User' },
  { key: 'role', label: 'Role' },
  { key: 'branch', label: 'Cabang' },
  { key: 'status', label: 'Status Akun' },
  { key: 'last', label: 'Terakhir Login' },
  { key: 'actions', label: 'Aksi', width: '120px' },
]

const ROLES = [
  ['admin', ' Admin'], ['ga', ' GA'], ['finance', ' Finance'],
  ['marketing', ' Marketing'], ['chief_driver', ' Chief Driver'], ['ob', ' OB'],
  ['security', ' Security'],
  ['receptionist', ' Receptionist'], ['traineer', ' Traineer'], ['ga_hr', '⏰ GA HR'],
  ['content_creator', ' Content Creator'],
  ['driver', ' Driver'],
]
const branchName = (code) => {
  if (!code) return '—'
  const b = branches.value.find((x) => x.code === code)
  return b ? b.name : code
}

const summary = computed(() => data.value?.summary || { total: 0, active: 0, inactive: 0, ok: 0, stale: 0, never_login: 0 })
const review = computed(() => data.value?.review || { last_at: '', last_by: '' })
const staleDays = computed(() => data.value?.stale_days ?? 90)
const reviewDue = computed(() => {
  // Review triwulanan (90 hari) — belum pernah / lewat → due
  if (!review.value.last_at) return true
  const t = new Date(review.value.last_at.replace(' ', 'T'))
  return (Date.now() - t.getTime()) > 90 * 86400000
})

const filteredUsers = computed(() => {
  const q = search.value.toLowerCase()
  return (data.value?.users || []).filter((u) => {
    if (q && !u.username.toLowerCase().includes(q) && !(u.full_name || '').toLowerCase().includes(q)) return false
    if (filterStatus.value && u.account_status !== filterStatus.value) return false
    if (filterRole.value && u.role !== filterRole.value) return false
    if (filterBranch.value && (u.branch_code || '') !== filterBranch.value) return false
    return true
  })
})

// v2.129.0 — tabel review akses bisa memuat seluruh akun (74 saat ini);
// tampilkan 20 per halaman agar tidak menjadi daftar sangat panjang.
const PER_PAGE = 20
const page = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(filteredUsers.value.length / PER_PAGE)))
const pagedUsers = computed(() => filteredUsers.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE))
watch([search, filterStatus, filterRole, filterBranch], () => { page.value = 1 })
watch(pageCount, (n) => { if (page.value > n) page.value = n })

const hasActiveFilter = computed(() =>
  !!search.value || !!filterStatus.value || !!filterRole.value || !!filterBranch.value)
function resetFilters() {
  search.value = ''; filterStatus.value = ''; filterRole.value = ''; filterBranch.value = ''
}

async function load() {
  loading.value = true; err.value = ''
  try {
    const [d, b] = await Promise.all([
      api('/api/admin/access-review'),
      api('/api/branches').catch(() => ({ branches: [] })),
    ])
    data.value = d
    branches.value = (b && b.branches) ? b.branches : []
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

async function completeReview() {
  busy.value = true; msg.value = ''
  try {
    const d = await api('/api/admin/access-review/complete', { method: 'POST' })
    flashMsg(d.msg || 'Review ditandai selesai')
    await load()
  } catch (e) { flashMsg(e.message, 'error') }
  finally { busy.value = false }
}

function exportCsv() {
  window.location.href = '/api/admin/access-review/export'
}

function fmtLast(u) {
  if (!u.last_login) return '—'
  return new Date(u.last_login).toLocaleString('id-ID')
}

function openDeactivate(u) { showDeactivate.value = u }

async function doDeactivate() {
  const u = showDeactivate.value
  if (!u) return
  busy.value = true; msg.value = ''
  try {
    await api('/api/users/sync', {
      method: 'POST',
      body: { username: u.username, full_name: u.full_name, role: u.role, is_active: false, team_name: u.team_name || '' },
    })
    flashMsg(`Akun ${u.username} dinonaktifkan (A.8.3)`)
    showDeactivate.value = null
    await load()
  } catch (e) { flashMsg(e.message, 'error') }
  finally { busy.value = false }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader icon="id-card" title="Review Akses" subtitle="Tinjau akun, status login, dan hak akses.">
      <span v-if="reviewDue" class="badge badge-red">REVIEW TERLAMBAT</span>
      <button class="btn" :disabled="busy" @click="exportCsv" title="Unduh CSV untuk arsip triwulanan">Export CSV</button>
      <button class="btn btn-primary" :disabled="busy" @click="completeReview">✔ Tandai Review Selesai</button>
    </PageHeader>
    <SectionCard icon="pin" title="Review triwulanan (ISO/IEC 27001)"
                 :description="`Akun Basi = tidak login > ${staleDays} hari · Belum Login = aktif tapi belum pernah masuk.`">
      <p v-if="review.last_at" class="muted" style="font-size:11px;margin:0;">
        Review terakhir: <b>{{ review.last_by || '—' }}</b> · {{ review.last_at }}
      </p>
      <p v-else class="muted" style="font-size:11px;margin:0;">Belum pernah ada review tercatat.</p>
      <p class="muted" style="font-size:11px;margin:6px 0 0;">
        Acuan: ISO/IEC 27001 A.5.15 · A.8.2 · A.8.3.
      </p>
    </SectionCard>

    <div v-if="msg" class="alert" :class="msgType === 'error' ? 'alert-error' : 'alert-success'"
         style="margin-bottom:16px;" role="status" aria-live="polite">{{ msg }}</div>

    <div class="stat-grid" style="margin-bottom:16px;">
      <StatCard icon="users" label="Total User" :value="summary.total" color="#2563eb" />
      <StatCard icon="check-circle" label="Aktif" :value="summary.active" color="#059669" />
      <StatCard icon="info" label="Nonaktif" :value="summary.inactive" color="#64748b" />
      <StatCard icon="check-circle" label="OK" :value="summary.ok" color="#16a34a" />
      <StatCard icon="clock" label="Basi (>{{ staleDays }} hr)" :value="summary.stale" color="#d97706" />
      <StatCard icon="alert-triangle" label="Belum Login" :value="summary.never_login" color="#dc2626" />
    </div>

    <FilterBar :result-count="filteredUsers.length" unit="akun" :show-reset="hasActiveFilter"
               @reset="resetFilters">
      <input class="input" v-model="search" placeholder=" Cari username / nama..."
             aria-label="Cari username atau nama" style="min-width:200px;flex:1;" />
      <select class="select" v-model="filterStatus" aria-label="Filter status akun" style="min-width:150px;">
        <option value="">Semua Status</option>
        <option value="ok">OK</option>
        <option value="stale">Basi</option>
        <option value="never_login">Belum Login</option>
        <option value="inactive">Nonaktif</option>
      </select>
      <select class="select" v-model="filterRole" aria-label="Filter role" style="min-width:140px;">
        <option value="">Semua Role</option>
        <option v-for="r in ROLES" :key="r[0]" :value="r[0]">{{ r[1] }}</option>
      </select>
      <select class="select" v-model="filterBranch" aria-label="Filter cabang"
              style="min-width:150px;" v-if="branches.length">
        <option value="">Semua Cabang</option>
        <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.name }}</option>
      </select>
    </FilterBar>

    <div class="card">
      <DataTable :columns="COLUMNS" :rows="pagedUsers" row-key="id"
                 :loading="loading" :error="err" loading-label="Memuat review akses…"
                 :page="page" :page-count="pageCount" :total="filteredUsers.length" unit="akun"
                 :row-class="(u) => (u.is_active ? '' : 'row-inactive')"
                 caption="Daftar akun dan status review akses"
                 @retry="load" @update:page="page = $event">
        <template #cell-user="{ row: u }">
          <b>{{ u.full_name }}</b><div class="muted" style="font-size:11px;">{{ u.username }}</div>
        </template>
        <template #cell-role="{ row: u }">{{ u.role_label }}</template>
        <template #cell-branch="{ row: u }">
          <StatusBadge v-if="u.branch_code" tone="info" :label="branchName(u.branch_code)" />
          <span v-else class="muted">—</span>
        </template>
        <template #cell-status="{ row: u }">
          <StatusBadge :tone="ACCOUNT_TONE[u.account_status]"
                       :icon="ACCOUNT_ICON[u.account_status]"
                       :label="ACCOUNT_LABEL[u.account_status]" />
        </template>
        <template #cell-last="{ row: u }">
          <span class="muted" style="font-size:12px;">{{ fmtLast(u) }}</span>
        </template>
        <template #cell-actions="{ row: u }">
          <span style="white-space:nowrap;">
            <button v-if="u.is_active && u.account_status !== 'ok'"
                    class="btn btn-sm btn-danger" :disabled="busy"
                    @click="openDeactivate(u)" title="Nonaktifkan akun (A.8.3)">Nonaktifkan</button>
            <span v-else class="muted" style="font-size:11px;">—</span>
          </span>
        </template>
        <template #empty>Tidak ada akun ditemukan.</template>
        <template #footer>
           Akun <b>Basi</b> &amp; <b>Belum Login</b> adalah kandidat pencabutan akses (A.8.3) —
          verifikasi ke pemilik divisi sebelum menonaktifkan.
        </template>
      </DataTable>
    </div>

    <Modal v-if="showDeactivate" :title="' Nonaktifkan ' + (showDeactivate?.username || '')" @close="showDeactivate = null">
      <p style="margin:0 0 12px;">
        Yakin menonaktifkan akun <b>{{ showDeactivate?.username }}</b> ({{ showDeactivate?.full_name }})?<br />
        <span class="muted" style="font-size:12px;">User tidak bisa login lagi sampai diaktifkan Admin.</span>
      </p>
      <div class="row" style="justify-content:flex-end;gap:8px;margin-top:12px;">
        <button class="btn" @click="showDeactivate = null">Batal</button>
        <button class="btn btn-danger" :disabled="busy" @click="doDeactivate">Nonaktifkan</button>
      </div>
    </Modal>
  </div>
</template>

<style scoped>
.row { display: flex; flex-wrap: wrap; }
.grow { flex: 1; min-width: 200px; }
.select { padding: 6px 10px; border: 1px solid var(--border, #e2e8f0); border-radius: 8px; background: var(--card, #fff); color: var(--text, #0f172a); font-size: 13px; }
.input { padding: 6px 10px; border: 1px solid var(--border, #e2e8f0); border-radius: 8px; background: var(--card, #fff); color: var(--text, #0f172a); font-size: 13px; }
</style>
