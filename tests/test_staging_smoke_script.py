import http.server
import os
import pathlib
import subprocess
import threading

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/staging_smoke.sh'

SEHAT = b'{"status":"ok","checks":{"database":"ok","deploy":{"stale":false,"running_version":"v9.9.9"}}}'


class _Handler(http.server.BaseHTTPRequestHandler):
    body = SEHAT
    html_status = 200

    identity = b'{"system_version":"v9.9.9"}'

    def do_GET(self):
        if self.path.startswith('/api/health'):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.body)
        elif self.path.startswith('/api/system-config/identity'):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.identity)
        else:
            self.send_response(self.html_status)
            self.end_headers()
            self.wfile.write(b'<html></html>')

    def log_message(self, *a):
        pass


def _handler(body=SEHAT, html_status=200):
    return type('H', (_Handler,), {'body': body, 'html_status': html_status})


class _server:
    def __init__(self, body=SEHAT, html_status=200):
        self.srv = http.server.HTTPServer(('127.0.0.1', 0), _handler(body, html_status))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.srv.server_port}'

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.srv.shutdown()


def _run(url, **env_extra):
    env = dict(os.environ, BASE_URL=url, **env_extra)
    return subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)


def test_smoke_lulus_untuk_health_sehat():
    with _server() as s:
        r = _run(s.url)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'v9.9.9' in r.stdout
    assert 'SMOKE OK' in r.stdout


def test_smoke_lulus_bila_versi_sesuai_ekspektasi():
    with _server() as s:
        r = _run(s.url, EXPECTED_VERSION='v9.9.9')
    assert r.returncode == 0, r.stdout + r.stderr


def test_smoke_gagal_bila_versi_beda_dengan_ekspektasi():
    with _server() as s:
        r = _run(s.url, EXPECTED_VERSION='v1.2.3')
    assert r.returncode != 0
    assert 'EXPECTED_VERSION' in (r.stdout + r.stderr)


def test_smoke_gagal_saat_status_degraded():
    with _server(b'{"status":"degraded","checks":{"database":"ok","deploy":{"stale":false,"running_version":"v9.9.9"}}}') as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'status=degraded' in (r.stdout + r.stderr)


def test_smoke_gagal_saat_db_error_tanpa_degraded():
    # DB gagal tapi status masih "ok": cek database tidak boleh ikut lolos.
    with _server(b'{"status":"ok","checks":{"database":"error","deploy":{"stale":false,"running_version":"v9.9.9"}}}') as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'database=error' in (r.stdout + r.stderr)


def test_smoke_gagal_saat_deploy_stale():
    with _server(b'{"status":"ok","checks":{"database":"ok","deploy":{"stale":true,"running_version":"v9.9.9"}}}') as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'deploy.stale=true' in (r.stdout + r.stderr)


def test_smoke_gagal_bila_running_version_tidak_ada():
    with _server(b'{"status":"ok","checks":{"database":"ok","deploy":{"stale":false}}}') as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'running_version' in (r.stdout + r.stderr)


def test_smoke_gagal_bila_health_bukan_json():
    with _server(b'<html>bukan json</html>') as s:
        r = _run(s.url)
    assert r.returncode != 0


def test_smoke_lulus_payload_ringkas_publik_dan_identity():
    ringkas = b'{"status":"ok"}'
    with _server(ringkas) as s:
        r = _run(s.url, EXPECTED_VERSION='v9.9.9')
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'v9.9.9' in r.stdout
    assert 'SMOKE OK' in r.stdout


def test_smoke_gagal_payload_ringkas_versi_beda():
    ringkas = b'{"status":"ok"}'
    with _server(ringkas) as s:
        r = _run(s.url, EXPECTED_VERSION='v1.2.3')
    assert r.returncode != 0
    assert 'EXPECTED_VERSION' in (r.stdout + r.stderr)


def test_smoke_gagal_payload_ringkas_degraded():
    ringkas = b'{"status":"degraded"}'
    with _server(ringkas) as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'status=degraded' in (r.stdout + r.stderr)


def test_smoke_gagal_bila_halaman_spa_bukan_200():
    with _server(html_status=500) as s:
        r = _run(s.url)
    assert r.returncode != 0
    assert 'HTTP 500' in (r.stdout + r.stderr)
