import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import TripTab from './TripTab.vue'
import { useDriverStore } from '../../stores/driverStore'

const { apiMock, gpsMock } = vi.hoisted(() => ({ apiMock: vi.fn(), gpsMock: vi.fn() }))
vi.mock('../../api', () => ({ api: apiMock }))
vi.mock('../../utils/gps', () => ({ locateWithAddress: gpsMock }))

const idb = vi.hoisted(() => ({
  addToQueue: vi.fn(() => Promise.resolve(1)),
  getAllFromQueue: vi.fn(() => Promise.resolve([])),
  deleteFromQueue: vi.fn(() => Promise.resolve()),
  updateQueueItem: vi.fn(() => Promise.resolve(null)),
  getAllQueueItems: vi.fn(() => Promise.resolve([])),
  countAllQueues: vi.fn(() => Promise.resolve({ fuel: 0, trip: 0, lpj: 0, overtime: 0, cash: 0 })),
  saveTripDraft: vi.fn(() => Promise.resolve()),
  loadTripDraft: vi.fn(() => Promise.resolve(null)),
  deleteTripDraft: vi.fn(() => Promise.resolve()),
}))
vi.mock('../../utils/idb', () => idb)

describe('TripTab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    apiMock.mockResolvedValue([])
  })

  it('tombol Kirim Log Perjalanan benar-benar mengantrekan trip saat offline', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const store = useDriverStore()
    store.profile = { name: 'AHMAD', nopol: 'B 2628 SRP', last_odo_km: 81650 }
    store.online = false
    store.gps = {
      lat: -7.25, lon: 112.75, addr: 'Jl. Raya, Surabaya',
      detail: { kelurahan: 'Ketintang', kecamatan: 'Gayungan', kota: 'Surabaya', provinsi: 'Jawa Timur', kode_pos: '60231' },
      accuracy: 18, at: '2026-11-19T08:00:00.000Z',
    }

    const w = mount(TripTab, { global: { plugins: [pinia] } })
    await flushPromises()

    w.vm.jamBerangkat = '08:00'
    w.vm.rows[0].berangkat = 'Kantor'
    w.vm.rows[0].tujuan = 'Pelanggan'
    await flushPromises()

    const btn = w.findAll('button').find((b) => b.text().includes('Kirim Log Perjalanan'))
    expect(btn).toBeTruthy()
    expect(btn.attributes('type')).toBe('button')

    await btn.trigger('click')
    await flushPromises()

    expect(idb.addToQueue).toHaveBeenCalledTimes(1)
    const [queueName, item] = idb.addToQueue.mock.calls[0]
    expect(queueName).toBe('trip_queue')
    expect(item.data.driver_name).toBe('AHMAD')
    expect(item.data['lokasi_tujuan[]']).toEqual(['Pelanggan'])
    expect(item.data.gps_at).toBeTruthy()
    expect(item.data.gps_accuracy).toBe(18)
    expect(item.state).toBe('pending')
    expect(w.emitted('toast')?.[0]?.[0]).toContain('Offline')
  })

  it('menekan Tiba mengirim checkin arrive dengan GPS', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const store = useDriverStore()
    store.profile = { name: 'AHMAD', nopol: 'B 2628 SRP', last_odo_km: 81650 }
    store.online = true
    gpsMock.mockResolvedValue({ lat: -7.25, lon: 112.75, accuracy: 12, addr: 'Jl. Raya' })
    apiMock.mockImplementation((path) => {
      if (path === '/api/appointments/driver-today') {
        return Promise.resolve([
          { id: 1, display_id: 'APP-1', nasabah_name: 'Nasabah A', alamat: 'Jl. Darmo 10', sesi: '1', status: 'assigned' },
        ])
      }
      if (path === '/api/appointments/1/checkin') return Promise.resolve({ status: 'success', msg: 'Tiba' })
      return Promise.resolve([])
    })

    const w = mount(TripTab, { global: { plugins: [pinia] } })
    await flushPromises()
    const tiba = w.findAll('button').find((b) => b.text().includes('Tiba'))
    expect(tiba).toBeTruthy()
    await tiba.trigger('click')
    await flushPromises()

    expect(apiMock).toHaveBeenCalledWith('/api/appointments/1/checkin', {
      method: 'POST',
      body: expect.objectContaining({ kind: 'arrive', lat: -7.25, lng: 112.75 }),
    })
  })

  it('menyelesaikan kunjungan mengirim gps pada driver-complete', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const store = useDriverStore()
    store.profile = { name: 'AHMAD', nopol: 'B 2628 SRP', last_odo_km: 81650 }
    store.gps = { lat: -7.25, lon: 112.75, accuracy: 15, addr: 'Jl. Raya' }
    apiMock.mockImplementation((path) => {
      if (path === '/api/appointments/driver-today') {
        return Promise.resolve([
          { id: 1, display_id: 'APP-1', nasabah_name: 'Nasabah A', alamat: 'Jl. Darmo 10', sesi: '1', status: 'assigned' },
        ])
      }
      return Promise.resolve([])
    })
    const fetchMock = vi.fn(() => Promise.resolve({
      ok: true, json: () => Promise.resolve({ status: 'success', msg: 'Selesai' }),
    }))
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(TripTab, { global: { plugins: [pinia] } })
    await flushPromises()
    await w.findAll('button').find((b) => b.text().includes('Selesai Dikunjungi')).trigger('click')
    await flushPromises()
    const modalSelect = w.find('.modal-box select')
    await modalSelect.setValue('ditemui')
    await w.findAll('button').find((b) => b.text().includes('Kirim Hasil')).trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalled()
    const body = fetchMock.mock.calls[0][1].body
    expect(body.get('gps_lat')).toBe('-7.25')
    expect(body.get('gps_lon')).toBe('112.75')
    expect(body.get('gps_accuracy')).toBe('15')
    vi.unstubAllGlobals()
  })

  it('mengambil GPS saat menyelesaikan kunjungan bila belum ada posisi', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const store = useDriverStore()
    store.profile = { name: 'AHMAD', nopol: 'B 2628 SRP', last_odo_km: 81650 }
    store.gps = {}
    gpsMock.mockResolvedValue({ lat: -7.3, lon: 112.8, accuracy: 9, addr: 'Jl. Raya' })
    apiMock.mockImplementation((path) => {
      if (path === '/api/appointments/driver-today') {
        return Promise.resolve([
          { id: 1, display_id: 'APP-1', nasabah_name: 'Nasabah A', alamat: 'Jl. Darmo 10', sesi: '1', status: 'assigned' },
        ])
      }
      return Promise.resolve([])
    })
    const fetchMock = vi.fn(() => Promise.resolve({
      ok: true, json: () => Promise.resolve({ status: 'success', msg: 'Selesai' }),
    }))
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(TripTab, { global: { plugins: [pinia] } })
    await flushPromises()
    await w.findAll('button').find((b) => b.text().includes('Selesai Dikunjungi')).trigger('click')
    await flushPromises()
    await w.find('.modal-box select').setValue('ditemui')
    await w.findAll('button').find((b) => b.text().includes('Kirim Hasil')).trigger('click')
    await flushPromises()

    expect(gpsMock).toHaveBeenCalled()
    const body = fetchMock.mock.calls[0][1].body
    expect(body.get('gps_lat')).toBe('-7.3')
    expect(body.get('gps_lon')).toBe('112.8')
    expect(body.get('gps_accuracy')).toBe('9')
    vi.unstubAllGlobals()
  })
})
