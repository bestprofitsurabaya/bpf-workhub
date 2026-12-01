<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import EmptyState from '../components/EmptyState.vue'
import PageHeader from '../components/PageHeader.vue'

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

const ACTIVE = ['antre', 'jalan']
const disabled = ref(false)
const err = ref('')
const ok = ref('')
const busy = ref(false)

const recorders = ref([])
const channels = ref([])
const recorder = ref('')
const channel = ref(null)
const date = ref(new Date().toLocaleDateString('en-CA'))
const start = ref('19:00')
const end = ref('19:05')

const mode = ref('export')
const person = ref(true)
const vehicle = ref(false)
const regionChange = ref(false)

const zones = ref([])
const maxZones = ref(3)
const zonesBusy = ref(false)
const snapTick = ref(0)
const draft = ref(null)

const searchResult = ref(null)
const job = ref(null)
const jobs = ref([])
const queryBusy = ref(false)
let pollTimer = null

const currentChannel = computed(() =>
  channels.value.find((c) => c.number === channel.value) || null)
const channelLabel = computed(() => currentChannel.value
  ? `${currentChannel.value.number} — ${currentChannel.value.title}`
  : '')
const snapshotUrl = computed(() => recorder.value && channel.value
  ? `/api/cctv/snapshot?recorder=${encodeURIComponent(recorder.value)}&channel=${channel.value}&t=${snapTick.value}`
  : '')
const canSearch = computed(() => recorder.value && channel.value && date.value && start.value && end.value && !queryBusy.value)
const canSubmit = computed(() => canSearch.value && !busy.value)

const STATUS = {
  antre: { label: '⏳ Antrean', cls: 's-wait' },
  jalan: { label: '⚙️ Berjalan', cls: 's-run' },
  selesai: { label: '✅ Selesai', cls: 's-done' },
  gagal: { label: '❌ Gagal', cls: 's-err' },
  dibatalkan: { label: '🚫 Dibatalkan', cls: 's-off' },
  terputus: { label: '🔌 Terputus', cls: 's-off' },
}
const STAGE = {
  antre: 'Menunggu antrean', cari: 'Mencari arsip', unduh: 'Mengunduh rekaman',
  susun: 'Menyusun MP4', analisis: 'Menganalisis objek', selesai: 'Selesai',
  gagal: 'Gagal',
}
const statusOf = (j) => STATUS[j?.status] || { label: j?.status || '', cls: '' }
const stageOf = (j) => STAGE[j?.stage] || j?.stage || ''

function fmtSeconds(value) {
  const total = Math.max(0, Math.round(Number(value) || 0))
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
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

async function loadStatus() {
  try {
    const data = await api('/api/cctv/status')
    recorders.value = data.recorders || []
    maxZones.value = Number(data.max_zones) || 3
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

function stamp(d) {
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} `
    + `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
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
    if (!searchResult.value.count) err.value = 'Tidak ada rekaman pada rentang itu.'
    else ok.value = `${searchResult.value.count} segmen rekaman ditemukan.`
  } catch (e) {
    err.value = e.message
  } finally {
    queryBusy.value = false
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
      ? 'Analisis diantrekan — progres muncul di bawah.'
      : 'Unduhan diantrekan — progres muncul di bawah.'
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
  if (ev.button !== undefined && ev.button !== 0) return
  if (!snapshotUrl.value) return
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
})
onBeforeUnmount(() => clearTimeout(pollTimer))
</script>

<template>
  <div class="page">
    <PageHeader icon="🎥" title="CCTV Surabaya"
      subtitle="Cari rekaman DVR Surabaya, unduh MP4, atau cari objek di area tertentu." />

    <div v-if="err" class="banner b-err">⚠️ {{ err }} <button class="x" @click="err=''">✕</button></div>
    <div v-if="ok" class="banner b-ok">✅ {{ ok }} <button class="x" @click="ok=''">✕</button></div>

    <EmptyState v-if="disabled" icon="🔒" message="Fitur CCTV belum aktif"
      hint="Hubungi admin HO untuk melengkapi konfigurasi DVR." />

    <template v-else>
      <section class="card">
        <h2>1. Pilih rekaman</h2>
        <div class="grid3">
          <div>
            <label class="lbl">DVR</label>
            <select v-model="recorder" class="inp">
              <option v-for="r in recorders" :key="r.key" :value="r.key">{{ r.label }}</option>
            </select>
          </div>
          <div>
            <label class="lbl">Kanal</label>
            <select v-model.number="channel" class="inp">
              <option v-for="c in channels" :key="c.number" :value="c.number">
                {{ c.number }} — {{ c.title }}
              </option>
            </select>
          </div>
          <div>
            <label class="lbl">Tanggal</label>
            <input v-model="date" type="date" class="inp" />
          </div>
          <div>
            <label class="lbl">Jam mulai</label>
            <input v-model="start" type="time" class="inp" />
          </div>
          <div>
            <label class="lbl">Jam selesai</label>
            <input v-model="end" type="time" class="inp" />
          </div>
          <div class="align-end">
            <button class="btn btn-ghost" :disabled="!canSearch" @click="cekArsip">
              {{ queryBusy ? 'Mencari…' : '🔍 Cek arsip' }}
            </button>
          </div>
        </div>

        <div v-if="searchResult" class="search-box">
          <strong>{{ searchResult.count }} segmen</strong>
          <span class="muted" v-if="searchResult.plan">
            · offset {{ Math.round(searchResult.plan.offset) }} dtk
            · durasi {{ Math.round(searchResult.plan.duration) }} dtk
          </span>
          <div v-if="searchResult.plan?.gaps?.length" class="warn">
            ⚠️ Ada celah rekaman {{ searchResult.plan.gaps.map((g) => Math.round(g) + ' dtk').join(', ') }}.
          </div>
          <div class="segments">
            <span v-for="(s, i) in searchResult.segments.slice(0, 8)" :key="i" class="seg">
              {{ s.begin.slice(11, 16) }}–{{ s.end.slice(11, 16) }}
              <small v-if="s.tag">[{{ s.tag }}]</small>
            </span>
            <span v-if="searchResult.segments.length > 8" class="muted small">
              +{{ searchResult.segments.length - 8 }} lagi
            </span>
          </div>
        </div>
      </section>

      <section class="card">
        <div class="head-row">
          <h2>2. Mode dan area</h2>
          <button class="btn btn-ghost btn-xs" :disabled="!snapshotUrl" @click="refreshSnapshot">
            🔄 Segarkan gambar
          </button>
        </div>
        <div class="chips">
          <button class="chip" :class="{ on: mode === 'export' }" @click="mode = 'export'">
            ⬇️ Unduh cepat
          </button>
          <button class="chip" :class="{ on: mode === 'analyze' }" @click="mode = 'analyze'">
            🔎 Cari objek
          </button>
        </div>

        <template v-if="mode === 'analyze'">
          <div class="chips" style="margin-top:12px">
            <button class="chip" :class="{ on: person }" @click="person = !person">🧍 Orang</button>
            <button class="chip" :class="{ on: vehicle }" @click="vehicle = !vehicle">🚗 Kendaraan</button>
            <button class="chip" :class="{ on: regionChange }" @click="regionChange = !regionChange">
              🔄 Barang hilang/bertambah
            </button>
          </div>
          <p class="muted small" style="margin:8px 0 0">
            Gambar area penting (maks. {{ maxZones }} zona) agar deteksi lebih akurat. Tanpa zona, seluruh bingkai dianalisis.
          </p>
        </template>

        <div class="snap-row">
          <div class="snap-wrap" :class="{ drawing: !!draft }"
            @pointerdown.prevent="onPointerDown"
            @pointermove.prevent="onPointerMove"
            @pointerup.prevent="onPointerUp"
            @pointercancel="draft = null">
            <img v-if="snapshotUrl" :key="snapTick" :src="snapshotUrl" alt="Pratinjau kanal"
              class="snap" draggable="false" />
            <div v-else class="snap placeholder">Pilih DVR dan kanal untuk melihat gambar.</div>
            <div v-for="z in zones" :key="z.id" class="zone" :style="boxStyle(z.box)">
              <span>{{ z.name }}</span>
            </div>
            <div v-if="draft" class="zone draft" :style="draftStyle()"></div>
          </div>
          <div class="zone-list">
            <div class="muted small">Zona tersimpan ({{ zones.length }}/{{ maxZones }})</div>
            <div v-for="z in zones" :key="z.id" class="zone-item">
              <span>▭ {{ z.name }}</span>
              <button class="btn btn-danger btn-xs" @click="removeZone(z)">Hapus</button>
            </div>
            <div v-if="!zones.length" class="muted small">Belum ada zona. Seret kotak di gambar.</div>
            <div v-if="zonesBusy" class="muted small">Menyimpan zona…</div>
          </div>
        </div>
      </section>

      <div class="submit-row">
        <button class="btn btn-primary" :disabled="!canSubmit" @click="submitJob">
          {{ busy ? 'Membuat job…' : (mode === 'analyze' ? '🔎 Mulai analisis' : '⬇️ Unduh MP4') }}
        </button>
        <span class="muted small">
          MP4 resolusi sumber. Klip untuk WhatsApp sebaiknya ≤ 60 detik dan dikirim sebagai dokumen.
        </span>
      </div>

      <section v-if="job" id="cctv-job" class="card">
        <div class="head-row">
          <h2>Job {{ job.id }}</h2>
          <span class="badge" :class="statusOf(job).cls">{{ statusOf(job).label }}</span>
        </div>
        <div class="muted small">{{ job.recorder_label }} · {{ job.channel }} — {{ job.channel_title }}</div>
        <div class="muted small">{{ fmtWhen(job.begin) }} – {{ fmtWhen(job.end) }}</div>
        <div v-if="ACTIVE.includes(job.status)" class="progress-wrap">
          <div class="bar"><div class="fill" :style="{ width: Math.max(job.progress || 0, 3) + '%' }"></div></div>
          <span class="pct">{{ stageOf(job) }} · {{ job.progress || 0 }}%</span>
        </div>
        <div v-else class="muted small">{{ job.message || stageOf(job) }}</div>
        <div v-if="job.lead_seconds > 0" class="warn">
          ⚠️ Klip dimulai {{ Math.round(job.lead_seconds) }} detik lebih awal agar gambar dapat diputar.
        </div>
        <div v-if="job.coverage !== null && job.coverage < 0.98" class="warn">
          ⚠️ Cakupan rekaman rendah ({{ Math.round((job.coverage || 0) * 100) }}%) — sebagian rentang mungkin tidak terekam.
        </div>
        <div class="actions">
          <button v-if="ACTIVE.includes(job.status)" class="btn btn-danger btn-xs" @click="cancelJob(job)">
            🚫 Batalkan
          </button>
          <a v-if="job.status === 'selesai'" class="btn btn-primary btn-xs"
            :href="mainDownload(job)" download>⬇️ Unduh MP4</a>
          <button v-if="!ACTIVE.includes(job.status)" class="btn btn-ghost btn-xs" @click="deleteJob(job)">
            🗑 Hapus job
          </button>
        </div>

        <template v-if="job.status === 'selesai' && job.moments?.length">
          <h3>Momen ditemukan ({{ job.moments.length }})</h3>
          <div class="moments">
            <div v-for="(m, i) in job.moments" :key="i" class="moment">
              <div v-if="thumbUrl(job, m, 'before') || thumbUrl(job, m, 'after')"
                class="moment-thumbs">
                <img v-if="thumbUrl(job, m, 'before')" :src="thumbUrl(job, m, 'before')"
                  class="thumb" alt="Sebelum perubahan" loading="lazy" />
                <img v-if="thumbUrl(job, m, 'after')" :src="thumbUrl(job, m, 'after')"
                  class="thumb" alt="Sesudah perubahan" loading="lazy" />
              </div>
              <div class="moment-main">
                <strong>{{ fmtSeconds(m.start) }}–{{ fmtSeconds(m.end) }}</strong>
                <span class="badge s-done">{{ m.label }}</span>
                <span class="muted small">skor {{ fmtScore(m.score) }}</span>
                <span class="muted small" v-if="m.zone_name">· {{ m.zone_name }}</span>
              </div>
              <div class="moment-actions">
                <a class="btn btn-ghost btn-xs" :href="momentUrl(job, i)" target="_blank" rel="noopener">▶ Putar</a>
                <a class="btn btn-ghost btn-xs" :href="momentUrl(job, i)" download>⬇️ Unduh klip</a>
              </div>
            </div>
          </div>
        </template>
        <div v-else-if="job.status === 'selesai' && job.mode !== 'export'" class="muted small">
          Tidak ada momen yang cocok dengan filter.
        </div>
      </section>

      <section class="card">
        <div class="head-row">
          <h2>Riwayat job</h2>
          <button class="btn btn-ghost btn-xs" @click="refreshJobs">🔄 Segarkan</button>
        </div>
        <EmptyState v-if="!jobs.length" icon="📥" message="Belum ada job"
          hint="Pilih rentang waktu lalu unduh atau analisis." />
        <div v-for="j in jobs" :key="j.id" class="job-row">
          <div class="job-info">
            <span class="badge" :class="statusOf(j).cls">{{ statusOf(j).label }}</span>
            <strong>{{ j.id }}</strong>
            <span class="muted small">{{ j.recorder_label }} · {{ j.channel }} · {{ fmtWhen(j.begin) }}</span>
          </div>
          <div class="job-actions">
            <button class="btn btn-ghost btn-xs" @click="showJob(j)">Lihat</button>
            <a v-if="j.status === 'selesai'" class="btn btn-ghost btn-xs" :href="mainDownload(j)" download>⬇️</a>
            <button v-if="ACTIVE.includes(j.status)" class="btn btn-danger btn-xs" @click="cancelJob(j)">Batal</button>
            <button v-if="!ACTIVE.includes(j.status)" class="btn btn-danger btn-xs" @click="deleteJob(j)">🗑</button>
          </div>
        </div>
      </section>
    </template>
  </div>
  <ConfirmDialog ref="confirmRef" />
</template>

<style scoped>
.page { display: flex; flex-direction: column; gap: 16px; }
.card { background: var(--surface, #fff); border: 1px solid var(--border, #e2e8f0); border-radius: 14px; padding: 18px; }
h2 { margin: 0; font-size: 15px; }
h3 { margin: 16px 0 8px; font-size: 14px; }
.banner { border-radius: 10px; padding: 10px 14px; font-size: 13px; display: flex; align-items: center; gap: 8px; }
.b-err { background: color-mix(in srgb, var(--danger, #dc2626) 10%, transparent); color: var(--danger, #b91c1c); }
.b-ok { background: color-mix(in srgb, var(--success, #16a34a) 12%, transparent); color: var(--success, #15803d); }
.x { margin-left: auto; background: none; border: 0; cursor: pointer; color: inherit; }
.grid3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 780px) { .grid3 { grid-template-columns: 1fr 1fr; } }
@media (max-width: 480px) { .grid3 { grid-template-columns: 1fr; } }
.lbl { display: block; font-weight: 600; font-size: 12.5px; margin-bottom: 6px; }
.inp { width: 100%; box-sizing: border-box; border: 1px solid var(--border, #cbd5e1); border-radius: 10px; padding: 9px 11px; font-size: 13.5px; background: var(--bg, #f8fafc); color: var(--text, #0f172a); }
.inp:focus { outline: 2px solid var(--primary, #2563eb); border-color: transparent; }
.align-end { display: flex; align-items: flex-end; }
.muted { color: var(--text-2, #64748b); font-weight: 400; }
.small { font-size: 12px; }
.head-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip { border: 1.5px solid var(--border, #cbd5e1); background: var(--bg, #f8fafc); color: var(--text, #0f172a); border-radius: 999px; padding: 6px 13px; font-size: 13px; cursor: pointer; }
.chip.on { background: var(--primary, #2563eb); border-color: var(--primary, #2563eb); color: #fff; }
.search-box { margin-top: 12px; padding: 10px 12px; border-radius: 10px; background: var(--bg, #f8fafc); font-size: 13px; }
.segments { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.seg { font-size: 11.5px; background: var(--surface, #fff); border: 1px solid var(--border, #e2e8f0); border-radius: 6px; padding: 2px 7px; }
.seg small { color: var(--text-2, #64748b); }
.warn { margin-top: 8px; font-size: 12px; color: #b45309; background: color-mix(in srgb, #f59e0b 12%, transparent); border-radius: 8px; padding: 7px 10px; }
.snap-row { display: grid; grid-template-columns: minmax(0, 2fr) minmax(160px, 1fr); gap: 16px; margin-top: 14px; }
@media (max-width: 720px) { .snap-row { grid-template-columns: 1fr; } }
.snap-wrap { position: relative; border-radius: 12px; overflow: hidden; background: #0f172a; min-height: 180px; touch-action: none; cursor: crosshair; user-select: none; }
.snap { display: block; width: 100%; height: auto; margin: 0 auto; }
.snap.placeholder { min-height: 180px; display: flex; align-items: center; justify-content: center; color: #cbd5e1; font-size: 13px; }
.zone { position: absolute; border: 2px solid #22d3ee; background: rgba(34, 211, 238, .16); border-radius: 4px; pointer-events: none; }
.zone span { position: absolute; top: 2px; left: 2px; background: #0891b2; color: #fff; font-size: 10.5px; padding: 1px 6px; border-radius: 4px; white-space: nowrap; }
.zone.draft { border-style: dashed; background: rgba(34, 211, 238, .08); }
.zone-list { display: flex; flex-direction: column; gap: 8px; }
.zone-item { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 13px; border: 1px solid var(--border, #e2e8f0); border-radius: 8px; padding: 6px 9px; }
.submit-row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.btn { border: 0; border-radius: 10px; padding: 10px 18px; font-size: 14px; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 5px; }
.btn:disabled { opacity: .45; cursor: not-allowed; }
.btn-primary { background: var(--primary, #2563eb); color: #fff; }
.btn-ghost { background: transparent; border: 1px solid var(--border, #cbd5e1); color: var(--text, #0f172a); }
.btn-danger { background: transparent; border: 1px solid var(--danger, #fca5a5); color: var(--danger, #dc2626); }
.btn-xs { padding: 5px 11px; font-size: 12.5px; border-radius: 8px; }
.badge { font-size: 11.5px; font-weight: 700; border-radius: 999px; padding: 3px 10px; white-space: nowrap; }
.s-wait { background: #f1f5f9; color: #475569; }
.s-run { background: color-mix(in srgb, #f59e0b 15%, transparent); color: #b45309; }
.s-done { background: color-mix(in srgb, #16a34a 14%, transparent); color: #15803d; }
.s-err { background: color-mix(in srgb, #dc2626 12%, transparent); color: #b91c1c; }
.s-off { background: #f1f5f9; color: #94a3b8; }
.progress-wrap { display: flex; align-items: center; gap: 12px; margin-top: 10px; }
.bar { flex: 1; height: 9px; background: var(--bg, #e2e8f0); border-radius: 999px; overflow: hidden; }
.fill { height: 100%; background: linear-gradient(90deg, var(--primary, #2563eb), #7c3aed); border-radius: 999px; transition: width .6s ease; }
.pct { font-size: 12px; color: var(--text-2, #475569); white-space: nowrap; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.moments { display: flex; flex-direction: column; gap: 8px; }
.moment { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; border: 1px solid var(--border, #e2e8f0); border-radius: 10px; padding: 8px 11px; }
.moment-main { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.moment-thumbs { display: flex; gap: 6px; }
.thumb { width: 104px; height: 66px; object-fit: cover; border-radius: 6px; border: 1px solid var(--border, #e2e8f0); }
.moment-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.job-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; border-bottom: 1px solid var(--border, #eef2f7); padding: 9px 0; }
.job-row:last-child { border-bottom: 0; }
.job-info { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.job-actions { display: flex; gap: 6px; flex-wrap: wrap; }
</style>
