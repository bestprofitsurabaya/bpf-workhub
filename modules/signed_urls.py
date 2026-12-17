"""Tautan bertanda tangan berumur pendek untuk berkas /uploads sensitif.

Dipakai untuk kategori `overtime/` dan `agenda/` (v2.151.0, BW-05/D5):
sesi + role tetap gerbang pertama, lalu URL wajib membawa `?t=<exp>&s=<sig>`
hasil HMAC-SHA256(secret, path|exp). Tautan kedaluwarsa 10 menit default.
"""
import hashlib
import hmac
import time

from flask import current_app

PROTECTED_TOPS = frozenset(('overtime', 'agenda'))
DEFAULT_TTL = 600


def _normalize(path):
    p = str(path or '').replace('\\', '/').strip().lstrip('/')
    if p.startswith('uploads/'):
        p = p[len('uploads/'):]
    return p


def _signature(path, expires):
    secret = str(current_app.secret_key or '').encode('utf-8')
    message = f'{_normalize(path)}|{int(expires)}'.encode('utf-8')
    return hmac.new(secret, message, hashlib.sha256).hexdigest()[:32]


def sign_path(path, ttl=DEFAULT_TTL):
    """Return token `'<exp>.<sig>'` untuk path (bisa path uploads/... juga)."""
    expires = int(time.time()) + int(ttl)
    return f'{expires}.{_signature(path, expires)}'


def verify_path(path, token):
    """True bila token valid dan belum kedaluwarsa untuk path ini."""
    try:
        exp_text, signature = str(token or '').split('.', 1)
        expires = int(exp_text)
    except (ValueError, TypeError):
        return False
    if expires < int(time.time()):
        return False
    expected = _signature(path, expires)
    return hmac.compare_digest(str(signature), expected)


def sign_upload_url(path, ttl=DEFAULT_TTL):
    """Return URL `/uploads/<path>?t=<exp>&s=<sig>` untuk path lokal."""
    p = _normalize(path)
    expires = int(time.time()) + int(ttl)
    sig = _signature(p, expires)
    return f'/uploads/{p}?t={expires}&s={sig}'
