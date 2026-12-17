"""Tes flag status MFA admin-disabled pada payload auth SPA (v2.149.0)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from flask import Flask

import modules.mfa as core
import modules.routes_mfa as routes_mfa
import modules.routes_spa as routes_spa
from modules.pin_security import hash_pin
from modules.routes_mfa import register_mfa_routes
from modules.routes_spa import register_spa_routes


def _policy(policy='optional'):
    return {
        'policy': policy,
        'required_roles': [],
        'grace_days': 0,
        'enforced_at': None,
        'ok': True,
    }


def _user(username='ga_sby', role='ga', branch='SBY', enrolled=True,
          override='disabled', secret=None):
    return {
        'id': 7,
        'username': username,
        'full_name': 'GA Surabaya',
        'role': role,
        'branch_code': branch,
        'is_active': 1,
        'pin': hash_pin('123456'),
        'mfa_enabled': 1 if enrolled else 0,
        'mfa_secret': (core.encrypt_secret(secret) if secret else
                       ('x' if enrolled else None)),
        'mfa_enrolled_at': None,
        'mfa_last_step': None,
        'mfa_override': override,
        'mfa_override_at': None,
        'mfa_override_by': None,
    }


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self.rows = []
        self.rowcount = 1

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        s = ' '.join(str(sql).split())
        self.rows = []
        self.rowcount = 1
        if not s.startswith('SELECT') or 'FROM users' not in s:
            return
        if 'SELECT mfa_enabled, mfa_secret, mfa_override' in s:
            username = (params or [None])[0]
            if self.conn.user and self.conn.user.get('username') == username:
                self.rows = [{k: self.conn.user.get(k) for k in
                              ('mfa_enabled', 'mfa_secret', 'mfa_override')}]
            return
        if 'WHERE username=%s' in s:
            username = (params or [None])[0]
            if (self.conn.user
                    and self.conn.user.get('username') == username
                    and self.conn.user.get('is_active')):
                self.rows = [dict(self.conn.user)]

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)

    def close(self):
        pass


class FakeConn:
    def __init__(self, user=None):
        self.user = user
        self.executed = []
        self.committed = False

    def cursor(self, dictionary=False):
        return FakeCursor(self)

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

    def close(self):
        pass


def _session(client, user):
    with client.session_transaction() as s:
        s['user_role'] = user['role']
        s['user_name'] = user['username']
        s['full_name'] = user['full_name']
        s['branch_code'] = user['branch_code']
        s['branch_name'] = 'Surabaya'


@pytest.fixture
def app(monkeypatch):
    a = Flask(__name__)
    a.secret_key = 'test-secret'
    register_spa_routes(a)
    register_mfa_routes(a)
    monkeypatch.setattr(routes_mfa, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(routes_mfa, 'mfa_rate_check', lambda *a, **k: (True, 0))
    monkeypatch.setattr(routes_mfa, 'mfa_fail', lambda *a, **k: (False, 0))
    monkeypatch.setattr(routes_mfa, 'mfa_success', lambda *a, **k: None)
    monkeypatch.setattr(routes_mfa, '_post_login_sync', lambda user: None)
    monkeypatch.setattr(routes_spa, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(routes_spa, 'login_rate_check', lambda *a, **k: (True, 0))
    monkeypatch.setattr(routes_spa, 'login_success', lambda *a, **k: None)
    monkeypatch.setattr(routes_spa, 'login_fail', lambda *a, **k: None)
    monkeypatch.setattr(routes_spa, '_client_ip', lambda: '127.0.0.1')
    import modules.branch_manager as bm
    monkeypatch.setattr(bm, 'get_branch', lambda code: {
        'code': code or 'SBY', 'name': 'Surabaya', 'is_active': True,
    })
    return a


@pytest.fixture
def client(app):
    return app.test_client()


def test_auth_me_override_disabled_policy_optional(client, monkeypatch):
    secret = core.generate_secret()
    user = _user(enrolled=True, override='disabled', secret=secret)
    conn = FakeConn(user)
    monkeypatch.setattr(routes_spa, 'get_master_connection', lambda: conn)
    monkeypatch.setattr(core, 'policy_from_db', lambda *a, **k: _policy('optional'))
    _session(client, user)

    r = client.get('/api/auth/me')
    assert r.status_code == 200
    d = r.get_json()
    assert d['authenticated'] is True
    assert d['user']['mfa_disabled_by_admin'] is True
    assert d['user']['mfa_override'] == 'disabled'
    assert d['user']['mfa_enrolled'] is True
    assert secret not in repr(d)


def test_auth_me_policy_off_menyembunyikan_flag(client, monkeypatch):
    user = _user(enrolled=True, override='disabled')
    conn = FakeConn(user)
    monkeypatch.setattr(routes_spa, 'get_master_connection', lambda: conn)
    monkeypatch.setattr(core, 'policy_from_db', lambda *a, **k: _policy('off'))
    _session(client, user)

    r = client.get('/api/auth/me')
    assert r.status_code == 200
    d = r.get_json()
    assert d['user']['mfa_disabled_by_admin'] is False
    assert d['user']['mfa_override'] == 'disabled'
    assert d['user']['mfa_enrolled'] is True


def test_login_langsung_override_disabled_membawa_flag(client, monkeypatch):
    user = _user(enrolled=True, override='disabled')
    conn = FakeConn(user)
    monkeypatch.setattr(routes_spa, 'get_master_connection', lambda: conn)
    monkeypatch.setattr(core, 'policy_from_db', lambda *a, **k: _policy('optional'))

    r = client.post('/api/auth/login',
                    json={'username': user['username'], 'pin': '123456'})
    assert r.status_code == 200, r.get_json()
    d = r.get_json()
    assert d['status'] == 'success'
    flags = d['user']
    assert flags['mfa_disabled_by_admin'] is True
    assert flags['mfa_override'] == 'disabled'
    assert flags['mfa_enrolled'] is True


def test_login_payload_override_required_dan_disabled(app, monkeypatch):
    monkeypatch.setattr(core, 'policy_from_db', lambda *a, **k: _policy('optional'))
    secret = core.generate_secret()

    with app.test_request_context('/'):
        required_user = _user(enrolled=True, override='required', secret=secret)
        payload = routes_mfa._login_payload(required_user, 'SBY', 'Surabaya')
        assert payload['user']['mfa_disabled_by_admin'] is False
        assert payload['user']['mfa_override'] == 'required'
        assert payload['user']['mfa_enrolled'] is True
        assert secret not in repr(payload)

    with app.test_request_context('/'):
        disabled_user = _user(enrolled=True, override='disabled', secret=secret)
        payload = routes_mfa._login_payload(disabled_user, 'SBY', 'Surabaya')
        assert payload['user']['mfa_disabled_by_admin'] is True
        assert payload['user']['mfa_override'] == 'disabled'
        assert payload['user']['mfa_enrolled'] is True

    with app.test_request_context('/'):
        no_secret = _user(enrolled=True, override='required')
        no_secret['mfa_secret'] = None
        payload = routes_mfa._login_payload(no_secret, 'SBY', 'Surabaya')
        assert payload['user']['mfa_enrolled'] is False


def test_auth_me_db_gagal_default_flag_tanpa_500(client, monkeypatch):
    user = _user(enrolled=True, override='disabled')

    def broken_conn():
        raise RuntimeError('DB down')

    monkeypatch.setattr(routes_spa, 'get_master_connection', broken_conn)
    _session(client, user)

    r = client.get('/api/auth/me')
    assert r.status_code == 200
    d = r.get_json()
    assert d['authenticated'] is True
    assert d['user']['mfa_disabled_by_admin'] is False
    assert d['user']['mfa_override'] == 'inherit'
    assert d['user']['mfa_enrolled'] is False
