import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = ROOT / 'docker-compose.staging.yml'


def _cfg():
    return yaml.safe_load(COMPOSE.read_text())


def test_ports_hanya_localhost():
    c = _cfg()
    assert c['services']['web']['ports'] == ['127.0.0.1:5002:5000']
    assert c['services']['db']['ports'] == ['127.0.0.1:3308:3306']


def test_tidak_ada_bind_publik():
    teks = COMPOSE.read_text()
    # `--bind=0.0.0.0:5000` di dalam container sah — yang dilarang adalah
    # publikasi port host selain 127.0.0.1 (lihat tes di bawah).
    assert 'network_mode: host' not in teks


def test_semua_port_yang_dipublikasikan_localhost():
    for nama, svc in _cfg()['services'].items():
        for port in svc.get('ports', []):
            assert str(port).startswith('127.0.0.1:'), (nama, port)


def test_redis_tanpa_port_host():
    assert 'ports' not in _cfg()['services']['redis']


def test_guard_dan_cookie_staging():
    env = _cfg()['services']['web']['environment']
    assert 'DEPLOY_GUARD=off' in env
    assert 'SESSION_COOKIE_SECURE=false' in env
    assert 'DB_HOST=db' in env


def test_uploads_produksi_read_only():
    vols = _cfg()['services']['web']['volumes']
    assert '/srv/bpf-workhub/uploads:/app/uploads:ro' in vols


def test_semua_bind_data_produksi_read_only():
    for vol in _cfg()['services']['web']['volumes']:
        # Data produksi = /srv/bpf-workhub/<...>; staging = /srv/bpf-workhub-staging/...
        if vol.startswith('/srv/bpf-workhub/'):
            assert vol.endswith(':ro'), vol


def test_tanpa_cron_di_staging():
    command = _cfg()['services']['web']['command']
    teks = ' '.join(command)
    assert 'gunicorn' in teks
    assert 'cron' not in teks


def test_nama_volume_dan_container_staging():
    c = _cfg()
    assert c['volumes']['db_data']['name'] == 'bpf-workhub-staging_db_data'
    assert c['volumes']['redis_data']['name'] == 'bpf-workhub-staging_redis_data'
    assert c['services']['web']['container_name'] == 'bpf-workhub-staging-web'
    assert c['services']['db']['container_name'] == 'bpf-workhub-staging-db'


def test_tanpa_network_nextcloud():
    assert 'nextcloud_net' not in COMPOSE.read_text()


def test_env_staging_tidak_masuk_image():
    # Image kandidat dipromosikan apa adanya ke produksi → .env.staging tidak
    # boleh ikut ke build context (berisi kredensial + MFA_ENC_KEY produksi).
    dockerignore = (ROOT / '.dockerignore').read_text()
    assert '.env.staging' in dockerignore or '.env.*' in dockerignore
