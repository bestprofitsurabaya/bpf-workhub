<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import Modal from '../components/Modal.vue'
import PageHeader from '../components/PageHeader.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import Icon from '../components/Icon.vue'

const auth = useAuthStore()
const trips = ref([])
const loading = ref(true)
const err = ref('')
const f = ref({ driver: '', date: '', status: 'pending' })
const detail = ref(null)
const detailLoading = ref(false)
const busy = ref(false)
const rejectReason = ref('')
const rejectErr = ref('')
const msg = ref('')
const msgOk = ref(true)

const canVerify = ['ga', 'admin'].includes(auth.role)

function notify(text, ok = true) {
  msg.value = text
  msgOk.value = ok
}

async function load() {
  loading.value = true; err.value = ''
  try {
    const d = await api('/api/trips', { params: { ...f.value } })
    trips.value = d.data || []
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

function resetFilters() {
  f.value = { driver: '', date: '', status: 'pending' }
  load()
}

async function openDetail(id) {
  detailLoading.value = true
  rejectReason.value = ''
  rejectErr.value = ''
  try {
    detail.value = await api('/api/trip-detail/' + id)
  } catch (e) {
    notify(e.message, false)
  } finally {
    detailLoading.value = false
  }
}

async function act(id, action) {
  if (action === 'reject' && !rejectReason.value.trim()) {
    rejectErr.value = 'Alasan penolakan wajib diisi'
    return
  }
  if (action === 'verify') {
    const ok = await ask('Verifikasi log perjalanan ini? Pastikan rute dan kilometer sudah sesuai.', {
      title: 'Verifikasi perjalanan',
      confirmText: 'Ya, verifikasi',
    })
    if (!ok) return
  }
  busy.value = true
  try {
    await api(`/api/trips/${action}/${id}`, {
      method: 'POST',
      body: action === 'reject' ? { reason: rejectReason.value } : { admin_name: auth.user?.full_name || auth.user?.user_name || 'GA Officer' },
    })
    notify(action === 'verify' ? 'Log perjalanan diverifikasi' : 'Log perjalanan ditolak')
    detail.value = null
    rejectReason.value = ''
    rejectErr.value = ''
    load()
  } catch (e) { notify(e.message, false) }
  finally { busy.value = false }
}

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const STATUS = {
  pending: { label: 'Pending', tone: 'warning' },
  verified_ga: { label: 'Terverifikasi GA', tone: 'info' },
  rejected: { label: 'Ditolak', tone: 'danger' },
}
function statusOf(status) {
  return STATUS[status] || STATUS.pending
}

const TRIP_COLUMNS = [
  { key: 'display_id', label: 'ID' },
  { key: 'driver_name', label: 'Driver' },
  { key: 'trip_date', label: 'Tanggal' },
  { key: 'route', label: 'Rute' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: '' },
]

const STOP_COLUMNS = [
  { key: 'no', label: '#', width: '40px' },
  { key: 'lokasi_berangkat', label: 'Dari' },
  { key: 'lokasi_tujuan', label: 'Ke' },
  { key: 'jam', label: 'Jam' },
  { key: 'km', label: 'KM' },
  { key: 'appointment', label: 'Appointment' },
]

onMounted(load)
</script>

<template>
  <div>
    <PageHeader icon="map" title="Log Perjalanan" subtitle="Log perjalanan driver menunggu verifikasi GA" />

    <div v-if="msg" class="alert" :class="msgOk ? 'alert-success' : 'alert-error'"
         style="margin-bottom:16px;" role="status" aria-live="polite">{{ msg }}</div>

    <FilterBar :result-count="trips.length" unit="perjalanan" show-reset @reset="resetFilters">
      <label class="filter-field" style="min-width:180px;">
        <span class="filter-label">Driver</span>
        <input class="input" v-model="f.driver" placeholder="Nama driver" />
      </label>
      <label class="filter-field" style="min-width:150px;">
        <span class="filter-label">Tanggal</span>
        <input class="input" type="date" v-model="f.date" />
      </label>
      <label class="filter-field" style="min-width:170px;">
        <span class="filter-label">Status</span>
        <select class="select" v-model="f.status">
          <option value="">Semua</option>
          <option value="pending">Pending</option>
          <option value="verified_ga">Terverifikasi GA</option>
          <option value="rejected">Ditolak</option>
        </select>
      </label>
      <button class="btn btn-sm" @click="load">Terapkan</button>
    </FilterBar>

    <div class="card">
      <DataTable :columns="TRIP_COLUMNS" :rows="trips" row-key="id"
                 :loading="loading" :error="err" loading-label="Memuat log perjalanan…"
                 caption="Log perjalanan driver" empty-text="Tidak ada data log perjalanan."
                 @retry="load">
        <template #cell-display_id="{ row: t }"><b>{{ t.display_id }}</b></template>
        <template #cell-trip_date="{ row: t }"><span class="tnum">{{ t.trip_date }}</span></template>
        <template #cell-route="{ row: t }">{{ t.total_routes ?? t.total_km ?? '—' }}</template>
        <template #cell-status="{ row: t }">
          <StatusBadge :tone="statusOf(t.status).tone" :label="statusOf(t.status).label" />
        </template>
        <template #cell-actions="{ row: t }">
          <button class="btn btn-sm" @click="openDetail(t.id)">Detail</button>
        </template>
      </DataTable>
    </div>

    <Modal v-if="detail" wide title="Detail Log Perjalanan" @close="detail = null">
      <div class="row" style="margin-bottom:10px;">
        <StatusBadge :tone="statusOf(detail.master?.status).tone" :label="statusOf(detail.master?.status).label" />
        <span class="muted">{{ detail.master?.display_id }}</span>
      </div>
      <p class="muted" style="font-size:12px;margin-bottom:10px;">
        Driver: <b style="color:var(--text);">{{ detail.master?.driver_name }}</b> ·
        Tanggal: <b style="color:var(--text);">{{ detail.master?.trip_date }}</b> ·
        KM: <span class="tnum">{{ detail.master?.km_awal }} → {{ detail.master?.km_akhir }}</span>
      </p>
      <DataTable :columns="STOP_COLUMNS" :rows="detail.details || []"
                 :loading="detailLoading" loading-label="Memuat rincian…"
                 caption="Rincian stop perjalanan" empty-text="Tidak ada rincian perjalanan.">
        <template #cell-no="{ index }"><span class="tnum">{{ index + 1 }}</span></template>
        <template #cell-jam="{ row: d }">
          <span class="tnum">{{ d.pukul_berangkat }} – {{ d.pukul_tujuan }}</span>
        </template>
        <template #cell-km="{ row: d }">
          <span class="tnum">{{ d.km_berangkat }} → {{ d.km_tujuan }}</span>
        </template>
        <template #cell-appointment="{ row: d }">
          <StatusBadge v-if="d.appointment_display" tone="accent"
                       :label="`${d.appointment_display} · ${d.appointment_nasabah}`" />
        </template>
      </DataTable>

      <div v-if="rejectErr" class="alert alert-error" role="status"
           style="margin:12px 0 0;font-size:12px;">{{ rejectErr }}</div>

      <div v-if="canVerify && detail.master?.status === 'pending'" class="row" style="margin-top:14px;align-items:center;">
        <button class="btn btn-primary" :disabled="busy" @click="act(detail.master.id, 'verify')">
          <Icon name="check-circle" :size="14" /> Verifikasi
        </button>
        <input class="input grow" v-model="rejectReason" placeholder="Alasan penolakan (wajib)"
               @input="rejectErr = ''" />
        <button class="btn btn-danger" :disabled="busy" @click="act(detail.master.id, 'reject')">
          <Icon name="x" :size="14" /> Tolak
        </button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
</style>
