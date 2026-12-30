#!/usr/bin/env python3
"""Server E2E lokal BPF WorkHub.

Menjalankan aplikasi Flask di bawah prefix URL `/workhub` (meniru nginx
produksi yang me-rewrite `/workhub/...` → `/...`). Hanya untuk CI/E2E;
tidak pernah dipakai produksi.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PREFIX = (os.environ.get('E2E_URL_PREFIX') or '/workhub').rstrip('/')
PORT = int(os.environ.get('E2E_PORT') or '5055')


class PrefixMiddleware:
    def __init__(self, wsgi_app, prefix):
        self.wsgi_app = wsgi_app
        self.prefix = prefix

    def __call__(self, environ, start_response):
        path = environ.get('PATH_INFO', '')
        if path == self.prefix or path.startswith(self.prefix + '/'):
            environ['SCRIPT_NAME'] = self.prefix + environ.get('SCRIPT_NAME', '')
            environ['PATH_INFO'] = path[len(self.prefix):] or '/'

        def rewrite_location(status, headers, exc_info=None):
            fixed = []
            for key, value in headers:
                if key.lower() == 'location' and value.startswith('/') and not value.startswith(self.prefix + '/'):
                    value = self.prefix + value
                fixed.append((key, value))
            return start_response(status, fixed, exc_info)

        return self.wsgi_app(environ, rewrite_location)


import app as appmod  # noqa: E402

appmod.app.wsgi_app = PrefixMiddleware(appmod.app.wsgi_app, PREFIX)

if __name__ == '__main__':
    appmod.socketio.run(
        appmod.app,
        host='127.0.0.1',
        port=PORT,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
