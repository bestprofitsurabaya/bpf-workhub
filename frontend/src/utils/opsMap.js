/**
 * Model peta operasional L1 — murni, tanpa Leaflet.
 *
 * Payload berasal dari GET /api/ops/map: rute per (driver, nopol) berisi
 * stop appointment (rencana) dan check-in (aktual). Hanya titik dengan
 * koordinat valid yang menjadi marker/garis; daftar stop tetap lengkap.
 *
 * Lapisan riwayat kunjungan (rentang tanggal) memakai koordinat appointment
 * `completed`, dengan detail kaya untuk popup. `includeHistory: false` hanya
 * menyembunyikan marker; hitungan riwayat tetap dilaporkan di summary.
 */

function num(value) {
  if (value === null || value === undefined || value === '') return null
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

function hasCoord(lat, lng) {
  return lat !== null && lng !== null && !(lat === 0 && lng === 0)
}

function checkinLabel(kind, displayId) {
  const prefix = kind === 'done' ? 'Selesai' : kind === 'arrive' ? 'Tiba' : kind
  return `${prefix} ${displayId || ''}`.trim()
}

export function resultLabel(value) {
  if (value === 'ditemui') return 'Ditemui'
  if (value === 'prospek') return 'Prospek'
  if (value === 'gagal') return 'Gagal'
  return 'Belum ada hasil'
}

function detailFromStop(stop, kind = '', checkin = null) {
  return {
    display_id: stop.display_id || '',
    nasabah_name: stop.nasabah_name || '',
    alamat: stop.alamat || '',
    appointment_date: stop.appointment_date || '',
    sesi: stop.sesi || '',
    visit_time: stop.visit_time || '',
    status: stop.status || '',
    marketing_name: stop.marketing_name || '',
    marketing_username: stop.marketing_username || '',
    marketing_member: stop.marketing_member || '',
    driver_name: stop.driver_name || '',
    nopol: stop.nopol || '',
    visit_result: stop.visit_result || null,
    visit_note: stop.visit_note || '',
    checkin_kind: kind,
    checkin_recorded_at: checkin?.recorded_at || '',
    checkin_accuracy: checkin?.accuracy ?? null,
    checkin_note: checkin?.note || '',
    checkins: stop.checkins || {},
    legacy: stop.legacy || null,
  }
}

export function buildMapModel(payload, options = {}) {
  const routes = payload?.routes || []
  const includeHistory = options.includeHistory !== false
  const markers = []
  const lines = []
  let stops = 0
  let checkedIn = 0
  let stopsTanpaKoordinat = 0

  for (const route of routes) {
    const line = []
    for (const stop of route.stops || []) {
      stops += 1
      const lat = num(stop.lat)
      const lng = num(stop.lng)
      const checkins = stop.checkins || {}
      const kinds = Object.keys(checkins)
      if (kinds.length > 0) checkedIn += 1

      if (!hasCoord(lat, lng)) {
        stopsTanpaKoordinat += 1
      } else {
        markers.push({
          id: `planned-${stop.id}`,
          label: stop.display_id || stop.nasabah_name || '',
          lat,
          lng,
          kind: 'planned',
          detail: detailFromStop(stop),
        })
        line.push({ lat, lng })
      }

      for (const kind of kinds) {
        const c = checkins[kind] || {}
        const cLat = num(c.lat)
        const cLng = num(c.lng)
        if (!hasCoord(cLat, cLng)) continue
        markers.push({
          id: `actual-${stop.id}-${kind}`,
          label: checkinLabel(kind, stop.display_id),
          lat: cLat,
          lng: cLng,
          kind: 'actual',
          detail: detailFromStop(stop, kind, c),
        })
      }
    }
    if (line.length > 1) lines.push(line)
  }

  const historyItems = payload?.history || []
  let historyCount = 0
  for (const item of historyItems) {
    const lat = num(item.lat)
    const lng = num(item.lng)
    if (!hasCoord(lat, lng)) continue
    historyCount += 1
    if (!includeHistory) continue
    markers.push({
      id: `history-${item.id}`,
      label: item.nasabah_name || item.display_id || '',
      lat,
      lng,
      kind: 'history',
      detail: detailFromStop(item),
    })
  }

  return {
    markers,
    lines,
    summary: {
      routes: routes.length,
      stops,
      checked_in: checkedIn,
      unassigned: (payload?.unassigned || []).length,
      history: historyCount,
    },
    stopsTanpaKoordinat,
  }
}
