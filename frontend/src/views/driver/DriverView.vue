<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from '../../components/Icon.vue'
import { useRouter } from 'vue-router'
import { io } from 'socket.io-client'
import { useAuthStore } from '../../stores/auth'
import { useDriverStore, QUEUE_LABELS } from '../../stores/driverStore'
import DriverNotifBell from '../../components/DriverNotifBell.vue'
import BBMTab from './BBMTab.vue'
import TripTab from './TripTab.vue'
import ServiceTab from './ServiceTab.vue'
import OvertimeDriverTab from './OvertimeDriverTab.vue'
import HelpCenter from '../../components/HelpCenter.vue'
import DriverProfileSheet from '../../components/DriverProfileSheet.vue'
import PwaInstallButton from '../../components/PwaInstallButton.vue'
import ConfirmDialog from '../../components/ConfirmDialog.vue'
import OnboardingTour from '../../components/OnboardingTour.vue'
import FlowGuide from '../../components/FlowGuide.vue'
import { onboardingSteps } from '../../content/help.js'
import { api } from '../../api'

const auth = useAuthStore()
const store = useDriverStore()
const router = useRouter()

const brandIcon = '/static/icon-192.png'

const dark = ref(localStorage.getItem('bpf_dark') === '1')
const toasts = ref([])
const helpOpen = ref(false)
const profileOpen = ref(false)
const confirmRef = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)
const tourOpen = ref(false)
const tourSteps = ref([])
const onboardKey = computed(() => `bpf_onboarded:${auth.user?.user_name || ''}`)
let tourTimer = null

function startTour() {
  helpOpen.value = false
  tourSteps.value = onboardingSteps('driver', auth.user)
  tourOpen.value = true
}
function finishTour() {
  if (auth.user?.user_name) localStorage.setItem(onboardKey.value, '1')
  tourOpen.value = false
}

// v2.132.0 — panel profil & kendaraan (ganti kendaraan dari header)
async function onProfileChanged() {
  await store.loadProfile()
  await loadPendingTask()
}

// v2.130.0 — 4 tab. Kasbon bukan lagi tab sendiri: ia hanya relevan untuk BBM
// (uang muka pembelian BBM), jadi hidup sebagai sub-tab di dalam BBM bersama
// kewajiban LPJ-nya. Navigasi bawah jadi lebih lega di layar HP.
const TABS = [
  { key: 'bbm', label: 'BBM', icon: 'fuel', hint: 'Klaim BBM, voucher rekanan, kasbon & LPJ' },
  { key: 'trip', label: 'Trip', icon: 'map', hint: 'Log perjalanan & hasil kunjungan' },
  { key: 'overtime', label: 'OT', icon: 'clock', hint: 'Pengajuan lembur' },
  { key: 'service', label: 'Service', icon: 'wrench', hint: 'Catatan kondisi mobil untuk GA' },
]
// Valuasi tab tersimpan: kunci lama/tak dikenal tidak boleh membuat layar kosong.
// `kasbon`/`rapor` (versi lama) dipetakan ke BBM: kasbon buka sub-tab,
// rapor kini menjadi feedback km/L setelah submit BBM.
const storedTab = localStorage.getItem('driverTab')
const tab = ref(TABS.some((t) => t.key === storedTab) ? storedTab : 'bbm')
const bbmStartView = ref(storedTab === 'kasbon' ? 'kasbon' : 'laporan')
const syncOpen = ref(false)

// v2.73.0 — konfirmasi serah terima kendaraan (confirmed_by_driver).
// Import identitas dari sesi di backend; body hanya kirim nopol.
const pendingTask = ref(null) // { nopol, vehicle_type, ... }
const confirming = ref(false)

async function loadPendingTask() {
  try {
    const rows = await api('/api/assignments/pending')
    if (!Array.isArray(rows)) return
    pendingTask.value = rows.find((r) => (r.driver_name || '').toUpperCase() === store.driverName) || null
  } catch { /* offline / error — banner skip */ }
}

async function confirmTask() {
  if (!pendingTask.value?.nopol) return
  confirming.value = true
  try {
    const r = await api('/api/assignments/confirm', { method: 'POST', body: { nopol: pendingTask.value.nopol } })
    if (r?.status === 'success') {
      toast(` ${r.msg || 'Konfirmasi berhasil'}`, 'success')
      pendingTask.value = null
    } else {
      toast((r?.msg || 'Konfirmasi gagal'), 'error')
      pendingTask.value = null
    }
  } catch (e) {
    const t = e.message || 'Konfirmasi gagal'
    toast(t, 'error')
    if (t.toLowerCase().includes('pending')) pendingTask.value = null
  } finally {
    confirming.value = false
  }
}

let socket = null
let syncTimer = null
let toastSeq = 0
let onOnline = null
let onOffline = null
let onVisible = null
let onPageShow = null

const queueLabel = computed(() => {
  const t = store.queueTotal
  if (!t) return ''
  return store.sync.failed ? `${t} antrean · ${store.sync.failed} gagal` : `${t} antrean`
})
const queueSizeLabel = computed(() => formatBytes(store.queueBytes))
const syncStateLabel = computed(() => {
  if (!store.online) return 'Offline'
  if (store.syncing) return 'Sinkron…'
  if (store.sync.auth) return 'Perlu login'
  if (store.sync.failed) return 'Ada data gagal'
  return 'Online'
})

function formatBytes(n) {
  const v = Number(n) || 0
  if (v < 1024) return `${v} B`
  if (v < 1024 * 1024) return `${Math.round(v / 1024)} KB`
  return `${(v / (1024 * 1024)).toFixed(1)} MB`
}

function formatTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleString('id-ID', { dateStyle: 'short', timeStyle: 'short' })
}

function itemStateLabel(it) {
  if (it.state === 'failed') return 'Gagal'
  if (it.nextAt && it.nextAt > Date.now()) return 'Tunggu'
  return 'Menunggu'
}

async function runSync(force = false) {
  let n = 0
  try {
    n = await store.syncAll({ force })
  } catch {
    toast('Sinkronisasi gagal — akan dicoba lagi', 'error')
    return 0
  }
  if (n > 0) toast(` ${n} data offline terkirim`, 'success')
  else if (store.sync.auth) toast('Sesi berakhir — login untuk mengirim antrean', 'warning')
  else if (store.sync.failed) toast('Ada data ditolak server — buka antrean', 'error')
  return n
}

async function retryItem(it) {
  const n = await store.retryItem(it.store, it.id)
  if (n > 0) toast('Data terkirim', 'success')
  else if (store.sync.auth) toast('Sesi berakhir — login ulang', 'warning')
  else toast('Masih gagal — periksa pesan error', 'error')
}

async function dropItem(it) {
  const label = QUEUE_LABELS[it.store] || it.store
  const okDrop = await ask(
    `Hapus data ${label} dari antrean? Data yang belum terkirim akan hilang.`,
    { title: 'Hapus data antrean', confirmText: 'Hapus', danger: true })
  if (!okDrop) return
  await store.dropItem(it.store, it.id)
  toast('Data antrean dihapus', 'warning')
}

function goLogin() {
  syncOpen.value = false
  doLogout()
}

function toast(text, type = '') {
  const id = ++toastSeq
  toasts.value.push({ id, text, type })
  setTimeout(() => { toasts.value = toasts.value.filter((t) => t.id !== id) }, 4500)
}

function switchTab(key) {
  tab.value = key
  localStorage.setItem('driverTab', key)
}

function toggleDark() {
  dark.value = !dark.value
  document.documentElement.classList.toggle('dark', dark.value)
  localStorage.setItem('bpf_dark', dark.value ? '1' : '0')
}

async function doLogout() {
  socket?.disconnect()
  await auth.logout()
  router.push({ name: 'login' })
}

function connectSocket() {
  try {
    socket = io({ path: '/workhub/socket.io', reconnection: true, reconnectionAttempts: Infinity, reconnectionDelay: 1000, timeout: 10000 })
    socket.on('connect', () => {
      if (store.driverName) socket.emit('join_driver', { name: store.driverName })
    })
    socket.on('driver_notification', (d) => {
      if (!d || !d.driver_name) return
      if (store.driverName && d.driver_name.toUpperCase() !== store.driverName) return
      store.pushNotification(d)
      toast(` ${d.message || 'Notifikasi baru'}`)
    })
  } catch { socket = null }
}

async function init() {
  document.documentElement.classList.toggle('dark', dark.value)
  await store.loadProfile()
  if (store.profile) {
    await store.refreshQueue()
    store.ensurePersistentStorage()
    store.loadDailyCode()
    store.loadNotifications()
    connectSocket()
    store.locate()
      .then(() => {
        if (store.gps.stale) {
          const jam = store.gps.at
            ? new Date(store.gps.at).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })
            : ''
          toast(` GPS belum aktif — memakai posisi terakhir${jam ? ` (${jam})` : ''}. Keluar ruangan lalu tekan "Isi Lokasi & Jam".`, 'warning')
        }
      })
      .catch(() => {
        toast('GPS tidak aktif — izinkan akses lokasi, lalu tekan "Isi Lokasi & Jam"', 'warning')
      })
    loadPendingTask() // v2.73.0 — cek serah terima yang belum dikonfirmasi
    // v2.127.0 — sync juga saat halaman dibuka (bukan hanya saat event
    // online / timer 30 detik): antrean dari sesi sebelumnya langsung dicoba.
    store.syncAll()
      .then((n) => { if (n) toast(` ${n} data offline terkirim`, 'success') })
      .catch(() => { /* dicoba lagi oleh timer/event online */ })
  }
  // Sinkronisasi: saat online kembali, app kembali terlihat (iOS/Android),
  // dan interval 30 detik selama halaman terlihat.
  onOnline = () => { store.online = true; runSync() }
  onOffline = () => { store.online = false }
  // v2.127.5 — pakai probe server, bukan hanya navigator.onLine yang bisa
  // tertinggal `false` setelah mode pesawat dimatikan.
  onVisible = () => {
    if (document.visibilityState !== 'visible') return
    runSync()
  }
  onPageShow = () => { runSync() }
  window.addEventListener('online', onOnline)
  window.addEventListener('offline', onOffline)
  document.addEventListener('visibilitychange', onVisible)
  window.addEventListener('pageshow', onPageShow)
  syncTimer = setInterval(() => {
    if (document.visibilityState !== 'visible') return
    runSync()
  }, 30000)
}

onMounted(async () => {
  await init()
  tourTimer = setTimeout(() => {
    if (auth.user?.user_name && localStorage.getItem(onboardKey.value) !== '1') startTour()
  }, 700)
})
onBeforeUnmount(() => {
  socket?.disconnect()
  clearInterval(syncTimer)
  clearTimeout(tourTimer)
  if (onOnline) window.removeEventListener('online', onOnline)
  if (onOffline) window.removeEventListener('offline', onOffline)
  if (onVisible) document.removeEventListener('visibilitychange', onVisible)
  if (onPageShow) window.removeEventListener('pageshow', onPageShow)
})
</script>

<template>
  <div class="driver-app">
    <!-- Header -->
    <header class="d-header">
      <img :src="brandIcon" alt="BPF" class="d-logo" />
      <button class="grow d-ident" type="button" aria-label="Buka profil & kendaraan"
              @click="profileOpen = true">
        <span class="d-name">{{ store.driverDisplayName || (auth.user?.full_name || 'Driver') }}</span>
        <span class="muted d-ident-sub">
          {{ store.profile?.nopol || '' }} · {{ store.profile?.vehicle_type || '' }}
        </span>
      </button>
      <PwaInstallButton />
      <button class="btn-icon" title="Bantuan & glosarium" aria-label="Bantuan" @click="helpOpen = true"><Icon name="help" :size="18" /></button>
      <DriverNotifBell />
      <button class="btn-icon" :title="dark ? 'Mode terang' : 'Mode gelap'" :aria-label="dark ? 'Mode terang' : 'Mode gelap'" @click="toggleDark"><Icon :name="dark ? 'sun' : 'moon'" :size="18" /></button>
      <button class="btn-icon" title="Keluar" aria-label="Keluar" @click="doLogout"><Icon name="logout" :size="18" /></button>
    </header>

    <!-- Status bar -->
    <div class="d-status" :class="store.online ? 'on' : 'off'">
      <span class="d-state"><span class="d-dot" :class="{ on: store.online }" aria-hidden="true"></span>{{ syncStateLabel }}</span>
      <button v-if="queueLabel" type="button" class="d-queue" :aria-label="'Buka antrean: ' + queueLabel" @click="syncOpen = true">
        <Icon name="list" :size="13" /> {{ queueLabel }}
      </button>
      <div class="spacer"></div>
      <button class="btn btn-sm" :disabled="store.syncing || !store.online" @click="runSync()">
        <Icon :name="store.syncing ? 'clock' : 'refresh'" :size="14" />
        {{ store.syncing ? 'Sinkron…' : 'Sinkron' }}
      </button>
    </div>

    <!-- Sesi habis di tengah sync: antrean tetap aman, minta login ulang -->
    <div v-if="store.sync.auth" class="d-auth" role="alert">
      <span><Icon name="lock" :size="14" /> Sesi berakhir — {{ store.queueTotal }} data menunggu dikirim.</span>
      <button class="btn btn-sm btn-primary" @click="goLogin">Masuk</button>
    </div>

    <!-- Error profil -->
    <div v-if="store.profileErr" class="d-error">
      <p><Icon name="alert-triangle" :size="18" /> {{ store.profileErr }}</p>
      <button class="btn btn-primary" @click="doLogout"><Icon name="logout" :size="16" /> Keluar &amp; hubungi Admin</button>
    </div>

    <template v-else>
      <!-- Serah terima kendaraan: konfirmasi tugas baru (v2.73.0) -->
      <div v-if="pendingTask" class="d-handover" role="status">
        <div class="d-handover-text">
          <b><Icon name="truck" :size="16" /> Serah Terima Kendaraan</b>
          <span class="muted" style="font-size:11px;">
            {{ pendingTask.nopol }} · {{ pendingTask.vehicle_type }} —
            <template v-if="pendingTask.handover_request_id">
              unggah odometer + foto kendaraan yang Anda terima.
            </template>
            <template v-else>
              pastikan kondisi kendaraan sudah dicek, lalu konfirmasi.
            </template>
          </span>
        </div>
        <button v-if="pendingTask.handover_request_id" class="btn btn-primary"
                @click="profileOpen = true"><Icon name="camera" :size="16" /> Isi Serah Terima</button>
        <button v-else class="btn btn-primary" :disabled="confirming" @click="confirmTask">
          {{ confirming ? '⏳ Menyimpan…' : ' Konfirmasi Serah Terima' }}
        </button>
      </div>

      <!-- Konten tab -->
      <main class="d-content">
        <FlowGuide audience="driver" />
        <BBMTab v-show="tab === 'bbm'" :start-view="bbmStartView" @toast="toast" @switch-tab="switchTab" />
        <TripTab v-show="tab === 'trip'" @toast="toast" />
        <OvertimeDriverTab v-show="tab === 'overtime'" @toast="toast" />
        <ServiceTab v-show="tab === 'service'" @toast="toast" />
      </main>

      <!-- Bottom nav -->
      <nav class="d-nav">
        <button v-for="t in TABS" :key="t.key" class="d-nav-item" :class="{ active: tab === t.key }"
                :title="t.hint" :aria-label="t.label + ' — ' + t.hint" @click="switchTab(t.key)">
          <span class="d-nav-ico"><Icon :name="t.icon" :size="20" /></span>
          <span class="d-nav-label">{{ t.label }}</span>
        </button>
      </nav>
    </template>

    <!-- v2.132.0 — profil & ganti kendaraan (dibuka dari blok identitas header) -->
    <DriverProfileSheet v-model="profileOpen" @changed="onProfileChanged" />

    <!-- Panel antrean & status sinkronisasi -->
    <div v-if="syncOpen" class="d-sync-overlay" @click.self="syncOpen = false">
      <section class="d-sync-panel" role="dialog" aria-modal="true" aria-label="Antrean sinkronisasi">
        <header class="d-sync-head">
          <b><Icon name="list" :size="16" /> Sinkronisasi</b>
          <button class="btn-icon" type="button" aria-label="Tutup" @click="syncOpen = false">✕</button>
        </header>
        <p class="d-sync-meta">
          {{ store.lastSync ? 'Terakhir: ' + formatTime(store.lastSync) : 'Belum pernah sinkron' }}
          · {{ store.sync.pending }} menunggu
          <span v-if="store.sync.failed"> · {{ store.sync.failed }} gagal</span>
          <span v-if="store.queueBytes"> · {{ queueSizeLabel }}</span>
        </p>
        <p v-if="store.sync.auth" class="d-sync-auth">
          Sesi berakhir. Login ulang agar {{ store.queueTotal }} data bisa dikirim.
        </p>
        <div v-if="!store.queueItems.length" class="d-sync-empty">
           <Icon name="check-circle" :size="16" /> Tidak ada data menunggu. Semua sudah terkirim.
        </div>
        <ul v-else class="d-sync-list">
          <li v-for="it in store.queueItems" :key="it.store + ':' + it.id" class="d-sync-item">
            <div class="d-sync-row">
              <b>{{ QUEUE_LABELS[it.store] || it.store }}</b>
              <span class="d-sync-time">{{ formatTime(it.timestamp) }}</span>
              <span class="d-sync-badge" :class="it.state === 'failed' ? 'bad' : 'wait'">
                {{ itemStateLabel(it) }}
              </span>
            </div>
            <div v-if="it.lastError" class="d-sync-err">{{ it.lastError }}</div>
            <div class="d-sync-actions">
              <button class="btn btn-sm" type="button" :disabled="store.syncing" @click="retryItem(it)">
                Coba lagi
              </button>
              <button class="btn btn-sm btn-danger" type="button" :disabled="store.syncing" @click="dropItem(it)">
                Hapus
              </button>
            </div>
          </li>
        </ul>
        <div class="d-sync-foot">
          <button class="btn btn-primary" type="button" :disabled="store.syncing || !store.online" @click="runSync(true)">
            <Icon name="refresh" :size="15" /> {{ store.syncing ? 'Mengirim…' : 'Sinkron sekarang' }}
          </button>
        </div>
      </section>
    </div>

    <!-- Toasts -->
    <ConfirmDialog ref="confirmRef" />
    <HelpCenter :open="helpOpen" path="/driver" :role="auth.role" @close="helpOpen = false" @replay-tour="startTour" />
    <OnboardingTour :open="tourOpen" :steps="tourSteps" @close="finishTour" @done="finishTour" />
    <div class="d-toasts">
      <transition-group name="toast">
        <div v-for="t in toasts" :key="t.id" class="d-toast" :class="t.type">{{ t.text }}</div>
      </transition-group>
    </div>
  </div>
</template>

<style scoped>
/* Overhaul PWA driver: header ringkas, status pill, nav ikon garis, target sentuh besar */
.driver-app {
  min-height: 100vh; display: flex; flex-direction: column;
  background: var(--bg); max-width: 640px; margin: 0 auto;
}
.d-header {
  position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: 8px;
  padding: 10px 14px; background: var(--surface); border-bottom: 1px solid var(--border);
  box-shadow: 0 1px 0 rgba(15, 23, 42, .02);
}
.d-logo { width: 36px; height: 36px; border-radius: 10px; border: 1px solid var(--border); flex: none; }
.d-name { font-weight: 800; font-size: 14px; letter-spacing: -.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.d-ident {
  display: flex; flex-direction: column; align-items: flex-start; gap: 1px;
  background: none; border: none; padding: 3px 6px; margin-left: -4px; cursor: pointer; text-align: left;
  color: inherit; min-width: 0; border-radius: 10px; min-height: 40px; transition: background .15s;
  -webkit-tap-highlight-color: transparent;
}
.d-ident:hover, .d-ident:focus-visible { background: var(--surface-2); }
.d-ident-sub { font-size: 11px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.d-status {
  display: flex; align-items: center; gap: 8px; margin: 10px 14px 0; padding: 8px 12px;
  font-size: 11.5px; background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
}
.d-state { display: inline-flex; align-items: center; gap: 6px; font-weight: 700; color: var(--text-2); }
.d-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--warning); flex: none; }
.d-dot.on { background: var(--success); }
.d-queue {
  display: inline-flex; align-items: center; gap: 4px;
  background: var(--danger); color: #fff; font-size: 10.5px; font-weight: 700;
  padding: 4px 9px; border-radius: 999px; border: none; cursor: pointer; min-height: 26px;
}
.d-auth {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  margin: 10px 14px 0; padding: 9px 12px; font-size: 11.5px; font-weight: 600;
  background: var(--danger-soft); color: var(--danger); border: 1px solid color-mix(in srgb, var(--danger) 35%, var(--border)); border-radius: 12px;
}
html.dark .d-auth { color: #fca5a5; }
.d-error { padding: 30px 20px; text-align: center; }
.d-handover {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  margin: 10px 14px 0; padding: 12px; border-radius: 14px;
  background: var(--primary-soft); border: 1px solid color-mix(in srgb, var(--primary) 30%, var(--border)); color: var(--text);
}
.d-handover-text { display: flex; flex-direction: column; gap: 2px; flex: 1; min-width: 150px; }
.d-content { flex: 1; padding: 12px 14px 94px; display: flex; flex-direction: column; gap: 12px; }
.d-nav {
  position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: 100%; max-width: 640px;
  display: flex; background: var(--surface); border-top: 1px solid var(--border); z-index: 30;
  box-shadow: 0 -4px 20px rgba(15, 23, 42, .06);
  /* iPhone: jarak aman dari home-indicator */
  padding-bottom: env(safe-area-inset-bottom, 0px);
}
.d-nav-item {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px;
  min-height: 52px; padding: 6px 0 8px; background: none; border: none; cursor: pointer; opacity: .55;
  color: var(--text-2); transition: opacity .15s, color .15s;
  -webkit-tap-highlight-color: transparent;
}
.d-nav-item.active { opacity: 1; color: var(--primary); }
.d-nav-ico {
  display: flex; align-items: center; justify-content: center; width: 50px; height: 28px;
  border-radius: 999px; transition: background .2s, color .2s;
}
.d-nav-item.active .d-nav-ico { background: var(--primary-soft); }
.d-nav-label { font-size: 11px; font-weight: 700; }
/* Sentuhan konsisten untuk komponen di dalam tab driver */
.driver-app :deep(.tab-page) { display: flex; flex-direction: column; gap: 10px; }
.driver-app :deep(.card) { box-shadow: none; }
.driver-app :deep(.input), .driver-app :deep(.select), .driver-app :deep(.textarea) { min-height: 44px; }
.driver-app :deep(.btn) { min-height: 40px; }
.driver-app :deep(.field label) { font-size: 11px; font-weight: 600; color: var(--text-2); }
.d-toasts { position: fixed; bottom: calc(76px + env(safe-area-inset-bottom, 0px)); left: 50%; transform: translateX(-50%); z-index: 200; display: flex; flex-direction: column; gap: 8px; width: min(92vw, 560px); align-items: center; pointer-events: none; }

/* Panel sinkronisasi (v2.127.0) */
.d-sync-overlay {
  position: fixed; inset: 0; z-index: 150; display: flex; align-items: flex-end; justify-content: center;
  background: rgba(15, 23, 42, .55);
}
.d-sync-panel {
  width: 100%; max-width: 640px; max-height: 82vh; overflow: auto;
  background: var(--surface); border-top: 1px solid var(--border);
  border-radius: 18px 18px 0 0; padding: 14px 14px calc(14px + env(safe-area-inset-bottom, 0px));
  box-shadow: 0 -12px 40px rgba(15, 23, 42, .35);
}
.d-sync-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.d-sync-meta { margin: 6px 0 10px; font-size: 11px; color: var(--text-3); }
.d-sync-auth {
  margin: 0 0 10px; padding: 8px 10px; border-radius: 10px; font-size: 11px;
  background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca;
}
html.dark .d-sync-auth { background: rgba(220, 38, 38, .15); border-color: rgba(220, 38, 38, .4); color: #fca5a5; }
.d-sync-empty { padding: 22px 8px; text-align: center; font-size: 12px; color: var(--text-3); }
.d-sync-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.d-sync-item { border: 1px solid var(--border); border-radius: 12px; padding: 9px 10px; background: var(--bg); }
.d-sync-row { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.d-sync-time { font-size: 10px; color: var(--text-3); }
.d-sync-badge { margin-left: auto; font-size: 9px; font-weight: 700; padding: 2px 7px; border-radius: 8px; text-transform: uppercase; }
.d-sync-badge.wait { background: var(--bg-2, #fef3c7); color: var(--warning); }
.d-sync-badge.bad { background: #fee2e2; color: var(--danger); }
.d-sync-err { margin-top: 4px; font-size: 10px; color: var(--danger); line-height: 1.35; }
.d-sync-actions { display: flex; gap: 6px; margin-top: 7px; }
.d-sync-foot { position: sticky; bottom: 0; padding-top: 12px; background: var(--surface); }
.d-sync-foot .btn { width: 100%; justify-content: center; }
.d-toast { background: var(--card, #1e293b); color: #fff; padding: 10px 16px; border-radius: 12px; font-size: 12px; font-weight: 600; box-shadow: 0 8px 24px rgba(15, 23, 42, .3); text-align: center; }
.d-toast.error { background: var(--danger); }
.d-toast.warning { background: var(--warning); }
.d-toast.success { background: var(--success); }
.toast-enter-active, .toast-leave-active { transition: all .3s ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(10px); }
</style>
