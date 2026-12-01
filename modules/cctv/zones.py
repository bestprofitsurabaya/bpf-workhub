"""Zona analisis ternormalisasi (0..1) per recorder/kanal."""

import json
import os
import re
import threading
import uuid

_LOCK = threading.RLock()
_EPS = 1e-9
_MIN_SIDE = 0.02


def validate(box: dict) -> tuple[float, float, float, float]:
    """Kembalikan ``(x, y, w, h)`` ternormalisasi atau raise ValueError."""
    try:
        x = float(box['x'])
        y = float(box['y'])
        w = float(box['w'])
        h = float(box['h'])
    except (KeyError, TypeError, ValueError):
        raise ValueError('kotak zona tidak valid') from None
    if not all(-_EPS <= v <= 1 + _EPS for v in (x, y, w, h)):
        raise ValueError('koordinat zona harus 0..1')
    if w <= _MIN_SIDE or h <= _MIN_SIDE:
        raise ValueError('ukuran zona terlalu kecil')
    if x < -_EPS or y < -_EPS or x + w > 1 + _EPS or y + h > 1 + _EPS:
        raise ValueError('zona keluar dari bingkai')
    return (max(0.0, x), max(0.0, y), min(1.0, w), min(1.0, h))


def crop_filter(box, width: int, height: int) -> str:
    x, y, w, h = (float(v) for v in box)
    cw = max(2, int(round(w * int(width))))
    ch = max(2, int(round(h * int(height))))
    cx = max(0, int(round(x * int(width))))
    cy = max(0, int(round(y * int(height))))
    return f'crop={cw}:{ch}:{cx}:{cy}'


def _clean_name(name: str) -> str:
    text = re.sub(r'\s+', ' ', str(name or '')).strip()
    return text[:40] or 'Zona'


def _safe_key(recorder: str, channel) -> str:
    rec = re.sub(r'[^A-Za-z0-9_-]', '', str(recorder))[:32] or 'dvr'
    try:
        ch = int(channel)
    except (TypeError, ValueError):
        raise ValueError('nomor kanal tidak valid') from None
    if ch < 1 or ch > 64:
        raise ValueError('nomor kanal harus 1..64')
    return f'{rec}-{ch}'


def _path(base, recorder: str, channel) -> str:
    return os.path.join(os.path.abspath(base), 'zones',
                        _safe_key(recorder, channel) + '.json')


def load(base, recorder: str, channel: int) -> list[dict]:
    path = _path(base, recorder, channel)
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [z for z in data if isinstance(z, dict) and 'box' in z]


def _write(path: str, items: list[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(items, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def save(base, recorder: str, channel: int, name: str, box: dict) -> dict:
    from .config import load_config
    limit = load_config().max_zones
    path = _path(base, recorder, channel)
    normalized = validate(box)
    with _LOCK:
        items = load(base, recorder, channel)
        if len(items) >= limit:
            raise ValueError(f'maksimum {limit} zona per kanal')
        zone = {
            'id': 'z' + uuid.uuid4().hex[:6],
            'name': _clean_name(name),
            'box': list(normalized),
        }
        items.append(zone)
        _write(path, items)
    return zone


def remove(base, recorder: str, channel: int, zone_id: str) -> bool:
    path = _path(base, recorder, channel)
    with _LOCK:
        items = load(base, recorder, channel)
        kept = [z for z in items if str(z.get('id')) != str(zone_id)]
        if len(kept) == len(items):
            return False
        _write(path, kept)
    return True
