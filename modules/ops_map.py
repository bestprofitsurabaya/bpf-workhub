"""Peta operasional L1 (APP 2.0) — payload murni untuk peta harian.

Mengelompokkan appointment per (driver, nopol), menempelkan check-in per
appointment, dan trip harian (trip_masters/trip_details) per pasangan yang
sama. Titik tanpa koordinat tetap disertakan (lat/lng None) agar daftar stop
lengkap walau geocode gagal.
"""


def _upper(value):
    return ' '.join(str(value or '').strip().upper().split())


def _as_float(value):
    if value in (None, ''):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_text(value):
    return None if value is None else str(value)


def _sort_key(row):
    return (
        _as_text(row.get('sesi')) or '',
        _as_text(row.get('visit_time')) or '',
        row.get('route_order') if row.get('route_order') is not None else 0,
        row.get('id') if row.get('id') is not None else 0,
    )


def _stop(appointment, checkins_by_appt):
    row = dict(appointment)
    row['lat'] = _as_float(row.get('lat'))
    row['lng'] = _as_float(row.get('lng'))
    row['checkins'] = dict(checkins_by_appt.get(row.get('id'), {}))
    return row


def _checkin_summary(row):
    return {
        'lat': _as_float(row.get('lat')),
        'lng': _as_float(row.get('lng')),
        'accuracy': row.get('accuracy'),
        'recorded_at': _as_text(row.get('recorded_at')),
        'note': row.get('note') or '',
    }


def _trip_summary(row):
    return {
        'id': row.get('id'),
        'display_id': row.get('display_id') or '',
        'jam_keberangkatan': _as_text(row.get('jam_keberangkatan')),
        'jam_tiba': _as_text(row.get('jam_tiba')),
        'km_awal': row.get('km_awal'),
        'km_akhir': row.get('km_akhir'),
        'status': row.get('status') or '',
    }


def build_map_payload(date, appointments, checkins, trips, trip_details,
                      driver=None, nopol=None):
    """Susun payload peta harian per rute kendaraan."""
    want_driver = _upper(driver)
    want_nopol = _upper(nopol)

    checkins_by_appt = {}
    for row in checkins or []:
        appt_id = row.get('appointment_id')
        if appt_id is None:
            continue
        kind = str(row.get('kind') or '').strip().lower()
        if not kind:
            continue
        checkins_by_appt.setdefault(appt_id, {})[kind] = _checkin_summary(row)

    trips_by_key = {}
    trip_by_id = {}
    for trip in trips or []:
        key = (_upper(trip.get('driver_name')), _upper(trip.get('nopol')))
        trips_by_key.setdefault(key, trip)
        if trip.get('id') is not None:
            trip_by_id[trip.get('id')] = trip

    legs_by_trip = {}
    for leg in trip_details or []:
        legs_by_trip.setdefault(leg.get('trip_master_id'), []).append(leg)

    groups = {}
    unassigned = []
    for appointment in appointments or []:
        row = dict(appointment)
        if (str(row.get('status') or '').strip().lower() == 'scheduled'
                or not _upper(row.get('driver_name'))):
            unassigned.append(row)
            continue
        key = (_upper(row.get('driver_name')), _upper(row.get('nopol')))
        if want_driver and key[0] != want_driver:
            continue
        if want_nopol and key[1] != want_nopol:
            continue
        groups.setdefault(key, []).append(row)

    routes = []
    for (driver_key, nopol_key), rows in groups.items():
        trip = trips_by_key.get((driver_key, nopol_key))
        trip_id = trip.get('id') if trip else None
        legs = sorted(legs_by_trip.get(trip_id, []),
                      key=lambda x: x.get('no_urut') or 0)
        stops = [_stop(row, checkins_by_appt)
                 for row in sorted(rows, key=_sort_key)]
        routes.append({
            'driver_name': driver_key,
            'nopol': nopol_key,
            'trip': _trip_summary(trip) if trip else None,
            'legs': legs,
            'stops': stops,
        })

    routes.sort(key=lambda r: (r['driver_name'], r['nopol']))
    unassigned.sort(key=_sort_key)

    return {
        'date': str(date or ''),
        'routes': routes,
        'unassigned': unassigned,
    }


def build_route_history(trips, details, checkins):
    """Riwayat rute per kendaraan: km tempuh, jumlah stop, dan check-in.

    `details` = baris trip_details (trip_master_id, appointment_id);
    `checkins` = baris appointment_checkins (appointment_id, kind).
    """
    legs_by_trip = {}
    for leg in details or []:
        legs_by_trip.setdefault(leg.get('trip_master_id'), []).append(leg)

    checked_ids = set()
    for row in checkins or []:
        appt_id = row.get('appointment_id')
        if appt_id is not None:
            checked_ids.add(appt_id)

    rows = []
    for trip in trips or []:
        trip_id = trip.get('id')
        legs = legs_by_trip.get(trip_id, [])
        appt_ids = {leg.get('appointment_id') for leg in legs
                    if leg.get('appointment_id') is not None}
        km_awal = trip.get('km_awal')
        km_akhir = trip.get('km_akhir')
        try:
            km_total = max(0, int(km_akhir) - int(km_awal))
        except (TypeError, ValueError):
            km_total = 0
        rows.append({
            'date': _as_text(trip.get('trip_date')) or '',
            'nopol': trip.get('nopol') or '',
            'driver_name': trip.get('driver_name') or '',
            'display_id': trip.get('display_id') or '',
            'km_total': km_total,
            'stops': len(legs),
            'appointments': len(appt_ids),
            'checked_in': len(appt_ids & checked_ids),
        })

    rows.sort(key=lambda r: (r['date'], r['nopol'], r['driver_name']),
              reverse=True)
    return rows
