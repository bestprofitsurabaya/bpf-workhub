import json
from datetime import datetime, timedelta

import pytest
from flask import Flask

from modules.cctv import config, jobs, register_cctv_routes


def _client(monkeypatch, enabled=True, tmp_path=None):
    if tmp_path is not None:
        monkeypatch.setenv('CCTV_DATA_DIR', str(tmp_path))
    cfg = config.load_config({
        'CCTV_ENABLED': '1' if enabled else '0',
        'CCTV_DVR1_HOST': 'h', 'CCTV_DVR1_USER': 'u', 'CCTV_DVR1_PASS': 'p',
        'CCTV_MIN_FREE_GB': '0',
    })
    monkeypatch.setattr(config, 'load_config', lambda env=None: cfg)
    app = Flask(__name__)
    app.secret_key = 'x'
    register_cctv_routes(app)
    return app.test_client()


def _login(c, role='it_sby', name=None):
    with c.session_transaction() as s:
        s['user_role'] = role
        s['user_name'] = name or role
        s['csrf_token'] = 't'


def test_status_disabled(monkeypatch, tmp_path):
    c = _client(monkeypatch, enabled=False, tmp_path=tmp_path)
    _login(c)
    assert c.get('/api/cctv/status').status_code == 503


def test_role_matrix(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path=tmp_path)
    _login(c, 'it_hu')
    assert c.get('/api/cctv/status').status_code == 403
    _login(c, 'admin', 'admin_bdg')
    assert c.get('/api/cctv/status').status_code == 403
    _login(c, 'it_sby')
    assert c.get('/api/cctv/status').status_code == 200


def test_requires_login(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path=tmp_path)
    assert c.get('/api/cctv/status').status_code == 401


def test_zones_roundtrip(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path=tmp_path)
    _login(c)
    created = c.post('/api/cctv/zones', json={
        'recorder': 'dvr1', 'channel': 20, 'name': 'Pintu',
        'box': {'x': 0.1, 'y': 0.2, 'w': 0.3, 'h': 0.4},
    })
    assert created.status_code == 200, created.get_data(as_text=True)
    zone = created.get_json()['zone']
    listed = c.get('/api/cctv/zones?recorder=dvr1&channel=20').get_json()
    assert listed['zones'][0]['id'] == zone['id']
    assert c.delete('/api/cctv/zones', json={
        'recorder': 'dvr1', 'channel': 20, 'id': zone['id'],
    }).status_code == 200
    assert c.get('/api/cctv/zones?recorder=dvr1&channel=20').get_json()['zones'] == []


def test_create_and_list_job(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, '_default_runner', lambda job: None)
    c = _client(monkeypatch, tmp_path=tmp_path)
    _login(c)
    now = datetime.now()
    body = {
        'recorder': 'dvr1', 'channel': 20, 'channel_title': 'IT',
        'begin': (now - timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S'),
        'end': (now - timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S'),
        'mode': 'export', 'zones': [], 'filters': {'person': True},
    }
    created = c.post('/api/cctv/jobs', json=body)
    assert created.status_code == 200, created.get_data(as_text=True)
    job_id = created.get_json()['job']['id']
    listed = c.get('/api/cctv/jobs').get_json()
    assert [j['id'] for j in listed['jobs']] == [job_id]
    assert c.get(f'/api/cctv/jobs/{job_id}').status_code == 200


def test_download_path_guard(tmp_path):
    from modules.cctv.routes import resolve_job_file
    base = tmp_path / 'cctv'
    job_dir = base / 'jobs' / 'j1'
    job_dir.mkdir(parents=True)
    (job_dir / 'output.mp4').write_bytes(b'x')
    outside = tmp_path / 'secret.txt'
    outside.write_text('no')
    allowed = {'output.mp4'}
    assert resolve_job_file(str(base), 'j1', 'output.mp4', allowed)
    assert resolve_job_file(str(base), 'j1', '../secret.txt', allowed) is None
    assert resolve_job_file(str(base), 'j1', '..%2Fsecret.txt', allowed) is None
    assert resolve_job_file(str(base), 'j1', 'secret.txt', allowed) is None


def test_thumbnail_route_only_serves_own_job(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, '_default_runner', lambda job: None)
    c = _client(monkeypatch, tmp_path=tmp_path)
    _login(c)
    now = datetime.now()
    body = {
        'recorder': 'dvr1', 'channel': 20, 'channel_title': 'IT',
        'begin': (now - timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S'),
        'end': (now - timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S'),
        'mode': 'analyze', 'zones': [], 'filters': {'region_change': True},
    }
    created = c.post('/api/cctv/jobs', json=body)
    assert created.status_code == 200, created.get_data(as_text=True)
    job_id = created.get_json()['job']['id']
    job_dir = tmp_path / 'jobs' / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    (job_dir / 'thumb_0.jpg').write_bytes(b'\xff\xd8\xff\xd9')

    served = c.get(f'/api/cctv/jobs/{job_id}/thumb/0.jpg')
    assert served.status_code == 200
    assert served.mimetype == 'image/jpeg'
    assert c.get(f'/api/cctv/jobs/{job_id}/thumb/9.jpg').status_code == 404

    _login(c, 'it_sby', 'orang_lain')
    assert c.get(f'/api/cctv/jobs/{job_id}/thumb/0.jpg').status_code in (403, 404)


def test_delete_running_job_returns_409(monkeypatch, tmp_path):
    c = _client(monkeypatch, tmp_path=tmp_path)
    _login(c)
    monkeypatch.setattr(jobs, 'get_job', lambda job_id: {
        'id': job_id, 'user': 'it_sby', 'status': 'jalan'})
    assert c.delete('/api/cctv/jobs/j1').status_code == 409


def test_audit_cleanup_removes_old_keeps_new(tmp_path):
    from datetime import timezone
    from modules.cctv import audit
    now = datetime.now(timezone.utc)
    old = now - timedelta(days=100)
    new = now - timedelta(days=1)
    path = tmp_path / 'audit.jsonl'
    path.write_text('\n'.join([
        json.dumps({'ts': old.isoformat(), 'action': 'lama'}),
        json.dumps({'ts': new.isoformat(), 'action': 'baru'}),
    ]) + '\n')
    audit.cleanup(str(tmp_path), days=90)
    text = path.read_text()
    assert 'baru' in text and 'lama' not in text


def test_audit_never_writes_password(tmp_path):
    from modules.cctv import audit
    audit.record(str(tmp_path), 'cctv.search', user='it_sby', role='it_sby',
                 ip='127.0.0.1', recorder='dvr2', channel=20,
                 begin='2026-11-27 19:00:00', end='2026-11-27 19:05:00')
    text = (tmp_path / 'audit.jsonl').read_text()
    assert 'it_sby' in text
    assert 'password' not in text.lower()
