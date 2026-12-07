"""Guard backend untuk panel /system (Fase 2 UX).

Panel sistem (Demo, Registri Dokumen, Deploy) sebelumnya hanya `admin` tanpa
pembeda HO/cabang. Setelah /settings dan /system dipisah:

- Demo & Registri Dokumen: Admin Pusat (HO) saja.
- Deploy: Admin Pusat + role IT (read-only).

Admin cabang harus mendapat 403 dari backend, bukan hanya disembunyikan di UI.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask  # noqa: E402

import modules.deploy_guard as dg  # noqa: E402
import modules.routes_api_master as rm  # noqa: E402
import modules.routes_documents as rd  # noqa: E402
import modules.security as sec  # noqa: E402


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.log = []

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))

    def fetchone(self):
        if self.rows:
            return self.rows[0]
        return {'c': 0, 'config_value': 'false'}

    def fetchall(self):
        return self.rows

    def close(self):
        pass


class FakeConn:
    def __init__(self, rows=None):
        self.cur = FakeCursor(rows)

    def cursor(self, dictionary=True):
        return self.cur

    def commit(self):
        pass

    def close(self):
        pass


def _client(register, role, username):
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    register(app)
    c = app.test_client()
    with c.session_transaction() as s:
        s['user_role'] = role
        s['user_name'] = username
        s['full_name'] = 'Uji Guard'
    return c


# ================================================================
# Data Demo
# ================================================================
class TestDemoGuards:
    def test_admin_cabang_ditolak_status(self):
        c = _client(rm.register_master_api, 'admin', 'admin_sby')
        assert c.get('/api/demo/status').status_code == 403

    def test_admin_cabang_ditolak_seed_dan_clean(self):
        c = _client(rm.register_master_api, 'admin', 'admin_sby')
        assert c.post('/api/demo/seed', json={'scope': 'all'}).status_code == 403
        assert c.post('/api/demo/clean', json={'scope': 'all'}).status_code == 403

    def test_it_ditolak(self):
        c = _client(rm.register_master_api, 'it_sby', 'it_sby')
        assert c.get('/api/demo/status').status_code == 403

    def test_admin_pusat_boleh_status(self, monkeypatch):
        monkeypatch.setattr(rm, 'get_db_connection', lambda: FakeConn())
        c = _client(rm.register_master_api, 'admin', 'admin')
        r = c.get('/api/demo/status')
        assert r.status_code == 200


# ================================================================
# Registri Dokumen
# ================================================================
class TestDocumentGuards:
    def test_admin_cabang_ditolak(self):
        c = _client(rd.register_document_routes, 'admin', 'admin_sby')
        assert c.get('/api/admin/documents').status_code == 403

    def test_admin_pusat_boleh(self, monkeypatch):
        import modules.config as cfg
        monkeypatch.setattr(cfg, 'get_master_connection', lambda: FakeConn(rows=[]))
        c = _client(rd.register_document_routes, 'admin', 'admin')
        r = c.get('/api/admin/documents')
        assert r.status_code == 200
        assert r.get_json()['count'] == 0


# ================================================================
# Status Deploy
# ================================================================
class TestDeployGuards:
    def test_admin_cabang_ditolak(self):
        c = _client(sec.register_health_routes, 'admin', 'admin_sby')
        assert c.get('/api/admin/deploy-status').status_code == 403

    def test_admin_pusat_boleh(self, monkeypatch):
        monkeypatch.setattr(dg, 'status_dict', lambda: {'mode': 'strict'})
        c = _client(sec.register_health_routes, 'admin', 'admin')
        r = c.get('/api/admin/deploy-status')
        assert r.status_code == 200
        assert r.get_json()['mode'] == 'strict'

    def test_it_boleh_read_only(self, monkeypatch):
        monkeypatch.setattr(dg, 'status_dict', lambda: {'mode': 'strict'})
        c = _client(sec.register_health_routes, 'it_sby', 'it_sby')
        r = c.get('/api/admin/deploy-status')
        assert r.status_code == 200
