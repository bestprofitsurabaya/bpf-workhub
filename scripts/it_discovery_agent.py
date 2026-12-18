#!/usr/bin/env python3
"""Agen penemuan perangkat Inventaris IT — host Linux atau Windows cabang.

Dijalankan di LAN cabang (bukan di dalam container aplikasi): tabel ARP LAN
hanya terlihat dari network namespace host. Skrip ini hanya memakai stdlib,
tanpa root/admin untuk sapuan TCP:

  - sapuan TCP  : `socket.connect_ex()` biasa
  - MAC lokal   : `/proc/net/arp` (Linux) atau `arp -a` (Windows/POSIX)
  - MikroTik    : `librouteros` (opsional; API 8728 harus diaktifkan IT)

Hasil dikirim ke BPF WorkHub lewat `POST /api/it/discovery/agent` dengan
header `X-IT-TOKEN` (= env `IT_DISCOVERY_TOKEN` di `.env` aplikasi).

Konfigurasi per cabang dapat disimpan di berkas JSON (`--config` atau env
`IT_DISCOVERY_CONFIG`) dengan kunci: branch, subnets, url, token, ports,
timeout, workers, mikrotik_host, mikrotik_user, mikrotik_password,
mikrotik_port. Prioritas: argumen CLI > environment > berkas config > default.

Contoh pemakaian (Linux/Windows):

    # 1) uji tanpa mengirim (lihat hasil di layar)
    python3 scripts/it_discovery_agent.py --dry-run --subnets 192.168.2.0/24

    # 2) dengan config cabang (dibuat oleh installer Linux/Windows)
    python3 scripts/it_discovery_agent.py --config discovery-config.json

    # 3) langsung lewat argumen / environment
    IT_DISCOVERY_TOKEN=xxxx python3 scripts/it_discovery_agent.py \
        --branch BDG --subnets 192.168.10.0/24 \
        --url https://bpf.example.id --token "$IT_DISCOVERY_TOKEN"

Satu kali sapuan dibatasi MAX_TARGETS (1024 IP). Aman dijalankan berulang:
server melakukan dedupe per (cabang, MAC) dan tidak pernah membuat aset
otomatis — perangkat hanya menjadi *kandidat* yang harus disetujui IT.
"""
import argparse
import concurrent.futures as futures
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

DEFAULT_PORTS = [135, 445, 139, 3389, 5985, 9100, 631, 515, 80, 443, 22, 53, 554, 8000]
DEFAULT_SUBNETS = '192.168.2.0/24'
MAX_TARGETS = 1024


# --------------------------------------------------------------------------- ARP


def normalize_mac(raw):
    """Normalisasi MAC ke `AA:BB:CC:DD:EE:FF`; tolak nol/broadcast/multicast."""
    if not raw:
        return ''
    text = str(raw).strip().upper().replace('-', ':')
    if not re.fullmatch(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}', text):
        compact = re.sub(r'[^0-9A-F]', '', text)
        if len(compact) != 12:
            return ''
        text = ':'.join(compact[i:i + 2] for i in range(0, 12, 2))
    if text == '00:00:00:00:00:00':
        return ''
    # Oktet pertama ganjil = multicast/broadcast (termasuk FF:FF:...).
    if int(text[:2], 16) & 1:
        return ''
    return text


def _valid_ipv4(value):
    try:
        return str(ipaddress.IPv4Address(value))
    except (ipaddress.AddressValueError, ValueError):
        return ''


def parse_proc_arp(text):
    """Parse isi `/proc/net/arp` → {ip: mac}."""
    table = {}
    for line in str(text or '').splitlines()[1:]:
        parts = line.split()
        if len(parts) < 4:
            continue
        ip = _valid_ipv4(parts[0])
        mac = normalize_mac(parts[3])
        if ip and mac:
            table[ip] = mac
    return table


def parse_arp_command(text):
    """Parse keluaran `arp -a` Windows atau `arp -an`/`arp -a` POSIX."""
    table = {}
    win_re = re.compile(
        r'^\s*(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9A-Fa-f:-]{12,17})(?:\s|$)')
    unix_re = re.compile(
        r'\((\d{1,3}(?:\.\d{1,3}){3})\)\s+at\s+([0-9A-Fa-f:-]{12,17})(?:\s|$)')
    for line in str(text or '').splitlines():
        match = unix_re.search(line)
        if not match:
            match = win_re.search(line)
        if not match:
            continue
        ip = _valid_ipv4(match.group(1))
        mac = normalize_mac(match.group(2))
        if ip and mac:
            table[ip] = mac
    return table


def read_arp_table():
    """Baca tabel ARP lokal lintas OS → {ip: mac}.

    Linux: `/proc/net/arp`. Bila tidak tersedia (mis. Windows/POSIX lain),
    fallback ke perintah `arp -a` (Windows) atau `arp -an` (POSIX).
    """
    try:
        with open('/proc/net/arp', 'r', encoding='utf-8', errors='replace') as fh:
            return parse_proc_arp(fh.read())
    except OSError:
        pass
    cmd = ['arp', '-a'] if os.name == 'nt' else ['arp', '-an']
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=8,
                             check=False)
        if res.returncode == 0:
            return parse_arp_command(res.stdout or '')
        print(f'[arp] {cmd[0]} keluar {res.returncode}; tabel ARP dianggap kosong',
              file=sys.stderr)
    except Exception as e:
        print(f'[arp] gagal menjalankan {cmd[0]} ({e}); tabel ARP dianggap kosong',
              file=sys.stderr)
    return {}


# ------------------------------------------------------------------------ sapuan


def expand_cidr(cidr):
    """'192.168.2.0/24' → daftar IP host (tanpa network/broadcast)."""
    base, _, prefix = str(cidr).strip().partition('/')
    prefix = int(prefix) if prefix else 32
    if not 16 <= prefix <= 32:
        raise ValueError(f'prefix /{prefix} tidak didukung (pakai /16../32)')
    network = int.from_bytes(socket.inet_aton(base), 'big') & (
        (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF)
    count = 1 << (32 - prefix)
    first, last = (1, count - 2) if prefix <= 30 else (0, count - 1)
    return [socket.inet_ntoa(((network + i) & 0xFFFFFFFF).to_bytes(4, 'big'))
            for i in range(first, last + 1)]


def probe_ports(ip, ports, timeout):
    open_ports = []
    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            if sock.connect_ex((ip, port)) == 0:
                open_ports.append(port)
        except OSError:
            pass
        finally:
            sock.close()
    return open_ports


def reverse_name(ip):
    try:
        return socket.gethostbyaddr(ip)[0].split('.')[0]
    except Exception:
        return ''


def sweep(ips, ports, timeout, workers):
    """Sapuan TCP paralel → {ip: [port,...]} hanya untuk IP yang hidup."""
    alive = {}
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        results = pool.map(lambda ip: (ip, probe_ports(ip, ports, timeout)), ips)
        for ip, open_ports in results:
            if open_ports:
                alive[ip] = open_ports
    return alive


# ---------------------------------------------------------------------- MikroTik


def mikrotik_leases(host, user, password, port=8728):
    """DHCP lease + ARP dari RouterOS via API (butuh `librouteros`).

    Returns list[{ip, mac, hostname}] atau [] bila paket/API tidak tersedia.
    """
    try:
        import librouteros  # type: ignore
    except Exception:
        print('[mikrotik] librouteros tidak terpasang — dilewati '
              '(pip install librouteros)', file=sys.stderr)
        return []
    devices = {}
    try:
        api = librouteros.connect(host=host, username=user,
                                 password=password, port=port, timeout=8)
    except Exception as e:
        print(f'[mikrotik] gagal konek {host}:{port}: {e}', file=sys.stderr)
        return []
    try:
        try:
            for lease in api('/ip/dhcp-server/lease/print'):
                ip = lease.get('active-address') or lease.get('address') or ''
                mac = (lease.get('mac-address') or '').upper()
                name = lease.get('host-name') or lease.get('comment') or ''
                if ip and mac:
                    devices[mac] = {'ip': ip, 'mac': mac, 'hostname': name,
                                    'source': 'mikrotik'}
        except Exception as e:
            print(f'[mikrotik] lease error: {e}', file=sys.stderr)
        try:
            for entry in api('/ip/arp/print'):
                ip, mac = entry.get('address', ''), (entry.get('mac-address') or '').upper()
                if ip and mac and mac not in devices:
                    devices[mac] = {'ip': ip, 'mac': mac,
                                    'hostname': entry.get('comment') or '',
                                    'source': 'mikrotik-arp'}
        except Exception as e:
            print(f'[mikrotik] arp error: {e}', file=sys.stderr)
    finally:
        try:
            api.close()
        except Exception:
            pass
    return list(devices.values())


# ------------------------------------------------------------------------ output


def send(url, token, payload, timeout=60):
    body = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url.rstrip('/') + '/api/it/discovery/agent', data=body, method='POST',
        headers={'Content-Type': 'application/json', 'X-IT-TOKEN': token})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        return 0, str(e)


def load_config_file(path):
    """Baca config JSON agen; lempar ValueError bila isi bukan objek."""
    with open(path, 'r', encoding='utf-8-sig') as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError('config harus berupa objek JSON')
    return data


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [part.strip() for part in str(value).split(',') if part.strip()]


def _as_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _first(*values):
    for value in values:
        if value is not None and str(value).strip() != '':
            return value
    return None


def resolve_settings(args, cfg, env=None):
    """Gabungkan CLI > environment > config > default jadi dict setelan."""
    env = os.environ if env is None else env
    cfg = cfg or {}

    def pick(attr, env_key, cfg_key, default):
        value = _first(getattr(args, attr, None),
                       env.get(env_key), cfg.get(cfg_key))
        return default if value is None else value

    branch = str(pick('branch', 'IT_BRANCH', 'branch', 'SBY')).strip().upper()
    subnets = _as_list(pick('subnets', 'IT_DISCOVERY_SUBNETS', 'subnets',
                            DEFAULT_SUBNETS))
    port_values = _as_list(pick('ports', 'IT_DISCOVERY_PORTS', 'ports',
                                DEFAULT_PORTS))
    ports = []
    for value in port_values:
        if str(value).isdigit():
            port = int(value)
            if 1 <= port <= 65535:
                ports.append(port)
    if not ports:
        ports = list(DEFAULT_PORTS)
    timeout = _as_float(pick('timeout', 'IT_DISCOVERY_TIMEOUT', 'timeout', 0.35), 0.35)
    workers = max(1, _as_int(pick('workers', 'IT_DISCOVERY_WORKERS', 'workers', 96), 96))
    url = str(pick('url', 'IT_API_URL', 'url',
                   cfg.get('api_url') or 'http://127.0.0.1:5001')).strip()
    token = str(pick('token', 'IT_DISCOVERY_TOKEN', 'token', '')).strip()
    return {
        'branch': branch,
        'subnets': subnets,
        'ports': ports,
        'timeout': timeout,
        'workers': workers,
        'url': url,
        'token': token,
        'mikrotik_host': str(pick('mikrotik_host', 'MIKROTIK_HOST',
                                  'mikrotik_host', '')).strip(),
        'mikrotik_user': str(pick('mikrotik_user', 'MIKROTIK_USER',
                                  'mikrotik_user', '')).strip(),
        'mikrotik_password': str(pick('mikrotik_pass', 'MIKROTIK_PASSWORD',
                                      'mikrotik_password', '')),
        'mikrotik_port': _as_int(pick('mikrotik_port', 'MIKROTIK_PORT',
                                      'mikrotik_port', 8728), 8728),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Agen penemuan Inventaris IT (host Linux/Windows cabang)')
    ap.add_argument('--config', default=None,
                    help='berkas config JSON (atau env IT_DISCOVERY_CONFIG)')
    ap.add_argument('--branch', default=None,
                    help='kode cabang (SBY, BDG, ...) — env IT_BRANCH')
    ap.add_argument('--subnets', default=None,
                    help='daftar CIDR dipisah koma — env IT_DISCOVERY_SUBNETS')
    ap.add_argument('--ports', default=None,
                    help='port TCP dipisah koma — env IT_DISCOVERY_PORTS')
    ap.add_argument('--timeout', type=float, default=None,
                    help='timeout per port (detik) — env IT_DISCOVERY_TIMEOUT')
    ap.add_argument('--workers', type=int, default=None,
                    help='thread paralel — env IT_DISCOVERY_WORKERS')
    ap.add_argument('--url', default=None,
                    help='basis URL aplikasi — env IT_API_URL')
    ap.add_argument('--token', default=None,
                    help='token agen — env IT_DISCOVERY_TOKEN')
    ap.add_argument('--mikrotik-host', default=None, help='host RouterOS')
    ap.add_argument('--mikrotik-user', default=None, help='user RouterOS')
    ap.add_argument('--mikrotik-pass', default=None, help='password RouterOS')
    ap.add_argument('--mikrotik-port', type=int, default=None,
                    help='port API RouterOS (default 8728)')
    ap.add_argument('--dry-run', action='store_true',
                    help='jangan kirim, cetak JSON')
    args = ap.parse_args(argv)

    cfg_path = args.config or os.environ.get('IT_DISCOVERY_CONFIG')
    cfg = {}
    if cfg_path:
        try:
            cfg = load_config_file(cfg_path)
        except Exception as e:
            print(f'[error] gagal membaca config {cfg_path}: {e}', file=sys.stderr)
            return 2
    settings = resolve_settings(args, cfg)
    subnets = settings['subnets']
    ports = settings['ports']
    started = time.time()

    ips = []
    for cidr in subnets:
        try:
            ips.extend(expand_cidr(cidr))
        except ValueError as e:
            print(f'[skip] {cidr}: {e}', file=sys.stderr)
    if len(ips) > MAX_TARGETS:
        print(f'[error] target {len(ips)} IP melebihi batas {MAX_TARGETS} target '
              f'per sapuan — persempit --subnets', file=sys.stderr)
        return 2
    if not settings['token'] and not args.dry_run:
        print('[error] token kosong — set IT_DISCOVERY_TOKEN, --token, '
              'atau token di config', file=sys.stderr)
        return 2
    print(f'[scan] {len(ips)} IP pada {", ".join(subnets)} — {len(ports)} port '
          f'thread pool {settings["workers"]}')

    alive = sweep(ips, ports, settings['timeout'], settings['workers'])
    arp = read_arp_table()
    devices = {}
    for ip, open_ports in alive.items():
        mac = arp.get(ip, '')
        devices[mac or f'ip:{ip}'] = {
            'ip': ip, 'mac': mac, 'hostname': reverse_name(ip),
            'ports': sorted(open_ports), 'vendor': '', 'source': 'sweep',
        }
    # Perangkat yang tercatat di ARP tetapi tidak membuka port yang diprobe
    # (mis. printer sleep, HP) tetap dikirim sebagai bukti lemah.
    for ip, mac in arp.items():
        if mac not in devices and f'ip:{ip}' not in devices:
            devices[mac] = {'ip': ip, 'mac': mac, 'hostname': reverse_name(ip),
                            'ports': [], 'vendor': '', 'source': 'arp-only'}

    if settings['mikrotik_host'] and settings['mikrotik_user']:
        leases = mikrotik_leases(settings['mikrotik_host'],
                                 settings['mikrotik_user'],
                                 settings['mikrotik_password'],
                                 settings['mikrotik_port'])
        print(f'[mikrotik] {len(leases)} lease/ARP dari router')
        for lease in leases:
            key = lease['mac']
            if key in devices:
                devices[key]['hostname'] = (
                    devices[key]['hostname'] or lease.get('hostname') or '')
                devices[key]['dhcp_hostname'] = lease.get('hostname') or ''
            else:
                devices[key] = {
                    'ip': lease['ip'], 'mac': lease['mac'],
                    'hostname': lease.get('hostname') or '',
                    'dhcp_hostname': lease.get('hostname') or '',
                    'ports': [], 'vendor': '', 'source': lease.get('source', 'mikrotik'),
                }

    payload = {
        'branch_code': settings['branch'],
        'method': 'mixed' if settings['mikrotik_host'] else 'sweep',
        'subnets': subnets,
        'devices': list(devices.values()),
    }
    print(f'[scan] selesai {time.time() - started:.1f} dtk — '
          f'{len(payload["devices"])} perangkat (hidup: {len(alive)})')

    if args.dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    status, body = send(settings['url'], settings['token'], payload)
    print(f'[kirim] HTTP {status}: {body[:400]}')
    return 0 if 200 <= status < 300 else 1


if __name__ == '__main__':
    sys.exit(main())
