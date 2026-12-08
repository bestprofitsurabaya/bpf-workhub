/**
 * Model peta operasional L1 — murni, tanpa Leaflet.
 *
 * Payload berasal dari GET /api/ops/map: rute per (driver, nopol) berisi
 * stop appointment (rencana) dan check-in (aktual). Hanya titik dengan
 * koordinat valid yang menjadi marker/garis; daftar stop tetap lengkap.
 */

function num(value) {
  if (value === null || value === undefined || value === '') return null
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

function hasCoord(lat, lng) {
  return lat !== null && lng !== null
}

function checkinLabel(kind, displayId) {
  const prefix = kind === 'done' ? 'Selesai' : kind === 'arrive' ? 'Tiba' : kind
  return `${prefix} ${displayId || ''}`.trim()
}

export function buildMapModel(payload) {
  const routes = payload?.routes || []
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
        })
      }
    }
    if (line.length > 1) lines.push(line)
  }

  return {
    markers,
    lines,
    summary: {
      routes: routes.length,
      stops,
      checked_in: checkedIn,
      unassigned: (payload?.unassigned || []).length,
    },
    stopsTanpaKoordinat,
  }
}
