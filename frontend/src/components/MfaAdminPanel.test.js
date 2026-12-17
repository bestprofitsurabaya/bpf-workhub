import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import MfaAdminPanel from './MfaAdminPanel.vue'

const { apiMock, authMock, stepupMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  authMock: { role: 'admin', isHoAdmin: true, user: { user_name: 'admin' } },
  stepupMock: { require: vi.fn((fn) => fn()) },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('../stores/auth', () => ({ useAuthStore: () => authMock }))
vi.mock('../stores/stepup', () => ({ useStepupStore: () => stepupMock }))

const USERS = [
  { username: 'u_aktif', full_name: 'Aktif User', role: 'ga', branch_code: 'SBY',
    mfa_enabled: true, mfa_enrolled_at: '2026-11-01 08:00:00', mfa_override: 'inherit' },
  { username: 'u_belum', full_name: 'Belum User', role: 'ga', branch_code: 'SBY',
    mfa_enabled: false, mfa_enrolled_at: null, mfa_override: 'inherit' },
  { username: 'u_wajib', full_name: 'Wajib User', role: 'finance', branch_code: 'SBY',
    mfa_enabled: true, mfa_enrolled_at: '2026-11-02 08:00:00', mfa_override: 'required' },
  { username: 'u_nonaktif', full_name: 'Nonaktif User', role: 'ga', branch_code: 'SBY',
    mfa_enabled: true, mfa_enrolled_at: '2026-11-03 08:00:00', mfa_override: 'disabled' },
  { username: 'u_nonaktif_belum', full_name: 'Nonaktif Belum', role: 'ga', branch_code: 'MLG',
    mfa_enabled: false, mfa_enrolled_at: null, mfa_override: 'disabled' },
]

const SETTINGS = {
  status: 'success',
  policy: 'required_roles',
  policy_label: 'Wajib untuk role terpilih',
  required_roles: ['admin'],
  grace_days: 7,
  grace_days_left: 6.5,
  roles: [{ role: 'admin', total: 2, enrolled: 1, required: true }],
  known_roles: ['admin', 'ga', 'finance'],
  users: USERS,
  stats: { total: 5, enrolled: 3 },
  last_change: { at: '2026-12-01 10:00:00', by: 'admin' },
}

const REVEAL_SECRET = 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'
let revealResponse = null

function mountPanel() {
  apiMock.mockImplementation((path, opts) => {
    if (path === '/api/security/mfa/settings' && opts?.method === 'PUT') {
      return Promise.resolve({ status: 'success', msg: 'Kebijakan MFA disimpan.' })
    }
    if (path.endsWith('/reveal')) {
      return Promise.resolve(revealResponse || {
        status: 'success',
        qr: 'data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=',
        secret: REVEAL_SECRET,
        otpauth_uri: `otpauth://totp/WorkHub:u_aktif?secret=${REVEAL_SECRET}`,
        account: 'u_aktif',
        issuer: 'WorkHub',
      })
    }
    if (path === '/api/security/mfa/settings') return Promise.resolve(SETTINGS)
    if (path.endsWith('/disable')) return Promise.resolve({ status: 'success', msg: 'MFA dinonaktifkan.' })
    if (path.endsWith('/enable')) return Promise.resolve({ status: 'success', msg: 'MFA diaktifkan.' })
    if (path.endsWith('/reset')) return Promise.resolve({ status: 'success', msg: 'MFA direset.' })
    return Promise.resolve({ status: 'success' })
  })
  return mount(MfaAdminPanel)
}

function rowFor(w, username) {
  return w.findAll('tbody tr').find((tr) => tr.text().includes(username))
}

function storageDump() {
  const out = []
  for (let i = 0; i < localStorage.length; i++) out.push(localStorage.getItem(localStorage.key(i)))
  for (let i = 0; i < sessionStorage.length; i++) out.push(sessionStorage.getItem(sessionStorage.key(i)))
  return out.join('\n')
}

describe('MfaAdminPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authMock.isHoAdmin = true
    authMock.role = 'admin'
    authMock.user = { user_name: 'admin' }
    revealResponse = null
    localStorage.clear()
    sessionStorage.clear()
  })

  it('HO merender form kebijakan global, perubahan terakhir, dan kelima status', async () => {
    const w = mountPanel()
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/settings')
    expect(w.find('#mfa-policy').exists()).toBe(true)
    expect(w.findAll('button').some((b) => b.text().includes('Simpan kebijakan MFA'))).toBe(true)
    const meta = w.find('.mfa-last-change')
    expect(meta.text()).toContain('Perubahan terakhir')
    expect(meta.text()).toContain('admin')
    expect(meta.text()).toContain('2026-12-01 10:00:00')
    expect(w.find('#mfa-grace').exists()).toBe(true)
    const labels = w.findAll('.status-badge').map((b) => b.text())
    for (const label of ['Aktif', 'Belum aktif', 'Wajib (Admin)',
      'Dinonaktifkan Admin', 'Dinonaktifkan Admin — belum terdaftar']) {
      expect(labels, label).toContain(label)
    }
    expect(w.text()).toContain('u_aktif')
    expect(w.text()).toContain('MLG')
    w.unmount()
  })

  it('Admin Cabang tidak melihat kontrol kebijakan global maupun Reset', async () => {
    authMock.isHoAdmin = false
    authMock.role = 'admin'
    const w = mountPanel()
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/settings')
    expect(w.find('#mfa-policy').exists()).toBe(false)
    expect(w.find('#mfa-grace').exists()).toBe(false)
    expect(w.findAll('button').some((b) => b.text().includes('Simpan kebijakan MFA'))).toBe(false)
    expect(w.find('.mfa-last-change').exists()).toBe(false)
    expect(w.text()).toContain('Kebijakan global dikelola Admin Pusat.')
    expect(w.text()).toContain('u_aktif')
    expect(w.text()).toContain('u_nonaktif_belum')
    expect(w.findAll('button').some((b) => b.text() === 'Reset')).toBe(false)
    expect(w.text()).not.toContain('HO-only')
    w.unmount()
  })

  it('pencarian memfilter baris user', async () => {
    const w = mountPanel()
    await flushPromises()
    expect(w.text()).toContain('Aktif User')
    await w.find('#mfa-search').setValue('wajib')
    await flushPromises()
    expect(w.text()).toContain('Wajib User')
    expect(w.text()).not.toContain('Aktif User')
    expect(w.text()).not.toContain('Nonaktif Belum')
    w.unmount()
  })

  it('Nonaktifkan MFA meminta konfirmasi lalu POST disable dan memuat ulang settings', async () => {
    const w = mountPanel()
    await flushPromises()
    apiMock.mockClear()
    const btn = rowFor(w, 'u_aktif').findAll('button').find((b) => b.text() === 'Nonaktifkan MFA')
    expect(btn).toBeTruthy()
    await btn.trigger('click')
    await flushPromises()
    const dialog = w.find('[role="dialog"]')
    expect(dialog.exists()).toBe(true)
    expect(dialog.text()).toContain('Rahasia TOTP')
    expect(dialog.text()).toContain('tetap tersimpan')
    expect(dialog.text()).toContain('Audit Log')
    expect(apiMock).not.toHaveBeenCalledWith('/api/security/mfa/users/u_aktif/disable', expect.anything())
    await dialog.findAll('button').find((b) => b.text() === 'Ya, lanjutkan').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/users/u_aktif/disable', { method: 'POST' })
    expect(apiMock.mock.calls.filter((c) => c[0] === '/api/security/mfa/settings').length)
      .toBeGreaterThanOrEqual(1)
    w.unmount()
  })

  it('Aktifkan MFA menggantikan Nonaktifkan MFA untuk user override disabled', async () => {
    const w = mountPanel()
    await flushPromises()
    const row = rowFor(w, 'u_nonaktif')
    expect(row.findAll('button').some((b) => b.text() === 'Aktifkan MFA')).toBe(true)
    expect(row.findAll('button').some((b) => b.text() === 'Nonaktifkan MFA')).toBe(false)
    await row.findAll('button').find((b) => b.text() === 'Aktifkan MFA').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/users/u_nonaktif/enable', { method: 'POST' })
    w.unmount()
  })

  it('Lihat QR hanya untuk user terdaftar dan modal dibersihkan saat ditutup', async () => {
    const w = mountPanel()
    await flushPromises()
    expect(rowFor(w, 'u_aktif').findAll('button').some((b) => b.text() === 'Lihat QR')).toBe(true)
    expect(rowFor(w, 'u_belum').findAll('button').some((b) => b.text() === 'Lihat QR')).toBe(false)

    await rowFor(w, 'u_aktif').findAll('button').find((b) => b.text() === 'Lihat QR').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/users/u_aktif/reveal', { method: 'POST' })
    const dialog = w.find('[role="dialog"]')
    expect(dialog.exists()).toBe(true)
    expect(dialog.text()).toContain('QR MFA — u_aktif')
    expect(dialog.text()).toContain('perangkat authenticator kedua')
    const img = dialog.find('img[alt="QR MFA"]')
    expect(img.exists()).toBe(true)
    expect(img.attributes('src')).toMatch(/^data:image\/svg\+xml;base64,/)
    expect(dialog.text()).toContain(REVEAL_SECRET)
    expect(storageDump()).not.toContain(REVEAL_SECRET)

    await dialog.findAll('button').find((b) => b.text() === 'Tutup').trigger('click')
    await flushPromises()
    expect(w.find('[role="dialog"]').exists()).toBe(false)
    expect(w.text()).not.toContain(REVEAL_SECRET)
    w.unmount()
  })

  it('Lihat QR menampilkan fallback kunci manual bila QR tidak tersedia', async () => {
    revealResponse = {
      status: 'success', qr: '', secret: REVEAL_SECRET,
      otpauth_uri: 'otpauth://totp/x', account: 'u_aktif', issuer: 'WorkHub',
    }
    const w = mountPanel()
    await flushPromises()
    await rowFor(w, 'u_aktif').findAll('button').find((b) => b.text() === 'Lihat QR').trigger('click')
    await flushPromises()
    const dialog = w.find('[role="dialog"]')
    expect(dialog.text()).toContain('QR tidak tersedia — gunakan kunci manual.')
    expect(dialog.text()).toContain(REVEAL_SECRET)
    expect(dialog.find('img[alt="QR MFA"]').exists()).toBe(false)
    w.unmount()
  })

  it('Reset hanya untuk HO dan memanggil POST reset setelah konfirmasi', async () => {
    const w = mountPanel()
    await flushPromises()
    const resetBtn = rowFor(w, 'u_aktif').findAll('button').find((b) => b.text() === 'Reset')
    expect(resetBtn).toBeTruthy()
    await resetBtn.trigger('click')
    await flushPromises()
    const dialog = w.find('[role="dialog"]')
    expect(dialog.text()).toContain('Reset MFA untuk u_aktif?')
    expect(dialog.text()).toContain('Rahasia TOTP & kode pemulihan dihapus')
    await dialog.findAll('button').find((b) => b.text() === 'Ya, reset').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/security/mfa/users/u_aktif/reset', { method: 'POST' })
    w.unmount()
  })

  it('Admin Cabang tidak pernah memanggil reset maupun enable/disable', async () => {
    authMock.isHoAdmin = false
    const w = mountPanel()
    await flushPromises()
    expect(w.findAll('button').some((b) => b.text() === 'Reset')).toBe(false)
    expect(w.findAll('button').some((b) => b.text() === 'Nonaktifkan MFA')).toBe(true)
    expect(apiMock.mock.calls.some((c) => String(c[0]).endsWith('/reset'))).toBe(false)
    w.unmount()
  })

  it('tombol Nonaktifkan MFA akun sendiri dinonaktifkan', async () => {
    authMock.user = { user_name: 'u_aktif' }
    const w = mountPanel()
    await flushPromises()
    const btn = rowFor(w, 'u_aktif').findAll('button').find((b) => b.text() === 'Nonaktifkan MFA')
    expect(btn.exists()).toBe(true)
    expect(btn.attributes('disabled')).toBeDefined()
    expect(btn.attributes('title')).toContain('Akun sendiri')
    const other = rowFor(w, 'u_belum').findAll('button').find((b) => b.text() === 'Nonaktifkan MFA')
    expect(other.attributes('disabled')).toBeUndefined()
    w.unmount()
  })

  it('semua tombol aksi berlabel teks atau aria-label', async () => {
    const w = mountPanel()
    await flushPromises()
    const buttons = w.findAll('button')
    expect(buttons.length).toBeGreaterThan(0)
    for (const b of buttons) {
      expect(
        b.text().trim().length > 0 || (b.attributes('aria-label') || '').trim().length > 0,
        b.html()
      ).toBe(true)
    }
    w.unmount()
  })
})
