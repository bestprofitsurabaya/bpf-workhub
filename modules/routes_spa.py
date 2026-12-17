"""Routes for the Vue 3 SPA (v2.0).

- /api/auth/*  : JSON auth (session-based, CSRF-aware) untuk SPA.
- /api/trips*  : JSON endpoints log perjalanan (dipakai view SPA Trips).
- /app/*       : serve SPA bundle (static/app) dengan fallback ke index.html.
"""
from modules.integrity import note
import os
import secrets
import time

from flask import jsonify, request, session, send_from_directory

from modules.helpers import role_required, log_activity_async, home_for_role, login_rate_check, login_fail, login_success, client_ip, save_file, safe_float
from modules.config import get_db_connection, get_master_connection
from modules.stepup import stepup_required
from modules.approvals import gate_approval  # v2.36.0
from modules.pin_security import verify_pin, is_pin_hash, hash_pin  # v2.74.0 pentest hardening

SPA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'app')
# v2.48.0: PWA mobile (Driver/OB/Security) — folder terpisah agar tidak ikut bundle SPA
MOBILE_DIR = os.environ.get('BPF_MOBILE_DIR') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mobile')

# Asset ber-hash (Vite) bisa di-cache lama; index.html wajib no-cache.
_SPA_IMMUTABLE_HINTS = ('/assets/', '.js', '.css', '.svg', '.png', '.woff2', '.ico')


def _ensure_csrf():
    """Pastikan session punya csrf_token (untuk header X-CSRF-Token SPA)."""
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(16)
    return session['csrf_token']


def _client_ip():
    return client_ip()


_MFA_FLAG_DEFAULTS = {
    'mfa_disabled_by_admin': False,
    'mfa_override': 'inherit',
    'mfa_enrolled': False,
}


def _mfa_flags_from_row(row, policy=None):
    """Flag MFA aman untuk payload auth; gagal apa pun → default aman."""
    default = dict(_MFA_FLAG_DEFAULTS)
    try:
        from modules import mfa as mfa_core
        if not row:
            return default
        if isinstance(policy, str):
            policy = {'policy': policy}
        if not isinstance(policy, dict):
            return default
        flags = mfa_core.mfa_admin_flags(row, policy)
        return {key: flags.get(key, default[key]) for key in default}
    except Exception:
        return default


def _current_mfa_flags():
    """Baca flag MFA user sesi dari master; error DB tidak memecah bootstrap."""
    default = dict(_MFA_FLAG_DEFAULTS)
    conn = None
    try:
        from modules import mfa as mfa_core
        username = session.get('user_name')
        if not username:
            return default
        conn = get_master_connection()
        if not conn:
            return default
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT mfa_enabled, mfa_secret, mfa_override FROM users "
                "WHERE username=%s", (username,))
            row = cur.fetchone()
        finally:
            try:
                cur.close()
            except Exception:
                pass
        if not row:
            return default
        pol = mfa_core.policy_from_db(conn)
        return _mfa_flags_from_row(row, pol)
    except Exception as exc:
        try:
            note('spa.mfa_flags', exc, critical=True)
        except Exception:
            pass
        return default
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def notify_finance_task(row):
    """Beri tahu Finance (realtime) bahwa klaim sudah siap dicairkan.

    Event dikirim ke room `finance_board` yang hanya bisa dimasuki role
    finance/admin. Dipanggil HANYA setelah transisi status ke verified_ga
    benar-benar terjadi — bukan saat halaman dibuka.
    """
    from modules.realtime import emit_event
    emit_event(
        'new_finance_task',
        {
            'id': row['id'],
            'display_id': row.get('display_id'),
            'nominal': row.get('nominal'),
        },
        room='finance_board',
    )


def register_spa_routes(app):

    # ================================================================
    # PWA Mobile — /m/ : shell statik (login PIN + role driver/ob/security)
    # ================================================================
    @app.route('/m/')
    @app.route('/m/<path:path>')
    def mobile_app(path=''):
        if not os.path.isdir(MOBILE_DIR):
            return 'Mobile app belum terpasang (folder mobile/ kosong).', 503
        # v2.123.0 — tautan pendek /m/agenda membuka shell yang sama; tab
        # Agenda dipilih oleh skrip berdasarkan path.
        if path.rstrip('/') == 'agenda':
            resp = send_from_directory(MOBILE_DIR, 'index.html')
            resp.headers['Cache-Control'] = 'no-store'
            return resp
        if path:
            full = os.path.join(MOBILE_DIR, path)
            if not os.path.isfile(full):
                return 'Not found', 404
            resp = send_from_directory(MOBILE_DIR, path)
            if path == 'sw.js' or path == 'manifest.webmanifest':
                resp.headers['Cache-Control'] = 'no-cache'
            else:
                resp.headers['Cache-Control'] = 'public, max-age=86400'
            return resp
        resp = send_from_directory(MOBILE_DIR, 'index.html')
        resp.headers['Cache-Control'] = 'no-store'
        return resp



    # ================================================================
    # AUTH (JSON) — sesi sama dengan login klasik
    # ================================================================
    @app.route('/api/auth/me')
    def api_auth_me():
        _ensure_csrf()
        if session.get('user_role'):
            # v2.37.0: flag Admin Pusat utk SPA (admin cabang tak bisa ganti cabang).
            _is_ho = session.get('user_role') == 'admin'
            if _is_ho:
                try:
                    from modules.admin_scope import is_ho_admin as _is_ho_fn
                    _is_ho = bool(_is_ho_fn())
                except Exception as exc:
                    _is_ho = False
                    note('spa.ho_admin', exc, critical=True)
            return jsonify({
                'authenticated': True,
                'user': {
                    'role': session.get('user_role'),
                    'user_name': session.get('user_name'),
                    'full_name': session.get('full_name'),
                    'branch_code': session.get('branch_code'),
                    'branch_name': session.get('branch_name'),
                    'is_ho_admin': _is_ho,
                    **_current_mfa_flags(),
                },
                'csrf_token': session.get('csrf_token'),
                'home': home_for_role(session.get('user_role')),
            })
        # v2.112.0 — sesi pending MFA: PIN benar, menunggu langkah kedua.
        if session.get('mfa_pending_user'):
            return jsonify({
                'authenticated': False,
                'mfa_pending': True,
                'mfa_mode': session.get('mfa_pending_mode') or 'verify',
                'username': session.get('mfa_pending_user'),
                'csrf_token': session.get('csrf_token'),
            })
        return jsonify({'authenticated': False, 'csrf_token': session.get('csrf_token')})

    @app.route('/api/auth/login', methods=['POST'])
    def api_auth_login():
        data = request.get_json(silent=True) or {}
        username = str(data.get('username', '')).strip()
        pin = str(data.get('pin', '')).strip()
        if not username or not pin:
            return jsonify({'status': 'error', 'msg': 'Username dan PIN wajib diisi'}), 400

        # Rate limit anti brute-force (ISO/IEC 27001 A.8.5) — sama dengan login klasik
        ip = _client_ip()
        allowed, retry_after = login_rate_check(ip, username)
        if not allowed:
            return jsonify({'status': 'error', 'msg': f'Terlalu banyak percobaan. Coba lagi dalam {retry_after // 60} menit.'}), 429

        conn = get_master_connection()
        if not conn:
            return jsonify({'status': 'error', 'msg': 'Database tidak tersedia'}), 500
        try:
            cursor = conn.cursor(dictionary=True)
            # v2.74.0 (pentest hardening): PIN tidak lagi dibandingkan di SQL
            # (plaintext legacy bocor via dump/backup/log). Akun diambil by
            # username, PIN diverifikasi di Python — hash PBKDF2 baru atau
            # plaintext lama — dan PIN plaintext yang cocok langsung
            # lazy-upgrade ke hash saat login sukses (migrasi tanpa reset).
            cursor.execute("SELECT * FROM users WHERE username=%s AND is_active=TRUE", (username,))
            user = cursor.fetchone()
            if user and not verify_pin(user.get('pin'), pin):
                user = None
            if user and not is_pin_hash(user.get('pin')):
                try:
                    cursor.execute("UPDATE users SET pin=%s WHERE id=%s",
                                   (hash_pin(pin), user['id']))
                    conn.commit()
                except Exception as _e:
                    print(f'[auth] lazy pin rehash gagal: {username}: {_e}')
            if user:
                # v2.47: catat login terakhir untuk audit (kolom lama kosong —
                # tidak pernah diisi kode). Gagal audit tidak memblokir login.
                try:
                    cursor.execute("UPDATE users SET last_login=NOW() WHERE id=%s", (user['id'],))
                    conn.commit()
                except Exception as _e:
                    print(f'[auth] last_login gagal: {username}: {_e}')
            cursor.close(); conn.close()
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500
        if not user:
            login_fail(ip, username)
            return jsonify({'status': 'error', 'msg': 'Username atau PIN salah'}), 401

        # Multi-cabang: tentukan cabang user; cabang nonaktif → tolak login
        from modules.branch_manager import get_branch, DEFAULT_BRANCH_CODE
        branch_code = (user.get('branch_code') or '').strip() or DEFAULT_BRANCH_CODE
        branch = get_branch(branch_code)
        if not branch or not branch.get('is_active'):
            login_fail(ip, username)
            return jsonify({'status': 'error',
                            'msg': 'Cabang tidak aktif atau tidak terdaftar. Hubungi Admin.'}), 403

        # v2.112.0 — MFA TOTP: langkah kedua sebelum sesi penuh diberikan.
        # Kebijakan dibaca dari system_config (off/optional/required_roles).
        # Bila pembacaan kebijakan gagal, user yang SUDAH mendaftar tetap
        # diminta verifikasi (fail-closed untuk akun ber-MFA).
        try:
            from modules.mfa import requirement_for_user
            _mfa = requirement_for_user(user)
        except Exception as _e:
            print(f'[auth] cek MFA gagal: {username}: {_e}')
            _enrolled = bool(user.get('mfa_enabled'))
            _mfa = {'required': _enrolled, 'mode': 'verify' if _enrolled else None}
        if _mfa.get('required'):
            login_success(ip, username)
            session.clear()
            session['mfa_pending_user'] = user['username']
            session['mfa_pending_uid'] = int(user['id'])
            session['mfa_pending_role'] = user['role']
            session['mfa_pending_branch'] = branch['code']
            session['mfa_pending_branch_name'] = branch['name']
            session['mfa_pending_at'] = time.time()
            session['mfa_pending_mode'] = _mfa.get('mode') or 'verify'
            # v2.136.2 — JANGAN `permanent`. Flask mengirim ulang cookie sesi
            # permanent di SETIAP response (SESSION_REFRESH_EACH_REQUEST),
            # sehingga request yang dikirim sebelum enroll/start (mis.
            # /api/auth/me atau aset service worker) bisa menimpa cookie yang
            # baru berisi `mfa_pending_secret` → "Sesi pendaftaran tidak
            # ditemukan". Sesi pending hanya hidup 10 menit; sesi penuh
            # setelah MFA tetap permanent (lihat _establish_session).
            session.permanent = False
            _ensure_csrf()
            log_activity_async(None, 'mfa_challenge', 'user', user['username'],
                               new_data={'mode': session['mfa_pending_mode']},
                               ip=client_ip())
            return jsonify({
                'status': 'mfa_required',
                'mode': session['mfa_pending_mode'],
                'username': user['username'],
                'msg': ('Daftarkan aplikasi authenticator untuk melanjutkan.'
                        if session['mfa_pending_mode'] == 'enroll'
                        else 'Masukkan kode 6 digit dari aplikasi authenticator.'),
            })

        login_success(ip, username)
        session.clear()
        session['user_role'] = user['role']
        session['user_name'] = user['username']
        session['full_name'] = user['full_name']
        session['branch_code'] = branch['code']
        session['branch_name'] = branch['name']
        session.permanent = True
        csrf = _ensure_csrf()
        log_activity_async(None, 'login', 'user', user['username'], ip=client_ip())
        # v2.37.0: admin per-cabang (`admin_<kode>`) terkunci ke cabangnya —
        # abaikan cabang terakhir yang dipakai sesi admin sebelumnya.
        is_ho = False
        try:
            from modules.admin_scope import is_ho_admin as _is_ho
            is_ho = bool(_is_ho())
        except Exception:
            is_ho = user['role'] == 'admin'
        # v2.22.1: sinkronisasi sheet Driver & OB/Security otomatis di
        # background saat login (ga_hr/admin) — gagal tidak menghalangi login.
        try:
            from modules.routes_overtime import (trigger_driver_refresh_async,
                                                  trigger_ob_refresh_async)
            trigger_driver_refresh_async(user['role'], user['full_name'],
                                         ip=client_ip())
            trigger_ob_refresh_async(user['role'], user['full_name'],
                                     ip=client_ip())
        except Exception:
            pass  # sinkronisasi gagal tidak boleh menghalangi login
        # v2.41.1: sheet pelamar & in-out karyawan ikut disync saat login
        # receptionis/admin (fire-and-forget, debounce 30 detik).
        try:
            from modules.routes_receptionist import trigger_receptionist_sync_async
            trigger_receptionist_sync_async(user['role'], user['full_name'],
                                            ip=client_ip())
        except Exception:
            pass  # sinkronisasi gagal tidak boleh menghalangi login
        _mfa_flags = _mfa_flags_from_row(user, _mfa.get('policy'))
        return jsonify({
            'status': 'success',
            'user': {'role': user['role'], 'user_name': user['username'], 'full_name': user['full_name'],
                     'branch_code': branch['code'], 'branch_name': branch['name'],
                     'is_ho_admin': is_ho,
                     **_mfa_flags},
            'csrf_token': csrf,
            'home': home_for_role(user['role']),
        })

    @app.route('/api/auth/logout', methods=['POST'])
    def api_auth_logout():
        role = session.get('user_role')
        full_name = session.get('full_name') or session.get('user_name')
        # v2.22.1: sinkronisasi sheet Driver & OB/Security di background saat
        # logout (ga_hr/admin) — gagal tidak menghalangi logout.
        try:
            from modules.routes_overtime import (trigger_driver_refresh_async,
                                                  trigger_ob_refresh_async)
            trigger_driver_refresh_async(role, full_name, ip=client_ip())
            trigger_ob_refresh_async(role, full_name, ip=client_ip())
        except Exception:
            pass  # sinkronisasi gagal tidak boleh menghalangi logout
        # v2.41.1: sheet pelamar & in-out karyawan ikut disync saat logout
        # receptionis/admin (fire-and-forget, debounce 30 detik).
        try:
            from modules.routes_receptionist import trigger_receptionist_sync_async
            trigger_receptionist_sync_async(role, full_name, ip=client_ip())
        except Exception:
            pass  # sinkronisasi gagal tidak boleh menghalangi logout
        session.clear()
        return jsonify({'status': 'success'})

    # ================================================================
    # TRIPS (JSON) — list + verify + reject
    # ================================================================
    @app.route('/api/trips')
    @role_required(['ga', 'finance', 'admin'])
    def api_trips_list():
        try:
            driver_filter = request.args.get('driver', '').strip()
            date_filter = request.args.get('date', '').strip()
            status_filter = request.args.get('status', '').strip()
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            query = """SELECT tm.id, tm.display_id, tm.driver_name, tm.trip_date, tm.status,
                       tm.km_awal, tm.km_akhir, tm.verified_by, tm.verified_at,
                       (SELECT COUNT(*) FROM trip_details WHERE trip_master_id = tm.id) AS total_routes
                       FROM trip_masters tm WHERE 1=1"""
            params = []
            if driver_filter:
                query += " AND tm.driver_name LIKE %s"; params.append(f"%{driver_filter}%")
            if date_filter:
                query += " AND tm.trip_date = %s"; params.append(date_filter)
            if status_filter in ('pending', 'verified_ga', 'rejected'):
                query += " AND tm.status = %s"; params.append(status_filter)
            query += " ORDER BY tm.created_at DESC LIMIT 200"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify({'data': rows})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/trips/verify/<int:trip_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    def api_trip_verify(trip_id):
        try:
            # verified_by selalu dari session — jangan pernah percaya input klien (anti audit forgery)
            admin_name = (session.get('full_name') or session.get('user_name') or 'GA Officer').strip()
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE trip_masters SET status='verified_ga', verified_by=%s, verified_at=NOW() "
                "WHERE id=%s AND status='pending'",
                (admin_name, trip_id))
            affected = cursor.rowcount
            conn.commit()
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error',
                                'msg': f'Trip #{trip_id} tidak ditemukan atau sudah diverifikasi/ditolak.'}), 409
            log_activity_async(trip_id, 'trip_verify', 'ga', admin_name, ip=client_ip())
            return jsonify({'status': 'success', 'msg': f'Trip #{trip_id} diverifikasi'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/trips/reject/<int:trip_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    def api_trip_reject(trip_id):
        try:
            data = request.get_json(silent=True) or {}
            reason = (data.get('reason') or 'Tidak valid').strip()
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE trip_masters SET status='rejected', rejection_reason=%s "
                "WHERE id=%s AND status='pending'",
                (reason, trip_id))
            affected = cursor.rowcount
            conn.commit()
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error',
                                'msg': f'Trip #{trip_id} tidak ditemukan atau sudah diproses.'}), 409
            log_activity_async(trip_id, 'trip_reject', 'ga', session.get('user_name', 'GA Officer'),
                               new_data={'reason': reason}, ip=client_ip())
            return jsonify({'status': 'success', 'msg': f'Trip #{trip_id} ditolak'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # QUEUE KERJA (JSON) — antrean approve GA / payout / archive / reject
    # Nama pelaku diambil dari session (anti audit-trail forgery),
    # bukan dari body/query seperti endpoint klasik.
    # ================================================================
    def _queue_actor():
        # v2.121.0: audit trail tidak boleh diisi nama generik. Bila sesi tidak
        # punya nama sama sekali, endpoint menolak (401) daripada menulis
        # "Admin"/"GA Officer" yang tidak bisa dipertanggungjawabkan.
        return (session.get('full_name') or session.get('user_name') or '').strip()

    def _queue_actor_or_401():
        actor = _queue_actor()
        if not actor:
            return None, (jsonify({'status': 'error',
                                   'msg': 'Sesi tidak lengkap — silakan login ulang.'}), 401)
        return actor, None

    @app.route('/api/queue')
    @role_required(['ga', 'finance', 'admin'])
    def api_queue():
        try:
            tab = request.args.get('tab', 'ga')
            if tab not in ('ga', 'finance', 'driver_confirm'):
                tab = 'ga'
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cols = "id, display_id, driver_name, nopol, vehicle_type, bbm_type, nominal, liter, odo_km, ml_anomaly_flag, created_at"
            # v2.107.0: baris voucher (label SPBU rekanan) punya alur sendiri
            # (verifikasi → tagihan periode), jadi tidak dicampur ke antrean
            # klaim/kasbon yang berujung pencairan ke driver.
            not_voucher = " AND COALESCE(voucher_value, 0) = 0"
            if tab == 'finance':
                cursor.execute(f"SELECT {cols} FROM transactions WHERE status='verified_ga' AND (is_dummy=0 OR is_dummy IS NULL){not_voucher} ORDER BY created_at ASC")
            elif tab == 'driver_confirm':
                cursor.execute(f"SELECT {cols} FROM transactions WHERE status='os_finance' AND (is_dummy=0 OR is_dummy IS NULL){not_voucher} ORDER BY created_at ASC")
            else:
                cursor.execute(f"SELECT {cols} FROM transactions WHERE status IN ('pending','modified') AND (is_dummy=0 OR is_dummy IS NULL){not_voucher} ORDER BY created_at ASC")
            rows = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(rows)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/queue/approve-ga/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    @stepup_required
    def api_queue_approve_ga(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            # v2.36.0: ACC berjenjang — klaim masih menunggu/ditolak atasan
            # (Chief Driver) → proses ditahan (409).
            _gconn = get_db_connection()
            if not _gconn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            try:
                allowed, resp = gate_approval(_gconn, 'bbm', tx_id)
            finally:
                try:
                    _gconn.close()
                except Exception:
                    pass
            if not allowed:
                return resp
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            # Transaksi ber-flag anomali ML wajib verifikasi penuh (foto bukti)
            # dari modal detail SPA — tidak boleh di-approve cepat dari antrean.
            cursor.execute("SELECT ml_anomaly_flag FROM transactions WHERE id=%s", (tx_id,))
            prow = cursor.fetchone()
            if prow and prow.get('ml_anomaly_flag'):
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} ber-flag anomali ML — wajib verifikasi penuh (foto bukti) dari baris antrean.'}), 409
            cursor.execute("UPDATE transactions SET status='verified_ga', ga_approved_by=%s, ga_approved_at=NOW(), approved_by_user=%s WHERE id=%s AND status IN ('pending','modified') AND COALESCE(voucher_value, 0) = 0", (actor, actor, tx_id))
            affected = cursor.rowcount
            conn.commit()
            if affected > 0:
                try:
                    cursor.execute("SELECT driver_name, display_id FROM transactions WHERE id=%s", (tx_id,))
                    row = cursor.fetchone()
                    if row:
                        from modules.notifications import push_driver_notification
                        push_driver_notification(row[0], 'claim', 'approved', f'Klaim {row[1]} Anda disetujui GA', row[1])
                except Exception as ne:
                    print(f"[notify] approve error: {ne}")
                # Task 4: klaim kini masuk antrean Finance — beri tahu realtime.
                # Jalur notifikasi driver tidak boleh menghalangi event ini.
                try:
                    cursor.execute("SELECT id, display_id, nominal FROM transactions WHERE id=%s", (tx_id,))
                    finance_row = cursor.fetchone()
                    if finance_row:
                        notify_finance_task(finance_row)
                except Exception as ne:
                    print(f"[finance notify] approve error: {ne}")
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan atau sudah diproses.'}), 409
            log_activity_async(tx_id, 'ga_approve', 'ga', actor, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Klaim #{tx_id} disetujui GA!'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/anomaly-clear/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    @stepup_required
    def api_queue_anomaly_clear(tx_id):
        """v2.49.3 (audit): GA bersihkan flag anomali SETELAH verifikasi pENUH.

        Wajib step-up PIN (modal PIN 10 menit) — sama seangkatan aksi uang.
        Finance kemudian boleh payout karena anomali sudah disaksikan GA.
        """
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE transactions SET anomaly_cleared_by=%s, anomaly_cleared_at=NOW() "
                "WHERE id=%s AND ml_anomaly_flag=1", (actor, tx_id))
            affected = cursor.rowcount
            conn.commit()
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': 'Transaksi tidak ber-flag anomali / tidak ada.'}), 409
            log_activity_async(tx_id, 'anomaly_clear', 'ga', actor, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Anomali #{tx_id} dikonfirmasi terverifikasi oleh {actor}.'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/payout/<int:tx_id>', methods=['POST'])
    @role_required(['finance', 'admin'])
    @stepup_required
    def api_queue_payout(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            # v2.49.3 (audit): klaim ber-flag anomali wajib sudah di-clear GA
            # (verifikasi foto penuh + PIN) sebelum uang keluar — joint sign-off.
            cursor.execute("SELECT ml_anomaly_flag, anomaly_cleared_by, display_id FROM transactions WHERE id=%s", (tx_id,))
            txrow = cursor.fetchone()
            if txrow and txrow.get('ml_anomaly_flag') and not txrow.get('anomaly_cleared_by'):
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg':
                                (f"Transaksi #{txrow.get('display_id') or tx_id} ber-flag anomali — "
                                 "wajib di-clear GA (verifikasi foto penuh) sebelum pencairan.")}), 409
            cursor = conn.cursor()
            cursor.execute("UPDATE transactions SET status='os_finance', finance_payout_by=%s, finance_payout_at=NOW(), payout_by_user=%s WHERE id=%s AND status='verified_ga' AND COALESCE(voucher_value, 0) = 0", (actor, actor, tx_id))
            affected = cursor.rowcount
            conn.commit()
            if affected > 0:
                try:
                    cursor.execute("SELECT driver_name, display_id FROM transactions WHERE id=%s", (tx_id,))
                    row = cursor.fetchone()
                    if row:
                        from modules.notifications import push_driver_notification
                        push_driver_notification(row[0], 'claim', 'paid', f'Dana klaim {row[1]} sudah dicairkan Finance', row[1])
                except Exception as ne:
                    print(f"[notify] payout error: {ne}")
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan atau sudah diproses.'}), 409
            log_activity_async(tx_id, 'finance_payout', 'finance', actor, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Dana #{tx_id} dicairkan!'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/archive/<int:tx_id>', methods=['POST'])
    @role_required(['finance', 'admin'])
    def api_queue_archive(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute("UPDATE transactions SET status='archived', archived_by=%s, archived_at=NOW(), archived_by_user=%s WHERE id=%s AND status='os_finance'", (actor, actor, tx_id))
            affected = cursor.rowcount
            conn.commit()
            if affected > 0:
                try:
                    cursor.execute("SELECT driver_name, display_id FROM transactions WHERE id=%s", (tx_id,))
                    row = cursor.fetchone()
                    if row:
                        from modules.notifications import push_driver_notification
                        push_driver_notification(row[0], 'claim', 'archived', f'Klaim {row[1]} selesai & diarsipkan', row[1])
                except Exception as ne:
                    print(f"[notify] archive error: {ne}")
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan atau sudah diproses.'}), 409
            log_activity_async(tx_id, 'archive', 'finance', actor, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Transaksi #{tx_id} diarsipkan!'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/reject/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    def api_queue_reject(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        data = request.get_json(silent=True) or {}
        reason = str(data.get('reason') or 'Tanpa alasan').strip()[:500]
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT driver_name, display_id FROM transactions WHERE id=%s", (tx_id,))
            tx = cursor.fetchone()
            cursor.execute("UPDATE transactions SET status='rejected', rejection_reason=%s WHERE id=%s AND status <> 'rejected'", (reason, tx_id))
            affected = cursor.rowcount
            conn.commit()
            if affected > 0 and tx:
                try:
                    from modules.notifications import push_driver_notification
                    push_driver_notification(tx['driver_name'], 'claim', 'rejected', f'Klaim {tx["display_id"]} ditolak: {reason}', tx['display_id'])
                except Exception as ne:
                    print(f"[notify] reject error: {ne}")
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan atau sudah ditolak.'}), 409
            log_activity_async(tx_id, 'reject', 'ga', actor, new_data={'reason': reason}, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Klaim #{tx_id} ditolak'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/verify/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    @stepup_required
    def api_queue_verify(tx_id):
        """Verifikasi mendalam dari SPA (pengganti form klasik /admin action=verify).
        Termasuk jalur verifikasi transaksi ber-flag anomali ML: GA/Admin memeriksa
        foto bukti & mengonfirmasi eksplisit (confirm_anomaly) — kontrol ISO 9001.
        """
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        # v2.121.0: jalur verifikasi penuh dulu bisa melewati ACC atasan.
        # Samakan gate dengan approve-ga — klaim yang masih menunggu/tolak
        # Chief Driver tidak boleh berubah menjadi verified_ga dari sini.
        _gconn = get_db_connection()
        if not _gconn:
            return jsonify({'status': 'error', 'msg': 'DB error'}), 500
        try:
            allowed, resp = gate_approval(_gconn, 'bbm', tx_id)
        finally:
            try:
                _gconn.close()
            except Exception:
                pass
        if not allowed:
            return resp
        data = request.form or (request.get_json(silent=True) or {})
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT ml_anomaly_flag, status, nopol FROM transactions WHERE id=%s", (tx_id,))
            tx = cursor.fetchone()
            if not tx:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan.'}), 404
            if tx['status'] not in ('pending', 'modified'):
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Status saat ini ({tx["status"]}) tidak bisa diverifikasi.'}), 409
            if tx.get('ml_anomaly_flag') and str(data.get('confirm_anomaly', '')).strip().lower() not in ('1', 'true', 'yes', 'on'):
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Transaksi ber-flag anomali ML — centang konfirmasi setelah memeriksa foto bukti.'}), 422

            is_error = 1 if str(data.get('mypertamina_error', '')).strip().lower() in ('1', 'true', 'on') else 0
            foto_mypertamina = None
            uploaded = request.files.get('foto_mypertamina')
            if uploaded and uploaded.filename:
                foto_mypertamina = save_file(uploaded, 'ADMIN_MYPTM', tx.get('nopol') or '', app.config['UPLOAD_FOLDER'])
                if not foto_mypertamina:
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': 'Foto MyPertamina gagal disimpan (format tidak didukung).'}), 400
            cursor.execute("UPDATE transactions SET is_mypertamina_error=%s, foto_mypertamina_admin=%s, status='verified_ga', ga_approved_by=%s, ga_approved_at=NOW(), approved_by_user=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s",
                           (is_error, foto_mypertamina, actor, actor, tx_id))
            conn.commit()
            cursor.close(); conn.close()
            log_activity_async(tx_id, 'verify', 'ga', actor, new_data={'is_mypertamina_error': is_error}, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Klaim #{tx_id} diverifikasi & disetujui GA!'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/modify/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    def api_queue_modify(tx_id):
        """Perbaiki data transaksi dari SPA (pengganti form klasik /admin action=modify).
        Perubahan menandai status 'modified' untuk review ulang."""
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        data = request.get_json(silent=True) or {}
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute("SELECT status FROM transactions WHERE id=%s", (tx_id,))
            row = cursor.fetchone()
            if not row:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan.'}), 404
            if row[0] not in ('pending', 'modified'):
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Status saat ini ({row[0]}) tidak bisa dimodifikasi.'}), 409
            nominal = safe_float(data.get('nominal'), -1)
            odo_km = int(safe_float(data.get('odo_km'), -1))
            if nominal < 0 or odo_km < 0:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Nominal dan ODO harus angka valid.'}), 422
            cursor.execute("UPDATE transactions SET vehicle_type=%s, bbm_type=%s, nominal=%s, odo_km=%s, spbu_type=%s, status='modified', updated_at=CURRENT_TIMESTAMP WHERE id=%s",
                           (str(data.get('vehicle_type', ''))[:50], str(data.get('bbm_type', ''))[:30],
                            nominal, odo_km, str(data.get('spbu_type', ''))[:20], tx_id))
            conn.commit()
            cursor.close(); conn.close()
            log_activity_async(tx_id, 'modify', 'ga', actor, new_data={'nominal': nominal, 'odo_km': odo_km}, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Data klaim #{tx_id} diperbaiki (status modified — review ulang)'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # DETAIL TRANSAKSI (JSON) — untuk modal verifikasi mendalam di SPA
    # ================================================================
    @app.route('/api/transactions/detail/<int:tx_id>')
    # wave-18A: chief_driver ditambahkan — kebutuhan foto bukti kendaraan/klaim driver
    # pada modal konfirmasi tugas di Dashboard Chief Driver
    @role_required(['ga', 'finance', 'admin', 'chief_driver'])
    def api_tx_detail(tx_id):
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM transactions WHERE id=%s", (tx_id,))
            tx = cursor.fetchone()
            if not tx:
                cursor.close(); conn.close()
                return jsonify({'error': 'Transaksi tidak ditemukan'}), 404
            photos = []
            for field, label in [('foto_odo_sebelum', 'ODO Sebelum'), ('foto_nota_odo_sesudah', 'Nota + ODO Sesudah'),
                                 ('foto_struk', 'Struk'), ('foto_struk_dispenser', 'Dispenser'),
                                 ('foto_mypertamina_admin', 'MyPertamina (Admin)')]:
                if tx.get(field):
                    photos.append({'label': label, 'url': '/uploads/' + str(tx[field])})
            cursor.close(); conn.close()
            # wave-17: rantai verifikasi per-peran (waktu + aktor per tahap).
            # Tanggal dibungkus str() hanya bila terisi (None boleh None).
            _ga_at = tx.get('ga_approved_at')
            _anom_by = tx.get('anomaly_cleared_by'); _anom_at = tx.get('anomaly_cleared_at')
            _fin_at = tx.get('finance_payout_at')
            _sub_by = tx.get('subsidy_linked_by'); _sub_at = tx.get('subsidy_linked_at')
            _arch_at = tx.get('archived_at')
            _mod_by = tx.get('modified_by'); _mod_note = tx.get('modification_note')
            return jsonify({
                'id': tx['id'], 'display_id': tx['display_id'], 'driver_name': tx['driver_name'],
                'nopol': tx['nopol'], 'vehicle_type': tx.get('vehicle_type'), 'bbm_type': tx.get('bbm_type'),
                'nominal': float(tx['nominal'] or 0), 'liter': float(tx['liter'] or 0),
                'price_per_liter': float(tx.get('price_per_liter') or 0),
                'odo_km': float(tx['odo_km'] or 0), 'km_per_liter': float(tx.get('km_per_liter') or 0),
                'spbu_type': tx.get('spbu_type'), 'status': tx['status'],
                'transaction_type': tx.get('transaction_type') or 'CLAIM',
                'cash_request_id': tx.get('cash_request_id'),
                'ml_anomaly_flag': bool(tx.get('ml_anomaly_flag')),
                'is_mypertamina_error': bool(tx.get('is_mypertamina_error')),
                'rejection_reason': tx.get('rejection_reason'),
                'gps_address': tx.get('gps_address'), 'jumlah_appointment': tx.get('jumlah_appointment') or 0,
                'created_at': str(tx['created_at']),
                'ga_approved_by': tx.get('ga_approved_by'), 'finance_payout_by': tx.get('finance_payout_by'),
                'archived_by': tx.get('archived_by'),
                'ga_approved_at': str(_ga_at) if _ga_at else None,
                'anomaly_cleared_by': _anom_by,
                'anomaly_cleared_at': str(_anom_at) if _anom_at else None,
                'finance_payout_at': str(_fin_at) if _fin_at else None,
                'subsidy_linked_by': _sub_by,
                'subsidy_linked_at': str(_sub_at) if _sub_at else None,
                'archived_at': str(_arch_at) if _arch_at else None,
                'modified_by': _mod_by,
                'modification_note': _mod_note,
                'photos': photos,
                # Explicit field for viewing finance-uploaded PDF source files;
                # raster proof remains part of photos/PDF grid.
                'foto_mypertamina_admin': tx.get('foto_mypertamina_admin'),
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # UNVERIFY & DELETE transaksi (JSON) — dari modal detail SPA
    # ================================================================
    @app.route('/api/queue/unverify/<int:tx_id>', methods=['POST'])
    @role_required(['ga', 'admin'])
    def api_queue_unverify(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            # v2.49.3: unverify kembali ke pending → flag anomali dianggap
            # belum disaksikan lagi (hapus clear lama supaya payout kembali
            # tertahan sampai GA meng-clear ulang).
            cursor.execute("UPDATE transactions SET status='pending', anomaly_cleared_by=NULL, "
                           "anomaly_cleared_at=NULL WHERE id=%s AND status='verified_ga'", (tx_id,))
            affected = cursor.rowcount
            conn.commit()
            cursor.close(); conn.close()
            if affected == 0:
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan atau status bukan verified_ga.'}), 409
            log_activity_async(tx_id, 'unverify', 'ga', actor, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Transaksi #{tx_id} dikembalikan ke antrean GA'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/queue/delete/<int:tx_id>', methods=['POST'])
    @role_required(['admin'])
    def api_queue_delete(tx_id):
        actor, denied = _queue_actor_or_401()
        if denied:
            return denied
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM transactions WHERE id=%s", (tx_id,))
            tx = cursor.fetchone()
            if not tx:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': f'Transaksi #{tx_id} tidak ditemukan.'}), 404

            # v2.117.0 — Pusat tidak menghapus permanen tanpa break-glass:
            # alasan wajib + step-up + token sekali pakai + jejak audit.
            # Admin cabang tetap memakai alur normal (tercatat di audit).
            from modules.admin_scope import is_ho_admin
            if is_ho_admin():
                from modules.break_glass import consume as _bg_consume
                data = request.get_json(silent=True) or {}
                ok_bg, bg = _bg_consume(
                    data.get('break_glass_token'),
                    str(session.get('branch_code') or '').strip().upper(),
                    'delete_tx', str(tx_id), actor)
                if not ok_bg:
                    cursor.close(); conn.close()
                    return jsonify({
                        'status': 'error',
                        'msg': f'Break-glass diperlukan: {bg}',
                        'code': 'BREAK_GLASS_REQUIRED',
                    }), 428
                log_activity_async(
                    None, 'break_glass_use', 'admin', actor,
                    new_data={'grant_id': bg.get('id'), 'action': 'delete_tx',
                              'target': str(tx_id), 'reason': bg.get('reason'),
                              'issued_by': bg.get('issued_by')},
                    ip=_client_ip())

            # Hapus file bukti terkait (aman: tidak menggagalkan jika file tak ada)
            import os as _os
            upload_dir = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'uploads')
            for field in ('foto_odo_sebelum', 'foto_nota_odo_sesudah', 'foto_struk', 'foto_struk_dispenser', 'foto_mypertamina_admin'):
                if tx.get(field):
                    try:
                        p = _os.path.join(upload_dir, str(tx[field]))
                        if _os.path.isfile(p):
                            _os.remove(p)
                    except Exception:
                        pass
            cursor.execute("DELETE FROM transactions WHERE id=%s", (tx_id,))
            conn.commit()
            cursor.close(); conn.close()
            log_activity_async(tx_id, 'delete_tx', 'admin', actor, new_data={'display_id': tx['display_id']}, ip=_client_ip())
            return jsonify({'status': 'success', 'msg': f'Transaksi {tx["display_id"]} dihapus permanen'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # SPA — serve bundle + fallback client routing
    # ================================================================
    @app.route('/app/')
    @app.route('/app/<path:path>')
    def spa_app(path=''):
        if not os.path.isfile(os.path.join(SPA_DIR, 'index.html')):
            return ("SPA belum di-build. Jalankan: bash scripts/build-spa.sh, "
                    "lalu rebuild container."), 503
        if path:
            full = os.path.join(SPA_DIR, path)
            if os.path.isfile(full):
                resp = send_from_directory(SPA_DIR, path)
                # Asset ber-hash (Vite) aman di-cache lama; app.py after_request
                # tidak menimpa header yang sudah di-set di sini.
                if any(hint in path for hint in _SPA_IMMUTABLE_HINTS):
                    resp.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
                return resp
        # index.html + fallback client-routing: selalu fresh (no-store dari after_request)
        return send_from_directory(SPA_DIR, 'index.html')
