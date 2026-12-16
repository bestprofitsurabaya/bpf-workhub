import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import AssetsView from './AssetsView.vue'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))

const SUMMARY = {
  ac_total: 4,
  ac_aktif: 3,
  vehicle_total: 5,
  vehicle_aktif: 4,
  pending: 2,
  urgent: 1,
}

const AC_ROWS = [
  {
    asset_id: 'AC-1',
    merk: 'Daikin',
    tipe: 'Split',
    kapasitas: '2 PK',
    lokasi: 'Lounge',
    last_maintenance: '2026-11-01',
    status: 'Aktif',
    last_log: { health_score: 55 },
  },
]

function defaultApi(path, opts = {}) {
  if (path === '/api/assets/summary') return Promise.resolve(SUMMARY)
  if (path === '/api/assets/ac') return Promise.resolve({ data: AC_ROWS })
  if (path === '/api/assets/vehicles') return Promise.resolve({ data: [] })
  if (path === '/api/assets/recommendations') return Promise.resolve({ data: [] })
  if (path === '/api/assets/components') return Promise.resolve({ data: [] })
  if (path === '/api/assets/ac/AC-1/logs') return Promise.resolve({ data: [] })
  if (path === '/api/assets/ac/AC-1' && opts.method === 'DELETE') return Promise.resolve({ msg: 'Dihapus' })
  return Promise.resolve({ data: [] })
}

async function mountView() {
  const w = mount(AssetsView, { attachTo: document.body })
  await flushPromises()
  return w
}

describe('AssetsView — meja kerja Aset & Pemeliharaan', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    apiMock.mockImplementation(defaultApi)
  })

  it('memuat tab Kendaraan saat tab diklik', async () => {
    const w = await mountView()
    const tab = w.findAll('[role="tab"]').find((t) => t.text().includes('Kendaraan'))
    expect(tab).toBeTruthy()
    await tab.trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/assets/vehicles')
  })

  it('membuka modal Log Servis dari aksi baris', async () => {
    const w = await mountView()
    const logButton = w.findAll('button').find((b) => b.text() === 'Log servis')
    expect(logButton).toBeTruthy()
    await logButton.trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/assets/ac/AC-1/logs')
    expect(w.text()).toContain('Log Servis')
  })

  it('meminta konfirmasi sebelum menghapus unit AC', async () => {
    const w = await mountView()
    const remove = w.findAll('button').find((b) => b.text() === 'Hapus')
    expect(remove).toBeTruthy()
    await remove.trigger('click')
    await flushPromises()
    const deletes = () => apiMock.mock.calls.filter(([, opts]) => opts?.method === 'DELETE')
    expect(deletes()).toHaveLength(0)
    const confirm = w.findAll('button').find((b) => b.text() === 'Ya, lanjutkan')
    expect(confirm).toBeTruthy()
    await confirm.trigger('click')
    await flushPromises()
    expect(deletes()).toHaveLength(1)
    expect(deletes()[0][0]).toBe('/api/assets/ac/AC-1')
  })

  it('menampilkan galat dan tombol coba lagi saat ringkasan gagal dimuat', async () => {
    apiMock.mockImplementation((path, opts) => {
      if (path === '/api/assets/summary') return Promise.reject(new Error('ringkasan mati'))
      return defaultApi(path, opts)
    })
    const w = await mountView()
    expect(w.text()).toContain('Ringkasan gagal dimuat')
    const before = apiMock.mock.calls.filter(([p]) => p === '/api/assets/summary').length
    const retry = w.findAll('button').find((b) => b.text() === 'Coba lagi')
    expect(retry).toBeTruthy()
    await retry.trigger('click')
    await flushPromises()
    const after = apiMock.mock.calls.filter(([p]) => p === '/api/assets/summary').length
    expect(after).toBe(before + 1)
  })

  it('memberi label status health yang jelas', async () => {
    const w = await mountView()
    expect(w.text()).toContain('Perlu servis')
  })
})
