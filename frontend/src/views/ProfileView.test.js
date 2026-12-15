import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ProfileView from './ProfileView.vue'

const { apiMock, authMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  authMock: {
    role: 'finance',
    meta: { label: 'Finance', icon: '💰', color: '#059669' },
    user: { user_name: 'finance_smg', full_name: 'Finance Semarang', branch_name: 'Cabang Semarang' },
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

function mountView() {
  apiMock.mockImplementation((path, opts) => {
    if (path === '/api/profile' && (!opts || opts.method === undefined || opts.method === 'GET')) {
      return Promise.resolve({ user: PROFILE })
    }
    if (path === '/api/profile') {
      return Promise.resolve({ status: 'success', msg: 'Tersimpan', user: { ...PROFILE, ...(opts.body.full_name ? { full_name: opts.body.full_name } : {}) } })
    }
    if (path === '/api/auth/mfa/status') {
      return Promise.resolve({
        status: 'success', enabled: mfaEnabled, enrolled_at: null, policy: 'required_roles',
        policy_label: 'Wajib untuk role terpilih', required_for_me: false,
        can_disable: true, recovery_left: 0, grace_days_left: 0,
      })
    }
    if (path === '/api/auth/mfa/setup/start') {
      return Promise.resolve({ status: 'success', qr: 'data:image/svg+xml;base64,AAA', secret: 'NEWSECRET' })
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

})
