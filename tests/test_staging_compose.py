import pathlib

import yaml

COMPOSE = pathlib.Path(__file__).resolve().parents[1] / 'docker-compose.staging.yml'


def _cfg():
    return yaml.safe_load(COMPOSE.read_text())


def test_ports_hanya_localhost():
    c = _cfg()
    assert c['services']['web']['ports'] == ['127.0.0.1:5002:5000']
    assert c['services']['db']['ports'] == ['127.0.0.1:3308:3306']


def test_tidak_ada_bind_publik():
    teks = COMPOSE.read_text()
    assert '0.0.0.0' not in teks


def test_guard_dan_cookie_staging():
    env = _cfg()['services']['web']['environment']
    assert 'DEPLOY_GUARD=off' in env
    assert 'SESSION_COOKIE_SECURE=false' in env
    assert 'DB_HOST=db' in env


def test_uploads_produksi_read_only():
    vols = _cfg()['services']['web']['volumes']
    assert '/srv/bpf-workhub/uploads:/app/uploads:ro' in vols


def test_nama_volume_dan_container_staging():
    c = _cfg()
    assert c['volumes']['db_data']['name'] == 'bpf-workhub-staging_db_data'
    assert c['volumes']['redis_data']['name'] == 'bpf-workhub-staging_redis_data'
    assert c['services']['web']['container_name'] == 'bpf-workhub-staging-web'
    assert c['services']['db']['container_name'] == 'bpf-workhub-staging-db'


def test_tanpa_network_nextcloud():
    assert 'nextcloud_net' not in COMPOSE.read_text()
