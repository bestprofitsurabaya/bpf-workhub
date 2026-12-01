"""Audit ringkas untuk aksi CCTV (JSONL, tanpa kredensial)."""

import json
import os
import threading
from datetime import datetime, timedelta, timezone

_LOCK = threading.Lock()
_TZ = timezone(timedelta(hours=7))
_FIELDS = ('recorder', 'channel', 'begin', 'end', 'job', 'file')


def _path(base: str) -> str:
    return os.path.join(os.path.abspath(base), 'audit.jsonl')


def _clean(value, limit=240):
    if value is None:
        return None
    if isinstance(value, (int, float, bool)):
        return value
    return str(value)[:limit]


def record(base, action, *, user, role, ip, **fields) -> None:
    entry = {
        'ts': datetime.now(_TZ).isoformat(timespec='seconds'),
        'user': _clean(user),
        'role': _clean(role),
        'ip': _clean(ip),
        'action': _clean(action),
    }
    for key in _FIELDS:
        if key in fields and fields[key] is not None:
            entry[key] = _clean(fields[key])
    path = _path(base)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    line = json.dumps(entry, ensure_ascii=False, separators=(',', ':'))
    with _LOCK:
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')


def cleanup(base, days=90, now=None) -> None:
    path = _path(base)
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    # Baca + tulis di dalam lock yang sama; record() menulis di lock ini juga,
    # sehingga entri baru tidak hilang di antara pembacaan dan penggantian.
    with _LOCK:
        if not os.path.isfile(path):
            return
        kept = []
        try:
            with open(path, encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                        ts = datetime.fromisoformat(str(item.get('ts')))
                    except (TypeError, ValueError):
                        continue
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=_TZ)
                    if ts >= cutoff:
                        kept.append(line)
        except OSError:
            return
        tmp = path + '.tmp'
        try:
            with open(tmp, 'w', encoding='utf-8') as fh:
                for line in kept:
                    fh.write(line + '\n')
            os.replace(tmp, path)
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass
