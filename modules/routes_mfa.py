"""Endpoint MFA TOTP (v2.112.0).

Dua kelompok endpoint:

1. Login dua langkah (sesi *pending* — belum punya `user_role`):
       POST /api/auth/mfa/verify
       POST /api/auth/mfa/enroll/start
       POST /api/auth/mfa/enroll/confirm
   Endpoint ini otomatis lolos middleware CSRF karena sesi pending belum punya
   `user_role` (perilaku sama seperti /api/auth/login).

2. Setelah login (sesi penuh):
       GET  /api/auth/mfa/status
       POST /api/auth/mfa/setup/start        (step-up PIN)
       POST /api/auth/mfa/setup/confirm      (step-up PIN)
       POST /api/auth/mfa/disable            (step-up PIN)
       POST /api/auth/mfa/recovery/regenerate(step-up PIN)
       POST /api/auth/mfa/reenable           (step-up PIN, user override disabled)

3. Admin:
       GET  /api/security/mfa/settings        (HO: semua; Admin Cabang: non-admin cabangnya)
       PUT  /api/security/mfa/settings        (HO-only, step-up PIN)
       POST /api/security/mfa/users/<username>/disable (step-up PIN, scoped)
       POST /api/security/mfa/users/<username>/enable  (step-up PIN, scoped)
       POST /api/security/mfa/users/<username>/reveal  (step-up PIN, scoped)
       POST /api/security/mfa/users/<username>/reset   (HO-only, step-up PIN)

Semua kejadian penting dicatat ke activity_logs (ISO/IEC 27001 A.8.15/A.8.16).
"""
from modules.integrity import note
import time
import logging

from flask import jsonify, request, session

from modules import mfa as core
from modules.config import get_master_connection
from modules.helpers import (client_ip, home_for_role, log_activity_async,
                             login_required, mfa_fail, mfa_rate_check,
                             mfa_success, role_required)
from modules.stepup import stepup_required
from modules.admin_scope import admin_branches, is_ho_admin, scope_denied_response

PENDING_MAX_AGE = 600          # 10 menit untuk menyelesaikan langkah kedua
_PENDING_PREFIX = 'mfa_pending_'
log = logging.getLogger(__name__)

_USER_FIELDS = ("id, username, full_name, role, branch_code, is_active, "
                "mfa_enabled, mfa_secret, mfa_enrolled_at, mfa_last_step, "
                "mfa_override, mfa_override_at, mfa_override_by")


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def _csrf():
    tok = session.get('csrf_token')
    if not tok:
        import secrets
        tok = secrets.token_hex(16)
        session['csrf_token'] = tok
    return tok


def _body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _pending():
    username = session.get(_PENDING_PREFIX + 'user')
    if not username:
        return None
    return {
        'username': username,
        'uid': session.get(_PENDING_PREFIX + 'uid'),
        'role': session.get(_PENDING_PREFIX + 'role'),
        'branch_code': session.get(_PENDING_PREFIX + 'branch'),
        'branch_name': session.get(_PENDING_PREFIX + 'branch_name'),
        'at': float(session.get(_PENDING_PREFIX + 'at') or 0),
        'mode': session.get(_PENDING_PREFIX + 'mode') or 'verify',
    }


def _clear_pending():
    for key in list(session.keys()):
        if key.startswith(_PENDING_PREFIX) or key == 'mfa_setup_secret':
            session.pop(key, None)


def _fetch_user(uid):
    """Ambil satu user + koneksi master (caller wajib menutup koneksi)."""
    conn = get_master_connection()
    if not conn:
        return None, None
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(f"SELECT {_USER_FIELDS} FROM users WHERE id=%s", (uid,))
        return cur.fetchone(), conn
    except Exception as exc:
        log.exception('[mfa] ambil user gagal')
        try:
            conn.close()
        except Exception:
            pass
        return None, None
    finally:
        try:
            cur.close()
        except Exception:
            pass


def _fetch_user_by_name(username):
    conn = get_master_connection()
    if not conn:
        return None, None
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(f"SELECT {_USER_FIELDS} FROM users WHERE username=%s", (username,))
        return cur.fetchone(), conn
    except Exception as exc:
        log.exception('[mfa] ambil user gagal')
        try:
            conn.close()
        except Exception:
            pass
        return None, None
    finally:
        try:
            cur.close()
        except Exception:
            pass


def _issue_recovery_codes(cur, user_id):
    """Ganti semua kode pemulihan user dengan 10 kode baru (hash SHA-256)."""
    cur.execute("DELETE FROM mfa_recovery_codes WHERE user_id=%s", (user_id,))
    codes = core.generate_recovery_codes()
    for code in codes:
        cur.execute(
            "INSERT INTO mfa_recovery_codes (user_id, code_hash) VALUES (%s, %s)",
            (user_id, core.hash_recovery(code)))
    return codes


def _consume_recovery_code(cur, user_id, code):
    """Pakai satu kode pemulihan. Return True bila valid (sekali pakai)."""
    cur.execute(
        "SELECT id, code_hash FROM mfa_recovery_codes "
        "WHERE user_id=%s AND used_at IS NULL", (user_id,))
    for row in cur.fetchall() or []:
        if core.verify_recovery(code, row.get('code_hash')):
            cur.execute(
                "UPDATE mfa_recovery_codes SET used_at=NOW() WHERE id=%s",
                (row['id'],))
            return True
    return False


def _recovery_left(cur, user_id):
    try:
        cur.execute(
            "SELECT COUNT(*) AS n FROM mfa_recovery_codes "
            "WHERE user_id=%s AND used_at IS NULL", (user_id,))
        row = cur.fetchone() or {}
        return int(row.get('n') or 0)
    except Exception:
        return 0


def _post_login_sync(user):
    """Sinkronisasi sheet background — sama seperti login normal."""
    try:
        from modules.routes_overtime import (trigger_driver_refresh_async,
                                             trigger_ob_refresh_async)
        trigger_driver_refresh_async(user.get('role'), user.get('full_name'),
                                     ip=client_ip())
        trigger_ob_refresh_async(user.get('role'), user.get('full_name'),
                                 ip=client_ip())
    except Exception:
        pass
    try:
        from modules.routes_receptionist import trigger_receptionist_sync_async
        trigger_receptionist_sync_async(user.get('role'), user.get('full_name'),
                                        ip=client_ip())
    except Exception:
        pass


def _establish_session(user, branch_code, branch_name):
    """Buat sesi penuh setelah MFA berhasil. Return (csrf, is_ho)."""
    session.clear()
    session['user_role'] = user['role']
    session['user_name'] = user['username']
    session['full_name'] = user['full_name']
    session['branch_code'] = branch_code
    session['branch_name'] = branch_name
    session.permanent = True
    csrf = _csrf()
    is_ho = False
    try:
        from modules.admin_scope import is_ho_admin as _is_ho
        is_ho = bool(_is_ho())
    except Exception:
        is_ho = user.get('role') == 'admin'
    return csrf, is_ho


def _login_payload(user, branch_code, branch_name, extra=None, policy=None):
    csrf, is_ho = _establish_session(user, branch_code, branch_name)
    _post_login_sync(user)
    flags = {
        'mfa_disabled_by_admin': False,
        'mfa_override': core.override_for_user(user),
        'mfa_enrolled': core.mfa_enrolled(user),
    }
    try:
        if policy is not None:
            flags = core.mfa_admin_flags(user, policy)
        else:
            flags = core.mfa_admin_flags(user)
    except Exception:
        pass
    payload = {
        'status': 'success',
        'user': {
            'role': user['role'],
            'user_name': user['username'],
            'full_name': user['full_name'],
            'branch_code': branch_code,
            'branch_name': branch_name,
            'is_ho_admin': is_ho,
            **flags,
        },
        'csrf_token': csrf,
        'home': home_for_role(user['role']),
    }
    if extra:
        payload.update(extra)
    return payload


def _audit(action, user_name, new_data=None, ip=None):
    try:
        log_activity_async(None, action, 'user', user_name,
                           new_data=new_data, ip=ip or client_ip())
    except Exception:
        pass


def _fmt_dt(value):
    if not value:
        return None
    if hasattr(value, 'strftime'):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    return str(value)


def _mfa_user_row(u):
    return {
        'username': u.get('username'),
        'full_name': u.get('full_name'),
        'role': u.get('role'),
        'branch_code': u.get('branch_code'),
        'is_active': bool(u.get('is_active')),
        'mfa_enabled': bool(u.get('mfa_enabled')),
        'mfa_enrolled_at': _fmt_dt(u.get('mfa_enrolled_at')),
        'mfa_override': core.override_for_user(u),
        'mfa_override_at': _fmt_dt(u.get('mfa_override_at')),
        'mfa_override_by': u.get('mfa_override_by') or None,
    }


def _scope_allows_target(user):
    """Admin Pusat boleh semua; Admin Cabang hanya non-admin di cabangnya."""
    if is_ho_admin():
        return True
    if str((user or {}).get('role') or '').strip().lower() == 'admin':
        return False
    try:
        codes, all_b = admin_branches()
    except Exception:
        return False
    if all_b:
        return True
    allowed = {str(c or '').strip().upper() for c in (codes or []) if c}
    branch = str((user or {}).get('branch_code') or '').strip().upper()
    return bool(branch) and branch in allowed


def _fetch_target_or_error(username):
    user, conn = _fetch_user_by_name(username)
    if not user:
        return None, None, (jsonify({'status': 'error',
                                     'msg': 'User tidak ditemukan.'}), 404)
    if not _scope_allows_target(user):
        try:
            conn.close()
        except Exception:
            pass
        return None, None, scope_denied_response()
    return user, conn, None


def _settings_scope_condition(ho):
    """Kondisi SQL + params untuk GET settings Admin Cabang."""
    if ho:
        return None, []
    try:
        codes, all_b = admin_branches()
    except Exception:
        codes, all_b = [], False
    cond = "role <> 'admin'"
    if all_b:
        return cond, []
    normalized = []
    for code in codes or []:
        code = str(code or '').strip().upper()
        if code and code not in normalized:
            normalized.append(code)
    if not normalized:
        return cond + " AND 1=0", []
    placeholders = ','.join(['%s'] * len(normalized))
    return (cond + " AND UPPER(TRIM(COALESCE(branch_code, ''))) "
            f"IN ({placeholders})", normalized)


def _last_policy_change(conn):
    """Perubahan kebijakan MFA terakhir dari activity_logs (read-only).

    Mengembalikan {'at': ..., 'by': ...} atau None. Kegagalan pembacaan tidak
    boleh menggagalkan panel pengaturan.
    """
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT created_at, user_name FROM activity_logs "
                "WHERE action='mfa_policy_change' "
                "ORDER BY created_at DESC, id DESC LIMIT 1")
            row = cur.fetchone()
        finally:
            cur.close()
    except Exception:
        return None
    if not row:
        return None
    at = row.get('created_at')
    if hasattr(at, 'strftime'):
        at = at.strftime('%Y-%m-%d %H:%M:%S')
    return {'at': str(at) if at else None, 'by': row.get('user_name') or '—'}


def _rate_username():
    pend = _pending()
    return pend['username'] if pend else (session.get('user_name') or '')


def _rate_blocked():
    allowed, retry_after = mfa_rate_check(client_ip(), _rate_username())
    if allowed:
        return None
    return jsonify({
        'status': 'error',
        'code': 'MFA_RATE_LIMITED',
        'msg': f'Terlalu banyak percobaan kode. Coba lagi dalam '
               f'{max(1, retry_after // 60)} menit.',
    }), 429


# ---------------------------------------------------------------------------
# Registrasi route
# ---------------------------------------------------------------------------
def register_mfa_routes(app):

    # ===================== LOGIN DUA LANGKAH =====================
    @app.route('/api/auth/mfa/verify', methods=['POST'])
    def api_mfa_verify():
        pend = _pending()
        if not pend:
            return jsonify({'status': 'error',
                            'msg': 'Tidak ada proses MFA aktif. Silakan login ulang.'}), 401
        if time.time() - pend['at'] > PENDING_MAX_AGE:
            _clear_pending()
            return jsonify({'status': 'error', 'code': 'MFA_EXPIRED',
                            'msg': 'Waktu verifikasi habis. Silakan login ulang.'}), 401
        if pend.get('mode') != 'verify':
            return jsonify({'status': 'error', 'code': 'MFA_MODE_INVALID',
                            'msg': 'Sesi ini bukan untuk verifikasi MFA. '
                                   'Muat ulang halaman login.'}), 409

        blocked = _rate_blocked()
        if blocked:
            return blocked

        data = _body()
        code = str(data.get('code') or '').strip()
        recovery = str(data.get('recovery_code') or '').strip()
        if not code and not recovery:
            return jsonify({'status': 'error', 'msg': 'Kode verifikasi wajib diisi.'}), 400

        user, conn = _fetch_user(pend['uid'])
        if not user or not user.get('is_active'):
            _clear_pending()
            return jsonify({'status': 'error',
                            'msg': 'Akun tidak aktif. Hubungi Admin.'}), 403
        if not user.get('mfa_enabled') or not user.get('mfa_secret'):
            _clear_pending()
            return jsonify({'status': 'error', 'code': 'MFA_NOT_ENROLLED',
                            'msg': 'MFA belum aktif untuk akun ini. Silakan login ulang.'}), 409

        cur = conn.cursor(dictionary=True)
        ok = False
        used_recovery = False
        try:
            if recovery:
                ok = _consume_recovery_code(cur, user['id'], recovery)
                used_recovery = ok
            else:
                secret = core.decrypt_secret(user.get('mfa_secret'))
                if not secret:
                    _clear_pending()
                    try:
                        conn.close()
                    except Exception:
                        pass
                    return jsonify({'status': 'error', 'code': 'MFA_SECRET_INVALID',
                                    'msg': 'Data MFA rusak. Minta Admin mereset MFA akun Anda.'}), 409
                step = core.match_step(secret, code, last_step=user.get('mfa_last_step'))
                if step is not None:
                    # Anti-replay atomik: hanya berhasil bila step ini lebih
                    # baru dari yang tersimpan. Dua request paralel dengan kode
                    # yang sama tidak bisa dua-duanya lolos.
                    cur.execute(
                        "UPDATE users SET mfa_last_step=%s WHERE id=%s "
                        "AND (mfa_last_step IS NULL OR mfa_last_step < %s)",
                        (step, user['id'], step))
                    ok = cur.rowcount > 0
            if ok:
                conn.commit()
            else:
                conn.rollback()
        except Exception as exc:
            log.exception('[mfa] verifikasi gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error', 'msg': 'Verifikasi gagal. Coba lagi.'}), 500
        finally:
            try:
                cur.close()
            except Exception:
                pass

        if not ok:
            try:
                conn.close()
            except Exception:
                pass
            mfa_fail(client_ip(), pend['username'])
            _audit('mfa_verify_failed', pend['username'],
                   {'via': 'recovery' if recovery else 'totp'})
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah atau sudah kedaluwarsa.'}), 401

        mfa_success(client_ip(), pend['username'])
        branch_code = pend.get('branch_code') or user.get('branch_code')
        branch_name = pend.get('branch_name') or ''
        # Validasi ulang cabang (bisa saja dinonaktifkan saat proses MFA).
        try:
            from modules.branch_manager import get_branch, DEFAULT_BRANCH_CODE
            branch = get_branch(branch_code or DEFAULT_BRANCH_CODE)
            if not branch or not branch.get('is_active'):
                _clear_pending()
                return jsonify({'status': 'error',
                                'msg': 'Cabang tidak aktif. Hubungi Admin.'}), 403
            branch_code, branch_name = branch['code'], branch['name']
        except Exception as exc:
            note('mfa.branch_recheck', exc, critical=True)

        _clear_pending()
        policy = None
        try:
            policy = core.policy_from_db(conn)
        except Exception:
            policy = None
        payload = _login_payload(
            user, branch_code, branch_name,
            {'mfa': True, 'recovery_used': used_recovery}, policy=policy)
        if used_recovery:
            try:
                conn2 = get_master_connection()
                cur2 = conn2.cursor(dictionary=True)
                payload['recovery_left'] = _recovery_left(cur2, user['id'])
                cur2.close()
                conn2.close()
            except Exception:
                pass
        _audit('login', pend['username'], {'mfa': True, 'via': 'recovery' if used_recovery else 'totp'})
        try:
            conn.close()
        except Exception:
            pass
        return jsonify(payload)

    @app.route('/api/auth/mfa/enroll/start', methods=['POST'])
    def api_mfa_enroll_start():
        pend = _pending()
        if not pend:
            return jsonify({'status': 'error',
                            'msg': 'Tidak ada proses MFA aktif. Silakan login ulang.'}), 401
        if time.time() - pend['at'] > PENDING_MAX_AGE:
            _clear_pending()
            return jsonify({'status': 'error', 'code': 'MFA_EXPIRED',
                            'msg': 'Waktu pendaftaran habis. Silakan login ulang.'}), 401
        if pend.get('mode') != 'enroll':
            return jsonify({'status': 'error', 'code': 'MFA_MODE_INVALID',
                            'msg': 'Akun ini sudah terdaftar MFA. Masukkan kode '
                                   'verifikasi, bukan mendaftar ulang.'}), 409
        secret = core.generate_secret()
        session['mfa_pending_secret'] = core.encrypt_secret(secret)
        uri = core.otpauth_uri(secret, pend['username'])
        return jsonify({
            'status': 'success',
            'secret': secret,
            'otpauth_uri': uri,
            'qr': core.qr_svg_data_uri(uri),
            'issuer': core.ISSUER,
            'account': pend['username'],
            'digits': core.DIGITS,
            'period': core.PERIOD,
            'recovery_count': core.RECOVERY_COUNT,
        })

    @app.route('/api/auth/mfa/enroll/confirm', methods=['POST'])
    def api_mfa_enroll_confirm():
        pend = _pending()
        if not pend:
            return jsonify({'status': 'error',
                            'msg': 'Tidak ada proses MFA aktif. Silakan login ulang.'}), 401
        if time.time() - pend['at'] > PENDING_MAX_AGE:
            _clear_pending()
            return jsonify({'status': 'error', 'code': 'MFA_EXPIRED',
                            'msg': 'Waktu pendaftaran habis. Silakan login ulang.'}), 401
        if pend.get('mode') != 'enroll':
            return jsonify({'status': 'error', 'code': 'MFA_MODE_INVALID',
                            'msg': 'Sesi ini bukan untuk pendaftaran MFA. '
                                   'Muat ulang halaman login.'}), 409

        blocked = _rate_blocked()
        if blocked:
            return blocked

        blob = session.get('mfa_pending_secret')
        secret = core.decrypt_secret(blob)
        if not secret:
            return jsonify({'status': 'error', 'code': 'MFA_ENROLL_RESTART',
                            'msg': 'Sesi pendaftaran tidak ditemukan. Muat ulang halaman.'}), 400

        code = str(_body().get('code') or '').strip()
        step = core.match_step(secret, code)
        if step is None:
            mfa_fail(client_ip(), pend['username'])
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah. Pastikan jam ponsel otomatis dan '
                                   'masukkan kode terbaru.'}), 401

        user, conn = _fetch_user(pend['uid'])
        if not user or not user.get('is_active'):
            _clear_pending()
            return jsonify({'status': 'error', 'msg': 'Akun tidak aktif.'}), 403
        if user.get('mfa_enabled') or user.get('mfa_secret'):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error', 'code': 'MFA_ALREADY_ENROLLED',
                            'msg': 'MFA sudah aktif. Muat ulang halaman login.'}), 409

        cur = conn.cursor(dictionary=True)
        policy = None
        encrypted_secret = core.encrypt_secret(secret)
        try:
            cur.execute(
                "UPDATE users SET mfa_enabled=1, mfa_secret=%s, "
                "mfa_enrolled_at=NOW(), mfa_last_step=%s WHERE id=%s",
                (encrypted_secret, step, user['id']))
            codes = _issue_recovery_codes(cur, user['id'])
            conn.commit()
            try:
                policy = core.policy_from_db(conn)
            except Exception:
                policy = None
        except Exception as exc:
            log.exception('[mfa] simpan pendaftaran gagal untuk %s', pend.get('username'))
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal menyimpan pendaftaran MFA.'}), 500
        finally:
            try:
                cur.close()
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass

        mfa_success(client_ip(), pend['username'])
        user['mfa_enabled'] = 1
        user['mfa_secret'] = encrypted_secret
        branch_code = pend.get('branch_code') or user.get('branch_code')
        branch_name = pend.get('branch_name') or ''
        _clear_pending()
        payload = _login_payload(
            user, branch_code, branch_name,
            {'mfa': True, 'enrolled': True, 'recovery_codes': codes},
            policy=policy)
        _audit('mfa_enroll', pend['username'], {'role': user.get('role')})
        _audit('login', pend['username'], {'mfa': True, 'enrolled': True})
        return jsonify(payload)

    # ===================== STATUS & SELF-SERVICE =====================
    @app.route('/api/auth/mfa/status')
    @login_required
    def api_mfa_status():
        user, conn = _fetch_user_by_name(session.get('user_name'))
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        pol = core.policy_from_db(conn)
        req = core.requirement_for_user(user, pol)
        cur = conn.cursor(dictionary=True)
        left = _recovery_left(cur, user['id'])
        try:
            cur.close()
            conn.close()
        except Exception:
            pass
        ov = core.override_for_user(user)
        disabled = ov == core.OVERRIDE_DISABLED
        return jsonify({
            'status': 'success',
            'enabled': bool(user.get('mfa_enabled')),
            'enrolled_at': user.get('mfa_enrolled_at'),
            'policy': pol['policy'],
            'policy_label': core.POLICY_LABELS.get(pol['policy'], pol['policy']),
            'required_for_me': bool(req.get('required')),
            'can_disable': (ov not in (core.OVERRIDE_REQUIRED,
                                       core.OVERRIDE_DISABLED)
                            and not (pol['policy'] == core.POLICY_REQUIRED
                                     and req.get('role_required'))),
            'override': ov,
            'disabled_by_admin': (disabled
                                  and pol['policy'] != core.POLICY_OFF),
            'disabled_by': (user.get('mfa_override_by') if disabled else None),
            'disabled_at': (_fmt_dt(user.get('mfa_override_at'))
                            if disabled else None),
            'recovery_left': left,
            'grace_days_left': req.get('grace_days_left', 0),
            'issuer': core.ISSUER,
            'digits': core.DIGITS,
            'period': core.PERIOD,
            'recovery_count': core.RECOVERY_COUNT,
        })

    @app.route('/api/auth/mfa/setup/start', methods=['POST'])
    @login_required
    @stepup_required
    def api_mfa_setup_start():
        username = session.get('user_name')
        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        if (core.override_for_user(user) == core.OVERRIDE_DISABLED
                and core.mfa_enrolled(user)):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_DISABLED_BY_ADMIN',
                'msg': 'MFA dinonaktifkan oleh Admin. Gunakan reaktivasi MFA '
                       'dari Profil Saya.'}), 409
        if user.get('mfa_enabled') and user.get('mfa_secret'):
            # Rotasi authenticator: buktikan dulu kode dari perangkat LAMA.
            # Step-up PIN saja tidak cukup — PIN adalah faktor yang sama
            # dengan login, sehingga sesi yang dicuri + PIN tidak boleh bisa
            # mengganti MFA tanpa TOTP lama.
            data = _body()
            code = str(data.get('code') or '').strip()
            recovery = str(data.get('recovery_code') or '').strip()
            if not code and not recovery:
                try:
                    conn.close()
                except Exception:
                    pass
                return jsonify({
                    'status': 'error', 'code': 'MFA_CURRENT_CODE_REQUIRED',
                    'msg': 'Masukkan kode 6 digit dari authenticator lama '
                           'untuk mengganti perangkat MFA.'}), 401
            blocked = _rate_blocked()
            if blocked:
                try:
                    conn.close()
                except Exception:
                    pass
                return blocked
            cur = conn.cursor(dictionary=True)
            ok = False
            try:
                if recovery:
                    ok = _consume_recovery_code(cur, user['id'], recovery)
                else:
                    old_secret = core.decrypt_secret(user.get('mfa_secret'))
                    step = (core.match_step(old_secret, code,
                                            last_step=user.get('mfa_last_step'))
                            if old_secret else None)
                    if step is not None:
                        cur.execute(
                            "UPDATE users SET mfa_last_step=%s WHERE id=%s "
                            "AND (mfa_last_step IS NULL OR mfa_last_step < %s)",
                            (step, user['id'], step))
                        ok = cur.rowcount > 0
                if ok:
                    conn.commit()
                else:
                    conn.rollback()
            except Exception as exc:
                log.exception('[mfa] verifikasi kode lama gagal')
                try:
                    conn.rollback()
                except Exception:
                    pass
            finally:
                try:
                    cur.close()
                except Exception:
                    pass
                try:
                    conn.close()
                except Exception:
                    pass
            if not ok:
                mfa_fail(client_ip(), username)
                return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                                'msg': 'Kode authenticator lama salah atau '
                                       'sudah dipakai.'}), 401
        else:
            try:
                conn.close()
            except Exception:
                pass
        secret = core.generate_secret()
        session['mfa_setup_secret'] = core.encrypt_secret(secret)
        uri = core.otpauth_uri(secret, username)
        return jsonify({
            'status': 'success',
            'secret': secret,
            'otpauth_uri': uri,
            'qr': core.qr_svg_data_uri(uri),
            'issuer': core.ISSUER,
            'account': username,
            'digits': core.DIGITS,
            'period': core.PERIOD,
            'recovery_count': core.RECOVERY_COUNT,
        })

    @app.route('/api/auth/mfa/setup/confirm', methods=['POST'])
    @login_required
    @stepup_required
    def api_mfa_setup_confirm():
        username = session.get('user_name')
        secret = core.decrypt_secret(session.get('mfa_setup_secret'))
        if not secret:
            return jsonify({'status': 'error', 'code': 'MFA_ENROLL_RESTART',
                            'msg': 'Sesi pendaftaran tidak ditemukan. Ulangi.'}), 400
        blocked = _rate_blocked()
        if blocked:
            return blocked
        code = str(_body().get('code') or '').strip()
        step = core.match_step(secret, code)
        if step is None:
            mfa_fail(client_ip(), username)
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah. Masukkan kode terbaru dari aplikasi.'}), 401

        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        after_admin_disable = (core.override_for_user(user)
                               == core.OVERRIDE_DISABLED)
        cur = conn.cursor(dictionary=True)
        try:
            update_sql = (
                "UPDATE users SET mfa_enabled=1, mfa_secret=%s, "
                "mfa_enrolled_at=NOW(), mfa_last_step=%s")
            if after_admin_disable:
                update_sql += (", mfa_override='inherit', "
                               "mfa_override_at=NULL, mfa_override_by=NULL")
            update_sql += " WHERE id=%s"
            cur.execute(
                update_sql,
                (core.encrypt_secret(secret), step, user['id']))
            codes = _issue_recovery_codes(cur, user['id'])
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] simpan setup gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error', 'msg': 'Gagal menyimpan MFA.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
        session.pop('mfa_setup_secret', None)
        mfa_success(client_ip(), username)
        _audit('mfa_enroll', username,
               {'via': 'profile',
                'after_admin_disable': after_admin_disable})
        return jsonify({'status': 'success', 'recovery_codes': codes,
                        'recovery_count': len(codes)})

    @app.route('/api/auth/mfa/disable', methods=['POST'])
    @login_required
    @stepup_required
    def api_mfa_disable():
        username = session.get('user_name')
        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        ov = core.override_for_user(user)
        if ov == core.OVERRIDE_REQUIRED:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_REQUIRED_BY_ADMIN',
                'msg': 'MFA diwajibkan oleh Admin dan tidak dapat '
                       'dinonaktifkan sendiri.'}), 403
        if ov == core.OVERRIDE_DISABLED:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_DISABLED_BY_ADMIN',
                'msg': 'MFA sudah dinonaktifkan oleh Admin.'}), 409
        pol = core.policy_from_db(conn)
        req = core.requirement_for_user(user, pol)
        if pol['policy'] == core.POLICY_REQUIRED and req.get('role_required'):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error', 'code': 'MFA_REQUIRED_POLICY',
                            'msg': 'MFA diwajibkan untuk role Anda oleh Admin, '
                                   'tidak dapat dinonaktifkan sendiri.'}), 403

        blocked = _rate_blocked()
        if blocked:
            try:
                conn.close()
            except Exception:
                pass
            return blocked

        data = _body()
        code = str(data.get('code') or '').strip()
        recovery = str(data.get('recovery_code') or '').strip()
        cur = conn.cursor(dictionary=True)
        ok = False
        try:
            if recovery:
                ok = _consume_recovery_code(cur, user['id'], recovery)
            else:
                secret = core.decrypt_secret(user.get('mfa_secret'))
                step = (core.match_step(secret, code,
                                        last_step=user.get('mfa_last_step'))
                        if secret else None)
                ok = step is not None
                if ok:
                    cur.execute(
                        "UPDATE users SET mfa_last_step=%s WHERE id=%s "
                        "AND (mfa_last_step IS NULL OR mfa_last_step < %s)",
                        (step, user['id'], step))
                    ok = cur.rowcount > 0
            if ok:
                cur.execute(
                    "UPDATE users SET mfa_enabled=0, mfa_secret=NULL, "
                    "mfa_enrolled_at=NULL, mfa_last_step=NULL WHERE id=%s",
                    (user['id'],))
                cur.execute("DELETE FROM mfa_recovery_codes WHERE user_id=%s",
                            (user['id'],))
                conn.commit()
            else:
                conn.rollback()
        except Exception as exc:
            log.exception('[mfa] nonaktifkan gagal')
            try:
                conn.rollback()
            except Exception:
                pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        if not ok:
            mfa_fail(client_ip(), username)
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah. MFA tidak dinonaktifkan.'}), 401
        mfa_success(client_ip(), username)
        _audit('mfa_disable', username)
        return jsonify({'status': 'success', 'msg': 'MFA berhasil dinonaktifkan.'})

    @app.route('/api/auth/mfa/recovery/regenerate', methods=['POST'])
    @login_required
    @stepup_required
    def api_mfa_recovery_regenerate():
        username = session.get('user_name')
        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        if core.override_for_user(user) == core.OVERRIDE_DISABLED:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_DISABLED_BY_ADMIN',
                'msg': 'MFA dinonaktifkan oleh Admin. Buat ulang kode '
                       'pemulihan tidak tersedia.'}), 409
        if not user.get('mfa_enabled') or not user.get('mfa_secret'):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'MFA belum aktif untuk akun ini.'}), 400

        blocked = _rate_blocked()
        if blocked:
            try:
                conn.close()
            except Exception:
                pass
            return blocked

        code = str(_body().get('code') or '').strip()
        secret = core.decrypt_secret(user.get('mfa_secret'))
        step = (core.match_step(secret, code, last_step=user.get('mfa_last_step'))
                if secret else None)
        if step is None:
            try:
                conn.close()
            except Exception:
                pass
            mfa_fail(client_ip(), username)
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah.'}), 401

        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "UPDATE users SET mfa_last_step=%s WHERE id=%s "
                "AND (mfa_last_step IS NULL OR mfa_last_step < %s)",
                (step, user['id'], step))
            if cur.rowcount == 0:
                conn.rollback()
                mfa_fail(client_ip(), username)
                return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                                'msg': 'Kode sudah dipakai. Tunggu kode berikutnya.'}), 401
            codes = _issue_recovery_codes(cur, user['id'])
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] regenerate gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal membuat kode pemulihan baru.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
        _audit('mfa_recovery_regenerate', username)
        return jsonify({'status': 'success', 'recovery_codes': codes,
                        'recovery_count': len(codes)})

    @app.route('/api/auth/mfa/reenable', methods=['POST'])
    @login_required
    @stepup_required
    def api_mfa_reenable():
        username = session.get('user_name')
        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        if core.override_for_user(user) != core.OVERRIDE_DISABLED:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_NOT_DISABLED',
                'msg': 'MFA tidak sedang dinonaktifkan oleh Admin.'}), 409
        if not core.mfa_enrolled(user):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_NOT_ENROLLED',
                'msg': 'Akun belum terdaftar MFA. Daftarkan authenticator '
                       'baru dari Profil Saya.'}), 400

        blocked = _rate_blocked()
        if blocked:
            try:
                conn.close()
            except Exception:
                pass
            return blocked

        code = str(_body().get('code') or '').strip()
        secret = core.decrypt_secret(user.get('mfa_secret'))
        if not secret:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({
                'status': 'error', 'code': 'MFA_SECRET_INVALID',
                'msg': 'Data MFA rusak. Minta Admin mereset MFA akun Anda.'}), 409
        step = core.match_step(secret, code,
                               last_step=user.get('mfa_last_step'))
        if step is None:
            try:
                conn.close()
            except Exception:
                pass
            mfa_fail(client_ip(), username)
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode salah atau sudah kedaluwarsa.'}), 401

        cur = conn.cursor(dictionary=True)
        ok = False
        try:
            cur.execute(
                "UPDATE users SET mfa_last_step=%s WHERE id=%s "
                "AND (mfa_last_step IS NULL OR mfa_last_step < %s)",
                (step, user['id'], step))
            if cur.rowcount > 0:
                cur.execute(
                    "UPDATE users SET mfa_override='inherit', "
                    "mfa_override_at=NULL, mfa_override_by=NULL WHERE id=%s",
                    (user['id'],))
                conn.commit()
                ok = True
            else:
                conn.rollback()
        except Exception as exc:
            log.exception('[mfa] reaktivasi gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal mengaktifkan kembali MFA.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        if not ok:
            mfa_fail(client_ip(), username)
            return jsonify({'status': 'error', 'code': 'MFA_INVALID',
                            'msg': 'Kode sudah dipakai. Tunggu kode berikutnya.'}), 401
        mfa_success(client_ip(), username)
        _audit('mfa_reenable', username, {'role': user.get('role')})
        return jsonify({'status': 'success',
                        'msg': 'Verifikasi dua langkah diaktifkan kembali.'})

    # ===================== ADMIN =====================
    @app.route('/api/security/mfa/settings', methods=['GET'])
    @role_required(['admin'])
    def api_mfa_settings_get():
        ho = bool(is_ho_admin())
        conn = get_master_connection()
        if not conn:
            return jsonify({'status': 'error', 'msg': 'Database tidak tersedia.'}), 500
        pol = core.policy_from_db(conn)
        scope_cond, scope_params = _settings_scope_condition(ho)
        active_where = "is_active=TRUE"
        users_where = ""
        if scope_cond:
            active_where += f" AND {scope_cond}"
            users_where = f"WHERE {scope_cond}"
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT role, COUNT(*) AS total, "
                "SUM(CASE WHEN mfa_enabled=1 THEN 1 ELSE 0 END) AS enrolled "
                f"FROM users WHERE {active_where} GROUP BY role ORDER BY role",
                tuple(scope_params) if scope_cond else None)
            roles = cur.fetchall() or []
            cur.execute(
                "SELECT username, full_name, role, branch_code, is_active, "
                "mfa_enabled, mfa_enrolled_at, mfa_override, "
                "mfa_override_at, mfa_override_by FROM users "
                f"{users_where} ORDER BY role, username LIMIT 1000",
                tuple(scope_params) if scope_cond else None)
            users = cur.fetchall() or []
            cur.execute(
                "SELECT COUNT(*) AS total, "
                "SUM(CASE WHEN mfa_enabled=1 THEN 1 ELSE 0 END) AS enrolled "
                f"FROM users WHERE {active_where}",
                tuple(scope_params) if scope_cond else None)
            totals = cur.fetchone() or {}
            last_change = _last_policy_change(conn) if ho else None
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        # Role yang dikenal kode + role yang benar-benar ada di DB.
        known = list(core.KNOWN_ROLES)
        for row in roles:
            role = row.get('role')
            if role and role not in known:
                known.append(role)
        required = set(pol['required_roles'])
        return jsonify({
            'status': 'success',
            'policy': pol['policy'],
            'policy_label': core.POLICY_LABELS.get(pol['policy'], pol['policy']),
            'policies': [{'value': p, 'label': core.POLICY_LABELS[p]}
                         for p in core.POLICIES],
            'required_roles': sorted(required),
            'grace_days': pol['grace_days'],
            'grace_days_left': round(core.grace_days_left(pol), 1),
            'enforced_at': pol['enforced_at'].strftime('%Y-%m-%d %H:%M:%S')
                           if pol.get('enforced_at') else None,
            'excluded_roles': list(core.EXCLUDED_ROLES),
            'last_change': last_change,
            'roles': [{'role': r.get('role'),
                       'total': int(r.get('total') or 0),
                       'enrolled': int(r.get('enrolled') or 0),
                       'required': r.get('role') in required} for r in roles],
            'known_roles': known,
            'users': [_mfa_user_row(u) for u in users],
            'stats': {'total': int(totals.get('total') or 0),
                      'enrolled': int(totals.get('enrolled') or 0)},
        })

    @app.route('/api/security/mfa/settings', methods=['PUT'])
    @role_required(['admin'])
    @stepup_required
    def api_mfa_settings_put():
        if not is_ho_admin():
            return scope_denied_response()
        data = _body()
        policy = str(data.get('policy') or '').strip().lower()
        if policy not in core.POLICIES:
            return jsonify({'status': 'error',
                            'msg': 'Kebijakan tidak dikenal.'}), 400
        roles = core.parse_roles(data.get('required_roles'))
        try:
            grace = int(data.get('grace_days'))
        except Exception:
            grace = None
        if grace is None or grace < 0 or grace > 365:
            return jsonify({'status': 'error',
                            'msg': 'Masa tenggang harus 0–365 hari.'}), 400

        conn = get_master_connection()
        if not conn:
            return jsonify({'status': 'error', 'msg': 'Database tidak tersedia.'}), 500
        old = core.policy_from_db(conn)
        cur = conn.cursor()
        try:
            values = {
                'mfa_policy': policy,
                'mfa_required_roles': ','.join(roles),
                'mfa_grace_days': str(grace),
            }
            for key, value in values.items():
                cur.execute(
                    "INSERT INTO system_config (config_key, config_value) "
                    "VALUES (%s, %s) ON DUPLICATE KEY UPDATE "
                    "config_value=VALUES(config_value)", (key, value))
            # Mulai ulang masa tenggang bila kebijakan/daftar role berubah.
            changed = (old['policy'] != policy
                       or set(old['required_roles']) != set(roles))
            if policy == core.POLICY_REQUIRED and changed:
                cur.execute(
                    "INSERT INTO system_config (config_key, config_value) "
                    "VALUES ('mfa_enforced_at', NOW()) ON DUPLICATE KEY UPDATE "
                    "config_value=VALUES(config_value)")
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] simpan kebijakan gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal menyimpan kebijakan MFA.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        _audit('mfa_policy_change', session.get('user_name'),
               {'old': {'policy': old['policy'],
                        'required_roles': old['required_roles'],
                        'grace_days': old['grace_days']},
                'new': {'policy': policy, 'required_roles': roles,
                        'grace_days': grace}})
        return jsonify({'status': 'success',
                        'msg': 'Kebijakan MFA disimpan.',
                        'policy': policy,
                        'required_roles': roles,
                        'grace_days': grace})

    @app.route('/api/security/mfa/users/<username>/disable', methods=['POST'])
    @role_required(['admin'])
    @stepup_required
    def api_mfa_user_disable(username):
        user, conn, err = _fetch_target_or_error(username)
        if err:
            return err
        actor = session.get('user_name')
        if str(username or '').strip().lower() == str(actor or '').strip().lower():
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Tidak dapat menonaktifkan MFA akun sendiri.'}), 403
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE users SET mfa_override=%s, mfa_override_at=NOW(), "
                "mfa_override_by=%s WHERE id=%s",
                ('disabled', actor, user['id']))
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] disable user gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal menonaktifkan MFA user.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
        _audit('mfa_user_disable', username,
               {'by': actor, 'role': user.get('role'),
                'branch_code': user.get('branch_code'),
                'enrolled': core.mfa_enrolled(user)})
        return jsonify({
            'status': 'success',
            'mfa_override': core.OVERRIDE_DISABLED,
            'msg': f'MFA {username} dinonaktifkan. Pendaftaran TOTP tetap tersimpan.',
        })

    @app.route('/api/security/mfa/users/<username>/enable', methods=['POST'])
    @role_required(['admin'])
    @stepup_required
    def api_mfa_user_enable(username):
        user, conn, err = _fetch_target_or_error(username)
        if err:
            return err
        actor = session.get('user_name')
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE users SET mfa_override=%s, mfa_override_at=NOW(), "
                "mfa_override_by=%s WHERE id=%s",
                ('required', actor, user['id']))
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] enable user gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal mengaktifkan MFA user.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
        _audit('mfa_user_enable', username,
               {'by': actor, 'role': user.get('role'),
                'branch_code': user.get('branch_code'),
                'enrolled': core.mfa_enrolled(user)})
        return jsonify({
            'status': 'success',
            'mfa_override': core.OVERRIDE_REQUIRED,
            'msg': f'MFA {username} diwajibkan oleh Admin.',
        })

    @app.route('/api/security/mfa/users/<username>/reveal', methods=['POST'])
    @role_required(['admin'])
    @stepup_required
    def api_mfa_user_reveal(username):
        user, conn, err = _fetch_target_or_error(username)
        if err:
            return err
        if not core.mfa_enrolled(user):
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error', 'code': 'MFA_NOT_ENROLLED',
                            'msg': 'User belum terdaftar MFA.'}), 400
        secret = core.decrypt_secret(user.get('mfa_secret'))
        if not secret:
            try:
                conn.close()
            except Exception:
                pass
            return jsonify({'status': 'error', 'code': 'MFA_SECRET_INVALID',
                            'msg': 'Data MFA user rusak. Lakukan reset MFA.'}), 409
        try:
            conn.close()
        except Exception:
            pass
        account = user.get('username') or username
        uri = core.otpauth_uri(secret, account)
        qr = core.qr_svg_data_uri(uri)
        _audit('mfa_secret_reveal', username,
               {'by': session.get('user_name'), 'role': user.get('role'),
                'branch_code': user.get('branch_code')})
        resp = jsonify({
            'status': 'success',
            'qr': qr,
            'secret': secret,
            'otpauth_uri': uri,
            'account': account,
            'issuer': core.ISSUER,
        })
        resp.headers['Cache-Control'] = 'no-store'
        return resp

    @app.route('/api/security/mfa/users/<username>/reset', methods=['POST'])
    @role_required(['admin'])
    @stepup_required
    def api_mfa_user_reset(username):
        if not is_ho_admin():
            return scope_denied_response()
        user, conn = _fetch_user_by_name(username)
        if not user:
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan.'}), 404
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE users SET mfa_enabled=0, mfa_secret=NULL, "
                "mfa_enrolled_at=NULL, mfa_last_step=NULL, "
                "mfa_override='inherit', mfa_override_at=NULL, "
                "mfa_override_by=NULL WHERE id=%s",
                (user['id'],))
            cur.execute("DELETE FROM mfa_recovery_codes WHERE user_id=%s",
                        (user['id'],))
            conn.commit()
        except Exception as exc:
            log.exception('[mfa] reset user gagal')
            try:
                conn.rollback()
            except Exception:
                pass
            return jsonify({'status': 'error',
                            'msg': 'Gagal mereset MFA user.'}), 500
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
        _audit('mfa_reset', username,
               {'by': session.get('user_name'), 'role': user.get('role')})
        return jsonify({'status': 'success',
                        'msg': f"MFA {username} direset. User akan mendaftar ulang saat login."})
