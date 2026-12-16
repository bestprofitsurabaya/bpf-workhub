<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import Modal from '../components/Modal.vue'
import StatCard from '../components/StatCard.vue'
import PageHeader from '../components/PageHeader.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import LoadingState from '../components/LoadingState.vue'
import EmptyState from '../components/EmptyState.vue'
import Icon from '../components/Icon.vue'
import { formatDateTime } from '../utils/format.js'
import { useStepupStore } from '../stores/stepup'

// v2.121.0 — ACC menggerakkan dokumen menuju pencairan, jadi keputusan
// atasan kini meminta PIN ulang (step-up) seperti aksi uang lainnya.
const stepup = useStepupStore()

// v2.36.0 — Approval Berjenjang: antrean ACC atasan (Chief Driver → GA,
// GA HR → Admin). Daftar hanya pengajuan yang langkah aktifnya milik sesi
// (atau semua utk Admin) — sudah difilter backend.

const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgOk = ref(true)
const busy = ref(false)

function notify(text, ok = true) {
  msg.value = text
  msgOk.value = ok
}

const items = ref([])          // baris approval_requests dari /api/approvals
const decideFor = ref(null)    // item yang sedang diputus
const note = ref('')
const noteError = ref('')

const ROLE_LABEL = {
  chief_driver: 'Chief Driver',
  ga: 'GA',
  ga_hr: 'GA HR',
  admin: 'Admin',
  driver: 'Driver',
  marketing: 'Marketing',
}
const roleLabel = (role) => ROLE_LABEL[role] || role || '—'

const DOC_LABEL = {
  cash: 'Kasbon', bbm: 'Klaim BBM',
  overtime_driver: 'Overtime Driver', overtime_ob: 'Overtime OB/Security',
}
const DOC_ICON = { cash: 'wallet', bbm: 'fuel', overtime_driver: 'car', overtime_ob: 'users' }

const summary = computed(() => ({
  menunggu: items.value.length,
  kasbonBbm: items.value.filter((r) => r.doc_type === 'cash' || r.doc_type === 'bbm').length,
  overtime: items.value.filter((r) => String(r.doc_type).startsWith('overtime')).length,
}))

// v2.129.0 — antrean ACC bisa puluhan baris (approval_requests 192 di DB);
// tampilkan 15 per halaman agar tidak menjadi daftar sangat panjang.
const PER_PAGE = 15
const page = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(items.value.length / PER_PAGE)))
const pagedItems = computed(() => items.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE))

async function load() {
  loading.value = true
  err.value = ''
  try {
    const d = await api('/api/approvals')
    items.value = (d && d.data) || []
    page.value = 1
  } catch (e) {
    err.value = e.message || 'Gagal memuat antrean ACC'
  } finally {
    loading.value = false
  }
}

function openDecide(r) {
  decideFor.value = r
  note.value = ''
  noteError.value = ''
}

function stepIndex(r) {
  return (r.step || 1)
}

function chainLabel(r) {
  const steps = Array.isArray(r.chain) ? r.chain : []
  return steps.map((s, i) => `${i + 1}. ${roleLabel(s.approver || s.role)}`).join(' → ')
}

async function decide(decision) {
  const r = decideFor.value
  if (!r) return
  if (decision === 'rejected' && !note.value.trim()) {
    noteError.value = 'Alasan penolakan wajib diisi.'
    return
  }
  noteError.value = ''
  busy.value = true
  try {
    const d = await stepup.require(
      () => api(`/api/approvals/${r.doc_type}/${r.doc_ref}/decision`, {
        method: 'POST',
        body: { decision, note: note.value },
      }),
      `${decision === 'rejected' ? 'menolak' : 'menyetujui'} ${r.display_id || r.doc_ref}`,
    )
    if (!d) return // PIN dibatalkan — tidak ada perubahan
    notify(d.msg || 'Keputusan tercatat')
    decideFor.value = null
    await load()
  } catch (e) {
    notify(e.message || 'Gagal mencatat keputusan', false)
  } finally {
    busy.value = false
  }
}

const COLUMNS = [
  { key: 'doc', label: 'Pengajuan' },
  { key: 'requested_by', label: 'Pengaju' },
  { key: 'branch_code', label: 'Cabang' },
  { key: 'chain', label: 'Rantai ACC' },
  { key: 'created_at', label: 'Diajukan' },
  { key: 'actions', label: 'Aksi', width: '170px' },
]

onMounted(load)
</script>

<template>
  <div>
    <PageHeader icon="check-circle" title="Approval Berjenjang"
                subtitle="Pengajuan menunggu ACC atasan sebelum diproses back-office. Kasbon & Klaim BBM: Chief Driver → GA. Overtime: GA HR → Admin.">
      <button class="btn" :disabled="loading" @click="load">
        <Icon name="refresh" :size="14" /> Muat ulang
      </button>
    </PageHeader>

    <div v-if="err" class="alert alert-error" role="status" style="margin-bottom:16px;">
      {{ err }}
    </div>
    <div v-if="msg" class="alert" :class="msgOk ? 'alert-success' : 'alert-error'"
         role="status" aria-live="polite" style="margin-bottom:16px;">
      {{ msg }}
    </div>

    <div class="stat-grid" style="margin-bottom:16px;">
      <StatCard icon="inbox" label="Menunggu Saya" :value="summary.menunggu" color="#2563eb" />
      <StatCard icon="fuel" label="Kasbon / BBM" :value="summary.kasbonBbm" color="#d97706" />
      <StatCard icon="clock" label="Overtime" :value="summary.overtime" color="#7c3aed" />
    </div>

    <LoadingState v-if="loading" />

    <EmptyState v-else-if="!items.length" icon="inbox"
                message="Tidak ada pengajuan yang menunggu ACC Anda."
                hint="Antrean akan muncul saat pengajuan mencapai langkah Anda." />

    <div v-else class="card">
      <DataTable :columns="COLUMNS" :rows="pagedItems"
                 :row-key="(r) => r.doc_type + '-' + r.doc_ref"
                 :page="page" :page-count="pageCount" :total="items.length" unit="pengajuan"
                 caption="Antrean pengajuan menunggu ACC atasan"
                 @update:page="page = $event">
        <template #cell-doc="{ row: r }">
          <strong style="display:inline-flex;align-items:center;gap:6px;">
            <Icon :name="DOC_ICON[r.doc_type] || 'file'" :size="15" />
            {{ r.display_id || (r.doc_type + ' #' + r.doc_ref) }}
          </strong>
          <div class="muted" style="font-size:12px;">
            {{ DOC_LABEL[r.doc_type] || r.doc_type }} · langkah {{ stepIndex(r) }}
          </div>
        </template>
        <template #cell-requested_by="{ row: r }">
          {{ r.requested_by || '—' }}
          <div class="muted" style="font-size:12px;">{{ roleLabel(r.requester_role) }}</div>
        </template>
        <template #cell-branch_code="{ row: r }">
          <StatusBadge v-if="r.branch_code" tone="info" :label="r.branch_code" />
          <span v-else class="muted">—</span>
        </template>
        <template #cell-chain="{ row: r }">
          <span style="font-size:12px;">{{ chainLabel(r) }}</span>
        </template>
        <template #cell-created_at="{ row: r }">
          <span class="tnum" style="font-size:12px;">{{ formatDateTime(r.created_at) }}</span>
        </template>
        <template #cell-actions="{ row: r }">
          <button class="btn btn-primary btn-sm" @click="openDecide(r)">Keputusan</button>
        </template>
      </DataTable>
    </div>

    <Modal v-if="decideFor" :title="`Keputusan ACC — ${decideFor?.display_id || ''}`" @close="decideFor = null">
      <div v-if="decideFor">
        <p style="margin-top:0;display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <Icon :name="DOC_ICON[decideFor.doc_type] || 'file'" :size="16" />
          <strong>{{ DOC_LABEL[decideFor.doc_type] || decideFor.doc_type }}</strong>
          <span>oleh <strong>{{ decideFor.requested_by }}</strong></span>
          <StatusBadge v-if="decideFor.branch_code" tone="info" :label="decideFor.branch_code" />
        </p>
        <p class="muted" style="font-size:13px;">Rantai ACC: {{ chainLabel(decideFor) }}</p>
        <div class="field">
          <label>Catatan <span class="muted">(wajib bila menolak)</span></label>
          <textarea v-model="note" class="textarea" rows="3" placeholder="mis. Nominal tidak sesuai kebutuhan perjalanan"></textarea>
          <p v-if="noteError" class="alert alert-error" role="status" style="margin:6px 0 0;padding:6px 10px;">{{ noteError }}</p>
        </div>
        <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:12px;">
          <button class="btn" :disabled="busy" @click="decideFor = null">Batal</button>
          <button class="btn btn-danger" :disabled="busy" @click="decide('rejected')">Tolak</button>
          <button class="btn btn-primary" :disabled="busy" @click="decide('approved')">ACC</button>
        </div>
      </div>
    </Modal>
  </div>
</template>
