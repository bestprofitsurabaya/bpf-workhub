import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.appointment_conflicts import find_assignment_conflict, time_to_minutes  # noqa: E402


def test_jam_normal_dan_satu_digit():
    assert time_to_minutes('09:00') == 540
    assert time_to_minutes('9:00') == 540
    assert time_to_minutes(None) is None


def test_driver_bentrok_pada_jam_beririsan():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:30', 'driver_name': 'BUDI', 'nopol': None}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows)['kind'] == 'driver'


def test_nopol_bentrok_walau_driver_beda():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:30', 'driver_name': 'ANI', 'nopol': 'B 1 X'}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows)['kind'] == 'nopol'


def test_tanpa_visit_time_pakai_jam_sesi():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '2', 'visit_time': None, 'driver_name': 'BUDI', 'nopol': None}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '2', 'visit_time': '14:45', 'driver_name': 'BUDI', 'nopol': None, 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows) is not None


def test_tanggal_beda_tidak_bentrok():
    cand = {'id': 2, 'appointment_date': '2026-12-09', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X'}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows) is None
