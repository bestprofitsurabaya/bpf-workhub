"""Jalankan kerja CPU-bound tanpa memblokir hub gevent.

Produksi memakai gunicorn gevent dengan satu worker. Di bawah
``gevent.monkey.patch_all()``, ``threading.Thread`` menjadi greenlet; inferensi
ONNX dan numpy tidak menyerahkan kendali ke hub, sehingga request HTTP lain
(dan /api/health) bisa tertahan selama satu inferensi. Bila gevent aktif,
jalankan fungsi di thread pool sungguhan agar hub tetap melayani greenlet.
"""


def run_blocking(fn, *args, **kwargs):
    try:
        from gevent import get_hub, monkey
    except Exception:
        return fn(*args, **kwargs)
    try:
        patched = monkey.is_module_patched('threading')
    except Exception:
        patched = False
    if not patched:
        return fn(*args, **kwargs)
    return get_hub().threadpool.apply(fn, args, kwargs)
