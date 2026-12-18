<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import TabsNav from '../components/TabsNav.vue'
import SectionCard from '../components/SectionCard.vue'
import StatCard from '../components/StatCard.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import EmptyState from '../components/EmptyState.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import Icon from '../components/Icon.vue'
import Modal from '../components/Modal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import FilterBar from '../components/FilterBar.vue'

// --- State ---
const loading = ref(true)
const err = ref('')
const msg = ref('')
const msgType = ref('success')
const busy = ref(false)

function flash(text, type = 'success') {
  msg.value = text
  msgType.value = type
  window.clearTimeout(flash._t)
  flash._t = window.setTimeout(() => { msg.value = '' }, 6000)
}
const activeTab = ref('dashboard')
const showOnboarding = ref(false)

// Dashboard stats
const analytics = ref({ total_articles: 0, by_site: {}, by_date: {} })
const schedule = ref({ optimal_time: '', published_today: 0, can_publish: true, daily_limit: 10 })
const scraperSettings = ref({ daily_limit: 10 })
const historyList = ref([])

// Sites
const sites = ref([])
const showSiteForm = ref(false)
const siteForm = ref({ name: '', wp_url: '', wp_media_url: '', username: '', app_password: '', branch_code: '' })
const showFormPassword = ref(false)

const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)
const showCardPassword = reactive({}) // {siteName: true/false}

// Scraper
const scrapePages = ref(2)
const selectedSource = ref('all')
const articles = ref([])
const scrapeBusy = ref(false)
const selectedArticles = ref(new Set())
const sourceFilter = ref('all') // filter articles by source
const filteredArticles = computed(() => {
  if (sourceFilter.value === 'all') return articles.value
  return articles.value.filter(a => a.source === sourceFilter.value)
})
const sourceCount = computed(() => {
  const counts = { all: articles.value.length, newsmaker: 0, detik_finance: 0 }
  articles.value.forEach(a => { if (counts[a.source] !== undefined) counts[a.source]++ })
  return counts
})
const sourceLabel = (src) => ({ newsmaker: 'Newsmaker.id', detik_finance: 'Detik Finance' })[src] || src

// Upload
const selectedSite = ref('')
const uploadBusy = ref(false)
const uploadResult = ref(null)
const uploadLog = ref([])
const showUploadLog = ref(false)
const settings = ref({
  backlinks: true, max_backlinks: 3, seo_optimize: true,
  static_tags: 'newsmaker.id, Market, Geopolitics, Financial News',
  rank_math_keywords: true,
  rank_math_description_tpl: '',
  rank_math_title_tpl: '',
})

// Progress
const progress = ref(null)
const progressInterval = ref(null)

// Duplicates
const dupSite = ref('')
const duplicates = ref([])
const dupBusy = ref(false)
// Bulk cleanup duplikat (keep terbaru per grup)
const cleanupBusy = ref(false)
const cleanupDone = ref(0)   // total terhapus pada sesi loop ini
const cleanupStartTs = ref(0) // guard anti-loop: reset saat checkDuplicates

// Backlinks
const showBacklinks = ref(false)
const authoritySites = ref({})
const keywordMapping = ref({})
const newKeyword = ref('')
const newSiteName = ref('')

// History modal
const showHistory = ref(false)
const historyFilter = ref({ date_from: '', date_to: '', action: '' })
const historyBusy = ref(false)

// Log
const logs = ref([])
const showLog = ref(false)
const logLevelFilter = ref('')
const logCategoryFilter = ref('')
const filteredLogs = computed(() => {
  let out = logs.value
  if (logLevelFilter.value) out = out.filter(l => l.level === logLevelFilter.value)
  if (logCategoryFilter.value) out = out.filter(l => (l.category || '').toUpperCase() === logCategoryFilter.value)
  return out
})
const logCategories = computed(() => {
  const set = new Set()
  logs.value.forEach(l => { if (l.category) set.add(String(l.category).toUpperCase()) })
  return [...set].sort()
})
function logLevelColor(level) {
  const colors = {
    ERROR: 'var(--danger)', WARNING: 'var(--warning)', INFO: 'var(--success)',
    DEBUG: 'var(--text-3)', CRITICAL: 'var(--danger)',
  }
  return colors[level] || 'var(--text-3)'
}
function formatLogTime(ts) {
  if (!ts) return ''
  try {
    const d = new Date(ts)
    return d.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch { return ts }
}

// Report
const reportArticles = ref([])
const reportSummary = ref({ total: 0, new: 0, updated: 0, error: 0, avg_seo: 0 })
const reportFilter = ref({ date_from: '', date_to: '', site: '', status: '', source: '', search: '' })
const reportFilterOptions = ref({ sites: [], sources: [] })
const reportBusy = ref(false)

// FAB
const showFab = ref(false)

// --- Computed ---
const siteNames = computed(() => sites.value.map(s => s.name))
const selectedCount = computed(() => selectedArticles.value.size)
const tabList = [
  { key: 'dashboard', icon: 'dashboard', label: 'Dashboard' },
  { key: 'sites', icon: 'globe', label: 'Sites' },
  { key: 'scrape', icon: 'search', label: 'Scrape' },
  { key: 'upload', icon: 'upload', label: 'Upload' },
  { key: 'seo', icon: 'link', label: 'SEO' },
  { key: 'analytics', icon: 'chart', label: 'Analytics' },
  { key: 'report', icon: 'list', label: 'Report' },
]
const onboardingTasks = [
  { icon: 'globe', text: 'Add WordPress Site', done: computed(() => sites.value.length > 0) },
  { icon: 'power', text: 'Test Connection', done: computed(() => false) },
  { icon: 'link', text: 'Configure Backlinks', done: computed(() => Object.keys(keywordMapping.value).length > 0) },
  { icon: 'search', text: 'Scrape Articles', done: computed(() => articles.value.length > 0) },
  { icon: 'upload', text: 'Upload to WordPress', done: computed(() => (uploadResult.value?.new_posts || 0) + (uploadResult.value?.updated_posts || 0) > 0) },
  { icon: 'chart', text: 'View Analytics', done: computed(() => false) },
]
const onboardingProgress = computed(() => {
  const done = onboardingTasks.filter(t => t.done.value).length
  return Math.round((done / onboardingTasks.length) * 100)
})

// --- Load ---
async function loadSites() {
  loading.value = true; err.value = ''
  try {
    sites.value = await api('/api/scraper/sites')
    if (!sites.value.length) showOnboarding.value = true
  } catch (e) { err.value = e.message }
  finally { loading.value = false }
}

async function loadDashboard() {
  try {
    const [a, s, h, st] = await Promise.all([
      api('/api/scraper/analytics'),
      api('/api/scraper/schedule'),
      api('/api/scraper/history?limit=10'),
      api('/api/scraper/settings'),
    ])
    analytics.value = a
    schedule.value = s
    historyList.value = h.history || []
    scraperSettings.value = st
  } catch { /* noop */ }
}

async function saveDailyLimit() {
  try {
    const r = await api('/api/scraper/settings', { method: 'POST', body: { daily_limit: scraperSettings.value.daily_limit } })
    if (r.ok) {
      schedule.value.daily_limit = r.settings.daily_limit
      flash(`Limit diubah ke ${r.settings.daily_limit}/hari`)
    }
  } catch (e) { flash(e.message, 'error') }
}

// --- Progress ---
async function pollProgress(taskId) {
  if (progressInterval.value) clearInterval(progressInterval.value)
  progress.value = { stage: 'start', progress: 0, message: 'Memulai...', total: 0, current: 0 }
  progressInterval.value = setInterval(async () => {
    try {
      const r = await api(`/api/scraper/progress/${taskId}`)
      if (r.ok) {
        progress.value = r
        if (r.stage === 'done') { clearInterval(progressInterval.value); progressInterval.value = null }
      }
    } catch { /* ignore */ }
  }, 800)
}

// --- WP Site Management ---
function openSiteForm(site) {
  siteForm.value = site ? { ...site } : { name: '', wp_url: '', wp_media_url: '', username: '', app_password: '', branch_code: '' }
  showSiteForm.value = true
}
async function saveSite() {
  busy.value = true; msg.value = ''
  try {
    const body = { ...siteForm.value }
    if (!body.app_password && body.name) delete body.app_password
    await api('/api/scraper/sites', { method: 'POST', body })
    flash('Site disimpan'); showSiteForm.value = false; await loadSites()
  } catch (e) { flash(e.message, 'error') }
  finally { busy.value = false }
}
async function deleteSite(name) {
  if (!(await ask(`Hapus "${name}"?`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  busy.value = true
  try { await api(`/api/scraper/sites/${encodeURIComponent(name)}`, { method: 'DELETE' }); flash(`"${name}" dihapus`); await loadSites() }
  catch (e) { flash(e.message, 'error') }
  finally { busy.value = false }
}
async function testConnection(site) {
  flash('Menguji koneksi...', 'info')
  try {
    const r = await api('/api/scraper/test-connection', { method: 'POST', body: { site_name: site.name } })
    flash(r.message || (r.ok ? 'Koneksi berhasil' : 'Koneksi gagal'), r.ok ? 'success' : 'error')
  } catch (e) { flash(e.message, 'error') }
}
async function testFromForm() {
  flash('Menguji koneksi...', 'info')
  try {
    const r = await api('/api/scraper/test-connection', {
      method: 'POST',
      body: { wp_url: siteForm.value.wp_url, username: siteForm.value.username, app_password: siteForm.value.app_password }
    })
    flash(r.message || (r.ok ? 'Koneksi berhasil' : 'Koneksi gagal'), r.ok ? 'success' : 'error')
  } catch (e) { flash(e.message, 'error') }
}

// --- Scrape ---
async function scrapeArticles() {
  scrapeBusy.value = true; msg.value = ''; articles.value = []; selectedArticles.value = new Set()
  const taskId = `scrape_${Date.now()}`
  pollProgress(taskId)
  try {
    const r = await api(`/api/scraper/check?task_id=${taskId}`, { method: 'POST', body: { pages: scrapePages.value, source: selectedSource.value } })
    articles.value = r.articles || []
    // Auto-select all
    articles.value.forEach((_, i) => selectedArticles.value.add(i))
    flash(r.ok ? `${r.count} artikel ditemukan` : 'Tidak ada artikel', r.ok ? 'success' : 'info')
  } catch (e) { flash(e.message, 'error') }
  finally { scrapeBusy.value = false }
}

function toggleArticle(idx) {
  const s = new Set(selectedArticles.value)
  s.has(idx) ? s.delete(idx) : s.add(idx)
  selectedArticles.value = s
}
function toggleAllArticles() {
  const visible = filteredArticles.value
  const allSelected = visible.every(a => selectedArticles.value.has(articles.value.indexOf(a)))
  if (allSelected) {
    visible.forEach(a => selectedArticles.value.delete(articles.value.indexOf(a)))
  } else {
    visible.forEach(a => selectedArticles.value.add(articles.value.indexOf(a)))
  }
  selectedArticles.value = new Set(selectedArticles.value)
}

// --- Upload ---
async function uploadToWP() {
  if (!selectedSite.value) { flash('Pilih site', 'info'); return }
  const toUpload = articles.value.filter((_, i) => selectedArticles.value.has(i))
  if (!toUpload.length) { flash('Pilih artikel', 'info'); return }
  uploadBusy.value = true; msg.value = ''; uploadResult.value = null; uploadLog.value = []; showUploadLog.value = true
  const taskId = `upload_${Date.now()}`
  pollProgress(taskId)
  try {
    const r = await api(`/api/scraper/upload?task_id=${taskId}`, {
      method: 'POST',
      body: { site_name: selectedSite.value, articles: toUpload, settings: { ...settings.value } },
    })
    uploadResult.value = r
    uploadLog.value.push({ time: new Date().toLocaleTimeString('id-ID'), type: 'success', text: `Selesai: ${r.new_posts} baru, ${r.updated_posts} update` })
    if (r.errors?.length) r.errors.forEach(e => uploadLog.value.push({ time: new Date().toLocaleTimeString('id-ID'), type: 'error', text: e }))
    flash(`${r.new_posts} baru, ${r.updated_posts} update`)
    loadDashboard()
  } catch (e) { flash(e.message, 'error') }
  finally { uploadBusy.value = false }
}

// --- Duplicates ---
async function checkDuplicates() {
  if (!dupSite.value) return
  dupBusy.value = true; duplicates.value = []
  // reset status sesi cleanup saat site diganti / pengecekan baru dimulai
  if (cleanupStartTs.value && Date.now() - cleanupStartTs.value > 10 * 60 * 1000) {
    cleanupDone.value = 0; cleanupStartTs.value = 0
  }
  try { duplicates.value = (await api('/api/scraper/duplicates', { method: 'POST', body: { site_name: dupSite.value } })).duplicates || [] }
  catch { /* noop */ }
  finally { dupBusy.value = false }
}
// post_ids terurut TERBARU-dulu (elemen pertama = keep). Dulu bug: seluruh
// anggota grup dikirim → artikel bisa hilang total. Kini keep_ids dilindungi
// server + klien hanya mengirim sisanya.
async function deleteDuplicate(postIds) {
  if (!postIds?.length) return
  const keepId = postIds[0]
  const toDelete = postIds.slice(1)
  if (!toDelete.length) { flash('Hanya ada 1 post di grup ini — tidak ada yang perlu dihapus', 'info'); return }
  if (!(await ask(`Hapus ${toDelete.length} duplikat dan simpan 1 terbaru (post #${keepId})?`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  dupBusy.value = true
  try {
    const r = await api('/api/scraper/duplicates/delete', {
      method: 'POST',
      body: { site_name: dupSite.value, post_ids: toDelete, keep_ids: [keepId] },
    })
    flash(`${r.deleted} duplikat dihapus${r.failed ? `, ${r.failed} gagal` : ''} — tersimpan post #${keepId}`)
    await checkDuplicates()
    loadLog()
  }
  catch (e) { flash(e.message, 'error') }
  finally { dupBusy.value = false }
}
// Bulk cleanup: hapus SEMUA duplikat di site (keep terbaru per grup).
// Server memproses maks 150 hapus per request, jadi di-loop sampai remaining=0.
async function cleanupAllDuplicates() {
  if (!dupSite.value || cleanupBusy.value) return
  if (!(await ask(`Hapus SEMUA artikel duplikat di "${dupSite.value}"?\n\nHanya duplikat yang dihapus — dari tiap grup duplikat, artikel TERBARU dipertahankan. Tindakan ini PERMANEN.`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  cleanupBusy.value = true
  if (!cleanupStartTs.value) { cleanupDone.value = 0; cleanupStartTs.value = Date.now() }
  try {
    let rounds = 0
    while (rounds < 40) {
      rounds++
      if (Date.now() - cleanupStartTs.value > 10 * 60 * 1000) { flash('Loop cleanup dihentikan (>10 menit). Cek ulang dan lanjutkan jika perlu.', 'info'); break }
      const r = await api('/api/scraper/duplicates/cleanup', {
        method: 'POST',
        body: { site_name: dupSite.value },
      })
      cleanupDone.value += r.deleted || 0
      flash(`Cleanup berjalan: ${cleanupDone.value} duplikat terhapus...`, 'info')
      if (!r.remaining || !r.deleted) break
    }
    flash(`Cleanup selesai: ${cleanupDone.value} duplikat dihapus dari "${dupSite.value}"`)
    await checkDuplicates()
    loadLog()
  }
  catch (e) { flash(e.message, 'error') }
  finally { cleanupBusy.value = false; cleanupStartTs.value = 0 }
}

// --- Delete All ---
async function deleteAllPosts() {
  if (!dupSite.value || dupBusy.value) return
  const dupCount = duplicates.value.reduce((s, d) => s + (d.count || 0), 0)
  const summary = duplicates.value.length
    ? `Ringkasan cek terakhir: ${dupCount} post dalam ${duplicates.value.length} grup duplikat. PERHATIAN: SEMUA post di site ini akan dihapus, bukan hanya duplikat.`
    : 'PERHATIAN: SEMUA post di site ini akan dihapus (bukan hanya duplikat). Jalankan Check dulu untuk ringkasan.'
  // Confirm 1: summary + permanence warning
  if (!(await ask(`Hapus SEMUA post di "${dupSite.value}"?\n\n${summary}\nTindakan ini PERMANEN dan tidak bisa dibatalkan!`, { confirmText: 'Ya, lanjutkan', danger: true }))) return
  // Confirm 2: typed confirmation token
  const token = (await ask(`Konfirmasi final: ketik "HAPUS SEMUA" untuk menghapus semua post di "${dupSite.value}":`, {
    title: 'Konfirmasi final',
    confirmText: 'Hapus semua',
    danger: true,
    input: true,
    required: true,
    value: '',
    placeholder: 'HAPUS SEMUA',
  }) || '').trim().toUpperCase()
  if (token !== 'HAPUS SEMUA') return
  dupBusy.value = true
  try {
    const r = await api('/api/scraper/duplicates/delete-all', {
      method: 'POST',
      body: { site_name: dupSite.value, confirm: token },
    })
    flash(`Hapus semua selesai: ${r.deleted}/${r.total_posts} post dihapus${r.truncated ? ' (jumlah post melebihi batas paginasi)' : ''}`)
    await checkDuplicates()
    // Activity log: refresh agar aksi ini langsung tampil (siapa menghapus apa).
    loadLog()
  }
  catch (e) { flash(e.message, 'error') }
  finally { dupBusy.value = false }
}

// --- Backlinks ---
async function loadBacklinks() {
  try { const r = await api('/api/scraper/backlinks'); authoritySites.value = r.authority_sites || {}; keywordMapping.value = r.keyword_mapping || {} } catch { /* noop */ }
}
function openBacklinksModal() { loadBacklinks(); showBacklinks.value = true }
async function saveKeywordMapping() {
  if (!newKeyword.value || !newSiteName.value) return
  busy.value = true
  try { await api('/api/scraper/backlinks/add-keyword', { method: 'POST', body: { keyword: newKeyword.value, site_name: newSiteName.value } }); keywordMapping.value[newKeyword.value] = newSiteName.value; newKeyword.value = ''; newSiteName.value = '' }
  catch { /* noop */ }
  finally { busy.value = false }
}

// --- History ---
async function loadHistory() {
  historyBusy.value = true
  try { const p = new URLSearchParams(); if (historyFilter.value.date_from) p.set('date_from', historyFilter.value.date_from); if (historyFilter.value.date_to) p.set('date_to', historyFilter.value.date_to); if (historyFilter.value.action) p.set('action', historyFilter.value.action); historyList.value = (await api(`/api/scraper/history?${p}`)).history || [] }
  catch { historyList.value = [] }
  finally { historyBusy.value = false }
}

// --- Log ---
async function loadLog() { try { logs.value = await api('/api/scraper/log?limit=100') } catch { logs.value = [] } }
function openLog() { loadLog(); showLog.value = true }

// --- Report ---
async function loadReport() {
  reportBusy.value = true
  try {
    const params = new URLSearchParams()
    for (const [k, v] of Object.entries(reportFilter.value)) {
      if (v) params.set(k, v)
    }
    const r = await api(`/api/scraper/report?${params}`)
    reportArticles.value = r.articles || []
    reportSummary.value = r.summary || {}
    reportFilterOptions.value = r.filter_options || { sites: [], sources: [] }
  } catch { reportArticles.value = [] }
  finally { reportBusy.value = false }
}

function exportReportCSV() {
  const params = new URLSearchParams()
  for (const [k, v] of Object.entries(reportFilter.value)) {
    if (v) params.set(k, v)
  }
  window.open(`/api/scraper/report/export?${params}`, '_blank')
}

function resetReportFilter() {
  reportFilter.value = { date_from: '', date_to: '', site: '', status: '', source: '', search: '' }
  loadReport()
}

// --- Tab & tabel report ---
function selectTab(key) {
  activeTab.value = key
  if (key === 'report') loadReport()
}

const reportColumns = [
  { key: 'uploaded', label: 'Tanggal' },
  { key: 'title', label: 'Judul' },
  { key: 'category', label: 'Kategori' },
  { key: 'source', label: 'Sumber' },
  { key: 'status', label: 'Status' },
  { key: 'seo', label: 'SEO' },
  { key: 'site', label: 'Site' },
]
const reportRows = computed(() => reportArticles.value.map((a, i) => ({ ...a, __rowKey: a.id ?? i })))

async function clearLog() {
  try {
    await api('/api/scraper/log', { method: 'DELETE' })
    logs.value = []
    flash('Log dibersihkan')
  } catch (e) {
    flash(e.message, 'error')
  }
}

// --- SEO Score Visual ---
function seoColor(score) { return score >= 80 ? 'var(--success)' : score >= 60 ? 'var(--warning)' : 'var(--danger)' }

onMounted(() => { loadSites(); loadDashboard() })
</script>

<template>
  <div class="scraper-app">
    <PageHeader icon="newspaper" title="News Scraper"
                subtitle="Kelola sumber berita, scraping, upload WordPress, dan laporan SEO.">
      <StatusBadge v-if="schedule.can_publish" tone="success" dot label="Siap Publish" />
      <StatusBadge v-else tone="warning" icon="clock"
                   :label="`Jeda — ${schedule.published_today}/${schedule.daily_limit || 10} hari ini`" />
      <span v-if="schedule.optimal_time" class="optimal-time tnum">
        <Icon name="clock" :size="14" /> {{ schedule.optimal_time }}
      </span>
      <button class="btn-icon" aria-label="Log aktivitas" title="Log aktivitas" @click="openLog">
        <Icon name="log" :size="18" />
      </button>
      <button class="btn-icon" aria-label="Panduan memulai" title="Panduan memulai"
              @click="showOnboarding = true">
        <Icon name="help" :size="18" />
      </button>
    </PageHeader>

    <TabsNav :items="tabList" :model-value="activeTab" aria-label="Menu News Scraper"
             @update:model-value="selectTab" />

    <!-- Progress Bar -->
    <div v-if="progress && progress.stage !== 'done'" class="card card-pad progress-card"
         role="status" aria-live="polite">
      <div class="progress-header">
        <span class="progress-msg">
          <Icon name="clock" :size="15" /> {{ progress.message || 'Memproses...' }}
        </span>
        <span class="progress-pct tnum">{{ progress.progress }}%</span>
      </div>
      <div class="progress-bar" role="progressbar" aria-label="Progres tugas scraper"
           :aria-valuenow="Number(progress.progress) || 0" aria-valuemin="0" aria-valuemax="100">
        <div class="progress-fill" :style="{ width: (Number(progress.progress) || 0) + '%' }"></div>
      </div>
      <div class="progress-footer">
        <span>{{ progress.stage }}</span>
        <span v-if="progress.total" class="tnum">{{ progress.current }}/{{ progress.total }}</span>
      </div>
    </div>

    <!-- Message -->
    <div v-if="msg" class="alert"
         :class="msgType === 'error' ? 'alert-error' : msgType === 'info' ? 'alert-info' : 'alert-success'"
         :role="msgType === 'error' ? 'alert' : 'status'" aria-live="polite">
      <Icon :name="msgType === 'error' ? 'alert-triangle' : msgType === 'info' ? 'info' : 'check-circle'"
            :size="16" /> {{ msg }}
    </div>

    <LoadingState v-if="loading" label="Memuat data scraper…" />
    <ErrorState v-else-if="err" :message="err" @retry="loadSites" />

    <template v-else>
      <!-- ===== TAB: DASHBOARD ===== -->
      <section v-if="activeTab === 'dashboard'" id="panel-dashboard" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-dashboard">
        <div class="stat-grid">
          <StatCard icon="file" label="Artikel Published" :value="analytics.total_articles" color="#2563eb" />
          <StatCard icon="calendar" label="Publish Hari Ini"
                    :value="`${schedule.published_today}/${schedule.daily_limit || 10}`" color="#059669" />
          <StatCard icon="globe" label="WordPress Sites" :value="sites.length" color="#0891b2" />
          <StatCard icon="link" label="Keyword Mappings"
                    :value="Object.keys(keywordMapping).length" color="#7c3aed" />
        </div>

        <!-- Settings -->
        <SectionCard title="Pengaturan" icon="settings">
          <div class="scrape-controls" style="align-items:flex-end;">
            <div class="field" style="min-width:160px;">
              <label for="scraper-daily-limit">Limit Publish / Hari</label>
              <div class="inline-field">
                <input id="scraper-daily-limit" class="input" type="number"
                       v-model.number="scraperSettings.daily_limit" min="1" max="100" style="width:80px;" />
                <button class="btn btn-sm btn-primary" @click="saveDailyLimit">
                  <Icon name="save" :size="14" /> Simpan
                </button>
              </div>
              <span class="muted tiny">1–100 artikel/hari. Atur sesuai kebutuhan SEO.</span>
            </div>
          </div>
        </SectionCard>

        <!-- Recent Activity -->
        <SectionCard title="Aktivitas Terakhir" icon="list">
          <EmptyState v-if="!historyList.length" icon="history" message="Belum ada aktivitas" />
          <div v-else class="activity-list">
            <div v-for="(h, i) in historyList.slice(0, 8)" :key="i" class="activity-item">
              <StatusBadge :tone="h.action === 'upload' ? 'info' : 'accent'"
                           :icon="h.action === 'upload' ? 'upload' : 'search'"
                           :label="h.action === 'upload' ? 'Upload' : 'Scrape'" />
              <div class="activity-info">
                <span class="activity-text">
                  {{ h.action === 'upload' ? `Upload ${h.new_posts || 0} baru` : `Scrape ${h.articles_found || 0} artikel` }}
                </span>
                <span class="activity-meta tnum">{{ h.date }} {{ h.time }} · {{ h.user }}</span>
              </div>
            </div>
          </div>
        </SectionCard>

        <!-- Quick Actions -->
        <div class="quick-actions">
          <button class="quick-btn" @click="selectTab('scrape')">
            <Icon name="search" :size="16" /> Scrape Baru
          </button>
          <button class="quick-btn" @click="selectTab('upload')">
            <Icon name="upload" :size="16" /> Upload
          </button>
          <button class="quick-btn" @click="selectTab('seo')">
            <Icon name="link" :size="16" /> SEO Settings
          </button>
          <button class="quick-btn" @click="showHistory = true">
            <Icon name="chart" :size="16" /> History
          </button>
        </div>
      </section>

      <!-- ===== TAB: SITES ===== -->
      <section v-if="activeTab === 'sites'" id="panel-sites" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-sites">
        <SectionCard title="WordPress Sites" icon="globe">
          <template #actions>
            <button class="btn btn-primary btn-sm" @click="openSiteForm(null)">
              <Icon name="plus" :size="15" /> Add
            </button>
          </template>
          <EmptyState v-if="!sites.length" icon="globe" message="Belum ada WordPress site"
                      hint="Klik Add untuk menambah site pertama." />
          <div v-else class="site-list">
            <div v-for="s in sites" :key="s.name" class="site-card"
                 :class="{ pending: !s.username || s.username === 'PENDING' }">
              <div class="site-info">
                <div class="site-name">
                  {{ s.name }}
                  <StatusBadge v-if="!s.username || s.username === 'PENDING'"
                               tone="warning" icon="clock" label="Belum Diisi" />
                </div>
                <div class="site-url">{{ s.wp_url }}</div>
                <div class="site-user">
                  <Icon name="user" :size="14" />
                  {{ s.username === 'PENDING' ? 'Belum diisi — klik Edit' : s.username }}
                </div>
                <div v-if="s.username && s.username !== 'PENDING'" class="site-pass">
                  <Icon name="key" :size="14" />
                  <span v-if="showCardPassword[s.name]">{{ s.app_password }}</span>
                  <span v-else>••••••••</span>
                  <button class="btn-icon pass-toggle"
                          :aria-label="showCardPassword[s.name] ? 'Sembunyikan sandi' : 'Tampilkan sandi'"
                          :title="showCardPassword[s.name] ? 'Sembunyikan sandi' : 'Tampilkan sandi'"
                          @click.stop="showCardPassword[s.name] = !showCardPassword[s.name]">
                    <Icon :name="showCardPassword[s.name] ? 'eye-off' : 'eye'" :size="15" />
                  </button>
                </div>
              </div>
              <div class="site-actions">
                <button class="btn btn-sm" :aria-label="`Edit ${s.name}`" :title="`Edit ${s.name}`"
                        @click="openSiteForm(s)">
                  <Icon name="edit" :size="15" />
                </button>
                <button class="btn btn-sm" :aria-label="`Test koneksi ${s.name}`"
                        :title="`Test koneksi ${s.name}`" @click="testConnection(s)">
                  <Icon name="power" :size="15" />
                </button>
                <button class="btn btn-sm btn-danger" :aria-label="`Hapus ${s.name}`"
                        :title="`Hapus ${s.name}`" @click="deleteSite(s.name)">
                  <Icon name="trash" :size="15" />
                </button>
              </div>
            </div>
          </div>
        </SectionCard>
      </section>

      <!-- ===== TAB: SCRAPE ===== -->
      <section v-if="activeTab === 'scrape'" id="panel-scrape" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-scrape">
        <SectionCard title="Scrape Articles" icon="search">
          <div class="scrape-controls">
            <div class="field">
              <label for="scrape-source">Sumber Berita</label>
              <select id="scrape-source" class="select" v-model="selectedSource">
                <option value="all">Semua Sumber</option>
                <option value="newsmaker">Newsmaker.id</option>
                <option value="detik">Detik Finance</option>
              </select>
            </div>
            <div class="field">
              <label for="scrape-pages">Halaman</label>
              <input id="scrape-pages" class="input" type="number" v-model.number="scrapePages"
                     min="1" max="20" style="width:80px;" />
            </div>
            <button class="btn btn-primary" :disabled="scrapeBusy" @click="scrapeArticles">
              <Icon name="search" :size="16" />
              {{ scrapeBusy ? 'Scraping...' : 'Check Articles' }}
            </button>
          </div>
        </SectionCard>

        <!-- Articles Preview -->
        <SectionCard v-if="articles.length" :title="`${articles.length} Artikel Ditemukan`" icon="file">
          <template #actions>
            <span class="selected-count tnum">{{ selectedCount }} dipilih</span>
            <button class="btn btn-sm" :class="{ 'btn-primary': sourceFilter === 'all' }"
                    @click="sourceFilter = 'all'">Semua ({{ sourceCount.all }})</button>
            <button class="btn btn-sm" :class="{ 'btn-primary': sourceFilter === 'newsmaker' }"
                    @click="sourceFilter = 'newsmaker'">Newsmaker ({{ sourceCount.newsmaker }})</button>
            <button class="btn btn-sm" :class="{ 'btn-primary': sourceFilter === 'detik_finance' }"
                    @click="sourceFilter = 'detik_finance'">Detik ({{ sourceCount.detik_finance }})</button>
            <button class="btn btn-sm" @click="toggleAllArticles">
              {{ selectedCount === filteredArticles.length ? 'Deselect All' : 'Select All' }}
            </button>
            <button class="btn btn-primary btn-sm" :disabled="!selectedCount || !selectedSite"
                    @click="selectTab('upload')">
              <Icon name="upload" :size="15" /> Upload {{ selectedCount }} →
            </button>
          </template>

          <div class="article-grid">
            <div v-for="a in filteredArticles" :key="articles.indexOf(a)" class="article-card"
                 :class="{ selected: selectedArticles.has(articles.indexOf(a)) }"
                 @click="toggleArticle(articles.indexOf(a))">
              <div class="article-check">
                <input type="checkbox" :checked="selectedArticles.has(articles.indexOf(a))"
                       :aria-label="`Pilih ${a.title}`" @click.stop
                       @change="toggleArticle(articles.indexOf(a))" />
              </div>
              <div v-if="a.image_url" class="article-thumb">
                <img :src="a.image_url" :alt="a.title" loading="lazy"
                     @error="$event.target.style.display='none'" />
              </div>
              <div class="article-body">
                <div class="article-title">{{ a.title }}</div>
                <div class="article-meta">
                  <StatusBadge :tone="a.source === 'newsmaker' ? 'info' : 'warning'"
                               :label="sourceLabel(a.source)" />
                  <StatusBadge tone="accent" :label="a.category || '—'" />
                  <span class="article-date tnum">{{ a.publish_date }}</span>
                  <span v-if="a.content" class="article-chars tnum">{{ a.content.length }} chars</span>
                </div>
              </div>
            </div>
          </div>
        </SectionCard>
      </section>

      <!-- ===== TAB: UPLOAD ===== -->
      <section v-if="activeTab === 'upload'" id="panel-upload" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-upload">
        <SectionCard title="Upload to WordPress" icon="upload">
          <div class="scrape-controls">
            <div class="field" style="flex:1;min-width:220px;">
              <label for="upload-site">Target Site</label>
              <select id="upload-site" class="select" v-model="selectedSite">
                <option value="">— Pilih Site —</option>
                <option v-for="s in siteNames" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
          </div>

          <!-- SEO Settings -->
          <div class="settings-panel">
            <label class="toggle-label">
              <input type="checkbox" v-model="settings.seo_optimize" /> Auto-SEO
            </label>
            <label class="toggle-label">
              <input type="checkbox" v-model="settings.backlinks" /> Backlinks
            </label>
            <label class="toggle-label"
                   title="Set fokus keyword Rank Math (meta rank_math_focus_keyword) dari judul artikel">
              <input type="checkbox" v-model="settings.rank_math_keywords" /> Keyword Rank Math
            </label>
            <div class="inline-field">
              <label for="upload-max-backlinks">Max backlinks</label>
              <input id="upload-max-backlinks" class="input" type="number"
                     v-model.number="settings.max_backlinks" min="1" max="10" style="width:72px;" />
            </div>
          </div>
          <div class="form-grid" style="margin-top:10px;">
            <div class="field">
              <label for="upload-static-tags">Tags statis</label>
              <input id="upload-static-tags" class="input" v-model="settings.static_tags"
                     placeholder="Tags (comma separated)" />
            </div>
            <div class="field">
              <label for="upload-rm-desc">Meta description Rank Math</label>
              <input id="upload-rm-desc" class="input" v-model="settings.rank_math_description_tpl"
                     placeholder="Template description — {judul}, {kategori}, {sumber} (kosong = default)" />
            </div>
            <div class="field">
              <label for="upload-rm-title">SEO title Rank Math</label>
              <input id="upload-rm-title" class="input" v-model="settings.rank_math_title_tpl"
                     placeholder="Template title — {judul}, {kategori} (kosong = judul post)" />
            </div>
          </div>

          <button class="btn btn-primary upload-btn"
                  :disabled="uploadBusy || !selectedSite || !selectedCount" @click="uploadToWP">
            <Icon name="upload" :size="16" />
            {{ uploadBusy ? 'Uploading...' : `Upload ${selectedCount} Artikel` }}
          </button>
        </SectionCard>

        <!-- Upload Result -->
        <SectionCard v-if="uploadResult" title="Hasil Upload" icon="chart">
          <div class="result-stats">
            <div class="result-stat green">
              <span class="result-num tnum">{{ uploadResult.new_posts }}</span><span>Baru</span>
            </div>
            <div class="result-stat blue">
              <span class="result-num tnum">{{ uploadResult.updated_posts }}</span><span>Update</span>
            </div>
            <div v-if="uploadResult.errors?.length" class="result-stat red">
              <span class="result-num tnum">{{ uploadResult.errors.length }}</span><span>Error</span>
            </div>
          </div>
          <div v-if="uploadResult.sitemap_ping?.length" class="ping-info">
            <Icon name="globe" :size="14" /> Sitemap ping: {{ uploadResult.sitemap_ping.join(', ') }}
          </div>
        </SectionCard>

        <!-- Upload Log -->
        <SectionCard v-if="showUploadLog && uploadLog.length" title="Upload Log" icon="log">
          <div class="log-list">
            <div v-for="(l, i) in uploadLog" :key="i" class="log-item" :class="l.type">
              <span class="log-time tnum">{{ l.time }}</span>
              <span class="log-text">{{ l.text }}</span>
            </div>
          </div>
        </SectionCard>
      </section>

      <!-- ===== TAB: SEO ===== -->
      <section v-if="activeTab === 'seo'" id="panel-seo" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-seo">
        <!-- Duplicate Checker -->
        <SectionCard title="Duplicate Checker" icon="search">
          <div class="scrape-controls">
            <select class="select" v-model="dupSite" aria-label="Pilih site untuk cek duplikat"
                    style="flex:1;min-width:200px;">
              <option value="">— Pilih Site —</option>
              <option v-for="s in siteNames" :key="s" :value="s">{{ s }}</option>
            </select>
            <button class="btn" :disabled="dupBusy || !dupSite" @click="checkDuplicates">
              <Icon name="search" :size="15" />
              {{ dupBusy ? 'Checking...' : 'Check' }}
            </button>
            <button class="btn btn-sm btn-danger" :disabled="dupBusy || !dupSite" @click="deleteAllPosts">
              <Icon name="trash" :size="14" />
              {{ dupBusy ? '...' : 'Hapus Semua' }}
            </button>
          </div>
          <div class="scrape-controls" style="margin-top:10px;">
            <p class="muted tiny info-line">
              <Icon name="info" :size="14" />
              Duplikat dikenali dari judul (abaikan kapital/tanda baca). Yang disimpan: versi TERBARU tiap grup.
            </p>
            <button class="btn btn-sm btn-danger" :disabled="cleanupBusy || dupBusy || !dupSite"
                    @click="cleanupAllDuplicates">
              <Icon name="trash" :size="14" />
              {{ cleanupBusy ? `Menghapus... (${cleanupDone})` : 'Hapus Duplikat (Simpan Terbaru)' }}
            </button>
          </div>
          <p v-if="cleanupDone > 0" class="cleanup-note tiny">
            <Icon name="check-circle" :size="14" />
            Sesi ini: <span class="tnum">{{ cleanupDone }}</span> duplikat sudah dihapus — klik Check untuk memastikan bersih.
          </p>
          <div v-if="duplicates.length" class="dup-list">
            <div v-for="(d, i) in duplicates" :key="i" class="dup-item">
              <div class="dup-info">
                <span class="dup-title">{{ d.title }}</span>
                <StatusBadge tone="danger" :label="`${d.count}x`" />
              </div>
              <button v-if="d.count > 1" class="btn btn-sm btn-danger"
                      :disabled="dupBusy || cleanupBusy" @click="deleteDuplicate(d.post_ids)">
                <Icon name="trash" :size="14" /> Hapus {{ d.count - 1 }} duplikat
              </button>
            </div>
          </div>
          <EmptyState v-else-if="dupSite && !dupBusy" icon="check-circle" message="Tidak ada duplikat" />
        </SectionCard>

        <!-- Backlinks Config -->
        <SectionCard title="Backlinks Config" icon="link">
          <template #actions>
            <button class="btn btn-sm" @click="openBacklinksModal">
              <Icon name="settings" :size="15" /> Manage
            </button>
          </template>
          <div class="stat-grid">
            <StatCard icon="shield" label="Authority Sites"
                      :value="Object.keys(authoritySites).length" color="#0891b2" />
            <StatCard icon="link" label="Keyword Mappings"
                      :value="Object.keys(keywordMapping).length" color="#7c3aed" />
          </div>
        </SectionCard>
      </section>

      <!-- ===== TAB: ANALYTICS ===== -->
      <section v-if="activeTab === 'analytics'" id="panel-analytics" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-analytics">
        <SectionCard title="Performance Analytics" icon="chart">
          <div class="stat-grid">
            <StatCard icon="file" label="Total Published" :value="analytics.total_articles" color="#2563eb" />
            <StatCard v-for="(count, site) in analytics.by_site" :key="site"
                      icon="globe" :label="site" :value="count" color="#0891b2" />
          </div>

          <!-- Daily Breakdown -->
          <div v-if="Object.keys(analytics.by_date).length" class="daily-chart">
            <h3 class="chart-title">
              <Icon name="calendar" :size="16" /> Harian
            </h3>
            <div class="chart-bars">
              <div v-for="(count, date) in analytics.by_date" :key="date" class="chart-bar-wrapper">
                <div class="chart-value tnum">{{ count }}</div>
                <div class="chart-bar" :style="{ height: Math.min(count * 10, 100) + '%' }"></div>
                <div class="chart-label tnum">{{ date.slice(5) }}</div>
              </div>
            </div>
          </div>
        </SectionCard>
      </section>

      <!-- ===== TAB: REPORT ===== -->
      <section v-if="activeTab === 'report'" id="panel-report" class="workspace-section"
               role="tabpanel" aria-labelledby="tab-report">
        <SectionCard title="Upload Report" icon="list">
          <template #actions>
            <button class="btn btn-sm btn-primary" @click="exportReportCSV">
              <Icon name="download" :size="15" /> Export CSV
            </button>
            <button class="btn btn-sm" @click="loadReport">
              <Icon name="refresh" :size="15" /> Refresh
            </button>
          </template>

          <!-- Summary -->
          <div class="stat-grid" style="margin-bottom:16px;">
            <StatCard icon="list" label="Total" :value="reportSummary.total ?? 0" color="#2563eb" />
            <StatCard icon="check-circle" label="New" :value="reportSummary.new ?? 0" color="#059669" />
            <StatCard icon="refresh" label="Updated" :value="reportSummary.updated ?? 0" color="#2563eb" />
            <StatCard icon="alert-triangle" label="Error" :value="reportSummary.error ?? 0" color="#dc2626" />
            <StatCard icon="chart" label="Avg SEO" :value="reportSummary.avg_seo ?? 0" color="#7c3aed" />
          </div>

          <!-- Filters -->
          <FilterBar :result-count="reportArticles.length" unit="artikel"
                     show-reset reset-label="Reset" @reset="resetReportFilter">
            <div class="field">
              <label for="report-date-from">Dari</label>
              <input id="report-date-from" class="input" type="date" v-model="reportFilter.date_from" />
            </div>
            <div class="field">
              <label for="report-date-to">Sampai</label>
              <input id="report-date-to" class="input" type="date" v-model="reportFilter.date_to" />
            </div>
            <div class="field">
              <label for="report-site">Site</label>
              <select id="report-site" class="select" v-model="reportFilter.site">
                <option value="">Semua</option>
                <option v-for="s in reportFilterOptions.sites" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
            <div class="field">
              <label for="report-status">Status</label>
              <select id="report-status" class="select" v-model="reportFilter.status">
                <option value="">Semua</option>
                <option value="new">New</option>
                <option value="updated">Updated</option>
                <option value="error">Error</option>
              </select>
            </div>
            <div class="field">
              <label for="report-source">Sumber</label>
              <select id="report-source" class="select" v-model="reportFilter.source">
                <option value="">Semua</option>
                <option v-for="s in reportFilterOptions.sources" :key="s" :value="s">{{ s }}</option>
              </select>
            </div>
            <div class="field">
              <label for="report-search">Cari Judul</label>
              <input id="report-search" class="input" v-model="reportFilter.search" placeholder="keyword..." />
            </div>
            <button class="btn btn-sm btn-primary filter-submit" @click="loadReport">
              <Icon name="filter" :size="14" /> Filter
            </button>
          </FilterBar>

          <!-- Table -->
          <DataTable :columns="reportColumns" :rows="reportRows" row-key="__rowKey"
                     :loading="reportBusy" loading-label="Memuat report…"
                     caption="Laporan upload artikel">
            <template #cell-uploaded="{ row }">
              <span class="tiny tnum">{{ row.upload_date }} {{ row.upload_time }}</span>
            </template>
            <template #cell-title="{ row }">
              <span class="title-cell" :title="row.title">{{ row.title }}</span>
            </template>
            <template #cell-category="{ row }">
              <StatusBadge tone="accent" :label="row.category || '-'" />
            </template>
            <template #cell-source="{ row }">
              <span class="tiny">{{ row.source || '-' }}</span>
            </template>
            <template #cell-status="{ row }">
              <StatusBadge v-if="row.status === 'new'" tone="success" icon="check-circle" label="New" />
              <StatusBadge v-else-if="row.status === 'updated'" tone="info" icon="refresh" label="Updated" />
              <StatusBadge v-else tone="danger" icon="alert-triangle" :label="row.error || 'Error'" />
            </template>
            <template #cell-seo="{ row }">
              <span class="tnum" :style="{ color: seoColor(row.seo_score), fontWeight: 600 }">{{ row.seo_score }}</span>
            </template>
            <template #cell-site="{ row }">
              <span class="tiny">{{ row.upload_site }}</span>
            </template>
            <template #empty>
              <EmptyState icon="file" message="Belum ada data upload"
                          hint="Lakukan upload terlebih dahulu." />
            </template>
            <template #footer>
              <div class="muted tiny tnum" style="margin-top:8px;">Menampilkan {{ reportArticles.length }} artikel</div>
            </template>
          </DataTable>
        </SectionCard>
      </section>
    </template>

    <!-- FAB -->
    <div class="fab-container">
      <div v-if="showFab" class="fab-menu">
        <button class="fab-item" @click="selectTab('scrape'); showFab = false">
          <Icon name="search" :size="15" /> Scrape
        </button>
        <button class="fab-item" @click="selectTab('upload'); showFab = false">
          <Icon name="upload" :size="15" /> Upload
        </button>
        <button class="fab-item" @click="openBacklinksModal(); showFab = false">
          <Icon name="link" :size="15" /> Backlinks
        </button>
        <button class="fab-item" @click="showHistory = true; showFab = false">
          <Icon name="chart" :size="15" /> History
        </button>
      </div>
      <button class="fab-btn" :class="{ open: showFab }" :aria-expanded="showFab"
              aria-label="Aksi cepat" title="Aksi cepat" @click="showFab = !showFab">
        <Icon name="plus" :size="24" />
      </button>
    </div>

    <!-- Onboarding Modal -->
    <Modal v-if="showOnboarding" title="Getting Started" @close="showOnboarding = false">
      <div class="onboarding">
        <div class="onboarding-progress">
          <div class="onboarding-bar" role="progressbar" aria-label="Progres panduan"
               :aria-valuenow="onboardingProgress" aria-valuemin="0" aria-valuemax="100">
            <div class="onboarding-fill" :style="{ width: onboardingProgress + '%' }"></div>
          </div>
          <span class="tnum">{{ onboardingProgress }}%</span>
        </div>
        <div v-for="(task, i) in onboardingTasks" :key="i" class="onboarding-item"
             :class="{ done: task.done.value }">
          <Icon :name="task.done.value ? 'check-circle' : 'clock'" :size="18" />
          <Icon :name="task.icon" :size="18" />
          <span>{{ task.text }}</span>
        </div>
      </div>
    </Modal>

    <!-- Modal: Site Form -->
    <Modal v-if="showSiteForm" :title="siteForm.name ? 'Edit Site' : 'Add Site'" @close="showSiteForm = false">
      <div class="form-grid">
        <div class="field">
          <label for="site-name">Name <span class="req">*</span></label>
          <input id="site-name" class="input" v-model="siteForm.name" :disabled="!!siteForm.name" />
        </div>
        <div class="field">
          <label for="site-branch">Branch Code</label>
          <input id="site-branch" class="input" v-model="siteForm.branch_code"
                 placeholder="SBY, JKT, BDG, ..." style="text-transform:uppercase;" />
        </div>
        <div class="field">
          <label for="site-wp-url">API URL <span class="req">*</span></label>
          <input id="site-wp-url" class="input" v-model="siteForm.wp_url"
                 placeholder="https://site.com/wp-json/wp/v2/posts" />
        </div>
        <div class="field">
          <label for="site-media-url">Media URL</label>
          <input id="site-media-url" class="input" v-model="siteForm.wp_media_url" />
        </div>
        <div class="field">
          <label for="site-username">Username <span class="req">*</span></label>
          <input id="site-username" class="input" v-model="siteForm.username" />
        </div>
        <div class="field">
          <label for="site-password">Password {{ siteForm.name ? '(kosong = skip)' : '*' }}</label>
          <div class="password-row">
            <input id="site-password" class="input" v-model="siteForm.app_password"
                   :type="showFormPassword ? 'text' : 'password'" style="flex:1;" />
            <button class="btn-icon" type="button"
                    :aria-label="showFormPassword ? 'Sembunyikan sandi' : 'Tampilkan sandi'"
                    :title="showFormPassword ? 'Sembunyikan sandi' : 'Tampilkan sandi'"
                    @click="showFormPassword = !showFormPassword">
              <Icon :name="showFormPassword ? 'eye-off' : 'eye'" :size="16" />
            </button>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn" @click="showSiteForm = false">Batal</button>
        <button class="btn" :disabled="!siteForm.wp_url || !siteForm.username || !siteForm.app_password"
                @click="testFromForm">
          <Icon name="power" :size="15" /> Test
        </button>
        <button class="btn btn-primary"
                :disabled="busy || !siteForm.name || !siteForm.wp_url || !siteForm.username"
                @click="saveSite">
          <Icon name="save" :size="15" /> Simpan
        </button>
      </div>
    </Modal>

    <!-- Modal: Backlinks -->
    <Modal v-if="showBacklinks" title="Backlinks Config" wide @close="showBacklinks = false">
      <div class="backlinks-grid">
        <div>
          <h4 class="config-head">Authority Sites ({{ Object.keys(authoritySites).length }})</h4>
          <div class="config-list">
            <div v-for="(url, name) in authoritySites" :key="name" class="config-item">
              <span class="config-name">{{ name }}</span>
              <a :href="url" target="_blank" rel="noopener" class="config-url">{{ url }}</a>
            </div>
            <EmptyState v-if="!Object.keys(authoritySites).length" icon="shield"
                        message="Belum ada authority site" />
          </div>
        </div>
        <div>
          <h4 class="config-head">Keyword Mapping ({{ Object.keys(keywordMapping).length }})</h4>
          <div class="config-list">
            <div v-for="(site, kw) in keywordMapping" :key="kw" class="config-item">
              <span class="config-kw">{{ kw }}</span>
              <span class="config-arrow">→</span>
              <span class="config-site">{{ site }}</span>
            </div>
          </div>
          <div class="add-keyword">
            <input class="input" v-model="newKeyword" aria-label="Keyword baru" placeholder="keyword" />
            <select class="select" v-model="newSiteName" aria-label="Site tujuan keyword">
              <option value="">—</option>
              <option v-for="(_, n) in authoritySites" :key="n" :value="n">{{ n }}</option>
            </select>
            <button class="btn btn-primary btn-sm" :disabled="busy || !newKeyword || !newSiteName"
                    aria-label="Tambah pemetaan keyword" title="Tambah pemetaan keyword"
                    @click="saveKeywordMapping">
              <Icon name="plus" :size="15" />
            </button>
          </div>
        </div>
      </div>
    </Modal>

    <!-- Modal: History -->
    <Modal v-if="showHistory" title="Upload History" wide @close="showHistory = false">
      <div class="filter-row">
        <input class="input" type="date" v-model="historyFilter.date_from" aria-label="Dari tanggal" />
        <input class="input" type="date" v-model="historyFilter.date_to" aria-label="Sampai tanggal" />
        <select class="select" v-model="historyFilter.action" aria-label="Jenis aksi">
          <option value="">Semua</option>
          <option value="scrape">Scrape</option>
          <option value="upload">Upload</option>
        </select>
        <button class="btn btn-primary btn-sm" :disabled="historyBusy" @click="loadHistory">
          <Icon name="search" :size="15" /> Terapkan
        </button>
      </div>
      <div class="config-list history-list">
        <EmptyState v-if="!historyList.length" icon="history" message="Belum ada riwayat" />
        <div v-for="(h, i) in historyList" v-else :key="i" class="history-item">
          <StatusBadge :tone="h.action === 'upload' ? 'info' : 'accent'"
                       :icon="h.action === 'upload' ? 'upload' : 'search'"
                       :label="h.action === 'upload' ? 'Upload' : 'Scrape'" />
          <div class="history-info">
            <span>{{ h.action === 'upload' ? `${h.new_posts || 0} baru` : `${h.articles_found || 0} artikel` }}</span>
            <span class="history-meta tnum">{{ h.date }} {{ h.time }} · {{ h.user }}</span>
          </div>
        </div>
      </div>
    </Modal>

    <!-- Modal: Log -->
    <Modal v-if="showLog" title="Scraper Activity Log" wide @close="showLog = false">
      <div class="log-filters">
        <button class="btn btn-sm" :class="{ 'btn-primary': logLevelFilter === '' }"
                @click="logLevelFilter = ''">All</button>
        <button class="btn btn-sm" :class="{ 'btn-primary': logLevelFilter === 'ERROR' }"
                @click="logLevelFilter = 'ERROR'">
          <Icon name="alert-triangle" :size="13" /> Error
        </button>
        <button class="btn btn-sm" :class="{ 'btn-primary': logLevelFilter === 'WARNING' }"
                @click="logLevelFilter = 'WARNING'">
          <Icon name="alert-triangle" :size="13" /> Warning
        </button>
        <button class="btn btn-sm" :class="{ 'btn-primary': logLevelFilter === 'INFO' }"
                @click="logLevelFilter = 'INFO'">
          <Icon name="info" :size="13" /> Info
        </button>
        <button class="btn btn-sm" :class="{ 'btn-primary': logLevelFilter === 'DEBUG' }"
                @click="logLevelFilter = 'DEBUG'">
          <Icon name="search" :size="13" /> Debug
        </button>
        <select class="select" v-model="logCategoryFilter" aria-label="Filter kategori log"
                style="max-width:200px;">
          <option value="">Semua kategori</option>
          <option v-for="c in logCategories" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
      <div class="config-list log-scroll">
        <div v-for="(l, i) in filteredLogs" :key="i" class="log-entry"
             :style="{ borderLeftColor: logLevelColor(l.level) }">
          <div class="log-entry-main">
            <span class="log-time tnum">{{ formatLogTime(l.ts || l.timestamp) }}</span>
            <span class="log-level" :style="{ color: logLevelColor(l.level) }">[{{ l.level }}]</span>
            <span class="log-cat">{{ l.category || '' }}</span>
            <span class="log-text">{{ l.msg || l.message || '' }}</span>
          </div>
          <div v-if="l.user" class="log-meta">
            <Icon name="user" :size="12" /> {{ l.user }}
          </div>
          <div v-if="l.extra" class="log-meta">
            <span v-for="(val, key) in l.extra" :key="key" class="extra-item">
              {{ key }}={{ typeof val === 'object' ? JSON.stringify(val) : val }}
            </span>
          </div>
        </div>
        <EmptyState v-if="!filteredLogs.length" icon="log" message="Tidak ada log" />
      </div>
      <div class="log-foot">
        <span class="muted tiny tnum">{{ filteredLogs.length }} entries</span>
        <button class="btn btn-sm btn-danger" @click="clearLog">
          <Icon name="trash" :size="14" /> Clear
        </button>
      </div>
    </Modal>

    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.scraper-app { display: flex; flex-direction: column; }
.alert { display: flex; align-items: center; gap: 8px; }
.quick-btn, .fab-item, .article-card { cursor: pointer; }
.quick-btn:focus-visible, .fab-item:focus-visible, .site-actions .btn:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.optimal-time { font-size: 11px; color: var(--text-3); display: inline-flex; align-items: center; gap: 4px; }
.tiny { font-size: 11px; }
.progress-card { margin-bottom: 14px; }
.progress-header { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 8px; }
.progress-msg { font-size: 13px; display: inline-flex; align-items: center; gap: 5px; }
.progress-pct { font-size: 12px; color: var(--text-3); }
.progress-bar { height: 7px; background: var(--surface-2); border-radius: 999px; overflow: hidden; }
.progress-fill { height: 100%; background: var(--primary); border-radius: 999px; transition: width .3s; }
.progress-footer { display: flex; justify-content: space-between; margin-top: 4px; font-size: 11px; color: var(--text-3); }

.activity-list { display: flex; flex-direction: column; gap: 8px; }
.activity-item { display: flex; align-items: center; gap: 10px; padding: 8px; border-radius: var(--radius-sm); background: var(--surface-2); }
.activity-info { display: flex; flex-direction: column; min-width: 0; }
.activity-text { font-size: 13px; font-weight: 500; }
.activity-meta { font-size: 11px; color: var(--text-3); }

.quick-actions { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 4px; }
.quick-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  padding: 12px; border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--surface); color: var(--text); font: inherit; font-size: 13px; font-weight: 600;
  transition: border-color .15s, background .15s;
}
.quick-btn:hover { border-color: var(--primary); background: var(--primary-soft); }

.site-list { display: flex; flex-direction: column; gap: 8px; }
.site-card {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 12px; border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--surface); flex-wrap: wrap;
}
.site-card.pending { border-color: var(--warning); background: var(--warning-soft); }
.site-info { min-width: 0; }
.site-name { font-weight: 600; font-size: 14px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.site-url { font-size: 11px; color: var(--text-3); max-width: 340px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.site-user { font-size: 12px; display: flex; align-items: center; gap: 5px; margin-top: 2px; }
.site-pass { font-size: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; display: flex; align-items: center; gap: 4px; }
.pass-toggle { width: 28px; height: 28px; }
.site-actions { display: flex; gap: 4px; }

.scrape-controls { display: flex; gap: 8px; flex-wrap: wrap; align-items: flex-end; }
.scrape-controls .field { margin-bottom: 0; }
.settings-panel {
  display: flex; gap: 12px; flex-wrap: wrap; align-items: center;
  margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border);
}
.toggle-label { display: inline-flex; align-items: center; gap: 5px; font-size: 13px; cursor: pointer; }
.inline-field { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-2); }
.upload-btn { width: 100%; justify-content: center; margin-top: 12px; }

.article-grid { display: flex; flex-direction: column; gap: 8px; max-height: 500px; overflow-y: auto; }
.article-card {
  display: flex; gap: 12px; padding: 12px; border: 2px solid var(--border);
  border-radius: var(--radius-md); cursor: pointer; transition: border-color .15s, background .15s;
}
.article-card:hover { border-color: var(--primary); background: var(--surface-2); }
.article-card.selected { border-color: var(--primary); background: var(--primary-soft); }
.article-check { display: flex; align-items: flex-start; padding-top: 4px; }
.article-thumb { width: 80px; height: 60px; border-radius: var(--radius-sm); overflow: hidden; flex-shrink: 0; }
.article-thumb img { width: 100%; height: 100%; object-fit: cover; }
.article-body { flex: 1; min-width: 0; }
.article-title {
  font-weight: 600; font-size: 13px; display: -webkit-box; -webkit-line-clamp: 2;
  -webkit-box-orient: vertical; overflow: hidden;
}
.article-meta { display: flex; gap: 8px; margin-top: 4px; align-items: center; flex-wrap: wrap; }
.article-date, .article-chars { font-size: 11px; color: var(--text-3); }
.selected-count { font-size: 12px; color: var(--primary); font-weight: 600; }

.result-stats { display: flex; gap: 20px; margin: 4px 0 12px; flex-wrap: wrap; }
.result-stat { display: flex; flex-direction: column; align-items: center; min-width: 64px; }
.result-num { font-size: 28px; font-weight: 700; }
.result-stat.green .result-num { color: var(--success); }
.result-stat.blue .result-num { color: var(--primary); }
.result-stat.red .result-num { color: var(--danger); }
.ping-info { font-size: 11px; color: var(--text-3); margin-top: 8px; display: flex; align-items: center; gap: 5px; }

.log-list { max-height: 200px; overflow-y: auto; }
.log-item { display: flex; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--border); font-size: 12px; }
.log-time { color: var(--text-3); white-space: nowrap; }
.log-item.error .log-text { color: var(--danger); }
.log-item.success .log-text { color: var(--success); }

.dup-list { margin-top: 12px; }
.dup-item { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--border); flex-wrap: wrap; }
.dup-item:last-child { border-bottom: none; }
.dup-info { display: flex; align-items: center; gap: 8px; min-width: 0; }
.dup-title { font-size: 13px; overflow-wrap: anywhere; }
.cleanup-note { color: var(--success); display: flex; align-items: center; gap: 5px; margin-top: 8px; }
.info-line { display: flex; align-items: center; gap: 5px; flex: 1; min-width: 220px; margin: 0; }

.daily-chart { margin-top: 16px; }
.chart-title { font-size: 13px; font-weight: 700; display: flex; align-items: center; gap: 6px; margin-bottom: 8px; }
.chart-bars { display: flex; gap: 4px; align-items: stretch; height: 110px; margin-top: 8px; }
.chart-bar-wrapper { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; min-width: 22px; }
.chart-value { font-size: 10px; font-weight: 600; }
.chart-bar { width: 100%; background: var(--primary); border-radius: 4px 4px 0 0; min-height: 2px; transition: height .3s; }
.chart-label { font-size: 9px; color: var(--text-3); margin-top: 4px; }

.filter-submit { align-self: flex-end; }
.title-cell { display: block; max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.fab-container { position: fixed; bottom: 24px; right: 24px; z-index: 100; }
.fab-btn {
  width: 52px; height: 52px; border-radius: 50%; background: var(--primary); color: #fff;
  border: none; display: inline-flex; align-items: center; justify-content: center;
  box-shadow: var(--shadow-lg); transition: transform .2s, background .2s;
}
.fab-btn.open { transform: rotate(45deg); background: var(--danger); }
.fab-btn:focus-visible { outline: 2px solid var(--primary); outline-offset: 3px; }
.fab-menu { position: absolute; bottom: 64px; right: 0; display: flex; flex-direction: column; gap: 8px; }
.fab-item {
  display: inline-flex; align-items: center; gap: 7px; padding: 8px 16px;
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-sm);
  color: var(--text); font: inherit; font-size: 13px; white-space: nowrap; box-shadow: var(--shadow);
}
.fab-item:hover { background: var(--surface-2); }

.onboarding { padding: 4px 0; }
.onboarding-progress { display: flex; align-items: center; gap: 8px; margin-bottom: 16px; }
.onboarding-bar { flex: 1; height: 8px; background: var(--surface-2); border-radius: 4px; overflow: hidden; }
.onboarding-fill { height: 100%; background: var(--primary); border-radius: 4px; transition: width .3s; }
.onboarding-item { display: flex; align-items: center; gap: 10px; padding: 10px; border-radius: var(--radius-sm); margin-bottom: 4px; color: var(--text); }
.onboarding-item.done { opacity: .65; }

.modal-footer { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; flex-wrap: wrap; }
.password-row { display: flex; gap: 4px; align-items: center; }
.filter-row { display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; align-items: flex-end; }
.filter-row .field { margin-bottom: 0; }

.backlinks-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.config-head { font-size: 13px; font-weight: 700; margin-bottom: 8px; }
.config-list { max-height: 260px; overflow-y: auto; }
.config-item { display: flex; align-items: center; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--border); font-size: 12px; }
.config-name { font-weight: 500; flex: 1; }
.config-url { color: var(--primary); text-decoration: none; font-size: 11px; overflow-wrap: anywhere; }
.config-kw { font-weight: 500; }
.config-arrow { color: var(--text-3); }
.config-site { color: var(--primary); }
.add-keyword { display: flex; gap: 6px; margin-top: 8px; flex-wrap: wrap; }
.add-keyword .input { flex: 1; min-width: 120px; }
.history-list { max-height: 400px; }
.history-item { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--border); }
.history-info { display: flex; flex-direction: column; }
.history-meta { font-size: 11px; color: var(--text-3); }

.log-filters { display: flex; gap: 6px; margin-bottom: 12px; flex-wrap: wrap; align-items: center; }
.log-scroll { max-height: 400px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
.log-entry { padding: 6px 0 6px 10px; border-bottom: 1px solid var(--border); border-left: 3px solid var(--text-3); }
.log-entry-main { display: flex; gap: 8px; align-items: flex-start; flex-wrap: wrap; }
.log-level { font-weight: 600; min-width: 64px; }
.log-cat { color: var(--primary); font-weight: 500; min-width: 90px; }
.log-meta { margin-left: 24px; margin-top: 2px; font-size: 11px; color: var(--text-3); display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.extra-item { margin-right: 8px; }
.log-foot { display: flex; justify-content: space-between; align-items: center; margin-top: 8px; gap: 8px; }

@media (max-width: 640px) {
  .backlinks-grid { grid-template-columns: 1fr; }
  .quick-actions { grid-template-columns: 1fr; }
  .article-thumb { width: 64px; height: 48px; }
}
@media (prefers-reduced-motion: reduce) {
  .progress-fill, .chart-bar, .fab-btn, .onboarding-fill { transition: none; }
}
</style>
