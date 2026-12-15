import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import LoginView from './LoginView.vue'

const { authMock, pushMock, identityMock } = vi.hoisted(() => ({
  authMock: { login: vi.fn(), user: null, isAuthenticated: false },
  pushMock: vi.fn(),
  identityMock: {
    system_name: 'BPF WorkHub',
    company_name: 'PT BESTPROFIT FUTURES',
    // Nilai asli identitas: masih dipakai kop dokumen resmi (PDF).
    company_subtitle: 'Kantor Pusat | Jakarta',
    company_motto: 'Satu Platform, Semua Operasional',
  },
}))

vi.mock('../stores/auth', () => ({
  useAuthStore: () => authMock,
  ROLE_META: { admin: { home: '/dashboard' }, driver: { home: '/driver' } },
  homePath: (role) => ({ admin: '/dashboard', driver: '/driver' }[role] || '/login'),
}))
vi.mock('../stores/identity', () => ({ identity: identityMock }))
vi.mock('vue-router', () => ({
  useRouter: () => ({ push: pushMock }),
  useRoute: () => ({ query: {} }),
}))

const MOTTO = 'Satu Platform, Semua Operasional'

describe('LoginView — motto brand (v2.128.4/v2.129.0)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    identityMock.company_motto = MOTTO
  })

  it('menampilkan motto, bukan nama kota kantor pusat', () => {
    const w = mount(LoginView)
    expect(w.find('.brand-motto').text()).toBe(MOTTO)
    // Teks lama tidak boleh muncul lagi di halaman login.
    expect(w.text()).not.toContain('Jakarta')
    expect(w.text()).not.toContain('Kantor Pusat')
    expect(w.find('.brand-city').exists()).toBe(false)
  })

  it('motto tampil bersama nama sistem & perusahaan', () => {
    const w = mount(LoginView)
    const text = w.text()
    expect(text).toContain('BPF WorkHub')
    expect(text).toContain('PT BESTPROFIT FUTURES')
    expect(text).toContain(MOTTO)
  })

  it('motto mengikuti nilai identitas dari server (dapat diubah Admin)', () => {
    identityMock.company_motto = 'Aman, Terpadu, Terpercaya'
    const w = mount(LoginView)
    expect(w.find('.brand-motto').text()).toBe('Aman, Terpadu, Terpercaya')
  })

  it('motto kosong → memakai cadangan bawaan, bukan kosong', () => {
    identityMock.company_motto = '   '
    const w = mount(LoginView)
    expect(w.find('.brand-motto').text()).toBe(MOTTO)
  })

  it('login tetap mengirim username + PIN dan redirect ke home role', async () => {
    authMock.login.mockResolvedValue({
      status: 'success',
      user: { role: 'admin', user_name: 'admin' },
    })
    const w = mount(LoginView)
    await w.find('input[placeholder="Masukkan username"]').setValue('admin')
    await w.find('input[placeholder="••••••"]').setValue('123456')
    await w.find('form').trigger('submit')
    await flushPromises()

    expect(authMock.login).toHaveBeenCalledWith('admin', '123456')
    expect(pushMock).toHaveBeenCalledWith('/dashboard')
  })
})

describe('LoginView — keadaan form', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    identityMock.company_motto = MOTTO
  })

  async function submitCreds(w) {
    await w.find('input[placeholder="Masukkan username"]').setValue('admin')
    await w.find('input[placeholder="••••••"]').setValue('123456')
    await w.find('form').trigger('submit')
  }

  it('error login tampil sebagai alert dan dihubungkan ke kedua input', async () => {
    authMock.login.mockRejectedValue(new Error('PIN salah'))
    const w = mount(LoginView)
    await submitCreds(w)
    await flushPromises()
    const alert = w.find('.alert[role="alert"]')
    expect(alert.exists()).toBe(true)
    expect(alert.text()).toContain('PIN salah')
    expect(w.find('#login-username').attributes('aria-describedby')).toBe('login-error')
    expect(w.find('#login-pin').attributes('aria-describedby')).toBe('login-error')
    expect(w.find('.alert .icon[data-icon="alert-triangle"]').exists()).toBe(true)
  })

  it('tombol submit menandai aria-busy selama proses', async () => {
    let resolveLogin
    authMock.login.mockReturnValue(new Promise((resolve) => { resolveLogin = resolve }))
    const w = mount(LoginView)
    await submitCreds(w)
    await w.vm.$nextTick()
    const btn = w.find('.login-btn')
    expect(btn.attributes('aria-busy')).toBe('true')
    expect(btn.attributes('disabled')).toBeDefined()
    expect(btn.text()).toContain('Memproses')
    resolveLogin({ status: 'success', user: { role: 'admin' } })
    await flushPromises()
  })

  it('tombol mata memakai ikon garis dan label aksesibel', async () => {
    const w = mount(LoginView)
    const eye = w.find('button[aria-label="Lihat PIN"]')
    expect(eye.exists()).toBe(true)
    expect(eye.find('svg.icon[data-icon="eye"]').exists()).toBe(true)
    await eye.trigger('click')
    const hide = w.find('button[aria-label="Sembunyikan PIN"]')
    expect(hide.find('svg.icon[data-icon="eye-off"]').exists()).toBe(true)
  })
})
