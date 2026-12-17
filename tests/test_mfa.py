"""Unit test — MFA TOTP (v2.112.0).

Mencakup:
- vektor uji RFC 6238 (SHA1, 6 digit) → kompatibel Microsoft/Google Authenticator
- enkripsi rahasia (encrypt-then-MAC) & deteksi tamper
- anti-replay (`mfa_last_step`)
- kode pemulihan sekali pakai
- logika kebijakan: off / optional / required_roles + masa tenggang
- endpoint login dua langkah (verify, enroll) & validasi admin

Jalankan:
    python3 -m pytest tests/test_mfa.py -v
"""
import sys
import os
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from flask import Flask

import modules.mfa as core
import modules.routes_mfa as routes_mfa
from modules.routes_mfa import register_mfa_routes

# RFC 6238 lampiran B — rahasia ASCII "12345678901234567890" dalam base32.
RFC_SECRET = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'


# ---------------------------------------------------------------------------
# TOTP inti
# ---------------------------------------------------------------------------
def test_totp_rfc6238_vectors_6_digit():
    # Nilai RFC 8 digit dipotong 6 digit terakhir (DIGITS=6).
    vectors = {
        59: '287082',
        1111111109: '081804',
        1111111111: '050471',
        1234567890: '005924',
        2000000000: '279037',
        20000000000: '353130',
    }
    for at, expected in vectors.items():
        assert core.totp_now(RFC_SECRET, at=at) == expected


def test_generate_secret_base32_dan_unik():
    a, b = core.generate_secret(), core.generate_secret()
    assert a != b
    assert len(a) >= 32
    assert '=' not in a
    assert core.totp_now(a).isdigit()


def test_match_step_window_dan_replay():
    now = 1111111111
    step = now // 30
    assert core.match_step(RFC_SECRET, '050471', at=now) == step
    # Kode sama tidak boleh dipakai dua kali.
    assert core.match_step(RFC_SECRET, '050471', at=now, last_step=step) is None
    # Window ±1: kode step sebelumnya masih diterima bila belum dipakai.
    prev_code = core.totp_now(RFC_SECRET, at=now - 30)
    assert core.match_step(RFC_SECRET, prev_code, at=now) == step - 1
    # Format salah ditolak.
    assert core.match_step(RFC_SECRET, 'abcdef', at=now) is None
    assert core.match_step(RFC_SECRET, '12345', at=now) is None
    assert core.match_step('', '123456', at=now) is None


def test_otpauth_uri_kompatibel_authenticator():
    uri = core.otpauth_uri('JBSWY3DPEHPK3PXP', 'finance_smg')
    assert uri.startswith('otpauth://totp/')
    assert 'secret=JBSWY3DPEHPK3PXP' in uri
    assert 'algorithm=SHA1' in uri
    assert 'digits=6' in uri
    assert 'period=30' in uri
    assert 'issuer=BPF%20WorkHub' in uri


# ---------------------------------------------------------------------------
# Enkripsi rahasia
# ---------------------------------------------------------------------------
def test_encrypt_decrypt_roundtrip():
    secret = core.generate_secret()
    blob = core.encrypt_secret(secret)
    assert blob and secret not in blob
    assert core.decrypt_secret(blob) == secret


def test_decrypt_menolak_tamper_dan_sampah():
    blob = core.encrypt_secret('JBSWY3DPEHPK3PXP')
    tampered = blob[:-4] + ('AAAA' if not blob.endswith('AAAA') else 'BBBB')
    assert core.decrypt_secret(tampered) == ''
    assert core.decrypt_secret('bukan-base64!!') == ''
    assert core.decrypt_secret('') == ''


# ---------------------------------------------------------------------------
# Kode pemulihan
# ---------------------------------------------------------------------------
def test_recovery_code_format_dan_hash():
    codes = core.generate_recovery_codes(10)
    assert len(codes) == 10
    assert len(set(codes)) == 10
    for code in codes:
        # v2: 80-bit (20 hex) dalam 4 grup -> 23 karakter termasuk 3 tanda '-'.
        assert len(code) == 23
        assert code[5] == code[11] == code[17] == '-'
        assert core.verify_recovery(code, core.hash_recovery(code)) is True
        # Hash peka normalisasi (huruf kecil/spasi tetap sama).
        assert core.verify_recovery(code.lower().replace('-', ' '), core.hash_recovery(code)) is True
    assert core.hash_recovery(codes[0]).startswith('v2$')
    assert core.hash_recovery(codes[0]) != core.hash_recovery(codes[1])


def test_recovery_hash_v2_muat_di_kolom_skema():
    """Regresi v2.136.4: hash `v2$` (67 char) tidak boleh lebih lebar dari kolom.

    Sebelumnya kolom masih CHAR(64) warisan v1 sehingga INSERT gagal dengan
    `Data too long for column 'code_hash'` dan pendaftaran MFA selalu 500.
    """
    import modules.mfa_schema as schema

    digest = core.hash_recovery(core.generate_recovery_code())
    assert len(digest) <= core.RECOVERY_HASH_MAX_LEN
    assert f'VARCHAR({core.RECOVERY_HASH_MAX_LEN})' in schema._RECOVERY_DDL
    assert 'CHAR(64)' not in schema._RECOVERY_DDL


def test_ensure_mfa_schema_melebarkan_kolom_lama():
    """Tabel lama (CHAR(64)) harus dimigrasi idempoten saat startup."""
    import modules.mfa_schema as schema

    class _Cur:
        def __init__(self):
            self.statements = []

        def execute(self, sql, params=None):
            self.statements.append(' '.join(str(sql).split()))

        def close(self):
            pass

    class _Conn:
        def __init__(self):
            self.cur = _Cur()

        def cursor(self, dictionary=False):
            return self.cur

        def commit(self):
            pass

    conn = _Conn()
    assert schema._ensure_on_conn(conn) is True
    assert any(
        s.startswith('ALTER TABLE mfa_recovery_codes') and 'MODIFY' in s
        and 'code_hash' in s and 'VARCHAR(' in s
        for s in conn.cur.statements
    ), conn.cur.statements


def test_skema_menambah_kolom_override_user():
    """Override MFA per-user disimpan di kolom users yang dimigrasi idempoten."""
    import modules.mfa_schema as schema

    names = {name for name, _ in schema._USER_COLUMNS}
    assert {'mfa_override', 'mfa_override_at', 'mfa_override_by'} <= names
    definitions = dict(schema._USER_COLUMNS)
    assert "VARCHAR(16) NOT NULL DEFAULT 'inherit'" in definitions['mfa_override']
    assert definitions['mfa_override_at'] == 'DATETIME NULL'
    assert definitions['mfa_override_by'] == 'VARCHAR(100) NULL'

    class _Cur:
        def __init__(self):
            self.statements = []

        def execute(self, sql, params=None):
            self.statements.append(' '.join(str(sql).split()))

        def close(self):
            pass

    class _Conn:
        def __init__(self):
            self.cur = _Cur()

        def cursor(self, dictionary=False):
            return self.cur

        def commit(self):
            pass

    conn = _Conn()
    assert schema._ensure_on_conn(conn) is True
    for col in ('mfa_override', 'mfa_override_at', 'mfa_override_by'):
        assert any(
            s.startswith(f'ALTER TABLE users ADD COLUMN IF NOT EXISTS {col} ')
            for s in conn.cur.statements
        ), (col, conn.cur.statements)


def test_enroll_gagal_simpan_dicatat_logger(client, monkeypatch, caplog):
    """Kegagalan simpan harus muncul di log server, bukan hanya print()."""
    import logging

    _pending(client, mode='enroll')
    start = client.post('/api/auth/mfa/enroll/start').get_json()
    user = {
        'id': 1, 'username': 'admin', 'full_name': 'Admin Pusat', 'role': 'admin',
        'branch_code': 'SBY', 'is_active': 1, 'mfa_enabled': 0,
        'mfa_secret': None, 'mfa_enrolled_at': None, 'mfa_last_step': None,
    }
    conn = FakeConn(user=user, fail_recovery_insert=True)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    with caplog.at_level(logging.ERROR, logger='modules.routes_mfa'):
        r = client.post('/api/auth/mfa/enroll/confirm',
                        json={'code': core.totp_now(start['secret'])})
    assert r.status_code == 500
    assert any(
        rec.levelno >= logging.ERROR and 'Data too long' in str(rec.exc_info[1])
        for rec in caplog.records if rec.exc_info
    ), caplog.text


def test_recovery_code_v1_lama_tetap_valid():
    """Kode pemulihan lama (40-bit, SHA-256) tetap bisa dipakai setelah upgrade."""
    import hashlib
    code = 'ABCDE-12345'
    legacy = hashlib.sha256(
        b'bpf-mfa-recovery-v1|' + core.normalize_recovery(code).encode('utf-8')
    ).hexdigest()
    assert core.verify_recovery(code, legacy) is True
    assert core.verify_recovery('ABCDE-12346', legacy) is False


# ---------------------------------------------------------------------------
# Kebijakan
# ---------------------------------------------------------------------------
def _policy(policy='required_roles', roles=None, grace=0, enforced_at=None):
    return {
        'policy': policy,
        'required_roles': roles if roles is not None else ['admin'],
        'grace_days': grace,
        'enforced_at': enforced_at,
    }


def _user(role='admin', enrolled=False, **extra):
    user = {
        'role': role,
        'mfa_enabled': 1 if enrolled else 0,
        'mfa_secret': 'x' if enrolled else None,
    }
    user.update(extra)
    return user


def test_default_required_roles_kecuali_marketing_ob_driver():
    for role in ('marketing', 'ob', 'driver'):
        assert role not in core.DEFAULT_REQUIRED_ROLES
    for role in ('admin', 'finance', 'security', 'traineer', 'chief_driver', 'it_sby'):
        assert role in core.DEFAULT_REQUIRED_ROLES


def test_policy_off_adalah_kill_switch():
    assert core.requirement_for_user(_user('admin', enrolled=True), _policy('off'))['required'] is False
    assert core.requirement_for_user(_user('admin'), _policy('off'))['required'] is False


def test_policy_optional():
    enrolled = core.requirement_for_user(_user('admin', enrolled=True), _policy('optional'))
    assert enrolled['required'] is True and enrolled['mode'] == 'verify'
    fresh = core.requirement_for_user(_user('admin'), _policy('optional'))
    assert fresh['required'] is False and fresh['optional'] is True


def test_policy_required_roles():
    must = core.requirement_for_user(_user('admin'), _policy('required_roles', ['admin']))
    assert must['required'] is True and must['mode'] == 'enroll'
    other = core.requirement_for_user(_user('marketing'), _policy('required_roles', ['admin']))
    assert other['required'] is False
    # User yang sudah mendaftar selalu verifikasi (bukan enroll).
    enrolled = core.requirement_for_user(_user('admin', enrolled=True), _policy('required_roles', ['admin']))
    assert enrolled['required'] is True and enrolled['mode'] == 'verify'


def test_masa_tenggang_menunda_pendaftaran():
    pol = _policy('required_roles', ['admin'], grace=7, enforced_at=datetime.now())
    req = core.requirement_for_user(_user('admin'), pol)
    assert req['required'] is False
    assert req['nudge'] is True
    assert 6.5 < req['grace_days_left'] <= 7

    expired = _policy('required_roles', ['admin'], grace=7,
                      enforced_at=datetime.now() - timedelta(days=8))
    assert core.requirement_for_user(_user('admin'), expired)['required'] is True


def test_grace_days_left_nol_bila_tidak_berlaku():
    assert core.grace_days_left(_policy('optional', grace=7, enforced_at=datetime.now())) == 0
    assert core.grace_days_left(_policy('required_roles', grace=0, enforced_at=datetime.now())) == 0
    assert core.grace_days_left(_policy('required_roles', grace=7, enforced_at=None)) == 0


# ---------------------------------------------------------------------------
# Endpoint — fake DB
# ---------------------------------------------------------------------------
class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self.rows = []
        self.rowcount = 1

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))
        s = ' '.join(str(sql).split())
        if s.startswith('INSERT INTO mfa_recovery_codes') and self.conn.fail_recovery_insert:
            raise RuntimeError("Data too long for column 'code_hash' at row 1")
        if s.startswith('SELECT') and 'FROM users' in s:
            if 'WHERE id=%s' in s:
                self.rows = [dict(self.conn.user)] if self.conn.user else []
            elif 'WHERE username=%s' in s:
                self.rows = [dict(self.conn.user)] if self.conn.user else []
            elif 'GROUP BY role' in s:
                self.rows = [dict(r) for r in (self.conn.role_rows or [])]
            elif s.startswith('SELECT COUNT(*) AS total'):
                self.rows = [dict(self.conn.totals or {})]
            elif s.startswith('SELECT username'):
                self.rows = [dict(u) for u in (self.conn.settings_users or [])]
            else:
                self.rows = []
        elif 'FROM mfa_recovery_codes' in s and 'COUNT(*)' in s:
            self.rows = [{'n': sum(1 for r in self.conn.recovery if not r.get('used_at'))}]
        elif 'FROM mfa_recovery_codes' in s:
            self.rows = [dict(r) for r in self.conn.recovery if not r.get('used_at')]
        elif 'FROM system_config' in s:
            self.rows = [{'config_key': k, 'config_value': v}
                         for k, v in (self.conn.config or {}).items()]
        elif 'FROM activity_logs' in s:
            self.rows = [dict(self.conn.last_change)] if self.conn.last_change else []
        else:
            self.rows = []
        if s.startswith('UPDATE users SET mfa_last_step') and self.conn.update_rowcount is not None:
            self.rowcount = self.conn.update_rowcount

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return list(self.rows)

    def close(self):
        pass


class FakeConn:
    def __init__(self, user=None, recovery=None, update_rowcount=None,
                 fail_recovery_insert=False, last_change=None,
                 settings_users=None, role_rows=None, totals=None, config=None):
        self.user = user
        self.recovery = recovery or []
        self.executed = []
        self.committed = False
        self.rolled = False
        self.update_rowcount = update_rowcount
        self.fail_recovery_insert = fail_recovery_insert
        self.last_change = last_change
        self.settings_users = settings_users
        self.role_rows = role_rows
        self.totals = totals
        self.config = config

    def cursor(self, dictionary=False):
        return FakeCursor(self)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled = True

    def close(self):
        pass


@pytest.fixture
def app(monkeypatch):
    a = Flask(__name__)
    a.secret_key = 'test-secret'
    register_mfa_routes(a)
    monkeypatch.setattr(routes_mfa, 'log_activity_async', lambda *args, **kwargs: None)
    monkeypatch.setattr(routes_mfa, '_post_login_sync', lambda user: None)
    monkeypatch.setattr(routes_mfa, 'mfa_rate_check', lambda ip, username='': (True, 0))
    monkeypatch.setattr(routes_mfa, 'mfa_fail', lambda ip, username='': (False, 0))
    monkeypatch.setattr(routes_mfa, 'mfa_success', lambda ip, username='': None)
    # Default: sesi admin dianggap Admin Pusat. Tes admin-cabang menimpanya.
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: True, raising=False)
    return a


@pytest.fixture
def client(app):
    return app.test_client()


def _pending(client, uid=1, username='admin', at=None, mode='verify'):
    with client.session_transaction() as s:
        s['mfa_pending_user'] = username
        s['mfa_pending_uid'] = uid
        s['mfa_pending_role'] = 'admin'
        s['mfa_pending_branch'] = 'SBY'
        s['mfa_pending_branch_name'] = 'Surabaya'
        s['mfa_pending_at'] = time.time() if at is None else at
        s['mfa_pending_mode'] = mode


def _enrolled_user(secret):
    return {
        'id': 1, 'username': 'admin', 'full_name': 'Admin Pusat', 'role': 'admin',
        'branch_code': 'SBY', 'is_active': 1, 'mfa_enabled': 1,
        'mfa_secret': core.encrypt_secret(secret), 'mfa_enrolled_at': None,
        'mfa_last_step': None,
    }


def test_verify_tanpa_sesi_pending_ditolak(client):
    r = client.post('/api/auth/mfa/verify', json={'code': '123456'})
    assert r.status_code == 401


def test_verify_sesi_kedaluwarsa(client):
    _pending(client, at=time.time() - 601)
    r = client.post('/api/auth/mfa/verify', json={'code': '123456'})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_EXPIRED'


def test_verify_kode_salah(client, monkeypatch):
    secret = core.generate_secret()
    conn = FakeConn(user=_enrolled_user(secret))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _pending(client)
    r = client.post('/api/auth/mfa/verify', json={'code': '000000'})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_INVALID'


def test_verify_kode_benar_membuat_sesi_penuh(client, monkeypatch):
    secret = core.generate_secret()
    conn = FakeConn(user=_enrolled_user(secret))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _pending(client)
    r = client.post('/api/auth/mfa/verify', json={'code': core.totp_now(secret)})
    assert r.status_code == 200
    data = r.get_json()
    assert data['status'] == 'success'
    assert data['user']['role'] == 'admin'
    assert data['mfa'] is True
    with client.session_transaction() as s:
        assert s.get('user_role') == 'admin'
        assert s.get('mfa_pending_user') is None
        assert s.get('mfa_pending_uid') is None
    # mfa_last_step disimpan (anti-replay).
    assert any('UPDATE users SET mfa_last_step' in sql for sql, _ in conn.executed)


def test_verify_kode_pemulihan_sekali_pakai(client, monkeypatch):
    secret = core.generate_secret()
    code = 'ABCDE-12345'
    user = _enrolled_user(secret)
    conn = FakeConn(user=user, recovery=[{'id': 7, 'code_hash': core.hash_recovery(code), 'used_at': None}])
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _pending(client)
    r = client.post('/api/auth/mfa/verify', json={'recovery_code': code})
    assert r.status_code == 200
    assert r.get_json()['recovery_used'] is True
    assert any('UPDATE mfa_recovery_codes SET used_at=NOW()' in sql for sql, _ in conn.executed)
    assert conn.committed is True


def test_enroll_start_mengembalikan_qr_dan_secret(client):
    _pending(client, mode='enroll')
    r = client.post('/api/auth/mfa/enroll/start')
    assert r.status_code == 200
    d = r.get_json()
    assert d['secret']
    assert d['otpauth_uri'].startswith('otpauth://totp/')
    # segno terpasang di image produksi; di host dev bisa tidak ada.
    assert d['qr'] == '' or d['qr'].startswith('data:image/svg+xml;base64,')
    with client.session_transaction() as s:
        assert s.get('mfa_pending_secret')


def test_enroll_confirm_menyimpan_dan_memberi_10_kode_pemulihan(client, monkeypatch):
    _pending(client, mode='enroll')
    start = client.post('/api/auth/mfa/enroll/start').get_json()
    user = {
        'id': 1, 'username': 'admin', 'full_name': 'Admin Pusat', 'role': 'admin',
        'branch_code': 'SBY', 'is_active': 1, 'mfa_enabled': 0,
        'mfa_secret': None, 'mfa_enrolled_at': None, 'mfa_last_step': None,
    }
    conn = FakeConn(user=user)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.post('/api/auth/mfa/enroll/confirm', json={'code': core.totp_now(start['secret'])})
    assert r.status_code == 200
    d = r.get_json()
    assert d['enrolled'] is True
    assert len(d['recovery_codes']) == 10
    assert any('UPDATE users SET mfa_enabled=1' in sql for sql, _ in conn.executed)
    with client.session_transaction() as s:
        assert s.get('user_role') == 'admin'


def test_login_mfa_pending_tidak_permanen(monkeypatch):
    """Regresi: sesi pending MFA tidak boleh `permanent`.

    Flask mengirim ulang cookie sesi `permanent` pada SETIAP response
    (`SESSION_REFRESH_EACH_REQUEST`). Request yang dikirim sebelum
    `/api/auth/mfa/enroll/start` — mis. `/api/auth/me` atau aset service
    worker — lalu menimpa cookie yang baru berisi rahasia QR, sehingga
    konfirmasi gagal dengan "Sesi pendaftaran tidak ditemukan".
    """
    import modules.routes_spa as rsp
    import modules.branch_manager as bm
    import modules.mfa as mfa_mod

    user = {
        'id': 55, 'username': 'ga_hr_sby', 'full_name': 'GA HR', 'role': 'ga_hr',
        'branch_code': 'SBY', 'is_active': 1, 'pin': '123456',
        'mfa_enabled': 0, 'mfa_secret': None, 'mfa_last_step': None,
    }
    conn = FakeConn(user=user)
    monkeypatch.setattr(rsp, 'get_master_connection', lambda: conn)
    monkeypatch.setattr(rsp, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(rsp, 'login_rate_check', lambda ip, username='': (True, 0))
    monkeypatch.setattr(rsp, 'login_success', lambda *a, **k: None)
    monkeypatch.setattr(rsp, 'login_fail', lambda *a, **k: None)
    monkeypatch.setattr(bm, 'get_branch',
                        lambda code: {'code': 'SBY', 'name': 'Surabaya', 'is_active': True})
    monkeypatch.setattr(mfa_mod, 'requirement_for_user',
                        lambda u: {'required': True, 'mode': 'enroll'})

    a = Flask(__name__)
    a.secret_key = 'test-secret'
    rsp.register_spa_routes(a)
    register_mfa_routes(a)
    monkeypatch.setattr(routes_mfa, 'log_activity_async', lambda *a, **k: None)
    monkeypatch.setattr(routes_mfa, 'mfa_rate_check', lambda ip, username='': (True, 0))
    c = a.test_client()

    r = c.post('/api/auth/login', json={'username': 'ga_hr_sby', 'pin': '123456'})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()['status'] == 'mfa_required'
    with c.session_transaction() as s:
        assert not s.permanent

    # GET biasa setelah start tidak boleh mengirim ulang cookie sesi pending —
    # kalau mengirim, rahasia QR dari enroll/start bisa tertimpa.
    r_me = c.get('/api/auth/me')
    assert r_me.status_code == 200
    assert not r_me.headers.getlist('Set-Cookie'), (
        'GET biasa tidak boleh mengirim ulang cookie sesi pending MFA')


def _admin_session(client):
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin'


def _admin_branch_session(client, name='admin_sby', branch='SBY'):
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = name
        s['branch_code'] = branch
        s['stepup_until'] = time.time() + 60


def _admin_grant(client):
    with client.session_transaction() as s:
        s['stepup_until'] = time.time() + 60


def _target_user(username='ga_sby', role='ga', branch='SBY', enrolled=False,
                 override='inherit', secret=None):
    return {
        'id': 42,
        'username': username,
        'full_name': 'Target User',
        'role': role,
        'branch_code': branch,
        'is_active': 1,
        'mfa_enabled': 1 if enrolled else 0,
        'mfa_secret': (core.encrypt_secret(secret) if secret else
                       ('x' if enrolled else None)),
        'mfa_enrolled_at': datetime(2026, 12, 1, 8, 0, 0) if enrolled else None,
        'mfa_last_step': None,
        'mfa_override': override,
        'mfa_override_at': None,
        'mfa_override_by': None,
    }


def _self_session(client, username='ga_sby', role='ga', branch='SBY',
                  stepup=True):
    with client.session_transaction() as s:
        s['user_role'] = role
        s['user_name'] = username
        s['branch_code'] = branch
        if stepup:
            s['stepup_until'] = time.time() + 60


def _capture_audit(monkeypatch):
    calls = []

    def fake(*args, **kwargs):
        calls.append({'args': args, 'kwargs': kwargs})

    monkeypatch.setattr(routes_mfa, 'log_activity_async', fake)
    return calls


def _audit_calls(calls, action):
    return [c for c in calls
            if len(c['args']) > 1 and c['args'][1] == action]


def test_admin_settings_menampilkan_perubahan_terakhir(client, monkeypatch):
    _admin_session(client)
    conn = FakeConn(last_change={'created_at': '2026-12-01 10:00:00',
                                 'user_name': 'admin'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.get('/api/security/mfa/settings')
    assert r.status_code == 200
    d = r.get_json()
    assert d['last_change'] == {'at': '2026-12-01 10:00:00', 'by': 'admin'}


def test_admin_settings_tanpa_perubahan_terakhir(client, monkeypatch):
    _admin_session(client)
    conn = FakeConn()
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.get('/api/security/mfa/settings')
    assert r.status_code == 200
    assert r.get_json()['last_change'] is None


def test_admin_settings_menolak_kebijakan_tidak_dikenal(client):
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin'
        s['stepup_until'] = time.time() + 60
    r = client.put('/api/security/mfa/settings', json={'policy': 'ngawur', 'grace_days': 7})
    assert r.status_code == 400


def test_admin_settings_wajib_role_admin(client):
    with client.session_transaction() as s:
        s['user_role'] = 'finance'
        s['stepup_until'] = time.time() + 60
    r = client.put('/api/security/mfa/settings', json={'policy': 'off', 'grace_days': 7})
    assert r.status_code == 403


def test_admin_settings_wajib_stepup(client):
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
    r = client.put('/api/security/mfa/settings', json={'policy': 'off', 'grace_days': 7})
    assert r.status_code == 428
    assert r.get_json()['code'] == 'STEPUP_REQUIRED'


def test_override_disabled_melepas_kewajiban_walau_terdaftar():
    pol = _policy('required_roles', ['admin'])
    req = core.requirement_for_user(
        _user('admin', enrolled=True, mfa_override='disabled'), pol)
    assert req['required'] is False
    assert req['mode'] is None
    assert req['override'] == 'disabled'


def test_override_required_memaksa_verify_atau_enroll():
    pol_optional = _policy('optional')
    fresh = core.requirement_for_user(
        _user('marketing', mfa_override='required'), pol_optional)
    assert fresh['required'] is True and fresh['mode'] == 'enroll'
    assert fresh['override'] == 'required'

    enrolled = core.requirement_for_user(
        _user('marketing', enrolled=True, mfa_override='required'), pol_optional)
    assert enrolled['required'] is True and enrolled['mode'] == 'verify'

    in_grace = _policy('required_roles', ['admin'], grace=7,
                       enforced_at=datetime.now())
    forced = core.requirement_for_user(
        _user('admin', mfa_override='required'), in_grace)
    assert forced['required'] is True and forced['mode'] == 'enroll'
    assert forced['nudge'] is False


def test_override_tidak_mengalahkan_kill_switch():
    off = _policy('off')
    for enrolled in (True, False):
        req = core.requirement_for_user(
            _user('admin', enrolled=enrolled, mfa_override='required'), off)
        assert req['required'] is False
        assert req['mode'] is None


def test_override_inherit_mempertahankan_perilaku_lama():
    fresh = core.requirement_for_user(
        _user('admin', mfa_override='inherit'), _policy('optional'))
    assert fresh['required'] is False and fresh['optional'] is True
    assert fresh['override'] == 'inherit'

    off = core.requirement_for_user(
        _user('admin', enrolled=True, mfa_override='inherit'), _policy('off'))
    assert off['required'] is False

    unknown = core.requirement_for_user(
        _user('admin', enrolled=True, mfa_override='ngawur'), _policy('optional'))
    assert unknown['override'] == 'inherit'
    assert unknown['required'] is True and unknown['mode'] == 'verify'


def test_fail_open_policy_membaca_override():
    broken = dict(_policy('required_roles', ['admin']), ok=False)
    assert core.requirement_for_user(
        _user('admin', enrolled=True, mfa_override='disabled'), broken)['required'] is False
    enrolled = core.requirement_for_user(
        _user('admin', enrolled=True, mfa_override='required'), broken)
    assert enrolled['required'] is True and enrolled['mode'] == 'verify'
    fresh = core.requirement_for_user(
        _user('admin', mfa_override='required'), broken)
    assert fresh['required'] is False


def test_mfa_admin_flags(monkeypatch):
    disabled_enrolled = _user('ga', enrolled=True, mfa_override='disabled')
    flags = core.mfa_admin_flags(disabled_enrolled, _policy('optional'))
    assert flags == {
        'mfa_disabled_by_admin': True,
        'mfa_override': 'disabled',
        'mfa_enrolled': True,
    }

    not_enrolled = _user('ga', mfa_override='disabled')
    flags = core.mfa_admin_flags(not_enrolled, _policy('optional'))
    assert flags['mfa_disabled_by_admin'] is True
    assert flags['mfa_enrolled'] is False

    flags = core.mfa_admin_flags(disabled_enrolled, _policy('off'))
    assert flags['mfa_disabled_by_admin'] is False
    assert flags['mfa_override'] == 'disabled'

    flags = core.mfa_admin_flags(
        _user('ga', mfa_override='required'), _policy('optional'))
    assert flags['mfa_disabled_by_admin'] is False
    assert flags['mfa_override'] == 'required'

    monkeypatch.setattr(core, 'policy_from_db', lambda: _policy('optional'))
    assert core.mfa_admin_flags(disabled_enrolled)['mfa_disabled_by_admin'] is True

    partial = _user('ga', enrolled=True, mfa_override='disabled')
    partial['mfa_secret'] = None
    assert core.mfa_admin_flags(partial, _policy('optional'))['mfa_enrolled'] is False


def test_kebijakan_gagal_dibaca_fail_open_kecuali_akun_ber_mfa():
    """DB tidak terbaca → jangan paksa pendaftaran (login tetap jalan).

    Akun yang sudah punya rahasia TOTP tetap wajib verifikasi (fail-closed),
    karena verifikasi tidak bergantung pada pembacaan kebijakan.
    """
    broken = dict(_policy('required_roles', ['admin']), ok=False)
    assert core.requirement_for_user(_user('admin'), broken)['required'] is False
    enrolled = core.requirement_for_user(_user('admin', enrolled=True), broken)
    assert enrolled['required'] is True and enrolled['mode'] == 'verify'


# ---------------------------------------------------------------------------
# Regresi audit keamanan (v2.136.3)
# ---------------------------------------------------------------------------
def test_enroll_start_ditolak_saat_mode_verify(client):
    """User yang sudah ber-MFA tidak boleh memulai re-enrollment dari sesi verify."""
    _pending(client, mode='verify')
    r = client.post('/api/auth/mfa/enroll/start')
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_MODE_INVALID'
    with client.session_transaction() as s:
        assert s.get('mfa_pending_secret') is None


def test_enroll_confirm_ditolak_saat_mode_verify(client, monkeypatch):
    """Jalur enroll/confirm juga harus menolak sesi verify (bukan hanya start)."""
    secret = core.generate_secret()
    conn = FakeConn(user=_enrolled_user(secret))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _pending(client, mode='verify')
    r = client.post('/api/auth/mfa/enroll/confirm',
                    json={'code': core.totp_now(secret)})
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_MODE_INVALID'
    assert not any('UPDATE users SET mfa_enabled=1' in sql for sql, _ in conn.executed)


def test_enroll_confirm_ditolak_bila_user_sudah_terdaftar(client, monkeypatch):
    """Defense-in-depth: mode enroll tidak boleh menimpa rahasia yang sudah ada."""
    _pending(client, mode='enroll')
    start = client.post('/api/auth/mfa/enroll/start').get_json()
    conn = FakeConn(user=_enrolled_user(core.generate_secret()))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.post('/api/auth/mfa/enroll/confirm',
                    json={'code': core.totp_now(start['secret'])})
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_ALREADY_ENROLLED'
    assert not any('UPDATE users SET mfa_enabled=1' in sql for sql, _ in conn.executed)


def test_admin_mfa_settings_ditolak_untuk_admin_cabang(client, monkeypatch):
    """GET settings kini ter-scope untuk Admin Cabang; PUT tetap HO-only."""
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    conn = FakeConn(
        settings_users=[_target_user('ga_sby', branch='SBY')],
        role_rows=[{'role': 'ga', 'total': 1, 'enrolled': 0}],
        totals={'total': 1, 'enrolled': 0},
        last_change={'created_at': datetime(2026, 12, 17, 9, 0, 0),
                     'user_name': 'admin_master'},
    )
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin_sby'
        s['branch_code'] = 'SBY'
        s['stepup_until'] = time.time() + 60
    r = client.get('/api/security/mfa/settings')
    assert r.status_code == 200
    assert r.get_json()['last_change'] is None
    r = client.put('/api/security/mfa/settings',
                   json={'policy': 'off', 'required_roles': [], 'grace_days': 0})
    assert r.status_code == 403
    assert r.get_json()['status'] == 'error'


def test_admin_settings_admin_cabang_ter_scope(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    when = datetime(2026, 12, 17, 10, 30, 0)
    conn = FakeConn(
        settings_users=[_target_user('ga_sby', branch='SBY', override='disabled')],
        role_rows=[{'role': 'ga', 'total': 1, 'enrolled': 0}],
        totals={'total': 1, 'enrolled': 0},
        last_change={'created_at': datetime(2026, 12, 17, 9, 0, 0),
                     'user_name': 'admin_master'},
    )
    conn.settings_users[0]['mfa_override_at'] = when
    conn.settings_users[0]['mfa_override_by'] = 'admin_sby'
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _admin_branch_session(client)
    r = client.get('/api/security/mfa/settings')
    assert r.status_code == 200
    data = r.get_json()
    assert data['last_change'] is None
    assert data['users'][0]['username'] == 'ga_sby'
    assert data['users'][0]['mfa_override'] == 'disabled'
    assert data['users'][0]['mfa_override_at'] == '2026-12-17 10:30:00'
    assert data['users'][0]['mfa_override_by'] == 'admin_sby'

    user_queries = [(sql, params) for sql, params in conn.executed
                    if 'FROM users' in sql]
    assert user_queries
    for sql, params in user_queries:
        flat = ' '.join(sql.split())
        assert "role <> 'admin'" in flat
        assert 'branch_code' in flat and ' IN (' in flat
        assert params and 'SBY' in list(params)
    assert conn.executed and len(user_queries) >= 3


def test_admin_settings_ho_semua_user(client, monkeypatch):
    conn = FakeConn(
        settings_users=[
            _target_user('ga_sby', branch='SBY', override='disabled'),
            _target_user('ga_bdg', branch='BDG'),
        ],
        role_rows=[{'role': 'ga', 'total': 2, 'enrolled': 0}],
        totals={'total': 2, 'enrolled': 0},
        last_change={'created_at': datetime(2026, 12, 17, 9, 0, 0),
                     'user_name': 'admin'},
    )
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _admin_session(client)
    r = client.get('/api/security/mfa/settings')
    assert r.status_code == 200
    data = r.get_json()
    assert len(data['users']) == 2
    assert data['last_change'] == {'at': '2026-12-17 09:00:00', 'by': 'admin'}
    for sql, _ in conn.executed:
        if 'FROM users' not in sql:
            continue
        flat = ' '.join(sql.split())
        assert "role <> 'admin'" not in flat
        assert 'branch_code IN' not in flat
        assert 'branch_code) IN' not in flat


def test_admin_disable_user_scoped_dan_audit(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True, secret=secret)
    conn = FakeConn(user=target)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    calls = _capture_audit(monkeypatch)
    _admin_branch_session(client)

    r = client.post('/api/security/mfa/users/ga_sby/disable')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'success'
    updates = [(sql, params) for sql, params in conn.executed
               if 'UPDATE users SET mfa_override' in ' '.join(sql.split())]
    assert updates
    sql, params = updates[0]
    assert 'disabled' in list(params)
    assert 'NOW()' in sql
    assert params[-1] == target['id']
    for sql, _ in conn.executed:
        flat = ' '.join(sql.split())
        assert 'mfa_secret=NULL' not in flat
        assert 'DELETE FROM mfa_recovery_codes' not in flat
    assert conn.committed is True

    audits = _audit_calls(calls, 'mfa_user_disable')
    assert len(audits) == 1
    audit = audits[0]
    assert audit['args'][3] == 'ga_sby'
    new_data = audit['kwargs']['new_data']
    assert new_data['by'] == 'admin_sby'
    assert new_data['role'] == 'ga'
    assert new_data['branch_code'] == 'SBY'
    assert new_data['enrolled'] is True
    assert secret not in repr(audit)


def test_admin_disable_menolak_admin_dan_cabang_lain(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    _admin_branch_session(client)

    # Target akun admin role → ditolak walau satu cabang.
    conn_admin = FakeConn(user=_target_user('admin_sby', role='admin', branch='SBY'))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_admin)
    r = client.post('/api/security/mfa/users/admin_sby/disable')
    assert r.status_code == 403
    assert not any('UPDATE users SET mfa_override' in sql
                   for sql, _ in conn_admin.executed)

    # Target cabang lain → ditolak.
    conn_other = FakeConn(user=_target_user('ga_bdg', branch='BDG'))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_other)
    r = client.post('/api/security/mfa/users/ga_bdg/disable')
    assert r.status_code == 403
    assert not any('UPDATE users SET mfa_override' in sql
                   for sql, _ in conn_other.executed)

    # Akun sendiri (Admin HO) → ditolak eksplisit.
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: True)
    _admin_session(client)
    conn_self = FakeConn(user=_target_user('admin', role='admin', branch='SBY'))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_self)
    r = client.post('/api/security/mfa/users/admin/disable')
    assert r.status_code == 403
    assert 'sendiri' in r.get_json()['msg'].lower()
    assert not any('UPDATE users SET mfa_override' in sql
                   for sql, _ in conn_self.executed)


def test_admin_disable_boleh_untuk_belum_terdaftar(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    target = _target_user('ga_sby', branch='SBY', enrolled=False)
    conn = FakeConn(user=target)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _admin_branch_session(client)
    r = client.post('/api/security/mfa/users/ga_sby/disable')
    assert r.status_code == 200
    assert any('mfa_override' in sql for sql, _ in conn.executed)


def test_admin_disable_enable_wajib_stepup(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    target = _target_user('ga_sby', branch='SBY', override='disabled')
    conn = FakeConn(user=target)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin_sby'
        s['branch_code'] = 'SBY'

    r = client.post('/api/security/mfa/users/ga_sby/disable')
    assert r.status_code == 428 and r.get_json()['code'] == 'STEPUP_REQUIRED'
    r = client.post('/api/security/mfa/users/ga_sby/enable')
    assert r.status_code == 428 and r.get_json()['code'] == 'STEPUP_REQUIRED'
    assert not conn.executed

    _admin_grant(client)
    calls = _capture_audit(monkeypatch)
    r = client.post('/api/security/mfa/users/ga_sby/enable')
    assert r.status_code == 200
    updates = [(sql, params) for sql, params in conn.executed
               if 'UPDATE users SET mfa_override' in ' '.join(sql.split())]
    assert updates and 'required' in list(updates[0][1])
    audits = _audit_calls(calls, 'mfa_user_enable')
    assert len(audits) == 1
    assert audits[0]['args'][3] == 'ga_sby'


def test_admin_reveal_qr_dan_secret(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True, secret=secret)
    conn = FakeConn(user=target)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    calls = _capture_audit(monkeypatch)
    _admin_session(client)
    _admin_grant(client)

    r = client.post('/api/security/mfa/users/ga_sby/reveal')
    assert r.status_code == 200
    data = r.get_json()
    assert data['secret'] == secret
    assert data['otpauth_uri'].startswith('otpauth://totp/')
    assert data['qr'] == '' or data['qr'].startswith('data:image/svg+xml;base64,')
    assert data['account'] == 'ga_sby'
    assert data['issuer'] == core.ISSUER
    assert 'no-store' in r.headers.get('Cache-Control', '')
    audits = _audit_calls(calls, 'mfa_secret_reveal')
    assert len(audits) == 1
    assert secret not in repr(audits[0])
    assert data['otpauth_uri'] not in repr(audits[0])


def test_admin_reveal_belum_terdaftar_dan_di_luar_scope(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    monkeypatch.setattr(routes_mfa, 'admin_branches', lambda *a, **k: (['SBY'], False))
    _admin_branch_session(client)

    conn_fresh = FakeConn(user=_target_user('ga_sby', branch='SBY', enrolled=False))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_fresh)
    r = client.post('/api/security/mfa/users/ga_sby/reveal')
    assert r.status_code == 400
    assert r.get_json()['code'] == 'MFA_NOT_ENROLLED'

    conn_other = FakeConn(user=_target_user('ga_bdg', branch='BDG', enrolled=True))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_other)
    r = client.post('/api/security/mfa/users/ga_bdg/reveal')
    assert r.status_code == 403

    conn_admin = FakeConn(user=_target_user('admin_master', role='admin',
                                            branch='SBY', enrolled=True))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_admin)
    r = client.post('/api/security/mfa/users/admin_master/reveal')
    assert r.status_code == 403


def test_admin_reset_tetap_ho_only_dan_mereset_override(client, monkeypatch):
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    _admin_branch_session(client)
    r = client.post('/api/security/mfa/users/ga_sby/reset')
    assert r.status_code == 403

    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: True)
    _admin_session(client)
    _admin_grant(client)
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled')
    conn = FakeConn(user=target)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.post('/api/security/mfa/users/ga_sby/reset')
    assert r.status_code == 200
    updates = [' '.join(sql.split()) for sql, _ in conn.executed
               if sql.lstrip().startswith('UPDATE users')]
    assert updates
    flat = updates[0]
    assert "mfa_override='inherit'" in flat
    assert 'mfa_override_at=NULL' in flat
    assert 'mfa_override_by=NULL' in flat


def test_admin_mfa_reset_ditolak_untuk_admin_cabang(client, monkeypatch):
    """Admin cabang tidak boleh mereset MFA user lain (termasuk Admin Pusat)."""
    monkeypatch.setattr(routes_mfa, 'is_ho_admin', lambda *a, **k: False)
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin_sby'
        s['branch_code'] = 'SBY'
        s['stepup_until'] = time.time() + 60
    r = client.post('/api/security/mfa/users/admin_master/reset')
    assert r.status_code == 403
    assert r.get_json()['status'] == 'error'


def test_setup_start_wajib_kode_lama_bila_sudah_aktif(client, monkeypatch):
    """Rotasi authenticator wajib membuktikan TOTP lama, bukan hanya step-up PIN."""
    old_secret = core.generate_secret()
    conn = FakeConn(user=_enrolled_user(old_secret))
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    with client.session_transaction() as s:
        s['user_role'] = 'admin'
        s['user_name'] = 'admin'
        s['stepup_until'] = time.time() + 60

    r = client.post('/api/auth/mfa/setup/start', json={})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_CURRENT_CODE_REQUIRED'

    r = client.post('/api/auth/mfa/setup/start',
                    json={'code': core.totp_now(old_secret)})
    assert r.status_code == 200
    assert r.get_json()['secret']


def test_verify_menolak_bila_update_last_step_tidak_berubah(client, monkeypatch):
    """Anti-replay atomik: UPDATE bersyarat yang tidak mengenai baris = kode ditolak."""
    secret = core.generate_secret()
    conn = FakeConn(user=_enrolled_user(secret), update_rowcount=0)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _pending(client)
    r = client.post('/api/auth/mfa/verify', json={'code': core.totp_now(secret)})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_INVALID'
    assert any('mfa_last_step IS NULL OR mfa_last_step <' in ' '.join(sql.split())
               for sql, _ in conn.executed)


# ---------------------------------------------------------------------------
# Self-service override + reaktivasi
# ---------------------------------------------------------------------------
def test_status_override_required_dan_disabled(client, monkeypatch):
    _self_session(client, stepup=False)
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='required')
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    r = client.get('/api/auth/mfa/status')
    assert r.status_code == 200
    d = r.get_json()
    assert d['required_for_me'] is True
    assert d['can_disable'] is False
    assert d['override'] == 'required'
    assert d['disabled_by_admin'] is False

    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled')
    target['mfa_override_by'] = 'admin_sby'
    target['mfa_override_at'] = datetime(2026, 12, 17, 10, 30, 0)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    d = client.get('/api/auth/mfa/status').get_json()
    assert d['disabled_by_admin'] is True
    assert d['disabled_by'] == 'admin_sby'
    assert d['disabled_at'] == '2026-12-17 10:30:00'
    assert d['required_for_me'] is False
    assert d['can_disable'] is False
    assert d['override'] == 'disabled'

    conn = FakeConn(user=target, config={'mfa_policy': 'off'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    d = client.get('/api/auth/mfa/status').get_json()
    assert d['disabled_by_admin'] is False
    assert d['override'] == 'disabled'


def test_setup_start_ditolak_saat_override_disabled_terdaftar(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled', secret=secret)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _self_session(client)
    r = client.post('/api/auth/mfa/setup/start', json={})
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_DISABLED_BY_ADMIN'


def test_setup_start_diizinkan_untuk_disabled_belum_terdaftar(client, monkeypatch):
    target = _target_user('ga_sby', branch='SBY', enrolled=False,
                          override='disabled')
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _self_session(client)
    r = client.post('/api/auth/mfa/setup/start', json={})
    assert r.status_code == 200
    d = r.get_json()
    assert d['secret']
    assert d['qr'] == '' or d['qr'].startswith('data:image/svg+xml;base64,')
    with client.session_transaction() as s:
        assert s.get('mfa_setup_secret')


def test_setup_confirm_disabled_belum_terdaftar_mereset_override(client, monkeypatch):
    target = _target_user('ga_sby', branch='SBY', enrolled=False,
                          override='disabled')
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    calls = _capture_audit(monkeypatch)
    _self_session(client)
    start = client.post('/api/auth/mfa/setup/start', json={}).get_json()
    r = client.post('/api/auth/mfa/setup/confirm',
                    json={'code': core.totp_now(start['secret'])})
    assert r.status_code == 200
    updates = [' '.join(sql.split()) for sql, _ in conn.executed
               if sql.lstrip().startswith('UPDATE users SET mfa_enabled=1')]
    assert updates
    flat = updates[0]
    assert "mfa_override='inherit'" in flat
    assert 'mfa_override_at=NULL' in flat
    assert 'mfa_override_by=NULL' in flat
    audits = _audit_calls(calls, 'mfa_enroll')
    assert len(audits) == 1
    new_data = audits[0]['kwargs']['new_data']
    assert new_data['via'] == 'profile'
    assert new_data['after_admin_disable'] is True


def test_disable_ditolak_untuk_override_required_dan_disabled(client, monkeypatch):
    _self_session(client)
    for override, status, code in (
        ('required', 403, 'MFA_REQUIRED_BY_ADMIN'),
        ('disabled', 409, 'MFA_DISABLED_BY_ADMIN'),
    ):
        secret = core.generate_secret()
        target = _target_user('ga_sby', branch='SBY', enrolled=True,
                              override=override, secret=secret)
        conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
        monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
        r = client.post('/api/auth/mfa/disable',
                        json={'code': core.totp_now(secret)})
        assert r.status_code == status, (override, r.get_json())
        assert r.get_json()['code'] == code
        for sql, _ in conn.executed:
            flat = ' '.join(sql.split())
            assert 'mfa_secret=NULL' not in flat
            assert 'mfa_enabled=0' not in flat
            assert 'DELETE FROM mfa_recovery_codes' not in flat


def test_regenerate_ditolak_saat_override_disabled(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled', secret=secret)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _self_session(client)
    r = client.post('/api/auth/mfa/recovery/regenerate',
                    json={'code': core.totp_now(secret)})
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_DISABLED_BY_ADMIN'
    assert not any('mfa_recovery_codes' in sql for sql, _ in conn.executed)


def test_reenable_wajib_stepup(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled', secret=secret)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _self_session(client, stepup=False)
    r = client.post('/api/auth/mfa/reenable',
                    json={'code': core.totp_now(secret)})
    assert r.status_code == 428
    assert r.get_json()['code'] == 'STEPUP_REQUIRED'


def test_reenable_sukses_mengembalikan_inherit(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled', secret=secret)
    target['mfa_override_by'] = 'admin_sby'
    target['mfa_override_at'] = datetime(2026, 12, 17, 10, 30, 0)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    calls = _capture_audit(monkeypatch)
    _self_session(client)
    code = core.totp_now(secret)
    r = client.post('/api/auth/mfa/reenable', json={'code': code})
    assert r.status_code == 200
    assert r.get_json()['status'] == 'success'
    flat_sqls = [' '.join(sql.split()) for sql, _ in conn.executed]
    assert any('UPDATE users SET mfa_last_step' in s for s in flat_sqls)
    assert any(
        "UPDATE users SET mfa_override='inherit'" in s
        and 'mfa_override_at=NULL' in s
        and 'mfa_override_by=NULL' in s
        for s in flat_sqls
    )
    assert conn.committed is True
    audits = _audit_calls(calls, 'mfa_reenable')
    assert len(audits) == 1
    assert audits[0]['args'][3] == 'ga_sby'
    assert secret not in repr(audits[0])
    assert code not in repr(audits[0])


def test_reenable_menolak_kode_salah_replay_dan_state_salah(client, monkeypatch):
    secret = core.generate_secret()
    target = _target_user('ga_sby', branch='SBY', enrolled=True,
                          override='disabled', secret=secret)
    conn = FakeConn(user=target, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn)
    _self_session(client)

    wrong = f"{(int(core.totp_now(secret)) + 1) % 1000000:06d}"
    r = client.post('/api/auth/mfa/reenable', json={'code': wrong})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_INVALID'
    assert not any('mfa_override=' in sql for sql, _ in conn.executed)

    conn_replay = FakeConn(user=target, config={'mfa_policy': 'optional'},
                           update_rowcount=0)
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_replay)
    r = client.post('/api/auth/mfa/reenable',
                    json={'code': core.totp_now(secret)})
    assert r.status_code == 401
    assert r.get_json()['code'] == 'MFA_INVALID'
    assert any('mfa_last_step IS NULL OR mfa_last_step <' in ' '.join(sql.split())
               for sql, _ in conn_replay.executed)
    assert not any("mfa_override='inherit'" in sql
                   for sql, _ in conn_replay.executed)

    inherit = _target_user('ga_sby', branch='SBY', enrolled=True,
                           override='inherit', secret=secret)
    conn_inherit = FakeConn(user=inherit, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_inherit)
    r = client.post('/api/auth/mfa/reenable',
                    json={'code': core.totp_now(secret)})
    assert r.status_code == 409
    assert r.get_json()['code'] == 'MFA_NOT_DISABLED'
    assert not any('UPDATE users' in sql for sql, _ in conn_inherit.executed)

    fresh = _target_user('ga_sby', branch='SBY', enrolled=False,
                         override='disabled')
    conn_fresh = FakeConn(user=fresh, config={'mfa_policy': 'optional'})
    monkeypatch.setattr(routes_mfa, 'get_master_connection', lambda: conn_fresh)
    r = client.post('/api/auth/mfa/reenable', json={'code': '123456'})
    assert r.status_code == 400
    assert r.get_json()['code'] == 'MFA_NOT_ENROLLED'
    assert not any('UPDATE users' in sql for sql, _ in conn_fresh.executed)
