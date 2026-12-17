import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ProfileView from './ProfileView.vue'

const { apiMock, authMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  authMock: {
    role: 'finance',
    meta: { label: 'Finance', icon: '💰', color: '#059669' },
    user: { user_name: 'finance_smg', full_name: 'Finance Semarang', branch_name: 'Cabang Semarang' },
    bootstrap: vi.fn(() => Promise.resolve()),
  },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('../stores/auth', () => ({ useAuthStore: () => authMock }))
// v2.112.0 — kartu MFA memakai step-up store (PIN ulang untuk aksi sensitif).
vi.mock('../stores/stepup', () => ({ useStepupStore: () => ({ require: (fn) => fn() }) }))

const PROFILE = {
  username: 'finance_smg', full_name: 'Finance Semarang', role: 'finance',
  branch_code: 'SMG', branch_name: 'Cabang Semarang', last_login: '2026-11-11 08:00:00',
}

// Status MFA per test (v2.136.3 — alur ganti perangkat).
let mfaEnabled = false
let mfaOverride = 'inherit'
let mfaDisabledBy = null
let mfaDisabledAt = null
const setupStarted = []

function mountView() {
  apiMock.mockImplementation((path, opts) => {
    if (path === '/api/profile' && (!opts || opts.method === undefined || opts.method === 'GET')) {
      return Promise.resolve({ user: PROFILE })
    }
    if (path === '/api/profile') {
      return Promise.resolve({ status: 'success', msg: 'Tersimpan', user: { ...PROFILE, ...(opts.body.full_name ? { full_name: opts.body.full_name } : {}) } })
    }
    if (path === '/api/auth/mfa/status') {
      const disabled = mfaOverride === 'disabled'
      return Promise.resolve({
        status: 'success', enabled: mfaEnabled, enrolled_at: null, policy: 'required_roles',
        policy_label: 'Wajib untuk role terpilih', required_for_me: false,
        can_disable: !disabled, recovery_left: 0, grace_days_left: 0,
        override: mfaOverride, disabled_by_admin: disabled,
        disabled_by: disabled ? mfaDisabledBy : null,
        disabled_at: disabled ? mfaDisabledAt : null,
      })
    }
    if (path === '/api/auth/mfa/setup/start') {
      setupStarted.push(opts?.body || {})
      return Promise.resolve({ status: 'success', qr: 'data:image/svg+xml;base64,AAA', secret: 'NEWSECRET' })
    }
    if (path === '/api/auth/mfa/setup/confirm') {
      return Promise.resolve({ status: 'success', recovery_codes: ['AAAA1111', 'BBBB2222'] })
    }
    if (path === '/api/auth/mfa/reenable') {
      return Promise.resolve({ status: 'success', msg: 'Verifikasi dua langkah diaktifkan kembali.' })
    }
    return Promise.resolve({})
  })
  return mount(ProfileView)
}

describe('ProfileView (Profil Saya)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authMock.user.full_name = 'Finance Semarang'
    mfaEnabled = false
    mfaOverride = 'inherit'
    mfaDisabledBy = null
    mfaDisabledAt = null
    setupStarted.length = 0
  })

  it('memuat profil sendiri dan menampilkan data akun', async () => {
    const w = mountView()
    await flushPromises()
    const txt = w.text()
    expect(apiMock).toHaveBeenCalledWith('/api/profile')
    expect(txt).toContain('finance_smg')
    expect(txt).toContain('Cabang Semarang')
    expect(txt).toContain('Finance')
    expect(w.find('input[placeholder="Nama lengkap"]').element.value).toBe('Finance Semarang')
  })

  it('menyimpan nama tampilan & memperbarui sesi', async () => {
    const w = mountView()
    await flushPromises()
    await w.find('input[placeholder="Nama lengkap"]').setValue('Rina Wati')
    await w.find('form').trigger('submit')
    await flushPromises()
    const call = apiMock.mock.calls.find((c) => c[1]?.method === 'PATCH')
    expect(call[1].body).toEqual({ full_name: 'Rina Wati' })
    expect(authMock.user.full_name).toBe('Rina Wati')
    expect(w.text()).toContain('Tersimpan')
  })

  it('menolak PIN baru yang tidak sama dengan ulangannya (tanpa memanggil API)', async () => {
    const w = mountView()
    await flushPromises()
    const inputs = w.findAll('input[type="password"]')
    await inputs[0].setValue('604128')
    await inputs[1].setValue('731845')
    await inputs[2].setValue('731846')
    await w.findAll('form')[1].trigger('submit')
    await flushPromises()
    expect(apiMock).not.toHaveBeenCalledWith('/api/profile', expect.objectContaining({ method: 'PATCH' }))
    expect(w.text()).toContain('Ulangi PIN baru tidak sama')
  })

  it('mengirim PIN lama & baru saat valid, lalu mengosongkan form', async () => {
    const w = mountView()
    await flushPromises()
    const inputs = w.findAll('input[type="password"]')
    await inputs[0].setValue('604128')
    await inputs[1].setValue('731845')
    await inputs[2].setValue('731845')
    await w.findAll('form')[1].trigger('submit')
    await flushPromises()
    const call = apiMock.mock.calls.find((c) => c[1]?.method === 'PATCH')
    expect(call[1].body).toEqual({ current_pin: '604128', new_pin: '731845' })
    expect(inputs[0].element.value).toBe('')
    expect(inputs[1].element.value).toBe('')
  })

  it('menampilkan pesan error dari server (mis. PIN lemah)', async () => {
    const w = mountView()
    await flushPromises()
    apiMock.mockImplementationOnce(() => Promise.reject(new Error('PIN terlalu lemah — gunakan PIN acak.')))
    const inputs = w.findAll('input[type="password"]')
    await inputs[0].setValue('604128')
    await inputs[1].setValue('123456')
    await inputs[2].setValue('123456')
    await w.findAll('form')[1].trigger('submit')
    await flushPromises()
    expect(w.text()).toContain('PIN terlalu lemah')
  })

  it('v2.136.3: ganti perangkat MFA wajib kode authenticator lama dulu', async () => {
    mfaEnabled = true
    const w = mountView()
    await flushPromises()
    const rotate = w.findAll('button').find((b) => b.text().includes('Ganti perangkat'))
    expect(rotate).toBeTruthy()
    await rotate.trigger('click')
    expect(w.text()).toContain('Verifikasi Authenticator Lama')

    const codeInput = w.find('input[placeholder="000000"]')
    await codeInput.setValue('123456')
    const next = w.findAll('button').find((b) => b.text().includes('Lanjut Ganti Perangkat'))
    await next.trigger('click')
    await flushPromises()

    expect(apiMock).toHaveBeenCalledWith('/api/auth/mfa/setup/start', {
      method: 'POST',
      body: { code: '123456' },
    })
    expect(w.text()).toContain('Aktifkan MFA')
    expect(w.text()).toContain('NEWSECRET')
  })

  it('setiap input punya label yang terhubung', async () => {
    const w = mountView()
    await flushPromises()
    for (const input of w.findAll('input')) {
      const id = input.attributes('id')
      if (!id) continue
      expect(w.find(`label[for="${id}"]`).exists(), `label untuk #${id}`).toBe(true)
    }
  })

  it('menonaktifkan MFA meminta konfirmasi teks sebelum membuka kode', async () => {
    mfaEnabled = true
    const w = mountView()
    await flushPromises()
    const btn = w.findAll('button').find((b) => b.text().includes('Nonaktifkan MFA'))
    expect(btn).toBeTruthy()
    await btn.trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Nonaktifkan verifikasi dua langkah?')
    expect(w.findAll('button').some((b) => b.text() === 'Nonaktifkan')).toBe(true)
    expect(w.find('input[placeholder="000000"]').exists()).toBe(false)
    await w.findAll('button').find((b) => b.text() === 'Nonaktifkan').trigger('click')
    await flushPromises()
    expect(w.find('input[placeholder="000000"]').exists()).toBe(true)
    w.unmount()
  })

  it('tidak memakai label ALL-CAPS pada grid profil', async () => {
    const w = mountView()
    await flushPromises()
    const styles = w.html()
    expect(styles).not.toContain('text-transform: uppercase')
    const labels = w.findAll('.pf-grid span').map((el) => el.text()).filter(Boolean)
    expect(labels.length).toBeGreaterThan(0)
    for (const label of labels) {
      expect(label).toBe(label.trim())
      expect(label).not.toBe(label.toUpperCase())
    }
    w.unmount()
  })

  it('override disabled + terdaftar: reaktivasi lewat kode authenticator + step-up', async () => {
    mfaEnabled = true
    mfaOverride = 'disabled'
    mfaDisabledBy = 'admin_sby'
    mfaDisabledAt = '2026-12-17 10:30:00'
    const w = mountView()
    await flushPromises()
    const txt = w.text()
    expect(txt).toContain('Dinonaktifkan Admin')
    expect(txt).toContain('Oleh Admin')
    expect(txt).toContain('admin_sby')
    expect(txt).toContain('Sejak')
    for (const hidden of ['Ganti perangkat', 'Nonaktifkan MFA', 'Buat ulang kode']) {
      expect(w.findAll('button').some((b) => b.text().includes(hidden)), hidden).toBe(false)
    }
    const reenable = w.findAll('button').find((b) => b.text().includes('Aktifkan kembali MFA'))
    expect(reenable).toBeTruthy()
    apiMock.mockClear()
    await reenable.trigger('click')
    await flushPromises()
    const dialog = w.find('[role="dialog"]')
    expect(dialog.exists()).toBe(true)
    expect(dialog.text()).toContain('Aktifkan Kembali MFA')
    await dialog.find('input[placeholder="000000"]').setValue('123456')
    const submit = dialog.findAll('button').find((b) => b.text() === 'Aktifkan Kembali MFA')
    expect(submit).toBeTruthy()
    await submit.trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/auth/mfa/reenable', {
      method: 'POST', body: { code: '123456' },
    })
    expect(apiMock.mock.calls.filter((c) => c[0] === '/api/auth/mfa/status').length)
      .toBeGreaterThanOrEqual(1)
    expect(authMock.bootstrap).toHaveBeenCalled()
    expect(w.find('[role="dialog"]').exists()).toBe(false)
    expect(w.text()).toContain('Verifikasi dua langkah diaktifkan kembali.')
    w.unmount()
  })

  it('override disabled + belum terdaftar: Daftarkan MFA lewat setup/start + confirm', async () => {
    mfaEnabled = false
    mfaOverride = 'disabled'
    mfaDisabledBy = 'admin_sby'
    mfaDisabledAt = '2026-12-17 10:30:00'
    const w = mountView()
    await flushPromises()
    expect(w.text()).toContain('Dinonaktifkan Admin')
    for (const hidden of ['Ganti perangkat', 'Nonaktifkan MFA', 'Buat ulang kode']) {
      expect(w.findAll('button').some((b) => b.text().includes(hidden)), hidden).toBe(false)
    }
    const daftar = w.findAll('button').find((b) => b.text().includes('Daftarkan MFA'))
    expect(daftar).toBeTruthy()
    expect(daftar.text()).not.toContain('Aktifkan kembali')
    apiMock.mockClear()
    await daftar.trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/auth/mfa/setup/start', { method: 'POST' })
    const dialog = w.find('[role="dialog"]')
    expect(dialog.exists()).toBe(true)
    expect(dialog.text()).toContain('NEWSECRET')
    await dialog.find('input[placeholder="000000"]').setValue('654321')
    await dialog.findAll('button').find((b) => b.text() === 'Aktifkan MFA').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/auth/mfa/setup/confirm', {
      method: 'POST', body: { code: '654321' },
    })
    expect(authMock.bootstrap).toHaveBeenCalled()
    w.unmount()
  })

})
