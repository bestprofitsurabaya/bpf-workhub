import os
from flask import Flask, session

from modules.cctv import config

FULL = {
    'CCTV_ENABLED': '1',
    'CCTV_DVR1_HOST': '10.0.0.1', 'CCTV_DVR1_USER': 'u1',
    'CCTV_DVR1_PASS': 'p1', 'CCTV_DVR1_LABEL': 'DVR1',
    'CCTV_DVR2_HOST': '10.0.0.2', 'CCTV_DVR2_USER': 'u2',
    'CCTV_DVR2_PASS': 'p2', 'CCTV_DVR2_LABEL': 'DVR2',
}


def test_full_config_two_recorders():
    cfg = config.load_config(FULL)
    assert cfg.enabled is True
    assert [r.key for r in cfg.recorders] == ['dvr1', 'dvr2']
    assert cfg.max_window_min == 60


def test_incomplete_recorder_is_skipped():
    env = dict(FULL, CCTV_DVR1_PASS='')
    cfg = config.load_config(env)
    assert [r.key for r in cfg.recorders] == ['dvr2']
    assert cfg.enabled is True


def test_no_credentials_disables():
    cfg = config.load_config({'CCTV_ENABLED': '1'})
    assert cfg.enabled is False
    assert cfg.reason and 'kredensial' in cfg.reason.lower()


def test_password_not_in_repr():
    cfg = config.load_config(FULL)
    assert 'p1' not in repr(cfg)
    assert 'p1' not in repr(cfg.recorders[0])


def test_min_free_disk_default_and_override():
    assert config.load_config(FULL).min_free_bytes == 8 * 1024 ** 3
    env = dict(FULL, CCTV_MIN_FREE_GB='12')
    assert config.load_config(env).min_free_bytes == 12 * 1024 ** 3


def test_access_matrix():
    app = Flask(__name__)
    app.secret_key = 'x'
    with app.test_request_context('/'):
        session['user_role'] = 'it_sby'
        assert config.cctv_allowed() is True
        session['user_role'] = 'admin'
        session['user_name'] = 'admin'
        assert config.cctv_allowed() is True
        session['user_name'] = 'admin_bdg'
        assert config.cctv_allowed() is False
        session['user_role'] = 'it_hu'
        assert config.cctv_allowed() is False
        session.clear()
        assert config.cctv_allowed() is False
