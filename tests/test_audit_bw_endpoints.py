"""Regresi audit v2.150.0 — endpoint konfigurasi & oracle NIK (BW-02/03/08).

- Webhook config GET tidak pernah mengirim secret plaintext; reveal/rotate
  butuh HO + step-up.
- sheet-urls POST & test-url butuh HO + step-up; URL internal ditolak 400.
- check-nik FirstWork dibatasi kuota per-NIK lintas IP.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask
import pytest

from modules import helpers as hp
from modules import routes_first_work as fw
from modules import routes_receptionist as rr

SECRET = 'rahasia-webhook-panjang-sekali-1234567890'


class _CfgCursor:
    def __init__(self, conn):
        self.conn = conn
        self._row = None

    def execute(self, sql, params=None):
        up = ' '.join(str(sql).upper().split())
        self.conn.statements.append((str(sql), params))
        if up.startswith('SELECT CONFIG_VALUE FROM SYSTEM_CONFIG'):
            key = params[0] if params else ''
            val = self.conn.config.get(key)
            self._row = {'config_value': val} if val is not None else None
        elif 'INSERT INTO SYSTEM_CONFIG' in up:
            key, val = params[0], params[1]
            self.conn.config[key] = val
            self._row = None
        else:
            self._row = None

    def fetchone(self):
        return self._row

    def fetchall(self):
        return []

    def close(self):
        pass


class _CfgConn:
    def __init__(self, config=None):
        self.config = dict(config or {})
        self.statements = []
        self.commits = 0
        self.closed = False

    def cursor(self, dictionary=False):
        return _CfgCursor(self)

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def _app(monkeypatch, conn, username='admin', grant=False):
    monkeypatch.setattr(rr, 'get_db_connection', lambda *a, **k: conn)
    monkeypatch.setattr(rr, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(rr, 'client_ip', lambda: '203.0.113.10')
    import modules.config as mc
    monkeypatch.setattr(mc, 'get_master_connection', lambda *a, **k: None)
    app = Flask(__name__)
    app.secret_key = 'test'
    rr.register_receptionist_routes(app)
    client = app.test_client()
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = username
        s['full_name'] = 'Admin Sesi' if username == 'admin' else username
        if grant:
            s['stepup_until'] = time.time() + 600
    return client


class TestWebhookConfig:
    def test_get_tidak_mengirim_secret_plaintext(self, monkeypatch):
        conn = _CfgConn({rr.WEBHOOK_SECRET_CONFIG_KEY: SECRET})
        client = _app(monkeypatch, conn)
        r = client.get('/api/receptionist/webhook-config')
        assert r.status_code == 200
        data = r.get_json()
        assert data['secret'] == ''
        assert data['has_secret'] is True
        assert data['secret_masked'].endswith(SECRET[-4:])
        assert SECRET not in r.get_data(as_text=True)

    def test_reveal_wajib_stepup(self, monkeypatch):
        conn = _CfgConn({rr.WEBHOOK_SECRET_CONFIG_KEY: SECRET})
        client = _app(monkeypatch, conn)
        r = client.post('/api/receptionist/webhook-config/reveal')
        assert r.status_code == 428
        assert r.get_json()['code'] == 'STEPUP_REQUIRED'
        assert SECRET not in r.get_data(as_text=True)

    def test_reveal_dengan_grant_ho_mengembalikan_secret(self, monkeypatch):
        conn = _CfgConn({rr.WEBHOOK_SECRET_CONFIG_KEY: SECRET})
        client = _app(monkeypatch, conn, grant=True)
        r = client.post('/api/receptionist/webhook-config/reveal')
        assert r.status_code == 200
        assert r.get_json()['secret'] == SECRET

    def test_rotate_wajib_stepup_dan_mengganti_secret(self, monkeypatch):
        conn = _CfgConn({rr.WEBHOOK_SECRET_CONFIG_KEY: SECRET})
        c_no = _app(monkeypatch, conn)
        assert c_no.post('/api/receptionist/webhook-config').status_code == 428
        assert conn.config[rr.WEBHOOK_SECRET_CONFIG_KEY] == SECRET

        c_yes = _app(monkeypatch, conn, grant=True)
        r = c_yes.post('/api/receptionist/webhook-config')
        assert r.status_code == 200
        new_secret = r.get_json()['secret']
        assert new_secret and new_secret != SECRET
        assert conn.config[rr.WEBHOOK_SECRET_CONFIG_KEY] == new_secret

    def test_admin_cabang_ditolak_semua_endpoint_konfigurasi(self, monkeypatch):
        conn = _CfgConn({rr.WEBHOOK_SECRET_CONFIG_KEY: SECRET})
        client = _app(monkeypatch, conn, username='admin_sby', grant=True)
        assert client.get('/api/receptionist/webhook-config').status_code == 403
        assert client.post('/api/receptionist/webhook-config/reveal').status_code == 403
        assert client.post('/api/receptionist/webhook-config').status_code == 403
        assert client.get('/api/receptionist/sheet-urls').status_code == 403
        assert client.post('/api/receptionist/sheet-urls',
                           json={'applicants': 'https://example.com/x'}).status_code == 403
        assert client.post('/api/receptionist/test-url',
                           json={'url': 'https://example.com/x'}).status_code == 403


class TestSheetUrlHardening:
    def test_post_sheet_url_wajib_stepup(self, monkeypatch):
        conn = _CfgConn()
        client = _app(monkeypatch, conn)
        r = client.post('/api/receptionist/sheet-urls',
                        json={'applicants': 'https://example.com/sheet.csv'})
        assert r.status_code == 428

    def test_post_sheet_url_menolak_host_internal(self, monkeypatch):
        conn = _CfgConn()
        client = _app(monkeypatch, conn, grant=True)
        monkeypatch.setattr(rr, '_check_public_url',
                            lambda url: (_ for _ in ()).throw(
                                ValueError('URL ke host internal tidak diizinkan')))
        r = client.post('/api/receptionist/sheet-urls',
                        json={'applicants': 'http://127.0.0.1/rahasia'})
        assert r.status_code == 400
        assert 'internal' in r.get_json()['msg'].lower()
        assert not any('INSERT INTO system_config' in sql.upper()
                       for sql, _ in conn.statements)

    def test_post_sheet_url_valid_dengan_grant(self, monkeypatch):
        conn = _CfgConn()
        client = _app(monkeypatch, conn, grant=True)
        monkeypatch.setattr(rr, '_check_public_url', lambda url: None)
        r = client.post('/api/receptionist/sheet-urls',
                        json={'applicants': 'https://example.com/sheet.csv'})
        assert r.status_code == 200
        assert conn.config[rr.SHEET_URL_KEYS['applicants']] == 'https://example.com/sheet.csv'

    def test_test_url_wajib_stepup(self, monkeypatch):
        conn = _CfgConn()
        client = _app(monkeypatch, conn)
        r = client.post('/api/receptionist/test-url',
                        json={'url': 'https://example.com/sheet.csv'})
        assert r.status_code == 428

    def test_test_url_valueerror_jadi_400(self, monkeypatch):
        conn = _CfgConn()
        client = _app(monkeypatch, conn, grant=True)
        monkeypatch.setattr(rr, '_fetch_sheet_rows',
                            lambda url: (_ for _ in ()).throw(
                                ValueError('URL ke IP private/internal tidak diizinkan')))
        r = client.post('/api/receptionist/test-url',
                        json={'url': 'http://10.0.0.5/x'})
        assert r.status_code == 400
        assert 'private' in r.get_json()['detail'].lower()


class TestCheckNikQuota:
    def _conn_for_check_nik(self):
        class Cursor:
            def execute(self, sql, params=None):
                self.sql = sql
            def fetchone(self):
                return (0,)
            def close(self):
                pass

        class Conn:
            def cursor(self, *a, **k):
                return Cursor()
            def close(self):
                pass

        return Conn()

    def test_kuota_per_nik_lintas_ip(self, monkeypatch):
        monkeypatch.setattr(hp, '_get_redis', lambda: None)
        hp._counter_mem.clear()
        n = {'calls': 0}

        def _get_conn():
            n['calls'] += 1
            return self._conn_for_check_nik()

        monkeypatch.setattr(fw, 'get_master_connection', _get_conn)
        app = Flask(__name__)
        app.secret_key = 'test'
        fw.register_first_work_routes(app)
        c = app.test_client()
        nik = '3578010101900001'
        for i in range(5):
            r = c.get('/api/first-work/check-nik',
                      query_string={'nik': nik},
                      headers={'X-Real-IP': f'203.0.113.{i + 1}'})
            assert r.status_code == 200, (i, r.status_code, r.get_json())
        r = c.get('/api/first-work/check-nik', query_string={'nik': nik},
                  headers={'X-Real-IP': '203.0.113.99'})
        assert r.status_code == 429
        assert r.headers['Cache-Control'] == 'no-store'

    def test_nik_placeholder_ditolak_tanpa_db(self, monkeypatch):
        monkeypatch.setattr(hp, '_get_redis', lambda: None)
        hp._counter_mem.clear()

        def _boom():
            raise AssertionError('DB tidak boleh disentuh untuk NIK placeholder')

        monkeypatch.setattr(fw, 'get_master_connection', _boom)
        app = Flask(__name__)
        app.secret_key = 'test'
        fw.register_first_work_routes(app)
        c = app.test_client()
        r = c.get('/api/first-work/check-nik',
                  query_string={'nik': '1111111111111111'},
                  headers={'X-Real-IP': '203.0.113.5'})
        assert r.status_code == 200
        assert r.get_json() == {'status': 'success', 'valid': False, 'exists': False}
