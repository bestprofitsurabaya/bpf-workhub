"""Modul CCTV Surabaya.

Blueprint dan konfigurasi dasar. Route ditambahkan pada task berikutnya
(lihat ``modules/cctv/routes.py``).
"""

import os

from flask import Blueprint

cctv_bp = Blueprint('cctv', __name__)

CCTV_ROLES = ('it_sby',)


def register_cctv_routes(app) -> None:
    """Pasang blueprint + siapkan folder kerja dan registry CCTV."""
    from . import config, jobs
    from . import routes  # noqa: F401 - mendaftarkan route ke blueprint

    base = config.base_dir(app)
    for sub in ('jobs', 'cache', 'zones'):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    app.config['CCTV_DIR'] = base
    jobs.rehydrate(base)
    jobs.cleanup(base)
    jobs.start_maintenance(base)
    app.register_blueprint(cctv_bp)
    print('[cctv] blueprint terpasang — dir:', base)
