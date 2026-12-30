<script setup>
import { computed, nextTick, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import { canAccessMeta } from '../router/access'
import { useRealtimeStore } from '../stores/realtime'
import { identity } from '../stores/identity'
import NotificationBell from '../components/NotificationBell.vue'
import PwaInstallButton from '../components/PwaInstallButton.vue'
import ToastStack from '../components/ToastStack.vue'
import HelpCenter from '../components/HelpCenter.vue'
import OnboardingTour from '../components/OnboardingTour.vue'
import AgendaTodayBar from '../components/AgendaTodayBar.vue'
import Icon from '../components/Icon.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Modal from '../components/Modal.vue'
import EmptyState from '../components/EmptyState.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { MENU_GROUPS } from '../config/menu'
import { onboardingSteps } from '../content/help.js'
import { enableUsabilityModeFromUrl, markFirstAction, markSessionStart } from '../utils/usability.js'
import { useBranchContext } from '../stores/branchContext'

const auth = useAuthStore()
const rt = useRealtimeStore()
const route = useRoute()
const router = useRouter()
// Ref di-destructure agar template otomatis meng-unwrap (`branchActive`),
// bukan objek pembungkus yang tidak reaktif di template.
const { active: branchActive, enter: enterBranchCtx, leave: leaveBranchCtx } = useBranchContext()

// v2.123.0 — kartu Agenda hanya di beranda/dashboard role, bukan di semua halaman.
const DASHBOARD_ROUTES = new Set(['home', 'dashboard', 'finance', 'ga', 'marketing', 'chief-driver'])
const isDashboard = computed(() => DASHBOARD_ROUTES.has(String(route.name || '')))

// v2.114.0 — switcher cabang di topbar khusus Admin Pusat. Admin cabang tetap
// terkunci (server menolak /api/branches/switch).
const branches = ref([])
const currentBranchCode = ref('')
const branchBusy = ref(false)
const branchSwitchErr = ref('')
const lastBranchCode = ref('')
const showBranchSwitcher = computed(() => auth.role === 'admin' && auth.isHoAdmin)

// Fase 1 UI/UX — satu banner lingkup peran, tiga keadaan, agar tidak ada dua
// banner yang saling bertentangan. Prioritas: konteks cabang aktif > HO > cabang.
const scopeBanner = computed(() => {
  if (showBranchSwitcher.value && branchActive.value) {
    return { kind: 'ho-branch' }
  }
  if (auth.role !== 'admin') return null
  if (auth.isHoAdmin) {
    return { kind: 'ho', text: 'Admin Pusat — akses semua cabang.' }
  }
  const branch = auth.user?.branch_name || auth.user?.branch_code || ''
  return {
    kind: 'branch',
    text: `Admin Cabang${branch ? ` ${branch}` : ''} — hanya data cabang ini.`,
  }
})

async function loadBranches() {
  if (!showBranchSwitcher.value) return
  try {
    const d = await api('/api/branches/current')
    branches.value = (d?.branches || []).filter((b) => b.is_active)
    currentBranchCode.value = d?.current?.code || auth.user?.branch_code || ''
  } catch { /* switcher opsional — jangan ganggu layout */ }
}

async function onSwitchBranch(ev) {
  const code = ev?.target?.value
  if (!code || code === currentBranchCode.value || branchBusy.value) return
  lastBranchCode.value = code
  branchBusy.value = true
  branchSwitchErr.value = ''
  try {
    await api('/api/branches/switch', { method: 'POST', body: { code } })
    const b = branches.value.find((x) => x.code === code)
    enterBranchCtx(code, b?.name || code)
    // Semua halaman menyimpan data per cabang di memori — muat ulang bersih
    // lebih aman daripada mencoba menyegarkan belasan komponen satu per satu.
    window.location.reload()
  } catch (e) {
    branchSwitchErr.value = e.message
    if (ev?.target) ev.target.value = currentBranchCode.value
  } finally {
    branchBusy.value = false
  }
}

function retryBranchSwitch() {
  branchSwitchErr.value = ''
  onSwitchBranch({ target: { value: lastBranchCode.value } })
}

function backToPusat() {
  leaveBranchCtx()
  router.push('/dashboard')
}

const open = ref(false)
const isMobile = ref(false)
const sidebarEl = ref(null)
const burgerBtn = ref(null)
const rtOn = ref(false)
const dark = ref(localStorage.getItem('bpf_dark') === '1')
const hc = ref(localStorage.getItem('bpf_hc') === '1')
const brandIcon = '/static/icon-192.png'

function canSee(m) {
  // v2.136.1 — `hoAdminOnly` (CCTV) hanya menolak admin cabang; it_sby lolos.
  if (!canAccessMeta(m, auth)) return false
  // v2.37.0: Admin cabang (admin_<kode>) tidak melihat menu lintas cabang
  if (['/access-review', '/logs'].includes(m.path) && !auth.isHoAdmin) return false
  // v2.45.0: ACC urusan divisi terkait — admin tidak terlibat ACC apa pun
  if (m.path === '/approvals' && auth.role === 'admin') return false
  return true
}

const menuGroups = computed(() => MENU_GROUPS
  .map((g) => ({ label: g.label, items: g.items.filter(canSee) }))
  .filter((g) => g.items.length))
const items = computed(() => menuGroups.value.flatMap((g) => g.items))
function matchesPath(path) {
  return route.path === path || route.path.startsWith(`${path}/`)
}
const pageTitle = computed(() => route.meta?.title || (items.value.find((i) => matchesPath(i.path))?.label || 'Dashboard'))
const activeGroup = computed(() => menuGroups.value.find((g) => g.items.some((i) => matchesPath(i.path)))?.label || '')
const breadcrumb = computed(() => {
  if (route.path === '/') return []
  return activeGroup.value ? [activeGroup.value, pageTitle.value] : [pageTitle.value]
})

// ---- Badge angka antrean (P1) ----
const badges = ref({})
let badgeTimer = null
async function loadBadges() {
  try {
    const d = await api('/api/nav/badges')
    badges.value = d?.badges || {}
  } catch { /* badge bersifat opsional */ }
}
function scheduleBadges() {
  clearTimeout(badgeTimer)
  badgeTimer = setTimeout(loadBadges, 800)
}
function badgeFor(m) {
  const n = m.badge ? Number(badges.value[m.badge] || 0) : 0
  if (!n) return ''
  return n > 99 ? '99+' : String(n)
}

// ---- Pencarian menu (Ctrl/Cmd+K) ----
const searchOpen = ref(false)
const searchQ = ref('')
const searchIdx = ref(0)
const searchInput = ref(null)
const flatMenu = computed(() => menuGroups.value.flatMap((g) => g.items.map((m) => ({ ...m, group: g.label }))))
const searchResults = computed(() => {
  const q = searchQ.value.trim().toLowerCase()
  if (!q) return flatMenu.value
  return flatMenu.value.filter((m) => `${m.label} ${m.group} ${m.path} ${m.keywords || ''}`.toLowerCase().includes(q))
})
function openSearch() {
  searchOpen.value = true
  searchQ.value = ''
  searchIdx.value = 0
  nextTick(() => searchInput.value?.focus())
}
function closeSearch() {
  searchOpen.value = false
  searchQ.value = ''
}
function goSearch(m) {
  if (!m) return
  markFirstAction(`menu:${m.label || m.path}`)
  closeSearch()
  open.value = false
  router.push(m.path)
}
function moveSearch(delta) {
  const n = searchResults.value.length
  if (!n) return
  searchIdx.value = (searchIdx.value + delta + n) % n
}
function onSearchKey(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); moveSearch(1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); moveSearch(-1) }
  else if (e.key === 'Enter') { e.preventDefault(); goSearch(searchResults.value[searchIdx.value]) }
  else if (e.key === 'Escape') { e.preventDefault(); closeSearch() }
}
function isTyping(e) {
  const t = e.target
  return !!t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)
}

// ---- P4: bantuan, glosarium, onboarding ----
const helpOpen = ref(false)
const tourOpen = ref(false)
const tourSteps = ref([])
const onboardKey = computed(() => `bpf_onboarded:${auth.user?.user_name || ''}`)

function openHelp() {
  helpOpen.value = true
}
function startTour() {
  if (!auth.user) return
  helpOpen.value = false
  tourSteps.value = onboardingSteps(auth.role, auth.user, auth.isHoAdmin)
  tourOpen.value = true
}
function finishTour() {
  if (auth.user?.user_name) localStorage.setItem(onboardKey.value, '1')
  tourOpen.value = false
}
let tourTimer = null

function onGlobalKey(e) {
  if ((e.ctrlKey || e.metaKey) && String(e.key).toLowerCase() === 'k') {
    e.preventDefault()
    searchOpen.value ? closeSearch() : openSearch()
  } else if (e.key === 'Escape' && searchOpen.value) {
    closeSearch()
  } else if (e.key === 'Escape' && open.value) {
    closeNav()
  } else if (e.key === '?' && !isTyping(e)) {
    e.preventDefault()
    openHelp()
  }
}
watch(searchQ, () => { searchIdx.value = 0 })
const initials = computed(() => (auth.user?.full_name || auth.user?.user_name || '?').slice(0, 2).toUpperCase())

// Warna peran dipusatkan di StatusBadge, bukan warna acak per akun.
const ROLE_TONE = {
  admin: 'info', ga: 'success', finance: 'warning', marketing: 'warning',
  chief_driver: 'accent', driver: 'success', ob: 'info', security: 'warning',
  receptionist: 'accent', traineer: 'warning', ga_hr: 'accent',
  content: 'accent', content_creator: 'accent', it: 'accent',
}
const roleTone = computed(() => ROLE_TONE[auth.role] || 'neutral')

const todayLabel = new Date().toLocaleDateString('id-ID', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
})
const todayISO = new Date().toISOString().slice(0, 10)
const navSlug = (label) => label.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '')

// Drawer ponsel: inert saat tertutup, fokus terjaga saat dibuka/ditutup.
let mq = null
function onMq(e) { isMobile.value = e.matches }
function toggleNav() { open.value = !open.value }
function closeNav() {
  if (!open.value) return
  open.value = false
  nextTick(() => burgerBtn.value?.focus())
}
watch(open, async (v) => {
  if (!v || !isMobile.value) return
  await nextTick()
  sidebarEl.value?.querySelector('.side-nav a')?.focus()
})

function toggleDark() {
  dark.value = !dark.value
  document.documentElement.classList.toggle('dark', dark.value)
  localStorage.setItem('bpf_dark', dark.value ? '1' : '0')
}

function toggleHc() {
  hc.value = !hc.value
  document.documentElement.classList.toggle('hc', hc.value)
  localStorage.setItem('bpf_hc', hc.value ? '1' : '0')
}

const confirmRef = ref(null)
const logoutBusy = ref(false)
async function doLogout() {
  const ok = await (confirmRef.value?.open('Keluar dari WorkHub?', {
    title: 'Keluar', confirmText: 'Keluar', danger: true,
  }) ?? Promise.resolve(false))
  if (!ok) return
  logoutBusy.value = true
  try {
    await auth.logout()
    router.push({ name: 'login' })
  } finally {
    logoutBusy.value = false
  }
}

function connectRealtime() {
  rt.connect(auth.role)
  watchRealtime()
}

let unwatchRt = null
function watchRealtime() {
  unwatchRt?.()
  unwatchRt = watch(
    () => rt.connected,
    (v) => { rtOn.value = v }
  )
}

let badgeInterval = null
let unwatchBadges = []
onMounted(() => {
  mq = window.matchMedia('(max-width: 900px)')
  isMobile.value = mq.matches
  mq.addEventListener?.('change', onMq)
  enableUsabilityModeFromUrl(window.location.search)
  markSessionStart()
  document.documentElement.classList.toggle('dark', dark.value)
  document.documentElement.classList.toggle('hc', hc.value)
  connectRealtime()
  loadBadges()
  loadBranches()
  unwatchBadges = [
    watch(() => rt.items.length, scheduleBadges),
    watch(() => rt.receptionistSeq, scheduleBadges),
  ]
  badgeInterval = setInterval(() => {
    if (document.visibilityState === 'visible') loadBadges()
  }, 60000)
  tourTimer = setTimeout(() => {
    if (auth.user?.user_name && localStorage.getItem(onboardKey.value) !== '1') startTour()
  }, 700)
  document.addEventListener('keydown', onGlobalKey)
})
onBeforeUnmount(() => {
  mq?.removeEventListener?.('change', onMq)
  unwatchRt?.(); rt.disconnect()
  unwatchBadges.forEach((fn) => fn())
  clearTimeout(badgeTimer)
  clearInterval(badgeInterval)
  clearTimeout(tourTimer)
  document.removeEventListener('keydown', onGlobalKey)
})
</script>

<template>
  <div class="app-shell">
    <a href="#konten" class="skip-link">Langsung ke konten</a>
    <button
      type="button"
      class="backdrop"
      :class="{ show: open }"
      aria-label="Tutup menu"
      tabindex="-1"
      @click="closeNav"
    ></button>

    <aside
      id="app-sidebar"
      ref="sidebarEl"
      class="sidebar"
      :class="{ open }"
      :inert="isMobile && !open ? true : undefined"
      :aria-hidden="isMobile && !open ? 'true' : undefined"
    >
      <div class="brand">
        <img :src="brandIcon" alt="BPF" />
        <div>
          <b>{{ identity.system_name }}</b>
          <span>{{ identity.company_name }}</span>
        </div>
      </div>

      <nav class="side-nav" aria-label="Menu utama">
        <section
          v-for="g in menuGroups"
          :key="g.label"
          class="nav-group"
          :aria-labelledby="`nav-sec-${navSlug(g.label)}`"
        >
          <h2 class="nav-sec" :id="`nav-sec-${navSlug(g.label)}`">{{ g.label }}</h2>
          <ul class="nav-list">
            <li v-for="m in g.items" :key="m.path">
              <router-link :to="m.path" @click="open = false">
                <Icon :name="m.icon" :size="18" class="nav-ico" />
                <span class="nav-label">{{ m.label }}</span>
                <StatusBadge
                  v-if="badgeFor(m)"
                  tone="danger"
                  :label="badgeFor(m)"
                  :title="`${badgeFor(m)} menunggu tindakan`"
                />
              </router-link>
            </li>
          </ul>
        </section>
      </nav>

      <div class="user-card">
        <div class="avatar">{{ initials }}</div>
        <div class="grow" style="min-width:0;">
          <div class="u-name">{{ auth.user?.full_name || auth.user?.user_name }}</div>
          <div class="u-role">
            <StatusBadge :tone="roleTone" :label="auth.meta?.label || ''" />
            <span v-if="auth.user?.branch_name" class="branch-chip">
              <Icon name="building" :size="12" /> {{ auth.user.branch_name }}
            </span>
            <span v-if="auth.role === 'admin' && !auth.isHoAdmin" class="branch-chip" title="Admin cabang — terkunci ke cabang ini">
              <Icon name="lock" :size="12" /> Cabang
            </span>
          </div>
        </div>
        <router-link class="btn-icon" to="/profile" title="Profil Saya" aria-label="Profil Saya">
          <Icon name="user" :size="18" />
        </router-link>
        <button class="btn-icon" title="Keluar" aria-label="Keluar" :aria-busy="logoutBusy" @click="doLogout">
          <Icon name="logout" :size="18" />
        </button>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <button
          ref="burgerBtn"
          class="btn-icon burger"
          title="Menu"
          aria-label="Buka menu"
          aria-controls="app-sidebar"
          :aria-expanded="open"
          @click="toggleNav"
        >
          <Icon name="menu" :size="18" />
        </button>
        <h1 class="topbar-title">{{ pageTitle }}</h1>
        <button class="search-trigger" title="Cari menu (Ctrl+K)" aria-label="Cari menu" @click="openSearch">
          <Icon name="search" :size="16" />
          <span class="search-label">Cari menu</span>
          <kbd>Ctrl K</kbd>
        </button>
        <time class="muted topbar-date tnum" :datetime="todayISO">{{ todayLabel }}</time>
        <div class="spacer"></div>
        <label v-if="showBranchSwitcher" class="ho-branch-switch" title="Cabang kerja Admin Pusat — aksi di halaman ini tercatat atas nama cabang yang dipilih">
          <Icon name="building" :size="14" />
          <select class="select" :value="currentBranchCode" :disabled="branchBusy"
                  aria-label="Ganti cabang kerja" @change="onSwitchBranch">
            <option v-for="b in branches" :key="b.code" :value="b.code">{{ b.code }} — {{ b.name }}</option>
          </select>
        </label>
        <span class="rt-dot" :class="rtOn ? 'on' : 'off'"
              :title="rtOn ? 'Realtime terhubung' : 'Realtime terputus'"
              :aria-label="rtOn ? 'Realtime terhubung' : 'Realtime terputus'">
          <Icon :name="rtOn ? 'check-circle' : 'alert-triangle'" :size="14" />
          <span class="rt-text">{{ rtOn ? 'Realtime' : 'Offline' }}</span>
        </span>
        <PwaInstallButton />
        <button class="btn-icon" title="Bantuan & glosarium (?)" aria-label="Bantuan" @click="openHelp">
          <Icon name="help" :size="18" />
        </button>
        <NotificationBell />
        <button class="btn-icon" :title="hc ? 'Mode kontras normal' : 'Mode kontras tinggi'" :aria-label="hc ? 'Mode kontras normal' : 'Mode kontras tinggi'" @click="toggleHc">
          <Icon name="contrast" :size="18" />
        </button>
        <button class="btn-icon" :title="dark ? 'Mode terang' : 'Mode gelap'" :aria-label="dark ? 'Mode terang' : 'Mode gelap'" @click="toggleDark">
          <Icon :name="dark ? 'sun' : 'moon'" :size="18" />
        </button>
      </header>

      <main class="content" id="konten" tabindex="-1">
        <div v-if="auth.user?.mfa_disabled_by_admin" class="alert alert-warning mfa-admin-banner" role="status">
          <Icon name="alert-triangle" :size="16" />
          <span v-if="auth.user?.mfa_enrolled">
            MFA dinonaktifkan oleh Admin.
            <router-link to="/profile">Aktifkan kembali di Profil Saya</router-link>.
          </span>
          <span v-else>
            Kewajiban MFA dinonaktifkan oleh Admin.
            <router-link to="/profile">Daftarkan MFA di Profil Saya</router-link> untuk mengaktifkannya.
          </span>
        </div>
        <!-- v2.114.0 — banner konteks Admin Pusat: jangan sampai aksi nyasar -->
        <div v-if="scopeBanner?.kind === 'ho-branch'" class="ho-ctx alert alert-warning" role="status">
          <span class="banner-copy">
            <Icon name="alert-triangle" :size="16" />
            <span>
              Anda <b>Admin Pusat</b> sedang melihat <b>{{ branchActive.name }}</b>
              ({{ branchActive.code }}). Aksi di halaman ini tercatat atas nama cabang tersebut.
            </span>
          </span>
          <button class="btn btn-sm" @click="backToPusat">
            <Icon name="arrow-left" :size="14" /> Kembali ke Pusat
          </button>
        </div>
        <!-- Fase 1 UI/UX — lingkup peran terlihat tanpa harus menebak dari menu. -->
        <div v-else-if="scopeBanner" class="scope-banner alert alert-info" :class="`scope-${scopeBanner.kind}`" role="status">
          <span class="banner-copy">
            <Icon :name="scopeBanner.kind === 'ho' ? 'shield' : 'lock'" :size="16" />
            <span>{{ scopeBanner.text }}</span>
          </span>
          <button class="btn btn-sm" type="button" @click="openHelp">Apa bedanya?</button>
        </div>
        <div v-if="branchSwitchErr" class="alert alert-warning branch-err" role="alert">
          <span class="banner-copy">
            <Icon name="alert-triangle" :size="16" />
            <span>{{ branchSwitchErr }}</span>
          </span>
          <span class="row">
            <button class="btn btn-sm" type="button" @click="retryBranchSwitch">Coba lagi</button>
            <button class="btn-icon" type="button" aria-label="Tutup pesan" title="Tutup pesan" @click="branchSwitchErr = ''">
              <Icon name="x" :size="16" />
            </button>
          </span>
        </div>
        <nav v-if="breadcrumb.length" class="crumb" aria-label="Breadcrumb">
          <router-link to="/">Beranda</router-link>
          <template v-for="(c, i) in breadcrumb" :key="`${c}-${i}`">
            <span class="crumb-sep" aria-hidden="true">/</span>
            <span :class="{ 'crumb-cur': i === breadcrumb.length - 1 }" :aria-current="i === breadcrumb.length - 1 ? 'page' : undefined">{{ c }}</span>
          </template>
        </nav>
        <AgendaTodayBar v-if="isDashboard" />
        <router-view />
      </main>
    </div>

    <Modal v-if="searchOpen" title="Cari menu" @close="closeSearch">
      <label class="sr-only" for="menu-search">Cari menu</label>
      <input
        id="menu-search"
        ref="searchInput"
        v-model="searchQ"
        class="input"
        type="search"
        role="combobox"
        aria-expanded="true"
        aria-controls="menu-results"
        :aria-activedescendant="searchResults.length ? `menu-opt-${searchIdx}` : undefined"
        placeholder="Cari menu… (mis. kasbon, air minum, pengaturan)"
        autocomplete="off"
        @keydown="onSearchKey"
      />
      <div id="menu-results" class="search-list" role="listbox" aria-label="Hasil pencarian menu">
        <button
          v-for="(m, i) in searchResults"
          :id="`menu-opt-${i}`"
          :key="m.path"
          type="button"
          class="search-item"
          :class="{ active: i === searchIdx }"
          role="option"
          :aria-selected="i === searchIdx ? 'true' : 'false'"
          @mouseenter="searchIdx = i"
          @click="goSearch(m)"
        >
          <Icon :name="m.icon" :size="16" class="search-ico" />
          <span class="grow" style="min-width:0;text-align:left;">
            <b>{{ m.label }}</b>
            <small>{{ m.group }}</small>
          </span>
          <StatusBadge v-if="badgeFor(m)" tone="danger" :label="badgeFor(m)" />
        </button>
        <EmptyState v-if="!searchResults.length" icon-name="search" message="Menu tidak ditemukan" hint="Coba kata lain." />
      </div>
      <div class="search-foot">↑↓ pilih · Enter buka · Esc tutup</div>
    </Modal>
    <ConfirmDialog ref="confirmRef" />
    <HelpCenter :open="helpOpen" :path="route.path" :tab="String(route.query.tab || '')" :role="auth.role" @close="helpOpen = false" @replay-tour="startTour" />
    <OnboardingTour :open="tourOpen" :steps="tourSteps" @close="finishTour" @done="finishTour" />
    <ToastStack />
  </div>
</template>

<style scoped>
.nav-group { margin-bottom: 4px; }
.nav-group .nav-sec { padding: 12px 10px 5px; margin: 0; }
.nav-list { list-style: none; margin: 0; padding: 0; }
.nav-list li { margin: 0; }
.nav-ico { color: currentColor; opacity: .85; }
.nav-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sidebar .user-card .avatar { background: var(--primary); }
.sidebar .user-card .u-role { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; margin-top: 3px; }
.branch-chip .icon { color: var(--text-3); }

.topbar-title {
  min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-trigger {
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--surface-2); border: 1px solid var(--border);
  color: var(--text-3); border-radius: 9px; padding: 6px 10px; font-size: 12px;
}
.search-trigger:hover { color: var(--text); border-color: var(--primary); }
.search-trigger kbd {
  font-family: inherit; font-size: 10px; border: 1px solid var(--border);
  background: var(--surface); border-radius: 5px; padding: 1px 5px;
}
.rt-dot {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; padding: 4px 8px; border-radius: 20px;
  background: var(--surface-2); border: 1px solid var(--border);
}
.rt-dot.on { color: var(--success); }
.rt-dot.off { color: var(--danger); animation: blink 1.3s infinite; }
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }

.crumb {
  display: flex; align-items: center; gap: 6px;
  font-size: 11px; color: var(--text-3); margin-bottom: 12px;
}
.crumb a { color: var(--text-3); }
.crumb a:hover { color: var(--primary); }
.crumb-cur { color: var(--text-2); font-weight: 600; }

/* Banner konteks memakai .alert global; kelas ini hanya menyusun isi. */
.ho-ctx, .scope-banner, .branch-err {
  display: flex; flex-wrap: wrap; align-items: center; gap: 10px;
  justify-content: space-between;
}
.mfa-admin-banner { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.mfa-admin-banner a { font-weight: 600; }
.banner-copy { display: inline-flex; align-items: center; gap: 8px; min-width: 0; }
.branch-err .icon { flex: none; }
.scope-banner.scope-branch { border-left: 4px solid var(--info); }

.search-list { max-height: min(55vh, 420px); overflow-y: auto; padding: 6px 0; }
.search-item {
  display: flex; align-items: center; gap: 10px; width: 100%;
  border: none; background: transparent; color: var(--text-2);
  padding: 9px 10px; border-radius: 8px; font-size: 13px;
}
.search-item:hover, .search-item.active { background: var(--surface-2); color: var(--text); }
.search-item b { display: block; font-size: 12.5px; }
.search-item small { display: block; font-size: 10px; color: var(--text-3); }
.search-ico { color: var(--text-3); }
.search-foot { padding: 8px 0 0; border-top: 1px solid var(--border); margin-top: 6px; font-size: 10px; color: var(--text-3); }

/* v2.114.0 — switcher & banner konteks Admin Pusat */
.ho-branch-switch {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 4px; border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface-2); font-size: 11px;
}
.ho-branch-switch .select { border: none; background: transparent; font-size: 11px; padding: 3px 2px; max-width: 150px; }
@media (max-width: 900px) {
  .ho-branch-switch { display: none; }
  .topbar-date { display: none; }
  .search-label, .search-trigger kbd { display: none; }
}
@media (max-width: 640px) {
  .topbar { gap: 10px; }
  .rt-text { display: none; }
  .rt-dot { padding: 6px; }
  .topbar .btn-icon { width: 32px; height: 32px; }
}
</style>