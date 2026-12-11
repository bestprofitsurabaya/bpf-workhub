"""Konfigurasi dan gerbang akses CCTV Surabaya.

Rahasia hanya dibaca dari environment. ``repr`` sengaja tidak memuat user
atau kata sandi agar tidak bocor ke log.
"""

import os
from dataclasses import dataclass, field

from flask import jsonify, session


@dataclass(frozen=True)
class Recorder:
    key: str          # "dvr1" | "dvr2"
    label: str        # "DVR1"
    host: str
    port: int
    user: str = field(repr=False)
    password: str = field(repr=False)


@dataclass(frozen=True)
class Config:
    enabled: bool
    recorders: tuple[Recorder, ...] = ()
    max_window_min: int = 60
    retention_days: int = 7
    quota_bytes: int = 50 * 1024 ** 3
    min_free_bytes: int = 8 * 1024 ** 3
    fetch_idle_seconds: float = 15.0
    fetch_max_seconds: float = 900.0
    max_zones: int = 3
    motion_fps: float = 4.0
    detect_fps: float = 2.0
    detect_size: int = 256
    max_inferences: int = 20000
    detector: str = 'tiny_yolov3'
    reason: str | None = None


def _text(env, key: str, default: str = '') -> str:
    value = env.get(key, default)
    return '' if value is None else str(value).strip()


def _number(env, key: str, default, cast=int):
    raw = _text(env, key)
    if not raw:
        return default
    try:
        return cast(raw)
    except (TypeError, ValueError):
        return default


def _recorder(env, index: int) -> Recorder | None:
    prefix = f'CCTV_DVR{index}_'
    host = _text(env, prefix + 'HOST')
    user = _text(env, prefix + 'USER')
    password = _text(env, prefix + 'PASS')
    if not (host and user and password):
        return None
    label = _text(env, prefix + 'LABEL', f'DVR{index}') or f'DVR{index}'
    port = _number(env, prefix + 'PORT', 34567)
    return Recorder(f'dvr{index}', label, host, port, user, password)


def load_config(env=None) -> Config:
    env = os.environ if env is None else env
    recorders = tuple(
        rec for rec in (_recorder(env, 1), _recorder(env, 2)) if rec
    )
    enabled = _text(env, 'CCTV_ENABLED') == '1' and bool(recorders)
    reason = None
    if not enabled:
        reason = (
            'Kredensial DVR belum lengkap.'
            if not recorders else
            'Fitur CCTV dinonaktifkan (CCTV_ENABLED != 1).'
        )
    quota_gb = _number(env, 'CCTV_QUOTA_GB', 50, float)
    free_gb = _number(env, 'CCTV_MIN_FREE_GB', 8, float)
    return Config(
        enabled=enabled,
        recorders=recorders,
        max_window_min=_number(env, 'CCTV_MAX_WINDOW_MIN', 60),
        retention_days=_number(env, 'CCTV_RETENTION_DAYS', 7),
        quota_bytes=int(quota_gb * 1024 ** 3),
        min_free_bytes=int(free_gb * 1024 ** 3),
        fetch_idle_seconds=_number(env, 'CCTV_FETCH_IDLE_SECONDS', 15.0, float),
        fetch_max_seconds=_number(env, 'CCTV_FETCH_MAX_SECONDS', 900.0, float),
        max_zones=_number(env, 'CCTV_MAX_ZONES', 3),
        motion_fps=_number(env, 'CCTV_MOTION_FPS', 4.0, float),
        detect_fps=_number(env, 'CCTV_DETECT_FPS', 2.0, float),
        detect_size=_number(env, 'CCTV_DETECT_SIZE', 256),
        max_inferences=_number(env, 'CCTV_MAX_INFERENCES', 20000),
        detector=_text(env, 'CCTV_DETECTOR', 'tiny_yolov3') or 'tiny_yolov3',
        reason=reason,
    )


def cctv_allowed() -> bool:
    role = session.get('user_role')
    if role == 'it_sby':
        return True
    if role != 'admin':
        return False
    from modules.admin_scope import is_ho_admin
    return bool(is_ho_admin())


def cctv_required(view):
    """Decorator: 401 JSON bila belum login, 403 bila role tidak berhak."""
    from functools import wraps

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user_role'):
            return jsonify({'status': 'error', 'msg': 'Belum login.'}), 401
        if not cctv_allowed():
            return jsonify({
                'status': 'error',
                'msg': 'Fitur CCTV hanya untuk IT Surabaya dan Admin HO.',
            }), 403
        return view(*args, **kwargs)

    return wrapped


def base_dir(app) -> str:
    env_dir = os.environ.get('CCTV_DATA_DIR')
    if env_dir:
        return os.path.abspath(env_dir)
    return os.path.abspath(os.path.join(app.root_path, 'data', 'cctv'))
