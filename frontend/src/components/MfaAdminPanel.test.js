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

function mountPanel() {
  apiMock.mockImplementation((path, opts) => {
    if (path === '/api/security/mfa/settings' && opts?.method === 'PUT') {
      return Promise.resolve({ status: 'success', msg: 'Kebijakan MFA disimpan.' })
    }
    if (path === '/api/security/mfa/settings') return Promise.resolve(SETTINGS)
    return Promise.resolve({ status: 'success' })
  })
  return mount(MfaAdminPanel)
}

describe('MfaAdminPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authMock.isHoAdmin = true
    authMock.role = 'admin'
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
})
