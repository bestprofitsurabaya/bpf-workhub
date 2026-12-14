<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import ArchiveTimeline from '../components/ArchiveTimeline.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import DataTable from '../components/DataTable.vue'
import EmptyState from '../components/EmptyState.vue'
import JobProgress from '../components/JobProgress.vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import StatusBadge from '../components/StatusBadge.vue'

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const ACTIVE = ['antre', 'jalan']
const PRESETS = [5, 15, 30, 60]
const pad = (n) => String(n).padStart(2, '0')
const clockOf = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}`

function stamp(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} `
    + `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

const disabled = ref(false)
const err = ref('')
const ok = ref('')
const busy = ref(false)

const recorders = ref([])
const channels = ref([])
const recorder = ref('')
const channel = ref(null)
const maxWindowMin = ref(60)

// Jendela default: 15 menit terakhir, bukan jam statis.
const openedAt = new Date()
const openedFrom = new Date(openedAt.getTime() - 15 * 60000)
const date = ref(openedFrom.toLocaleDateString('en-CA'))
const start = ref(clockOf(openedFrom))
const end = ref(clockOf(openedAt))

const mode = ref('export')
const person = ref(true)
const vehicle = ref(false)
const regionChange = ref(false)

const zones = ref([])
const maxZones = ref(3)
const zonesBusy = ref(false)
const snapTick = ref(0)
const snapState = ref('idle')
const draft = ref(null)

const searchResult = ref(null)
const searchedWindow = ref(null)
const job = ref(null)
const jobs = ref([])
const historyFilter = ref('semua')
const queryBusy = ref(false)
const nowStamp = ref(stamp(new Date()))
let pollTimer = null
let clockTimer = null

const currentChannel = computed(() =>
  channels.value.find((c) => c.number === channel.value) || null)
const currentRecorder = computed(() =>
  recorders.value.find((r) => r.key === recorder.value) || null)
const snapshotUrl = computed(() => recorder.value && channel.value
  ? `/api/cctv/snapshot?recorder=${encodeURIComponent(recorder.value)}&channel=${channel.value}&t=${snapTick.value}`
  : '')
const canSearch = computed(() => Boolean(
  recorder.value && channel.value && date.value && start.value && end.value && !queryBusy.value))

const STATUS = {
  antre: { label: 'Antre', tone: 'neutral' },
  jalan: { label: 'Berjalan', tone: 'info' },
  selesai: { label: 'Selesai', tone: 'success' },
  gagal: { label: 'Gagal', tone: 'danger' },
  dibatalkan: { label: 'Dibatalkan', tone: 'neutral' },
  terputus: { label: 'Terputus', tone: 'neutral' },
}
const statusOf = (j) => STATUS[j?.status] || { label: j?.status || '', tone: 'neutral' }

function fmtSeconds(value) {
  const total = Math.max(0, Math.round(Number(value) || 0))
  return `${Math.floor(total / 60)}:${pad(total % 60)}`
}
function fmtScore(value) {
  return `${Math.round((Number(value) || 0) * 100)}%`
}
function fmtWhen(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleString('id-ID', {
    day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
  })
}
function fmtGap(seconds) {
  const total = Math.round(Number(seconds) || 0)
  if (total < 60) return `${total} dtk`
  return `${Math.round(total / 60)} mnt`
}

// ------------------------------------------------------------------ data
async function loadStatus() {
  try {
    const data = await api('/api/cctv/status')
    recorders.value = data.recorders || []
    maxZones.value = Number(data.max_zones) || 3
    maxWindowMin.value = Number(data.max_window_min) || 60
    recorder.value = (recorders.value.find((r) => r.key === 'dvr2')
      || recorders.value[0] || {}).key || ''
  } catch (e) {
    disabled.value = e.status === 503
    err.value = e.message
  }
}

async function loadChannels() {
  channels.value = []
  channel.value = null
  if (!recorder.value) return
  try {
    const data = await api('/api/cctv/channels', { params: { recorder: recorder.value } })
    channels.value = data.channels || []
    const preferred = channels.value.find((c) => c.number === 20) || channels.value[0]
    channel.value = preferred ? preferred.number : null
  } catch (e) {
    err.value = e.message
  }
}

async function loadZones() {
  zones.value = []
  if (!recorder.value || !channel.value) return
  try {
    const data = await api('/api/cctv/zones', {
      params: { recorder: recorder.value, channel: channel.value },
    })
    zones.value = data.zones || []
  } catch (e) {
    err.value = e.message
  }
}

function refreshSnapshot() {
  snapTick.value += 1
}

function range() {
  if (!date.value || !start.value || !end.value) {
    throw new Error('Lengkapi tanggal dan jam.')
  }
  const beginAt = new Date(`${date.value}T${start.value}`)
  let endAt = new Date(`${date.value}T${end.value}`)
  if (Number.isNaN(beginAt.getTime()) || Number.isNaN(endAt.getTime())) {
    throw new Error('Tanggal atau jam tidak valid.')
  }
  if (endAt.getTime() === beginAt.getTime()) {
    throw new Error('Jam selesai harus setelah jam mulai.')
  }
  // Rentang lintas tengah malam, mis. 23:50 → 00:10, memakai hari berikutnya.
  if (endAt < beginAt) endAt = new Date(endAt.getTime() + 86400000)
  return { begin: stamp(beginAt), end: stamp(endAt) }
}

function windowMinutes() {
  try {
    const { begin, end: finish } = range()
    const a = Date.parse(begin.replace(' ', 'T'))
    const b = Date.parse(finish.replace(' ', 'T'))
    if (!Number.isFinite(a) || !Number.isFinite(b) || b <= a) return null
    return Math.round((b - a) / 60000)
  } catch {
    return null
  }
}

const windowSpan = computed(() => windowMinutes())
const windowTooLong = computed(() =>
  windowSpan.value !== null && windowSpan.value > maxWindowMin.value)
const activePreset = computed(() =>
  PRESETS.includes(windowSpan.value) ? windowSpan.value : null)
const canSubmit = computed(() => canSearch.value && !busy.value && !windowTooLong.value)

const oldDate = computed(() => {
  if (!date.value) return false
  const d = new Date(`${date.value}T00:00`)
  return Number.isFinite(d.getTime()) && Date.now() - d.getTime() > 7 * 86400000
})

function applyPreset(minutes) {
  const base = new Date(`${date.value}T${start.value}`)
  if (Number.isNaN(base.getTime())) return
  end.value = clockOf(new Date(base.getTime() + minutes * 60000))
}

const timelineWindow = computed(() => searchedWindow.value)
const timelineSelection = computed(() => ({ start: start.value, end: end.value }))

const searchStale = computed(() => {
  const w = searchedWindow.value
  if (!w) return false
  try {
    const cur = range()
    return cur.begin !== w.begin || cur.end !== w.end
  } catch {
    return true
  }
})

const summary = computed(() => {
  const r = searchResult.value
  if (!r) return null
  const segs = Number(r.count ?? r.segments?.length ?? 0)
  const fallback = (r.segments || []).reduce((sum, s) => {
    const a = Date.parse(String(s.begin).replace(' ', 'T'))
    const b = Date.parse(String(s.end).replace(' ', 'T'))
    return sum + (Number.isFinite(a) && Number.isFinite(b) ? Math.max(0, (b - a) / 1000) : 0)
  }, 0)
  const duration = Math.round(Number(r.plan?.duration) || fallback)
  const gaps = r.plan?.gaps || []
  return {
    segs,
    duration,
    gaps: gaps.length,
    gapSeconds: gaps.reduce((sum, g) => sum + (Number(g) || 0), 0),
  }
})

const summaryText = computed(() => {
  const s = summary.value
  if (!s) return ''
  if (!s.segs) return 'Tidak ada rekaman pada jendela ini.'
  const gapText = s.gaps ? `${s.gaps} celah ${fmtGap(s.gapSeconds)}` : 'tanpa celah'
  return `${s.segs} segmen · ${s.duration} dtk · ${gapText}`
})

const readySummary = computed(() => {
  if (summary.value && summary.value.segs) {
    return summaryText.value
  }
  if (windowSpan.value) return `Jendela ${windowSpan.value} menit terpilih.`
  return 'Lengkapi tanggal dan jam.'
})

async function cekArsip() {
  err.value = ''; ok.value = ''; searchResult.value = null
  if (!canSearch.value) return
  queryBusy.value = true
  try {
    const { begin, end: finish } = range()
    searchResult.value = await api('/api/cctv/search', {
      method: 'POST',
      body: { recorder: recorder.value, channel: channel.value, begin, end: finish },
    })
    searchedWindow.value = { begin, end: finish }
    if (!searchResult.value.count) err.value = 'Tidak ada rekaman pada rentang itu.'
    else ok.value = `${searchResult.value.count} segmen rekaman ditemukan.`
  } catch (e) {
    err.value = e.message
  } finally {
    queryBusy.value = false
  }
}

function applySelection(sel) {
  if (!sel?.start || !sel?.end) return
  const prev = { start: start.value, end: end.value }
  start.value = sel.start
  end.value = sel.end
  const span = windowMinutes()
  let candidate = null
  try { candidate = range() } catch { candidate = null }
  // Jendela yang menyeberang tengah malam: jam "00:00" dari segmen hari
  // berikutnya akan terbaca sebagai hari yang sama. Tolak pilihan yang jatuh
  // di luar jendela arsip yang sudah diperiksa.
  const outside = searchedWindow.value && candidate
    && (candidate.begin < searchedWindow.value.begin
      || candidate.end > searchedWindow.value.end)
  if (span === null || span <= 0) {
    start.value = prev.start
    end.value = prev.end
    err.value = 'Segmen terlalu pendek untuk dipilih. Atur jam mulai dan selesai secara manual.'
  } else if (span > maxWindowMin.value || outside) {
    start.value = prev.start
    end.value = prev.end
    err.value = 'Pilihan tidak muat dalam jendela arsip. Atur jam mulai dan selesai secara manual.'
  }
}

async function submitJob() {
  err.value = ''; ok.value = ''
  if (!canSubmit.value) return
  busy.value = true
  try {
    const { begin, end: finish } = range()
    const data = await api('/api/cctv/jobs', {
      method: 'POST',
      body: {
        recorder: recorder.value,
        channel: channel.value,
        channel_title: currentChannel.value?.title || '',
        begin,
        end: finish,
        mode: mode.value,
        zones: zones.value.map((z) => ({ id: z.id, name: z.name, box: z.box })),
        filters: {
          person: person.value,
          vehicle: vehicle.value,
          region_change: regionChange.value,
        },
      },
    })
    job.value = data.job
    ok.value = mode.value === 'analyze'
      ? 'Analisis diantrekan — progres muncul di panel job.'
      : 'Unduhan diantrekan — progres muncul di panel job.'
    await refreshJobs()
    schedulePoll()
  } catch (e) {
    err.value = e.message
  } finally {
    busy.value = false
  }
}

async function refreshJobs() {
  try {
    const data = await api('/api/cctv/jobs')
    jobs.value = data.jobs || []
    if (job.value) {
      const fresh = jobs.value.find((j) => j.id === job.value.id)
      if (fresh) job.value = fresh
    } else {
      job.value = jobs.value.find((j) => ACTIVE.includes(j.status)) || null
    }
  } catch (e) {
    err.value = e.message
  }
}

function schedulePoll() {
  clearTimeout(pollTimer)
  const active = jobs.value.some((j) => ACTIVE.includes(j.status))
    || (job.value && ACTIVE.includes(job.value.status))
  if (!active) return
  pollTimer = setTimeout(async () => {
    await refreshJobs()
    schedulePoll()
  }, 2000)
}

async function cancelJob(j) {
  if (!(await ask(`Batalkan job ${j.id}? Unduhan/analisis yang berjalan akan dihentikan.`, { danger: true, confirmText: 'Ya, batalkan' }))) return
  try {
    await api(`/api/cctv/jobs/${j.id}/cancel`, { method: 'POST' })
    await refreshJobs()
  } catch (e) { err.value = e.message }
}

async function deleteJob(j) {
  if (!(await ask(`Hapus job ${j.id} beserta hasilnya? Tindakan ini tidak bisa dibatalkan.`, { danger: true, confirmText: 'Ya, hapus' }))) return
  try {
    await api(`/api/cctv/jobs/${j.id}`, { method: 'DELETE' })
    if (job.value?.id === j.id) job.value = null
    await refreshJobs()
  } catch (e) { err.value = e.message }
}

function showJob(j) {
  job.value = j
  if (ACTIVE.includes(j.status)) schedulePoll()
  setTimeout(() => document.getElementById('cctv-job')?.scrollIntoView({ behavior: 'smooth' }), 50)
}

function mainDownload(j) {
  return `/api/cctv/jobs/${encodeURIComponent(j.id)}/download/output.mp4`
}
function momentUrl(j, index) {
  return `/api/cctv/jobs/${encodeURIComponent(j.id)}/moment/${index}.mp4`
}
function thumbUrl(j, moment, side) {
  const index = side === 'before'
    ? moment.thumb_before
    : (moment.thumb_after ?? moment.thumb_index)
  if (index === null || index === undefined) return null
  return `/api/cctv/jobs/${encodeURIComponent(j.id)}/thumb/${index}.jpg`
}

const historyColumns = [
  { key: 'status', label: 'Status', width: '108px' },
  { key: 'id', label: 'Job' },
  { key: 'target', label: 'Rekaman' },
  { key: 'when', label: 'Waktu' },
  { key: 'actions', label: 'Aksi', align: 'right', width: '210px' },
]
const filteredJobs = computed(() => {
  const list = jobs.value
  switch (historyFilter.value) {
    case 'aktif': return list.filter((j) => ACTIVE.includes(j.status))
    case 'selesai': return list.filter((j) => j.status === 'selesai')
    case 'gagal': return list.filter((j) => ['gagal', 'dibatalkan', 'terputus'].includes(j.status))
    default: return list
  }
})

// ---------------------------------------------------------------- zona
function boxStyle(box) {
  const [x, y, w, h] = box || [0, 0, 0, 0]
  return {
    left: `${x * 100}%`, top: `${y * 100}%`,
    width: `${w * 100}%`, height: `${h * 100}%`,
  }
}
function draftStyle() {
  const d = draft.value
  if (!d) return {}
  const x = Math.min(d.x1, d.x2)
  const y = Math.min(d.y1, d.y2)
  return boxStyle([x, y, Math.abs(d.x2 - d.x1), Math.abs(d.y2 - d.y1)])
}
function normPoint(ev) {
  const rect = ev.currentTarget.getBoundingClientRect()
  return {
    x: Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width)),
    y: Math.max(0, Math.min(1, (ev.clientY - rect.top) / rect.height)),
  }
}
function onPointerDown(ev) {
  if (mode.value !== 'analyze' || !snapshotUrl.value || snapState.value !== 'ok') return
  if (ev.button !== undefined && ev.button !== 0) return
  const p = normPoint(ev)
  draft.value = { x1: p.x, y1: p.y, x2: p.x, y2: p.y }
  ev.currentTarget.setPointerCapture?.(ev.pointerId)
}
function onPointerMove(ev) {
  if (!draft.value) return
  const p = normPoint(ev)
  draft.value = { ...draft.value, x2: p.x, y2: p.y }
}
async function onPointerUp() {
  const d = draft.value
  draft.value = null
  if (!d) return
  const x = Math.min(d.x1, d.x2)
  const y = Math.min(d.y1, d.y2)
  const w = Math.abs(d.x2 - d.x1)
  const h = Math.abs(d.y2 - d.y1)
  if (w < 0.02 || h < 0.02) return
  if (zones.value.length >= maxZones.value) {
    err.value = `Maksimal ${maxZones.value} zona per kanal.`
    return
  }
  const name = await ask('Nama zona (mis. Pintu masuk, Meja depan):', {
    input: true, required: false, title: 'Simpan zona', confirmText: 'Simpan',
  })
  if (name === null || name === false) return
  zonesBusy.value = true
  try {
    const data = await api('/api/cctv/zones', {
      method: 'POST',
      body: {
        recorder: recorder.value, channel: channel.value,
        name: name || 'Zona', box: { x, y, w, h },
      },
    })
    zones.value.push(data.zone)
    ok.value = 'Zona tersimpan.'
  } catch (e) {
    err.value = e.message
  } finally {
    zonesBusy.value = false
  }
}
async function removeZone(zone) {
  if (!(await ask(`Hapus zona "${zone.name}"?`, { danger: true, confirmText: 'Hapus' }))) return
  try {
    await api('/api/cctv/zones', {
      method: 'DELETE',
      body: { recorder: recorder.value, channel: channel.value, id: zone.id },
    })
    zones.value = zones.value.filter((z) => z.id !== zone.id)
  } catch (e) { err.value = e.message }
}

watch(snapshotUrl, (url) => {
  snapState.value = url ? 'loading' : 'idle'
})
watch([recorder], async () => {
  refreshSnapshot()
  await loadChannels()
  await loadZones()
})
watch([channel], async () => {
  refreshSnapshot()
  await loadZones()
})

onMounted(async () => {
  await loadStatus()
  if (disabled.value) return
  await loadChannels()
  await loadZones()
  await refreshJobs()
  schedulePoll()
  clockTimer = setInterval(() => { nowStamp.value = stamp(new Date()) }, 60000)
})
onBeforeUnmount(() => {
  clearTimeout(pollTimer)
  if (clockTimer) clearInterval(clockTimer)
})
</script>

<template>
  <div class="page cctv" data-testid="cctv-ready">
    <PageHeader title="CCTV Surabaya"
      subtitle="Cari rekaman DVR Surabaya, unduh MP4, atau cari objek di area tertentu.">
      <span v-if="recorders.length" class="badge badge-blue">{{ recorders.length }} DVR aktif</span>
      <span class="badge badge-gray">Jendela maks. {{ maxWindowMin }} mnt</span>
    </PageHeader>

    <div v-if="err" class="alert alert-error alert-row" role="alert">
      <span>{{ err }}</span>
      <button type="button" class="alert-x" aria-label="Tutup pesan galat" title="Tutup" @click="err = ''">×</button>
    </div>
    <div v-if="ok" class="alert alert-success alert-row" role="status">
      <span>{{ ok }}</span>
      <button type="button" class="alert-x" aria-label="Tutup pesan" title="Tutup" @click="ok = ''">×</button>
    </div>

    <EmptyState v-if="disabled" icon="" message="Fitur CCTV belum aktif"
      hint="Hubungi admin HO untuk melengkapi konfigurasi DVR." />

    <template v-else>
      <div class="console">
        <SectionCard title="Monitor" class="monitor-card" data-testid="cctv-monitor">
          <template #actions>
            <button type="button" class="btn btn-sm" :disabled="!snapshotUrl || snapState === 'loading'"
              aria-label="Segarkan gambar kanal" title="Segarkan gambar" @click="refreshSnapshot">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 12a9 9 0 1 1-3-6.7" />
                <path d="M21 4v5h-5" />
              </svg>
              Segarkan gambar
            </button>
          </template>

          <div class="snap-wrap" :class="{ analyze: mode === 'analyze', 'has-img': snapState === 'ok' }"
            @pointerdown.prevent="onPointerDown"
            @pointermove.prevent="onPointerMove"
            @pointerup.prevent="onPointerUp"
            @pointercancel="draft = null">
            <div v-if="!snapshotUrl" class="snap-state">
              Pilih DVR dan kanal untuk melihat gambar.
            </div>
            <div v-else-if="snapState === 'error'" class="snap-state">
              <span>Gambar kanal tidak dapat dimuat.</span>
              <button type="button" class="btn btn-sm" @click="refreshSnapshot">Coba lagi</button>
            </div>
            <img v-else :key="snapTick" class="snap-img" :src="snapshotUrl" alt="Pratinjau kanal"
              draggable="false" @load="snapState = 'ok'" @error="snapState = 'error'" />
            <div v-if="snapState === 'loading'" class="snap-loading" role="status">
              <span class="spinner" aria-hidden="true"></span> Memuat gambar…
            </div>
            <template v-if="mode === 'analyze'">
              <div v-for="z in zones" :key="z.id" class="zone" :style="boxStyle(z.box)">
                <span>{{ z.name }}</span>
              </div>
              <div v-if="draft" class="zone draft" :style="draftStyle()"></div>
            </template>
          </div>

          <div class="monitor-meta muted">
            <span v-if="currentRecorder">{{ currentRecorder.label }}</span>
            <span v-if="currentChannel">Kanal {{ currentChannel.number }} — {{ currentChannel.title }}</span>
            <span v-if="mode === 'analyze'" class="monitor-hint">
              Seret di gambar dengan mouse untuk menambah zona.
            </span>
          </div>

          <div class="timeline-block" data-testid="cctv-timeline">
            <ArchiveTimeline v-if="timelineWindow" :segments="searchResult?.segments || []"
              :window-start="timelineWindow.begin" :window-end="timelineWindow.end"
              :model-value="timelineSelection" :gaps="searchResult?.plan?.gaps || []"
              :now="nowStamp" @update:model-value="applySelection" />
            <div v-else class="timeline-empty">
              Jalankan <strong>Cek arsip</strong> untuk melihat segmen rekaman pada jendela ini.
            </div>
          </div>

          <div class="summary-row" data-testid="cctv-summary">
            <span v-if="summaryText" class="summary-text">{{ summaryText }}</span>
            <span v-else-if="windowSpan" class="muted">Jendela {{ windowSpan }} menit belum diperiksa.</span>
            <span v-if="searchStale" class="summary-stale">
              Kontrol sudah diubah — jalankan Cek arsip lagi.
            </span>
          </div>
        </SectionCard>

        <SectionCard title="Kontrol rekaman" class="control-card">
          <div class="field">
            <label for="cctv-dvr">DVR</label>
            <select id="cctv-dvr" v-model="recorder" class="select">
              <option v-for="r in recorders" :key="r.key" :value="r.key">{{ r.label }}</option>
            </select>
          </div>
          <div class="field">
            <label for="cctv-channel">Kanal</label>
            <select id="cctv-channel" v-model.number="channel" class="select">
              <option v-for="c in channels" :key="c.number" :value="c.number">
                {{ c.number }} — {{ c.title }}
              </option>
            </select>
          </div>
          <div class="field">
            <label for="cctv-date">Tanggal</label>
            <input id="cctv-date" v-model="date" type="date" class="input" />
          </div>
          <div class="field-pair">
            <div class="field">
              <label for="cctv-start">Jam mulai</label>
              <input id="cctv-start" v-model="start" type="time" class="input" />
            </div>
            <div class="field">
              <label for="cctv-end">Jam selesai</label>
              <input id="cctv-end" v-model="end" type="time" class="input" />
            </div>
          </div>

          <div class="presets" role="group" aria-label="Preset durasi jendela">
            <button v-for="p in PRESETS" :key="p" type="button" class="preset"
              :class="{ on: activePreset === p }" :aria-pressed="activePreset === p"
              @click="applyPreset(p)">{{ p }} mnt</button>
          </div>

          <p v-if="windowTooLong" class="hint hint-warn">
            Jendela {{ windowSpan }} menit melebihi batas {{ maxWindowMin }} menit. Perkecil rentang.
          </p>
          <p v-else-if="oldDate" class="hint hint-warn">
            Tanggal lebih dari 7 hari lalu — DVR biasanya hanya menyimpan rekaman sekitar 7 hari.
          </p>

          <button type="button" class="btn btn-block" :disabled="!canSearch" @click="cekArsip">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
            {{ queryBusy ? 'Mencari arsip…' : 'Cek arsip' }}
          </button>

          <div class="divider" aria-hidden="true"></div>

          <div class="mode" role="group" aria-label="Mode job">
            <button type="button" class="mode-btn" :class="{ on: mode === 'export' }"
              :aria-pressed="mode === 'export'" @click="mode = 'export'">Unduh MP4</button>
            <button type="button" class="mode-btn" :class="{ on: mode === 'analyze' }"
              :aria-pressed="mode === 'analyze'" @click="mode = 'analyze'">Cari objek</button>
          </div>

          <template v-if="mode === 'analyze'">
            <div class="filters" role="group" aria-label="Filter objek">
              <button type="button" class="filter-chip" :class="{ on: person }"
                :aria-pressed="person" @click="person = !person">Orang</button>
              <button type="button" class="filter-chip" :class="{ on: vehicle }"
                :aria-pressed="vehicle" @click="vehicle = !vehicle">Kendaraan</button>
              <button type="button" class="filter-chip" :class="{ on: regionChange }"
                :aria-pressed="regionChange" @click="regionChange = !regionChange">
                Barang hilang/bertambah
              </button>
            </div>
            <p class="hint">
              Gambar area penting (maks. {{ maxZones }} zona) agar deteksi lebih akurat.
              Tanpa zona, seluruh bingkai dianalisis.
            </p>
            <div class="zone-list">
              <div class="zone-list-head">
                <span>Zona tersimpan ({{ zones.length }}/{{ maxZones }})</span>
                <span v-if="zonesBusy" class="muted">Menyimpan…</span>
              </div>
              <div v-for="z in zones" :key="z.id" class="zone-item">
                <span>{{ z.name }}</span>
                <button type="button" class="btn btn-sm" @click="removeZone(z)">Hapus</button>
              </div>
              <p v-if="!zones.length" class="muted hint">Belum ada zona. Seret kotak di gambar.</p>
            </div>
          </template>
          <p v-else class="hint">
            Mode unduh cepat: hanya memotong rekaman, tanpa analisis objek.
          </p>

          <div class="divider" aria-hidden="true"></div>

          <div class="ready">
            <div class="ready-label">{{ mode === 'analyze' ? 'Siap dianalisis' : 'Siap diunduh' }}</div>
            <div class="ready-sum">{{ readySummary }}</div>
            <button type="button" class="btn btn-primary btn-block" :disabled="!canSubmit" @click="submitJob">
              {{ busy ? 'Membuat job…' : (mode === 'analyze' ? 'Mulai analisis' : 'Unduh MP4') }}
            </button>
            <p class="hint">MP4 resolusi sumber. Klip untuk WhatsApp sebaiknya ≤ 60 detik dan dikirim sebagai dokumen.</p>
          </div>
        </SectionCard>
      </div>

      <SectionCard v-if="job" id="cctv-job" title="Job terpilih" data-testid="cctv-job">
        <div class="job-meta muted">
          <span>{{ job.recorder_label }} · {{ job.channel }} — {{ job.channel_title }}</span>
          <span>{{ fmtWhen(job.begin) }} – {{ fmtWhen(job.end) }}</span>
        </div>

        <JobProgress :job="job" @cancel="cancelJob" />

        <p v-if="job.lead_seconds > 0" class="hint hint-warn">
          Klip dimulai {{ Math.round(job.lead_seconds) }} detik lebih awal agar gambar dapat diputar.
        </p>
        <p v-if="job.coverage !== null && job.coverage < 0.98" class="hint hint-warn">
          Cakupan rekaman rendah ({{ Math.round((job.coverage || 0) * 100) }}%) — sebagian rentang mungkin tidak terekam.
        </p>

        <div class="job-actions">
          <a v-if="job.status === 'selesai'" class="btn btn-primary btn-sm"
            :href="mainDownload(job)" download>Unduh hasil MP4</a>
          <button v-if="!ACTIVE.includes(job.status)" type="button" class="btn btn-sm"
            @click="deleteJob(job)">Hapus job</button>
        </div>

        <template v-if="job.status === 'selesai' && job.moments?.length">
          <h3>Momen ditemukan ({{ job.moments.length }})</h3>
          <div class="moments">
            <div v-for="(m, i) in job.moments" :key="i" class="moment">
              <div v-if="thumbUrl(job, m, 'before') || thumbUrl(job, m, 'after')" class="moment-thumbs">
                <img v-if="thumbUrl(job, m, 'before')" :src="thumbUrl(job, m, 'before')"
                  class="thumb" alt="Sebelum perubahan" loading="lazy" />
                <img v-if="thumbUrl(job, m, 'after')" :src="thumbUrl(job, m, 'after')"
                  class="thumb" alt="Sesudah perubahan" loading="lazy" />
              </div>
              <div class="moment-main">
                <strong>{{ fmtSeconds(m.start) }}–{{ fmtSeconds(m.end) }}</strong>
                <StatusBadge tone="neutral" :label="m.label" />
                <span class="muted">skor {{ fmtScore(m.score) }}</span>
                <span v-if="m.zone_name" class="muted">· {{ m.zone_name }}</span>
              </div>
              <div class="moment-actions">
                <a class="btn btn-sm" :href="momentUrl(job, i)" target="_blank" rel="noopener">Putar</a>
                <a class="btn btn-sm" :href="momentUrl(job, i)" download>Unduh klip</a>
              </div>
            </div>
          </div>
        </template>
        <p v-else-if="job.status === 'selesai' && job.mode !== 'export'" class="muted hint">
          Tidak ada momen yang cocok dengan filter.
        </p>
      </SectionCard>

      <SectionCard title="Riwayat job">
        <template #actions>
          <div class="history-actions">
            <label for="cctv-history-filter" class="history-filter-label">Status</label>
            <select id="cctv-history-filter" v-model="historyFilter" class="select select-sm">
              <option value="semua">Semua</option>
              <option value="aktif">Berjalan</option>
              <option value="selesai">Selesai</option>
              <option value="gagal">Gagal/dibatalkan</option>
            </select>
            <button type="button" class="btn btn-sm" aria-label="Segarkan riwayat job"
              title="Segarkan riwayat" @click="refreshJobs">Segarkan</button>
          </div>
        </template>

        <DataTable :columns="historyColumns" :rows="filteredJobs" row-key="id"
          table-class="tbl cctv-tbl" caption="Riwayat job CCTV"
          empty-text="Belum ada job. Pilih rentang lalu unduh atau analisis.">
          <template #cell-status="{ row }">
            <StatusBadge :tone="statusOf(row).tone" :label="statusOf(row).label" dot />
          </template>
          <template #cell-id="{ row }">
            <span class="job-id">{{ row.id }}</span>
          </template>
          <template #cell-target="{ row }">
            {{ row.recorder_label }} · {{ row.channel }}<template v-if="row.channel_title"> — {{ row.channel_title }}</template>
          </template>
          <template #cell-when="{ row }">
            <span class="job-when">{{ fmtWhen(row.begin) }}</span>
          </template>
          <template #cell-actions="{ row }">
            <div class="row-actions">
              <button type="button" class="btn btn-sm" @click="showJob(row)">Lihat</button>
              <a v-if="row.status === 'selesai'" class="btn btn-sm" :href="mainDownload(row)" download>Unduh</a>
              <button v-if="ACTIVE.includes(row.status)" type="button" class="btn btn-sm"
                @click="cancelJob(row)">Batalkan</button>
              <button v-else type="button" class="btn btn-sm" @click="deleteJob(row)">Hapus</button>
            </div>
          </template>
        </DataTable>
      </SectionCard>
    </template>
  </div>
  <ConfirmDialog ref="confirmRef" />
</template>

<style scoped>
.page { display: flex; flex-direction: column; gap: 16px; }
.console {
  display: grid;
  grid-template-columns: minmax(0, 3fr) minmax(320px, 2fr);
  gap: 16px;
  align-items: start;
}
@media (max-width: 1040px) {
  .console { grid-template-columns: 1fr; }
}
.monitor-card,
.control-card { margin-bottom: 0; }

.alert-row { display: flex; align-items: center; gap: 10px; margin-bottom: 0; }
.alert-x {
  margin-left: auto; background: none; border: 0; cursor: pointer;
  color: inherit; font-size: 18px; line-height: 1; padding: 0 2px;
}

/* ---------------- monitor ---------------- */
.snap-wrap {
  position: relative;
  border-radius: 10px;
  overflow: hidden;
  background: #0b1220;
  min-height: 220px;
  display: flex;
  align-items: center;
  justify-content: center;
  touch-action: none;
  user-select: none;
}
.snap-wrap.has-img { min-height: 0; }
.snap-wrap.analyze { cursor: crosshair; }
.snap-img { display: block; width: 100%; height: auto; }
.snap-state {
  display: flex; flex-direction: column; align-items: center; gap: 10px;
  padding: 28px 16px; color: #cbd5e1; font-size: 13px; text-align: center;
}
.snap-loading {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center; gap: 8px;
  background: rgba(11, 18, 32, 0.55);
  color: #e2e8f0; font-size: 12.5px;
}
.spinner {
  width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid rgba(226, 232, 240, 0.35);
  border-top-color: #e2e8f0;
  animation: spin 0.8s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) {
  .spinner { animation: none; }
}

.zone {
  position: absolute;
  border: 2px solid #22d3ee;
  background: rgba(34, 211, 238, 0.16);
  border-radius: 4px;
  pointer-events: none;
}
.zone span {
  position: absolute; top: 2px; left: 2px;
  background: #0e7490; color: #fff;
  font-size: 10.5px; padding: 1px 6px; border-radius: 4px; white-space: nowrap;
}
.zone.draft { border-style: dashed; background: rgba(34, 211, 238, 0.08); }

.monitor-meta {
  display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px;
  margin-top: 10px; font-size: 12px;
}
.monitor-hint { margin-left: auto; }

.timeline-block { margin-top: 12px; }
.timeline-empty {
  padding: 14px 16px; border-radius: 8px;
  background: #0b1220; color: #cbd5e1; font-size: 12.5px;
}
.timeline-empty strong { color: #e2e8f0; }

.summary-row {
  display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px;
  margin-top: 10px; font-size: 13px;
}
.summary-text { font-weight: 600; font-variant-numeric: tabular-nums; }
.summary-stale { color: #b45309; font-size: 12px; }
html.dark .summary-stale { color: #fbbf24; }

/* ---------------- control ---------------- */
.field { margin-bottom: 10px; }
.field-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.select, .input { width: 100%; box-sizing: border-box; }

.presets { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 10px; }
.preset {
  border: 1px solid var(--border); background: var(--surface);
  color: var(--text-2); border-radius: 8px;
  padding: 5px 10px; font-size: 12px; font-weight: 600; cursor: pointer;
  font-variant-numeric: tabular-nums;
}
.preset:hover { background: var(--surface-2); }
.preset:focus-visible,
.mode-btn:focus-visible,
.filter-chip:focus-visible,
.alert-x:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.25);
}
.preset.on {
  background: var(--primary-soft, #eff6ff);
  border-color: var(--primary);
  color: var(--primary);
}

.btn-block { width: 100%; justify-content: center; }
.divider { height: 1px; background: var(--border); margin: 14px 0; }

.mode {
  display: grid; grid-template-columns: 1fr 1fr; gap: 4px;
  padding: 3px; border-radius: 10px;
  background: var(--surface-2); border: 1px solid var(--border);
}
.mode-btn {
  border: 0; background: transparent; color: var(--text-2);
  border-radius: 7px; padding: 8px 10px; font-size: 12.5px; font-weight: 600; cursor: pointer;
}
.mode-btn.on {
  background: var(--surface); color: var(--text);
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
}

.filters { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.filter-chip {
  border: 1px solid var(--border); background: var(--surface);
  color: var(--text-2); border-radius: 999px;
  padding: 5px 12px; font-size: 12px; font-weight: 600; cursor: pointer;
}
.filter-chip:hover { background: var(--surface-2); }
.filter-chip.on {
  background: var(--primary-soft, #eff6ff);
  border-color: var(--primary);
  color: var(--primary);
}

.hint { margin: 8px 0 0; font-size: 12px; color: var(--text-3); line-height: 1.5; }
.hint-warn { color: #b45309; }
html.dark .hint-warn { color: #fbbf24; }

.zone-list { margin-top: 12px; display: flex; flex-direction: column; gap: 8px; }
.zone-list-head {
  display: flex; justify-content: space-between; gap: 8px;
  font-size: 11.5px; color: var(--text-3);
}
.zone-item {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  border: 1px solid var(--border); border-radius: 8px;
  padding: 6px 9px; font-size: 12.5px;
}

.ready {
  padding: 12px; border-radius: 10px;
  background: var(--surface-2); border: 1px solid var(--border);
}
.ready-label {
  font-size: 11px; font-weight: 700; color: var(--text-3);
  letter-spacing: 0; text-transform: none;
}
.ready-sum {
  margin: 4px 0 10px; font-size: 13px; font-weight: 600;
  font-variant-numeric: tabular-nums;
}

/* ---------------- job ---------------- */
.job-meta {
  display: flex; flex-wrap: wrap; gap: 4px 12px;
  margin-bottom: 12px; font-size: 12px;
}
.job-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }

h3 { margin: 16px 0 10px; }
.moments { display: flex; flex-direction: column; gap: 8px; }
.moment {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; flex-wrap: wrap;
  border: 1px solid var(--border); border-radius: 10px; padding: 8px 11px;
}
.moment-main { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.moment-thumbs { display: flex; gap: 6px; }
.thumb {
  width: 104px; height: 66px; object-fit: cover;
  border-radius: 6px; border: 1px solid var(--border);
}
.moment-actions { display: flex; gap: 6px; flex-wrap: wrap; }

/* ---------------- history ---------------- */
.history-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.history-filter-label { font-size: 11.5px; color: var(--text-3); }
.select-sm { width: auto; padding: 5px 8px; font-size: 12px; }
.job-id { font-size: 12px; font-variant-numeric: tabular-nums; word-break: break-all; }
.job-when { font-size: 12px; color: var(--text-2); white-space: nowrap; }
.row-actions { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; }
:deep(.cctv-tbl th) { text-transform: none; letter-spacing: 0; font-size: 11.5px; }
@media (max-width: 640px) {
  :deep(.cctv-tbl) { min-width: 0; }
  :deep(.cctv-tbl th:nth-child(3)),
  :deep(.cctv-tbl td:nth-child(3)),
  :deep(.cctv-tbl th:nth-child(4)),
  :deep(.cctv-tbl td:nth-child(4)) { display: none; }
  :deep(.cctv-tbl th:nth-child(1)) { width: auto !important; }
  :deep(.cctv-tbl th:nth-child(5)) { width: auto !important; }
  :deep(.cctv-tbl td) { padding: 8px 6px; }
}
</style>
