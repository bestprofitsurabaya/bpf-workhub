"""Unit Tests — assign driver + kendaraan dengan cek bentrok (APP 2.0).

DB di-fake; notifikasi/realtime/audit di-monkeypatch.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.log = []
        self.last = ('', ())
        self.rowcount = 1
        self.lastrowid = 1

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))
        self.last = (sql, params or ())

    def fetchone(self):
        sql = self.last[0]
        low = sql.lower()
        if 'from drivers' in low:
            return {'name': self.last[1][0]}
        if 'from vehicles' in low:
            nopol = self.last[1][0]
            if nopol in self.db.get('nopol_valid', set()):
                return {'nopol': nopol}
            return None
        if 'from route_corridors' in low:
            return None
        if 'from appointments where id' in low:
            return self.db.get('appt')
        return None

    def fetchall(self):
        sql = self.last[0].lower()
        if 'from appointments' in sql and 'appointment_date' in sql:
            return self.db.get('day_rows', [])
        if 'from vehicles' in sql:
            return self.db.get('vehicles', [])
        return []

    def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.cursors = []
        self.committed = False
        self.rolled_back = False

    def cursor(self, dictionary=True):
        c = FakeCursor(self.db)
        self.cursors.append(c)
        return c

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


def _client(monkeypatch, db, role='chief_driver'):
    import modules.routes_appointments as ra
    import modules.notifications as notif
    conn = FakeConn(db)
    monkeypatch.setattr(ra, 'get_db_connection', lambda: conn)
    monkeypatch.setattr(ra, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(ra, 'emit_event', lambda *a, **k: None)
    monkeypatch.setattr(notif, 'push_marketing_notification', lambda *a, **k: None)
    monkeypatch.setattr(notif, 'push_driver_notification', lambda *a, **k: None)

    app = Flask(__name__)
    app.secret_key = 'test-secret'
    ra.register_appointment_routes(app)
    client = app.test_client()
    with client.session_transaction() as s:
        s['user_role'] = role
        s['user_name'] = 'chief_sby'
        s['full_name'] = 'Chief Driver'
        s['branch_code'] = 'SBY'
    return client, conn


def _updates(conn):
    out = []
    for cur in conn.cursors:
        for sql, params in cur.log:
            if sql.lstrip().upper().startswith('UPDATE APPOINTMENTS'):
                out.append((sql, params))
    return out


def _base_db(**extra):
    db = {
        'appt': {
            'id': 2, 'display_id': 'APP-2', 'marketing_username': 'marketing_yusie_sby',
            'marketing_name': 'Marketing Yusie', 'nasabah_name': 'Nasabah B',
            'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:30',
            'status': 'scheduled', 'driver_name': None, 'nopol': None,
            'driver_note': '', 'team_name': '',
        },
        'day_rows': [{
            'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08',
            'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI',
            'nopol': 'B 1 X', 'status': 'assigned',
        }],
        'nopol_valid': {'B 1 X'},
    }
    db.update(extra)
    return db


def test_assign_bentrok_ditolak_tanpa_update(monkeypatch):
    client, conn = _client(monkeypatch, _base_db())
    r = client.post('/api/appointments/2/assign', json={'driver_name': 'BUDI'})
    assert r.status_code == 409, r.get_json()
    assert 'Bentrok' in r.get_json()['msg']
    assert _updates(conn) == []


def test_assign_sukses_menyimpan_nopol_dan_assigned_at(monkeypatch):
    db = _base_db(day_rows=[])
    client, conn = _client(monkeypatch, db)
    r = client.post('/api/appointments/2/assign',
                    json={'driver_name': 'ANI', 'nopol': 'B 1 X'})
    assert r.status_code == 200, r.get_json()
    updates = _updates(conn)
    assert updates, 'UPDATE appointments tidak dijalankan'
    sql, params = updates[-1]
    assert 'nopol=%s' in sql
    assert 'assigned_at=NOW()' in sql
    assert 'B 1 X' in params


def test_reassign_tanpa_nopol_mempertahankan_kendaraan(monkeypatch):
    db = _base_db(day_rows=[])
    db['appt']['nopol'] = 'B 1 X'
    client, conn = _client(monkeypatch, db)
    r = client.post('/api/appointments/2/assign', json={'driver_name': 'ANI'})
    assert r.status_code == 200, r.get_json()
    sql, _ = _updates(conn)[-1]
    assert 'nopol=' not in sql
    assert 'assigned_at=NOW()' in sql
