# Rencana Implementasi — Penganalisis Rekaman CCTV Surabaya

> **Untuk agen pelaksana:** WAJIB gunakan sub-skill `superpowers:subagent-driven-development` (disarankan) atau `superpowers:executing-plans` untuk menjalankan rencana ini tugas demi tugas. Langkah memakai kotak centang (`- [ ]`) untuk pelacakan.

**Goal:** Menambahkan modul CCTV Surabaya yang mencari arsip dua HVR, mengunduh dan menyusun MP4 resolusi sumber, serta menjalankan analisis objek/area sesuai permintaan untuk pengguna `it_sby` dan admin HO.

**Architecture:** Satu modul Flask `modules/cctv/` memisahkan protokol DVRIP, perencanaan arsip, unduhan, media ffmpeg, registry job, zona, analisis ONNX, audit, dan route. Pekerjaan berat berjalan di satu worker latar dengan progres; hasil disimpan sebagai berkas di `data/cctv/`.

**Tech Stack:** Python 3.11, Flask, numpy, Pillow, onnxruntime, ffmpeg/ffprobe, Vue 3 + Pinia di frontend.

**Spec:** `docs/superpowers/specs/2026-12-01-cctv-analyzer-design.md`

## Global Constraints

- Branch `feat/cctv-sby`; rilis awal `v2.136.0`, patch verifikasi hidup
  `v2.136.1` (semua 7 titik stamp). Naikkan `modules/company_identity.py` dan
  `CHANGELOG.md` sebelum rebuild (`DEPLOY_GUARD=block`).
- Python 3.11; dependensi baru hanya `onnxruntime`; tanpa OpenCV, torch, atau ultralytics.
- Hanya `it_sby` dan admin HO (`is_ho_admin()`); role IT cabang lain dan `admin_<kode>` ditolak di server.
- Rahasia DVR hanya dari env; tidak pernah di repo, log, `meta.json`, pesan error, atau respons API.
- Arsip DVRIP selalu diunduh **utuh per file**; sub-rentang di tengah file tidak membawa SPS/PPS.
- Output MP4 H.264 resolusi sumber, 16 fps, `faststart`; potong hanya di keyframe dan simpan `actual_start`.
- Satu job berat bersamaan; batas 60 menit per job; retensi 7 hari; kuota lunak 50 GB (tolak job baru, jangan hapus diam-diam); audit 90 hari.
- Semua tes berjalan tanpa menyentuh DVR; objek jaringan selalu diganti fake.
- Setiap tugas diakhiri commit kecil dan tes yang hijau.
- **Non-goals:** live view/video wall, indeks 24/7, pengenalan wajah, tautan publik, kirim otomatis ke WhatsApp, dan perubahan pengaturan DVR.

## Review Focus

- **Rentang tanpa rekaman / di luar retensi:** pengguna harus melihat pesan jelas, bukan 500 atau job menggantung. Pemilik: Task 3 `test_no_files`, `test_rejects_reversed_and_too_long`.
- **Unduhan DVR terputus atau mengirim paket kosong:** file parsial tidak boleh dianggap selesai; worker menghitung cakupan frame dan menandai hasil. Pemilik: Task 4 `test_writes_packets_and_stops`, Task 9 langkah `susun`.
- **Nama file berbahaya (`../`, `%2F`, path absolut):** unduhan harus 400/404 dan tidak pernah keluar folder job. Pemilik: Task 9 `test_download_path_guard`.
- **Zona di luar 0–1, terlalu kecil, atau lebih dari 3:** ditolak dengan 400, bukan diteruskan ke ffmpeg. Pemilik: Task 7 `test_validate_accepts_and_rejects`, `test_max_three`.
- **Kebocoran kredensial DVR:** password tidak boleh muncul di `repr`, `meta.json`, audit, atau log. Pemilik: Task 1 `test_password_not_in_repr`, Task 6 `test_create_persists_meta`.

---

## 0. Ringkasan yang harus dipegang

Bangun modul `modules/cctv/` yang:

1. mencari file arsip di dua HVR Xiongmai lewat DVRIP,
2. **mengunduh file arsip utuh** (bukan sub-rentang),
3. menyambungnya menjadi MP4 H.264 resolusi sumber,
4. memotong di **keyframe** terdekat sebelum waktu mulai,
5. menjalankan analisis on-demand (gerakan → Tiny YOLOv3 → perubahan area),
6. menyajikan hasil sebagai unduhan ber-auth untuk `it_sby` + admin HO.

Angka yang **tidak boleh ditebak** (sudah diuji 1 Des 2026):

| Hal | Nilai |
|---|---|
| Frame rate arsip | 16 fps dari SPS; 9.600 frame = 600 detik |
| Keyframe | tiap 10 detik |
| Ukuran file 10 menit | ~869 KB; unduh ~31 detik |
| DVRIP | header 20 byte `<BB2xII2xHI`, payload JSON + `\x0a\x00` |
| Kanal DVRIP | 0-based; folder arsip & RTSP 1-based |
| Model | Tiny YOLOv3-11, input 256×256, RGB 0–1 |
| Deteksi @256 | 93 ms/frame (1 core logis) |
| Model sha256 | `f715cc2d99740d22d312777e20d9de2b2ecdc250155be8fd3752ce7e8b823521` |

Perintah verifikasi yang dipakai berulang:

```bash
cd /root/w7/repo
python3 -m pytest tests/test_cctv_*.py -q
```

Di dalam container produksi:

```bash
docker exec bpf-workhub-web python3 -m pytest tests/test_cctv_*.py -q
```

## 1. Peta berkas

```
modules/cctv/
  __init__.py          # blueprint, CCTV_ROLES, register_cctv_routes(app)
  config.py            # baca env, Recorder/Config, cctv_allowed()
  dvrip.py             # sofia_hash, framing, DvrClient
  archive.py           # ArchiveFile, pilih file, offset, validasi rentang
  download.py          # unduh file utuh + keepalive + cancel
  media.py             # mux, keyframe, potong, snapshot, pipe frame
  jobs.py              # registry, antrean, progres, retensi, kuota, hidrasi
  zones.py             # geometri + simpan/baca zona
  analysis.py          # gerakan, Detector ONNX, perubahan area, momen
  audit.py             # JSONL audit
  routes.py            # REST API
  models/
    README.md          # sumber, lisensi, checksum
    APACHE-2.0.txt
    fetch.sh           # unduh + verifikasi sha256 (dipanggil Dockerfile)
frontend/src/views/CctvView.vue
tests/test_cctv_config.py
tests/test_cctv_dvrip.py
tests/test_cctv_archive.py
tests/test_cctv_download.py
tests/test_cctv_media.py
tests/test_cctv_jobs.py
tests/test_cctv_zones.py
tests/test_cctv_analysis.py
tests/test_cctv_routes.py
```

Berkas yang diubah:

```
app.py
docker-compose.yml
Dockerfile
requirements.txt
.env.example
modules/company_identity.py
CHANGELOG.md
frontend/src/router/index.js
frontend/src/layouts/AppLayout.vue
.gitignore
```

## 2. Konvensi

- Python 3.11, stdlib + Flask + numpy + Pillow + onnxruntime. **Tanpa OpenCV,
  torch, atau ultralytics.**
- Proses ffmpeg memakai helper anti-deadlock yang sudah ada:
  `modules/transcoder/_proc.py` (`spawn`, `drain_stderr`, `setup_timeout`,
  `cancel_timeout`). Jangan menulis pembungkus subprocess baru.
- Semua waktu protokol DVRIP = string lokal `YYYY-MM-DD HH:MM:SS`
  (`Asia/Jakarta`, tanpa zona). Metadata disimpan sebagai ISO dengan `+07:00`.
- Rahasia hanya dari env. Tidak ada kata sandi di log, `meta.json`, pesan
  error, atau respons API.
- **API memakai nomor kanal 1-based** (sama seperti yang dilihat pengguna:
  1–32). Konversi ke DVRIP 0-based hanya di `worker`/`dvrip`
  (`channel_index = channel_number - 1`). Folder arsip sudah 1-based.
- Uji tidak boleh menyentuh DVR. Semua tes jaringan memakai objek palsu.
- Setiap tugas diakhiri commit kecil.

---

## 3. Rencana tugas

### Task 1: Konfigurasi, akses, dan registrasi

**Files:**

- Create: `modules/cctv/__init__.py`, `modules/cctv/config.py`
- Modify: `app.py`
- Test: `tests/test_cctv_config.py`

**Interfaces:**

```python
# modules/cctv/config.py
@dataclass(frozen=True)
class Recorder:
    key: str          # "dvr1" | "dvr2"
    label: str        # "DVR1"
    host: str
    port: int
    user: str = field(repr=False)
    password: str = field(repr=False)

@dataclass(frozen=True)
class Config:
    enabled: bool
    recorders: tuple[Recorder, ...]
    max_window_min: int
    retention_days: int
    quota_bytes: int
    fetch_idle_seconds: float
    fetch_max_seconds: float
    max_zones: int
    motion_fps: float
    detect_fps: float
    detect_size: int
    max_inferences: int
    detector: str            # "tiny_yolov3"
    reason: str | None       # alasan 503, tanpa detail rahasia

def load_config(env=os.environ) -> Config
def cctv_allowed() -> bool
def cctv_required(view)
def base_dir(app) -> str          # env CCTV_DATA_DIR atau <root>/data/cctv
```

```python
# modules/cctv/__init__.py
cctv_bp = Blueprint('cctv', __name__)
CCTV_ROLES = ('it_sby',)

def register_cctv_routes(app) -> None
```

- [ ] **Step 1: tulis tes yang gagal**

```python
# tests/test_cctv_config.py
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
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_config.py -q
```

- [ ] **Step 3: implementasi**

- `load_config` membaca `CCTV_DVR1_*` dan `CCTV_DVR2_*`. Recorder hanya masuk
  bila `HOST`, `USER`, dan `PASS` terisi; port default 34567.
- `enabled = (CCTV_ENABLED == '1') and recorders`.
- Default angka: `MAX_WINDOW_MIN=60`, `RETENTION_DAYS=7`,
  `QUOTA_GB=50`, `FETCH_IDLE_SECONDS=15`, `FETCH_MAX_SECONDS=900`,
  `MAX_ZONES=3`, `MOTION_FPS=4`, `DETECT_FPS=2`, `DETECT_SIZE=256`,
  `MAX_INFERENCES=20000`, `DETECTOR='tiny_yolov3'`.
- `cctv_allowed`: role `it_sby` → True; role `admin` → `is_ho_admin()`
  dari `modules.admin_scope`; selain itu False. `is_ho_admin` mengembalikan
  False bila DB tidak ada, sehingga `admin` tanpa DB hanya lolos bila
  username-nya `admin`.
- `cctv_required`: 401 JSON bila belum login, 403 JSON bila tidak berhak.
- `register_cctv_routes` membuat `data/cctv/{jobs,cache,zones}` (atau
  `CCTV_DATA_DIR`) lalu `app.register_blueprint(cctv_bp)`. Panggil di `app.py`
  setelah `register_transcoder_routes(app)`.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_config.py -q
```

- [ ] **Step 5: commit**

```bash
git add modules/cctv/__init__.py modules/cctv/config.py app.py tests/test_cctv_config.py
git commit -m "feat(cctv): konfigurasi recorder dan gerbang akses it_sby"
```

---

### Task 2: Protokol DVRIP: framing, login, keepalive, judul kanal

**Files:**

- Create: `modules/cctv/dvrip.py`
- Test: `tests/test_cctv_dvrip.py`

**Interfaces:**

```python
HEADER_FMT = '<BB2xII2xHI'
HEADER_LEN = 16
MSG_LOGIN = 1000
MSG_KEEPALIVE = 1006
MSG_SYSTEM_INFO = 1020
MSG_CHANNEL_TITLE = 1048

class DvrError(RuntimeError): ...
class AuthError(DvrError): ...
class ProtocolError(DvrError): ...

@dataclass(frozen=True)
class Packet:
    msg_id: int
    payload: bytes

def sofia_hash(password: str) -> str

def read_exact(sock, n: int, idle_timeout: float) -> bytes

class DvrClient:
    session_id: int          # int dari SessionID hex, 0 sebelum login
    sequence: int
    channel_num: int         # dari respons login (mis. 32)
    def __init__(self, host, port=34567, timeout=10.0, connect=None)
    def __enter__(self) -> 'DvrClient'
    def __exit__(self, *exc) -> None
    def close(self) -> None
    def send(self, msg_id: int, payload: dict) -> None
    def recv_json(self) -> dict
    def recv_packet(self, idle_timeout: float | None = None) -> Packet
    def login(self, user: str, password: str) -> dict
    def keepalive(self) -> None
    def session_ref(self) -> str            # "0x%08X"
    def system_info(self) -> dict
    def channel_titles(self) -> list[str]
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_dvrip.py
import json
import struct

import pytest

from modules.cctv import dvrip

def test_sofia_hash_known_values():
    assert dvrip.sofia_hash('test1234') == 'pinFRST7'
    assert dvrip.sofia_hash('') == 'tlJwpbo6'
    assert len(dvrip.sofia_hash('abc')) == 8

def test_header_roundtrip():
    body = json.dumps({'Name': 'X'}).encode() + b'\x0a\x00'
    raw = struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0x1A2B, 3, 1000, len(body))
    assert len(raw) == dvrip.HEADER_LEN
    _, _, sid, seq, mid, plen = struct.unpack(dvrip.HEADER_FMT, raw)
    assert (sid, seq, mid, plen) == (0x1A2B, 3, 1000, len(body))

class FakeSock:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.sent = []
        self.timeout = None
    def settimeout(self, t): self.timeout = t
    def recv(self, n):
        if not self.chunks:
            raise TimeoutError
        return self.chunks.pop(0)
    def sendall(self, data): self.sent.append(data)
    def close(self): pass

def test_read_exact_joins_chunks():
    s = FakeSock([b'ab', b'cd', b'ef'])
    assert dvrip.read_exact(s, 6, idle_timeout=1) == b'abcdef'

def _login_bytes(session='0x1A2B'):
    body = json.dumps({'Ret': 100, 'SessionID': session,
                       'DeviceType': 'HVR', 'ChannelNum': 32}).encode() + b'\x0a\x00'
    return struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0, 0, 1000, len(body)) + body

def test_login_sets_session():
    s = FakeSock([_login_bytes()])
    c = dvrip.DvrClient('h', connect=lambda *a, **k: s)
    c.login('u', 'p')
    assert c.session_id == 0x1A2B
    assert c.session_ref() == '0x00001A2B'

def test_login_rejected_raises():
    body = json.dumps({'Ret': 101}).encode() + b'\x0a\x00'
    raw = struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0, 0, 1000, len(body)) + body
    c = dvrip.DvrClient('h', connect=lambda *a, **k: FakeSock([raw]))
    with pytest.raises(dvrip.AuthError):
        c.login('u', 'bad')
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_dvrip.py -q
```

- [ ] **Step 3: implementasi**

- `sofia_hash`: MD5 → pasangan byte `(a+b) % 62` → alfabet
  `0-9A-Za-z`.
- `read_exact`: `sock.settimeout(5.0)`, ulang `recv` sampai `n` byte;
  setiap kemajuan mereset budget `idle_timeout`; timeout total → raise.
- `send`: payload `json.dumps(...) + b'\x0a\x00'`, header dengan
  `session_id` dan `sequence` yang bertambah.
- `recv_json`: baca header, baca payload, `rstrip(b'\x00\x0a')`, `json.loads`.
- `recv_packet`: kembalikan `Packet` mentah (dipakai unduhan).
- Login: `EncryptType=MD5`, `LoginType=DVRIP-Web`, `PassWord=sofia_hash`,
  `UserName`. `Ret` 100 → simpan `SessionID` hex; selain itu `AuthError`.
  **Jangan** sertakan payload login di pesan error.
- `keepalive`: `send(1006, {'Name':'KeepAlive','SessionID':...})`.
- `channel_titles`: kirim 1048, baca `ChannelTitle` (list 32), ambil
  `Name`/`Title` sesuai respons; normalisasi ke `list[str]`.
- Semua pesan setelah login menyertakan `SessionID`.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_dvrip.py -q
```

- [ ] **Step 5: commit**

```bash
git add modules/cctv/dvrip.py tests/test_cctv_dvrip.py
git commit -m "feat(cctv): klien DVRIP untuk login, keepalive, dan judul kanal"
```

---

### Task 3: Pencarian arsip dan perencanaan unduhan

**Files:**

- Create: `modules/cctv/archive.py`
- Modify: `modules/cctv/dvrip.py` (tambah `query_files`)
- Test: `tests/test_cctv_archive.py`

**Interfaces:**

```python
@dataclass(frozen=True)
class ArchiveFile:
    name: str
    begin: datetime          # naive, waktu lokal DVR
    end: datetime
    @property
    def seconds(self) -> float

@dataclass(frozen=True)
class DownloadPlan:
    files: tuple[ArchiveFile, ...]
    offset: float            # detik dari file pertama ke requested begin
    duration: float          # requested end - requested begin
    gaps: tuple[float, ...] = ()   # detik celah antar file, bila ada

def channel_index(channel_number: int) -> int   # 1-based API -> 0-based DVRIP
def parse_file(item: dict) -> ArchiveFile
def select_files(items, begin, end) -> tuple[ArchiveFile, ...]
def plan_download(items, begin, end, *, max_window_min=60,
                  retention_days=7, now=None) -> DownloadPlan
def validate_window(begin, end, *, max_window_min=60,
                    retention_days=7, now=None) -> None
```

`DvrClient.query_files(channel_index: int, begin: datetime, end: datetime)
-> list[dict]` mengirim pesan 1440:

```python
{'Name': 'OPFileQuery', 'SessionID': self.session_ref(),
 'OPFileQuery': {'BeginTime': begin.strftime(FMT), 'Channel': channel_index,
                 'DriverTypeMask': '0x0000FFFF', 'EndTime': end.strftime(FMT),
                 'Event': '*', 'StreamType': '0x00000000', 'Type': 'h264'}}
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_archive.py
from datetime import datetime
import pytest
from modules.cctv import archive

def f(name, b, e):
    return {'FileName': name, 'BeginTime': b, 'EndTime': e}

ITEMS = [
    f('/idea0/2026-11-27/020/19.00.00-19.10.00[R][@1][1].h264',
      '2026-11-27 19:00:00', '2026-11-27 19:10:00'),
    f('/idea0/2026-11-27/020/19.10.00-19.20.00[R][@2][2].h264',
      '2026-11-27 19:10:00', '2026-11-27 19:20:00'),
]

def test_channel_index_is_zero_based():
    assert archive.channel_index(20) == 19
    assert archive.channel_index(1) == 0
    with pytest.raises(ValueError):
        archive.channel_index(0)

def test_selects_overlapping_files():
    begin = datetime(2026, 11, 27, 19, 3)
    end = datetime(2026, 11, 27, 19, 15)
    now = datetime(2026, 11, 28, 12)
    plan = archive.plan_download(ITEMS, begin, end, now=now)
    assert len(plan.files) == 2
    assert plan.offset == 180
    assert plan.duration == 720

def test_half_open_boundary():
    begin = datetime(2026, 11, 27, 19, 10)
    end = datetime(2026, 11, 27, 19, 11)
    plan = archive.plan_download(ITEMS, begin, end,
                                 now=datetime(2026, 11, 28, 12))
    assert len(plan.files) == 1
    assert '19.10.00' in plan.files[0].name
    assert plan.offset == 0

def test_gap_is_reported():
    items = [ITEMS[0],
             f('/idea0/2026-11-27/020/19.12.00-19.20.00[R][3].h264',
               '2026-11-27 19:12:00', '2026-11-27 19:20:00')]
    plan = archive.plan_download(items, datetime(2026, 11, 27, 19, 0),
                                 datetime(2026, 11, 27, 19, 15),
                                 now=datetime(2026, 11, 28, 12))
    assert plan.gaps == (120.0,)

def test_no_files():
    with pytest.raises(archive.NoArchive):
        archive.plan_download(ITEMS, datetime(2026, 11, 27, 20),
                              datetime(2026, 11, 27, 20, 5),
                              now=datetime(2026, 11, 28, 12))

def test_rejects_reversed_and_too_long():
    now = datetime(2026, 11, 27, 21)
    with pytest.raises(ValueError):
        archive.validate_window(datetime(2026, 11, 27, 20),
                                datetime(2026, 11, 27, 19), now=now)
    with pytest.raises(ValueError):
        archive.validate_window(datetime(2026, 11, 27, 18),
                                datetime(2026, 11, 27, 20), now=now)
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_archive.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- `channel_index(n)`: tolak `n < 1` atau `n > 64`, kembalikan `n - 1`.
- Parsing `FileName` dari respons; `BeginTime`/`EndTime` dengan
  `datetime.strptime('%Y-%m-%d %H:%M:%S')`.
- Interval setengah terbuka `[begin, end)`.
- `plan_download` mengembalikan file **utuh**; `offset` tidak pernah negatif.
  Panggil `validate_window` lebih dulu dengan `now` yang sama.
- `validate_window`: `begin < end`, durasi ≤ `max_window_min`, `end` tidak di
  masa depan (toleransi 2 menit), `begin` tidak lebih dari `retention_days`.
- Jika ada celah antar file, tetap kembalikan file yang ada dan catat
  `gaps` (list detik) pada plan; job menandai cakupan rendah.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_archive.py -q
```

Expected: PASS.

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): pencarian arsip dan perencanaan unduhan file utuh"
```

---

### Task 4: Unduhan DVRIP dengan keepalive dan cancel

**Files:**

- Create: `modules/cctv/download.py`
- Test: `tests/test_cctv_download.py`

**Interfaces:**

```python
class JobCancelled(RuntimeError): ...

@dataclass
class DownloadStats:
    bytes: int
    packets: int
    reason: str              # "idle" | "max_seconds" | "cancelled" | "eof"

def download_file(
    recorder, archive_file, out_path, *,
    stop_event=None, on_bytes=None,
    idle_timeout=15.0, max_seconds=900.0,
    client_factory=None,
) -> DownloadStats
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_download.py
import json, struct, threading
import pytest
from modules.cctv import dvrip, download

def _pkt(msg_id, payload):
    return struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 1, 0, msg_id, len(payload)) + payload

def _json(ret=100):
    body = json.dumps({'Ret': ret, 'SessionID': '0x1'}).encode() + b'\x0a\x00'
    return _pkt(1000, body)

class FakeClient:
    def __init__(self, packets):
        self.packets = list(packets)
        self.sent = []
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def login(self, u, p): pass
    def recv_json(self): return {'Ret': 100}
    def send(self, msg_id, payload): self.sent.append(msg_id)
    def recv_packet(self, idle_timeout=None):
        if not self.packets:
            raise TimeoutError
        return self.packets.pop(0)
    def keepalive(self): self.sent.append(dvrip.MSG_KEEPALIVE)

def test_writes_packets_and_stops(tmp_path, monkeypatch):
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    fake = FakeClient([dvrip.Packet(1426, b''),
                       dvrip.Packet(1426, b'A' * 100),
                       dvrip.Packet(1426, b'B' * 50)])
    out = tmp_path / 'x.h264'
    stats = download.download_file(
        rec, af, str(out), client_factory=lambda r: fake, idle_timeout=0.01)
    assert out.read_bytes() == b'A' * 100 + b'B' * 50
    assert stats.bytes == 150 and stats.reason == 'idle'
    assert 1424 in fake.sent and 1420 in fake.sent

def test_cancel_raises_and_sends_stop(tmp_path):
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    ev = threading.Event(); ev.set()
    fake = FakeClient([])
    with pytest.raises(download.JobCancelled):
        download.download_file(
            rec, af, str(tmp_path / 'x'), stop_event=ev,
            client_factory=lambda r: fake)
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_download.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- Satu koneksi baru per file (Claim ulang di sesi yang sama pernah `Ret=103`).
- Urutan: login → 1424 `Action=Claim` dengan bentuk **persis** seperti
  prototipe:
  `{'Name':'OPPlayBack','SessionID':ref,'OPPlayBack':{'Action':'Claim',
  'Parameter':{'PlayMode':'ByName','FileName':file.name,'StreamType':0,
  'Value':0,'TransMode':'TCP'},'StartTime':file.begin,'EndTime':file.end}}`
  → cek `Ret=100` → 1420 `Action=DownloadStart` dengan bentuk yang sama
  (Parameter + StartTime/EndTime) → baca paket → 1420 `Action=DownloadStop`
  di `finally` (abaikan error). `DownloadStop` menambahkan `Channel` ke
  Parameter.
- Loop: `recv_packet(idle_timeout=5)`. Timeout → `keepalive()`, tambah
  `idle`; bila `idle >= idle_timeout` berhenti. Paket panjang 0 → hitung
  sebagai penanda, lanjut; reset idle hanya saat ada payload.
- Tulis payload langsung ke file (`ab`), jangan menumpuk di RAM.
- Cek `stop_event` tiap paket dan tiap timeout.
- Batas `max_seconds` per file; total per job dicek di `jobs.py`.
- Jangan pernah mencatat `recorder.password`; pesan error hanya host+kanal.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_download.py -q
```

Expected: PASS.

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): unduhan arsip DVRIP dengan keepalive dan pembatalan"
```

---

### Task 5: Mux, keyframe, potong, snapshot, pipe frame

**Files:**

- Create: `modules/cctv/media.py`
- Test: `tests/test_cctv_media.py`

**Interfaces:**

```python
SOURCE_FPS = 16.0
def probe_frames(path: str) -> int
def probe_duration(path: str) -> float
def mux_annexb(paths: list[str], out_mp4: str, fps: float = 16.0) -> None
def keyframe_at_or_before(mp4: str, seconds: float) -> float
def trim_copy(src: str, out: str, start: float, duration: float) -> None
def trim_reencode(src: str, out: str, start: float, duration: float) -> None
def rtsp_url(recorder, channel_number: int) -> str
def snapshot_jpeg(recorder, channel_number: int, out: str, timeout=20) -> bool
def iter_frames(mp4: str, fps: float, size: int, crop: tuple | None):
    """Yield np.uint8 RGB frames berukuran size×size."""
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_media.py
import os, shutil, subprocess
import pytest
from modules.cctv import media

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg tidak ada')

@pytest.fixture()
def clip(tmp_path):
    raw = tmp_path / 'src.h264'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
                    '-i', 'testsrc=size=160x120:rate=16', '-t', '3',
                    '-c:v', 'libx264', '-g', '16', '-f', 'h264', str(raw)],
                   check=True)
    return str(raw)

def test_mux_and_probe(clip, tmp_path):
    out = str(tmp_path / 'o.mp4')
    media.mux_annexb([clip], out)
    assert media.probe_frames(out) == 48
    assert abs(media.probe_duration(out) - 3.0) < 0.2

def test_keyframe_floor(clip, tmp_path):
    out = str(tmp_path / 'o.mp4'); media.mux_annexb([clip], out)
    assert media.keyframe_at_or_before(out, 2.5) == 2.0

def test_trim_copy_is_exact_on_keyframe(clip, tmp_path):
    out = str(tmp_path / 'o.mp4'); media.mux_annexb([clip], out)
    cut = str(tmp_path / 'cut.mp4')
    media.trim_copy(out, cut, 1.0, 1.0)
    assert abs(media.probe_duration(cut) - 1.0) < 0.1

def test_iter_frames(clip, tmp_path):
    out = str(tmp_path / 'o.mp4'); media.mux_annexb([clip], out)
    frames = list(media.iter_frames(out, fps=2, size=64, crop=None))
    assert len(frames) == 6
    assert frames[0].shape == (64, 64, 3)

def test_rtsp_url_encodes_password():
    rec = type('R', (), {'host': 'h', 'user': 'u', 'password': 'p@ss'})()
    url = media.rtsp_url(rec, 20)
    assert 'p%40ss' in url and 'channel=20' in url
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_media.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- `SOURCE_FPS = 16.0` (dari SPS arsip; diverifikasi lewat 9.600 frame /
  600 detik). Jangan memakai `r_frame_rate` mentah (32/1) atau
  `avg_frame_rate` (25/1) dari ffprobe sebagai fps output.
- `mux_annexb`: gabungkan byte tiap file ke `source.h264` sementara, lalu
  `ffmpeg -y -v error -framerate 16 -i source.h264 -c:v copy
  -movflags +faststart out.mp4`. Bila gagal, fallback: mux tiap file ke
  MP4, lalu concat demuxer `-c copy`. **Verifikasi jumlah frame dilakukan
  worker** (Task 9) terhadap `16 × (requested_offset + duration - actual_start)`,
  karena `mux_annexb` tidak tahu rentang yang diminta.
- `keyframe_at_or_before`: `ffprobe -select_streams v:0 -skip_frame nokey
  -show_entries frame=pts_time -of csv=p=0`, pilih nilai terbesar ≤ detik.
  Default 0 bila tidak ada.
- `trim_copy`: `ffmpeg -y -v error -ss <start> -i src -t <duration> -c copy
  -movflags +faststart out`. `start` **wajib** keyframe.
- `trim_reencode`: `-c:v libx264 -crf 20 -preset veryfast -pix_fmt yuv420p`.
- `rtsp_url`: `rtsp://{quote(user)}:{quote(password)}@{host}:554/user=
  {quote(user)}&password={quote(password)}&channel={channel_number}
  &stream=0.sdp?real_stream` (password `@` → `%40`).
- `snapshot_jpeg`: ffmpeg `-rtsp_transport tcp -frames:v 1`; return False
  bila gagal, jangan raise.
- `iter_frames`: satu proses ffmpeg
  `-vf fps=<fps>[,crop=...],scale=<size>:<size>` → `rawvideo rgb24`.
  Baca tepat `size*size*3` byte per frame. Gunakan `spawn`,
  `drain_stderr`, `setup_timeout` dari `modules.transcoder._proc`; bunuh
  proses saat generator ditutup.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_media.py -q
```

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): mux MP4, potong di keyframe, snapshot, dan pipe frame"
```

---

### Task 6: Registry job, antrean, retensi, kuota, hidrasi

**Files:**

- Create: `modules/cctv/jobs.py`
- Test: `tests/test_cctv_jobs.py`

**Interfaces:**

```python
MAX_CONCURRENT = 1
MAX_JOBS = 100

def create_job(base, *, user, role, recorder, channel, channel_title,
               begin, end, mode, zones, filters, runner=None) -> dict
def get_job(job_id) -> dict | None
def list_jobs(user, include_all=False) -> list[dict]
def cancel_job(job_id, user, include_all=False) -> bool
def delete_job(job_id, user, include_all=False) -> bool
def public(job: dict) -> dict
def rehydrate(base) -> None
def cleanup(base, *, now=None) -> None
def dir_size(path: str) -> int
def quota_ok(base, limit_bytes) -> bool
def set_runner(fn) -> None       # untuk tes
```

`job` adalah dict dengan kunci:

```
id user role created_at updated_at status stage progress message
recorder recorder_label channel channel_number channel_title
begin end mode zones filters actual_start coverage files moments metrics
```

`status`: `antre|jalan|selesai|gagal|dibatalkan|terputus`.
`stage`: `antre|cari|unduh|susun|analisis|selesai|gagal`.

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_jobs.py
import json, os
from datetime import datetime, timedelta, timezone
from modules.cctv import jobs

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
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_jobs.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- Registry in-memory `_jobs` + `_lock` + `BoundedSemaphore(1)`.
- Job ID: `YYYYmmdd-HHMMSS-<6 hex>`.
- `meta.json` ditulis atomik (`tmp` + `os.replace`) pada tiap perubahan
  status/stage/progres penting. `created_at`/`updated_at` memakai ISO lokal
  dengan `+07:00` (mis. `2026-11-27T19:00:00+07:00`).
- Worker thread daemon; runner default dari `modules.cctv.worker.run_job`
  (Task 9). `set_runner` untuk tes.
- `public()` membuang path internal dan field non-JSON.
- `rehydrate`: kosongkan `_jobs` lebih dulu, lalu baca semua
  `jobs/*/meta.json`; `status == 'jalan'|'antre'` → ubah `terputus`,
  bersihkan `source.h264`/`frames/`; sisanya masuk registry.
- `cleanup`: hapus folder job yang `created_at` lebih tua dari
  `CCTV_RETENTION_DAYS`; hapus audit lama (dipanggil `audit.cleanup`).
  Default `now` memakai `datetime.now(timezone.utc)` dan `created_at`
  diparse dengan `datetime.fromisoformat` (sadar zona).
- `create_job`: panggil `cleanup(base)` lebih dulu (retensi 7 hari), lalu
  tolak bila `not quota_ok`; tolak bila jumlah job aktif melebihi `MAX_JOBS`
  (hanya entri in-memory, bukan berkas).
- `delete_job`: hanya pemilik atau admin HO; hapus folder.
- Setelah job sukses: hapus `source.h264` dan `frames/`; sisakan MP4,
  thumbnail, `moments.json`.
- Cancel: set `threading.Event` milik job dan status `dibatalkan`; worker
  memeriksa event.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_jobs.py -q
```

Expected: PASS.

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): registry job, antrean, retensi, kuota, dan hidrasi"
```

---

### Task 7: Zona

**Files:**

- Create: `modules/cctv/zones.py`
- Test: `tests/test_cctv_zones.py`

**Interfaces:**

```python
def validate(box: dict) -> tuple[float, float, float, float]
    # (x, y, w, h) ternormalisasi, 0..1, w/h > 0.02
def crop_filter(box, width: int, height: int) -> str
def load(base, recorder: str, channel: int) -> list[dict]
def save(base, recorder: str, channel: int, name: str, box: dict) -> dict
def remove(base, recorder: str, channel: int, zone_id: str) -> bool
```

Berkas: `data/cctv/zones/<recorder>-<channel>.json`:

```json
[{"id": "z1", "name": "Meja Depan", "box": [0.1, 0.2, 0.3, 0.4]}]
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_zones.py
import pytest
from modules.cctv import zones

def test_validate_accepts_and_rejects():
    assert zones.validate({'x': 0.1, 'y': 0.2, 'w': 0.3, 'h': 0.4}) == (0.1, 0.2, 0.3, 0.4)
    with pytest.raises(ValueError):
        zones.validate({'x': -0.1, 'y': 0, 'w': 0.2, 'h': 0.2})
    with pytest.raises(ValueError):
        zones.validate({'x': 0.9, 'y': 0, 'w': 0.2, 'h': 0.2})

def test_crop_filter():
    assert zones.crop_filter((0.1, 0.2, 0.3, 0.4), 960, 1080) == \
        'crop=288:432:96:216'

def test_max_three(tmp_path):
    for i in range(3):
        zones.save(str(tmp_path), 'dvr2', 20, f'z{i}', {'x': 0, 'y': 0, 'w': 1, 'h': 1})
    with pytest.raises(ValueError):
        zones.save(str(tmp_path), 'dvr2', 20, 'z4', {'x': 0, 'y': 0, 'w': 1, 'h': 1})
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_zones.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- Tolak kotak di luar 0–1 atau terlalu kecil (<2% sisi).
- `crop_filter` membulatkan ke integer; bila hasil 0 → minimal 2.
- `save` menolak lebih dari `CCTV_MAX_ZONES` (default 3).
- Nama disanitasi (maks 40 karakter), `id` stabil (`z` + 6 hex).
- Tulis atomik.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_zones.py -q
```

Expected: PASS.

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): zona ternormalisasi dengan batas tiga per kanal"
```

---

### Task 8: Deteksi dan analisis

**Files:**

- Create: `modules/cctv/analysis.py`, `modules/cctv/models/fetch.sh`,
  `modules/cctv/models/README.md`, `modules/cctv/models/APACHE-2.0.txt`
- Modify: `.gitignore`
- Test: `tests/test_cctv_analysis.py`

**Interfaces:**

```python
DEFAULT_MODEL = os.path.join(os.path.dirname(__file__), 'models',
                             'tiny-yolov3-11.onnx')
PERSON = 0
VEHICLES = frozenset({1, 2, 3, 5, 7})
CLASS_NAMES = {0: 'orang', 1: 'sepeda', 2: 'mobil', 3: 'motor',
               5: 'bus', 7: 'truk'}

@dataclass(frozen=True)
class Detection:
    label: str
    cls: int
    score: float
    box: tuple[float, float, float, float]   # x1,y1,x2,y2 piksel frame

class Detector:
    def __init__(self, model_path, size=256, conf=0.35)
    def detect(self, frame_rgb, crop=None) -> list[Detection]

def _decode(boxes, scores, classes, size, crop, conf) -> list[Detection]
def motion_intervals(frames, fps, *, threshold=8.0, min_ratio=0.01,
                     pad=1.0, gap=1.0) -> list[tuple[float, float]]
def region_change(before, after, *, threshold=12.0, min_ratio=0.02) -> dict
def merge_moments(items, *, gap=5.0) -> list[dict]
def analyze_video(mp4, *, zones, filters, detector, motion_fps=4.0,
                  detect_fps=2.0, progress_cb=None, stop_event=None) -> list[dict]
```

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_analysis.py
import os
import numpy as np
import pytest
from modules.cctv import analysis

MODEL = os.path.join(os.path.dirname(__file__), '..', 'modules', 'cctv',
                     'models', 'tiny-yolov3-11.onnx')

def test_decode_output_scales_box():
    boxes = np.array([[[10., 20., 30., 40.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    scores[0, 0, 0] = 0.9
    classes = np.array([[[0, 0, 0]]], dtype=np.int32)
    det = analysis._decode(boxes, scores, classes, 256, (0, 0, 256, 256), 0.35)
    assert det[0].label == 'orang'
    assert det[0].box == (20.0, 10.0, 40.0, 30.0)   # x1,y1,x2,y2

def test_decode_rejects_low_score():
    boxes = np.array([[[1., 1., 2., 2.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    classes = np.array([[[0, 0, 0]]], dtype=np.int32)
    assert analysis._decode(boxes, scores, classes, 256, (0, 0, 256, 256), 0.35) == []

def test_motion_intervals_merges():
    dark = [np.zeros((40, 40, 3), np.uint8) for _ in range(5)]
    bright = [np.full((40, 40, 3), 255, np.uint8) for _ in range(5)]
    spans = analysis.motion_intervals(dark + bright + dark, fps=1, pad=0)
    assert spans and spans[0][0] <= 5 <= spans[0][1]

def test_merge_moments():
    items = [{'start': 10, 'end': 11, 'label': 'orang', 'score': .9},
             {'start': 13, 'end': 14, 'label': 'orang', 'score': .8}]
    merged = analysis.merge_moments(items, gap=5)
    assert len(merged) == 1 and merged[0]['start'] == 10 and merged[0]['end'] == 14

@pytest.mark.skipif(not os.path.isfile(MODEL), reason='model belum diunduh')
def test_model_smoke():
    frame = np.zeros((256, 256, 3), np.uint8)
    det = analysis.Detector(MODEL).detect(frame)
    assert isinstance(det, list)
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_analysis.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- `models/fetch.sh` mengunduh dengan `curl -fL` (ikuti redirect GitHub)
  `https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/tiny-yolov3/model/tiny-yolov3-11.onnx`
  ke `models/tiny-yolov3-11.onnx`, verifikasi sha256
  `f715cc2d99740d22d312777e20d9de2b2ecdc250155be8fd3752ce7e8b823521`.
  `.gitignore` menambahkan `modules/cctv/models/*.onnx`.
- `Detector`: `onnxruntime.InferenceSession(model_path,
  providers=['CPUExecutionProvider'])`.
- `detect` menerima frame yang **sudah** berupa crop dari `iter_frames`.
  `crop` (x, y, w, h) hanya dipakai untuk memetakan kotak kembali ke koordinat
  sumber; jangan crop ulang. Langkah:
  1. `PIL.Image.fromarray(...).resize((size, size), BILINEAR)`;
  2. `float32 / 255.0`, transpose HWC→CHW, tambah batch;
  3. feed `{'input_1': x, 'image_shape': np.array([[size, size]],
     dtype=np.float32)}`;
  4. `_decode(boxes, scores, classes, size, crop, conf)`.
- `_decode` (sudah terverifikasi):
  - `classes[0, i]` = `[batch, class, box_index]`;
  - `score = scores[0, cls, idx]`;
  - `y1,x1,y2,x2 = boxes[0, idx]`;
  - bila `crop` diberi, skala `x * crop_w / size + crop_x`,
    `y * crop_h / size + crop_y`; bila `crop is None`, skala dengan
    `size/size` (kotak dalam piksel model);
  - filter `cls in {0,1,2,3,5,7}` dan `score >= conf`.
- `filters` yang didukung fase 1: `person`, `vehicle`, `region_change`.
  `person` mencakup kelas 0; `vehicle` kelas 1,2,3,5,7; `region_change`
  memakai `region_change()` dan tidak memerlukan detektor.
- `motion_intervals`: frame diperkecil ke 160×120, grayscale; selisih
  absolut terhadap latar berjalan (`bg = 0.95*bg + 0.05*frame`); rasio
  piksel > ambang; gabungkan celah < `gap`, tambah `pad`.
- `region_change`: rata-rata frame awal vs akhir dalam zona; hitung rasio
  piksel berubah; `changed = ratio >= min_ratio`; kembalikan `ratio`,
  `changed`, dan dua thumbnail (numpy).
- `analyze_video`:
  - satu pipe per zona; tanpa zona → crop `None`;
  - **pass 1**: `iter_frames(mp4, motion_fps, 160, crop)` →
    `motion_intervals` (tanpa model); simpan interval;
  - **pass 2**: `iter_frames(mp4, detect_fps, detect_size, crop)`; hanya saat
    waktu berada di interval kandidat, jalankan `detector.detect` (pipe sudah
    pada `detect_fps`, jadi tidak perlu throttle tambahan); hitung
    `MAX_INFERENCES`; bila tercapai, hentikan dan tandai
    `metrics.truncated = True`;
  - mode perubahan area memakai frame pertama/terakhir yang sudah dilewati
    (tanpa pass tambahan);
  - momen: `{start, end, label, score, zone_id, zone_name, thumb_index}`;
  - thumbnail disimpan sebagai `thumb_<n>.jpg` (Pillow), berisi **potongan
    zona** (bukan seluruh frame) agar area lain tidak ikut tersimpan.
- `merge_moments` menggabungkan momen < 5 detik dan mempertahankan skor
  tertinggi.

**Budget deteksi (harus dicatat di `metrics`):**

| Skenario | Inferensi/jam | Waktu @93 ms | Waktu @150 ms |
|---|---|---|---|
| Gerbang gerak, 30% kandidat | 2.160 | 3,4 mnt | 5,4 mnt |
| Gerbang gerak, 60% kandidat | 4.320 | 6,7 mnt | 10,8 mnt |
| Terburuk, 100% kandidat | 7.200 | 11,2 mnt | 18,0 mnt |

Target normal ≤10 menit/jam. Bila benchmark container >120 ms/frame,
set `CCTV_DETECT_FPS=1` (terburuk 5,6 mnt @93 ms). `CCTV_MAX_INFERENCES=20000`
adalah batas keras (≈2,8 jam pada 2 fps); untuk job ≤60 menit nilainya tidak
memotong analisis normal, hanya melindungi dari loop tak terduga. Bila
terpotong, `metrics.truncated=true` dan UI menampilkan “analisis dipersingkat”.

- [ ] **Step 4: jalankan**

```bash
sh modules/cctv/models/fetch.sh
python3 -m pytest tests/test_cctv_analysis.py -q
```

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): gerbang gerakan, detektor ONNX, dan penggabungan momen"
```

---

### Task 9: Audit, worker, dan REST API

**Files:**

- Create: `modules/cctv/audit.py`, `modules/cctv/worker.py`,
  `modules/cctv/routes.py`
- Modify: `modules/cctv/__init__.py`, `app.py`
- Test: `tests/test_cctv_routes.py`

**Interfaces (API):**

```
GET    /api/cctv/status
GET    /api/cctv/recorders
GET    /api/cctv/channels?recorder=dvr2
GET    /api/cctv/snapshot?recorder=dvr2&channel=20
POST   /api/cctv/search            {recorder, channel, begin, end}
GET    /api/cctv/zones?recorder=dvr2&channel=20
POST   /api/cctv/zones             {recorder, channel, name, box}
DELETE /api/cctv/zones             {recorder, channel, id}
POST   /api/cctv/jobs              {recorder, channel, begin, end, mode,
                                    zones, filters}
GET    /api/cctv/jobs
GET    /api/cctv/jobs/<job_id>
POST   /api/cctv/jobs/<job_id>/cancel
DELETE /api/cctv/jobs/<job_id>
GET    /api/cctv/jobs/<job_id>/download/<path:filename>
GET    /api/cctv/jobs/<job_id>/moment/<int:index>.mp4
```

Respons sukses selalu `{"status": "ok", ...}`; error
`{"status": "error", "msg": "..."}` dengan kode 400/403/404/503.

**Audit**

```python
def record(base, action, *, user, role, ip, **fields) -> None
def cleanup(base, days=90, now=None) -> None
```

Berkas `data/cctv/audit.jsonl`, satu baris JSON per aksi (append).
`cleanup` menulis ulang berkas secara atomik, mempertahankan baris < 90 hari.
Kunci: `ts, user, role, ip, action, recorder, channel, begin, end, job, file`.
Jangan pernah menulis kata sandi.

**Path guard**

```python
def resolve_job_file(base: str, job_id: str, filename: str,
                     allowed: set[str]) -> str | None
```

`filename` harus berupa basename (tanpa `/`, `\\`, atau `..`), ada di
`allowed`, dan `realpath` hasilnya harus berawalan `realpath(job_dir) + os.sep`.

**Worker `run_job(job)`**

1. `cari`: buka `DvrClient`,
   `query_files(channel_index=archive.channel_index(channel), ...)`,
   `plan_download`; simpan plan ke job; audit `cctv.search`.
2. `unduh`: untuk tiap file, `download_file` ke
   `jobs/<id>/src_<n>.h264`; progres 5–45%.
3. `susun`: `mux_annexb` → `full.mp4`; `actual_start =
   keyframe_at_or_before(full, offset)`; durasi output =
   `offset + duration - actual_start`; `trim_copy(full, output,
   actual_start, durasi_output)`; `coverage = probe_frames(output) /
   (16 * durasi_output)`. Simpan `actual_start` dan `coverage`; bila
   `coverage < 0.98`, set `job['message'] = 'cakupan rekaman rendah'` dan
   tetap lanjut. Bila `trim_copy`/ffprobe gagal atau durasi tidak masuk akal,
   ulangi dengan `trim_reencode` pada resolusi sumber. Progres 45–60%.
4. `analisis` (hanya mode `analyze`/`both`): `analyze_video` per zona;
   simpan `moments.json` + thumbnail; progres 60–98%.
5. `selesai`: hapus `src_*.h264`, `full.mp4`, `frames/`; tulis meta final;
   audit `cctv.done`.
6. Error apa pun → `gagal` dengan pesan ramah (tanpa kredensial).

- [ ] **Step 1: tulis tes**

```python
# tests/test_cctv_routes.py
import json
import pytest
from flask import Flask
from modules.cctv import register_cctv_routes, config

def _client(monkeypatch, enabled=True, tmp_path=None):
    if tmp_path is not None:
        monkeypatch.setenv('CCTV_DATA_DIR', str(tmp_path))
    cfg = config.load_config({
        'CCTV_ENABLED': '1' if enabled else '0',
        'CCTV_DVR1_HOST': 'h', 'CCTV_DVR1_USER': 'u', 'CCTV_DVR1_PASS': 'p',
    })
    monkeypatch.setattr(config, 'load_config', lambda env=None: cfg)
    app = Flask(__name__); app.secret_key = 'x'
    register_cctv_routes(app)
    return app.test_client()

def _login(c, role='it_sby', name=None):
    with c.session_transaction() as s:
        s['user_role'] = role; s['user_name'] = name or role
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

def test_download_path_guard(tmp_path):
    from modules.cctv.routes import resolve_job_file
    base = tmp_path / 'cctv'
    job_dir = base / 'jobs' / 'j1'
    job_dir.mkdir(parents=True)
    (job_dir / 'output.mp4').write_bytes(b'x')
    outside = tmp_path / 'secret.txt'; outside.write_text('no')
    allowed = {'output.mp4'}
    assert resolve_job_file(str(base), 'j1', 'output.mp4', allowed)
    assert resolve_job_file(str(base), 'j1', '../secret.txt', allowed) is None
    assert resolve_job_file(str(base), 'j1', '..%2Fsecret.txt', allowed) is None
    assert resolve_job_file(str(base), 'j1', 'secret.txt', allowed) is None

def test_audit_never_writes_password(tmp_path):
    from modules.cctv import audit
    audit.record(str(tmp_path), 'cctv.search', user='it_sby', role='it_sby',
                 ip='127.0.0.1', recorder='dvr2', channel=20,
                 begin='2026-11-27 19:00:00', end='2026-11-27 19:05:00')
    text = (tmp_path / 'audit.jsonl').read_text()
    assert 'it_sby' in text
    assert 'password' not in text.lower()
```

- [ ] **Step 2: jalankan, pastikan gagal**

```bash
python3 -m pytest tests/test_cctv_routes.py -q
```

Expected: FAIL (modul/fungsi belum ada).

- [ ] **Step 3: implementasi**

- Semua route memakai `@cctv_required`.
- **Panggil konfigurasi lewat modul**, bukan import fungsi:
  `from . import config` lalu `config.load_config()` / `config.cctv_allowed()`.
  Ini membuat `monkeypatch.setattr(config, 'load_config', ...)` di tes berlaku.
- Bila `config.load_config().enabled` False → 503 dengan pesan
  “Fitur CCTV belum dikonfigurasi.”
- `register_cctv_routes` memanggil `jobs.rehydrate(base)` dan
  `jobs.cleanup(base)` sekali saat startup, lalu memulai worker queue.
  Gunakan flag modul agar queue thread hanya dibuat sekali meski
  `register_cctv_routes` dipanggil beberapa kali di tes.
- `channels`: cache `data/cctv/cache/channels-<recorder>.json` (TTL 1 jam);
  pada kegagalan DVR, pakai cache lama bila ada, selain itu 502.
- `snapshot`: cache JPEG 30 detik; `send_file`.
- `search`: validasi rentang, buka client, kembalikan segmen (jam mulai–
  selesai, jumlah file, tag `[R]`/`[M]`) + plan (`offset`, `duration`,
  `gaps`), tanpa mengunduh. Jangan tampilkan `FileLength` (tidak akurat).
- `jobs`: panggil `jobs.create_job`; `runner` default `worker.run_job`.
- `download`: ambil job, cek pemilik/admin, lalu `resolve_job_file` dengan
  `allowed = set(job["files"]) | {"output.mp4"}`; 404 bila tidak valid.
- `moment/<n>`: jika `moment_<n>.mp4` belum ada, buat dengan `trim_copy`
  dari `output.mp4` (momen ±10 detik, keyframe-aligned) lalu kirim.
- Audit panggil di search, create job, cancel, delete, download, snapshot.
  `audit.record(base, 'cctv.search', user=..., role=..., ip=request.remote_addr,
  ...)`; jangan pernah mencatat query string mentah atau header otorisasi.
- Jangan mengembalikan `traceback`; log server boleh detail, respons tidak.

- [ ] **Step 4: jalankan**

```bash
python3 -m pytest tests/test_cctv_routes.py -q
```

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): audit, worker pipeline, dan REST API ber-peran"
```

---

### Task 10: Frontend

**Files:**

- Create: `frontend/src/views/CctvView.vue`
- Modify: `frontend/src/router/index.js`,
  `frontend/src/layouts/AppLayout.vue`

- [ ] **Step 1: route dan menu**

Router:

```js
// v2.136.0 — CCTV Surabaya (it_sby + admin HO)
{ path: 'cctv', name: 'cctv',
  component: () => import('../views/CctvView.vue'),
  meta: { title: 'CCTV Surabaya', roles: ['it_sby', 'admin'],
          hoAdminOnly: true } },
```

Guard di `router.beforeEach` memakai aturan bersama
`frontend/src/router/access.js`:

```js
// v2.136.1 — hoAdminOnly hanya mempersempit admin cabang; it_sby lolos
// lewat `roles`. Aturan lama (!auth.isHoAdmin) mengunci it_sby.
if (!canAccessMeta(to.meta, auth)) {
  return { name: 'forbidden' }
}
```

Menu di grup **Perkakas IT**:

```js
{ label: 'CCTV Surabaya', path: '/cctv', icon: '🎥',
  roles: ['it_sby', 'admin'], hoAdminOnly: true },
```

`canSee` memakai `canAccessMeta(m, auth)` yang sama; khusus `/access-review`
dan `/logs` tetap memakai aturan `!auth.isHoAdmin` lama.
`auth.isHoAdmin` sudah ada di `stores/auth.js` (memakai `user.is_ho_admin`
bila tersedia, lalu fallback username), jadi tidak perlu getter baru.

Regresi v2.136.1: `frontend/src/router/access.test.js` menguji `it_sby`
boleh, Admin Pusat boleh, Admin Cabang ditolak, dan IT cabang lain ditolak.

- [ ] **Step 2: bangun halaman**

`CctvView.vue` memakai `api` dari `../api` dan komponen yang ada
(`PageHeader`, `EmptyState`, `ConfirmDialog`).

State minimal:

```js
const mode = ref('export')          // export | analyze
const recorders = ref([])
const channels = ref([])
const recorder = ref('')
const channel = ref(null)
const date = ref('')                // YYYY-MM-DD
const start = ref('19:00')
const end = ref('19:05')
const zones = ref([])
const person = ref(true)
const vehicle = ref(false)
const regionChange = ref(false)
const job = ref(null)
const jobs = ref([])
```

Alur:

1. `GET /api/cctv/status` → bila 503 tampilkan pesan.
2. `GET /api/cctv/recorders` → isi pilihan; pilih DVR2 default.
3. `GET /api/cctv/channels?recorder=` → tampilkan `nomor — judul`.
4. `GET /api/cctv/snapshot?...` → kanvas gambar; pointer/touch menggambar
   kotak; simpan zona ke `POST /api/cctv/zones` (maks 3).
5. Tombol **Cek arsip** → `POST /api/cctv/search`; tampilkan segmen dan
   peringatan bila kosong.
6. Tombol **Unduh MP4** / **Analisis** → `POST /api/cctv/jobs`.
7. Polling `GET /api/cctv/jobs/<id>` tiap 2 detik; tampilkan stage+progres;
   tombol Batal.
8. Hasil: daftar momen (`waktu · label · skor · zona`) dengan tombol
   **Putar** (MP4) dan **Unduh** (klip momen); tombol unduh utama.
9. Catatan kompatibilitas WhatsApp: klip ≤ 60 detik, kirim sebagai dokumen.

Detail UI:

- Rentang tanggal/jam digabung menjadi ISO lokal `YYYY-MM-DD HH:MM:SS`.
- Kanvas zona memakai koordinat ternormalisasi; tampilkan kotak bernama.
- Mobile: satu kolom; area gambar `touch-action: none`.
- Istilah Indonesia; jangan tampilkan istilah teknis DVRIP.
- Tampilkan peringatan “klip dapat dimulai hingga 10 detik lebih awal”
  bila `actual_start < begin`.

- [ ] **Step 3: build**

```bash
cd /root/w7/repo
docker build -t bpf-workhub-web:dev .
```

Atau, bila `node_modules` tersedia:

```bash
cd frontend && npm ci && npm run build
```

- [ ] **Step 4: verifikasi manual**

- Login `it_sby` → menu muncul.
- Login `admin` (HO) → menu muncul.
- Login `admin_bdg` → menu tidak muncul; buka `/app/cctv` → halaman
  terlarang.
- Login `it_hu` → tidak muncul.

- [ ] **Step 5: commit**

```bash
git commit -m "feat(cctv): halaman CCTV Surabaya dengan zona dan unduhan"
```

---

### Task 11: Build, dependensi, dan deploy

**Files:**

- Modify: `requirements.txt`, `Dockerfile`, `docker-compose.yml`,
  `.env.example`, `modules/company_identity.py`, `CHANGELOG.md`

- [ ] **Step 1: dependensi**

`requirements.txt`:

```
onnxruntime==1.20.1
```

(numpy 1.26.0 dan Pillow 13.0.0 sudah ada.)

- [ ] **Step 2: Dockerfile**

Setelah `COPY . .` (baris ~59), sebelum tahap akhir:

```dockerfile
RUN sh modules/cctv/models/fetch.sh
```

`fetch.sh` harus idempoten: lewati unduhan bila checksum sudah cocok.
Pastikan `curl` dan `ca-certificates` tersedia (sudah ada di Dockerfile).
`.dockerignore` mengecualikan `*.md`, tetapi `fetch.sh` dan
`APACHE-2.0.txt` tetap ikut; `.onnx` diambil saat build dan tidak di-commit
(`.gitignore`).

- [ ] **Step 3: compose**

Volume:

```yaml
- /srv/bpf-workhub/data/cctv:/app/data/cctv
```

Environment (semua passthrough, default aman):

```yaml
- CCTV_ENABLED=${CCTV_ENABLED:-0}
- CCTV_DVR1_HOST=${CCTV_DVR1_HOST:-}
- CCTV_DVR1_PORT=${CCTV_DVR1_PORT:-34567}
- CCTV_DVR1_USER=${CCTV_DVR1_USER:-}
- CCTV_DVR1_PASS=${CCTV_DVR1_PASS:-}
- CCTV_DVR1_LABEL=${CCTV_DVR1_LABEL:-DVR1}
- CCTV_DVR2_HOST=${CCTV_DVR2_HOST:-}
- CCTV_DVR2_PORT=${CCTV_DVR2_PORT:-34567}
- CCTV_DVR2_USER=${CCTV_DVR2_USER:-}
- CCTV_DVR2_PASS=${CCTV_DVR2_PASS:-}
- CCTV_DVR2_LABEL=${CCTV_DVR2_LABEL:-DVR2}
- CCTV_MAX_WINDOW_MIN=${CCTV_MAX_WINDOW_MIN:-60}
- CCTV_RETENTION_DAYS=${CCTV_RETENTION_DAYS:-7}
- CCTV_QUOTA_GB=${CCTV_QUOTA_GB:-50}
- CCTV_FETCH_IDLE_SECONDS=${CCTV_FETCH_IDLE_SECONDS:-15}
- CCTV_FETCH_MAX_SECONDS=${CCTV_FETCH_MAX_SECONDS:-900}
- CCTV_MAX_ZONES=${CCTV_MAX_ZONES:-3}
- CCTV_MOTION_FPS=${CCTV_MOTION_FPS:-4}
- CCTV_DETECT_FPS=${CCTV_DETECT_FPS:-2}
- CCTV_DETECT_SIZE=${CCTV_DETECT_SIZE:-256}
- CCTV_MAX_INFERENCES=${CCTV_MAX_INFERENCES:-20000}
- CCTV_DETECTOR=${CCTV_DETECTOR:-tiny_yolov3}
```

`.env.example` memuat kunci yang sama dengan nilai kosong dan komentar
“jangan commit kredensial”.

- [ ] **Step 4: versi**

- `modules/company_identity.py`: `'system_version': 'v2.136.0'`.
- `CHANGELOG.md`: entri teratas `## v2.136.0 — ...` yang menyebut fitur
  CCTV, batas 60 menit, akses `it_sby` + admin HO, dan volume
  `/srv/bpf-workhub/data/cctv`.
- Tanpa kenaikan versi, `DEPLOY_GUARD=block` akan menolak request.

- [ ] **Step 5: verifikasi build**

```bash
docker compose config >/dev/null
docker build -t bpf-workhub-web:2.136.0 .
docker run --rm bpf-workhub-web:2.136.0 python3 -c \
  "import onnxruntime, numpy, PIL; print('ok')"
docker run --rm bpf-workhub-web:2.136.0 python3 -m pytest tests/test_cctv_*.py -q
```

- [ ] **Step 6: commit**

```bash
git commit -m "build(cctv): onnxruntime, model terverifikasi, volume, dan v2.136.0"
```

---

### Task 12: Verifikasi hidup (baca-saja) dan penutup

**Prasyarat**: `.env` NAS sudah berisi kredensial; `CCTV_ENABLED=1`; image
baru sudah berjalan.

- [ ] **Step 1: status dan kanal**

```bash
curl -s -b /tmp/cookies http://127.0.0.1:5001/api/cctv/status | python3 -m json.tool
curl -s -b /tmp/cookies 'http://127.0.0.1:5001/api/cctv/channels?recorder=dvr2' | python3 -m json.tool
```

Harapan: dua recorder, 32 kanal DVR2 dengan judul asli (`IT`, `SERVER`,
`KORIDOR MUSHOLLA`, dst.).

- [ ] **Step 2: snapshot**

```bash
curl -s -b /tmp/cookies -o /tmp/cctv-snap.jpg \
  'http://127.0.0.1:5001/api/cctv/snapshot?recorder=dvr2&channel=20'
```

Harapan: JPEG 960×1080 (atau 928×576), bukan HTML error.

- [ ] **Step 3: cari + unduh 10 menit**

Gunakan rentang yang diketahui ada:

- DVR2, kanal fisik 20 (API 1-based `channel=20`, DVRIP 0-based 19),
  27 Nov 2026 19:00–19:10.
- Ulangi pencarian (tanpa unduh) pada DVR1 satu kanal untuk memastikan
  kedua perangkat terjangkau.

Harapan:

- `search` mengembalikan 1 file `[R]`.
- Job `export` selesai < 2 menit.
- `output.mp4`: 9.600 frame, 600 detik, 16 fps, resolusi sumber.
- Unduhan berkas berhasil dari browser/curl.

- [ ] **Step 4: analisis 1 menit**

- Rentang 19:00–19:01, satu zona pada area pintu, filter orang.
- Ulangi dengan filter **perubahan area** pada klip yang sama.
- Harapan: job selesai < 5 menit; `moments.json` valid (boleh kosong bila
  tidak ada orang); tidak ada crash; audit bertambah; tidak ada operasi
  tulis ke pengaturan DVR.

- [ ] **Step 5: keamanan dan retensi**

- `it_hu`, `it_bdg`, `admin_bdg` → 403 di semua endpoint.
- `admin` HO → 200.
- Path traversal `../../etc/passwd` → 400/404.
- `CCTV_ENABLED=0` → 503 dan menu hilang setelah reload.
- Tidak ada kata sandi di `data/cctv/**` dan log container:

```bash
docker exec bpf-workhub-web sh -c \
  'grep -RlF "$CCTV_DVR1_PASS" /app/data/cctv /var/log 2>/dev/null | head'
```

Harapan: kosong. Perintah memakai env container dan hanya mencetak nama
berkas, bukan isi baris, sehingga kata sandi tidak pernah tercetak.

- [ ] **Step 6: regresi**

```bash
docker exec bpf-workhub-web python3 -m pytest tests/ -q
curl -s http://127.0.0.1:5001/api/health
```

Transcoder, PDF Kit, dan menu IT lain tetap berjalan.

- [ ] **Step 7: commit penutup**

```bash
git commit -m "test(cctv): verifikasi hidup baca-saja dan regresi" --allow-empty
git log --oneline -8
```

---

## 4. Definition of Done

- [x] `tests/test_cctv_*.py` hijau, termasuk di dalam container.
  Bukti: 140 tes lokal (CCTV + transcoder + deploy guard + versi) dan 114
  tes di image `bpf-workhub-web:cctv-2.136.1`.
- [x] Dua DVR terbaca; judul kanal asli tampil.
  Bukti: `/api/cctv/channels` mengembalikan 32 kanal untuk DVR1 dan DVR2,
  termasuk `KORIDOR MUSHOLLA`, `RECEPTIONIS 1`, dan `IT`.
- [x] Ekspor 10 menit menghasilkan 9.600 frame / 600 detik / 16 fps.
  Bukti: 9.600 frame / 600 dtk / 16 fps / 928×576 (dvr2 ch20). Job
  `RECEPTIONIS 1` yang unduhannya lambat tetap menghasilkan 9.599 frame /
  599,94 dtk.
- [x] Ekspor 60 menit selesai < 5 menit unduh + mux.
  Bukti: 57.600 frame / 3.600 dtk / 16 fps / 928×576, selesai 69 dtk
  (19:00–20:00, dvr2 ch20, 6 berkas `[R]`).
- [x] Analisis 1 jam selesai ≤ 10 menit pada rekaman normal.
  Bukti: 175 dtk total, 2.138 inferensi, 49 momen, `coverage=1.0`,
  `truncated=false` (19:00–20:00, satu zona, orang + perubahan area).
  Selama job berjalan `/api/health` tetap sehat: p95 15,6 ms, 0 gagal.
- [x] `it_sby` + admin HO boleh; role lain 403.
  Bukti hidup: `it_sby` 200, `admin` 200, `admin_sby` 403, `it_hu` 403.
- [x] Tidak ada kredensial di repo, log, `meta.json`, atau respons.
  Bukti: pencarian nilai `CCTV_DVR1_PASS`/`CCTV_DVR2_PASS` di
  `/app/data/cctv` dan `/var/log` tidak menemukan berkas; tidak ada kunci
  `password` di data CCTV; respons API hanya memuat metadata job.
- [x] Retensi 7 hari dan kuota 50 GB bekerja.
  Bukti: `test_retention` dan `test_quota` di `tests/test_cctv_jobs.py`.
- [x] `v2.136.1` di CHANGELOG dan `IDENTITY_DEFAULTS`.
  Bukti: tujuh titik stamp versi konsisten (`test_version_stamp_guard`).
- [x] Deploy guard tidak menolak setelah rebuild.
  Bukti: `/api/health` → `deploy.state=ok`, `stale=false`,
  `repo_version=running_version=v2.136.1`.
- [x] Rollback: `CCTV_ENABLED=0` atau image sebelumnya.
  Bukti: `test_status_disabled` (503 saat nonaktif); image
  `bpf-workhub-web:cctv-2.136.1` dan tag `latest` tersedia; cadangan
  `.env.bak-cctv-20261201` ada di NAS.

### Bukti verifikasi hidup (1 Desember 2026)

- Ekspor 60 menit: 69 dtk, 57.600 frame; probe kesehatan 1.437 sampel,
  0 gagal, p95 11 ms, maks 322 ms.
- Analisis 60 menit: 175 dtk, 2.138 inferensi; probe kesehatan 562 sampel,
  0 gagal, p95 15,6 ms.
- Deteksi orang tervalidasi pada `RECEPTIONIS 1` 08:00–08:10: 8 momen
  `orang`, skor 0,60–0,95, thumbnail 200 `image/jpeg`. Koridor yang kosong
  memang menghasilkan nol momen orang, bukan kegagalan detektor.
- Thumbnail sebelum/sesudah perubahan area dan unduhan klip momen
  mengembalikan 200 (`image/jpeg` dan `video/mp4`).
- Kanal lambat: unduhan 10 menit `RECEPTIONIS 1` memerlukan ~15 menit
  (masih di bawah `CCTV_FETCH_MAX_SECONDS=900`) tetapi hasilnya lengkap.

### Batasan yang diketahui

- Momen adalah deteksi per bingkai; belum ada pelacakan centroid/ID, jadi
  satu orang yang sama bisa muncul sebagai beberapa momen.
- Detektor berjalan pada 256 px; orang/objek yang sangat kecil atau jauh
  dapat terlewat. Naikkan `CCTV_DETECT_SIZE` bila CPU mencukupi.
- Hanya berkas `[R]` yang dipakai. Celah di awal/akhir arsip tidak diisi;
  `coverage` dan `actual_start`/`lead_seconds` ditampilkan di UI.
- Pengenalan wajah belum termasuk fase ini (fase berikutnya).
- Satu job berat pada satu waktu; antrean menolak job baru bila kuota
  lunak 50 GB terlampaui.
- Throughput per kanal DVR bisa lambat; job tetap bisa dibatalkan dan
  dibatasi oleh `CCTV_FETCH_MAX_SECONDS`.

## 5. Catatan risiko implementasi

- **Waktu unduh bisa lebih lambat dari 31 detik/file** pada jam sibuk.
  Jangan menurunkan `CCTV_FETCH_IDLE_SECONDS` di bawah 15; naikkan bila
  muncul “cakupan rendah” berulang.
- **GOP bisa berbeda per file.** Selalu hitung `actual_start` dengan
  `ffprobe`, jangan asumsikan 10 detik.
- **Model 35 MB diunduh saat build.** Bila registry build tidak punya akses
  GitHub, siapkan mirror internal dan ubah URL di `fetch.sh`, tetap dengan
  checksum yang sama.
- **`onnxruntime` di 4 core** bisa lebih lambat dari benchmark. Ukur di
  container; bila >150 ms/frame @256, turunkan `CCTV_DETECT_FPS` ke 1.
- **Satu job berat.** Jangan menaikkan `MAX_CONCURRENT` di NAS ini.
- **Jangan pernah** memakai `Event:*` sebagai jaminan rekaman kejadian:
  pemindaian 10 jam hanya menemukan `[R]`.
