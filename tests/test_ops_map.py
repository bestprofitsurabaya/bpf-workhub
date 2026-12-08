"""Unit Tests — payload peta operasional L1 (APP 2.0).

Murni: tidak menyentuh DB/Flask.
"""
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask, jsonify  # noqa: E402

from modules.ops_map import build_map_payload, build_route_history  # noqa: E402


def _appt(**extra):
    row = {
        'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08',
        'sesi': '1', 'visit_time': '09:00', 'route_order': 1,
        'nasabah_name': 'Nasabah A', 'alamat': 'Jl. Darmo 10',
        'lat': -7.25, 'lng': 112.75, 'status': 'assigned',
        'driver_name': 'BUDI', 'nopol': 'B 1 X', 'marketing_member': 'YUSIE',
    }
    row.update(extra)
    return row


APPOINTMENTS = [
    _appt(),
    _appt(id=2, display_id='APP-2', visit_time='10:30', route_order=2,
          lat=None, lng=None, nasabah_name='Nasabah B'),
    _appt(id=3, display_id='APP-3', status='scheduled',
          driver_name=None, nopol=None, nasabah_name='Nasabah C'),
]

CHECKINS = [
    {'appointment_id': 1, 'kind': 'arrive', 'lat': -7.25, 'lng': 112.75,
     'accuracy': 12, 'recorded_at': '2026-12-08 09:05:00', 'note': ''},
]

TRIPS = [
    {'id': 7, 'display_id': 'TRIP-7', 'driver_name': 'BUDI', 'nopol': 'B 1 X',
     'trip_date': '2026-12-08', 'jam_keberangkatan': '08:00',
     'jam_tiba': '16:00', 'km_awal': 100, 'km_akhir': 220,
     'status': 'pending'},
]

LEGS = [
    {'id': 1, 'trip_master_id': 7, 'no_urut': 1, 'lokasi_berangkat': 'Kantor',
     'pukul_berangkat': '08:00', 'km_berangkat': 100,
     'lokasi_tujuan': 'Nasabah A', 'pukul_tujuan': '09:00',
     'km_tujuan': 140, 'appointment_id': 1},
]


def test_build_map_mengelompokkan_per_driver_dan_nopol():
    payload = build_map_payload('2026-12-08', APPOINTMENTS, CHECKINS, TRIPS, LEGS)
    assert payload['date'] == '2026-12-08'
    assert len(payload['routes']) == 1
    route = payload['routes'][0]
    assert route['driver_name'] == 'BUDI'
    assert route['nopol'] == 'B 1 X'
    assert route['stops'][0]['display_id'] == 'APP-1'
    assert route['stops'][0]['checkins']['arrive']['lat'] == -7.25
    assert route['trip']['display_id'] == 'TRIP-7'
    assert route['legs'][0]['lokasi_tujuan'] == 'Nasabah A'


def test_appointment_tanpa_koordinat_tetap_masuk_payload():
    payload = build_map_payload('2026-12-08', APPOINTMENTS, CHECKINS, TRIPS, LEGS)
    stop = payload['routes'][0]['stops'][1]
    assert stop['display_id'] == 'APP-2'
    assert stop['lat'] is None
    assert stop['lng'] is None
    assert stop['checkins'] == {}


def test_appointment_scheduled_masuk_unassigned():
    payload = build_map_payload('2026-12-08', APPOINTMENTS, CHECKINS, TRIPS, LEGS)
    assert [a['display_id'] for a in payload['unassigned']] == ['APP-3']


def test_completed_tanpa_driver_tidak_masuk_unassigned():
    rows = APPOINTMENTS + [_appt(id=4, display_id='APP-4', status='completed',
                                 driver_name=None, nopol=None)]
    payload = build_map_payload('2026-12-08', rows, CHECKINS, TRIPS, LEGS)
    assert [a['display_id'] for a in payload['unassigned']] == ['APP-3']
    assert all(s['display_id'] != 'APP-4'
               for route in payload['routes'] for s in route['stops'])


def test_stop_diurutkan_berdasarkan_sesi_dan_jam():
    rows = [
        _appt(id=5, display_id='APP-5', sesi='2', visit_time='14:30',
              route_order=1),
        _appt(id=6, display_id='APP-6', sesi='1', visit_time='10:00',
              route_order=2),
        _appt(id=7, display_id='APP-7', sesi='1', visit_time='08:30',
              route_order=1),
    ]
    payload = build_map_payload('2026-12-08', rows, [], [], [])
    assert [s['display_id'] for s in payload['routes'][0]['stops']] == [
        'APP-7', 'APP-6', 'APP-5']


def test_filter_driver_dan_nopol():
    rows = APPOINTMENTS + [_appt(id=9, display_id='APP-9', driver_name='ANI',
                                 nopol='B 2 Y', status='assigned')]
    payload = build_map_payload('2026-12-08', rows, [], [], [],
                                driver='ani', nopol='B 2 Y')
    assert len(payload['routes']) == 1
    assert payload['routes'][0]['driver_name'] == 'ANI'


HISTORY_TRIPS = [
    {'id': 7, 'display_id': 'TRIP-7', 'driver_name': 'BUDI', 'nopol': 'B 1 X',
     'trip_date': '2026-12-08', 'km_awal': 100, 'km_akhir': 220},
]

HISTORY_DETAILS = [
    {'trip_master_id': 7, 'no_urut': 1, 'appointment_id': 1},
    {'trip_master_id': 7, 'no_urut': 2, 'appointment_id': 2},
    {'trip_master_id': 7, 'no_urut': 3, 'appointment_id': None},
]

HISTORY_CHECKINS = [
    {'appointment_id': 1, 'kind': 'arrive'},
    {'appointment_id': 2, 'kind': 'done'},
]


def test_route_history_menghitung_km_dan_stop():
    rows = build_route_history(HISTORY_TRIPS, HISTORY_DETAILS, HISTORY_CHECKINS)
    assert len(rows) == 1
    assert rows[0]['km_total'] == 120
    assert rows[0]['stops'] == 3
    assert rows[0]['checked_in'] == 2
    assert rows[0]['date'] == '2026-12-08'
    assert rows[0]['nopol'] == 'B 1 X'
    assert rows[0]['appointments'] == 2


def test_appointment_cancelled_tidak_masuk_peta():
    rows = [
        _appt(id=1, display_id='APP-1', status='cancelled'),
        _appt(id=2, display_id='APP-2', status='cancelled', driver_name=None,
              nopol=None),
        _appt(id=3, display_id='APP-3', status='assigned'),
    ]
    payload = build_map_payload('2026-12-08', rows, [], [], [])
    ids = [s['display_id'] for r in payload['routes'] for s in r['stops']]
    unassigned = [a['display_id'] for a in payload['unassigned']]
    assert ids == ['APP-3']
    assert unassigned == []


def test_route_history_kosong_tanpa_trip():
    assert build_route_history([], [], []) == []


def test_route_history_km_akhir_kosong_tidak_error():
    rows = build_route_history(
        [{'id': 1, 'nopol': 'B 1 X', 'driver_name': 'BUDI',
          'trip_date': '2026-12-08', 'km_awal': 100, 'km_akhir': None}],
        [], [])
    assert rows[0]['km_total'] == 0


def test_timedelta_db_json_safe_dan_urutan_jam_benar():
    """MariaDB mengembalikan TIME sebagai timedelta — payload harus aman JSON."""
    rows = [
        _appt(id=1, display_id='APP-A',
              visit_time=timedelta(hours=10, minutes=30), route_order=1),
        _appt(id=2, display_id='APP-B',
              visit_time=timedelta(hours=8, minutes=30), route_order=2),
        _appt(id=3, display_id='APP-C',
              visit_time=timedelta(hours=9, minutes=0), route_order=3),
    ]
    trips = [{
        'id': 7, 'display_id': 'TRIP-7', 'driver_name': 'BUDI',
        'nopol': 'B 1 X', 'trip_date': '2026-12-08',
        'jam_keberangkatan': timedelta(hours=8),
        'jam_tiba': timedelta(hours=16),
        'km_awal': 100, 'km_akhir': 220, 'status': 'pending',
    }]
    legs = [{
        'trip_master_id': 7, 'no_urut': 1,
        'lokasi_berangkat': 'Kantor',
        'pukul_berangkat': timedelta(hours=8),
        'lokasi_tujuan': 'Nasabah', 'pukul_tujuan': timedelta(hours=9, minutes=30),
        'appointment_id': 2,
    }]
    payload = build_map_payload('2026-12-08', rows, [], trips, legs)
    route = payload['routes'][0]
    assert [s['display_id'] for s in route['stops']] == [
        'APP-B', 'APP-C', 'APP-A']
    assert route['stops'][0]['visit_time'] == '08:30'
    assert route['trip']['jam_keberangkatan'] == '08:00'
    assert route['legs'][0]['pukul_tujuan'] == '09:30'

    app = Flask(__name__)
    with app.app_context():
        resp = jsonify(payload)
        assert resp.status_code == 200
        assert b'APP-B' in resp.get_data()
