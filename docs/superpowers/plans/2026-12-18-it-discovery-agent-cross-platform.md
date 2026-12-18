# Agen Sapuan Jaringan IT Lintas OS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat sapuan jaringan Inventaris IT berfungsi di host Linux maupun PC Windows tiap cabang, dengan konfigurasi cabang yang benar dan pengamanan agar sapuan server hanya untuk cabang lokal NAS.

**Architecture:** Agen Python tunggal `scripts/it_discovery_agent.py` membaca ARP lintas OS (`/proc/net/arp` atau `arp -a`), mendukung config JSON, dan dibatasi 1024 target. Installer PowerShell (Windows Scheduled Task) dan bash/systemd (Linux) memasang agen per cabang. Backend hanya mengizinkan `POST /api/it/discovery/scan` untuk cabang lokal, dan `/api/it/meta` memberi tahu UI apakah tombol server boleh tampil.

**Tech Stack:** Python 3 stdlib, Flask, pytest, Vue 3 + Vitest, PowerShell 5.1+, bash/systemd.

**Spec:** `docs/superpowers/specs/2026-12-18-it-discovery-agent-cross-platform-design.md`

## Global Constraints

- Agen hanya memakai stdlib (`socket`, `subprocess`, `ipaddress`, `json`, `argparse`, `concurrent.futures`, `urllib`) + `librouteros` opsional yang sudah ada.
- Tidak ada dependensi npm/pip baru; tidak ada perubahan skema DB aset/kandidat; tidak mengubah izin roleIT.
- Token tidak boleh dicetak ke chat/log; installer menulis config mode 600 (Linux) atau ACL ketat (Windows).
- Jangan jalankan sapuan ke subnet produksi tanpa izin; gunakan `--dry-run` atau loopback untuk uji.
- Semua teks UI Bahasa Indonesia; tanpa emoji; komponen yang ada dipertahankan.
- Jangan mengubah `.env` atau mencetak secret.

## Review Focus

1. **Windows `arp -a`**: keluaran berisi header `Interface:` dan format MAC `aa-bb-cc-dd-ee-ff`; parser harus mengambil IPv4+MAC dynamic/static, melewati broadcast/multicast/nol, dan tidak crash bila tabel kosong.
2. **Linux tanpa `/proc/net/arp`**: fallback `subprocess` tidak boleh melempar exception yang menghentikan sapuan; hasil kosong hanya warning.
3. **Salah cabang**: akun `it_bdg` yang menekan tombol scan tidak boleh memicu sapuan subnet NAS dan tidak boleh menulis kandidat ke BDG; harus 409 dengan arahan agen.
4. **Config precedence**: `--config` + env + CLI menghasilkan nilai yang benar; subnet/port boleh berupa string koma atau list JSON; token dari config tidak tercetak.
5. **Batas target**: `/16` atau gabungan subnet >1024 IP berhenti sebelum menyapu jaringan.

---

## File Structure

| Berkas | Tanggung jawab |
|---|---|
| `scripts/it_discovery_agent.py` | Agen sapuan lintas OS: ARP, config, batas target, payload. |
| `scripts/install_it_discovery_agent.ps1` | Installer Windows + deteksi Python + Scheduled Task + instruksi jika Python tidak ada. |
| `scripts/install_it_discovery_agent.sh` | Installer Linux + deteksi Python + systemd service/timer. |
| `docs/internal/IT_DISCOVERY_AGENT.md` | Panduan pemasangan & troubleshooting per OS/cabang. |
| `modules/routes_it_assets.py` | Guard cabang sapuan server, meta `server_scan`. |
| `docker-compose.yml`, `docker-compose.staging.yml`, `.env.example` | Teruskan/ dokumentasikan `IT_DISCOVERY_SERVER_BRANCH`. |
| `frontend/src/views/ItInventoryView.vue` | Tombol sapuan hanya cabang lokal; panduan agen untuk cabang lain. |
| `tests/test_it_discovery.py` | Tes parser, config, guard route, installer, docs. |
| `frontend/src/views/ItInventoryView.test.js` | Tes UI cabang lokal vs cabang agen. |
| `frontend/e2e/fixtures/batch3.ts` | Stub `/api/it/meta` menambah `server_scan`. |

---

### Task 1: Parser ARP lintas OS di agen

**Files:**
- Modify: `scripts/it_discovery_agent.py`
- Create: `tests/test_it_discovery.py`

**Interfaces:**
- Produces: `normalize_mac(raw: str) -> str`, `parse_proc_arp(text: str) -> dict[str, str]`, `parse_arp_command(text: str) -> dict[str, str]`, `read_arp_table() -> dict[str, str]`.

- [ ] **Step 1: Tulis tes parser yang gagal**

`tests/test_it_discovery.py`:

```python
import pytest

from scripts.it_discovery_agent import (
    normalize_mac, parse_proc_arp, parse_arp_command,
)

LINUX_ARP = """IP address       HW type     Flags       HW address            Mask     Device
192.168.2.10     0x1         0x2         aa:bb:cc:dd:ee:01     *        eth0
192.168.2.11     0x1         0x0         00:00:00:00:00:00     *        eth0
"""

WINDOWS_ARP = """
Interface: 192.168.10.5 --- 0x7
  Internet Address      Physical Address      Type
  192.168.10.1          aa-bb-cc-dd-ee-01     dynamic
  192.168.10.2          00-11-22-33-44-55     dynamic
  192.168.10.255        ff-ff-ff-ff-ff-ff     static
"""

def test_parse_proc_arp_linux_dan_lewati_nol():
    assert parse_proc_arp(LINUX_ARP) == {'192.168.2.10': 'AA:BB:CC:DD:EE:01'}

def test_parse_arp_command_windows_dan_lewati_broadcast():
    assert parse_arp_command(WINDOWS_ARP) == {
        '192.168.10.1': 'AA:BB:CC:DD:EE:01',
        '192.168.10.2': '00:11:22:33:44:55',
    }

def test_parse_arp_command_unix_arp_an():
    text = '? (192.168.2.20) at aa:bb:cc:dd:ee:20 [ether] on eth0\n'
    assert parse_arp_command(text) == {'192.168.2.20': 'AA:BB:CC:DD:EE:20'}

def test_normalize_mac():
    assert normalize_mac('aa-bb-cc-dd-ee-ff') == 'AA:BB:CC:DD:EE:FF'
    assert normalize_mac('00:00:00:00:00:00') == ''
    assert normalize_mac('bukan-mac') == ''
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd /home/it-ef/bpf-workhub && python3 -m pytest tests/test_it_discovery.py -q`
Expected: FAIL — fungsi belum ada / parser belum lintas OS.

- [ ] **Step 3: Implementasikan parser + fallback `read_arp_table`**

Ganti `read_arp_table` di `scripts/it_discovery_agent.py` dengan:
- `normalize_mac`: uppercase, ubah `-`→`:`, validasi 6 oktet hex, tolak nol/broadcast/multicast (oktet pertama ganjil).
- `parse_proc_arp`: split baris, validasi IP dengan `ipaddress.IPv4Address`, ambil kolom ke-4.
- `parse_arp_command`: regex Windows `^\s*(IP)\s+(MAC)\b` dan regex Unix `\((IP)\)\s+at\s+(MAC)`, pakai `normalize_mac`.
- `read_arp_table`: coba buka `/proc/net/arp` lalu `parse_proc_arp`; bila OSError jalankan `subprocess.run(['arp','-a'] if os.name == 'nt' else ['arp','-an'], capture_output=True, text=True, timeout=5)` lalu `parse_arp_command`; semua kegagalan dicetak warning dan return `{}`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_it_discovery.py -q`
Expected: PASS (4 tes parser).

- [ ] **Step 5: Commit**

```bash
git add scripts/it_discovery_agent.py tests/test_it_discovery.py
git commit -m "feat(it-discovery): parser ARP lintas Linux dan Windows"
```

---

### Task 2: Config JSON, validasi, dan batas 1024 target

**Files:**
- Modify: `scripts/it_discovery_agent.py`
- Modify: `tests/test_it_discovery.py`

**Interfaces:**
- Produces: `MAX_TARGETS = 1024`, `load_config_file(path: str) -> dict`, `resolve_settings(args, cfg: dict, env=None) -> dict`.
- `resolve_settings` returns keys: `branch, subnets (list[str]), ports (list[int]), timeout (float), workers (int), url (str), token (str), mikrotik_host, mikrotik_user, mikrotik_password (str), mikrotik_port (int)`.

- [ ] **Step 1: Tulis tes config & batas**

Tambahkan ke `tests/test_it_discovery.py`:

```python
import argparse, json

from scripts.it_discovery_agent import (
    MAX_TARGETS, load_config_file, resolve_settings, main,
)

def test_load_config_file(tmp_path):
    p = tmp_path / 'config.json'
    p.write_text(json.dumps({'branch': 'bdg', 'subnets': ['192.168.10.0/24'], 'token': 'x'}))
    cfg = load_config_file(str(p))
    assert cfg['branch'] == 'bdg'

def test_resolve_settings_precedence(monkeypatch, tmp_path):
    cfg = {'branch': 'BDG', 'subnets': '192.168.10.0/24', 'ports': '80,443',
           'url': 'https://config.example', 'token': 'cfg-token', 'workers': 10}
    monkeypatch.setenv('IT_BRANCH', 'SBY')
    args = argparse.Namespace(branch=None, subnets=None, ports=None, timeout=None,
        workers=None, url=None, token=None, mikrotik_host=None, mikrotik_user=None,
        mikrotik_pass=None, mikrotik_port=None)
    s = resolve_settings(args, cfg)
    assert s['branch'] == 'SBY'            # env menang atas config
    assert s['subnets'] == ['192.168.10.0/24']
    assert s['ports'] == [80, 443]
    assert s['url'] == 'https://config.example'
    assert s['token'] == 'cfg-token'
    assert s['workers'] == 10

def test_batas_target_dan_token_kosong(capsys, monkeypatch):
    monkeypatch.delenv('IT_DISCOVERY_TOKEN', raising=False)
    rc = main(['--dry-run', '--subnets', '10.0.0.0/16', '--branch', 'BDG'])
    assert rc == 2
    err = capsys.readouterr().err.lower()
    assert '1024' in err or 'target' in err
    assert MAX_TARGETS == 1024
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_it_discovery.py -q`
Expected: FAIL — `load_config_file`/`resolve_settings` belum ada.

- [ ] **Step 3: Implementasikan config & batas**

Di `scripts/it_discovery_agent.py`:
- Tambah `--config` (default `None`), semua argumen lain default `None` agar precedence bisa diterapkan; pertahankan `--dry-run`.
- `load_config_file`: baca JSON object; lempar `ValueError` bila bukan object/rusak.
- `resolve_settings(args, cfg, env=None)`: prioritas CLI > env (`IT_BRANCH`, `IT_DISCOVERY_SUBNETS`, `IT_API_URL`, `IT_DISCOVERY_TOKEN`, `MIKROTIK_HOST`, `MIKROTIK_USER`, `MIKROTIK_PASSWORD`) > config > default (`SBY`, `192.168.2.0/24`, port `DEFAULT_PORTS`, timeout `0.35`, workers `96`, url `http://127.0.0.1:5001`, port MikroTik `8728`). `branch` di-strip/upper; `subnets`/`ports` menerima string koma atau list.
- Di `main`: muat config dari `--config` atau env `IT_DISCOVERY_CONFIG`; panggil `resolve_settings`; setelah `expand_cidr` cek `len(ips) > MAX_TARGETS` → print error ke stderr dan `return 2`; token kosong → pesan error + `return 2`.
- Update docstring: bisa dijalankan di host Linux atau Windows cabang; contoh `--config`; sebut installer.

- [ ] **Step 4: Verifikasi tes + dry-run loopback**

Run: `python3 -m pytest tests/test_it_discovery.py -q`
Expected: PASS (semua tes Task 1–2).
Run: `python3 scripts/it_discovery_agent.py --dry-run --subnets 127.0.0.1/32 --ports 1 --timeout 0.05 --branch SBY`
Expected: JSON payload valid dengan `"branch_code": "SBY"`.

- [ ] **Step 5: Commit**

```bash
git add scripts/it_discovery_agent.py tests/test_it_discovery.py
git commit -m "feat(it-discovery): config JSON dan batas target agen"
```

---

### Task 3: Guard tombol sapuan per cabang di backend

**Files:**
- Modify: `modules/routes_it_assets.py`
- Modify: `docker-compose.yml`, `docker-compose.staging.yml`, `.env.example`
- Modify: `tests/test_it_discovery.py`

**Interfaces:**
- Produces: `_discovery_server_branch() -> str`, `_discovery_server_subnets() -> list[str]`, `_discovery_scan_allowed(branch: str) -> bool`.
- `/api/it/meta` menambah `server_scan: {allowed: bool, server_branch: str}`.
- `POST /api/it/discovery/scan` mengembalikan 409 untuk cabang non-lokal dengan pesan berisi `agen`.

- [ ] **Step 1: Tulis tes guard route**

Tambahkan ke `tests/test_it_discovery.py`:

```python
from flask import Flask, session
from modules.routes_it_assets import (
    _discovery_scan_allowed, _discovery_server_branch, _discovery_server_subnets,
    register_it_asset_routes,
)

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

def test_route_scan_cabang_lain_ditolak(it_app):
    c = it_app.test_client()
    r = c.post('/api/it/discovery/scan', json={})
    assert r.status_code == 409
    assert 'agen' in r.get_json()['msg'].lower()

def test_meta_server_scan_bdg(it_app):
    r = it_app.test_client().get('/api/it/meta')
    assert r.status_code == 200
    data = r.get_json()
    assert data['server_scan'] == {'allowed': False, 'server_branch': 'SBY'}
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_it_discovery.py -q`
Expected: FAIL — helper/field belum ada; cabang BDG masih mendapat 202.

- [ ] **Step 3: Implementasikan guard + env passthrough**

- `modules/routes_it_assets.py`: tambah tiga helper dekat `_branch`; di `api_it_meta` tambah `'server_scan': {...}`; di `api_it_scan` cek `_discovery_scan_allowed(branch)` sebelum lock dan kembalikan 409; ambil subnet hanya dari `_discovery_server_subnets()` (abaikan `subnets` dari body); docstring diperbarui.
- `docker-compose.yml` & `docker-compose.staging.yml`: tambah `- IT_DISCOVERY_SERVER_BRANCH=${IT_DISCOVERY_SERVER_BRANCH:-SBY}` di environment web dekat `IT_DISCOVERY_SUBNETS`.
- `.env.example`: tambah komentar `IT_DISCOVERY_TOKEN`, `IT_DISCOVERY_SERVER_BRANCH=SBY`, `IT_DISCOVERY_SUBNETS=192.168.2.0/23` tanpa nilai token asli.

- [ ] **Step 4: Jalankan tes backend target**

Run: `python3 -m pytest tests/test_it_discovery.py tests/test_it_assets.py tests/test_it_agent_rollout.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_it_assets.py docker-compose.yml docker-compose.staging.yml .env.example tests/test_it_discovery.py
git commit -m "feat(it-discovery): batasi sapuan server ke cabang lokal"
```

---

### Task 4: Installer Linux/Windows dan panduan troubleshooting

**Files:**
- Create: `scripts/install_it_discovery_agent.ps1`
- Create: `scripts/install_it_discovery_agent.sh`
- Create: `docs/internal/IT_DISCOVERY_AGENT.md`
- Modify: `tests/test_it_discovery.py`

**Interfaces:**
- Windows installer parameters: `-Branch`, `-Subnets`, `-ApiUrl`, `-Token`/`-TokenFile`, `-InstallDir`, `-TaskName`, `-TriggerTimes`.
- Linux installer flags: `--branch`, `--subnets`, `--url`, `--token-file`/`--token`/env `IT_DISCOVERY_TOKEN`, `--install-dir`, `--run-as`.
- Installer memasang agen dengan `--config <path>`; tidak mencetak token.

- [ ] **Step 1: Tulis tes statis installer & docs**

Tambahkan:

```python
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent

def test_installer_windows_python_tidak_terdeteksi():
    text = (ROOT / 'scripts/install_it_discovery_agent.ps1').read_text()
    assert 'Python 3 tidak terdeteksi' in text
    assert 'winget install' in text
    assert 'python.org' in text
    assert 'py -3 --version' in text
    assert 'Register-ScheduledTask' in text
    assert '--config' in text
    assert 'icacls' in text

def test_installer_linux_syntax_dan_instruksi():
    p = ROOT / 'scripts/install_it_discovery_agent.sh'
    text = p.read_text()
    assert 'apt install' in text or 'apt-get install' in text
    assert 'systemctl' in text and '--config' in text
    assert 'chmod 600' in text
    subprocess.run(['bash', '-n', str(p)], check=True)

def test_docs_lintas_os_dan_troubleshooting():
    text = (ROOT / 'docs/internal/IT_DISCOVERY_AGENT.md').read_text()
    for needle in ['Linux', 'Windows', 'Python 3 tidak terdeteksi',
                   'Riwayat Sapuan', '--dry-run', 'install_it_discovery_agent']:
        assert needle in text
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_it_discovery.py -q`
Expected: FAIL — berkas installer/dokumen belum ada.

- [ ] **Step 3: Buat installer Windows**

`scripts/install_it_discovery_agent.ps1` (PowerShell 5.1):
- Wajib Administrator; validasi `-Branch`, `-Subnets`, `-ApiUrl`, token dari `-Token`/`-TokenFile`/prompt tersembunyi.
- `Find-Python3` mencoba `-Python`, `py -3`, `python`, `python3`; cek versi >= 3.8. Bila tidak ada/tua: cetak blok instruksi Indonesia berisi `Python 3 tidak terdeteksi`, `winget install -e --id Python.Python.3.12 --scope machine`, `https://www.python.org/downloads/windows/`, centang Add to PATH / Install for all users, `py -3 --version`, lalu `exit 2`.
- Salin `it_discovery_agent.py` ke `C:\ProgramData\BPFWorkHub\Discovery`; tulis `config.json` (`branch`, `subnets`, `url`, `token`, `workers`, `timeout`) UTF-8; `icacls` batasi SYSTEM/Administrators.
- Tulis `run-it-discovery.cmd` yang memanggil Python + agen `--config config.json` dan menambah log `agent.log`.
- Daftarkan Scheduled Task harian `12:05` dan `20:05` sebagai SYSTEM memakai `Register-ScheduledTask`, fallback `schtasks` bila gagal; pakai `-TaskName`.
- Ringkasan akhir: path, nama task, perintah cek `Get-ScheduledTask`, `--dry-run`, lokasi log.

- [ ] **Step 4: Buat installer Linux + dokumentasi**

`scripts/install_it_discovery_agent.sh`:
- `set -euo pipefail`, parse flag, wajib root untuk install (kecuali validasi argumen), cek `python3` dan versi; bila tidak ada cetak instruksi `sudo apt update && sudo apt install -y python3` lalu keluar 2.
- Copy agen ke `${INSTALL_DIR:-/opt/bpf-workhub-discovery}`, tulis `config.json` (token dari `--token-file`/`IT_DISCOVERY_TOKEN`/`--token`), `chmod 600`; jangan echo token.
- Tulis unit `bpf-workhub-it-discovery.service` (`Type=oneshot`, `ExecStart=/usr/bin/python3 ... --config ...`, `User=${RUN_AS}`) dan timer OnCalendar 12:05/20:05 `Persistent=true`; `systemctl daemon-reload && systemctl enable --now bpf-workhub-it-discovery.timer`; cetak cara cek `systemctl list-timers`, `journalctl -u`.
- `docs/internal/IT_DISCOVERY_AGENT.md`: arsitektur (server vs agen cabang), contoh perintah Linux/Windows per cabang, batas target, config keys, verifikasi `--dry-run`, troubleshooting:
  - **Python 3 tidak terdeteksi** (gejala installer keluar kode 2; langkah Windows/Linux + cek versi).
  - **Agen tidak muncul di Riwayat Sapuan** (token/URL/cabang/subnet, outbound HTTPS 5000, log task/journal, jam/jadwal, uji dry-run, cek `GET /api/it/discovery/runs`).
  - **Tidak ada kandidat** (ARP kosong/beda VLAN/firewall/router isolation; opsi MikroTik).

- [ ] **Step 5: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_it_discovery.py -q` dan `bash -n scripts/install_it_discovery_agent.sh`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add scripts/install_it_discovery_agent.ps1 scripts/install_it_discovery_agent.sh docs/internal/IT_DISCOVERY_AGENT.md tests/test_it_discovery.py
git commit -m "feat(it-discovery): installer Linux/Windows + panduan troubleshooting"
```

---

### Task 5: UI tombol sapuan hanya cabang lokal + panduan agen

**Files:**
- Modify: `frontend/src/views/ItInventoryView.vue`
- Modify: `frontend/src/views/ItInventoryView.test.js`
- Modify: `frontend/e2e/fixtures/batch3.ts`

**Interfaces:**
- `meta.server_scan = {allowed, server_branch}` dari backend; default `allowed=true` bila field tidak ada untuk kompatibilitas tes lama.
- Tab `discovery`: tombol `Pindai Jaringan Sekarang` hanya jika allowed; bila false tampilkan blok `.discovery-agent-guide` berisi `install_it_discovery_agent.sh`, `install_it_discovery_agent.ps1`, `Python 3`, `--dry-run`, dan teks troubleshooting singkat.

- [ ] **Step 1: Tulis tes UI yang gagal**

Di `ItInventoryView.test.js`:
- Tambah `server_scan: { allowed: true, server_branch: 'SBY' }` ke `META`.
- Tes baru:

```js
it('cabang non-SBY tidak menampilkan tombol sapuan server dan menampilkan panduan agen', async () => {
  apiMock.mockImplementation(apiRouter({
    '/api/it/meta': {
      ...META, branch: 'BDG',
      server_scan: { allowed: false, server_branch: 'SBY' },
    },
  }))
  const w = mountView()
  await flushPromises()
  await clickTab(w, 'discovery')
  expect(w.text()).not.toContain('Pindai Jaringan Sekarang')
  const panel = w.find('#panel-discovery')
  expect(panel.text()).toContain('install_it_discovery_agent.sh')
  expect(panel.text()).toContain('install_it_discovery_agent.ps1')
  expect(panel.text()).toContain('Python 3')
  expect(panel.text()).toContain('--dry-run')
  expect(w.findAll('[data-icon-missing]')).toHaveLength(0)
})
```

Tambahkan juga assertion di tes discovery lama bahwa tombol `Pindai Jaringan Sekarang` ada untuk `META` SBY.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/ItInventoryView.test.js`
Expected: FAIL — cabang BDG masih menampilkan tombol.

- [ ] **Step 3: Implementasikan UI + fixture**

- `ItInventoryView.vue`: computed `serverScanAllowed = computed(() => meta.value.server_scan?.allowed !== false)` dan `serverBranch = computed(() => meta.value.server_scan?.server_branch || 'SBY')`; ganti tombol di SectionCard Sapuan Jaringan dengan `v-if="serverScanAllowed"`; tambah blok panduan `v-else` (teks Bahasa Indonesia, perintah Linux & Windows dengan `<code>`, langkah singkat jika Python tidak terdeteksi, ajakan cek Riwayat Sapuan / log).
- `frontend/e2e/fixtures/batch3.ts`: tambah `server_scan: { allowed: true, server_branch: 'SBY' }` ke `IT_META`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/ItInventoryView.test.js src/views/ItAssetDetailView.test.js src/views/ItScanView.test.js src/views/ItEfView.test.js src/views/TranscoderView.test.js src/components/DataTable.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/ItInventoryView.vue frontend/src/views/ItInventoryView.test.js frontend/e2e/fixtures/batch3.ts
git commit -m "feat(it): panduan agen discovery untuk cabang non-lokal"
```

---

### Task 6: Verifikasi ulang menyeluruh

**Files:** tidak ada berkas baru.

- [ ] **Step 1: Tes backend target + suite terkait**

Run: `python3 -m pytest tests/test_it_discovery.py tests/test_it_assets.py tests/test_it_agent_rollout.py -q`
Expected: PASS.

- [ ] **Step 2: Tes frontend target + lint + build**

Run: `cd frontend && npx vitest run src/views/ItInventoryView.test.js src/views/ItAssetDetailView.test.js src/views/ItScanView.test.js src/views/ItEfView.test.js src/views/TranscoderView.test.js src/components/DataTable.test.js`
Run: `npm run lint && npm run build`
Expected: PASS, lint bersih, build sukses.

- [ ] **Step 3: Uji agen Linux nyata (aman)**

Run:
```bash
python3 scripts/it_discovery_agent.py --config /tmp/it-discovery-test.json --dry-run
```
dengan config sementara subnet `127.0.0.1/32`, port `1`, timeout kecil, branch `SBY`; pastikan JSON payload benar dan tidak ada error.
Run: `python3 -m pytest tests/test_it_discovery.py -q`

- [ ] **Step 4: Staging smoke (bila rilis kandidat)**

Bila perubahan akan dirilis: build image kandidat, staging smoke `EXPECTED_VERSION=...`, cek endpoint meta & UI tab Jaringan. Jangan menyentuh produksi tanpa persetujuan.
Checklist manual Windows (dijalankan di PC cabang):
1. Tanpa Python: installer harus menampilkan instruksi `Python 3 tidak terdeteksi` dan keluar 2.
2. Setelah pasang Python: `py -3 --version` jalan; installer membuat task; jalankan `schtasks /Run /TN BPFWorkHub-IT-Discovery`; cek log `C:\ProgramData\BPFWorkHub\Discovery\agent.log`.
3. Di aplikasi: Riwayat Sapuan bertambah untuk cabang yang benar; kandidat muncul.

- [ ] **Step 5: Commit (bila ada perbaikan dari verifikasi) dan laporkan hasil**

Laporkan hasil tes nyata + checklist Windows yang belum bisa dijalankan dari perangkat ini.
