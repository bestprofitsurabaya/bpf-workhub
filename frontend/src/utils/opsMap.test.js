import { describe, it, expect } from 'vitest'
import { buildMapModel } from './opsMap'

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
