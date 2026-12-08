"""Unit Tests — appointment menerima corridor_id (APP 2.0).

DB di-fake; helper yang menyentuh DB/geocoder di-monkeypatch agar tes
tidak butuh MariaDB maupun jaringan.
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
        self.rowcount = 0
        self.lastrowid = 31

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))
        self.last = (sql, params or ())
        if sql.lstrip().upper().startswith('INSERT'):
            self.rowcount = 1

    def fetchone(self):
        sql = self.last[0]
        params = self.last[1]
        if 'route_corridors' in sql:
            if params and params[0] in self.db.get('corridor_ids', set()):
                return {'id': params[0]}
            return None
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


def _client(monkeypatch, db):
    import modules.routes_appointments as ra
    conn = FakeConn(db)
    monkeypatch.setattr(ra, 'get_db_connection', lambda: conn)
    monkeypatch.setattr(ra, '_user_team_name', lambda u: '')
    monkeypatch.setattr(ra, 'get_or_create_team', lambda t: None)
    monkeypatch.setattr(ra, 'register_marketing_member', lambda t, m: None)
    monkeypatch.setattr(ra, 'generate_appointment_display_id', lambda c: 'APP-TEST')
    monkeypatch.setattr(ra, 'geocode_address', lambda a: (None, None))
    monkeypatch.setattr(ra, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(ra, 'emit_event', lambda *a, **k: None)

    app = Flask(__name__)
    app.secret_key = 'test-secret'
    ra.register_appointment_routes(app)
    client = app.test_client()
    with client.session_transaction() as s:
        s['user_role'] = 'marketing'
        s['user_name'] = 'marketing_yusie_sby'
        s['full_name'] = 'Marketing Yusie'
        s['branch_code'] = 'SBY'
    return client, conn


def _payload(**extra):
    body = {
        'nasabah_name': 'Nasabah A',
        'alamat': 'Jl. Darmo 10',
        'sesi': '1',
        'appointment_date': '2026-12-09',
        'marketing_member': 'Yusie',
    }
    body.update(extra)
    return body


def _insert_sql(conn):
    for cur in conn.cursors:
        for sql, params in cur.log:
            if sql.lstrip().upper().startswith('INSERT INTO APPOINTMENTS'):
                return sql, params
    return '', ()


def test_create_menyimpan_corridor_id(monkeypatch):
    client, conn = _client(monkeypatch, {'corridor_ids': {7}})
    r = client.post('/api/appointments', json=_payload(corridor_id=7))
    assert r.status_code == 200, r.get_json()
    sql, params = _insert_sql(conn)
    assert 'corridor_id' in sql
    assert 7 in params


def test_create_corridor_tidak_dikenal_ditolak(monkeypatch):
    client, conn = _client(monkeypatch, {'corridor_ids': {7}})
    r = client.post('/api/appointments', json=_payload(corridor_id=9999))
    assert r.status_code == 400, r.get_json()
    assert 'Jalur tidak valid' in r.get_json()['msg']
    sql, _ = _insert_sql(conn)
    assert sql == ''


def test_create_menerima_body_list_langsung(monkeypatch):
    """Kontrak lama: sebagian klien mengirim array polos, bukan {appointments}."""
    client, conn = _client(monkeypatch, {'corridor_ids': set()})
    r = client.post('/api/appointments', json=[_payload()])
    assert r.status_code == 200, r.get_json()
    sql, _ = _insert_sql(conn)
    assert sql != ''
