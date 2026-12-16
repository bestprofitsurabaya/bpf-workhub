import http.server
import os
import pathlib
import subprocess
import threading

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/staging_smoke.sh'


class H(http.server.BaseHTTPRequestHandler):
    body = b'{"status":"ok","checks":{"database":"ok","deploy":{"stale":false,"running_version":"v9.9.9"}}}'

    def do_GET(self):
        if self.path.startswith('/api/health'):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.body)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'<html></html>')

    def log_message(self, *a):
        pass


def _serve(handler):
    srv = http.server.HTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test_smoke_lulus_untuk_health_sehat():
    srv = _serve(H)
    env = dict(os.environ, BASE_URL=f'http://127.0.0.1:{srv.server_port}')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    srv.shutdown()
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'v9.9.9' in r.stdout


def test_smoke_gagal_saat_db_degraded():
    class Bad(H):
        body = b'{"status":"degraded","checks":{"database":"down","deploy":{"stale":true}}}'

    srv = _serve(Bad)
    env = dict(os.environ, BASE_URL=f'http://127.0.0.1:{srv.server_port}')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    srv.shutdown()
    assert r.returncode != 0
