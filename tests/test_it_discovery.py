"""Tes agen sapuan jaringan IT lintas OS, config, dan guard cabang."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from flask import Flask, session

from modules.routes_it_assets import (
    _discovery_scan_allowed, _discovery_server_branch, _discovery_server_subnets,
    register_it_asset_routes,
)
from scripts.it_discovery_agent import (
    MAX_TARGETS, load_config_file, main, normalize_mac, parse_arp_command,
    parse_proc_arp, read_arp_table, resolve_settings,
)

ROOT = Path(__file__).resolve().parent.parent

LINUX_ARP = """IP address       HW type     Flags       HW address            Mask     Device
192.168.2.10     0x1         0x2         aa:bb:cc:dd:ee:01     *        eth0
192.168.2.11     0x1         0x0         00:00:00:00:00:00     *        eth0
192.168.2.12     0x1         0x2         ff:ff:ff:ff:ff:ff     *        eth0
"""

WINDOWS_ARP = """
Interface: 192.168.10.5 --- 0x7
  Internet Address      Physical Address      Type
  192.168.10.1          aa-bb-cc-dd-ee-01     dynamic
  192.168.10.2          00-11-22-33-44-55     dynamic
  192.168.10.255        ff-ff-ff-ff-ff-ff     static
  224.0.0.22            01-00-5e-00-00-16     static
"""


def test_parse_proc_arp_linux_dan_lewati_nol_broadcast():
    assert parse_proc_arp(LINUX_ARP) == {'192.168.2.10': 'AA:BB:CC:DD:EE:01'}


def test_parse_arp_command_windows_dan_lewati_broadcast_multicast():
    assert parse_arp_command(WINDOWS_ARP) == {
        '192.168.10.1': 'AA:BB:CC:DD:EE:01',
        '192.168.10.2': '00:11:22:33:44:55',
    }


def test_parse_arp_command_unix_arp_an():
    text = '? (192.168.2.20) at aa:bb:cc:dd:ee:20 [ether] on eth0\n'
    assert parse_arp_command(text) == {'192.168.2.20': 'AA:BB:CC:DD:EE:20'}


def test_parse_arp_command_aman_untuk_tabel_kosong_dan_sampah():
    assert parse_arp_command('') == {}
    assert parse_arp_command('bukan keluaran arp\nInterface: 1.2.3.4\n') == {}


def test_normalize_mac():
    assert normalize_mac('aa-bb-cc-dd-ee-ff') == 'AA:BB:CC:DD:EE:FF'
    assert normalize_mac('aa:bb:cc:dd:ee:ff') == 'AA:BB:CC:DD:EE:FF'
    assert normalize_mac('00:00:00:00:00:00') == ''
    assert normalize_mac('ff:ff:ff:ff:ff:ff') == ''
    assert normalize_mac('01:00:5e:00:00:01') == ''
    assert normalize_mac('bukan-mac') == ''
    assert normalize_mac('') == ''


def test_read_arp_table_fallback_arp_a_di_windows(monkeypatch):
    class Res:
        returncode = 0
        stdout = WINDOWS_ARP

    def fake_open(*args, **kwargs):
        raise FileNotFoundError('tidak ada /proc/net/arp')

    monkeypatch.setattr(os, 'name', 'nt')
    with patch('builtins.open', side_effect=fake_open), \
            patch('subprocess.run', return_value=Res()) as run:
        table = read_arp_table()
    assert table == {
        '192.168.10.1': 'AA:BB:CC:DD:EE:01',
        '192.168.10.2': '00:11:22:33:44:55',
    }
    assert run.call_args.args[0] == ['arp', '-a']


def test_read_arp_table_gagal_tidak_melempar(monkeypatch, capsys):
    def fake_open(*args, **kwargs):
        raise FileNotFoundError

    with patch('builtins.open', side_effect=fake_open), \
            patch('subprocess.run', side_effect=OSError('arp tidak ada')):
        assert read_arp_table() == {}
    assert 'arp' in capsys.readouterr().err.lower()


def test_load_config_file(tmp_path):
    p = tmp_path / 'config.json'
    p.write_text(json.dumps({'branch': 'bdg', 'subnets': ['192.168.10.0/24'],
                             'token': 'x'}), encoding='utf-8')
    cfg = load_config_file(str(p))
    assert cfg['branch'] == 'bdg'


def test_load_config_file_bukan_objek(tmp_path):
    p = tmp_path / 'config.json'
    p.write_text('[]', encoding='utf-8')
    with pytest.raises(ValueError):
        load_config_file(str(p))


def _args(**overrides):
    base = dict(branch=None, subnets=None, ports=None, timeout=None,
                workers=None, url=None, token=None, mikrotik_host=None,
                mikrotik_user=None, mikrotik_pass=None, mikrotik_port=None)
    base.update(overrides)
    return argparse.Namespace(**base)


def test_resolve_settings_precedence(monkeypatch, tmp_path):
    cfg = {'branch': 'BDG', 'subnets': '192.168.10.0/24', 'ports': '80,443',
           'url': 'https://config.example', 'token': 'cfg-token', 'workers': 10}
    monkeypatch.setenv('IT_BRANCH', 'SBY')
    s = resolve_settings(_args(), cfg)
    assert s['branch'] == 'SBY'            # env menang atas config
    assert s['subnets'] == ['192.168.10.0/24']
    assert s['ports'] == [80, 443]
    assert s['url'] == 'https://config.example'
    assert s['token'] == 'cfg-token'
    assert s['workers'] == 10


def test_resolve_settings_cli_menang_atas_env(monkeypatch):
    monkeypatch.setenv('IT_DISCOVERY_TOKEN', 'env-token')
    s = resolve_settings(_args(token='cli-token', branch='mlg'), {})
    assert s['token'] == 'cli-token'
    assert s['branch'] == 'MLG'
    # Token tidak boleh ikut tercetak oleh repr yang tidak perlu.
    assert 'cli-token' not in str(s['branch'])


def test_batas_target_dan_token_kosong(capsys, monkeypatch):
    monkeypatch.delenv('IT_DISCOVERY_TOKEN', raising=False)
    rc = main(['--dry-run', '--subnets', '10.0.0.0/16', '--branch', 'BDG'])
    assert rc == 2
    err = capsys.readouterr().err.lower()
    assert '1024' in err or 'target' in err
    assert MAX_TARGETS == 1024


def test_main_config_tanpa_token_gagal_sebelum_sapuan(tmp_path, capsys):
    p = tmp_path / 'config.json'
    p.write_text(json.dumps({
        'branch': 'BDG', 'subnets': ['127.0.0.1/32'], 'url': 'http://127.0.0.1:1',
        'token': '', 'ports': [1], 'timeout': 0.05, 'workers': 1,
    }), encoding='utf-8')
    with patch('scripts.it_discovery_agent.sweep') as sweep:
        rc = main(['--config', str(p)])
    assert rc == 2
    sweep.assert_not_called()
    assert 'token' in capsys.readouterr().err.lower()


def test_main_dry_run_loopback_dari_config(tmp_path, capsys):
    p = tmp_path / 'config.json'
    p.write_text(json.dumps({
        'branch': 'bdg', 'subnets': ['127.0.0.1/32'], 'url': 'http://127.0.0.1:1',
        'token': 'rahasia', 'ports': [1], 'timeout': 0.05, 'workers': 1,
    }), encoding='utf-8')
    rc = main(['--config', str(p), '--dry-run'])
    assert rc == 0
    out = capsys.readouterr().out
    payload = json.loads(out[out.index('{'):])
    assert payload['branch_code'] == 'BDG'
    assert payload['subnets'] == ['127.0.0.1/32']
    assert 'rahasia' not in out


def test_guard_server_branch(monkeypatch):
    monkeypatch.setenv('IT_DISCOVERY_SERVER_BRANCH', 'sby')
    monkeypatch.setenv('IT_DISCOVERY_SUBNETS', '192.168.2.0/23, 10.0.0.0/24')
    assert _discovery_server_branch() == 'SBY'
    assert _discovery_server_subnets() == ['192.168.2.0/23', '10.0.0.0/24']
    assert _discovery_scan_allowed('SBY') is True
    assert _discovery_scan_allowed('BDG') is False


@pytest.fixture
def it_app(monkeypatch):
    monkeypatch.setenv('IT_DISCOVERY_SERVER_BRANCH', 'SBY')
    app = Flask(__name__)
    app.secret_key = 'test'
    register_it_asset_routes(app)

    @app.before_request
    def _fake_session():
        if not session.get('user_role'):
            session['user_role'] = 'it_bdg'
            session['user_name'] = 'tester'
            session['branch_code'] = 'BDG'
    return app


def test_route_scan_cabang_lain_ditolak(it_app, monkeypatch):
    import modules.routes_it_assets as routes
    monkeypatch.setattr(routes, '_SCAN_LOCK', __import__('threading').Lock())
    c = it_app.test_client()
    r = c.post('/api/it/discovery/scan', json={'subnets': ['10.9.9.0/24']})
    assert r.status_code == 409
    assert 'agen' in r.get_json()['msg'].lower()


def test_meta_server_scan_bdg(it_app):
    r = it_app.test_client().get('/api/it/meta')
    assert r.status_code == 200
    data = r.get_json()
    assert data['server_scan'] == {'allowed': False, 'server_branch': 'SBY'}


def test_installer_windows_python_tidak_terdeteksi():
    text = (ROOT / 'scripts/install_it_discovery_agent.ps1').read_text(encoding='utf-8')
    assert 'Python 3 tidak terdeteksi' in text
    assert 'winget install' in text
    assert 'python.org' in text
    assert 'py -3 --version' in text
    assert 'Register-ScheduledTask' in text
    assert '--config' in text
    assert 'icacls' in text


def test_installer_linux_syntax_dan_instruksi():
    p = ROOT / 'scripts/install_it_discovery_agent.sh'
    text = p.read_text(encoding='utf-8')
    assert 'apt install' in text or 'apt-get install' in text
    assert 'systemctl' in text and '--config' in text
    assert 'chmod 600' in text
    assert 'Python 3 tidak terdeteksi' in text
    subprocess.run(['bash', '-n', str(p)], check=True)


def test_docs_lintas_os_dan_troubleshooting():
    text = (ROOT / 'docs/internal/IT_DISCOVERY_AGENT.md').read_text(encoding='utf-8')
    for needle in ['Linux', 'Windows', 'Python 3 tidak terdeteksi',
                   'Riwayat Sapuan', '--dry-run', 'install_it_discovery_agent']:
        assert needle in text


def test_route_scan_cabang_lokal_pakai_subnet_env_dan_abaikan_body(monkeypatch):
    import modules.routes_it_assets as routes

    monkeypatch.setenv('IT_DISCOVERY_SERVER_BRANCH', 'SBY')
    monkeypatch.setenv('IT_DISCOVERY_SUBNETS', '127.0.0.0/32')
    app = Flask(__name__)
    app.secret_key = 'test'
    register_it_asset_routes(app)

    @app.before_request
    def _fake_session():
        if not session.get('user_role'):
            session['user_role'] = 'it_sby'
            session['user_name'] = 'tester-sby'
            session['branch_code'] = 'SBY'

    executed = []

    class FakeCursor:
        lastrowid = 42

        def execute(self, sql, params=None):
            executed.append((sql, params))

        def close(self):
            pass

    class FakeConn:
        def cursor(self):
            return FakeCursor()

        def commit(self):
            pass

        def close(self):
            pass

    captured = {}

    class FakeThread:
        def __init__(self, target=None, args=(), daemon=None, **kwargs):
            captured['target'] = target
            captured['args'] = args

        def start(self):
            captured['started'] = True

    monkeypatch.setattr(routes, '_SCAN_LOCK', __import__('threading').Lock())
    monkeypatch.setattr(routes, 'get_db_connection', lambda *a, **k: FakeConn())
    monkeypatch.setattr(routes.threading, 'Thread', FakeThread)
    monkeypatch.setattr(routes, 'log_activity_async', lambda *a, **k: None)

    r = app.test_client().post('/api/it/discovery/scan',
                               json={'subnets': ['10.9.9.0/24']})
    assert r.status_code == 202
    assert r.get_json()['run_id'] == 42
    assert captured['started'] is True
    assert captured['args'][0] == 'SBY'
    assert captured['args'][1] == ['127.0.0.0/32']
    inserted = executed[0][1]
    assert inserted[0] == 'SBY'
    assert inserted[1] == '127.0.0.0/32'
