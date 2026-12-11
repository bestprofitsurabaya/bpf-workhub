import json
from datetime import datetime, timedelta, timezone

import pytest

from modules.cctv import jobs


@pytest.fixture(autouse=True)
def _tanpa_guard_disk(monkeypatch):
    """Disk runner uji kecil; guard disk diuji terpisah."""
    monkeypatch.setenv('CCTV_MIN_FREE_GB', '0')


def _mk(base, user='it_sby', runner=None):
    return jobs.create_job(
        str(base), user=user, role='it_sby', recorder='dvr2',
        channel=20, channel_title='IT',
        begin=datetime(2026, 11, 27, 19, 0), end=datetime(2026, 11, 27, 19, 5),
        mode='export', zones=[], filters={'person': True},
        runner=runner or (lambda job: None))


def test_create_persists_meta(tmp_path):
    job = _mk(tmp_path)
    path = tmp_path / 'jobs' / job['id'] / 'meta.json'
    assert path.is_file()
    data = json.loads(path.read_text())
    assert data['user'] == 'it_sby' and 'password' not in json.dumps(data)


def test_visibility(tmp_path):
    a = _mk(tmp_path, user='it_sby')
    b = _mk(tmp_path, user='admin')
    assert [j['id'] for j in jobs.list_jobs('it_sby')] == [a['id']]
    assert len(jobs.list_jobs('admin', include_all=True)) == 2


def test_cancel_running_job(tmp_path):
    import threading
    started = threading.Event()
    release = threading.Event()

    def runner(job):
        started.set()
        release.wait(2)

    job = _mk(tmp_path, runner=runner)
    assert started.wait(2)
    assert jobs.cancel_job(job['id'], 'it_sby') is True
    release.set()


def test_cannot_delete_running_job(tmp_path):
    import threading
    started = threading.Event()
    release = threading.Event()

    def runner(job):
        started.set()
        release.wait(3)

    job = _mk(tmp_path, runner=runner)
    assert started.wait(2)
    assert jobs.delete_job(job['id'], 'it_sby') is False
    assert (tmp_path / 'jobs' / job['id']).is_dir()
    release.set()


def test_rehydrate_after_restart(tmp_path):
    job = _mk(tmp_path)
    jobs._jobs.clear()
    jobs.rehydrate(str(tmp_path))
    assert jobs.get_job(job['id'])['user'] == 'it_sby'


def test_retention(tmp_path):
    job = _mk(tmp_path)
    d = tmp_path / 'jobs' / job['id']
    old = datetime.now(timezone.utc) - timedelta(days=8)
    meta = json.loads((d / 'meta.json').read_text())
    meta['created_at'] = old.isoformat()
    (d / 'meta.json').write_text(json.dumps(meta))
    jobs.cleanup(str(tmp_path))
    assert not d.exists()


def test_quota(tmp_path):
    _mk(tmp_path)
    assert jobs.quota_ok(str(tmp_path), jobs.dir_size(str(tmp_path)) + 1)
    assert not jobs.quota_ok(str(tmp_path), 1)


def test_disk_free_guard(monkeypatch, tmp_path):
    usage = type('Usage', (), {'free': 100})()
    monkeypatch.setattr(jobs.shutil, 'disk_usage', lambda path: usage)
    assert jobs.disk_free_ok(str(tmp_path), 50) is True
    assert jobs.disk_free_ok(str(tmp_path), 200) is False


def test_create_job_rejects_low_disk(monkeypatch, tmp_path):
    monkeypatch.setenv('CCTV_MIN_FREE_GB', '8')
    usage = type('Usage', (), {'free': 1})()
    monkeypatch.setattr(jobs.shutil, 'disk_usage', lambda path: usage)
    with pytest.raises(jobs.JobRejected):
        _mk(tmp_path)
