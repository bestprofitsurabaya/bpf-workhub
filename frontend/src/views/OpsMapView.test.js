import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import OpsMapView from './OpsMapView.vue'

const { apiMock, leafletCalls } = vi.hoisted(() => ({
  apiMock: vi.fn(), leafletCalls: { popups: [] },
}))
vi.mock('../api', () => ({ api: apiMock }))

// Leaflet butuh DOM layout nyata; di happy-dom cukup di-mock untuk memastikan
// view tidak menyentuh API browser dan daftar stop tetap bisa diuji.
vi.mock('leaflet', () => {
  const chain = () => {
    const obj = {
      addTo() { return obj },
      addLayer() { return obj },
      clearLayers() { return obj },
      bindPopup(content) { leafletCalls.popups.push(content); return obj },
      setView() { return obj },
      fitBounds() { return obj },
      invalidateSize() { return obj },
      remove() { return obj },
    }
    return obj
  }
  const L = {
    map: () => chain(),
    tileLayer: () => chain(),
    layerGroup: () => chain(),
    marker: () => chain(),
    polyline: () => chain(),
    divIcon: () => ({}),
    latLngBounds: () => ({ isValid: () => true, pad: () => ({}) }),
  }
  return { default: L }
})

const PAYLOAD = {
  date: '2026-12-08',
  routes: [
    {
      driver_name: 'BUDI',
      nopol: 'B 1 X',
      trip: { display_id: 'TRIP-7', km_awal: 100, km_akhir: 220 },
      legs: [],
      stops: [
        {
          id: 1, display_id: 'APP-1', nasabah_name: 'Nasabah A',
          alamat: 'Jl. Darmo 10', sesi: '1', visit_time: '09:00',
          status: 'assigned', lat: -7.25, lng: 112.75,
          checkins: { arrive: { lat: -7.25, lng: 112.75, accuracy: 12 } },
        },
        {
          id: 2, display_id: 'APP-2', nasabah_name: 'Nasabah B',
          alamat: 'Jl. Raya 20', sesi: '1', visit_time: '10:30',
          status: 'assigned', lat: null, lng: null, checkins: {},
        },
      ],
    },
  ],
  unassigned: [{ id: 3, display_id: 'APP-3', status: 'scheduled' }],
  history: [
    {
      id: 275, display_id: 'APP-275', nasabah_name: 'Vivi',
      alamat: 'Pakuwon', appointment_date: '2026-12-08',
      visit_time: '09:00', sesi: '1', status: 'completed',
      marketing_name: 'YUSIE', driver_name: '', nopol: '',
      visit_result: 'gagal', visit_note: 'Tidak ketemu',
      lat: -7.27, lng: 112.81, checkins: {},
      legacy: { hasil: 'TIDAK KETEMU', catatan: '-', jalur: 'Pakuwon' },
    },
  ],
  history_meta: {
    from: '2026-12-02', to: '2026-12-08', count: 1, hidden: '',
  },
}

function mockApi(payload = PAYLOAD) {
  apiMock.mockImplementation((path) => {
    if (path === '/api/ops/map') return Promise.resolve(payload)
    return Promise.resolve({})
  })
}

describe('OpsMapView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    leafletCalls.popups.length = 0
  })

  it('memuat peta harian dan menampilkan rute, stop, serta status check-in', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()
    await flushPromises()

    expect(apiMock).toHaveBeenCalledWith('/api/ops/map', expect.objectContaining({
      params: expect.objectContaining({ date: expect.any(String) }),
    }))
    expect(w.text()).toContain('BUDI')
    expect(w.text()).toContain('B 1 X')
    expect(w.text()).toContain('APP-1')
    expect(w.text()).toContain('APP-2')
    expect(w.text()).toContain('Tiba')
    // Stop tanpa koordinat tetap tampil di daftar, dengan penanda.
    expect(w.text()).toContain('Tanpa koordinat')
    // Legenda peta menjelaskan warna penanda dan garis rute.
    const legend = w.find('.map-legend')
    expect(legend.exists()).toBe(true)
    for (const label of ['Rencana', 'Realisasi', 'Riwayat', 'Garis rute']) {
      expect(legend.text()).toContain(label)
    }
    // KPI memakai ikon registri, bukan emoji.
    const historyCard = w.findAll('.stat-card').find((c) => c.text().toLowerCase().includes('riwayat'))
    expect(historyCard).toBeTruthy()
    expect(historyCard.find('svg').exists()).toBe(true)
    // Atribut filter lama tetap ada untuk deep link dan tes.
    for (const field of ['driver', 'nopol', 'show-history', 'hist-from', 'hist-to',
      'hist-marketing', 'hist-q', 'hist-result', 'hist-nopol']) {
      expect(w.find(`[data-field="${field}"]`).exists()).toBe(true)
    }
    w.unmount()
  })

  it('filter tanggal/driver/nopol dikirim ke API', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()

    const dateInput = w.find('input[type="date"]')
    await dateInput.setValue('2026-12-09')
    const driverInput = w.find('input[data-field="driver"]')
    await driverInput.setValue('ANI')
    const nopolInput = w.find('input[data-field="nopol"]')
    await nopolInput.setValue('B 2 Y')
    const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
    await btn.trigger('click')
    await flushPromises()

    const last = apiMock.mock.calls.filter(([p]) => p === '/api/ops/map').pop()
    expect(last[1].params).toEqual({
      date: '2026-12-09', driver: 'ANI', nopol: 'B 2 Y',
      history_from: expect.any(String), history_to: expect.any(String),
      history_marketing: '', history_result: '', history_q: '',
    })
    w.unmount()
  })

  it('menampilkan keadaan kosong saat tidak ada rute', async () => {
    mockApi({ date: '2026-12-08', routes: [], unassigned: [] })
    const w = mount(OpsMapView)
    await flushPromises()
    expect(w.text()).toContain('Belum ada rute')
    w.unmount()
  })

  it('mengirim filter riwayat dan menampilkan jumlahnya', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()

    await w.find('input[data-field="hist-marketing"]').setValue('Yusie')
    await w.find('select[data-field="hist-result"]').setValue('gagal')
    await w.find('input[data-field="hist-q"]').setValue('Pakuwon')
    const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
    await btn.trigger('click')
    await flushPromises()

    const last = apiMock.mock.calls.filter(([p]) => p === '/api/ops/map').pop()
    expect(last[1].params).toEqual(expect.objectContaining({
      history_marketing: 'Yusie',
      history_result: 'gagal',
      history_q: 'Pakuwon',
    }))
    expect(w.text()).toContain('1 riwayat')
    expect(w.find('input[data-field="show-history"]').element.checked).toBe(true)
    w.unmount()
  })

  it('menggeser rentang riwayat mengikuti tanggal peta', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()

    const dateInput = w.find('input[type="date"]')
    await dateInput.setValue('2026-12-20')
    const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
    await btn.trigger('click')
    await flushPromises()

    const last = apiMock.mock.calls.filter(([p]) => p === '/api/ops/map').pop()
    expect(last[1].params.history_to).toBe('2026-12-20')
    expect(last[1].params.history_from).toBe('2026-12-14')
    w.unmount()
  })

  it('tidak menimpa rentang riwayat yang sudah diubah pengguna', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()

    await w.find('input[data-field="hist-from"]').setValue('2026-12-01')
    const dateInput = w.find('input[type="date"]')
    await dateInput.setValue('2026-12-20')
    const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
    await btn.trigger('click')
    await flushPromises()

    const last = apiMock.mock.calls.filter(([p]) => p === '/api/ops/map').pop()
    expect(last[1].params.history_from).toBe('2026-12-01')
    w.unmount()
  })

  it('popup riwayat menampilkan hasil, catatan, dan data legacy', async () => {
    mockApi()
    const w = mount(OpsMapView)
    await flushPromises()
    await flushPromises()

    const popup = leafletCalls.popups.find(
      (el) => el && el.textContent && el.textContent.includes('TIDAK KETEMU'))
    expect(popup).toBeTruthy()
    expect(popup.textContent).toContain('Selesai')
    expect(popup.textContent).toContain('Gagal')
    expect(popup.textContent).toContain('Tidak ketemu')
    expect(popup.textContent).toContain('Pakuwon')
    w.unmount()
  })

  it('memberi catatan saat riwayat disembunyikan oleh filter kendaraan', async () => {
    mockApi({
      ...PAYLOAD,
      routes: [],
      history: [],
      history_meta: {
        from: '2026-12-02', to: '2026-12-08', count: 0,
        hidden: 'filter_kendaraan',
      },
    })
    const w = mount(OpsMapView)
    await flushPromises()

    await w.find('input[data-field="driver"]').setValue('BUDI')
    const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
    await btn.trigger('click')
    await flushPromises()

    expect(w.text()).toContain('Riwayat disembunyikan')
    expect(w.find('input[data-field="show-history"]').element.disabled).toBe(true)
    w.unmount()
  })

  it('menampilkan tab riwayat dengan total km', async () => {
    apiMock.mockImplementation((path) => {
      if (path === '/api/ops/map') return Promise.resolve(PAYLOAD)
      if (path === '/api/ops/route-history') {
        return Promise.resolve({
          data: [{
            date: '2026-12-07', nopol: 'B 1 X', driver_name: 'BUDI',
            display_id: 'TRIP-7', km_total: 120, stops: 3,
            appointments: 2, checked_in: 2,
          }],
        })
      }
      return Promise.resolve({})
    })
    const w = mount(OpsMapView)
    await flushPromises()
    const tab = w.findAll('button').find((b) => b.text().includes('Riwayat'))
    expect(tab).toBeTruthy()
    await tab.trigger('click')
    await flushPromises()

    expect(apiMock).toHaveBeenCalledWith('/api/ops/route-history', expect.objectContaining({
      params: expect.objectContaining({ from: expect.any(String), to: expect.any(String) }),
    }))
    expect(w.text()).toContain('120 km')
    expect(w.text()).toContain('BUDI')
    expect(w.text()).toContain('TRIP-7')
    // Riwayat memakai DataTable standar (caption + pembungkus gulir).
    expect(w.find('.table-wrap table.tbl').exists()).toBe(true)
    w.unmount()
  })

  it('popup marker tidak mengeksekusi HTML dari nama nasabah', async () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD))
    payload.routes[0].stops[0].display_id = ''
    payload.routes[0].stops[0].nasabah_name = '<img src=x onerror=alert(1)>'
    mockApi(payload)
    const w = mount(OpsMapView)
    await flushPromises()
    await flushPromises()

    const el = leafletCalls.popups.find(
      (c) => c && c.textContent && c.textContent.includes('onerror'))
    expect(el).toBeTruthy()
    expect(el.textContent).toContain('<img src=x onerror=alert(1)>')
    expect(el.innerHTML).not.toContain('<img')
    w.unmount()
  })
})
