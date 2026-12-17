"""Fitur keamanan & observabilitas terpusat (v2.21).

- Rate limiting sederhana per-IP (in-memory, window geser) untuk endpoint
  publik tanpa sesi — melengkapi rate-limit login yang sudah ada.
- Endpoint `/api/health`: status DB master + Redis + total koneksi pool,
  opsional status per-cabang (`?branches=1`) untuk admin.
"""
import time
from collections import defaultdict, deque
from functools import wraps

from flask import jsonify, request, session

from modules.integrity import snapshot as integrity_snapshot

# ============================================================
# RATE LIMIT SEDERHANA (in-memory, per-IP, window geser)
# ============================================================
_RL_STORE = defaultdict(deque)
_RL_LOCK = None  # GIL cukup aman untuk kasus ini (append/popleft atomik)

DEFAULT_LIMIT = 60      # permintaan per menit per IP (endpoint publik)
DEFAULT_WINDOW = 60     # detik


def _client_ip():
    # Konsisten dengan helpers.client_ip (hargai header proxy tepercaya).
    try:
        from modules.helpers import client_ip
        return client_ip() or 'unknown'
    except Exception:
        return request.remote_addr or 'unknown'


def rate_limit(limit=DEFAULT_LIMIT, window=DEFAULT_WINDOW, scope='public'):
    """Dekorator: batasi request per-IP untuk endpoint yang dilindungi.

    Menolak 429 saat melewati batas. Dipakai untuk endpoint publik yang
    rawan spam/abuse (form pelamar, seed demo, dll).
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = f'{scope}:{_client_ip()}'
            now = time.monotonic()
            q = _RL_STORE[key]
            # Buang entri yang sudah lewat window
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return jsonify({'status': 'error', 'msg': 'Terlalu banyak permintaan. Coba lagi nanti.'}), 429
            q.append(now)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def clear_rate_limits():
    """Kosongkan seluruh store rate-limit (dipakai tes)."""
    _RL_STORE.clear()


# ============================================================
# HEALTH CHECK
# ============================================================
def health_payload(branches=False):
    """Payload status layanan: DB master, Redis, pool; opsional per cabang."""
    from modules.config import get_master_connection, get_db_pool_info
    from modules.branch_manager import list_branches

    status = {'status': 'ok', 'checks': {}}

    # DB master
    conn = get_master_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute('SELECT 1')
            cur.fetchone()
            cur.close()
            status['checks']['database'] = 'ok'
        except Exception:
            status['checks']['database'] = 'error'
            status['status'] = 'degraded'
        finally:
            conn.close()
    else:
        status['checks']['database'] = 'error'
        status['status'] = 'degraded'

    # Redis (jika tersedia) — cek via koneksi ringan
    status['checks']['redis'] = 'ok' if _redis_ping() else 'unavailable'

    # Pool info (jika ada)
    try:
        info = get_db_pool_info()
        if info:
            status['checks']['pool'] = info
    except Exception:
        pass

    # Guard deploy (v2.98.1): versi image berjalan vs versi repo (CHANGELOG).
    # Stale = image tertinggal; perilaku lama masih dilayani → degraded.
    try:
        from modules.deploy_guard import status_dict
        deploy = status_dict()
        status['checks']['deploy'] = deploy
        if deploy.get('stale'):
            status['status'] = 'degraded'
    except Exception:
        status['checks']['deploy'] = {'state': 'unknown', 'stale': False}

    # Integritas data (v2.119.0): kegagalan yang sengaja ditelan tetapi bisa
    # membuat angka/akses salah. Kritis dalam 30 menit terakhir → degraded.
    # Bukan pengganti log — ini sinyal supaya "laporan tampak ok" tidak
    # menyembunyikan query yang gagal.
    integrity = integrity_snapshot()
    status['checks']['integrity'] = integrity
    if integrity.get('recent_critical'):
        status['status'] = 'degraded'

    # Per cabang (admin)
    if branches and session.get('user_role') == 'admin':
        branch_checks = {}
        for b in (list_branches() or []):
            code = b.get('code')
            db_ok = _branch_db_ok(code)
            branch_checks[code] = 'ok' if db_ok else 'error'
            if not db_ok:
                status['status'] = 'degraded'
        status['checks']['branches'] = branch_checks

    return status


def _redis_ping():
    try:
        import os
        import redis
        url = os.environ.get('REDIS_URL', 'redis://redis:6379/0')
        r = redis.from_url(url, socket_timeout=2)
        return bool(r.ping())
    except Exception:
        return False


def _branch_db_ok(code):
    from modules.config import get_db_connection
    conn = get_db_connection(branch_code=code)
    if not conn:
        return False
    try:
        cur = conn.cursor()
        cur.execute('SELECT 1')
        cur.fetchone()
        cur.close()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def register_health_routes(app):
    from modules.helpers import role_required

    @app.route('/api/health')
    def api_health():
        want_branches = request.args.get('branches') in ('1', 'true')
        role = session.get('user_role') or ''
        # v2.150.0 (audit BW-11): publik hanya status ringkas; rincian
        # database/redis/pool/deploy/integrity hanya untuk Admin/IT login.
        detailed = role == 'admin' or role.startswith('it_')
        payload = health_payload(branches=(want_branches and role == 'admin'))
        if not detailed:
            return jsonify({'status': payload.get('status', 'ok')})
        return jsonify(payload)

    @app.route('/api/admin/deploy-status')
    @role_required(['admin', 'it_sby', 'it_hu', 'it_jkt2', 'it_bdg', 'it_smg',
                    'it_mlg', 'it_mdn', 'it_bjm', 'it_plm', 'it_lpg'])
    def api_admin_deploy_status():
        """Status guard deploy: Admin Pusat dan IT (read-only).

        Fase 2 UX — halaman /system hanya untuk Admin Pusat; role IT boleh
        membuka tab Deploy/Versi sebagai informasi, tanpa aksi tulis.
        """
        from modules.admin_scope import is_ho_admin, scope_denied_response
        if session.get('user_role') == 'admin' and not is_ho_admin():
            return scope_denied_response()
        from modules.deploy_guard import status_dict
        return jsonify(status_dict())
