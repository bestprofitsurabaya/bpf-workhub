<script>
const ETA_MIN_PROGRESS = 5

/** Tahap worker CCTV → kalimat Indonesia. */
export function stageLabel(stage) {
  switch (stage) {
    case 'antre': return 'Menunggu antrean'
    case 'cari': return 'Mencari arsip'
    case 'unduh': return 'Mengunduh rekaman'
    case 'susun': return 'Menyusun MP4'
    case 'analisis': return 'Menganalisis objek'
    case 'selesai': return 'Selesai'
    case 'gagal': return 'Gagal'
    default: return 'Memproses'
  }
}

/**
 * Perkiraan sisa detik dari laju progres sejak `created_at`.
 * Null bila job tidak berjalan, progres terlalu kecil, atau waktu tak terbaca.
 */
export function etaSeconds(job, nowMs) {
  if (!job || job.status !== 'jalan') return null
  const progress = Number(job.progress)
  if (!Number.isFinite(progress) || progress < ETA_MIN_PROGRESS) return null
  const created = Date.parse(job.created_at || '')
  if (!Number.isFinite(created)) return null
  const elapsed = (nowMs - created) / 1000
  if (!(elapsed > 0) || elapsed > 6 * 3600) return null
  const remaining = (elapsed * (100 - progress)) / progress
  if (!Number.isFinite(remaining) || remaining < 0) return null
  return Math.round(remaining)
}

/** Detik → "mm:ss". */
export function clock(seconds) {
  const total = Math.max(0, Math.round(seconds))
  const mm = String(Math.floor(total / 60)).padStart(2, '0')
  const ss = String(total % 60).padStart(2, '0')
  return `${mm}:${ss}`
}
</script>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import StatusBadge from './StatusBadge.vue'

const props = defineProps({
  job: { type: Object, required: true },
})

const emit = defineEmits(['cancel'])

const nowMs = ref(Date.now())
let timer = null

onMounted(() => {
  timer = setInterval(() => { nowMs.value = Date.now() }, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})

const ACTIVE = ['antre', 'jalan']

const active = computed(() => ACTIVE.includes(props.job?.status))
const pct = computed(() => {
  const n = Number(props.job?.progress)
  if (!Number.isFinite(n)) return 0
  return Math.min(100, Math.max(0, Math.round(n)))
})
const eta = computed(() => etaSeconds(props.job, nowMs.value))
const stage = computed(() => stageLabel(props.job?.stage))

const TONE = { antre: 'neutral', jalan: 'info', selesai: 'success', gagal: 'danger' }
const STATUS_LABEL = { antre: 'Antre', jalan: 'Berjalan', selesai: 'Selesai', gagal: 'Gagal' }
const tone = computed(() => TONE[props.job?.status] || 'neutral')
const statusText = computed(() => STATUS_LABEL[props.job?.status] || 'Tidak diketahui')
</script>

<template>
  <div class="jobp" :data-status="job.status">
    <div class="jobp-head">
      <StatusBadge :tone="tone" :label="statusText" dot />
      <span class="jobp-stage">{{ stage }}</span>
      <span v-if="job.id" class="jobp-id">{{ job.id }}</span>
    </div>

    <div
      class="jobp-bar"
      role="progressbar"
      :aria-label="`Progres ${stage}`"
      :aria-valuenow="pct"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <div class="jobp-fill" :class="{ done: job.status === 'selesai' }" :style="{ width: `${pct}%` }" />
    </div>

    <div class="jobp-meta">
      <span class="jobp-pct">{{ pct }}%</span>
      <span v-if="eta !== null" class="jobp-eta">ETA {{ clock(eta) }}</span>
      <span v-else-if="active" class="jobp-eta muted">ETA dihitung…</span>
      <span v-if="job.message" class="jobp-msg">{{ job.message }}</span>
      <button
        v-if="active"
        type="button"
        class="btn btn-sm btn-danger jobp-cancel"
        data-testid="job-cancel"
        @click="emit('cancel', job)"
      >
        Batalkan job
      </button>
    </div>
  </div>
</template>

<style scoped>
.jobp {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.jobp-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.jobp-stage {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
}

.jobp-id {
  margin-left: auto;
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  color: var(--text-3);
  word-break: break-all;
}

.jobp-bar {
  height: 8px;
  border-radius: 999px;
  background: var(--surface-2, #e2e8f0);
  overflow: hidden;
}

.jobp-fill {
  height: 100%;
  border-radius: inherit;
  background: var(--primary, #2563eb);
  transition: width 400ms ease;
}

.jobp-fill.done {
  background: var(--success, #059669);
}

.jobp-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--text-2);
}

.jobp-pct {
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  color: var(--text);
}

.jobp-eta {
  font-variant-numeric: tabular-nums;
}

.jobp-msg {
  flex: 1;
  min-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-3);
}

.jobp-cancel {
  margin-left: auto;
}
/* Aksi destruktif tetap terbaca tenang: garis tepi, bukan blok merah penuh. */
.jobp-cancel.btn-danger {
  background: transparent;
  color: var(--danger);
}
.jobp-cancel.btn-danger:hover {
  background: color-mix(in srgb, var(--danger) 10%, transparent);
  box-shadow: none;
}
html.dark .jobp-cancel.btn-danger {
  color: #f87171;
  border-color: #f87171;
}

.muted {
  color: var(--text-3);
}

@media (prefers-reduced-motion: reduce) {
  .jobp-fill { transition: none; }
}
</style>
