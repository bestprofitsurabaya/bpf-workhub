import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import AppLayout from './AppLayout.vue'
import { useAuthStore } from '../stores/auth'
import { BRANCH_CTX_KEY, _resetBranchContext } from '../stores/branchContext'

const { apiMock, rtMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  rtMock: {
    connected: false, items: [], toasts: [], unread: 0, receptionistSeq: 0,
    connect: vi.fn(), disconnect: vi.fn(), markAllRead: vi.fn(), dismissToast: vi.fn(),
  },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('../stores/realtime', () => ({ useRealtimeStore: () => rtMock }))

function makeRouter() {
  const Blank = { template: '<div />' }
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/dashboard', component: Blank },
      { path: '/ga', component: Blank },
      { path: '/settings', component: Blank },
      { path: '/cash', component: Blank },
      { path: '/receptionist', component: Blank },
      { path: '/recruitment', component: Blank },
      { path: '/first-work', component: Blank },
      { path: '/profile', component: Blank },
    ],
  })
}

async function mountLayout({ role = 'admin', userName = 'admin', isHo = true, path = '/settings', branchName = '', userExtra = {} } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.user = { role, user_name: userName, full_name: 'Uji', is_ho_admin: isHo, branch_name: branchName, ...userExtra }
  apiMock.mockImplementation((p) => {
    if (p === '/api/nav/badges') return Promise.resolve({ badges: { ga_pending: 3, first_work_pending: 4 } })
    return Promise.resolve({})
  })
  const router = makeRouter()
  await router.push(path)
  await router.isReady()
  const w = mount(AppLayout, { attachTo: document.body, global: { plugins: [pinia, router] } })
  await flushPromises()
  return { w, router }
}

describe('AppLayout — P1 navigasi', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.removeItem(BRANCH_CTX_KEY)
    _resetBranchContext()
    localStorage.setItem('bpf_onboarded:admin', '1')
    localStorage.setItem('bpf_onboarded:admin_sby', '1')
  })

  it('menu admin cabang dikelompokkan & aksi lintas cabang tetap tersembunyi', async () => {
    const { w } = await mountLayout({ userName: 'admin_sby', isHo: false })
    const nav = w.find('.side-nav').text()
    expect(nav).toContain('Ringkasan')
    expect(nav).toContain('Operasional')
    // admin tidak terlibat ACC apa pun → grup Persetujuan kosong & tidak tampil
    expect(nav).not.toContain('ACC Atasan')
    expect(nav).toContain('Rekrutmen')
    expect(nav).not.toContain('Absensi FirstWork')
    expect(nav).not.toContain('Registrasi CV Online')
    expect(nav).toContain('Perkakas IT')
    expect(nav).not.toContain('Rekrutan Saya')
    expect(nav).not.toContain('Access Review')
    expect(nav).not.toContain('Audit Log')
    // v2.113.1: laporan tidak lagi jadi menu terpisah untuk admin (termasuk
    // Admin Pusat) — semuanya ada di /cash tab Laporan.
    expect(nav).not.toContain('Laporan & Analisis')
    for (const gone of ['Rekap Klaim BBM', 'Realisasi Pengeluaran', 'Analisis BBM & Armada']) {
      expect(nav).not.toContain(gone)
    }
    w.unmount()
  })

  it('menu GA tidak memuat laporan ganda — semuanya di /cash tab Laporan', async () => {
    const { w } = await mountLayout({ role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash' })
    const nav = w.find('.side-nav').text()
    expect(nav).toContain('BBM, Kasbon & SPBU')
    expect(nav).not.toContain('Laporan & Analisis')
    for (const gone of ['Rekap Klaim BBM', 'Realisasi Pengeluaran', 'Analisis BBM & Armada']) {
      expect(nav).not.toContain(gone)
    }
    w.unmount()
  })

  it('menu traineer hanya berisi satu Rekrutmen (semua tab di dalamnya)', async () => {
    const { w } = await mountLayout({ role: 'traineer', userName: 'traineer_mlg', isHo: false, path: '/first-work' })
    const nav = w.find('.side-nav').text()
    expect(nav).toContain('Rekrutmen')
    expect(nav).not.toContain('Absensi FirstWork')
    expect(nav).not.toContain('Registrasi CV Online')
    expect(w.findAll('.side-nav a').filter((a) => a.text().includes('Rekrutmen')).length).toBe(1)
    for (const hidden of ['Rekrutan Saya', 'Pelamar Kerja', 'User & Driver', 'Sync Sheet', 'In-Out Karyawan']) {
      expect(nav).not.toContain(hidden)
    }
    w.unmount()
  })

  it('menu finance menampilkan workspace BBM dan modul kerja finance yang relevan', async () => {
    const { w } = await mountLayout({ role: 'finance', userName: 'finance_sby', isHo: false, path: '/cash' })
    const nav = w.find('.side-nav').text()
    expect(nav).toContain('Dashboard Finance')
    expect(nav).toContain('BBM, Kasbon & SPBU')
    expect(nav).toContain('Air Minum')
    // v2.105.0: laporan dipangkas dari sidebar finance — semuanya sudah ada di
    // dalam /cash tab Laporan (tanpa duplikasi menu).
    for (const hidden of ['Dashboard GA', 'Log Perjalanan', 'ACC Atasan',
                          'Rekap Klaim BBM', 'Realisasi Pengeluaran', 'Analisis BBM & Armada']) {
      expect(nav).not.toContain(hidden)
    }
    w.unmount()
  })

  it('badge antrean tampil di menu yang relevan', async () => {
    const { w } = await mountLayout({ role: 'admin', userName: 'admin', isHo: true })
    const ga = w.findAll('.side-nav a').find((a) => a.text().includes('Dashboard GA'))
    expect(ga.text()).toContain('3')
    // Badge FirstWork/CV kini tampil di tab hub, bukan lagi di sidebar.
    w.unmount()
  })

  it('breadcrumb mengikuti grup & halaman aktif', async () => {
    const { w } = await mountLayout({ path: '/settings' })
    expect(w.find('.crumb').text()).toContain('Beranda')
    expect(w.find('.crumb').text()).toContain('SDM & Armada')
    expect(w.find('.crumb').text()).toContain('Pengaturan')
    w.unmount()
  })

  it('tombol ? membuka bantuan halaman & glosarium', async () => {
    const { w } = await mountLayout({ path: '/settings' })
    await w.find('button[title="Bantuan & glosarium (?)"]').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Bantuan & Glosarium')
    expect(w.text()).toContain('Pengaturan')
    await w.findAll('button').find((b) => b.text().includes('Glosarium')).trigger('click')
    expect(w.text()).toContain('Step-up PIN')
    w.unmount()
  })

  it('Ctrl+K membuka pencarian, Enter membuka menu terpilih', async () => {
    const { w, router } = await mountLayout({ path: '/settings' })
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true }))
    await flushPromises()
    const input = w.find('#menu-search')
    expect(input.exists()).toBe(true)
    await input.setValue('kasbon')
    expect(w.findAll('.search-item').length).toBe(1)
    expect(w.find('.search-item').text()).toContain('BBM, Kasbon & SPBU')
    await input.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/cash')
    expect(w.find('#menu-search').exists()).toBe(false)
    w.unmount()
  })

  // v2.114.0 — Admin Pusat: switcher cabang di topbar + banner konteks.
  it('switcher cabang hanya muncul untuk Admin Pusat', async () => {
    const ho = await mountLayout({ userName: 'admin_master', isHo: true })
    expect(ho.w.find('.ho-branch-switch').exists()).toBe(true)
    ho.w.unmount()

    const cabang = await mountLayout({ userName: 'admin_sby', isHo: false })
    expect(cabang.w.find('.ho-branch-switch').exists()).toBe(false)
    cabang.w.unmount()
  })

  it('banner konteks Pusat tampil & "Kembali ke Pusat" membersihkannya', async () => {
    localStorage.setItem(BRANCH_CTX_KEY, JSON.stringify({ code: 'SBY', name: 'Surabaya' }))
    _resetBranchContext()
    const { w, router } = await mountLayout({ userName: 'admin_master', isHo: true })
    const banner = w.find('.ho-ctx')
    expect(banner.exists()).toBe(true)
    expect(banner.text()).toContain('Admin Pusat')
    expect(banner.text()).toContain('Surabaya')
    // Hanya satu banner: banner konteks cabang menang atas banner lingkup HO.
    expect(w.find('.scope-banner').exists()).toBe(false)

    await banner.find('button').trigger('click')
    await flushPromises()
    expect(w.find('.ho-ctx').exists()).toBe(false)
    expect(localStorage.getItem(BRANCH_CTX_KEY)).toBeNull()
    expect(router.currentRoute.value.path).toBe('/dashboard')
    w.unmount()
  })

  it('Admin Pusat tanpa konteks cabang melihat banner "akses semua cabang"', async () => {
    const { w } = await mountLayout({ userName: 'admin_master', isHo: true })
    const banner = w.find('.scope-banner')
    expect(banner.exists()).toBe(true)
    expect(banner.text()).toContain('akses semua cabang')
    expect(w.find('.ho-ctx').exists()).toBe(false)
    w.unmount()
  })

  it('admin cabang melihat banner lingkup cabang, bukan banner Pusat', async () => {
    const { w } = await mountLayout({ userName: 'admin_sby', isHo: false, branchName: 'Surabaya' })
    const banner = w.find('.scope-banner')
    expect(banner.exists()).toBe(true)
    expect(banner.text()).toContain('Admin Cabang')
    expect(banner.text()).toContain('Surabaya')
    expect(banner.text()).toContain('hanya data cabang ini')
    expect(w.find('.ho-ctx').exists()).toBe(false)
    w.unmount()
  })

  it('role non-admin tidak melihat banner lingkup', async () => {
    const { w } = await mountLayout({ role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash' })
    expect(w.find('.scope-banner').exists()).toBe(false)
    expect(w.find('.ho-ctx').exists()).toBe(false)
    w.unmount()
  })

  it('label menu memakai istilah tugas, bukan istilah internal', async () => {
    const { w } = await mountLayout({ userName: 'admin_master', isHo: true })
    const nav = w.find('.side-nav').text()
    expect(nav).toContain('Pengaturan')
    expect(nav).toContain('Sistem & Tata Kelola')
    expect(nav).toContain('Review Akses')
    expect(nav).toContain('Matriks Akses')
    expect(nav).not.toContain('Kendaraan & Pengaturan')
    expect(nav).not.toContain('Access Review')
    w.unmount()
  })

  // Fase 0 — matriks visibilitas menu sebagai jaring pengaman regresi.
  it('banner MFA admin-disabled tampil dua varian tanpa tombol tutup', async () => {
    const enrolled = await mountLayout({
      role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash',
      userExtra: { mfa_disabled_by_admin: true, mfa_enrolled: true, mfa_override: 'disabled' },
    })
    const b1 = enrolled.w.find('.mfa-admin-banner')
    expect(b1.exists()).toBe(true)
    expect(b1.text()).toContain('MFA dinonaktifkan oleh Admin.')
    const l1 = b1.find('a')
    expect(l1.exists()).toBe(true)
    expect(l1.attributes('href')).toBe('/profile')
    expect(l1.text()).toContain('Aktifkan kembali di Profil Saya')
    expect(b1.findAll('button')).toHaveLength(0)
    enrolled.w.unmount()

    const fresh = await mountLayout({
      role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash',
      userExtra: { mfa_disabled_by_admin: true, mfa_enrolled: false, mfa_override: 'disabled' },
    })
    const b2 = fresh.w.find('.mfa-admin-banner')
    expect(b2.exists()).toBe(true)
    expect(b2.text()).toContain('Kewajiban MFA dinonaktifkan oleh Admin.')
    expect(b2.find('a').attributes('href')).toBe('/profile')
    expect(b2.find('a').text()).toContain('Daftarkan MFA di Profil Saya')
    expect(b2.findAll('button')).toHaveLength(0)
    fresh.w.unmount()

    const normal = await mountLayout({
      role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash',
      userExtra: { mfa_disabled_by_admin: false, mfa_enrolled: true, mfa_override: 'inherit' },
    })
    expect(normal.w.find('.mfa-admin-banner').exists()).toBe(false)
    normal.w.unmount()
  })

  it('menu MFA terlihat untuk Admin Pusat & Admin Cabang, bukan non-admin', async () => {
    const ho = await mountLayout({ userName: 'admin', isHo: true })
    expect(ho.w.findAll('.side-nav a').some((a) => a.text() === 'MFA'
      && a.attributes('href') === '/security/mfa')).toBe(true)
    ho.w.unmount()

    const cabang = await mountLayout({ userName: 'admin_sby', isHo: false })
    expect(cabang.w.findAll('.side-nav a').some((a) => a.text() === 'MFA'
      && a.attributes('href') === '/security/mfa')).toBe(true)
    cabang.w.unmount()

    const ga = await mountLayout({ role: 'ga', userName: 'ga_sby', isHo: false, path: '/cash' })
    expect(ga.w.findAll('.side-nav a').some((a) => a.text() === 'MFA')).toBe(false)
    ga.w.unmount()
  })

  it('matriks visibilitas: Admin Pusat, admin cabang, dan IT', async () => {
    const ho = await mountLayout({ userName: 'admin', isHo: true })
    const hoNav = ho.w.find('.side-nav').text()
    for (const label of ['Dashboard', 'User & Driver', 'Pengaturan',
                         'Sistem & Tata Kelola', 'Review Akses', 'Audit Log', 'Matriks Akses']) {
      expect(hoNav).toContain(label)
    }
    ho.w.unmount()

    const cabang = await mountLayout({ userName: 'admin_sby', isHo: false, branchName: 'Surabaya' })
    const cabangNav = cabang.w.find('.side-nav').text()
    for (const label of ['Dashboard', 'User & Driver', 'Pengaturan']) {
      expect(cabangNav).toContain(label)
    }
    for (const hidden of ['Review Akses', 'Audit Log', 'Sistem & Tata Kelola', 'Matriks Akses']) {
      expect(cabangNav).not.toContain(hidden)
    }
    cabang.w.unmount()

    const itUser = await mountLayout({ role: 'it_sby', userName: 'it_sby', isHo: false, path: '/it/inventory' })
    const itNav = itUser.w.find('.side-nav').text()
    expect(itNav).toContain('CCTV Surabaya')
    expect(itNav).toContain('Sistem & Tata Kelola')
    expect(itNav).not.toContain('User & Driver')
    expect(itNav).not.toContain('Review Akses')
    expect(itNav).not.toContain('Matriks Akses')
    itUser.w.unmount()
  })

  // Batch 1 — shell: ikon garis, heading sentence case, dan struktur navigasi.
  it('sidebar memakai ikon garis, heading h2, dan status lencana', async () => {
    const { w } = await mountLayout({ userName: 'admin', isHo: true })
    const links = w.findAll('.side-nav a')
    expect(links.length).toBeGreaterThan(20)
    for (const a of links) expect(a.find('svg.icon').exists()).toBe(true)
    expect(w.findAll('.side-nav .nav-sec').every((h) => h.element.tagName === 'H2')).toBe(true)
    expect(w.find('nav[aria-label="Menu utama"]').exists()).toBe(true)
    expect(w.findAll('.side-nav section[aria-labelledby]').length).toBeGreaterThan(0)
    const badge = w.findAll('.side-nav .status-badge').map((b) => b.text())
    expect(badge.join(' ')).toContain('3')
    w.unmount()
  })

  it('tidak memakai emoji sebagai ikon di kerangka', async () => {
    const { w } = await mountLayout({ userName: 'admin', isHo: true })
    const emoji = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u
    expect(w.find('.side-nav').text()).not.toMatch(emoji)
    expect(w.find('.sidebar .user-card').text()).not.toMatch(emoji)
    expect(w.find('.topbar').text()).not.toMatch(emoji)
    w.unmount()
  })

  it('pencarian menu adalah dialog dengan listbox dan keadaan kosong', async () => {
    const { w } = await mountLayout({ path: '/settings' })
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true }))
    await flushPromises()
    const dialog = w.find('[role="dialog"]')
    expect(dialog.attributes('aria-label')).toBe('Cari menu')
    const input = w.find('#menu-search')
    expect(input.attributes('role')).toBe('combobox')
    expect(input.attributes('aria-controls')).toBe('menu-results')
    const list = w.find('#menu-results[role="listbox"]')
    expect(list.exists()).toBe(true)
    const options = w.findAll('[role="option"]')
    expect(options.length).toBeGreaterThan(0)
    expect(options[0].attributes('aria-selected')).toBe('true')
    await input.setValue('zzz-tidak-ada')
    expect(w.text()).toContain('Menu tidak ditemukan')
    expect(w.find('.modal-box .icon[data-icon="search"]').exists()).toBe(true)
    w.unmount()
  })

  it('drawer ponsel: inert saat tertutup, fokus pindah, Escape menutup', async () => {
    const mql = { matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() }
    vi.spyOn(window, 'matchMedia').mockReturnValue(mql)
    const { w } = await mountLayout({ path: '/settings' })
    const sidebar = w.find('#app-sidebar')
    const burger = w.find('.burger')
    expect(sidebar.attributes('aria-hidden')).toBe('true')
    expect(burger.attributes('aria-expanded')).toBe('false')
    expect(burger.attributes('aria-controls')).toBe('app-sidebar')

    await burger.trigger('click')
    await flushPromises()
    expect(sidebar.attributes('aria-hidden')).toBeUndefined()
    expect(burger.attributes('aria-expanded')).toBe('true')
    expect(document.activeElement).toBe(w.find('.side-nav a').element)

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(sidebar.classes()).not.toContain('open')
    expect(document.activeElement).toBe(burger.element)
    w.unmount()
  })

  it('logout meminta konfirmasi sebelum keluar', async () => {
    const { w } = await mountLayout({ path: '/settings' })
    await w.find('button[aria-label="Keluar"]').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Keluar dari WorkHub?')
    expect(w.findAll('button').some((b) => b.text() === 'Keluar')).toBe(true)
    w.unmount()
  })

  afterEach(() => { vi.restoreAllMocks() })
})
