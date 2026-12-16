# Staging BPF WorkHub Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan stack staging di NAS (web 5002, DB 3308, redis sendiri) berisi salinan data produksi, sebagai gerbang wajib sebelum rilis produksi.

**Architecture:** Compose project terpisah `bpf-workhub-staging` di repo yang sama, memakai image kandidat yang nanti dipromosikan apa adanya ke produksi. Data disegarkan manual lewat skrip dump/restore dari container DB produksi; uploads produksi di-bind read-only.

**Tech Stack:** Docker Compose, MariaDB 10.11, Redis 7, Bash, pytest + PyYAML (sudah ada).

**Spec:** `docs/superpowers/specs/2026-12-16-staging-workhub-design.md`

## Global Constraints

- Semua port staging hanya `127.0.0.1`: web `5002`, DB `3308`; tanpa port publik/router.
- Tidak menyentuh `docker-compose.yml` produksi, container `bpf-workhub-*`, volume `bpf-workhub_*`, atau `/srv/bpf-workhub/*`.
- Tidak ada kredensial di repo; `.env.staging` hanya di NAS.
- Tidak menambah dependensi npm; tes memakai pytest + PyYAML yang sudah terpasang.
- Nama container/volume staging berawalan `bpf-workhub-staging`.
- Semua skrip idempoten dan berhenti sebelum menulis bila penunjuk container produksi.

## Review Focus

- **Salah container:** dump/restore tidak boleh menyentuh `bpf-workhub-db`; skrip menolak bila nama container staging == produksi.
- **Port bertabrakan:** `5002`/`3308` sudah dipakai proses lain → compose gagal; cek sebelum up.
- **Secret bocor:** `.env.staging` tidak boleh ter-commit atau tercetak di log skrip.
- **Uploads read-only:** unggahan dari staging gagal; UI harus menampilkan galat, bukan crash.
- **Disk:** dump sementara harus terhapus walau restore gagal (`trap`).

---

### Task 1: Compose staging + contoh env + tes guard

**Files:**
- Create: `docker-compose.staging.yml`
- Create: `.env.staging.example`
- Test: `tests/test_staging_compose.py`

**Interfaces:**
- Consumes: pola layanan dari `docker-compose.yml` produksi (db/web/redis, healthcheck, logging).
- Produces: nama project `bpf-workhub-staging`, service `web`/`db`/`redis`, image web `bpf-workhub-web:candidate-${WEB_VERSION:-latest}`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
import yaml, pathlib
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
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_staging_compose.py -q`
Expected: FAIL karena `docker-compose.staging.yml` belum ada.

- [ ] **Step 3: Tulis `docker-compose.staging.yml`**

Layanan `web` meniru env produksi tetapi: `DB_HOST=db`, `DEPLOY_GUARD=off`,
`SESSION_COOKIE_SECURE=false`, `REDIS_URL=redis://redis:6379/0`, image
`${WEB_IMAGE:-bpf-workhub-web:latest}`, port `127.0.0.1:5002:5000`, uploads
produksi `:ro`, dan folder tulis staging:

```yaml
    volumes:
      - /srv/bpf-workhub/uploads:/app/uploads:ro
      - /srv/bpf-workhub-staging/data/cctv:/app/data/cctv
      - /srv/bpf-workhub-staging/data/transcoder:/app/data/transcoder
      - /srv/bpf-workhub-staging/data/subsidy_attest:/app/data/subsidy_attest
      - /srv/bpf-workhub-staging/apk:/app/data/apk
      - /srv/bpf-workhub-staging/data/news_scraper:/app/data/news_scraper
      - /srv/bpf-workhub-staging/gate:/app/subsidy_gate
      - ./mobile:/app/mobile:ro
      - ./fonts:/app/fonts:ro
      - ./CHANGELOG.md:/app/deploy/CHANGELOG.md:ro
```

Layanan `db`: `mariadb:10.11`, `container_name: bpf-workhub-staging-db`,
`127.0.0.1:3308:3306`, env `${MYSQL_ROOT_PASSWORD}`, `${MYSQL_DATABASE:-bpf_asset_system}`,
`${MYSQL_USER:-bpf_user}`, `${MYSQL_PASSWORD}`, volume
`db_data` bernama `bpf-workhub-staging_db_data`, healthcheck
`mysqladmin ping` pola produksi.

Layanan `redis`: `redis:7-alpine`, `container_name: bpf-workhub-staging-redis`,
volume `bpf-workhub-staging_redis_data`, tanpa port host.

Semua layanan memakai `mem_limit` (web 1536m, db 2g, redis 128m), logging
json-file 20m×3, `restart: unless-stopped`, network `default` saja.

- [ ] **Step 4: Tulis `.env.staging.example`**

Kunci wajib: `MYSQL_ROOT_PASSWORD=`, `MYSQL_PASSWORD=`, `SECRET_KEY=`,
`MFA_ENC_KEY=`, `DB_NAME=bpf_asset_system`, `DB_USER=bpf_user`,
`WEB_IMAGE=bpf-workhub-web:latest`, `DEPLOY_GUARD=off`,
`SESSION_COOKIE_SECURE=false`. Beri komentar bahwa berkas asli hanya di NAS.

- [ ] **Step 5: Jalankan tes + validasi compose**

Run: `python3 -m pytest tests/test_staging_compose.py -q`
Expected: 6 passed.

Run: `docker compose -p bpf-workhub-staging -f docker-compose.staging.yml config -q`
Expected: exit 0 (butuh `.env.staging` sementara; boleh `--env-file .env.staging.example`).

- [ ] **Step 6: Commit**

```bash
git add docker-compose.staging.yml .env.staging.example tests/test_staging_compose.py
git commit -m "feat(staging): compose stack staging terpisah di localhost"
```

---

### Task 2: Skrip sinkronisasi DB produksi → staging

**Files:**
- Create: `scripts/staging_sync.sh`
- Test: `tests/test_staging_sync_script.py`

**Interfaces:**
- Consumes: container `bpf-workhub-db` (sumber), `bpf-workhub-staging-db` (tujuan), env `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, `DB_USER`.
- Produces: 12 schema `bpf_*` identik + user aplikasi dengan grant `ALL` pada `bpf_asset_system.*` dan `bpf_%.*`.

- [ ] **Step 1: Tulis tes perilaku guard + isi skrip**

```python
import os, subprocess, pathlib
SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/staging_sync.sh'

def test_tolak_bila_target_sama_dengan_produksi():
    env = dict(os.environ, PROD_DB_CONTAINER='bpf-workhub-db',
               STAGING_DB_CONTAINER='bpf-workhub-db')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    assert r.returncode != 0
    assert 'menolak' in (r.stdout + r.stderr).lower()

def test_dump_single_transaction_dan_trap_cleanup():
    s = SCRIPT.read_text()
    assert '--single-transaction' in s
    assert 'trap ' in s and 'rm -f' in s
    assert 'docker exec -i' in s
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_staging_sync_script.py -q`
Expected: FAIL karena skrip belum ada.

- [ ] **Step 3: Tulis `scripts/staging_sync.sh`**

Alur:
1. `set -euo pipefail`; baca `PROD_DB_CONTAINER` (default `bpf-workhub-db`),
   `STAGING_DB_CONTAINER` (default `bpf-workhub-staging-db`), kredensial dari
   env; bila keduanya sama → cetak "menolak: container tujuan sama dengan
   produksi" dan `exit 2`.
2. Ambil daftar schema: `SELECT schema_name FROM information_schema.schemata
   WHERE schema_name LIKE 'bpf%'` lewat `docker exec` ke container sumber.
3. `dump=$(mktemp)`; `trap 'rm -f "$dump"' EXIT`; `mysqldump --single-transaction
   --routines --triggers --databases <schemas> > "$dump"` di container sumber.
4. Kosongkan schema tujuan (`DROP DATABASE IF EXISTS` per schema) lalu restore
   `mysql < "$dump"` di container tujuan.
5. Buat `CREATE USER IF NOT EXISTS` + `GRANT ALL PRIVILEGES ON
   bpf_asset_system.*` dan `` bpf\_%.* ``; `FLUSH PRIVILEGES`.
6. Cetak jumlah schema dan ukuran dump; jangan pernah mencetak password.

- [ ] **Step 4: Jalankan tes**

Run: `python3 -m pytest tests/test_staging_sync_script.py -q`
Expected: 2 passed.

- [ ] **Step 5: Uji kering di NAS (belum menulis)**

Run: `PROD_DB_CONTAINER=bpf-workhub-db STAGING_DB_CONTAINER=bpf-workhub-db bash scripts/staging_sync.sh`
Expected: exit 2, pesan menolak, tidak ada container yang disentuh.

- [ ] **Step 6: Commit**

```bash
git add scripts/staging_sync.sh tests/test_staging_sync_script.py
git commit -m "feat(staging): sinkronisasi DB produksi ke staging dengan guard"
```

---

### Task 3: Skrip smoke staging

**Files:**
- Create: `scripts/staging_smoke.sh`
- Test: `tests/test_staging_smoke_script.py`

**Interfaces:**
- Consumes: `BASE_URL` (default `http://127.0.0.1:5002`), endpoint `/api/health`, `/app/`, `/app/app/`.
- Produces: exit 0 hanya bila `status=ok`, `database=ok`, `deploy.stale=false`, dan kedua halaman 200; mencetak `running_version`.

- [ ] **Step 1: Tulis tes dengan server palsu**

```python
import http.server, json, os, subprocess, threading, pathlib, functools
SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/staging_smoke.sh'

class H(http.server.BaseHTTPRequestHandler):
    body = b'{"status":"ok","checks":{"database":"ok","deploy":{"stale":false,"running_version":"v9.9.9"}}}'
    def do_GET(self):
        if self.path.startswith('/api/health'):
            self.send_response(200); self.end_headers(); self.wfile.write(self.body)
        else:
            self.send_response(200); self.end_headers(); self.wfile.write(b'<html></html>')
    def log_message(self, *a): pass

def _serve(handler):
    srv = http.server.HTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def test_smoke_lulus_untuk_health_sehat():
    srv = _serve(H)
    env = dict(os.environ, BASE_URL=f'http://127.0.0.1:{srv.server_port}')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    srv.shutdown()
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'v9.9.9' in r.stdout

def test_smoke_gagal_saat_db_degraded():
    class Bad(H):
        body = b'{"status":"degraded","checks":{"database":"down","deploy":{"stale":true}}}'
    srv = _serve(Bad)
    env = dict(os.environ, BASE_URL=f'http://127.0.0.1:{srv.server_port}')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    srv.shutdown()
    assert r.returncode != 0
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_staging_smoke_script.py -q`
Expected: FAIL karena skrip belum ada.

- [ ] **Step 3: Tulis `scripts/staging_smoke.sh`**

`curl -fsS "$BASE_URL/api/health"` → pipa ke `python3 -c` yang memeriksa tiga
nilai dan mencetak `running_version`; lalu `curl -o /dev/null -w '%{http_code}'`
untuk `/app/` dan `/app/app/` harus `200`. Cetak ringkasan `SMOKE OK` atau
`SMOKE GAGAL: <alasan>` dan exit sesuai.

- [ ] **Step 4: Jalankan tes**

Run: `python3 -m pytest tests/test_staging_smoke_script.py -q`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add scripts/staging_smoke.sh tests/test_staging_smoke_script.py
git commit -m "feat(staging): smoke test health dan halaman SPA"
```

---

### Task 4: Jalankan staging di NAS dan verifikasi isolasi

**Files:**
- Modify (di NAS, tidak di repo): `/home/it-ef/bpf-workhub/.env.staging`
- Create (di NAS): `/srv/bpf-workhub-staging/{data/cctv,data/transcoder,data/subsidy_attest,apk,data/news_scraper,gate}`

**Interfaces:**
- Consumes: Task 1–3, `.env` produksi untuk `MYSQL_PASSWORD`, `SECRET_KEY`, `MFA_ENC_KEY`.
- Produces: staging `http://127.0.0.1:5002` sehat, versi = image yang diuji.

- [ ] **Step 1: Siapkan env + folder di NAS**

Salin `.env.staging.example` → `.env.staging`, isi dari `.env` produksi
(`MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, `SECRET_KEY` staging baru,
`MFA_ENC_KEY` salinan produksi). `chmod 600`. Buat folder `/srv/bpf-workhub-staging/...`.

- [ ] **Step 2: Naikkan db + redis, sinkronkan data**

Run: `docker compose -p bpf-workhub-staging -f docker-compose.staging.yml up -d db redis`
Run: `bash scripts/staging_sync.sh`
Expected: "restore selesai: 12 schema" dan user `bpf_user` punya grant.

- [ ] **Step 3: Naikkan web dengan image kandidat**

Run: `WEB_IMAGE=bpf-workhub-web:latest docker compose -p bpf-workhub-staging -f docker-compose.staging.yml up -d web`
Run: `bash scripts/staging_smoke.sh`
Expected: `SMOKE OK` + `running_version v2.147.0`.

- [ ] **Step 4: Buktikan isolasi**

Run di staging: `docker exec bpf-workhub-staging-db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" bpf_asset_system -e "CREATE TABLE IF NOT EXISTS staging_probe (id INT)"'`
Lalu di produksi: `docker exec bpf-workhub-db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" bpf_asset_system -e "SHOW TABLES LIKE \"staging_probe\""'`
Expected: tabel ada di staging, **kosong** di produksi.
Lalu staging: `DROP TABLE staging_probe`.

- [ ] **Step 5: Pastikan produksi tidak berubah**

Run: `curl -s http://127.0.0.1:5001/api/health` (di NAS)
Expected: `running_version v2.147.0`, `stale:false` — sama seperti sebelum uji.

- [ ] **Step 6: Catat hasil di ledger**

Tulis di `.superpowers/sdd/2026-12-16-staging/progress.md` (buat bila belum ada):
waktu sync, jumlah schema, versi image, hasil smoke, bukti isolasi.

- [ ] **Step 7: Commit perubahan repo (docs saja)**

```bash
git add docs/superpowers/plans/2026-12-16-staging-workhub.md
git commit -m "docs(staging): rencana implementasi staging"
```

---

### Task 5: Runbook staging + tautan deploy

**Files:**
- Create: `docs/internal/STAGING.md`
- Modify: `docs/internal/DEPLOYMENT.md` (tambah satu paragraf + tautan)
- Modify: `docs/internal/UI_REDESIGN.md` (satu baris: staging jadi gerbang Batch 2)

**Interfaces:**
- Consumes: Task 1–4.
- Produces: prosedur yang bisa dijalankan orang lain tanpa membaca plan.

- [ ] **Step 1: Tulis `docs/internal/STAGING.md`**

Isi: tujuan, port + SSH tunnel (`ssh -L 5002:127.0.0.1:5002`), perintah sync,
up/down, smoke, alur promosi image (build kandidat → staging → tag rollback →
up produksi tanpa build), batas (uploads read-only, data basi), dan larangan
(port publik, memakai DB produksi).

- [ ] **Step 2: Tautkan dari `DEPLOYMENT.md` dan `UI_REDESIGN.md`**

Satu paragraf di `DEPLOYMENT.md`: "Setiap rilis wajib lulus staging lebih
dulu — lihat STAGING.md". Satu baris di `UI_REDESIGN.md` §10.

- [ ] **Step 3: Verifikasi dokumen**

Run: `grep -n "STAGING.md" docs/internal/DEPLOYMENT.md docs/internal/UI_REDESIGN.md`
Expected: dua baris ditemukan; tidak ada placeholder `TBD`.

- [ ] **Step 4: Commit**

```bash
git add docs/internal/STAGING.md docs/internal/DEPLOYMENT.md docs/internal/UI_REDESIGN.md
git commit -m "docs(staging): runbook dan gerbang rilis"
```

---

## Self-Review

- **Cakupan spec:** tujuan (Task 1–4), non-goal (port lokal, tanpa sinkron real-time), keputusan A (Task 1), arsitektur (Task 1), sinkronisasi (Task 2), alur rilis + rollback (Task 5 runbook), risiko (Review Focus), verifikasi selesai (Task 4).
- **Langkah:** setiap langkah punya perintah + hasil yang bisa dicek; tidak ada "TBD".
- **Konsistensi nama:** `bpf-workhub-staging-web/-db/-redis`, volume `bpf-workhub-staging_db_data`, skrip `staging_sync.sh`/`staging_smoke.sh`, env `WEB_IMAGE`, `BASE_URL` dipakai konsisten.
- **Review Focus:** guard container (Task 2 tes), port (Task 1 tes), secret (Task 5 larangan + `.env.staging.example` tanpa nilai), uploads ro (Task 1 tes), disk (Task 2 `trap`).
- **Proporsi:** 5 task, 3 tes baru; tanpa menyalin seluruh isi compose.
