import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import SettingsView from './SettingsView.vue'

const { apiMock, authMock, routerMock, stepupMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  authMock: { role: 'admin', isHoAdmin: true },
  routerMock: { query: {}, replace: vi.fn() },
  stepupMock: { require: vi.fn((fn) => fn()) },
}))
vi.mock('../api', () => ({ api: apiMock }))
// v2.37.0: SettingsView membaca auth store (Admin Pusat vs admin cabang)
vi.mock('../stores/auth', () => ({ useAuthStore: () => authMock }))
// Fase 2 UX — tab aktif dari query dan pindah tab memakai router.replace.
vi.mock('vue-router', () => ({
  useRoute: () => ({ query: routerMock.query }),
  useRouter: () => routerMock,
}))
// v2.112.0 — seksi MFA memakai step-up store (PIN ulang sebelum simpan/reset).
vi.mock('../stores/stepup', () => ({ useStepupStore: () => stepupMock }))

const DRIVERS = [{ name: 'RIVAN', nopol: 'L 1', vehicle_type: 'AVANZA', bbm_type: 'PERTALITE', is_active: true }]
const VEHICLES = [{ id: 1, nopol: 'B 2628 SRP', vehicle_type: 'AVANZA', brand: 'Toyota', fuel_capacity: 45, initial_odo_km: 81441, is_active: true }]
const BBMS = [{ id: 1, name: 'PERTALITE', price_per_liter: 10000, is_active: true }]

// Status fitur edit/hapus air minum (v2.37.0) — diubah per test.
let waterEditEnabled = false

const confirmYes = async (w) => {
  const b = w.findAll('button').find((x) => x.text() === 'Ya, lanjutkan')
  expect(b).toBeTruthy()
  await b.trigger('click')
  await flushPromises()
}

async function mountView({ tab = '', scope = 'operational', failPaths = [], responses = {} } = {}) {
  routerMock.query = tab ? { tab } : {}
  apiMock.mockImplementation((path) => {
    if (path in responses) return Promise.resolve(responses[path])
    if (failPaths.includes(path)) return Promise.reject(new Error('Server sedang sibuk'))
    if (path === '/api/drivers') return Promise.resolve(DRIVERS)
    if (path === '/api/vehicles') return Promise.resolve(VEHICLES)
    if (path === '/api/bbm_types') return Promise.resolve(BBMS)
    if (path === '/api/water/edit-enabled') return Promise.resolve({ enabled: waterEditEnabled })
    if (path === '/api/security/mfa/settings') {
      return Promise.resolve({
        status: 'success', policy: 'required_roles', policy_label: 'Wajib untuk role terpilih',
        required_roles: ['admin', 'finance'], grace_days: 7, grace_days_left: 6.5,
        roles: [{ role: 'admin', total: 2, enrolled: 1, required: true }],
        users: [{ username: 'admin', full_name: 'Admin Pusat', role: 'admin', branch_code: 'JKT',
          mfa_enabled: true, mfa_enrolled_at: '2026-11-17 09:00:00',
          mfa_override: 'inherit', mfa_override_at: null, mfa_override_by: null }],
        stats: { total: 2, enrolled: 1 },
        last_change: { at: '2026-12-01 10:00:00', by: 'admin' },
      })
    }
    return Promise.resolve({ status: 'success' })
  })
  const w = mount(SettingsView, { props: { scope } })
  await flushPromises()
  return w
}

describe('SettingsView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authMock.role = 'admin'
    authMock.isHoAdmin = true
    vi.stubGlobal('confirm', vi.fn(() => true))
  })
  afterEach(() => { vi.unstubAllGlobals() })

  it('menampilkan tabel driver, kendaraan, dan tipe BBM', async () => {
    const w = await mountView({ tab: 'lainnya' })
    expect(w.text()).toContain('RIVAN')
    expect(w.text()).toContain('Toyota')
    expect(w.text()).toContain('PERTALITE')
    expect(w.text()).toContain('Aktif')
  })

  it('tidak menampilkan label versi internal di panel operasional', async () => {
    for (const tab of ['master', 'air', 'voucher', 'sheetsync', 'receptionist-realtime',
                       'cabang', 'branding', 'lainnya']) {
      const w = await mountView({ tab })
      for (const versi of ['v2.41', 'v2.42', 'v2.112.0']) {
        expect(w.text()).not.toContain(versi)
      }
      w.unmount()
    }
  })

  it('v2.78.0: tabel driver read-only — tidak ada tombol tambah/nonaktifkan/hapus', async () => {
    const w = await mountView({ tab: 'lainnya' })
    // Satu sumber pengelolaan driver = Manajemen User
    expect(w.text()).toContain('Kelola di Manajemen User')
    expect(w.findAll('button').some((b) => b.text().includes('Tambah Driver'))).toBe(false)
    expect(w.findAll('button').some((b) => b.text().includes('Nonaktifkan'))).toBe(false)
    expect(w.findAll('button').some((b) => b.text() === '🗑')).toBe(false)
    // Menampilkan status keterhubungan akun
    expect(w.text()).toContain('Tanpa akun')
  })

  it('reset PIN massal driver (konfirmasi) meminta PIN acak aman (tanpa 123456)', async () => {
    const w = await mountView()
    await w.findAll('button').find((b) => b.text().includes('PIN Driver')).trigger('click')
    await flushPromises()
    await confirmYes(w)
    expect(apiMock).toHaveBeenCalledWith('/api/drivers/pin-reset', {
      method: 'POST',
      body: {},
    })
  })

  it('modal tambah kendaraan: tipe kendaraan tidak duplikat (AVANZA hanya sekali)', async () => {
    const w = await mountView()
    await w.findAll('button').find((b) => b.text().includes('Tambah Kendaraan')).trigger('click')
    await flushPromises()
    const vehSelect = w.findAll('select').find((s) => s.findAll('option').some((o) => o.text() === 'AVANZA'))
    const opts = vehSelect.findAll('option').map((o) => o.text())
    expect(opts.filter((t) => t === 'AVANZA').length).toBe(1)
  })

  it('Fase 2: /settings hanya memuat seksi operasional', async () => {
    const w = await mountView()
    const nav = w.find('.settings-nav')
    expect(nav.exists()).toBe(true)
    const labels = nav.findAll('.settings-nav-btn').map((b) => b.text())
    expect(labels.length).toBe(8)
    expect(labels.join(' ')).toContain('Data Master')
    expect(labels.join(' ')).not.toContain('MFA')
    expect(labels.join(' ')).not.toContain('Deploy')
    expect(labels.join(' ')).not.toContain('Data Demo')
    expect(w.text()).not.toContain('Verifikasi Dua Langkah (MFA)')
    expect(w.text()).not.toContain('Status Deploy')
    w.unmount()
  })

  it('Fase 2: /system HO memuat kebijakan, teknis, retensi, dan demo', async () => {
    const w = await mountView({ scope: 'system', tab: 'mfa' })
    const labels = w.findAll('.settings-nav-btn').map((b) => b.text()).join(' ')
    for (const label of ['MFA', 'Deploy', 'Versi', 'Retensi', 'Data Demo']) {
      expect(labels).toContain(label)
    }
    expect(w.text()).toContain('Verifikasi Dua Langkah (MFA)')
    expect(w.text()).not.toContain('Buat Akun Sekaligus')
    w.unmount()
  })

  it('Fase 4: panel MFA menampilkan perubahan kebijakan terakhir dan HO-only', async () => {
    const w = await mountView({ scope: 'system', tab: 'mfa' })
    const meta = w.find('.mfa-last-change')
    expect(meta.exists()).toBe(true)
    expect(meta.text()).toContain('Perubahan terakhir')
    expect(meta.text()).toContain('admin')
    expect(meta.text()).toContain('2026-12-01 10:00:00')
    expect(w.text()).toContain('HO-only')
    w.unmount()
  })

  it('Fase 2: tab ?tab= memilih panel, tab tidak valid kembali ke panel pertama', async () => {
    const w = await mountView({ tab: 'voucher' })
    expect(w.text()).toContain('Voucher Rekanan')
    expect(w.text()).not.toContain('Buat Akun Sekaligus')
    w.unmount()

    const fallback = await mountView({ tab: 'tidak-ada' })
    expect(fallback.text()).toContain('Data Master')
    fallback.unmount()
  })

  it('Fase 2: IT di /system hanya melihat Deploy & Versi (read-only)', async () => {
    authMock.role = 'it_sby'
    authMock.isHoAdmin = false
    const w = await mountView({ scope: 'system' })
    const labels = w.findAll('.settings-nav-btn').map((b) => b.text()).join(' ')
    expect(labels).toContain('Deploy')
    expect(labels).toContain('Versi')
    expect(labels).not.toContain('MFA')
    expect(labels).not.toContain('Data Demo')
    expect(labels).not.toContain('Retensi')
    expect(apiMock).not.toHaveBeenCalledWith('/api/security/mfa/settings')
    w.unmount()
    authMock.role = 'admin'
  })

  it('Fase 2: bookmark /settings?tab=mfa dialihkan ke /system', async () => {
    const w = await mountView({ tab: 'mfa' })
    expect(routerMock.replace).toHaveBeenCalledWith({ path: '/system', query: { tab: 'mfa' } })
    w.unmount()
  })

  it('Fase 2: perubahan scope memuat data sistem tanpa remount', async () => {
    const w = await mountView()
    apiMock.mockClear()
    await w.setProps({ scope: 'system' })
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/admin/deploy-status')
    w.unmount()
  })

  it('Fase 2: admin cabang tidak memanggil API global MFA/demo', async () => {
    authMock.isHoAdmin = false
    const w = await mountView({ scope: 'operational' })
    expect(apiMock).not.toHaveBeenCalledWith('/api/security/mfa/settings')
    expect(apiMock).not.toHaveBeenCalledWith('/api/demo/status')
    w.unmount()

    // /system tetap HO-only: admin cabang tidak melihat panel MFA di sana.
    apiMock.mockClear()
    const sys = await mountView({ scope: 'system', tab: 'mfa' })
    expect(sys.findAll('.settings-nav-btn').map((b) => b.text()).join(' ')).not.toContain('MFA')
    expect(sys.text()).not.toContain('Verifikasi Dua Langkah (MFA)')
    expect(apiMock).not.toHaveBeenCalledWith('/api/security/mfa/settings')
    sys.unmount()
  })

  it('Fase 3B: panel sistem memakai SectionCard, StatusBadge, dan FormField terhubung', async () => {
    const w = await mountView({ scope: 'system', tab: 'deploy' })
    expect(w.find('.section-card').exists()).toBe(true)
    expect(w.find('.status-badge').exists()).toBe(true)
    const id = w.find('.form-field input').attributes('id')
    expect(id).toBeTruthy()
    expect(w.find(`label[for="${id}"]`).exists()).toBe(true)
    w.unmount()
  })

  it('Fase 3B: form identitas seluruhnya punya label terprogram', async () => {
    const w = await mountView({ tab: 'branding' })
    const controls = w.findAll('.form-field input')
    expect(controls.length).toBeGreaterThanOrEqual(6)
    for (const c of controls) {
      const id = c.attributes('id')
      expect(id, c.html()).toBeTruthy()
      expect(w.find(`label[for="${id}"]`).exists(), `label untuk ${id}`).toBe(true)
    }
    w.unmount()
  })

  it('Fase 3B: tabel cabang dan nomor dokumen memakai DataTable standar', async () => {
    const w = await mountView({ tab: 'cabang' })
    expect(w.findAll('.data-table').length).toBeGreaterThanOrEqual(2)
    expect(w.findAll('.section-card').length).toBeGreaterThanOrEqual(1)
    w.unmount()
  })

  it('Fase 3B: form operasional air, voucher, dan sheet memakai label terprogram', async () => {
    for (const tab of ['air', 'voucher', 'sheetsync']) {
      const w = await mountView({ tab })
      const controls = w.findAll('.form-field input')
      expect(controls.length, tab).toBeGreaterThan(0)
      for (const c of controls) {
        const id = c.attributes('id')
        expect(id, `${tab}: ${c.html()}`).toBeTruthy()
        expect(w.find(`label[for="${id}"]`).exists(), `${tab}: label untuk ${id}`).toBe(true)
      }
      w.unmount()
    }
  })

  it('Fase 3B: panel MFA & retensi memakai DataTable dan label terprogram', async () => {
    for (const tab of ['mfa', 'kepatuhan']) {
      const w = await mountView({ scope: 'system', tab })
      expect(w.findAll('.data-table').length, tab).toBeGreaterThanOrEqual(1)
      expect(w.findAll('.section-card').length, tab).toBeGreaterThanOrEqual(1)
      for (const c of w.findAll('.form-field input')) {
        const id = c.attributes('id')
        expect(id, `${tab}: ${c.html()}`).toBeTruthy()
        expect(w.find(`label[for="${id}"]`).exists(), `${tab}: label untuk ${id}`).toBe(true)
      }
      w.unmount()
    }
  })

  it('Fase 3B: tab aktif ditandai aria-current untuk pembaca layar', async () => {
    const w = await mountView({ tab: 'voucher' })
    const active = w.findAll('.settings-nav-btn').filter((b) => b.attributes('aria-current') === 'page')
    expect(active).toHaveLength(1)
    expect(active[0].text()).toContain('Voucher')
    w.unmount()
  })

  it('v2.37.0: toggle edit/hapus air minum — status nonaktif lalu PUT saat diaktifkan', async () => {
    waterEditEnabled = false
    const w = await mountView({ tab: 'air' })
    const toggle = w.find('input[type=checkbox].slider-input, .water-toggle input[type=checkbox]')
      || w.findAll('input[type=checkbox]')[0]
    expect(toggle.exists()).toBe(true)
    expect(toggle.element.checked).toBe(false)
    await toggle.setValue(true)
    await flushPromises()
    await confirmYes(w)
    const put = apiMock.mock.calls.find((c) => c[0] === '/api/water/edit-enabled' && c[1]?.method === 'PUT')
    expect(put).toBeTruthy()
    expect(put[1].body).toEqual({ enabled: true })
  })

  it('Task 7: tab memakai role tablist/tab/tabpanel dan satu tab aktif', async () => {
    const w = await mountView({ tab: 'voucher' })
    expect(w.find('[role="tablist"]').exists()).toBe(true)
    const tabs = w.findAll('[role="tab"]')
    expect(tabs).toHaveLength(8)
    expect(w.findAll('[role="tab"][aria-selected="true"]')).toHaveLength(1)
    expect(w.findAll('[role="tab"][aria-selected="true"]')[0].text()).toContain('Voucher')
    const panel = w.find('[role="tabpanel"]')
    expect(panel.exists()).toBe(true)
    expect(panel.attributes('aria-labelledby')).toBe('tab-voucher')
    expect(panel.attributes('id')).toBe('panel-voucher')
    w.unmount()
  })

  it('Task 7: panah kanan memindahkan pilihan ke tab berikutnya', async () => {
    const w = await mountView({ tab: 'master' })
    const first = w.findAll('[role="tab"]')[0]
    expect(first.attributes('aria-selected')).toBe('true')
    await first.trigger('keydown', { key: 'ArrowRight' })
    await flushPromises()
    const tabs = w.findAll('[role="tab"]')
    expect(tabs[1].attributes('aria-selected')).toBe('true')
    expect(routerMock.replace).toHaveBeenCalledWith({ query: { tab: 'air' } })
    w.unmount()
  })

  it('Task 7: panel pengaturan tidak menampilkan emoji sebagai ikon', async () => {
    for (const tab of ['master', 'air', 'voucher', 'sheetsync', 'cabang', 'branding', 'lainnya']) {
      const w = await mountView({ tab })
      expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2705}\u{274C}\u{26A0}\u{FE0F}]/u)
      w.unmount()
    }
  })

  it('Task 7: switch memakai label Aktif/Nonaktif dan aria-checked', async () => {
    waterEditEnabled = true
    const w = await mountView({ tab: 'air' })
    const toggle = w.find('.water-toggle input[type="checkbox"]')
    expect(toggle.attributes('role')).toBe('switch')
    expect(toggle.attributes('aria-checked')).toBe('true')
    expect(w.find('.slider-label').text()).toBe('Aktif')
    w.unmount()
    waterEditEnabled = false
  })


  it('Task 8: tabel gagal menampilkan ErrorState dan Coba lagi memuat ulang', async () => {
    const w = await mountView({ tab: 'cabang', failPaths: ['/api/admin/doc-sequences'] })
    const failed = w.findAll('.data-table').find((t) => t.text().includes('Server sedang sibuk'))
    expect(failed).toBeTruthy()
    const retry = failed.findAll('button').find((b) => b.text().includes('Coba lagi'))
    expect(retry).toBeTruthy()
    apiMock.mockClear()
    await retry.trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/admin/doc-sequences')
    w.unmount()
  })

  it('Task 8: semua input punya label terhubung atau aria-label', async () => {
    for (const tab of ['air', 'receptionist-realtime', 'lainnya']) {
      const w = await mountView({ tab })
      for (const input of w.findAll('input')) {
        const id = input.attributes('id')
        const hasFor = id && w.find(`label[for="${id}"]`).exists()
        const wrapped = !!input.element.closest('label')
        const aria = !!input.attributes('aria-label')
        expect(hasFor || wrapped || aria, `${tab}: ${input.html()}`).toBe(true)
      }
      w.unmount()
    }
  })

  it('BW-03: webhook GET hanya masked; Lihat meminta step-up lalu memanggil reveal', async () => {
    const SECRET = 'rahasia-webhook-xyz-9876'
    const w = await mountView({
      tab: 'receptionist-realtime',
      responses: {
        '/api/receptionist/webhook-config': {
          status: 'success', secret: '', secret_masked: '••••9876',
          has_secret: true, url_hint: 'https://nas:5000/api/receptionist/webhook',
          header: 'X-BPF-Token',
        },
        '/api/receptionist/webhook-config/reveal': { status: 'success', secret: SECRET },
      },
    })
    const input = w.find('#webhook-secret')
    expect(input.attributes('type')).toBe('password')
    expect(input.attributes('placeholder')).toBe('••••9876')
    expect(input.element.value).toBe('')
    expect(w.html()).not.toContain(SECRET)
    expect(apiMock).not.toHaveBeenCalledWith('/api/receptionist/webhook-config/reveal', expect.anything())

    stepupMock.require.mockClear()
    await w.findAll('button').find((b) => b.text().includes('Lihat')).trigger('click')
    await flushPromises()
    expect(stepupMock.require).toHaveBeenCalled()
    expect(apiMock).toHaveBeenCalledWith('/api/receptionist/webhook-config/reveal', { method: 'POST' })
    expect(w.find('#webhook-secret').attributes('type')).toBe('text')
    expect(w.find('#webhook-secret').element.value).toBe(SECRET)
    w.unmount()
  })

  it('BW-03/BW-04: simpan URL sheet & uji URL melewati step-up', async () => {
    const w = await mountView({
      tab: 'sheetsync',
      responses: {
        '/api/receptionist/sheet-urls': {
          status: 'success', data: { applicants: 'https://example.com/a', inout: 'https://example.com/b' },
        },
      },
    })
    stepupMock.require.mockClear()
    await w.findAll('button').find((b) => b.text().includes('Simpan URL')).trigger('click')
    await flushPromises()
    expect(stepupMock.require).toHaveBeenCalled()
    expect(apiMock).toHaveBeenCalledWith('/api/receptionist/sheet-urls', {
      method: 'POST',
      body: { applicants: 'https://example.com/a', inout: 'https://example.com/b' },
    })
    w.unmount()
  })

  it('Task 8: form modal cabang dan kendaraan memakai FormField berlabel', async () => {
    const w = await mountView({ tab: 'cabang' })
    await w.findAll('button').find((b) => b.text().includes('Tambah Cabang')).trigger('click')
    await flushPromises()
    for (const input of w.findAll('[role="dialog"] input')) {
      const id = input.attributes('id')
      const hasFor = id && w.find(`label[for="${id}"]`).exists()
      const wrapped = !!input.element.closest('label')
      expect(hasFor || wrapped, input.html()).toBe(true)
    }
    await w.find('[role="dialog"] button[aria-label="Tutup"]').trigger('click')
    w.unmount()

    const w2 = await mountView()
    await w2.findAll('button').find((b) => b.text().includes('Tambah Kendaraan')).trigger('click')
    await flushPromises()
    for (const input of w2.findAll('[role="dialog"] input')) {
      const id = input.attributes('id')
      expect(id, input.html()).toBeTruthy()
      expect(w2.find(`label[for="${id}"]`).exists(), `label untuk ${id}`).toBe(true)
    }
    w2.unmount()
  })

})
