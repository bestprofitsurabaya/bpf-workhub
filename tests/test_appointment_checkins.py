"""Unit Tests — check-in driver (arrive) + check-in done di driver-complete.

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
        if 'from appointments where id' in self.last[0].lower():
            return self.db.get('appt')
        return None

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.cursors = []
        self.committed = False

    def cursor(self, dictionary=True):
        c = FakeCursor(self.db)
        self.cursors.append(c)
        return c

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

    def close(self):
        pass


def _appt(**extra):
    row = {
        'id': 2, 'display_id': 'APP-2', 'marketing_username': 'marketing_yusie_sby',
        'nasabah_name': 'Nasabah B', 'appointment_date': '2026-12-08',
        'sesi': '1', 'visit_time': '09:30', 'status': 'assigned',
        'driver_name': 'BUDI', 'nopol': 'B 1 X', 'team_name': '',
    }
    row.update(extra)
    return row


def _client(monkeypatch, db, driver='BUDI', extra_routes=None):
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
    if extra_routes:
        extra_routes(app)
    client = app.test_client()
    with client.session_transaction() as s:
        s['user_role'] = 'driver'
        s['user_name'] = driver
        s['full_name'] = driver
        s['branch_code'] = 'SBY'
    return client, conn


def _inserts(conn):
    out = []
    for cur in conn.cursors:
        for sql, params in cur.log:
            if sql.lstrip().upper().startswith('INSERT INTO APPOINTMENT_CHECKINS'):
                out.append((sql, params))
    return out


def test_checkin_driver_lain_403(monkeypatch):
    db = {'appt': _appt(driver_name='ANI')}
    client, conn = _client(monkeypatch, db, driver='BUDI')
    r = client.post('/api/appointments/2/checkin', json={'kind': 'arrive', 'lat': -7.25, 'lng': 112.75})
    assert r.status_code == 403, r.get_json()
    assert _inserts(conn) == []


def test_checkin_arrive_idempoten(monkeypatch):
    db = {'appt': _appt()}
    client, conn = _client(monkeypatch, db, driver='BUDI')
    for _ in range(2):
        r = client.post('/api/appointments/2/checkin',
                        json={'kind': 'arrive', 'lat': -7.25, 'lng': 112.75, 'accuracy': 12})
        assert r.status_code == 200, r.get_json()
    inserts = _inserts(conn)
    assert len(inserts) == 2
    assert all('ON DUPLICATE KEY UPDATE' in sql.upper() for sql, _ in inserts)
    assert inserts[0][1][2] == 'arrive'


def test_driver_complete_mencatat_checkin_done(monkeypatch):
    db = {'appt': _appt()}
    client, conn = _client(monkeypatch, db, driver='BUDI')
    r = client.post('/api/appointments/driver-complete/2', data={
        'result': 'ditemui', 'note': 'Lancar',
        'gps_lat': '-7.25', 'gps_lon': '112.75', 'gps_accuracy': '10',
    })
    assert r.status_code == 200, r.get_json()
    inserts = _inserts(conn)
    assert len(inserts) == 1
    sql, params = inserts[0]
    assert 'ON DUPLICATE KEY UPDATE' in sql.upper()
    assert 'done' in params
    assert -7.25 in params
