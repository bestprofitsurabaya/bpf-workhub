"""Registry job CCTV: antrean, progres, retensi, kuota, dan hidrasi."""

import json
import os
import shutil
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

MAX_CONCURRENT = 1
MAX_JOBS = 100
_TZ = timezone(timedelta(hours=7))
_ACTIVE = ('antre', 'jalan')

_jobs: dict[str, dict] = {}
_events: dict[str, threading.Event] = {}
_threads: dict[str, threading.Thread] = {}
_lock = threading.RLock()
_sem = threading.BoundedSemaphore(MAX_CONCURRENT)
_default_runner = None
_maintenance = None
_base: str | None = None


class JobRejected(RuntimeError):
    """Job ditolak karena kuota atau batas antrean."""


def set_runner(fn) -> None:
    global _default_runner
    _default_runner = fn


def _now() -> datetime:
    return datetime.now(_TZ)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=_TZ)
    return value.astimezone(_TZ).isoformat()


def _parse_time(text) -> datetime | None:
    if not text:
        return None
    try:
        value = datetime.fromisoformat(str(text))
    except (TypeError, ValueError):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=_TZ)
    return value


def _job_dir(base, job_id) -> str:
    return os.path.join(os.path.abspath(base), 'jobs', str(job_id))


def _meta_path(base, job_id) -> str:
    return os.path.join(_job_dir(base, job_id), 'meta.json')


def _write_meta(base, job: dict) -> None:
    directory = _job_dir(base, job['id'])
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, 'meta.json')
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(job, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _recorder_label(recorder: str) -> str:
    try:
        from .config import load_config
        for rec in load_config().recorders:
            if rec.key == recorder:
                return rec.label
    except Exception:
        pass
    return str(recorder).upper()


def _new_id() -> str:
    return f"{_now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"


def _public_copy(value):
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def _ensure_base(base: str) -> str:
    """Satu proses melayani satu folder data; pindah base = mulai bersih."""
    global _base
    base = os.path.abspath(base)
    if _base != base:
        with _lock:
            _jobs.clear()
            _events.clear()
            _threads.clear()
        _base = base
    return base


def create_job(base, *, user, role, recorder, channel, channel_title,
               begin, end, mode, zones, filters, runner=None) -> dict:
    base = _ensure_base(base)
    os.makedirs(os.path.join(base, 'jobs'), exist_ok=True)
    cleanup(base)
    with _lock:
        active = sum(1 for j in _jobs.values() if j.get('status') in _ACTIVE)
        if active >= MAX_JOBS:
            raise JobRejected('Antrean job CCTV sedang penuh.')
    from .config import load_config
    settings = load_config()
    if not quota_ok(base, settings.quota_bytes):
        raise JobRejected('Kuota penyimpanan CCTV penuh; hapus job lama.')
    if not disk_free_ok(base, settings.min_free_bytes):
        need = settings.min_free_bytes / 1024 ** 3
        raise JobRejected(
            f'Ruang disk server kurang dari {need:.0f} GB; job ditolak.')

    channel_number = int(channel)
    now = _now()
    job = {
        'id': _new_id(),
        'user': user,
        'role': role,
        'created_at': _iso(now),
        'updated_at': _iso(now),
        'status': 'antre',
        'stage': 'antre',
        'progress': 0,
        'message': 'Menunggu antrean.',
        'recorder': recorder,
        'recorder_label': _recorder_label(recorder),
        'channel': channel_number,
        'channel_number': channel_number,
        'channel_title': channel_title or '',
        'begin': _iso(begin),
        'end': _iso(end),
        'mode': mode,
        'zones': _public_copy(zones or []),
        'filters': _public_copy(filters or {}),
        'actual_start': None,
        'coverage': None,
        'files': [],
        'moments': [],
        'metrics': {},
    }
    os.makedirs(_job_dir(base, job['id']), exist_ok=True)
    _write_meta(base, job)
    with _lock:
        _jobs[job['id']] = job
        _events[job['id']] = threading.Event()

    chosen = runner or _default_runner
    if chosen is None:
        def chosen(j: dict):
            from .worker import run_job
            return run_job(base, j)
    thread = threading.Thread(target=_run, args=(base, job, chosen),
                              daemon=True, name=f"cctv-{job['id']}")
    with _lock:
        _threads[job['id']] = thread
    thread.start()
    thread.join(timeout=0.1)   # beri worker kesempatan menulis status awal
    return _public_copy(job)


def _run(base, job, runner) -> None:
    job_id = job['id']
    _sem.acquire()
    try:
        try:
            with _lock:
                if job.get('status') == 'dibatalkan':
                    return
                job['status'] = 'jalan'
                job['stage'] = 'antre'
                job['message'] = 'Job berjalan.'
                job['updated_at'] = _iso(_now())
                _write_meta(base, job)
            runner(job)
        except Exception as exc:  # noqa: BLE001 - pesan disanitasi runner
            with _lock:
                if job.get('status') not in ('dibatalkan',):
                    job['status'] = 'gagal'
                    job['stage'] = 'gagal'
                    job['message'] = str(exc)[:300] or 'Job gagal.'
                    job['updated_at'] = _iso(_now())
                    try:
                        _write_meta(base, job)
                    except OSError:
                        pass
            return
        with _lock:
            if job.get('status') not in ('dibatalkan', 'gagal'):
                job['status'] = 'selesai'
                job['stage'] = 'selesai'
                job['progress'] = 100
                job['message'] = job.get('message') or 'Selesai.'
                job['updated_at'] = _iso(_now())
                _write_meta(base, job)
    finally:
        with _lock:
            _threads.pop(job_id, None)
        _sem.release()


def get_job(job_id) -> dict | None:
    with _lock:
        job = _jobs.get(job_id)
        return public(job) if job else None


def update(base, job: dict, **fields) -> None:
    """Simpan perubahan stage/progres ke memori dan ``meta.json``."""
    with _lock:
        job.update(fields)
        job['updated_at'] = _iso(_now())
        try:
            _write_meta(base, job)
        except OSError:
            pass


def job_event(job_id) -> threading.Event:
    """Event pembatalan milik job (dibuat bila belum ada)."""
    with _lock:
        event = _events.get(job_id)
        if event is None:
            event = threading.Event()
            _events[job_id] = event
        return event


def _internal(job_id) -> dict | None:
    with _lock:
        return _jobs.get(job_id)


def list_jobs(user, include_all=False) -> list[dict]:
    with _lock:
        items = list(_jobs.values())
    if not include_all:
        items = [j for j in items if j.get('user') == user]
    items.sort(key=lambda j: str(j.get('created_at', '')), reverse=True)
    return [public(j) for j in items]


def _may_touch(job, user, include_all) -> bool:
    return bool(include_all) or job.get('user') == user


def cancel_job(job_id, user, include_all=False) -> bool:
    with _lock:
        job = _jobs.get(job_id)
        if not job or not _may_touch(job, user, include_all):
            return False
        if job.get('status') not in _ACTIVE:
            return False
        event = _events.get(job_id)
        if event is not None:
            event.set()
        job['status'] = 'dibatalkan'
        job['stage'] = 'gagal'
        job['message'] = 'Dibatalkan pengguna.'
        job['updated_at'] = _iso(_now())
        if _base:
            try:
                _write_meta(_base, job)
            except OSError:
                pass
        return True


def delete_job(job_id, user, include_all=False) -> bool:
    with _lock:
        job = _jobs.get(job_id)
        if not job or not _may_touch(job, user, include_all):
            return False
        # Job aktif masih menulis ke foldernya; hapus hanya setelah berhenti.
        if job.get('status') in _ACTIVE:
            return False
        _jobs.pop(job_id, None)
        _events.pop(job_id, None)
    if not _base:
        return True
    shutil.rmtree(_job_dir(_base, job_id), ignore_errors=True)
    return True


def public(job: dict) -> dict:
    keys = (
        'id', 'user', 'role', 'created_at', 'updated_at', 'status', 'stage',
        'progress', 'message', 'recorder', 'recorder_label', 'channel',
        'channel_number', 'channel_title', 'begin', 'end', 'mode', 'zones',
        'filters', 'actual_start', 'lead_seconds', 'coverage', 'files',
        'moments', 'metrics',
    )
    return {k: _public_copy(job.get(k)) for k in keys if k in job}


def rehydrate(base) -> None:
    base = _ensure_base(base)
    jobs_root = os.path.join(base, 'jobs')
    with _lock:
        _jobs.clear()
        _events.clear()
    if not os.path.isdir(jobs_root):
        return
    for name in sorted(os.listdir(jobs_root)):
        meta = os.path.join(jobs_root, name, 'meta.json')
        if not os.path.isfile(meta):
            continue
        try:
            with open(meta, encoding='utf-8') as fh:
                job = json.load(fh)
            job_id = str(job.get('id') or name)
            job['id'] = job_id
        except (OSError, ValueError):
            continue
        if job.get('status') in _ACTIVE:
            job['status'] = 'terputus'
            job['stage'] = 'gagal'
            job['message'] = 'Server restart; job terputus.'
            job['updated_at'] = _iso(_now())
            for leftover in ('source.h264', 'frames'):
                target = os.path.join(jobs_root, name, leftover)
                if os.path.isdir(target):
                    shutil.rmtree(target, ignore_errors=True)
                elif os.path.exists(target):
                    try:
                        os.remove(target)
                    except OSError:
                        pass
            try:
                _write_meta(base, job)
            except OSError:
                pass
        with _lock:
            _jobs[job_id] = job
            _events[job_id] = threading.Event()


def cleanup(base, *, now=None) -> None:
    base = os.path.abspath(base)
    jobs_root = os.path.join(base, 'jobs')
    try:
        from .config import load_config
        days = load_config().retention_days
    except Exception:
        days = 7
    now = now or datetime.now(timezone.utc)
    if not os.path.isdir(jobs_root):
        return
    removed = []
    for name in os.listdir(jobs_root):
        meta = os.path.join(jobs_root, name, 'meta.json')
        if not os.path.isfile(meta):
            continue
        try:
            with open(meta, encoding='utf-8') as fh:
                created = _parse_time(json.load(fh).get('created_at'))
        except (OSError, ValueError):
            continue
        if created is None:
            continue
        if (now - created).total_seconds() > days * 86400:
            shutil.rmtree(os.path.join(jobs_root, name), ignore_errors=True)
            removed.append(name)
    if removed:
        with _lock:
            for name in removed:
                _jobs.pop(name, None)
                _events.pop(name, None)
    try:
        from .audit import cleanup as audit_cleanup
        audit_cleanup(base)
    except Exception:
        pass


def dir_size(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            full = os.path.join(root, name)
            if os.path.islink(full):
                continue
            try:
                total += os.path.getsize(full)
            except OSError:
                pass
    return total


def quota_ok(base, limit_bytes) -> bool:
    return dir_size(base) < int(limit_bytes)


def disk_free_ok(base, min_free_bytes) -> bool:
    """Tolak job bila sisa disk host di bawah ambang aman."""
    try:
        free = shutil.disk_usage(os.path.abspath(base)).free
    except OSError:
        return True   # statistik disk tidak tersedia: jangan blokir pengguna
    return free >= int(min_free_bytes)


def start_maintenance(base, interval=6 * 3600) -> None:
    """Bersihkan retensi dan audit secara berkala di latar belakang."""
    global _maintenance
    base = os.path.abspath(base)
    with _lock:
        if _maintenance is not None:
            return
        if str(os.environ.get('CCTV_MAINTENANCE_DISABLED') or '') == '1':
            return

        def loop():
            while True:
                time.sleep(interval)
                try:
                    from . import runtime
                    runtime.run_blocking(cleanup, base)
                except Exception:
                    pass

        thread = threading.Thread(target=loop, daemon=True,
                                  name='cctv-maintenance')
        _maintenance = thread
        thread.start()
