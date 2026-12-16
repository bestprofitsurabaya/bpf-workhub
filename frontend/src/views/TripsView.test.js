import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import TripsView from './TripsView.vue'
import { useAuthStore } from '../stores/auth'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../api', () => ({ api: apiMock }))

const TRIP = {
  id: 1,
  display_id: 'TRIP-1',
  driver_name: 'BUDI',
  trip_date: '2026-12-15',
  total_routes: 2,
  status: 'pending',
}

const DETAIL = {
  master: { id: 1, display_id: 'TRIP-1', driver_name: 'BUDI', trip_date: '2026-12-15', km_awal: 100, km_akhir: 120, status: 'pending' },
  details: [
    {
      lokasi_berangkat: 'Gudang',
      lokasi_tujuan: 'Cabang',
      pukul_berangkat: '08:00',
      pukul_tujuan: '09:00',
      km_berangkat: 100,
      km_tujuan: 110,
      appointment_display: 'APP-1',
      appointment_nasabah: 'Toko A',
    },
  ],
}

function mockApi() {
  apiMock.mockImplementation((path, opts = {}) => {
    if (path === '/api/trips' && opts.method === 'POST') return Promise.resolve({ msg: 'ok' })
    if (path === '/api/trips') return Promise.resolve({ data: [TRIP] })
    if (path === '/api/trip-detail/1') return Promise.resolve(DETAIL)
    if (path === '/api/trips/verify/1') return Promise.resolve({ msg: 'Terverifikasi' })
    if (path === '/api/trips/reject/1') return Promise.resolve({ msg: 'Ditolak' })
    return Promise.resolve({})
  })
}

async function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.user = { role: 'ga', full_name: 'GA Surabaya', user_name: 'ga_sby' }
  mockApi()
  const w = mount(TripsView)
  await flushPromises()
  await flushPromises()
  return w
}

async function openDetail(w) {
  const btn = w.findAll('button').find((b) => b.text() === 'Detail')
  expect(btn).toBeTruthy()
  await btn.trigger('click')
  await flushPromises()
}

describe('TripsView — meja kerja Log Perjalanan', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.stubGlobal('alert', vi.fn())
  })
  afterEach(() => { vi.unstubAllGlobals() })

  it('memuat log pending saat mount dan mengirim filter dari Terapkan', async () => {
    const w = await mountView()
    expect(apiMock).toHaveBeenCalledWith('/api/trips', {
      params: { driver: '', date: '', status: 'pending' },
    })
    await w.find('input[placeholder="Nama driver"]').setValue('BUDI')
    await w.find('input[type="date"]').setValue('2026-12-15')
    const status = w.findAll('select').find((s) => s.find('option[value="verified_ga"]').exists())
    await status.setValue('verified_ga')
    const apply = w.findAll('button').find((b) => b.text() === 'Terapkan')
    await apply.trigger('click')
    await flushPromises()
    const calls = apiMock.mock.calls.filter(([p]) => p === '/api/trips')
    expect(calls.at(-1)[1].params).toEqual({ driver: 'BUDI', date: '2026-12-15', status: 'verified_ga' })
    w.unmount()
  })

  it('membuka detail perjalanan dengan rincian stop', async () => {
    const w = await mountView()
    await openDetail(w)
    expect(apiMock).toHaveBeenCalledWith('/api/trip-detail/1')
    expect(w.text()).toContain('Detail Log Perjalanan')
    expect(w.text()).toContain('Gudang')
    expect(w.text()).toContain('Toko A')
    w.unmount()
  })

  it('verifikasi meminta konfirmasi sebelum mengirim', async () => {
    const w = await mountView()
    await openDetail(w)
    const verify = w.findAll('button').find((b) => b.text() === 'Verifikasi')
    expect(verify).toBeTruthy()
    await verify.trigger('click')
    await flushPromises()
    const dialog = w.find('[aria-label="Verifikasi perjalanan"]')
    expect(dialog.exists()).toBe(true)
    const verifyCalls = () => apiMock.mock.calls.filter(([p]) => p === '/api/trips/verify/1')
    expect(verifyCalls()).toHaveLength(0)
    await dialog.findAll('button').find((b) => b.text() === 'Ya, verifikasi').trigger('click')
    await flushPromises()
    expect(verifyCalls()).toHaveLength(1)
    expect(verifyCalls()[0][1].body).toEqual({ admin_name: 'GA Surabaya' })
    w.unmount()
  })

  it('menolak tanpa alasan menampilkan galat inline, dengan alasan mengirim reason', async () => {
    const w = await mountView()
    await openDetail(w)
    const reject = w.findAll('button').find((b) => b.text() === 'Tolak')
    await reject.trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Alasan penolakan wajib diisi')
    expect(apiMock.mock.calls.filter(([p]) => p === '/api/trips/reject/1')).toHaveLength(0)
    expect(window.alert).not.toHaveBeenCalled()

    await w.find('input[placeholder="Alasan penolakan (wajib)"]').setValue('Salah rute')
    await reject.trigger('click')
    await flushPromises()
    const calls = apiMock.mock.calls.filter(([p]) => p === '/api/trips/reject/1')
    expect(calls).toHaveLength(1)
    expect(calls[0][1].body).toEqual({ reason: 'Salah rute' })
    w.unmount()
  })
})
