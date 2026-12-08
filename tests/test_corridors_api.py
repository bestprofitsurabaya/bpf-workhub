"""Unit Tests — API master jalur koridor (APP 2.0).

DB di-fake (monkeypatch get_db_connection pada modul routes) — pola sama
dengan test_appointments_history.py — tidak butuh MariaDB.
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
        self.lastrowid = 11

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))
        self.last = (sql, params or ())

    def fetchall(self):
        sql = self.last[0]
        if 'route_corridor_aliases' in sql:
            return self.db.get('aliases', [])
        if 'route_corridors' in sql:
            return self.db.get('corridors', [])
        return []

    def fetchone(self):
        sql = self.last[0]
        if 'route_corridors' in sql:
            return self.db.get('one')
        return None

    def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.cursors = []

    def cursor(self, dictionary=True):
        c = FakeCursor(self.db)
        self.cursors.append(c)
        return c

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


def _client(monkeypatch, db, role='marketing', username='marketing_yusie_sby'):
    import modules.routes_corridors as rc
    conn = FakeConn(db)
    monkeypatch.setattr(rc, 'get_db_connection', lambda: conn)
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    rc.register_corridor_routes(app)
    client = app.test_client()
    with client.session_transaction() as s:
        s['user_role'] = role
        s['user_name'] = username
        s['branch_code'] = 'SBY'
    return client, conn


def test_get_corridors_mengembalikan_daftar(monkeypatch):
    db = {
        'corridors': [{'id': 1, 'name': 'Perak', 'is_active': 1}],
        'aliases': [{'corridor_id': 1, 'alias': 'perak barat'}],
    }
    client, _ = _client(monkeypatch, db)
    r = client.get('/api/corridors')
    assert r.status_code == 200, r.get_json()
    data = r.get_json()['data']
    assert data[0]['name'] == 'Perak'
    assert data[0]['aliases'] == ['perak barat']


def test_marketing_tidak_boleh_tambah_corridor(monkeypatch):
    client, _ = _client(monkeypatch, {'corridors': [], 'aliases': []})
    r = client.post('/api/corridors', json={'name': 'Baru'})
    assert r.status_code == 403


def test_resolve_alias(monkeypatch):
    db = {'corridors': [{'id': 3, 'name': 'Kenjeran', 'is_active': 1}], 'aliases': []}
    client, _ = _client(monkeypatch, db)
    r = client.get('/api/corridors/resolve?q=KENJERAN')
    assert r.status_code == 200, r.get_json()
    assert r.get_json()['corridor']['id'] == 3
