"""Sistem Overtime (v2.22) — GA HR.

Dua modul overtime:
1. **Overtime DRIVER** — data berasal dari Google Sheet read-only (diisi Google
   Form lama). GA HR menekan tombol "Refresh" → server mengambil CSV/JSON dari
   URL sumber (system_config.overtime_driver_sheet_url) lalu upsert ke tabel
   `overtime_driver`. URL default = CSV export sheet (publik). Bila sheet
   private, GA HR mengganti URL dengan Google Apps Script Web App (cukup
   akun Google mana pun yang SUDAH punya akses ke sheet — termasuk view/read-
   only — deploy script standalone; sheet tetap private, hasil JSON publik).
2. **Overtime OB & SECURITY** — data dimigrasi penuh dari sheet lama (546 baris)
   + form publik baru (tanpa login) dengan dropdown Posisi & Nama.

Role: `ga_hr` (halaman sendiri) & `admin`.
"""
from modules.integrity import note
import csv
import io
import re
import time
import hashlib
import socket
import ipaddress
import requests
from urllib.parse import urlparse, urljoin
from datetime import datetime, date, timedelta

from flask import request, jsonify, make_response, session
from modules.config import get_db_connection
from modules.signed_urls import sign_upload_url
from modules.gps_schema import ensure_gps_schema  # v2.127.3
from modules.helpers import (role_required, log_activity_async,
                             generate_display_id, production_pool_executor,
                             client_ip, redis_rate_hit)
from modules.overtime_helpers import (clean, map_headers, parse_date_mdy,
                                      parse_time_12h,
                                      parse_date_any, parse_time_any,
                                      parse_submitted_at_any,
                                      guess_position,
                                      normalize_driver_row)
from modules.overtime_shared import (
    validate_overtime_data, build_insert_sql, build_insert_params,
    get_display_prefix, make_source_uid, POSITIONS,
    get_submit_deadline_hours, annotate_submit_late, compute_submit_late,
    annotate_foto_issue,  # v2.42.1: penanda foto mulai/selesai identik
    group_foto_issue_users,  # v2.43.0: grouping korban per user
    DEFAULT_OT_SUBMIT_DEADLINE_HOURS  # v2.40.0
)
from modules.pdf_generator import OvertimeReportPDF
from modules.approvals import hook_create_approval, gate_approval  # v2.36.0
from modules import idempotency  # v2.120.0

# v2.39: role yang boleh mengisi overtime dari dalam aplikasi (halaman "Overtime
# Saya") & melihat riwayatnya sendiri — OB dan Security (identitas dari sesi).
_SELF_SUBMIT_ROLES = ('ob', 'security')

# Tabel & kolom yang boleh diedit/dihapus GA HR (v2.22.1) — didefinisikan di
# level modul agar bisa diuji & dipakai ulang.
_OT_TABLES = {'driver': 'overtime_driver', 'ob': 'overtime_ob_security'}
_OT_COLUMNS = {
    'driver': ('nama', 'no_kendaraan', 'tanggal', 'waktu_mulai', 'waktu_selesai',
               'keterangan', 'broker', 'manager', 'email'),
    # v2.42.1: foto_mulai & foto_selesai editable via PATCH — penanganan
    # khusus base64→file ada di api_overtime_update (bukan string polos).
    'ob': ('nama', 'posisi', 'tanggal', 'waktu_mulai', 'waktu_selesai',
           'keterangan', 'email', 'foto_mulai', 'foto_selesai'),
}

# Rate limit form publik: maks 10 submit / 10 menit per IP (anti spam).
_SUBMIT_MAX = 10
_SUBMIT_WINDOW = 600
_submit_log = {}

# Upload directory for overtime photos
import os
_FOTO_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads', 'overtime')
os.makedirs(_FOTO_DIR, exist_ok=True)


def _save_overtime_foto(b64_data, display_id, label):
    """Save base64 photo to disk, return URL path.
    b64_data: data URL string (e.g. 'data:image/jpeg;base64,...') or empty.
    label: 'mulai' or 'selesai'.
    Returns: relative URL path or empty string.
    """
    if not b64_data or not b64_data.startswith('data:image'):
        return ''
    # Block SVG to prevent stored XSS via <script> in images.
    if 'image/svg' in b64_data[:50].lower():
        print('[overtime-foto] SVG upload blocked (XSS risk)')
        return ''
    try:
        import base64
        # Parse data URL: data:image/jpeg;base64,<data>
        header, data = b64_data.split(',', 1)
        ext = 'jpg'
        if 'png' in header:
            ext = 'png'
        elif 'webp' in header:
            ext = 'webp'
        # Sanitize display_id to prevent path traversal.
        safe_id = re.sub(r'[^a-zA-Z0-9_-]', '', display_id)
        filename = f"{safe_id}_{label}.{ext}"
        filepath = os.path.join(_FOTO_DIR, filename)
        decoded = base64.b64decode(data)
        # Max 5MB decoded.
        if len(decoded) > 5_000_000:
            print(f'[overtime-foto] Photo too large ({len(decoded)} bytes)')
            return ''
        with open(filepath, 'wb') as f:
            f.write(decoded)
        return f"/uploads/overtime/{filename}"
    except Exception as e:
        print(f"[overtime-foto] Error saving {label}: {e}")
        return ''


def _cleanup_old_photos(max_age_days=180):
    """Hapus foto overtime yang lebih lama dari max_age_days (default 180 hari = 6 bulan).
    Return dict: {'deleted': int, 'errors': int}.
    Bisa dipanggil dari cron, scheduler, atau endpoint manual.
    """
    deleted = errors = 0
    if not os.path.isdir(_FOTO_DIR):
        return {'deleted': 0, 'errors': 0}
    cutoff = datetime.now() - timedelta(days=max_age_days)
    try:
        for fname in os.listdir(_FOTO_DIR):
            fpath = os.path.join(_FOTO_DIR, fname)
            if not os.path.isfile(fpath):
                continue
            try:
                mtime = datetime.fromtimestamp(os.path.getmtime(fpath))
                if mtime < cutoff:
                    os.remove(fpath)
                    deleted += 1
            except Exception as e:
                print(f"[overtime-cleanup] Error deleting {fpath}: {e}")
                errors += 1
    except Exception as e:
        print(f"[overtime-cleanup] Error listing {_FOTO_DIR}: {e}")
        errors += 1
    if deleted > 0:
        print(f"[overtime-cleanup] Deleted {deleted} old photos ({errors} errors)")
    return {'deleted': deleted, 'errors': errors}


def _serialize(row):
    row = dict(row)
    for k, v in row.items():
        if isinstance(v, datetime):
            row[k] = v.strftime('%Y-%m-%d %H:%M:%S')
        elif isinstance(v, date):
            row[k] = v.isoformat()
    return row


def _sign_overtime_photos(rows):
    """Ganti path lokal /uploads/overtime/... dengan URL bertanda tangan."""
    for row in rows or []:
        for field in ('foto_mulai', 'foto_selesai'):
            val = str(row.get(field) or '').strip()
            if val.startswith('/uploads/overtime/') or val.startswith('uploads/overtime/'):
                row[field] = sign_upload_url(val)
    return rows


def _rate_ok(ip):
    """Rate limit submit — Redis atomik (fallback memori di redis_rate_hit).

    v2.150.0 (audit BW-06): sebelumnya dict in-memory per proses sehingga
    hilang saat restart & tidak dibagi antar worker.
    """
    return redis_rate_hit(f'submit|{ip}', _SUBMIT_MAX, _SUBMIT_WINDOW,
                          prefix='overtime')


def _deadline_hours_safe(conn=None):
    """Batas jam submit dgn fallback aman bila DB down (v2.40.0) —
    fitur indikator tidak boleh menggagalkan submit."""
    try:
        return get_submit_deadline_hours(conn or get_db_connection())
    except Exception:
        return DEFAULT_OT_SUBMIT_DEADLINE_HOURS


def _current_user():
    return {
        'username': session_user('user_name', ''),
        'full_name': session_user('full_name', session_user('user_name', '')),
        'role': session_user('user_role', ''),
    }


def session_user(key, default=None):
    try:
        from flask import session
        return session.get(key, default)
    except Exception:
        return default


def _parse_date_filter(value, label):
    """YYYY-MM-DD -> date atau ValueError."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value).strip(), '%Y-%m-%d').date()
    except ValueError:
        raise ValueError(f'{label} harus format YYYY-MM-DD')


def _get_sheet_url(conn, modul='driver'):
    """URL sumber sheet dari system_config (driver atau ob)."""
    key = 'overtime_driver_sheet_url' if modul == 'driver' else 'overtime_ob_sheet_url'
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT config_value FROM system_config WHERE config_key=%s", (key,))
    row = cursor.fetchone()
    cursor.close()
    return (row['config_value'] if row and row.get('config_value') else '').strip()


def _set_refresh_meta(conn, summary, modul='driver'):
    """Catat metadata refresh terakhir (waktu + ringkasan)."""
    key = 'overtime_driver_last_refresh' if modul == 'driver' else 'overtime_ob_last_refresh'
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO system_config (config_key, config_value) VALUES (%s, %s) "
        "ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)",
        (key,
         f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {summary}"))
    conn.commit()
    cursor.close()


# Auto-refresh saat login/logout (v2.22.1): sinkronisasi sheet Driver dijalankan
# di background (fire-and-forget) supaya login tetap cepat. Debounce 30 detik
# mencegah spam ke Google Apps Script bila user login/logout berulang cepat.
_last_auto_refresh = {'ts': 0.0}
_AUTO_REFRESH_MIN_INTERVAL = 30  # detik


def _do_refresh_driver(full_sync=False):
    """Jalankan sinkronisasi sheet Driver. Raise bila gagal.

    Mode incremental (default): hanya ambil data baru sejak refresh terakhir.
    Mode full_sync: ambil semua data (dipakai tombol Refresh manual).

    Dipakai bersama oleh endpoint Refresh (GA HR) dan auto-refresh login/logout.
    Return dict hasil: {'added', 'updated', 'skipped', 'total_rows', 'summary', 'mode'}.
    """
    conn = get_db_connection()
    if not conn:
        raise RuntimeError('DB error')
    try:
        url = _get_sheet_url(conn)
        if not url:
            raise ValueError('URL sumber sheet belum diatur. Set di Pengaturan Sumber Data.')

        # Tentukan mode: incremental (pakai since) atau full
        since = None
        mode = 'incremental'
        if not full_sync:
            # Cari waktu refresh terakhir
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT config_value FROM system_config "
                           "WHERE config_key='overtime_driver_last_refresh'")
            row = cursor.fetchone()
            cursor.close()
            if row and row.get('config_value'):
                # Format: '2026-08-19 12:07:53 | 0 baru, ...'
                try:
                    last_ts = row['config_value'].split('|')[0].strip()
                    last_dt = datetime.strptime(last_ts, '%Y-%m-%d %H:%M:%S')
                    # Kurangi 1 jam untuk margin keamanan (clock skew)
                    since = (last_dt - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')
                except (ValueError, IndexError):
                    pass  # Gagal parse → full sync

        if not since:
            mode = 'full'  # First time atau parse gagal → full sync

        rows = _fetch_sheet_rows(url, since=since)
        result = _upsert_driver_rows(conn, rows)
        result['mode'] = mode
        summary = (f"{mode}: {result['added']} baru, {result['updated']} diperbarui, "
                   f"{result['skipped']} dilewati (dari {result['total_rows']} baris)")
        _set_refresh_meta(conn, summary)
        # v2.22.1: beri tahu GA HR bila ada data overtime DRIVER baru dari sheet
        if result.get('added', 0) > 0:
            try:
                from modules.notifications import push_overtime_notification
                push_overtime_notification(
                    'overtime_new', 'driver_sync',
                    f'{result["added"]} data overtime Driver baru dari Google Sheet',
                    ref_id=None, count=result['added'])
            except Exception as ne:
                print(f"[overtime-notif] {ne}")
        return {'status': 'success', **result, 'summary': summary}
    finally:
        conn.close()


def trigger_driver_refresh_async(role, full_name, ip=None):
    """Auto-refresh sheet Driver di background saat login/logout.

    Hanya untuk role yang melihat data overtime (ga_hr & admin); role lain
    dilewati. Debounce 30 detik agar tidak memukul Google Apps Script berulang
    kali dalam waktu singkat. Gagal diam-diam (dicatat ke stdout) — login/logout
    tidak boleh terganggu oleh error sinkronisasi.
    """
    if role not in ('ga_hr', 'admin'):
        return
    now = time.time()
    if now - _last_auto_refresh['ts'] < _AUTO_REFRESH_MIN_INTERVAL:
        return
    _last_auto_refresh['ts'] = now

    def _run():
        try:
            result = _do_refresh_driver()
            log_activity_async(None, 'overtime_driver_refresh', role, full_name,
                               new_data=result, ip=ip)
        except Exception as e:
            print(f"[overtime-auto-refresh] {e}")

    production_pool_executor.submit(_run)


# Auto-refresh OB/Security (v2.29.6): debounce terpisah dari Driver.
_last_ob_auto_refresh = {'ts': 0.0}


def trigger_ob_refresh_async(role, full_name, ip=None):
    """Auto-refresh sheet OB/Security di background saat login/logout.

    Sama seperti Driver: hanya ga_hr & admin, debounce 30 detik, gagal
    diam-diam agar login/logout tidak terganggu.
    """
    if role not in ('ga_hr', 'admin'):
        return
    now = time.time()
    if now - _last_ob_auto_refresh['ts'] < _AUTO_REFRESH_MIN_INTERVAL:
        return
    _last_ob_auto_refresh['ts'] = now

    def _run():
        try:
            result = _do_refresh_ob()
            log_activity_async(None, 'overtime_ob_refresh', role, full_name,
                               new_data=result, ip=ip)
        except Exception as e:
            print(f"[overtime-auto-refresh-ob] {e}")

    production_pool_executor.submit(_run)


def _check_public_url(url):
    """SSRF protection (v2.150.0 audit BW-04): hanya http/https ke host publik.

    - Hostname di-resolve DNS; SEMUA alamat hasil resolve harus global
      (bukan private/loopback/link-local/reserved/multicast).
    - IP literal langsung diperiksa.
    - localhost / *.local / *.internal ditolak.
    - ValueError dilempar (tidak lagi tertelan oleh except swallow).
    """
    try:
        parsed = urlparse(str(url or '').strip())
    except Exception:
        raise ValueError('URL tidak valid')
    if parsed.scheme not in ('http', 'https'):
        raise ValueError(f'URL scheme tidak valid: {parsed.scheme}')
    if parsed.username or parsed.password:
        raise ValueError('URL dengan kredensial tidak diizinkan')
    host = (parsed.hostname or '').strip().rstrip('.').lower()
    if not host:
        raise ValueError('Host URL kosong')
    if (host == 'localhost' or host.endswith('.localhost')
            or host.endswith('.local') or host.endswith('.internal')):
        raise ValueError('URL ke host internal tidak diizinkan')
    try:
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    except ValueError:
        raise ValueError('Port URL tidak valid')
    if port not in (80, 443, 8080, 8443):
        # Tetap izinkan port umum lain? Batasi ke port web standar untuk
        # mencegah pemindaian port internal via SSRF.
        raise ValueError('Port URL tidak diizinkan')
    try:
        ips = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            ips = _resolve_host_ips(host, port)
        except Exception:
            raise ValueError(f'Host tidak dapat di-resolve: {host}')
        if not ips:
            raise ValueError(f'Host tidak dapat di-resolve: {host}')
    for ip in ips:
        if not _is_public_ip(ip):
            raise ValueError(f'URL ke IP private/internal tidak diizinkan: {ip}')


def _is_public_ip(ip):
    """True bila alamat IP publik (bukan private/loopback/link-local dll)."""
    if getattr(ip, 'ipv4_mapped', None) is not None:
        ip = ip.ipv4_mapped
    return not (not ip.is_global or ip.is_private or ip.is_loopback
                or ip.is_link_local or ip.is_reserved or ip.is_multicast
                or ip.is_unspecified)


def _verify_peer_ip(resp):
    """SSRF anti-DNS-rebinding: peer IP socket yang benar-benar terhubung
    harus publik. Dipanggil sebelum isi respons dibaca."""
    raw = getattr(resp, 'raw', None)
    conn = getattr(raw, '_connection', None)
    sock = getattr(conn, 'sock', None) if conn is not None else None
    peer = None
    if sock is not None:
        try:
            peer = sock.getpeername()[0]
        except Exception:
            peer = None
    if not peer:
        raise ValueError('Tidak dapat memverifikasi alamat peer koneksi')
    try:
        ip = ipaddress.ip_address(str(peer).split('%', 1)[0])
    except ValueError:
        raise ValueError(f'Alamat peer tidak valid: {peer}')
    if not _is_public_ip(ip):
        raise ValueError(f'Koneksi ke IP private/internal ditolak: {ip}')


def _resolve_host_ips(host, port):
    """Resolve hostname → daftar ipaddress (dipisah agar mudah diuji)."""
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = []
    for info in infos:
        try:
            ips.append(ipaddress.ip_address(info[4][0]))
        except Exception:
            continue
    return ips


def _public_http_get(url, *, params=None, timeout=30, max_redirects=3,
                     max_bytes=None, headers=None):
    """GET terkendali: validasi SSRF tiap hop, redirect manual, peer check.

    Semua request (termasuk redirect) dicek SEBELUM dikirim sehingga tujuan
    internal/private tidak pernah dihubungi; setelah koneksi terbentuk, peer
    IP socket diverifikasi ulang (anti DNS rebinding). Isi dibaca streaming
    dengan batas max_bytes. ValueError dilempar untuk URL/koneksi yang tidak
    lolos kebijakan.
    """
    current = url
    cur_params = params
    hdrs = headers or {'User-Agent': 'Mozilla/5.0'}
    for _hop in range(max_redirects + 1):
        _check_public_url(current)
        resp = requests.get(current, params=cur_params, timeout=timeout,
                            headers=hdrs, allow_redirects=False, stream=True)
        try:
            _verify_peer_ip(resp)
            status = getattr(resp, 'status_code', 200) or 200
            if status in (301, 302, 303, 307, 308):
                rheaders = getattr(resp, 'headers', {}) or {}
                loc = rheaders.get('Location') or rheaders.get('location')
                if not loc:
                    raise ValueError('Redirect tanpa Location')
                current = urljoin(current, loc)
                cur_params = None  # parameter query awal tidak dibawa ke host redirect
                resp.close()
                continue
            final_url = getattr(resp, 'url', None) or current
            _check_public_url(final_url)
            chunks, total = [], 0
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if max_bytes is not None and total > max_bytes:
                    raise ValueError('Ukuran data sumber terlalu besar')
                chunks.append(chunk)
            # Materialisasi agar pemanggil tetap bisa memakai .content/.json()
            resp._content = b''.join(chunks)
            resp._content_consumed = True
            resp.raise_for_status()
            return resp
        except Exception:
            try:
                resp.close()
            except Exception:
                pass
            raise
    raise ValueError('Terlalu banyak redirect')


def _fetch_sheet_rows(url, since=None):
    """Ambil baris data dari URL sumber. Support CSV (export/gviz) & JSON
    (Google Apps Script Web App: {"rows": [{...}]}).

    Args:
        url: URL sumber data (CSV export atau Apps Script Web App)
        since: ISO datetime string untuk incremental sync (hanya ambil data baru)
               Dokumentasi v2 Apps Script: ?since=2025-08-19T00:00:00
    Return list[dict]."""
    fetch_url = url
    if since:
        separator = '&' if '?' in url else '?'
        fetch_url = f'{url}{separator}since={since}'
    _check_public_url(fetch_url)
    # Retry transien (SSLEOFError/timeout dari Google Apps Script sering terjadi
    # sesaat — v2.29: 3 percobaan dengan backoff 1s/2s).
    # Redirect diikuti MANUAL hop-per-hop agar setiap tujuan dicek SSRF SEBELUM
    # request dikirim (Google Apps Script /exec menjawab 302 ke
    # script.googleusercontent.com — tetap berfungsi, tetapi redirect ke IP
    # internal tidak pernah dipanggil).
    _MAX_BODY_BYTES = 10 * 1024 * 1024
    resp = None
    for attempt in range(3):
        try:
            resp = _public_http_get(fetch_url, timeout=30,
                                    max_bytes=_MAX_BODY_BYTES)
            break
        except (requests.exceptions.SSLError,
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout) as exc:
            if attempt == 2:
                raise
            print(f"[overtime-sheet] retry {attempt + 1}/2 ({type(exc).__name__}): {exc}")
            time.sleep(1 + attempt)
    if resp is None:
        raise ValueError('Gagal mengambil data sumber')
    text = resp.content.decode('utf-8-sig', errors='replace')
    stripped = text.lstrip()
    if stripped.startswith('{'):
        data = resp.json()
        rows = data.get('rows') or []
        if not rows:
            return []
        return [{str(k): (v if v is not None else '') for k, v in r.items()} for r in rows]
    # CSV
    reader = csv.DictReader(io.StringIO(text))
    return [{k: (v if v is not None else '') for k, v in r.items()} for r in reader]


def _upsert_driver_rows(conn, rows):
    """Upsert baris sheet ke overtime_driver (kunci: sheet_row = baris sheet).

    Kolom tambahan (v2.22.1): no_kendaraan, broker, manager, doc_url.
    """
    cursor = conn.cursor(dictionary=True)
    added = updated = skipped = 0
    if rows:
        headers = list(rows[0].keys())
        idx = map_headers(headers)
        for n, r in enumerate(rows):
            row = normalize_driver_row(r, headers, idx, n)
            if not row:
                skipped += 1
                continue
            # v2.36.2: identitas baris = digest(nama|submitted_at) — kunci
            # STABIL: re-sync mengenali baris yang sama walau posisi baris
            # sheet bergeser (insert/delete di tengah). Pasangan (nama,
            # submitted_at) terbukti unik di seluruh 8.745 baris produksi.
            # TANPA timestamp → fallback nomor baris (sheet lama). Rumus HARUS
            # sama dengan backfill SQL di overtime_schema (md5 utf-8, 'sheet-').
            _ts = row['submitted_at']
            _ts_str = _ts.strftime('%Y-%m-%d %H:%M:%S') if hasattr(_ts, 'strftime') else (_ts or '')
            _uid_src = '|'.join([
                row['nama'],
                _ts_str if _ts_str else f"row-{row['sheet_row']}"])
            _digest = hashlib.md5(_uid_src.encode('utf-8')).hexdigest()
            source_uid = 'sheet-' + _digest
            display_id = 'OTS-' + _digest[:12]
            cursor.execute(
                """INSERT INTO overtime_driver
                   (sheet_row, display_id, source_uid, submitted_at, email, nama, tanggal,
                    waktu_mulai, waktu_selesai, keterangan, foto_mulai, foto_selesai, notes,
                    no_kendaraan, broker, manager, doc_url)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON DUPLICATE KEY UPDATE
                     sheet_row=VALUES(sheet_row), display_id=VALUES(display_id),
                     submitted_at=VALUES(submitted_at), email=VALUES(email),
                     nama=VALUES(nama), tanggal=VALUES(tanggal),
                     waktu_mulai=VALUES(waktu_mulai), waktu_selesai=VALUES(waktu_selesai),
                     keterangan=VALUES(keterangan), foto_mulai=VALUES(foto_mulai),
                     foto_selesai=VALUES(foto_selesai), notes=VALUES(notes),
                     no_kendaraan=VALUES(no_kendaraan), broker=VALUES(broker),
                     manager=VALUES(manager), doc_url=VALUES(doc_url)""",
                (row['sheet_row'], display_id, source_uid, row['submitted_at'], row['email'],
                 row['nama'], row['tanggal'], row['waktu_mulai'],
                 row['waktu_selesai'], row['keterangan'], row['foto_mulai'],
                 row['foto_selesai'], row['notes'], row['no_kendaraan'],
                 row['broker'], row['manager'], row['doc_url']))
            # rowcount: 1 = insert baru, 2 = update baris lama (MySQL)
            if cursor.rowcount == 1:
                added += 1
            elif cursor.rowcount == 2:
                updated += 1
            else:
                skipped += 1
    conn.commit()
    cursor.close()
    return {'added': added, 'updated': updated, 'skipped': skipped, 'total_rows': len(rows)}


def _upsert_ob_rows(conn, rows):
    """Upsert baris sheet ke overtime_ob_security (kunci: source_uid).

    Kolom: nama, posisi, tanggal, waktu_mulai, waktu_selesai, keterangan,
           foto_mulai, foto_selesai, email.
    """
    cursor = conn.cursor(dictionary=True)
    added = updated = skipped = 0
    if rows:
        headers = list(rows[0].keys())
        idx = map_headers(headers)
        for n, r in enumerate(rows):
            row = _normalize_ob_row(r, headers, idx, n)
            if not row:
                skipped += 1
                continue
            # Kunci stabil per SESI: nama + tanggal + jam-mulai (bukan indeks
            # baris, bukan nama+posisi+tanggal). Idempoten saat refresh ulang
            # & tahan reorder sheet; jam-mulai disertakan agar dua sesi orang
            # yang sama di hari yang sama tidak saling menimpa.
            digest = hashlib.md5(
                '|'.join([row['nama'], row.get('tanggal', ''),
                          row.get('waktu_mulai', '')]).encode('utf-8')
            ).hexdigest()
            source_uid = 'sheet-' + digest
            # display_id kolom UNIQUE — TIDAK memakai generate_display_id():
            # suffix acaknya cuma 2 digit (~100 kandidat/detik), habis saat
            # batch 600+ baris → guard 500x break → id kembar → INSERT kena
            # duplicate display_id → baris lain TERTIMPA (silent data loss).
            # display_id deterministik dari digest yang sama: sama saat
            # re-sync (update in-place), unik antar sesi, tanpa query tambahan.
            display_id = 'OTL-SH-' + digest[:16]
            cursor.execute(
                """INSERT INTO overtime_ob_security
                   (display_id, nama, posisi, tanggal, waktu_mulai, waktu_selesai,
                    keterangan, foto_mulai, foto_selesai, email, submitted_at,
                    source, source_uid)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'sheet',%s)
                   ON DUPLICATE KEY UPDATE
                     nama=VALUES(nama), posisi=VALUES(posisi), tanggal=VALUES(tanggal),
                     waktu_mulai=VALUES(waktu_mulai), waktu_selesai=VALUES(waktu_selesai),
                     keterangan=VALUES(keterangan), foto_mulai=VALUES(foto_mulai),
                     foto_selesai=VALUES(foto_selesai), email=VALUES(email),
                     submitted_at=VALUES(submitted_at),
                     gps_lat=VALUES(gps_lat), gps_lon=VALUES(gps_lon),
                     gps_address=VALUES(gps_address), gps_kelurahan=VALUES(gps_kelurahan),
                     gps_kecamatan=VALUES(gps_kecamatan), gps_kota=VALUES(gps_kota),
                     gps_provinsi=VALUES(gps_provinsi), gps_kode_pos=VALUES(gps_kode_pos)""",
                (display_id, row['nama'], row.get('posisi', 'OB'),
                 row.get('tanggal', ''), row.get('waktu_mulai', ''),
                 row.get('waktu_selesai', ''), row.get('keterangan', ''),
                 row.get('foto_mulai', ''), row.get('foto_selesai', ''),
                 row.get('email', ''), row.get('submitted_at', '') or None,
                 source_uid))
            if cursor.rowcount == 1:
                added += 1
            elif cursor.rowcount == 2:
                updated += 1
            else:
                skipped += 1
    conn.commit()
    cursor.close()
    return {'added': added, 'updated': updated, 'skipped': skipped, 'total_rows': len(rows)}


def _normalize_ob_row(r, headers, idx, n):
    """Normalize satu baris sheet OB/Security ke dict untuk DB.
    Return dict atau None bila data tidak valid.
    """
    def _col(field):
        i = idx.get(field)
        if i is None or i >= len(headers):
            return ''
        val = r.get(headers[i], '') if isinstance(r, dict) else ''
        return clean(str(val)) if val else ''

    nama = _col('nama')
    if not nama:
        return None

    posisi = _col('posisi')
    if posisi not in ('OB', 'Security'):
        # Try to guess
        posisi = guess_position(nama) or 'OB'

    tanggal = _col('tanggal')
    if tanggal:
        tanggal = parse_date_any(tanggal) or parse_date_mdy(tanggal) or tanggal
    # Remove time part if present (e.g. '2026-08-20 00:00:00' → '2026-08-20')
    if tanggal and ' ' in str(tanggal):
        tanggal = str(tanggal).split(' ')[0]

    waktu_mulai = _col('waktu_mulai')
    if waktu_mulai:
        waktu_mulai = (parse_time_12h(waktu_mulai) or parse_time_any(waktu_mulai) or waktu_mulai)[:20]
    waktu_selesai = _col('waktu_selesai')
    if waktu_selesai:
        waktu_selesai = (parse_time_12h(waktu_selesai) or parse_time_any(waktu_selesai) or waktu_selesai)[:20]

    return {
        'nama': nama,
        'posisi': posisi,
        'tanggal': tanggal,
        'waktu_mulai': waktu_mulai,
        'waktu_selesai': waktu_selesai,
        'keterangan': _col('keterangan'),
        'foto_mulai': _col('foto_mulai'),
        'foto_selesai': _col('foto_selesai'),
        'email': _col('email'),
        # Timestamp submit asli Google Form (kolom 'Timestamp' sheet) — dipakai
        # PDF 'TANGGAL FORM' & kolom timestamp detail report. Konversi UTC→WIB.
        'submitted_at': (parse_submitted_at_any(_col('submitted_at')) or ''),
        'display_id': '',
    }


def _do_refresh_ob(full_sync=False):
    """Sinkronisasi sheet OB/Security. Raise bila gagal.
    Return dict: {'added', 'updated', 'skipped', 'total_rows', 'summary', 'mode'}.
    """
    conn = get_db_connection()
    if not conn:
        raise RuntimeError('DB error')
    try:
        url = _get_sheet_url(conn, modul='ob')
        if not url:
            raise ValueError('URL sumber sheet OB/Security belum diatur. Set di Pengaturan Sumber Data.')

        since = None
        mode = 'incremental'
        if not full_sync:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT config_value FROM system_config "
                           "WHERE config_key='overtime_ob_last_refresh'")
            row = cursor.fetchone()
            cursor.close()
            if row and row.get('config_value'):
                try:
                    last_ts = row['config_value'].split('|')[0].strip()
                    last_dt = datetime.strptime(last_ts, '%Y-%m-%d %H:%M:%S')
                    since = (last_dt - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')
                except (ValueError, IndexError):
                    pass

        if not since:
            mode = 'full'

        rows = _fetch_sheet_rows(url, since=since)
        result = _upsert_ob_rows(conn, rows)
        result['mode'] = mode
        summary = (f"{mode}: {result['added']} baru, {result['updated']} diperbarui, "
                   f"{result['skipped']} dilewati (dari {result['total_rows']} baris)")
        _set_refresh_meta(conn, summary, modul='ob')
        if result.get('added', 0) > 0:
            try:
                from modules.notifications import push_overtime_notification
                push_overtime_notification(
                    'overtime_new', 'ob_sync',
                    f'{result["added"]} data overtime OB/Security baru dari Google Sheet',
                    ref_id=None, count=result['added'])
            except Exception as ne:
                print(f"[overtime-notif] {ne}")
        return {'status': 'success', **result, 'summary': summary}
    finally:
        conn.close()


def _overtime_roster_lookup(conn, nama):
    """Cari nama kanonik di roster OB/Security (users aktif + histori overtime).

    Dipakai validasi form publik tanpa membocorkan daftar nama lewat API.
    Return nama kanonik (string) bila terdaftar, None bila tidak.
    """
    key = clean(nama).casefold()
    if not key:
        return None
    candidates = []
    cursor = conn.cursor(dictionary=True)
    try:
        try:
            cursor.execute(
                "SELECT full_name AS nama FROM users "
                "WHERE role IN ('ob','security') AND is_active=TRUE")
            candidates.extend((r or {}).get('nama') or '' for r in (cursor.fetchall() or []))
        except Exception:
            pass
        try:
            cursor.execute(
                "SELECT DISTINCT nama FROM overtime_ob_security WHERE nama<>''")
            candidates.extend((r or {}).get('nama') or '' for r in (cursor.fetchall() or []))
        except Exception:
            pass
    finally:
        try:
            cursor.close()
        except Exception:
            pass
    for cand in candidates:
        cn = clean(cand)
        if cn and cn.casefold() == key:
            return cn[:150]
    return None


def register_overtime_routes(app):

    # ================================================================
    # FORM PUBLIK OB/SECURITY — meta (dropdown) & submit (tanpa login)
    # ================================================================
    @app.route('/api/overtime/form-meta')
    def api_overtime_form_meta():
        """Metadata form publik: posisi + batas waktu submit saja.

        v2.150.0 (audit BW-06): daftar nama karyawan & teks keterangan historis
        TIDAK lagi dikirim ke publik (bocor data pribadi/operasional).
        """
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            _dh = get_submit_deadline_hours(conn)
            conn.close()
            return jsonify({
                'positions': list(POSITIONS),
                'names': [],
                'keterangan': [],
                'submit_deadline_hours': _dh,
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # FORM OVERTIME USER OB & SECURITY (v2.39) — dari dalam aplikasi
    # (login required). Identitas TIDAK bisa dipalsukan: nama & posisi
    # diambil dari sesi (ob → 'OB', security → 'Security'), bukan dari body.
    # Tersimpan di DB cabang sesi (get_db_connection branch-aware).
    # ================================================================
    @app.route('/api/overtime/me/submit', methods=['POST'])
    @role_required(list(_SELF_SUBMIT_ROLES))
    def api_overtime_me_submit():
        """Submit overtime oleh user OB/Security yang sedang login."""
        try:
            ip = client_ip() or '?'
            if not _rate_ok(ip):
                return jsonify({'status': 'error',
                                'msg': 'Terlalu banyak pengiriman dari perangkat ini. '
                                       'Coba lagi beberapa saat.'}), 429
            data = request.get_json(silent=True) or {}
            # Identitas dari sesi — anti impersonasi (paritas endpoint Driver).
            role = session.get('user_role', '')
            data['nama'] = (session.get('full_name', '') or session.get('user_name', '')).strip()
            data['posisi'] = 'Security' if role == 'security' else 'OB'

            is_valid, errors, cleaned = validate_overtime_data(data, modul='ob')
            if not is_valid:
                msg = '; '.join(f'{k}: {v}' for k, v in errors.items())
                return jsonify({'status': 'error', 'msg': msg}), 400

            nama = cleaned['nama']
            posisi = cleaned['posisi']

            conn = get_db_connection()  # DB cabang sesi (branch-aware)
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            ensure_gps_schema(conn)  # v2.127.3 — kolom bukti GPS
            cursor = conn.cursor(dictionary=True)
            display_id = generate_display_id(get_display_prefix('ob'), conn)
            source_uid = 'form-' + make_source_uid(display_id, nama, posisi)

            cleaned['foto_mulai'] = _save_overtime_foto(cleaned['foto_mulai_b64'], display_id, 'mulai')
            cleaned['foto_selesai'] = _save_overtime_foto(cleaned['foto_selesai_b64'], display_id, 'selesai')

            sql, _ = build_insert_sql('ob')
            params = build_insert_params(display_id, cleaned, source='form', modul='ob', source_uid=source_uid)
            cursor.execute(sql, params)
            ob_row_id = cursor.lastrowid
            conn.commit()

            # v2.36.0: jurnal ACC berjenjang (GA HR → Admin) — best-effort.
            hook_create_approval(conn, 'overtime_ob', ob_row_id, display_id=display_id, role=role)

            log_activity_async(None, 'overtime_submit', role, nama,
                               new_data={'display_id': display_id, 'posisi': posisi},
                               ip=ip)
            try:
                from modules.notifications import push_overtime_notification
                push_overtime_notification(
                    'overtime_new', 'ob_form',
                    f'{posisi} {nama} mengisi overtime baru — No. {display_id}',
                    ref_id=display_id, count=1)
            except Exception as ne:
                print(f"[overtime-notif] {ne}")
            cursor.close(); conn.close()
            # v2.40.0: penanda terlambat-submit pada respons submit
            _dh = _deadline_hours_safe()
            late, _dl = compute_submit_late(
                {'tanggal': cleaned['tanggal'], 'waktu_selesai': cleaned['waktu_selesai'],
                 'submitted_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}, _dh)
            _msg = f'Overtime {posisi} tercatat! No. {display_id}'
            if late:
                _msg += f' — ⏳ Terlambat: melewati batas {_dh} jam setelah jam selesai OT.'
            return jsonify({'status': 'success', 'display_id': display_id,
                            'submit_late': late, 'msg': _msg})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/overtime/mine')
    @role_required(list(_SELF_SUBMIT_ROLES))
    def api_overtime_mine():
        """Riwayat overtime milik user OB/Security yang sedang login.

        Dicocokkan lewat nama sesi (full_name) — data form sendiri pasti cocok;
        baris hasil sinkronisasi sheet ikut tampil bila ejaan namanya sama.
        """
        try:
            nama = (session.get('full_name', '') or session.get('user_name', '')).strip()
            if not nama:
                return jsonify({'data': [], 'total': 0})
            d_from = _parse_date_filter(request.args.get('date_from'), 'Tanggal dari')
            d_to = _parse_date_filter(request.args.get('date_to'), 'Tanggal sampai')
            where, params = ['nama LIKE %s'], [f'%{nama}%']
            if d_from:
                where.append('tanggal >= %s'); params.append(d_from.isoformat())
            if d_to:
                where.append('tanggal <= %s'); params.append(d_to.isoformat())
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            sql = ("SELECT * FROM overtime_ob_security WHERE " + " AND ".join(where) +
                   " ORDER BY tanggal DESC, id DESC LIMIT 2000")
            cursor.execute(sql, params)
            rows = [_serialize(r) for r in cursor.fetchall()]
            # v2.40.0: penanda terlambat-submit di riwayat Overtime Saya
            _dh = get_submit_deadline_hours(conn)
            annotate_submit_late(rows, _dh)
            # v2.42.1: penanda foto mulai/selesai identik (insiden Sep 2026)
            annotate_foto_issue(rows)
            _sign_overtime_photos(rows)
            cursor.close(); conn.close()
            return jsonify({'data': rows, 'total': len(rows),
                            'submit_deadline_hours': _dh})
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/overtime', methods=['POST'])
    def api_overtime_submit():
        """Submit overtime OB/Security dari form publik (tanpa login)."""
        try:
            ip = client_ip() or '?'
            if not _rate_ok(ip):
                return jsonify({'status': 'error',
                                'msg': 'Terlalu banyak pengiriman dari perangkat ini. '
                                       'Coba lagi beberapa saat.'}), 429
            data = request.get_json(silent=True) or {}

            # Shared validation
            is_valid, errors, cleaned = validate_overtime_data(data, modul='ob')
            if not is_valid:
                msg = '; '.join(f'{k}: {v}' for k, v in errors.items())
                return jsonify({'status': 'error', 'msg': msg}), 400

            nama = cleaned['nama']
            posisi = cleaned['posisi']

            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            canonical = _overtime_roster_lookup(conn, nama)
            if not canonical:
                conn.close()
                return jsonify({'status': 'error',
                                'msg': 'Nama tidak terdaftar sebagai karyawan OB/Security. '
                                       'Gunakan nama sesuai data kepegawaian.'}), 400
            nama = canonical
            cleaned['nama'] = canonical
            ensure_gps_schema(conn)  # v2.127.3 — kolom bukti GPS
            cursor = conn.cursor(dictionary=True)
            display_id = generate_display_id(get_display_prefix('ob'), conn)
            source_uid = 'form-' + make_source_uid(display_id, nama, posisi)

            # Simpan foto bukti
            cleaned['foto_mulai'] = _save_overtime_foto(cleaned['foto_mulai_b64'], display_id, 'mulai')
            cleaned['foto_selesai'] = _save_overtime_foto(cleaned['foto_selesai_b64'], display_id, 'selesai')

            sql, _ = build_insert_sql('ob')
            params = build_insert_params(display_id, cleaned, source='form', modul='ob', source_uid=source_uid)
            cursor.execute(sql, params)
            ob_row_id = cursor.lastrowid
            conn.commit()

            # v2.36.0: jurnal ACC berjenjang (GA HR → Admin) — best-effort.
            hook_create_approval(conn, 'overtime_ob', ob_row_id, display_id=display_id, role='ob')

            log_activity_async(None, 'overtime_submit', 'public', nama,
                               new_data={'display_id': display_id, 'posisi': posisi},
                               ip=ip)
            try:
                from modules.notifications import push_overtime_notification
                push_overtime_notification(
                    'overtime_new', 'ob_form',
                    f'{posisi} {nama} mengisi overtime baru — No. {display_id}',
                    ref_id=display_id, count=1)
            except Exception as ne:
                print(f"[overtime-notif] {ne}")
            cursor.close(); conn.close()
            # v2.40.0: penanda terlambat-submit pada respons submit
            _dh = _deadline_hours_safe()
            late, _dl = compute_submit_late(
                {'tanggal': cleaned['tanggal'], 'waktu_selesai': cleaned['waktu_selesai'],
                 'submitted_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}, _dh)
            _msg = f'Overtime {posisi} tercatat! No. {display_id}'
            if late:
                _msg += f' — ⏳ Terlambat: melewati batas {_dh} jam setelah jam selesai OT.'
            return jsonify({'status': 'success', 'display_id': display_id,
                            'submit_late': late, 'msg': _msg})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # DRIVER — submit overtime dari PWA (login required)
    # ================================================================
    @app.route('/api/overtime/driver/submit', methods=['POST'])
    @role_required(['driver'])
    def api_overtime_driver_submit():
        """Submit overtime Driver dari PWA (perlu login driver)."""
        try:
            ip = client_ip() or '?'
            if not _rate_ok(ip):
                return jsonify({'status': 'error',
                                'msg': 'Terlalu banyak pengiriman dari perangkat ini. '
                                       'Coba lagi beberapa saat.'}), 429
            data = request.get_json(silent=True) or {}
            # Driver identity dari session (anti impersonasi)
            # Always override — client must NOT be able to submit as someone else.
            # v2.39: fix NameError — `session` dipakai langsung di sini tanpa
            # import level-modul (hanya diimpor lokal di session_user()).
            data['nama'] = (session.get('full_name', '') or session.get('user_name', ''))

            # Shared validation
            is_valid, errors, cleaned = validate_overtime_data(data, modul='driver')
            if not is_valid:
                msg = '; '.join(f'{k}: {v}' for k, v in errors.items())
                return jsonify({'status': 'error', 'msg': msg}), 400

            nama = cleaned['nama']

            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            ensure_gps_schema(conn)  # v2.127.3 — kolom bukti GPS
            cursor = conn.cursor(dictionary=True)

            # v2.120.0: idempotensi — antrean offline/retry tidak membuat
            # dua baris overtime untuk satu pengajuan.
            client_uuid = (data.get('client_uuid') or '').strip()
            idem_state, idem_row = idempotency.begin(conn, client_uuid, 'overtime_driver')
            if idem_state == 'replay':
                payload, code = idempotency.replay_payload(idem_row, 'overtime')
                cursor.close(); conn.close()
                return jsonify(payload), code

            display_id = generate_display_id(get_display_prefix('driver'), conn)

            # Simpan foto bukti
            cleaned['foto_mulai'] = _save_overtime_foto(cleaned['foto_mulai_b64'], display_id, 'mulai')
            cleaned['foto_selesai'] = _save_overtime_foto(cleaned['foto_selesai_b64'], display_id, 'selesai')

            sql, _ = build_insert_sql('driver')
            # v2.36.2: uid form dari display_id (unik per pengajuan) — paritas OB.
            _fuid = 'form-' + make_source_uid(display_id, nama)
            params = build_insert_params(display_id, cleaned, source='form', modul='driver',
                                         source_uid=_fuid)
            cursor.execute(sql, params)
            ot_row_id = cursor.lastrowid
            idempotency.finish(cursor, client_uuid, display_id, ot_row_id)
            conn.commit()

            # v2.36.0: jurnal ACC berjenjang (GA HR → Admin) — best-effort.
            hook_create_approval(conn, 'overtime_driver', ot_row_id, display_id=display_id, role='driver')

            log_activity_async(None, 'overtime_driver_submit', 'driver', nama,
                               new_data={'display_id': display_id}, ip=client_ip())
            try:
                from modules.notifications import push_overtime_notification
                push_overtime_notification(
                    'overtime_new', 'driver_form',
                    f'Driver {nama} mengisi overtime — No. {display_id}',
                    ref_id=display_id, count=1)
            except Exception as ne:
                print(f"[overtime-notif] {ne}")
            cursor.close(); conn.close()
            # v2.40.0: penanda terlambat-submit pada respons submit
            # v2.40.1: fix NameError — pesan memakai `_dh` yang tidak pernah
            # didefinisikan di jalur ini → submit terlambat Driver 500 SETELAH
            # baris tersimpan (user melihat gagal & coba submit lagi).
            _dh = _deadline_hours_safe()
            late, deadline = compute_submit_late(
                {'tanggal': cleaned['tanggal'], 'waktu_selesai': cleaned['waktu_selesai'],
                 'submitted_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')},
                _dh)
            _msg = f'Overtime Driver tercatat! No. {display_id}'
            if late:
                _msg += f' — ⏳ Terlambat: melewati batas {_dh} jam setelah jam selesai OT.'
            return jsonify({'status': 'success', 'display_id': display_id,
                            'submit_late': late, 'msg': _msg})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # GA HR — daftar overtime DRIVER (sheet + form)
    # ================================================================
    @app.route('/api/overtime/driver')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_driver_list():
        try:
            d_from = _parse_date_filter(request.args.get('date_from'), 'Tanggal dari')
            d_to = _parse_date_filter(request.args.get('date_to'), 'Tanggal sampai')
            search = clean(request.args.get('search'))
            nama = clean(request.args.get('nama'))
            source = clean(request.args.get('source'))  # 'sheet' or 'form'
            where, params = [], []
            if d_from:
                where.append('tanggal >= %s'); params.append(d_from.isoformat())
            if d_to:
                where.append('tanggal <= %s'); params.append(d_to.isoformat())
            if search:
                like = f'%{search}%'
                where.append('(nama LIKE %s OR keterangan LIKE %s OR email LIKE %s '
                             'OR no_kendaraan LIKE %s OR broker LIKE %s OR manager LIKE %s)')
                params += [like] * 6
            if nama:
                where.append('nama LIKE %s'); params.append(f'%{nama}%')
            if source in ('sheet', 'form'):
                where.append('source = %s'); params.append(source)

            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            sql = "SELECT * FROM overtime_driver"
            if where:
                sql += " WHERE " + " AND ".join(where)
            # v2.39.1: LIMIT 2000 -> 20000 — 8.7rb+ baris produksi (2020-2026)
            # tak lagi tampil utuh tanpa filter tanggal.
            sql += " ORDER BY tanggal DESC, id DESC LIMIT 20000"
            cursor.execute(sql, params)
            rows = [_serialize(r) for r in cursor.fetchall()]
            cursor.execute("SELECT COUNT(*) c FROM overtime_driver")
            total = cursor.fetchone()['c']
            # v2.40.0: penanda terlambat-submit (melebihi batas jam)
            _dh = get_submit_deadline_hours(conn)
            annotate_submit_late(rows, _dh)
            _sign_overtime_photos(rows)
            cursor.close(); conn.close()
            return jsonify({'data': rows, 'total': total,
                            'submit_deadline_hours': _dh})
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — refresh sinkronisasi sheet DRIVER
    # ================================================================
    @app.route('/api/overtime/driver/refresh', methods=['POST'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_driver_refresh():
        try:
            full = request.args.get('full', '0') == '1'
            if not full and request.is_json and request.json:
                full = bool(request.json.get('full'))
            try:
                result = _do_refresh_driver(full_sync=full)
            except ValueError as ve:
                return jsonify({'status': 'error', 'msg': str(ve)}), 400
            except Exception as fe:
                return jsonify({
                    'status': 'error',
                    'msg': 'Gagal mengambil data dari Google Sheet. '
                           'Pastikan sheet di-share "Anyone with the link" ATAU '
                           'URL memakai Google Apps Script Web App (lihat petunjuk).',
                    'detail': str(fe)[:300],
                }), 502
            user = _current_user()
            log_activity_async(None, 'overtime_driver_refresh', user['role'],
                               user['full_name'], new_data=result, ip=client_ip())
            return jsonify(result)
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # GA HR — refresh sinkronisasi sheet OB/SECURITY
    # ================================================================
    @app.route('/api/overtime/ob/refresh', methods=['POST'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_ob_refresh():
        try:
            full = request.args.get('full', '0') == '1'
            if not full and request.is_json and request.json:
                full = bool(request.json.get('full'))
            try:
                result = _do_refresh_ob(full_sync=full)
            except ValueError as ve:
                return jsonify({'status': 'error', 'msg': str(ve)}), 400
            except Exception as fe:
                return jsonify({
                    'status': 'error',
                    'msg': 'Gagal mengambil data dari Google Sheet OB/Security. '
                           'Pastikan sheet di-share "Anyone with the link" ATAU '
                           'URL memakai Google Apps Script Web App.',
                    'detail': str(fe)[:300],
                }), 502
            user = _current_user()
            log_activity_async(None, 'overtime_ob_refresh', user['role'],
                               user['full_name'], new_data=result, ip=client_ip())
            return jsonify(result)
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # GA HR — daftar overtime OB/SECURITY (migrasi + form publik)
    # ================================================================
    @app.route('/api/overtime/ob-security')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_ob_list():
        try:
            d_from = _parse_date_filter(request.args.get('date_from'), 'Tanggal dari')
            d_to = _parse_date_filter(request.args.get('date_to'), 'Tanggal sampai')
            search = clean(request.args.get('search'))
            posisi = clean(request.args.get('posisi'))
            nama = clean(request.args.get('nama'))
            source = clean(request.args.get('source'))  # 'sheet' | 'form' | 'migrasi'
            where, params = [], []
            if d_from:
                where.append('tanggal >= %s'); params.append(d_from.isoformat())
            if d_to:
                where.append('tanggal <= %s'); params.append(d_to.isoformat())
            if search:
                like = f'%{search}%'
                where.append('(nama LIKE %s OR keterangan LIKE %s OR display_id LIKE %s)')
                params += [like] * 3
            if posisi in POSITIONS:
                where.append('posisi = %s'); params.append(posisi)
            if nama:
                where.append('nama LIKE %s'); params.append(f'%{nama}%')
            if source in ('sheet', 'form', 'migrasi'):
                where.append('source = %s'); params.append(source)

            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            sql = "SELECT * FROM overtime_ob_security"
            if where:
                sql += " WHERE " + " AND ".join(where)
            # v2.39.1: LIMIT 2000 -> 20000 — paritas list dgn jumlah baris sheet.
            sql += " ORDER BY tanggal DESC, id DESC LIMIT 20000"
            cursor.execute(sql, params)
            rows = [_serialize(r) for r in cursor.fetchall()]
            cursor.execute("SELECT COUNT(*) c FROM overtime_ob_security")
            total = cursor.fetchone()['c']
            # v2.40.0: penanda terlambat-submit (melebihi batas jam)
            _dh = get_submit_deadline_hours(conn)
            annotate_submit_late(rows, _dh)
            # v2.43.0: penanda foto mulai=selesai (insiden Sep 2026)
            annotate_foto_issue(rows)
            _sign_overtime_photos(rows)
            cursor.close(); conn.close()
            return jsonify({'data': rows, 'total': total,
                            'submit_deadline_hours': _dh})
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — laporan PDF resmi (Driver / OB-Security) + TTD GA HR
    # ================================================================
    @app.route('/api/overtime/report')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_report():
        try:
            modul = str(request.args.get('modul', 'driver') or '').strip()
            if modul not in ('driver', 'ob'):
                return jsonify({'error': 'Modul harus driver atau ob'}), 400
            d_from = _parse_date_filter(request.args.get('date_from'), 'Tanggal dari')
            d_to = _parse_date_filter(request.args.get('date_to'), 'Tanggal sampai')
            if not d_to and d_from:
                d_to = d_from
            posisi = clean(request.args.get('posisi'))
            nama = clean(request.args.get('nama'))
            source = clean(request.args.get('source'))  # 'sheet' or 'form'
            display_id = clean(request.args.get('display_id'))  # single record

            table = 'overtime_driver' if modul == 'driver' else 'overtime_ob_security'
            where, params = [], []
            if display_id:
                where.append('display_id = %s'); params.append(display_id)
            else:
                if d_from:
                    where.append('tanggal >= %s'); params.append(d_from.isoformat())
                if d_to:
                    where.append('tanggal <= %s'); params.append(d_to.isoformat())
                if posisi in POSITIONS:
                    where.append('posisi = %s'); params.append(posisi)
                if nama:
                    where.append('nama LIKE %s'); params.append(f'%{nama}%')
                if source in ('sheet', 'form', 'migrasi'):
                    where.append('source = %s'); params.append(source)

            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            sql = f'SELECT * FROM {table}'
            if where:
                sql += ' WHERE ' + ' AND '.join(where)
            # v2.39.1: LIMIT 3000 -> 50000 — rekap tanpa filter tanggal mencakup
            # seluruh arsip 2020-2026 (8.7rb+ baris Driver).
            sql += ' ORDER BY tanggal DESC, id DESC LIMIT 50000'
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            cursor.close(); conn.close()

            date_label = f'{d_from or d_to} s/d {d_to}' if d_from else str(d_to or 'semua')
            if display_id:
                date_label = f'Record: {display_id}'
            filters = {}
            if posisi:
                filters['Posisi'] = posisi
            if nama:
                filters['Nama'] = nama
            if source in ('sheet', 'form'):
                filters['Sumber'] = 'Google Sheet' if source == 'sheet' else 'Aplikasi'
            user_info = _current_user()
            pdf = OvertimeReportPDF()
            # v2.37.7: kop mengikuti cabang sesi (tabel branches).
            try:
                pdf.set_identity(branch_code=session_user('branch_code', ''))
            except Exception as exc:
                note('overtime.pdf_identity', exc, critical=False)
            pdf.generate(rows, modul=modul, date_label=date_label,
                         filters=filters, generated_by=user_info['full_name'])
            buf = io.BytesIO()
            pdf.output(buf)
            buf.seek(0)
            fname = f'Laporan_Overtime_{modul}_{(d_to or date.today()).isoformat()}.pdf'
            response = make_response(buf.read())
            response.headers['Content-Type'] = 'application/pdf'
            response.headers['Content-Disposition'] = f'attachment; filename={fname}'
            return response
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — Report Detail per Driver (File 2 format)
    # ================================================================
    @app.route('/api/overtime/detail-report')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_detail_report():
        """Report detail per driver/OB — PDF or Excel.
        Params: nama, date_from, date_to, format (pdf/xlsx), modul (driver|ob)
        """
        try:
            from modules.pdf_generator import OvertimeDetailReportPDF, generate_overtime_detail_excel

            modul = str(request.args.get('modul', 'driver') or '').strip()
            if modul not in ('driver', 'ob'):
                modul = 'driver'

            nama = clean(request.args.get('nama'))
            if not nama:
                return jsonify({'error': 'Parameter nama wajib diisi'}), 400

            d_from = _parse_date_filter(request.args.get('date_from'), 'Tanggal dari')
            d_to = _parse_date_filter(request.args.get('date_to'), 'Tanggal sampai')
            if not d_to and d_from:
                d_to = d_from

            table = _OT_TABLES[modul]
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            where = ['nama LIKE %s']
            params = [f'%{nama}%']
            if d_from:
                where.append('tanggal >= %s'); params.append(d_from.isoformat())
            if d_to:
                where.append('tanggal <= %s'); params.append(d_to.isoformat())
            # v2.39.1: LIMIT 500 -> 10000 — detail per karyawan utk pemilik jam
            # lembur terbanyak tetap utuh tanpa filter tanggal.
            sql = f"SELECT * FROM {table} WHERE {' AND '.join(where)} ORDER BY tanggal DESC, waktu_mulai DESC, id DESC LIMIT 10000"
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            cursor.close(); conn.close()

            if not rows:
                return jsonify({'error': f'Tidak ada data overtime untuk "{nama}"'}), 404

            date_label = f'{d_from or "-"} s/d {d_to or "-"}' if d_from or d_to else 'Semua Periode'
            export_format = request.args.get('format', 'pdf').lower()
            driver_role = 'DRIVER' if modul == 'driver' else ((rows[0].get('posisi') or 'OB/SECURITY').upper() if rows else 'OB/SECURITY')

            if export_format == 'xlsx':
                buf = generate_overtime_detail_excel(rows, driver_name=nama, driver_role=driver_role, date_label=date_label, modul=modul)
                buf.seek(0)
                # Sanitize filename to prevent header injection.
                safe_nama = re.sub(r'[^a-zA-Z0-9_-]', '_', nama)[:50]
                fname = f'Overtime_{safe_nama}_{(d_to or date.today()).isoformat()}.xlsx'
                response = make_response(buf.read())
                response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                response.headers['Content-Disposition'] = f'attachment; filename={fname}'
                return response
            else:
                user_info = _current_user()
                pdf = OvertimeDetailReportPDF()
                # v2.37.7: kop mengikuti cabang sesi (tabel branches).
                try:
                    pdf.set_identity(branch_code=session_user('branch_code', ''))
                except Exception as exc:
                    note('overtime.pdf_identity', exc, critical=False)
                pdf.generate(rows, driver_name=nama, driver_role=driver_role,
                             date_label=date_label, generated_by=user_info['full_name'], modul=modul)
                buf = io.BytesIO()
                pdf.output(buf)
                buf.seek(0)
                safe_nama = re.sub(r'[^a-zA-Z0-9_-]', '_', nama)[:50]
                fname = f'Overtime_{safe_nama}_{(d_to or date.today()).isoformat()}.pdf'
                response = make_response(buf.read())
                response.headers['Content-Type'] = 'application/pdf'
                response.headers['Content-Disposition'] = f'attachment; filename={fname}'
                return response
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — Cetak Form Permohonan Overtime
    # ================================================================
    @app.route('/api/overtime/form-pdf')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_form_pdf():
        """Generate Formulir Permohonan Overtime PDF untuk satu record.
        Params: id, display_id, modul (driver|ob, default=driver)
        """
        try:
            from modules.pdf_generator import OvertimeFormPDF

            modul = str(request.args.get('modul', 'driver') or '').strip()
            if modul not in ('driver', 'ob'):
                modul = 'driver'

            record_id = request.args.get('id')
            display_id = request.args.get('display_id')
            if not record_id and not display_id:
                return jsonify({'error': 'Parameter id atau display_id wajib diisi'}), 400

            table = 'overtime_driver' if modul == 'driver' else 'overtime_ob_security'
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            if record_id:
                cursor.execute(f'SELECT * FROM {table} WHERE id = %s', (record_id,))
            else:
                cursor.execute(f'SELECT * FROM {table} WHERE display_id = %s', (display_id,))
            row = cursor.fetchone()
            cursor.close(); conn.close()

            if not row:
                return jsonify({'error': 'Data overtime tidak ditemukan'}), 404

            pdf = OvertimeFormPDF()
            # v2.37.7: kop Form OT mengikuti cabang sesi (tabel branches) —
            # bukan selalu alamat Kantor Pusat.
            try:
                pdf.set_identity(branch_code=session_user('branch_code', ''))
            except Exception:
                pass  # gagal ambil identitas cabang → kop identitas global
            pdf.generate(row, modul=modul)
            buf = io.BytesIO()
            pdf.output(buf)
            buf.seek(0)
            pdf_bytes = buf.read()
            fname = f'Form_OT_{modul.upper()}_{row.get("display_id", row.get("id", "unknown"))}.pdf'
            response = make_response(pdf_bytes)
            response.headers['Content-Type'] = 'application/pdf'
            response.headers['Content-Disposition'] = f'attachment; filename={fname}'
            # v2.35.0 (Tahap 6/6 ISO): catat integritas ke registri (best-effort).
            try:
                from modules.doc_integrity import register_pdf
                doc_no = row.get('display_id') or f'{modul}-id-{row.get("id")}'
                register_pdf(f'ot_form_{modul}', doc_no, pdf_bytes,
                             signer_name=session_user('full_name', session_user('user_name', '')),
                             signer_role=session_user('user_role', ''),
                             branch_code=session_user('branch_code', ''),
                             filename=fname, meta={'nama': row.get('nama'),
                                                   'tanggal': str(row.get('tanggal') or '')})
            except Exception:
                pass  # registri tidak boleh menggagalkan unduhan PDF
            return response
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — daftar nama unik untuk autocomplete filter
    # ================================================================
    @app.route('/api/overtime/names')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_names():
        """Return distinct names from both tables for autocomplete."""
        try:
            modul = str(request.args.get('modul', '') or '').strip()
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            names = set()
            if modul in ('driver', ''):
                cursor.execute('SELECT DISTINCT nama FROM overtime_driver WHERE nama<>\'\' ORDER BY nama')
                names.update(r['nama'] for r in cursor.fetchall())
            if modul in ('ob', ''):
                cursor.execute('SELECT DISTINCT nama FROM overtime_ob_security WHERE nama<>\'\' ORDER BY nama')
                names.update(r['nama'] for r in cursor.fetchall())
            cursor.close(); conn.close()
            return jsonify({'names': sorted(names)})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — ringkasan statistik kedua modul
    # ================================================================
    @app.route('/api/overtime/stats')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_stats():
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) c FROM overtime_driver")
            driver_total = cursor.fetchone()['c']
            cursor.execute("SELECT posisi, COUNT(*) c FROM overtime_ob_security GROUP BY posisi")
            by_pos = {r['posisi']: r['c'] for r in cursor.fetchall()}
            cursor.execute("SELECT COUNT(*) c FROM overtime_ob_security")
            ob_total = cursor.fetchone()['c']
            cursor.execute("SELECT config_value FROM system_config "
                           "WHERE config_key='overtime_driver_last_refresh'")
            lr = cursor.fetchone()
            cursor.execute("SELECT config_value FROM system_config "
                           "WHERE config_key='overtime_ob_last_refresh'")
            ob_lr = cursor.fetchone()
            cursor.close(); conn.close()
            return jsonify({
                'driver': {'total': driver_total,
                           'last_refresh': (lr['config_value'] if lr else 'Belum pernah refresh')},
                'ob_security': {'total': ob_total, 'by_position': by_pos,
                                'last_refresh': (ob_lr['config_value'] if ob_lr else 'Belum pernah refresh')},
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    # ================================================================
    # GA HR — konfigurasi sumber data sheet (Driver + OB/Security)
    # ================================================================
    @app.route('/api/overtime/config')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_config_get():
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT config_key, config_value FROM system_config "
                           "WHERE config_key LIKE 'overtime_%'")
            cfg = {r['config_key']: r['config_value'] for r in cursor.fetchall()}
            # v2.40.0: batas waktu submit (baca dari cfg sebelum koneksi ditutup)
            try:
                _dh = int(str(cfg.get('overtime_submit_deadline_hours', '')).strip())
                if not (1 <= _dh <= 168):
                    _dh = DEFAULT_OT_SUBMIT_DEADLINE_HOURS
            except (TypeError, ValueError):
                _dh = DEFAULT_OT_SUBMIT_DEADLINE_HOURS
            cursor.close(); conn.close()
            return jsonify({
                'sheet_url': cfg.get('overtime_driver_sheet_url', ''),
                'last_refresh': cfg.get('overtime_driver_last_refresh', 'Belum pernah refresh'),
                'ob_sheet_url': cfg.get('overtime_ob_sheet_url', ''),
                'ob_last_refresh': cfg.get('overtime_ob_last_refresh', 'Belum pernah refresh'),
                # v2.40.0: batas waktu submit overtime (jam setelah jam selesai OT)
                'submit_deadline_hours': _dh,
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/overtime/config', methods=['PATCH'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_config_set():
        try:
            data = request.get_json(silent=True) or {}
            # v2.40.0: pengaturan batas waktu submit (jam setelah jam selesai OT)
            # — dikirim tanpa sheet_url, mis. {submit_deadline_hours: 24}
            if data.get('submit_deadline_hours') is not None:
                try:
                    hours = int(data.get('submit_deadline_hours'))
                except (TypeError, ValueError):
                    return jsonify({'status': 'error', 'msg': 'Batas waktu harus angka jam'}), 400
                if hours < 1 or hours > 168:
                    return jsonify({'status': 'error', 'msg': 'Batas waktu harus 1-168 jam'}), 400
                conn = get_db_connection()
                if not conn:
                    return jsonify({'status': 'error', 'msg': 'DB error'}), 500
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO system_config (config_key, config_value) VALUES (%s,%s) "
                    "ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)",
                    ('overtime_submit_deadline_hours', str(hours)))
                conn.commit()
                cursor.close(); conn.close()
                user = _current_user()
                log_activity_async(None, 'overtime_config', user['role'], user['full_name'],
                                   new_data={'submit_deadline_hours': hours}, ip=client_ip())
                return jsonify({'status': 'success',
                                'msg': f'Batas waktu submit: {hours} jam setelah jam selesai OT'})
            modul = clean(data.get('modul', 'driver'))
            if modul not in ('driver', 'ob'):
                modul = 'driver'
            url = clean(data.get('sheet_url'))
            if not url:
                return jsonify({'status': 'error', 'msg': 'URL tidak boleh kosong'}), 400
            if not url.startswith('http://') and not url.startswith('https://'):
                return jsonify({'status': 'error', 'msg': 'URL harus diawali http(s)://'}), 400
            config_key = 'overtime_driver_sheet_url' if modul == 'driver' else 'overtime_ob_sheet_url'
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO system_config (config_key, config_value) VALUES (%s,%s) "
                "ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)",
                (config_key, url[:600]))
            conn.commit()
            user = _current_user()
            log_activity_async(None, 'overtime_config', user['role'], user['full_name'],
                               new_data={'modul': modul, 'sheet_url': url[:120]}, ip=client_ip())
            cursor.close(); conn.close()
            label = 'Driver' if modul == 'driver' else 'OB/Security'
            return jsonify({'status': 'success', 'msg': f'URL sumber data {label} diperbarui'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # GA HR — edit & hapus data overtime (Driver / OB-Security)
    # ================================================================
    def _ot_row(modul, row_id):
        """Ambil satu baris overtime utk keperluan edit/hapus. Return dict/None."""
        conn = get_db_connection()
        if not conn:
            return None
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"SELECT * FROM {_OT_TABLES[modul]} WHERE id=%s", (row_id,))
        row = cursor.fetchone()
        cursor.close(); conn.close()
        return _serialize(row) if row else None

    @app.route('/api/overtime/<modul>/<int:row_id>', methods=['PATCH'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_update(modul, row_id):
        try:
            if modul not in _OT_TABLES:
                return jsonify({'status': 'error', 'msg': 'Modul harus driver atau ob'}), 400
            old = _ot_row(modul, row_id)
            if not old:
                return jsonify({'status': 'error', 'msg': 'Data tidak ditemukan'}), 404

            # v2.36.0: ACC berjenjang — pengajuan OT masih menunggu/ditolak
            # atasan (GA HR utk driver, Admin utk OB/Security) → finalisasi
            # data ditahan (409) sampai seluruh ACC selesai.
            _ot_doc_type = 'overtime_driver' if modul == 'driver' else 'overtime_ob'
            _gconn = get_db_connection()
            if not _gconn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            try:
                allowed, resp = gate_approval(_gconn, _ot_doc_type, row_id)
            finally:
                try:
                    _gconn.close()
                except Exception:
                    pass
            if not allowed:
                return resp

            data = request.get_json(silent=True) or {}
            sets, params = [], []
            for col in _OT_COLUMNS[modul]:
                if col not in data:
                    continue
                # Handle None/null values — don't convert to string "None"
                raw = data[col]
                if raw is None:
                    val = ''
                else:
                    val = clean(str(raw))
                if col == 'tanggal':
                    val = parse_date_any(val) or val
                elif col == 'posisi':
                    if val not in POSITIONS:
                        return jsonify({'status': 'error',
                                        'msg': 'Posisi harus OB atau Security'}), 400
                elif col in ('waktu_mulai', 'waktu_selesai'):
                    val = (parse_time_any(val) or val)[:20]
                # v2.42.1: foto bukti dikirim sebagai data-URL base64 → simpan
                # ke file via _save_overtime_foto (bukan string polos ke DB).
                elif col in ('foto_mulai', 'foto_selesai'):
                    val = _save_overtime_foto(val, old.get('display_id') or f"OT{row_id}",
                                              'mulai' if col == 'foto_mulai' else 'selesai')
                elif col == 'email':
                    val = val[:150]
                elif col in ('keterangan',):
                    val = val[:500]
                elif col in ('nama', 'broker', 'manager'):
                    val = val[:150]
                elif col == 'no_kendaraan':
                    val = val[:30]
                sets.append(f'{col}=%s'); params.append(val)
            if not sets:
                return jsonify({'status': 'error', 'msg': 'Tidak ada kolom yang diubah'}), 400

            # v2.42.1: cegah kedua kolom foto menunjuk file yang sama
            # (admin salah unggah foto yang sama di dua slot).
            _new_fotos = dict(zip(sets, params))
            _fm = _new_fotos.get('foto_mulai=%s', old.get('foto_mulai') or '')
            _fs = _new_fotos.get('foto_selesai=%s', old.get('foto_selesai') or '')
            if _fm and _fs and _fm == _fs:
                return jsonify({'status': 'error',
                                'msg': 'Foto mulai dan foto selesai tidak boleh file yang sama'}), 400

            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE {_OT_TABLES[modul]} SET {', '.join(sets)} WHERE id=%s",
                params + [row_id])
            conn.commit()
            user = _current_user()
            log_activity_async(None, 'overtime_update', user['role'], user['full_name'],
                               old_data={'id': row_id, 'modul': modul},
                               new_data={'id': row_id, 'modul': modul,
                                         'changes': {c: clean(str(data[c])) for c in _OT_COLUMNS[modul] if c in data}},
                               ip=client_ip())
            cursor.close(); conn.close()
            return jsonify({'status': 'success', 'msg': 'Data overtime diperbarui'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    @app.route('/api/overtime/<modul>/<int:row_id>', methods=['DELETE'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_delete(modul, row_id):
        try:
            if modul not in _OT_TABLES:
                return jsonify({'status': 'error', 'msg': 'Modul harus driver atau ob'}), 400
            old = _ot_row(modul, row_id)
            if not old:
                return jsonify({'status': 'error', 'msg': 'Data tidak ditemukan'}), 404
            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(f"DELETE FROM {_OT_TABLES[modul]} WHERE id=%s", (row_id,))
            conn.commit()
            user = _current_user()
            log_activity_async(None, 'overtime_delete', user['role'], user['full_name'],
                               old_data={'id': row_id, 'modul': modul,
                                         'nama': old.get('nama'), 'tanggal': str(old.get('tanggal'))},
                               ip=client_ip())
            cursor.close(); conn.close()
            return jsonify({'status': 'success', 'msg': 'Data overtime dihapus'})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # v2.43.0 — Admin/GA HR: daftar baris foto MULAI=SELESAI (insiden
    # Sep 2026) untuk tindak lanjut per user + penggantian foto bukti.
    # ================================================================
    @app.route('/api/overtime/foto-issues')
    @role_required(['ga_hr', 'admin'])
    def api_overtime_foto_issues():
        """Daftar baris overtime OB/Security dengan foto mulai == foto selesai.

        Dikelompokkan per user (nama + posisi) supaya GA HR bisa menindak
        lanjuti per orang: berapa OT yang terdampak & periode mana saja.
        """
        try:
            conn = get_db_connection()
            if not conn:
                return jsonify({'error': 'DB error'}), 500
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, display_id, nama, posisi, tanggal, waktu_mulai, "
                "waktu_selesai, foto_mulai, foto_selesai, submitted_at "
                "FROM overtime_ob_security "
                "WHERE foto_mulai LIKE '/uploads/%' AND foto_selesai LIKE '/uploads/%' "
                "ORDER BY nama, tanggal DESC, id DESC")
            rows = [_serialize(r) for r in cursor.fetchall()]
            cursor.close(); conn.close()
            # Klasifikasi isi file (MD5 + piksel) — sama seperti riwayat user.
            annotate_foto_issue(rows)
            _sign_overtime_photos(rows)
            korban = [r for r in rows if r.get('foto_issue')]
            # Grouping per user (helper teruji)
            user_list = group_foto_issue_users(korban)
            return jsonify({'total_rows': len(rows), 'total_issue': len(korban),
                            'users': user_list})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/overtime/<modul>/<int:row_id>/replace-foto', methods=['POST'])
    @role_required(['ga_hr', 'admin'])
    def api_overtime_replace_foto(modul, row_id):
        """Ganti satu foto bukti (mulai/selesai) dengan unggahan baru.

        Body JSON: {"slot": "mulai"|"selesai", "foto": "data:image/...;base64,..."}
        Dipakai untuk pemulihan foto korban insiden foto-identik (v2.42.1/2.43.0).
        """
        try:
            if modul not in _OT_TABLES:
                return jsonify({'status': 'error', 'msg': 'Modul harus driver atau ob'}), 400
            data = request.get_json(silent=True) or {}
            slot = data.get('slot')
            if slot not in ('mulai', 'selesai'):
                return jsonify({'status': 'error', 'msg': 'Slot harus mulai atau selesai'}), 400
            b64 = data.get('foto') or ''
            if not (isinstance(b64, str) and b64.startswith('data:image')):
                return jsonify({'status': 'error', 'msg': 'Foto wajib data-URL base64'}), 400

            old = _ot_row(modul, row_id)
            if not old:
                return jsonify({'status': 'error', 'msg': 'Data tidak ditemukan'}), 404

            col = f'foto_{slot}'
            url = _save_overtime_foto(b64, old.get('display_id') or f'OT{row_id}', slot)
            if not url:
                return jsonify({'status': 'error', 'msg': 'Gagal menyimpan foto (format/ukuran tidak didukung)'}), 400

            conn = get_db_connection()
            if not conn:
                return jsonify({'status': 'error', 'msg': 'DB error'}), 500
            cursor = conn.cursor()
            cursor.execute(f"UPDATE {_OT_TABLES[modul]} SET {col}=%s WHERE id=%s", (url, row_id))
            conn.commit()
            cursor.close(); conn.close()

            user = _current_user()
            log_activity_async(None, 'overtime_replace_foto', user['role'], user['full_name'],
                               old_data={'id': row_id, 'modul': modul, col: old.get(col)},
                               new_data={'id': row_id, 'modul': modul, col: url},
                               ip=client_ip())
            signed = sign_upload_url(url) if str(url).startswith('/uploads/overtime/') else url
            return jsonify({'status': 'success', 'msg': f'Foto {slot} diperbarui', 'url': signed})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500

    # ================================================================
    # Admin — cleanup foto overtime (> 6 bulan)
    # ================================================================
    @app.route('/api/overtime/cleanup-photos', methods=['POST'])
    @role_required(['admin'])
    def api_overtime_cleanup_photos():
        """Hapus foto overtime yang lebih lama dari 180 hari (6 bulan).
        Bisa dipanggil manual atau oleh cron job.
        """
        try:
            result = _cleanup_old_photos(max_age_days=180)
            user = _current_user()
            log_activity_async(None, 'overtime_photo_cleanup', user['role'],
                               user['full_name'], new_data=result, ip=client_ip())
            return jsonify({'status': 'success', 'msg': f"{result['deleted']} foto dihapus, {result['errors']} error", **result})
        except Exception as e:
            return jsonify({'status': 'error', 'msg': str(e)}), 500
