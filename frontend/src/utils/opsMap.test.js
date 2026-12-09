import { describe, it, expect } from 'vitest'
import { buildMapModel, resultLabel } from './opsMap'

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
          status: 'assigned', lat: -7.26, lng: 112.76,
          checkins: {},
        },
      ],
    },
  ],
  unassigned: [
    { id: 3, display_id: 'APP-3', status: 'scheduled', lat: null, lng: null },
  ],
}

const PAYLOAD_TANPA_KOORDINAT = {
  date: '2026-12-08',
  routes: [
    {
      driver_name: 'BUDI',
      nopol: 'B 1 X',
      trip: null,
      legs: [],
      stops: [
        { id: 1, display_id: 'APP-1', lat: null, lng: null, checkins: {} },
      ],
    },
  ],
  unassigned: [],
}

describe('buildMapModel', () => {
  it('menyusun marker rencana dan aktual', () => {
    const model = buildMapModel(PAYLOAD)
    expect(model.markers.filter((m) => m.kind === 'planned')).toHaveLength(2)
    expect(model.markers.filter((m) => m.kind === 'actual')).toHaveLength(1)
    expect(model.summary.checked_in).toBe(1)
    expect(model.summary.routes).toBe(1)
    expect(model.summary.stops).toBe(2)
    expect(model.lines).toHaveLength(1)
    expect(model.lines[0]).toEqual([
      { lat: -7.25, lng: 112.75 },
      { lat: -7.26, lng: 112.76 },
    ])

    const planned = model.markers.find((m) => m.kind === 'planned')
    expect(planned.detail.alamat).toBe('Jl. Darmo 10')

    const actual = model.markers.find((m) => m.kind === 'actual')
    expect(actual.detail.checkin_kind).toBe('arrive')
    expect(actual.detail.checkin_accuracy).toBe(12)
  })

  it('mengabaikan titik tanpa koordinat', () => {
    const model = buildMapModel(PAYLOAD_TANPA_KOORDINAT)
    expect(model.markers).toHaveLength(0)
    expect(model.lines).toHaveLength(0)
    expect(model.summary.stops).toBe(1)
  })

  it('menandai stop tanpa koordinat agar daftar tetap lengkap', () => {
    const model = buildMapModel(PAYLOAD_TANPA_KOORDINAT)
    expect(model.stopsTanpaKoordinat).toBe(1)
  })
})

const PAYLOAD_RIWAYAT = {
  date: '2026-12-08',
  routes: [],
  unassigned: [],
  history: [
    {
      id: 275, display_id: 'APP-275', nasabah_name: 'Vivi',
      alamat: 'Pakuwon', appointment_date: '2026-12-08',
      visit_time: '09:00', sesi: '1', status: 'completed',
      marketing_name: 'YUSIE', marketing_username: 'marketing_yusie_sby',
      driver_name: '', nopol: '', visit_result: 'gagal',
      visit_note: 'Tidak ketemu', lat: -7.27, lng: 112.81,
      checkins: {},
      legacy: { hasil: 'TIDAK KETEMU', catatan: '-', jalur: 'Pakuwon' },
    },
  ],
  history_meta: {
    from: '2026-12-02', to: '2026-12-08', count: 1, hidden: '',
  },
}

describe('riwayat kunjungan', () => {
  it('menyusun marker riwayat beserta detail legacy', () => {
    const model = buildMapModel(PAYLOAD_RIWAYAT)
    const marker = model.markers.find((m) => m.kind === 'history')
    expect(marker).toBeTruthy()
    expect(marker.detail.visit_result).toBe('gagal')
    expect(marker.detail.legacy.hasil).toBe('TIDAK KETEMU')
    expect(model.summary.history).toBe(1)
  })

  it('menyembunyikan marker riwayat tanpa mengubah hitungan', () => {
    const model = buildMapModel(PAYLOAD_RIWAYAT, { includeHistory: false })
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(1)
  })

  it('melewati riwayat tanpa koordinat valid', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].lat = null
    const model = buildMapModel(payload)
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(0)
  })

  it('menganggap koordinat 0,0 tidak valid', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].lat = 0
    payload.history[0].lng = 0
    const model = buildMapModel(payload)
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(0)
  })

  it('detail riwayat tanpa legacy tetap aman', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].legacy = null
    payload.history[0].visit_result = null
    const marker = buildMapModel(payload).markers.find((m) => m.kind === 'history')
    expect(marker.detail.legacy).toBeNull()
    expect(resultLabel(marker.detail.visit_result)).toBe('Belum ada hasil')
  })

  it('memberi label hasil kunjungan', () => {
    expect(resultLabel('ditemui')).toBe('Ditemui')
    expect(resultLabel('gagal')).toBe('Gagal')
    expect(resultLabel(null)).toBe('Belum ada hasil')
  })
})
