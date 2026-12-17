"""API Routes - Master Data (Vehicles, BBM, Drivers, Users)"""
from flask import request, jsonify, session
from mysql.connector import IntegrityError
from modules.config import get_db_connection, get_master_connection
from modules.helpers import (log_activity_async, resolve_user_pin,
                             role_required, login_required, random_strong_pin,
                             validate_new_pin)
from modules.pin_security import stored_pin, is_pin_hash  # v2.74.0 pentest hardening
from modules.admin_scope import is_ho_admin, ho_only, scope_denied_response  # v2.37.0: admin per-cabang
from modules.helpers import client_ip
from modules.stepup import stepup_expiry, STEPUP_REQUIRED_MSG, STEPUP_REQUIRED_CODE
from modules.driver_identity import (
    sync_driver_for_user, audit_driver_identity, driver_ref_counts,
    ensure_driver_user_schema, DRIVER_ROLES,
)

# ================================================================
# Konvensi username v2.29.8/9: `{divisi}_{cabang}` — username WAJIB
# diawali token divisi untuk role back-office. Pengecualian:
#   - driver   : username = nama orang (login PWA pendek di HP)
#   - admin    : tetap "admin"
#   - it_*     : role per-cabang, username mengikuti role (it_sby, ...)
#   - legacy   : akun sistem/test lama yang masih dipakai (qa, test_check,
#                e2e_driver) — harus tetap bisa disimpan/ditoggle apa adanya.
# Username yang SUDAH ADA di DB dengan role sama (mis. hasil bulk-create
# marketing lama bernama orang) juga tetap boleh disimpan tanpa rename.
# ================================================================
_USERNAME_LEGACY = ('qa', 'test_check', 'e2e_driver')
_ROLE_USERNAME_PREFIX = {
    'ga': 'ga_',
    'finance': 'finance_',
    'marketing': 'marketing_',
    'ob': 'ob_',
    'security': 'security_',
    'chief_driver': 'chief_driver_',
    'receptionist': 'receptionist_',
    'traineer': 'traineer_',
    'ga_hr': 'gahr_',
    'content_creator': 'content_',
}


def _username_prefix_error(username, role):
    """Pesan error bila username tidak diawali token divisi; None bila valid.

    Hanya berlaku untuk role ber-awalan divisi (lihat peta di atas). Role
    driver/admin/it_* dan akun legacy dibebaskan dari aturan awalan.
    """
    prefix = _ROLE_USERNAME_PREFIX.get(role)
    if not prefix:
        return None
    if username in _USERNAME_LEGACY:
        return None
    if username.startswith(prefix):
        return None
    return (f"Username wajib diawali '{prefix}' sesuai konvensi "
            f"{{divisi}}_{{cabang}} — mis. {prefix}sby (1 orang) / "
            f"{prefix}nama_sby (bila >1 orang per cabang). "
            f"Huruf kecil, angka, dan underscore saja.")


def _username_exists(conn, username, role):
    """True bila (username, role) sudah ada — akun lama tetap boleh disimpan."""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM users WHERE username=%s AND role=%s LIMIT 1",
                       (username, role))
        found = cursor.fetchone() is not None
        cursor.close()
        return found
    except Exception:
        return False


def register_master_api(app):

    @app.route('/api/vehicles')
    @role_required(['ga', 'finance', 'admin'])
    def api_vehicles():
        try:
            conn = get_db_connection()
            if not conn: return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, nopol, vehicle_type, brand, fuel_capacity, bbm_default, initial_odo_km, is_active FROM vehicles WHERE is_active=TRUE ORDER BY vehicle_type, nopol")
            data = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/vehicles/assignable')
    @role_required(['chief_driver', 'ga', 'admin'])
    def api_vehicles_assignable():
        """Kendaraan aktif untuk penugasan appointment (APP 2.0).

        Daftar minimal (nopol + tipe) — bukan data BBM/finansial.
        """
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT nopol, vehicle_type FROM vehicles WHERE is_active=TRUE ORDER BY nopol")
            data = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/bbm_types')
    @role_required(['ga', 'finance', 'admin'])
    def api_bbm_types():
        try:
            conn = get_db_connection()
            if not conn: return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT name, price_per_liter FROM bbm_types WHERE is_active=TRUE ORDER BY name")
            data = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/drivers')
    @login_required
    def api_drivers():
        try:
            conn = get_db_connection()
            if not conn: return jsonify({'error': 'DB error'}), 500
            ensure_driver_user_schema(conn)
            cursor = conn.cursor(dictionary=True)
            # v2.78.0: sertakan tautan akun + nama tampilan agar UI tidak
            # menampilkan nama login (uppercase) sebagai nama orang.
            cursor.execute(
                "SELECT name, display_name, nopol, vehicle_type, bbm_type, is_active, user_id "
                "FROM drivers ORDER BY name")
            data = cursor.fetchall()
            for d in data:
                d['has_account'] = bool(d.get('user_id'))
                d['label'] = d.get('display_name') or d.get('name')
            cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/drivers/audit')
    @role_required(['admin'])
    def api_drivers_audit():
        """Audit konsistensi akun user ↔ profil driver ↔ kendaraan (read-only)."""
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            mconn = get_master_connection()
            if not mconn:
                conn.close()
                return jsonify({'error': 'DB master error'}), 500
            try:
                mc = mconn.cursor(dictionary=True)
                mc.execute("SELECT id, username, full_name, role, branch_code, is_active FROM users")
                users = mc.fetchall()
                mc.close()
            finally:
                mconn.close()
            branch = session.get('branch_code') or ''
            users = [u for u in users
                     if (u.get('branch_code') or '').strip().upper() == branch.strip().upper()]
            result = audit_driver_identity(conn, users)
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT name, display_name, nopol, is_active, user_id FROM drivers ORDER BY name")
            result['drivers'] = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(result)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/drivers/sync', methods=['POST'])
    @role_required(['ga', 'finance', 'admin'])
    def sync_driver():
        try:
            data = request.get_json()
            n = data.get('driver_name', '').strip().upper()
            p = data.get('nopol', '').strip().upper()
            v = data.get('vehicle_type', 'AVANZA')
            b = data.get('bbm_type', 'PERTALITE')
            if not n: return jsonify({'status': 'error', 'msg': 'Nama driver wajib'}), 400
            if not p: p = n
            conn = get_db_connection()
            ensure_driver_user_schema(conn)
            cursor = conn.cursor(dictionary=True)
            # v2.78.0: bila akun user dengan username ini sudah ada, langsung
            # tautkan agar tidak lahir profil driver yatim.
            cursor.execute("SELECT id, full_name FROM users WHERE UPPER(username)=%s LIMIT 1", (n,))
            urow = cursor.fetchone()
            cursor.execute("INSERT INTO drivers (name, nopol, vehicle_type, bbm_type, user_id, display_name) VALUES (%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE nopol=VALUES(nopol), vehicle_type=VALUES(vehicle_type), bbm_type=VALUES(bbm_type), is_active=TRUE, user_id=VALUES(user_id), display_name=VALUES(display_name)", (n, p, v, b, urow['id'] if urow else None, (urow or {}).get('full_name') or ''))
            conn.commit(); cursor.close(); conn.close()
            log_activity_async(0, 'driver_sync', 'admin', 'Admin', new_data={'driver': n, 'nopol': p}, ip=request.remote_addr)
            return jsonify({'status': 'success', 'msg': f'Driver {n} synced'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/drivers/<driver_name>/activate', methods=['POST'])
    @role_required(['ga', 'finance', 'admin'])
    def activate_driver(driver_name):
        try:
            conn = get_db_connection(); cursor = conn.cursor()
            cursor.execute("UPDATE drivers SET is_active = TRUE WHERE name = %s", (driver_name,))
            conn.commit(); cursor.close(); conn.close()
            return jsonify({'status': 'success', 'msg': f'Driver {driver_name} activated'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/drivers/<driver_name>/deactivate', methods=['POST'])
    @role_required(['ga', 'finance', 'admin'])
    def deactivate_driver(driver_name):
        try:
            conn = get_db_connection(); cursor = conn.cursor()
            cursor.execute("UPDATE drivers SET is_active=FALSE WHERE name=%s", (driver_name,))
            conn.commit(); cursor.close(); conn.close()
            return jsonify({'status': 'success', 'msg': f'Driver {driver_name} deactivated'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/drivers/<driver_name>/delete', methods=['POST', 'DELETE'])
    @role_required(['admin'])
    def delete_driver(driver_name):
        try:
            conn = get_db_connection(); cursor = conn.cursor()
            # v2.78.0: driver yang sudah punya riwayat transaksi tidak boleh
            # dihapus permanen (data historis jadi yatim) — nonaktifkan saja.
            refs = driver_ref_counts(conn, driver_name)
            if refs:
                cursor.close(); conn.close()
                return jsonify({'status': 'error',
                                'msg': f'Driver {driver_name} punya {refs} riwayat transaksi — nonaktifkan saja, jangan dihapus'}), 400
            cursor.execute("DELETE FROM drivers WHERE name = %s", (driver_name,))
            conn.commit(); affected = cursor.rowcount; cursor.close(); conn.close()
            if affected > 0: return jsonify({'status': 'success', 'msg': f'Driver {driver_name} dihapus'})
            return jsonify({'status': 'error', 'msg': 'Driver tidak ditemukan'}), 404
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/drivers/pin-reset', methods=['POST'])
    @role_required(['admin'])
    def bulk_reset_driver_pin():
        """Reset PIN massal seluruh user ber-role driver.

        `new_pin` opsional. Bila kosong, server membuat PIN acak kuat dan
        mengembalikannya ke Admin (tidak pernah jatuh ke default 123456).
        ISO/IEC 27001 A.9.4 — kredensial dikelola Admin (audit trail tercatat).
        """
        try:
            data = request.get_json(silent=True) or {}
            new_pin = str(data.get('new_pin') or '').strip()
            generated = False
            if new_pin:
                err = validate_new_pin(new_pin)
                if err:
                    return jsonify({'status': 'error', 'msg': err}), 400
            else:
                new_pin = random_strong_pin()
                generated = True
            conn = get_master_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            # Jumlah total akun driver (untuk laporan), lalu setel PIN semuanya.
            cursor.execute("SELECT COUNT(*) FROM users WHERE role='driver'")
            total = cursor.fetchone()[0]
            # v2.74.0: PIN baru disimpan sebagai hash PBKDF2 (bukan plaintext).
            cursor.execute("UPDATE users SET pin=%s WHERE role='driver'", (stored_pin(new_pin),))
            affected = cursor.rowcount
            conn.commit()
            cursor.close(); conn.close()
            # Jangan catat PIN di audit log (hanya jumlah akun yang berubah).
            log_activity_async(0, 'bulk_driver_pin_reset', 'admin',
                               (session.get('full_name') or session.get('user_name') or 'Admin'),
                               new_data={'total': total, 'changed': affected},
                               ip=request.remote_addr)
            return jsonify({'status': 'success',
                            'msg': (f'PIN {total} akun driver direset ke PIN acak. '
                                    'Salin & distribusikan sekarang.') if generated
                                   else f'PIN {total} akun driver berhasil direset',
                            'pin': new_pin, 'generated': generated, 'total': total})
        except Exception as e:
            print(f'[api-master] bulk_reset_pin error: {e}')
            return jsonify({'status': 'error', 'msg': 'Terjadi kesalahan server'}), 500

    @app.route('/api/users')
    @role_required(['admin'])
    def api_users():
        try:
            conn = get_master_connection(); cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, username, full_name, role, team_name, branch_code, manager_username, is_active, last_login FROM users ORDER BY role, username")
            data = cursor.fetchall(); cursor.close(); conn.close()
            # v2.78.0: sertakan profil driver (nopol/status) agar Admin melihat
            # satu baris = akun + driver + kendaraan, bukan tiga menu terpisah.
            from modules.branch_manager import DEFAULT_BRANCH_CODE
            branches = {(u.get('branch_code') or DEFAULT_BRANCH_CODE).strip().upper()
                        for u in data if u.get('role') in DRIVER_ROLES}
            profiles = {}
            for bc in branches:
                try:
                    bconn = get_db_connection(branch_code=bc)
                except Exception:
                    continue
                if not bconn:
                    continue
                try:
                    ensure_driver_user_schema(bconn)
                    bc_cur = bconn.cursor(dictionary=True)
                    bc_cur.execute(
                        "SELECT user_id, name, display_name, nopol, vehicle_type, bbm_type, is_active "
                        "FROM drivers WHERE user_id IS NOT NULL")
                    for d in bc_cur.fetchall():
                        profiles[d['user_id']] = d
                    bc_cur.close()
                except Exception:
                    pass
                finally:
                    try:
                        bconn.close()
                    except Exception:
                        pass
            for u in data:
                if u.get('role') in DRIVER_ROLES:
                    u['driver_profile'] = profiles.get(u['id'])
            # v2.37.0: admin cabang hanya melihat user cabangnya sendiri.
            if session.get('user_role') == 'admin' and not is_ho_admin():
                from modules.admin_scope import admin_branches
                allowed, _ = admin_branches()
                data = [u for u in data
                        if (u.get('branch_code') or '').strip().upper() in allowed]
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/users/sync', methods=['POST'])
    @role_required(['admin'])
    def sync_user():
        try:
            data = request.get_json()
            u = data.get('username', '').strip(); f = data.get('full_name', '').strip()
            r = data.get('role', 'ga'); a = data.get('is_active', True)
            if r not in ('admin', 'ga', 'finance', 'marketing', 'chief_driver', 'driver', 'ob',
                         'receptionist', 'traineer', 'ga_hr', 'security', 'content_creator',
                         'it_sby', 'it_hu', 'it_jkt2', 'it_bdg', 'it_smg', 'it_mlg', 'it_mdn', 'it_bjm', 'it_plm', 'it_lpg'):
                return jsonify({'status': 'error', 'msg': 'Role tidak valid'}), 400
            if not u or not f: return jsonify({'status': 'error', 'msg': 'Username dan nama wajib'}), 400

            # v2.29.9: username wajib mengikuti konvensi {divisi}_{cabang}
            # (awalan divisi) utk role back-office. Simpan/toggle akun lama
            # yang sudah ada dgn (username, role) sama tetap diperbolehkan.
            prefix_err = _username_prefix_error(u, r)
            if prefix_err:
                conn = get_master_connection()
                ok_existing = _username_exists(conn, u, r) if conn else False
                if conn:
                    conn.close()
                if not ok_existing:
                    return jsonify({'status': 'error', 'msg': prefix_err}), 400

            # PIN hanya diubah bila dikirim eksplisit & tidak kosong (agar
            # toggle is_active / update role / delete tidak menimpa PIN user).
            pin = resolve_user_pin(data.get('pin'))
            pin_was_provided = pin is not None

            # Team hanya diubah bila dikirim eksplisit (agar toggle is_active
            # atau update role tidak menghapus tim marketing yang sudah ada).
            team = None
            if 'team_name' in data:
                team = str(data.get('team_name', '') or '').strip()
                if r == 'marketing':
                    if not team:
                        return jsonify({'status': 'error', 'msg': 'User marketing wajib memiliki tim'}), 400
                    from modules.helpers import get_or_create_team
                    team = get_or_create_team(team)

            # Cabang hanya diubah bila dikirim eksplisit (paritas team_name/pin):
            # toggle aktif/nonaktif atau bulk action tidak menghapus branch_code.
            branch = None
            if 'branch_code' in data:
                branch = str(data.get('branch_code', '') or '').strip() or None

            # v2.36.0 (approval berjenjang): atasan (manager_username) hanya
            # diubah bila dikirim eksplisit — toggle/bulk action tidak menghapus
            # atasan yang sudah ada. Atasan tak dikenal diabaikan diam-diam oleh
            # resolusi rantai (JOIN users) — aman.
            manager = None
            if 'manager_username' in data:
                manager = str(data.get('manager_username', '') or '').strip() or None

            # v2.37.0: admin cabang tidak boleh membuat/mengubah akun admin
            # maupun akun di luar cabangnya (users tinggal di DB master).
            # Target branch di-resolve dulu: dari body, atau dari row existing
            # (by id/username) supaya update-by-id lintas cabang tidak lolos.
            if session.get('user_role') == 'admin' and not is_ho_admin():
                from modules.admin_scope import admin_branches
                allowed, _ = admin_branches()
                tgt_branch = ''
                existing_branch = None
                existing_role = None
                if 'branch_code' in data:
                    tgt_branch = str(data.get('branch_code', '') or '').strip().upper()
                uid_pre = data.get('id')
                conn_m = get_master_connection()
                try:
                    cur_m = conn_m.cursor()
                    if uid_pre is not None:
                        cur_m.execute("SELECT branch_code, role FROM users WHERE id=%s", (uid_pre,))
                    else:
                        cur_m.execute("SELECT branch_code, role FROM users WHERE username=%s", (u,))
                    row_m = cur_m.fetchone()
                    if row_m:
                        existing_branch = (row_m[0] or '').strip().upper() or None
                        existing_role = row_m[1]
                    cur_m.close()
                finally:
                    conn_m.close()
                if (r == 'admin' or existing_role == 'admin'
                        or (tgt_branch and tgt_branch not in allowed)
                        or (existing_branch and existing_branch not in allowed)
                        or (uid_pre is None and not tgt_branch and existing_branch is None)):
                    return jsonify({'status': 'error',
                                    'msg': 'Admin cabang hanya boleh mengelola akun '
                                           'non-admin di cabangnya sendiri.'}), 403

            conn = get_master_connection(); cursor = conn.cursor()
            # v2.78.0: simpan baris lama (username/role/branch) untuk sinkron
            # profil driver + rename cascade setelah update.
            if data.get('id') is not None:
                cursor.execute("SELECT id, username, role, full_name, branch_code FROM users WHERE id=%s", (data.get('id'),))
            else:
                cursor.execute("SELECT id, username, role, full_name, branch_code FROM users WHERE username=%s", (u,))
            _old = cursor.fetchone()
            if team is None or pin is None or branch is None or manager is None:
                cursor.execute("SELECT team_name, pin, branch_code, manager_username FROM users WHERE username=%s OR id=%s", (u, data.get('id')))
                row = cursor.fetchone()
                if team is None:
                    team = row[0] if row else ''
                if pin is None:
                    existing_pin = row[1] if row else None
                    if existing_pin is None:
                        # v2.79: user baru WAJIB diberi PIN eksplisit oleh
                        # Admin — jangan pernah membuat kredensial default.
                        cursor.close(); conn.close()
                        return jsonify({'status': 'error',
                                        'msg': 'PIN 6 digit wajib untuk user baru '
                                               '(jangan gunakan PIN default)'}), 400
                    pin = existing_pin
                if branch is None:
                    branch = row[2] if row else None
                if manager is None:
                    manager = row[3] if row and len(row) > 3 else None

            # PIN plaintext BARU (dikirim Admin) wajib lolos kebijakan.
            # PIN existing (hash maupun plaintext legacy) TIDAK divalidasi —
            # supaya toggle/edit akun lama tidak gagal karena PIN lamanya lemah.
            if pin_was_provided and not is_pin_hash(str(pin)):
                err = validate_new_pin(pin)
                if err:
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': err}), 400

            # Edit user lama dipakai id (bila dikirim) supaya username juga bisa
            # diganti — username adalah kunci login, bukan primary key. Update
            # by-id ini juga menyimpan branch_code yang dipilih Admin.
            # v2.74.0 (pentest hardening): nilai PIN apapun (baru dari Admin
            # ataupun pin legacy yang dipertahankan) ditulis sebagai hash.
            pin = stored_pin(pin)
            uid = data.get('id')
            if uid is not None:
                try:
                    cursor.execute(
                        "UPDATE users SET username=%s, full_name=%s, role=%s, pin=%s, "
                        "team_name=%s, branch_code=%s, manager_username=%s, is_active=%s WHERE id=%s",
                        (u, f, r, pin, team, branch, manager, 1 if a else 0, uid))
                except IntegrityError:
                    conn.rollback()
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': 'Username sudah dipakai user lain'}), 400
                if cursor.rowcount == 0:
                    cursor.close(); conn.close()
                    return jsonify({'status': 'error', 'msg': 'User tidak ditemukan'}), 404
            else:
                cursor.execute("INSERT INTO users (username, full_name, role, pin, team_name, branch_code, manager_username, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE full_name=VALUES(full_name), role=VALUES(role), pin=VALUES(pin), team_name=VALUES(team_name), branch_code=VALUES(branch_code), manager_username=VALUES(manager_username), is_active=VALUES(is_active)", (u, f, r, pin, team, branch, manager, 1 if a else 0))
            new_uid = uid if uid is not None else getattr(cursor, 'lastrowid', None)
            # Baris lama (tuple) — ambil aman meski driver fake hanya 3 kolom.
            old_role = _old[2] if _old and len(_old) > 2 else None
            old_branch = _old[4] if _old and len(_old) > 4 else None
            conn.commit(); cursor.close(); conn.close()
            # v2.78.0: cerminkan ke profil driver (satu akun = satu driver).
            driver_sync = None
            if new_uid and (r in DRIVER_ROLES or old_role in DRIVER_ROLES):
                driver_sync = sync_driver_for_user(
                    new_uid, u, f, r, branch,
                    is_active=bool(a))
                # Pindah cabang: profil driver di cabang lama dinonaktifkan
                # (riwayat tetap utuh, tidak memblokir akun baru).
                if (r in DRIVER_ROLES and old_role in DRIVER_ROLES
                        and (old_branch or '').strip().upper() != (branch or '').strip().upper()):
                    try:
                        oconn = get_db_connection(branch_code=old_branch)
                        if oconn:
                            ensure_driver_user_schema(oconn)
                            oc = oconn.cursor()
                            oc.execute("UPDATE drivers SET is_active=0 WHERE user_id=%s", (new_uid,))
                            oconn.commit(); oc.close(); oconn.close()
                    except Exception:
                        pass
            log_activity_async(0, 'user_sync', 'admin', 'Admin', new_data={'username': u, 'role': r, 'team': team, 'branch_code': branch, 'manager': manager, 'driver_sync': driver_sync}, ip=request.remote_addr)
            msg = f'User {u} saved'
            if driver_sync and driver_sync.get('ok') and driver_sync.get('action') in ('create', 'rename'):
                msg = f'User {u} saved — profil driver ikut disinkronkan ({driver_sync.get("name")})'
            elif driver_sync and not driver_sync.get('ok'):
                msg = f'User {u} saved, tetapi sinkron driver gagal: {driver_sync.get("error")}'
            return jsonify({'status': 'success', 'msg': msg, 'driver_sync': driver_sync})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/users/bulk-create', methods=['POST'])
    @role_required(['admin'])
    def bulk_create_user_accounts():
        """Buat akun login sekaligus (PIN acak aman) untuk:

        - scope 'driver'   : seluruh driver AKTIF di tabel `drivers`
                             yang belum punya akun users (username = nama driver).
        - scope 'marketing': seluruh anggota AKTIF di tabel `marketing_members`
                             (dropdown User di form marketing) yang belum punya akun
                             (username = nama anggota, team_name ikut diset).
        - scope 'all'      : keduanya.

        Idempoten — akun yang sudah ada dilewati (tidak menimpa PIN/role).
        Username dirapikan: huruf kecil tanpa spasi (mis. WICAK → `wicak`),
        full_name memakai huruf kapital awal (title-case, mis. `Wicak`).
        Audit trail: user_bulk_create.
        """
        try:
            data = request.get_json(silent=True) or {}
            scope = str(data.get('scope', 'all') or 'all').strip().lower()
            if scope not in ('driver', 'marketing', 'all'):
                return jsonify({'status': 'error', 'msg': 'Scope tidak valid (driver/marketing/all)'}), 400
            new_pin = str(data.get('pin') or '').strip()
            generated = False
            if new_pin:
                err = validate_new_pin(new_pin)
                if err:
                    return jsonify({'status': 'error', 'msg': err}), 400
            else:
                # v2.79: tidak ada lagi PIN default 123456 — buat PIN acak kuat
                # dan kembalikan ke Admin untuk didistribusikan.
                new_pin = random_strong_pin()
                generated = True
            # v2.74.0 (pentest hardening): PIN disimpan sebagai hash —
            # di-hash SEKALI di luar loop (pbkdf2 mahal, dibuat massal).
            new_pin_hash = stored_pin(new_pin)

            # Data driver/marketing dibaca dari DB cabang aktif (sesi);
            # akun users ditulis ke DB master dengan branch_code cabang aktif.
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            mconn = get_master_connection()
            if not mconn:
                conn.close()
                return jsonify({'status': 'error', 'msg': 'DB master error'}), 500
            cursor = conn.cursor(dictionary=True)
            mcur = mconn.cursor(dictionary=True)
            from modules.branch_manager import DEFAULT_BRANCH_CODE
            branch_code = session.get('branch_code') or DEFAULT_BRANCH_CODE

            created = []
            skipped = []
            driver_accounts = []  # (user_id, username, full_name) — untuk ditautkan

            def _tidy_username(raw):
                """Username rapi: huruf kecil, tanpa spasi/karakter aneh."""
                import re
                return re.sub(r'[^a-z0-9_.]', '', (raw or '').strip().lower())

            def _tidy_fullname(raw):
                """Nama tampilan rapi: title-case (mis. WICAK → Wicak)."""
                return (raw or '').strip().title()

            def _create(name, role, team=''):
                username = _tidy_username(name)
                full_name = _tidy_fullname(name)
                if not username:
                    skipped.append({'name': name or '?', 'reason': 'nama kosong'})
                    return
                mcur.execute("SELECT id FROM users WHERE username=%s", (username,))
                if mcur.fetchone():
                    skipped.append({'name': username, 'reason': 'akun sudah ada'})
                    return
                mcur.execute(
                    "INSERT INTO users (username, full_name, role, pin, team_name, branch_code, is_active) "
                    "VALUES (%s, %s, %s, %s, %s, %s, 1)",
                    (username, full_name[:100], role, new_pin_hash, (team or '')[:100], branch_code))
                created.append({'username': username, 'role': role, 'team': team or '', 'branch_code': branch_code})
                if role in DRIVER_ROLES:
                    driver_accounts.append((mcur.lastrowid, username, full_name))

            if scope in ('driver', 'all'):
                cursor.execute(
                    "SELECT name FROM drivers WHERE is_active=TRUE "
                    "AND name IS NOT NULL AND TRIM(name) <> '' ORDER BY name")
                for row in cursor.fetchall():
                    _create(row['name'], 'driver')

            if scope in ('marketing', 'all'):
                cursor.execute(
                    "SELECT member_name, team_name FROM marketing_members "
                    "WHERE is_active=1 ORDER BY team_name, member_name")
                for row in cursor.fetchall():
                    _create(row['member_name'], 'marketing', row['team_name'])

            mconn.commit()
            # v2.78.0: akun driver baru langsung ditautkan ke profil driver
            # (tidak menunggu audit manual).
            for _uid, _uname, _ufull in driver_accounts:
                sync_driver_for_user(_uid, _uname, _ufull, 'driver', branch_code, True)
            actor = session.get('full_name') or session.get('user_name') or 'Admin'
            log_activity_async(0, 'user_bulk_create', 'admin', actor,
                               new_data={'scope': scope, 'created': len(created),
                                         'skipped': len(skipped),
                                         'branch_code': branch_code},
                               ip=request.remote_addr)
            cursor.close(); conn.close()
            mcur.close(); mconn.close()
            return jsonify({
                'status': 'success',
                'msg': (f'{len(created)} akun dibuat (PIN acak: {new_pin}); '
                        f'{len(skipped)} dilewati — salin PIN sekarang.') if generated
                       else f'{len(created)} akun dibuat (PIN {new_pin}); {len(skipped)} dilewati',
                'created': created,
                'skipped': skipped,
                'pin': new_pin,
                'generated': generated,
            })
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/users/reset-pin', methods=['POST'])
    @role_required(['admin'])
    def reset_user_pin():
        try:
            data = request.get_json()
            username = data.get('username', '').strip(); new_pin = data.get('new_pin', '').strip()
            if not username or not new_pin:
                return jsonify({'status': 'error', 'msg': 'Username dan PIN 6-digit wajib'}), 400
            err = validate_new_pin(new_pin)
            if err:
                return jsonify({'status': 'error', 'msg': err}), 400
            conn = get_master_connection(); cursor = conn.cursor()
            # v2.74.0 (pentest hardening): PIN reset disimpan sebagai hash.
            cursor.execute("UPDATE users SET pin = %s WHERE username = %s", (stored_pin(new_pin), username))
            affected = cursor.rowcount; conn.commit(); cursor.close(); conn.close()
            if affected > 0:
                log_activity_async(0, 'user_reset_pin', 'admin', 'Admin', new_data={'username': username})
                return jsonify({'status': 'success', 'msg': f'PIN untuk {username} berhasil direset'})
            return jsonify({'status': 'error', 'msg': 'User tidak ditemukan'}), 404
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/vehicles/with-nopol')
    @role_required(['ga', 'finance', 'admin'])
    def api_vehicles_with_nopol():
        try:
            conn = get_db_connection()
            if not conn: return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT nopol, vehicle_type, bbm_default FROM vehicles WHERE is_active=1 AND nopol IS NOT NULL AND nopol != '' ORDER BY nopol")
            data = cursor.fetchall(); cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/vehicles/add', methods=['POST'])
    @role_required(['ga', 'finance', 'admin'])
    def api_add_vehicle():
        try:
            data = request.get_json()
            nopol = data.get('nopol', '').strip().upper(); vehicle_type = data.get('vehicle_type', 'AVANZA').strip().upper()
            brand = data.get('brand', 'Toyota').strip(); bbm_default = data.get('bbm_default', 'PERTALITE').strip().upper()
            if not nopol: return jsonify({'status': 'error', 'msg': 'No. Polisi wajib'}), 400
            try:
                initial_odo = int(data.get('initial_odo_km') or 0)
            except (TypeError, ValueError):
                return jsonify({'status': 'error', 'msg': 'KM awal harus berupa angka'}), 400
            if initial_odo < 0 or initial_odo > 9999999:
                return jsonify({'status': 'error', 'msg': 'KM awal harus 0–9.999.999'}), 400
            conn = get_db_connection(); cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO vehicles (vehicle_type, nopol, brand, fuel_capacity, "
                "bbm_default, initial_odo_km, is_active) VALUES (%s,%s,%s,45,%s,%s,1) "
                "ON DUPLICATE KEY UPDATE vehicle_type=VALUES(vehicle_type), "
                "brand=VALUES(brand), bbm_default=VALUES(bbm_default), "
                "initial_odo_km=IF(VALUES(initial_odo_km)>0, VALUES(initial_odo_km), initial_odo_km), "
                "is_active=1",
                (vehicle_type, nopol, brand, bbm_default, initial_odo))
            conn.commit(); cursor.close(); conn.close()
            log_activity_async(0, 'vehicle_add', 'admin', 'Admin',
                               new_data={'nopol': nopol, 'type': vehicle_type,
                                         'initial_odo_km': initial_odo})
            return jsonify({'status': 'success', 'msg': f'Kendaraan {nopol} ({vehicle_type}) ditambahkan'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/vehicles/<int:vid>', methods=['PATCH'])
    @role_required(['ga', 'finance', 'admin'])
    def api_vehicle_patch(vid):
        """Ubah KM awal kendaraan (baseline ODO di aplikasi driver)."""
        try:
            data = request.get_json(silent=True) or {}
            if 'initial_odo_km' not in data:
                return jsonify({'status': 'error', 'msg': 'Field initial_odo_km wajib'}), 400
            try:
                odo = int(data.get('initial_odo_km') or 0)
            except (TypeError, ValueError):
                return jsonify({'status': 'error', 'msg': 'KM awal harus berupa angka'}), 400
            if odo < 0 or odo > 9999999:
                return jsonify({'status': 'error', 'msg': 'KM awal harus 0–9.999.999'}), 400
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, nopol FROM vehicles WHERE id=%s", (vid,))
            row = cursor.fetchone()
            if not row:
                cursor.close(); conn.close()
                return jsonify({'status': 'error', 'msg': 'Kendaraan tidak ditemukan'}), 404
            cursor.execute("UPDATE vehicles SET initial_odo_km=%s WHERE id=%s", (odo, vid))
            conn.commit()
            cursor.close(); conn.close()
            log_activity_async(0, 'vehicle_odo_set', 'admin', 'Admin',
                               new_data={'nopol': row.get('nopol'), 'initial_odo_km': odo})
            return jsonify({'status': 'success',
                            'msg': f'KM awal {row.get("nopol") or "kendaraan"} disimpan: {odo:,} km'.replace(',', '.')})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/vehicle-allowed-bbm/<vehicle_type>')
    @role_required(['driver', 'ga', 'finance', 'admin'])
    def api_vehicle_allowed_bbm(vehicle_type):
        try:
            conn = get_db_connection()
            if not conn: return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""SELECT vba.bbm_type, bt.price_per_liter, vba.is_default FROM vehicle_bbm_allowed vba JOIN bbm_types bt ON vba.bbm_type=bt.name WHERE vba.vehicle_type=%s AND bt.is_active=TRUE ORDER BY vba.is_default DESC""", (vehicle_type,))
            data = cursor.fetchall(); cursor.close(); conn.close()
            return jsonify(data)
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # v2.150.0 (audit BW-02): hanya key non-sensitif yang boleh dibaca/ditulis
    # admin cabang. Key lain (termasuk mfa_policy & rahasia) khusus Admin
    # Pusat (HO) + step-up; rahasia tidak pernah lewat endpoint generik.
    _CONFIG_SAFE_KEYS = {'water_ga_name', 'water_finance_name', 'water_head_name'}
    _CONFIG_BLOCKED_FRAGMENTS = ('secret', 'password', 'token', 'private_key')

    def _config_key_blocked(key):
        low = str(key or '').strip().lower()
        # Kebijakan MFA & rahasia hanya lewat endpoint khusus (routes_mfa /
        # receptionist) — tidak pernah lewat endpoint generik ini.
        if low.startswith('mfa_'):
            return True
        if any(frag in low for frag in _CONFIG_BLOCKED_FRAGMENTS):
            return True
        if 'sheet_url' in low or 'webhook' in low:
            return True
        return False

    @app.route('/api/system-config/<config_key>')
    @role_required(['admin'])
    def api_system_config(config_key):
        # v2.79: endpoint generik sempat publik → membocorkan webhook secret,
        # URL Google Sheet, dan konfigurasi internal lain tanpa login.
        # Branding pra-login tetap tersedia via /api/system-config/identity.
        if _config_key_blocked(config_key):
            return jsonify({'error': 'Konfigurasi sensitif tidak tersedia lewat endpoint ini'}), 403
        if config_key not in _CONFIG_SAFE_KEYS and not is_ho_admin():
            return scope_denied_response()
        try:
            conn = get_db_connection(); cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT config_value FROM system_config WHERE config_key=%s", (config_key,))
            row = cursor.fetchone(); cursor.close(); conn.close()
            return jsonify({'key': config_key, 'value': row['config_value'] if row else None})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/dummy-data/status')
    @role_required(['ga', 'finance', 'admin'])
    def dummy_data_status():
        try:
            conn = get_db_connection(); cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT config_value FROM system_config WHERE config_key='dummy_data_enabled'")
            row = cursor.fetchone(); cursor.close(); conn.close()
            return jsonify({'enabled': row['config_value'] == 'true' if row else False})
        except Exception as e:
            return jsonify({'enabled': False, 'error': str(e)})

    @app.route('/api/dummy-data/toggle', methods=['POST'])
    @role_required(['ga', 'finance', 'admin'])
    def toggle_dummy_data():
        try:
            data = request.get_json(); enable = data.get('enable', False)
            conn = get_db_connection(); cursor = conn.cursor()
            if enable:
                cursor.execute("""INSERT IGNORE INTO transactions (driver_name, nopol, vehicle_type, bbm_type, nominal, liter, price_per_liter, odo_km, spbu_type, status, km_per_liter, jumlah_appointment, is_dummy, gps_address) VALUES ('AKHAD','L 1413 CBI','AVANZA','PERTALITE',200000,20.00,10000,12936,'rekanan','archived',12.50,3,1,'Jl. Raya Darmo 45, Surabaya'),('AHMAT','B 2628 SRP','INNOVA','PERTAMAX',270000,20.00,13500,71126,'rekanan','archived',10.20,5,1,'Jl. Ahmad Yani 120, Surabaya')""")
            else: cursor.execute("DELETE FROM transactions WHERE is_dummy=1")
            cursor.execute("INSERT INTO system_config (config_key, config_value) VALUES ('dummy_data_enabled',%s) ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)", ('true' if enable else 'false',))
            conn.commit(); cursor.close(); conn.close()
            return jsonify({'status': 'success', 'msg': f'Dummy data {"enabled" if enable else "disabled"}'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/system-config/<config_key>', methods=['PUT'])
    @role_required(['admin'])
    def api_update_system_config(config_key):
        if _config_key_blocked(config_key):
            return jsonify({'status': 'error', 'msg': 'Konfigurasi sensitif tidak dapat diubah lewat endpoint ini'}), 403
        if config_key not in _CONFIG_SAFE_KEYS:
            if not is_ho_admin():
                return scope_denied_response()
            if stepup_expiry() <= 0:
                return jsonify({'status': 'error', 'msg': STEPUP_REQUIRED_MSG,
                                'code': STEPUP_REQUIRED_CODE}), 428
        try:
            data = request.get_json(silent=True) or {}
            value = data.get('value', '')
            if value is None:
                value = ''
            if not isinstance(value, (str, int, float, bool)):
                return jsonify({'status': 'error', 'msg': 'Nilai konfigurasi tidak valid'}), 400
            value = str(value)
            if len(value) > 4000:
                return jsonify({'status': 'error', 'msg': 'Nilai konfigurasi terlalu panjang'}), 400
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO system_config (config_key, config_value) VALUES (%s, %s) ON DUPLICATE KEY UPDATE config_value = VALUES(config_value)", (config_key, value))
            conn.commit()
            cursor.close(); conn.close()
            role = session.get('user_role', 'admin')
            actor = session.get('full_name') or session.get('user_name') or 'Admin'
            log_activity_async(0, 'config_update', role, actor,
                               new_data={config_key: value}, ip=client_ip())
            return jsonify({'status': 'success', 'msg': f'Konfigurasi {config_key} disimpan'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # IDENTITAS PERUSAHAAN / CABANG (v2.19.2) — multi-cabang
    # Variabel branding (nama perusahaan, subjudul, nama sistem, versi)
    # bisa diubah Admin di /app/settings; dipakai PDF, login, sidebar,
    # watermark foto & judul dokumen.
    # ================================================================
    @app.route('/api/system-config/identity')
    def api_identity_get():
        """GET publik: identitas perusahaan/cabang (untuk branding pra-login)."""
        try:
            from modules.company_identity import get_company_identity
            return jsonify(get_company_identity())
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/system-config/identity', methods=['PUT'])
    @role_required(['admin'])
    def api_identity_put():
        """PUT admin: simpan identitas perusahaan/cabang (semua/beberapa key)."""
        try:
            from modules.company_identity import save_company_identity
            data = request.get_json(silent=True) or {}
            saved = save_company_identity(data)
            if not saved:
                return jsonify({'status': 'error',
                                'msg': 'Tidak ada key identitas valid'}), 400
            actor = session.get('full_name') or session.get('user_name') or 'Admin'
            log_activity_async(0, 'identity_update', 'admin', actor,
                               new_data=saved, ip=request.remote_addr)
            return jsonify({'status': 'success', 'msg': 'Identitas perusahaan disimpan', 'identity': saved})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # DATA DEMO (v2.19.2) — dibuat & dibersihkan Admin (flexible)
    # - Rute demo  : appointment display_id berawalan 'DEMO-'
    # - Transaksi demo : transactions.is_dummy = 1
    # ================================================================
    DEMO_TX_SQL = """INSERT INTO transactions
        (driver_name, nopol, vehicle_type, bbm_type, nominal, liter, price_per_liter,
         odo_km, spbu_type, status, km_per_liter, jumlah_appointment, is_dummy, gps_address)
        SELECT %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s FROM DUAL
        WHERE NOT EXISTS (
            SELECT 1 FROM transactions
            WHERE is_dummy=1 AND driver_name=%s AND nopol=%s)"""

    # v2.108.2: `INSERT IGNORE` tanpa kunci unik membuat tiap klik "Buat Data
    # Demo" menambah 2 baris lagi. Sekarang dijaga NOT EXISTS sungguhan.
    DEMO_TXS = [
        ('AKHAD', 'L 1413 CBI', 'AVANZA', 'PERTALITE', 200000, 20.00, 10000,
         12936, 'rekanan', 'archived', 12.50, 3, 'Jl. Raya Darmo 45, Surabaya'),
        ('AHMAT', 'B 2628 SRP', 'INNOVA', 'PERTAMAX', 270000, 20.00, 13500,
         71126, 'rekanan', 'archived', 10.20, 5, 'Jl. Ahmad Yani 120, Surabaya'),
    ]

    def _valid_scope(scope):
        return scope in ('routes', 'transactions', 'all')

    @app.route('/api/demo/status')
    @role_required(['admin'])
    @ho_only
    def api_demo_status():
        """Status data demo: jumlah appointment rute demo & transaksi dummy."""
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS c FROM appointments WHERE display_id LIKE 'DEMO-%'")
            demo_appts = cursor.fetchone()['c'] or 0
            cursor.execute("SELECT COUNT(*) AS c FROM transactions WHERE is_dummy=1")
            demo_tx = cursor.fetchone()['c'] or 0
            cursor.execute("SELECT config_value FROM system_config WHERE config_key='dummy_data_enabled'")
            row = cursor.fetchone()
            cursor.close(); conn.close()
            return jsonify({
                'demo_appointments': demo_appts,
                'demo_transactions': demo_tx,
                'dummy_enabled': row['config_value'] == 'true' if row else False,
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/demo/seed', methods=['POST'])
    @role_required(['admin'])
    @ho_only
    def api_demo_seed():
        """Buat data demo (idempoten): scope routes / transactions / all."""
        try:
            data = request.get_json(silent=True) or {}
            scope = str(data.get('scope', 'all') or 'all').strip().lower()
            if not _valid_scope(scope):
                return jsonify({'status': 'error', 'msg': 'Scope tidak valid (routes/transactions/all)'}), 400
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            summary = {'routes': 0, 'transactions': 0, 'skipped_routes': 0, 'error': None}
            if scope in ('routes', 'all'):
                from scripts.seed_demo_routes import seed_demo_appointments
                res = seed_demo_appointments(conn=conn, commit=False)
                summary['routes'] = res['created']
                summary['skipped_routes'] = res['skipped']
                summary['error'] = res['error']
            if scope in ('transactions', 'all'):
                made_tx = 0
                for demo_row in DEMO_TXS:
                    cursor.execute(DEMO_TX_SQL,
                                   demo_row + (demo_row[0], demo_row[1]))
                    if cursor.rowcount and cursor.rowcount > 0:
                        made_tx += cursor.rowcount
                summary['transactions'] = made_tx
                cursor.execute("INSERT INTO system_config (config_key, config_value) VALUES ('dummy_data_enabled','true') ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)")
            conn.commit()
            cursor.close(); conn.close()
            if summary['error']:
                return jsonify({'status': 'error', 'msg': summary['error']}), 400
            actor = session.get('full_name') or session.get('user_name') or 'Admin'
            log_activity_async(0, 'demo_seed', 'admin', actor, new_data=summary, ip=request.remote_addr)
            return jsonify({'status': 'success', 'msg': 'Data demo dibuat', 'summary': summary})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/demo/clean', methods=['POST'])
    @role_required(['admin'])
    @ho_only
    def api_demo_clean():
        """Bersihkan data demo: scope routes / transactions / all (idempoten)."""
        try:
            data = request.get_json(silent=True) or {}
            scope = str(data.get('scope', 'all') or 'all').strip().lower()
            if not _valid_scope(scope):
                return jsonify({'status': 'error', 'msg': 'Scope tidak valid (routes/transactions/all)'}), 400
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            summary = {'routes': 0, 'transactions': 0}
            if scope in ('routes', 'all'):
                from scripts.seed_demo_routes import clean_demo_appointments
                res = clean_demo_appointments(conn=conn, commit=False)
                summary['routes'] = res['deleted']
            if scope in ('transactions', 'all'):
                cursor.execute("DELETE FROM transactions WHERE is_dummy=1")
                summary['transactions'] = cursor.rowcount
                cursor.execute("INSERT INTO system_config (config_key, config_value) VALUES ('dummy_data_enabled','false') ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)")
            conn.commit()
            cursor.close(); conn.close()
            actor = session.get('full_name') or session.get('user_name') or 'Admin'
            log_activity_async(0, 'demo_clean', 'admin', actor, new_data=summary, ip=request.remote_addr)
            return jsonify({'status': 'success', 'msg': 'Data demo dibersihkan', 'summary': summary})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500
