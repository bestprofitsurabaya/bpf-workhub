<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import LoadingState from '../components/LoadingState.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import TabsNav from '../components/TabsNav.vue'
import Icon from '../components/Icon.vue'

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

// ---------------------------------------------------------------- state
const urls = ref('')                 // textarea multi-link (per baris / koma)
const formats = ref([])              // format terpilih
const busy = ref(false)
const loading = ref(true)
const err = ref('')
const ok = ref('')
const jobs = ref([])
let pollTimer = null            // handle setTimeout siklus polling
let pollAbort = null            // AbortController request in-flight
let pollDelay = 10000
const ncConfigured = ref(false)
const showNcForm = ref(false)
const ncForm = ref({ url: '', password: '' })
const ncBusy = ref(false)
const filter = ref('all')            // all | running | done | failed
const copied = ref('')

const KINDS = [
  { key: 'audio', label: 'Audio', icon: 'file', formats: [
    { key: 'mp3', label: 'MP3 192 kbps', hint: 'universal' },
    { key: 'm4a', label: 'M4A (AAC) 128', hint: 'kecil, HP' },
    { key: 'wav', label: 'WAV', hint: 'tanpa kompresi' },
  ]},
  { key: 'video', label: 'Video', icon: 'film', formats: [
    { key: 'mp4', label: 'MP4 720p', hint: 'standar' },
    { key: 'mp4hd', label: 'MP4 1080p', hint: 'HD, berat' },
    { key: 'webm', label: 'WebM', hint: 'ringan' },
    { key: 'mkv', label: 'MKV', hint: 'salin ulang, cepat' },
    // v2.122.0 — untuk TV digital lama yang hanya mengenal MPEG dari USB.
    { key: 'mpeg', label: 'MPEG-2 (TV lama)', hint: '.mpg / USB TV' },
  ]},
]

const STATUS_META = {
  queued: { tone: 'neutral', label: 'Antrean', icon: 'clock' },
  downloading: { tone: 'info', label: 'Unduh', icon: 'download' },
  transcoding: { tone: 'accent', label: 'Konversi', icon: 'settings' },
  done: { tone: 'success', label: 'Selesai', icon: 'check-circle' },
  error: { tone: 'danger', label: 'Gagal', icon: 'alert-triangle' },
  cancelled: { tone: 'neutral', label: 'Dibatalkan', icon: 'x' },
}
const ACTIVE_STATUSES = ['queued', 'downloading', 'transcoding']
const isActive = (status) => ACTIVE_STATUSES.includes(status)
const statusMeta = (status) => STATUS_META[status] || { tone: 'neutral', label: status, icon: 'info' }

const parsedUrls = computed(() =>
  urls.value.split(/[\n,]+/).map(u => u.trim()).filter(Boolean)
)
const canSubmit = computed(() => parsedUrls.value.length > 0 && formats.value.length > 0 && !busy.value)
const urlCount = computed(() => parsedUrls.value.length)

const filteredJobs = computed(() => {
  if (filter.value === 'all') return jobs.value
  if (filter.value === 'running') return jobs.value.filter(j => ACTIVE_STATUSES.includes(j.status))
  if (filter.value === 'done') return jobs.value.filter(j => j.status === 'done')
  return jobs.value.filter(j => j.status === 'error' || j.status === 'cancelled')
})

const runningCount = computed(() =>
  jobs.value.filter(j => ACTIVE_STATUSES.includes(j.status)).length
)

const filterTabs = computed(() => [
  { key: 'all', label: 'Semua' },
  { key: 'running', label: 'Berjalan', count: runningCount.value },
  { key: 'done', label: 'Selesai' },
  { key: 'failed', label: 'Gagal/Batal' },
])

const showLoadError = computed(() => !loading.value && !!err.value && !jobs.value.length)

const fmtSize = (b) => {
  if (!b) return '–'
  if (b < 1024 * 1024) return (b / 1024).toFixed(0) + ' KB'
  if (b < 1024 * 1024 * 1024) return (b / 1024 / 1024).toFixed(1) + ' MB'
  return (b / 1024 / 1024 / 1024).toFixed(2) + ' GB'
}
const fmtTime = (ts) => {
  if (!ts) return ''
  return new Date(ts * 1000).toLocaleString('id-ID', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

// ---------------------------------------------------------------- aksi
function toggleFormat(k) {
  const i = formats.value.indexOf(k)
  if (i >= 0) formats.value.splice(i, 1)
  else formats.value.push(k)
}

async function loadJobs(signal) {
  try {
    const d = await api('/api/transcoder/jobs', { signal })
    jobs.value = d.jobs || []
    ncConfigured.value = !!d.nc_share
  } catch (e) {
    if (e?.name === 'AbortError') return  // pembatalan sadar — bukan error
    err.value = e.message
  }
}

async function saveNcShare() {
  err.value = ''; ok.value = ''
  ncBusy.value = true
  try {
    const d = await api('/api/transcoder/ncshare', { method: 'POST', body: ncForm.value })
    ok.value = d.msg || 'Share publik tersimpan'
    showNcForm.value = false
    ncConfigured.value = true
  } catch (e) { err.value = e.message }
  finally { ncBusy.value = false }
}

async function submit() {
  err.value = ''; ok.value = ''
  if (!canSubmit.value) return
  busy.value = true
  try {
    await api('/api/transcoder/jobs', {
      method: 'POST',
      body: { urls: parsedUrls.value, formats: formats.value },
    })
    ok.value = `Job dibuat — ${urlCount.value} link × ${formats.value.length} format`
    urls.value = ''
    await loadJobs()
  } catch (e) {
    err.value = e.message
  } finally {
    busy.value = false
  }
}

async function cancelJob(j) {
  if (!(await ask(`Batalkan job ${j.id}? Proses unduhan/konversi yang sedang jalan dihentikan.`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    await api(`/api/transcoder/jobs/${j.id}/cancel`, { method: 'POST' })
    await loadJobs()
  } catch (e) { err.value = e.message }
}

async function removeJob(j) {
  const nOut = (j.items || []).reduce((a, it) => a + (it.outputs?.length || 0), 0)
  if (!(await ask(`Hapus job ${j.id}${nOut ? ` beserta ${nOut} berkas hasil` : ''}? Tidak bisa dibatalkan.`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  try {
    await api(`/api/transcoder/jobs/${j.id}`, { method: 'DELETE' })
    await loadJobs()
  } catch (e) { err.value = e.message }
}

async function downloadAll(j) {
  const files = []
  for (const it of j.items || []) {
    for (const o of it.outputs || []) files.push({ job: j.id, file: o.file })
  }
  for (const f of files) {
    const a = document.createElement('a')
    a.href = `/api/transcoder/download/${f.job}/${encodeURIComponent(f.file)}`
    a.download = f.file
    document.body.appendChild(a); a.click(); a.remove()
    await new Promise(r => setTimeout(r, 400))
  }
}

function copyLink(j) {
  const text = (j.items || [])
    .flatMap(it => (it.outputs || []).map(o => `${location.origin}/api/transcoder/download/${j.id}/${encodeURIComponent(o.file)}`))
    .join('\n')
  navigator.clipboard?.writeText(text)
  copied.value = j.id
  setTimeout(() => { copied.value = '' }, 1500)
}

// polling: cepat saat ada job jalan, lambat saat idle;
// JEDA otomatis saat tab hidden (visibilitychange) — request tidak lagi
// "terbang" saat tab ditutup/dipindah sehingga console bersih dari
// FetchEvent/abort noise, sekaligus hemat resource server & baterai.
function schedulePoll(delay = pollDelay) {
  clearTimeout(pollTimer)
  if (document.hidden) return
  pollTimer = setTimeout(pollOnce, delay)
}

async function pollOnce() {
  pollAbort?.abort()
  pollAbort = new AbortController()
  await loadJobs(pollAbort.signal)
  loading.value = false
  pollDelay = runningCount.value ? 2000 : 10000
  schedulePoll(pollDelay)
}

async function retryLoad() {
  loading.value = true
  err.value = ''
  await pollOnce()
}

function onVisibility() {
  if (document.hidden) {
    clearTimeout(pollTimer)
    pollAbort?.abort()
  } else {
    pollOnce()  // tab kembali aktif — segarkan langsung
  }
}

onMounted(async () => {
  document.addEventListener('visibilitychange', onVisibility)
  await pollOnce()
})
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisibility)
  clearTimeout(pollTimer)
  pollAbort?.abort()
})
</script>

<template>
  <div class="page">
    <PageHeader icon="film" title="Transcoder" subtitle="Konversi link YouTube ke berbagai format audio &amp; video — beberapa link sekaligus.">
      <StatusBadge v-if="runningCount" tone="info" icon="settings"
                   :label="`${runningCount} job berjalan`" />
      <button class="btn btn-sm" :aria-expanded="showNcForm" @click="showNcForm = !showNcForm">
        <Icon name="globe" :size="16" />
        {{ ncConfigured ? 'Share publik: aktif' : 'Share publik: belum diset' }}
      </button>
    </PageHeader>

    <div v-if="err && !showLoadError" class="alert alert-error banner" role="alert">
      <Icon name="alert-triangle" :size="16" />
      <span>{{ err }}</span>
      <button class="alert-close" aria-label="Tutup pesan" title="Tutup pesan" @click="err = ''">
        <Icon name="x" :size="16" />
      </button>
    </div>
    <div v-if="ok" class="alert alert-success banner" role="status">
      <Icon name="check-circle" :size="16" />
      <span>{{ ok }}</span>
      <button class="alert-close" aria-label="Tutup pesan" title="Tutup pesan" @click="ok = ''">
        <Icon name="x" :size="16" />
      </button>
    </div>

    <!-- ===================== FORM SUBMIT ===================== -->
    <SectionCard title="Job Baru" icon="plus">
      <div class="grid2">
        <div class="field">
          <label for="tc-urls">
            <Icon name="link" :size="14" /> Link YouTube
            <span class="muted">(satu per baris atau koma, maks 10)</span>
          </label>
          <textarea id="tc-urls" v-model="urls" rows="5" class="textarea urls-input"
            placeholder="https://www.youtube.com/watch?v=...&#10;https://youtu.be/...&#10;https://www.youtube.com/watch?v=..."></textarea>
          <div class="hint-row">
            <span class="tnum" :class="{ over: urlCount > 10 }">{{ urlCount }}/10 link</span>
            <button v-if="urlCount" class="btn btn-sm" @click="urls = ''">Bersihkan</button>
          </div>
        </div>
        <div class="field">
          <div class="field-label">
            <Icon name="box" :size="14" /> Format Output
            <span class="muted">(boleh lebih dari satu)</span>
          </div>
          <div v-for="g in KINDS" :key="g.key" class="fgroup">
            <div class="flabel">
              <Icon :name="g.icon" :size="14" /> {{ g.label }}
            </div>
            <div class="chips">
              <button v-for="f in g.formats" :key="f.key" type="button"
                class="chip format-chip" :class="{ on: formats.includes(f.key) }"
                :aria-pressed="formats.includes(f.key)"
                @click="toggleFormat(f.key)">
                {{ f.label }} <small>{{ f.hint }}</small>
              </button>
            </div>
          </div>
        </div>
      </div>
      <div class="actions">
        <button class="btn btn-primary" :disabled="!canSubmit" @click="submit">
          <Icon name="refresh" :size="16" />
          {{ busy ? 'Membuat job…' : `Mulai Konversi${urlCount ? ` (${urlCount} link)` : ''}` }}
        </button>
        <span class="muted note">
          Hasil tersimpan di server 48 jam — unduh sebelum terhapus otomatis.
          <template v-if="ncConfigured"> Salinan otomatis diunggah ke <strong>share publik Nextcloud</strong> (tautan bisa dibagikan).</template>
        </span>
      </div>

      <div v-if="showNcForm" class="ncform">
        <div class="field">
          <label for="tc-nc-url">
            <Icon name="link" :size="14" /> URL share publik Nextcloud
            <span class="muted">(mis. https://nasbpfsby.duckdns.org/index.php/s/H6ja3kDFts3aCke)</span>
          </label>
          <input id="tc-nc-url" v-model="ncForm.url" class="input" placeholder="https://…/index.php/s/…" />
        </div>
        <div class="field">
          <label for="tc-nc-pass">
            <Icon name="lock" :size="14" /> Password share
            <span class="muted">(opsional, bila share diproteksi)</span>
          </label>
          <input id="tc-nc-pass" v-model="ncForm.password" type="password" class="input" autocomplete="new-password" />
        </div>
        <div class="hint-row">
          <button class="btn btn-primary btn-sm" :disabled="ncBusy || !ncForm.url" @click="saveNcShare">
            <Icon name="save" :size="14" /> {{ ncBusy ? 'Menyimpan…' : 'Simpan' }}
          </button>
          <button class="btn btn-sm" @click="showNcForm = false">Tutup</button>
        </div>
        <p class="muted small" style="margin-top:8px">
          Hasil job berikutnya otomatis diunggah ke share ini dan mendapat tautan unduh publik. Admin only.
        </p>
      </div>
    </SectionCard>

    <!-- ===================== DAFTAR JOB ===================== -->
    <SectionCard title="Histori &amp; Hasil" icon="history">
      <TabsNav :items="filterTabs" :model-value="filter" aria-label="Filter status job"
               @update:model-value="filter = $event" />
      <LoadingState v-if="loading" label="Memuat job transcoder…" />
      <ErrorState v-else-if="showLoadError" :message="err" @retry="retryLoad" />
      <template v-else>
        <EmptyState v-if="!filteredJobs.length" icon="inbox"
          :message="jobs.length ? 'Tidak ada job pada filter ini' : 'Belum ada job'"
          hint="Tempel link YouTube di atas lalu pilih format output." />

        <div v-for="j in filteredJobs" :key="j.id" class="job">
          <div class="job-head">
            <div class="job-id">
              <StatusBadge :tone="statusMeta(j.status).tone" :icon="statusMeta(j.status).icon"
                           :label="statusMeta(j.status).label" />
              <strong class="tnum">{{ j.id }}</strong>
              <span class="muted">· {{ (j.urls || []).length }} link · {{ (j.formats || []).join(', ') }} · {{ fmtTime(j.created_at) }}</span>
            </div>
            <div class="job-actions">
              <button v-if="isActive(j.status)" class="btn btn-sm" @click="cancelJob(j)">
                <Icon name="x" :size="14" /> Batalkan
              </button>
              <button v-if="j.status === 'done'" class="btn btn-sm" @click="downloadAll(j)">
                <Icon name="download" :size="14" /> Unduh semua
              </button>
              <button v-if="j.status === 'done'" class="btn btn-sm" @click="copyLink(j)">
                <Icon :name="copied === j.id ? 'check-circle' : 'link'" :size="14" />
                {{ copied === j.id ? 'Tersalin' : 'Salin tautan' }}
              </button>
              <button v-if="['done','error','cancelled'].includes(j.status)"
                      class="btn btn-sm text-danger" @click="removeJob(j)">
                <Icon name="trash" :size="14" /> Hapus
              </button>
            </div>
          </div>

          <div class="progress-wrap" v-if="isActive(j.status)">
            <div class="bar" role="progressbar" :aria-label="`Progres job ${j.id}`"
                 :aria-valuenow="j.progress || 0" aria-valuemin="0" aria-valuemax="100">
              <div class="fill" :style="{ width: Math.max(j.progress, 3) + '%' }"
                   :class="{ pulse: j.status !== 'queued' }"></div>
            </div>
            <span class="pct">{{ j.stage }} {{ j.progress ? j.progress + '%' : '' }}</span>
          </div>
          <div v-else-if="j.stage" class="muted small">{{ j.stage }}</div>

          <div class="items">
            <div v-for="(it, i) in j.items" :key="i" class="item" :class="'it-' + it.status">
              <div class="item-title">
                <Icon :name="it.status === 'done' ? 'file' : it.status === 'error' ? 'alert-triangle' : 'clock'"
                      :size="15" />
                <span class="t">{{ it.title || it.url }}</span>
                <span v-if="it.error" class="err" :title="it.error">— {{ it.error }}</span>
              </div>
              <div class="outputs">
                <a v-for="o in it.outputs" :key="o.file"
                  class="out" :href="`/api/transcoder/download/${j.id}/${encodeURIComponent(o.file)}`"
                  :download="o.file" :title="`Unduh ${o.label} (${fmtSize(o.size)})`">
                  <Icon :name="o.kind === 'audio' ? 'file' : 'film'" :size="14" />
                  {{ o.label }} <small>{{ fmtSize(o.size) }}</small>
                  <Icon name="download" :size="14" />
                </a>
                <span v-if="it.status !== 'error' && !it.outputs.length" class="muted small">menyiapkan…</span>
              </div>
              <div v-if="j.nc?.urls?.length && i === j.items.length - 1" class="nclinks">
                <div class="nclabel"><Icon name="globe" :size="14" /> Tautan publik (bisa dibagikan keluar):</div>
                <template v-if="j.nc?.purged !== true">
                  <a v-for="(u, k) in j.nc.urls" :key="k" :href="u" target="_blank" rel="noopener" class="nclink">{{ u }}</a>
                </template>
                <span v-else class="muted small">Salinan share publik sudah dibersihkan (retensi) — tautan lama tidak lagi berlaku.</span>
                <span v-if="j.nc?.failed" class="err small">
                  <Icon name="alert-triangle" :size="14" /> sebagian unggahan gagal — gunakan unduhan lokal
                </span>
              </div>
            </div>
          </div>
        </div>
      </template>
    </SectionCard>
  </div>
  <ConfirmDialog ref="confirmRef" />
</template>

<style scoped>
.page { display: flex; flex-direction: column; gap: 16px; }
.banner { display: flex; align-items: center; gap: 8px; margin-bottom: 0; }
.alert-close {
  margin-left: auto; background: none; border: 0; cursor: pointer; color: inherit;
  padding: 2px; display: inline-flex; border-radius: 6px;
}
.alert-close:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; align-items: start; }
@media (max-width: 860px) { .grid2 { grid-template-columns: 1fr; } }
.muted { color: var(--text-3); font-weight: 400; }
.small { font-size: 12px; }
.field-label { display: flex; align-items: center; gap: 5px; font-size: 11px; font-weight: 600; color: var(--text-2); }
.urls-input { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; resize: vertical; }
.hint-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 2px; font-size: 12px; color: var(--text-2); }
.over { color: var(--danger); font-weight: 700; }
.fgroup { margin-bottom: 12px; }
.flabel { display: flex; align-items: center; gap: 5px; font-size: 12px; font-weight: 700; margin-bottom: 6px; color: var(--text-2); }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.format-chip {
  border: 1.5px solid var(--border); background: var(--surface-2); color: var(--text);
  border-radius: 999px; padding: 6px 13px; font-size: 13px; cursor: pointer;
  transition: border-color .15s, background .15s, color .15s;
  display: inline-flex; gap: 6px; align-items: baseline;
}
.format-chip small { font-size: 10.5px; opacity: .65; }
.format-chip:hover { border-color: var(--primary); }
.format-chip.on { background: var(--primary); border-color: var(--primary); color: #fff; }
.format-chip.on small { opacity: .8; }
.format-chip:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.actions { display: flex; align-items: center; gap: 14px; margin-top: 16px; flex-wrap: wrap; font-size: 12.5px; }
.note { font-size: 12.5px; flex: 1; min-width: 220px; }
.ncform { margin-top: 14px; border: 1px dashed var(--border); border-radius: 10px; padding: 14px; background: var(--surface-2); }
.job { border: 1px solid var(--border); border-radius: 12px; padding: 13px 15px; margin-top: 12px; }
.job-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.job-id { display: flex; align-items: center; gap: 8px; font-size: 13.5px; flex-wrap: wrap; }
.job-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.text-danger { color: var(--danger); }
.text-danger:hover { border-color: var(--danger); background: color-mix(in srgb, var(--danger) 8%, var(--surface)); }
.progress-wrap { display: flex; align-items: center; gap: 12px; margin: 12px 0 4px; }
.bar { flex: 1; height: 9px; background: var(--surface-2); border-radius: 999px; overflow: hidden; }
.fill { height: 100%; background: linear-gradient(90deg, var(--primary), #7c3aed); border-radius: 999px; transition: width .6s ease; }
.fill.pulse { animation: shimmer 1.6s linear infinite; background-size: 200% 100%; }
@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
.pct { font-size: 12px; color: var(--text-2); white-space: nowrap; font-variant-numeric: tabular-nums; }
.items { margin-top: 10px; display: flex; flex-direction: column; gap: 8px; }
.item { border: 1px solid var(--border); border-radius: 10px; padding: 9px 12px; }
.it-error { border-color: color-mix(in srgb, var(--danger) 30%, transparent); background: color-mix(in srgb, var(--danger) 4%, transparent); }
.item-title { display: flex; gap: 8px; align-items: center; font-size: 13.5px; flex-wrap: wrap; color: var(--text-2); }
.item-title .t { font-weight: 600; color: var(--text); word-break: break-word; }
.err { font-size: 12px; color: var(--danger); display: inline-flex; align-items: center; gap: 4px; }
.outputs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 7px; }
.out { display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 600; text-decoration: none; border: 1px solid var(--border); border-radius: 8px; padding: 5px 11px; color: var(--text); transition: border-color .15s, color .15s; }
.out small { font-weight: 400; opacity: .65; font-variant-numeric: tabular-nums; }
.out:hover { border-color: var(--primary); color: var(--primary); }
.out:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.nclinks { margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--border); }
.nclabel { display: flex; align-items: center; gap: 4px; font-size: 12px; font-weight: 700; color: var(--text-2); margin-bottom: 4px; }
.nclink { display: block; font-size: 11.5px; color: var(--primary); text-decoration: none; word-break: break-all; padding: 2px 0; }
.nclink:hover { text-decoration: underline; }
@media (prefers-reduced-motion: reduce) {
  .fill { transition: none; }
  .fill.pulse { animation: none; }
}
</style>
