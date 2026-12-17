# Rencana Implementasi Pengerasan BPF WorkHub P0–P3

Desain: `docs/internal/DESIGN_HARDENING_20261218.md`
Tanggal: 2026-12-18 · Basis: rilis v2.150.0 (commit `5a94de29`, `e1bea24c`)

## Prasyarat dan aturan main

- Repo produksi: `/home/it-ef/bpf-workhub` di NAS (`ssh nas`).
- Jangan menjalankan test suite ke DB produksi. Uji tulis data hanya di
  staging (`docker-compose.staging.yml`, port 5002) atau container uji
  terpisah.
- Jangan mencetak `.env`, secret, atau NIK mentah. Query DB lewat
  `docker exec -i bpf-workhub-web python3 -` dan selalu masking.
- `docker-compose.yml` saat ini berstatus `M` karena perubahan lama. Jangan
  `git add` seluruh file; stage hunk yang relevan saja (`git add -p`).
- Tiap task diakhiri commit kecil dengan pesan `jenis(lingkup): ringkas`.
- Tag rollback dibuat sebelum deploy: `pre-v2.151.0`.

---

# Phase A — Operasional P0 (tanpa rilis aplikasi)

## A1. Image backup dengan GPG

**Files:** `Dockerfile.backup` (baru), `docker-compose.yml` (service `backup`)

1. Buat `Dockerfile.backup`:

```dockerfile
FROM mariadb:10.11
RUN apt-get update \
 && apt-get install -y --no-install-recommends gnupg \
 && rm -rf /var/lib/apt/lists/*
```

2. Ubah service `backup` di `docker-compose.yml`:

```yaml
  backup:
    build:
      context: .
      dockerfile: Dockerfile.backup
    image: bpf-workhub-backup:2.151.0
```

Tambahkan env `BACKUP_GPG_RECIPIENT=${BACKUP_GPG_RECIPIENT:-}` dan
`BACKUP_GPG_HOMEDIR=/backups/.gnupg` (keyring publik di folder backup,
mode 700).

3. Build dan verifikasi:

```sh
ssh nas "cd /home/it-ef/bpf-workhub && docker compose build backup"
ssh nas "docker run --rm --entrypoint gpg bpf-workhub-backup:2.151.0 --version | head -1"
```

Harapan: `gpg (GnuPG) 2.2.x` atau lebih baru.

## A2. Kunci GPG khusus WorkHub

**Files:** `/home/it-ef/.config/bpf-backup/recipient.gpgid` (600, di NAS)

1. Di mesin agen (bukan NAS), buat kunci tanpa passphrase untuk batch:

```sh
gpg --batch --quick-gen-key "BPF WorkHub Backup <bpf-backup@nasbpfsby.duckdns.org>" \
    rsa4096 encr never
gpg --list-keys --with-colons "bpf-backup@nasbpfsby.duckdns.org" | awk -F: '/^fpr/{print $10; exit}'
gpg --armor --export <FPR> > /root/bpf-backup-publik.asc
gpg --armor --export-secret-keys <FPR> > /root/bpf-backup-privat.asc
chmod 600 /root/bpf-backup-privat.asc /root/bpf-backup-publik.asc
```

2. Impor kunci publik ke keyring NAS sebagai user `it-ef`:

```sh
scp /root/bpf-backup-publik.asc nas:/tmp/
ssh nas "gpg --import /tmp/bpf-backup-publik.asc && rm /tmp/bpf-backup-publik.asc"
```

3. Simpan fingerprint:

```sh
ssh nas "mkdir -p ~/.config/bpf-backup && chmod 700 ~/.config/bpf-backup && \
  echo <FPR> > ~/.config/bpf-backup/recipient.gpgid && chmod 600 ~/.config/bpf-backup/recipient.gpgid"
```

4. **Pemilik** memindahkan `/root/bpf-backup-privat.asc` ke penyimpanan
   offline, memverifikasi bisa diimpor di mesin lain, lalu menghapusnya dari
   mesin agen. Jangan taruh di NAS.

## A3. Enkripsi di `backup-db.sh`

**Files:** `scripts/backup-db.sh`, `tests/test_backup_scripts.py` (baru)

1. Tulis test lebih dulu (pytest, tanpa DB): jalankan skrip dengan `sh -n`
   (syntax), dan cek isi skrip memuat pola wajib:
   - `gpg --encrypt --batch --yes --trust-model always --recipient`
   - `--list-packets --list-only` (bukan `--list-packets` saja)
   - `chmod 600` pada hasil
   - pola retensi `bpf_*.sql.gz*`

2. Ubah alur setelah `gzip -f`:

```sh
if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then
  gpg --batch --yes --trust-model always \
      --homedir "${BACKUP_GPG_HOMEDIR:-$HOME/.gnupg}" \
      --recipient "$BACKUP_GPG_RECIPIENT" \
      --output "${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz.gpg" \
      --encrypt "${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz"
  # verifikasi struktur paket TANPA kunci privat
  gpg --batch --list-packets --list-only "${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz.gpg" >/dev/null
  chmod 600 "${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz.gpg"
  rm -f "${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz"
fi
```

Bila `gpg` gagal, **jangan** hapus plaintext dan keluar non-zero.

3. Retensi: ganti `find ... -name 'bpf_*.sql.gz'` menjadi
   `-name 'bpf_*.sql.gz*'`. `last-backup.txt` tetap mencatat nama akhir
   (termasuk `.gpg`).

4. Jalankan test: `python -m pytest tests/test_backup_scripts.py -q`.

## A4. Freshness check untuk file terenkripsi

**Files:** `scripts/backup-freshness-check.sh`, test yang sama

1. Pola file: `bpf_*.sql.gz*`.
2. Integritas:
   - `.gz` → `gzip -t`
   - `.gz.gpg` → `gpg --list-packets --list-only` (exit 0) dan ukuran > 1 KB
3. Pesan gagal menyebut nama file.
4. Verifikasi manual:

```sh
ssh nas "docker exec bpf-workhub-backup /bin/sh /usr/local/bin/backup-freshness-check.sh; echo rc=\$?"
```

## A5. Enkripsi backup lama + permission

**Files:** tidak ada (operasional)

1. Backup dulu DB dan arsip uploads (sudah ada dari 2026-12-18 04:42).
2. Skrip sekali jalan di host, berhenti pada error pertama:

```sh
ssh nas 'set -eu
  R=$(cat ~/.config/bpf-backup/recipient.gpgid)
  chmod 700 /srv/bpf-workhub-backups
  cd /srv/bpf-workhub-backups
  for f in bpf_*.sql.gz bw15-uploads-*.tar.gz; do
    [ -e "$f" ] || continue
    case "$f" in *.gpg) continue;; esac
    gpg --batch --yes --trust-model always --recipient "$R" \
        --output "$f.gpg" --encrypt "$f"
    gpg --batch --list-packets --list-only "$f.gpg" >/dev/null
    chmod 600 "$f.gpg"
    rm -f "$f"
  done
  chmod 600 * 2>/dev/null || true
  ls -l | tail -5'
```

3. Hitung: jumlah `.gpg` harus sama dengan jumlah file sebelumnya (396 + 1
   arsip uploads). Catat di laporan.

## A6. Drill restore manual (bukti bisa dibuka)

1. Ambil satu file `.gpg` terbaru ke mesin agen (yang punya kunci privat).
2. Dekripsi + `gzip -t`, lalu restore ke container MariaDB sementara di
   staging:

```sh
ssh nas "docker run -d --rm --name bpf-restore-drill \
  --network bpf-workhub-staging_default -e MARIADB_ROOT_PASSWORD=drill \
  mariadb:10.11"
# setelah siap:
ssh nas "docker exec -i bpf-restore-drill mariadb -uroot -pdrill -e 'CREATE DATABASE drill'"
ssh nas "gunzip -c /tmp/drill.sql.gz | docker exec -i bpf-restore-drill mariadb -uroot -pdrill drill"
ssh nas "docker exec bpf-restore-drill mariadb -uroot -pdrill -N -e \
  'SELECT COUNT(*) FROM drill.users; SELECT COUNT(*) FROM drill.transactions'"
ssh nas "docker rm -f bpf-restore-drill"
```

Harapan: kedua angka > 0. Catat tanggal, nama file, dan hasil.

## A7. Bersihkan artefak uji di akar `uploads`

**Files:** tidak ada (operasional)

1. Inventaris: `e2e_src_odo1.jpg`, `e2e_src_odo2.jpg`, `e2e_src_struk.jpg`,
   `uji3_2026.tgz`, `uji_fresh_20261113.tgz`, `uji_voucher_20261113.tgz`,
   `backup_bbm_post_fresh_20261113.sql.gz`.
2. Petakan ke DB (semua kolom teks di semua DB `bpf_%`) — pola yang sama
   seperti cleanup BW-15. Target: 0 referensi.
3. Arsipkan ke `/srv/bpf-workhub-backups/uploads-root-cleanup-<stamp>.tar.gz`
   (terenkripsi), verifikasi, lalu hapus dari `uploads`.
4. `backup_bbm_post_fresh_20261113.sql.gz` adalah dump DB di folder publik —
   wajib keluar dari `uploads` walau masih dirujuk (pindahkan ke folder
   backup, bukan hapus).

## A8. Push commit, tag, dan bundle

```sh
ssh nas 'export HOME=/home/it-ef PATH=/home/it-ef/.local/bin:$PATH
  cd /home/it-ef/bpf-workhub
  gh auth switch --user bilidarnanto
  git push origin main
  git tag -a v2.150.0 -m "v2.150.0 — audit keamanan BW-01..BW-14"
  git push origin v2.150.0
  gh auth switch --user bestprofitsurabaya
  git bundle create /srv/bpf-workhub-backups/repo-v2.150.0.bundle --all'
```

Verifikasi: `git ls-remote --tags origin | grep v2.150.0`, bundle
`git bundle verify`.

## A9. Rotasi secret webhook (butuh pemilik)

1. Login sebagai HO/admin, buka Pengaturan Resepsionis, step-up.
2. Klik "Buat secret baru", salin ke Apps Script (`onEdit` push).
3. Uji push dari sheet: baris baru muncul < 10 detik.
4. Cabut secret lama (simpan hanya yang baru).
5. Catat tanggal rotasi di `docs/internal/SECURITY.md` (tanpa nilai secret).

Bila Apps Script belum siap, jadwalkan di luar jam kerja; webhook lama tetap
hidup sampai diganti.

## A10. Monitoring eksternal (butuh akun)

**Files:** `scripts/external_healthcheck.sh` (baru), cron host

1. Buat check di Healthchecks.io: periode 5 menit, grace 10 menit.
2. Skrip:

```sh
#!/bin/sh
set -eu
. /home/it-ef/.config/bpf-workhub-monitor/healthcheck.env
code=$(curl -s -o /dev/null -w '%{http_code}' -m 10 https://127.0.0.1:5001/api/health -k)
[ "$code" = "200" ] || { curl -fsS -m 10 "${HC_URL}/fail" >/dev/null 2>&1 || true; exit 1; }
curl -fsS -m 10 "$HC_URL" >/dev/null
```

3. Cron `*/5 * * * *` user `it-ef`. Uji dengan mematikan container sebentar
   di staging, bukan produksi.

---

# Phase B — Kode P1 (rilis v2.151.0)

## B1. Tolak NIK placeholder

**Files:** `modules/helpers.py`, `tests/test_cv_online_nik.py`,
`tests/test_first_work_nik_placeholder.py` (baru)

1. Test lebih dulu:
   - `normalize_nik('1234567891234567')` → `('', raw)`
   - `normalize_nik('1234567891235456')` → `('', raw)`
   - `normalize_nik('0000000000000000')` → `('', raw)` (sudah)
   - `normalize_nik('3578010203040001')` → 16 digit (lolos)
   - pola berulang: `'1234567812345678'` → ditolak
2. Implementasi di `normalize_nik`:

```python
DUMMY_NIK = frozenset({...8 nilai yang sudah terbukti...})

def _looks_placeholder(digits):
    if len(set(digits)) <= 1:
        return True
    if digits in DUMMY_NIK:
        return True
    for size in (2, 3, 4, 8):
        if len(digits) % size == 0:
            block = digits[:size]
            if block * (len(digits) // size) == digits:
                return True
    return False
```

3. Pastikan pemanggil (`routes_first_work`, `routes_cv_online`,
   impor karyawan) menolak dengan pesan yang jelas dan menyimpan `nik_raw`.
4. `python -m pytest tests/test_cv_online_nik.py tests/test_first_work_nik_placeholder.py -q`

## B2. Token untuk `/uploads` kategori sensitif

**Files:** `modules/signed_urls.py` (baru), `modules/routes_driver.py`,
`frontend/src/**` (hanya bila perlu), `tests/test_uploads_auth.py`

1. Test: tanpa token → 403 untuk `overtime/...`; token kedaluwarsa → 403;
   token sah → 200; kategori lain tidak berubah.
2. Implementasi `sign_path(path, ttl=600)` dan `verify_path(path, token)`.
3. Di `/uploads/<path:filename>`: bila `top in ('overtime','agenda')`,
   wajib `?t=<exp>&s=<sig>`; selain itu perilaku lama.
4. SPA: bungkus URL lewat helper `uploadUrl()` yang memanggil endpoint
   penanda tangan (atau server merender URL bertanda pada respons JSON).
5. Jalankan `pytest tests/test_uploads_auth.py -q` dan `npm test` di
   `frontend/`.

## B3. SSRF: verifikasi peer + redirect manual

**Files:** `modules/routes_overtime.py`, `tests/test_ssrf_guard.py` (baru)

1. Test dengan monkeypatch:
   - resolver mengembalikan IP publik saat validasi, lalu IP privat saat
     connect → harus ditolak (`ValueError`).
   - redirect ke `http://169.254.169.254/` → ditolak.
   - lebih dari 3 redirect → ditolak.
2. Implementasi:
   - `allow_redirects=False`, loop maks 3, tiap `Location` divalidasi ulang.
   - Setelah `requests.get`, ambil `response.raw._connection.sock.getpeername()[0]`
     dan tolak bila bukan IP global.
   - Pertahankan batas ukuran (`max_bytes`) dan timeout.
3. Uji nyata di staging dengan URL Google Sheets asli (harus tetap 200).

## B4. Retensi: laporan backlog

**Files:** `docs/internal/RETENTION_POLICY.md` (tambahan), tidak ada kode
baru bila skrip sudah ada

1. `python3 scripts/first_work_ktp_retention.py --dry-run` di staging →
   catat jumlah.
2. Laporan `applicants` > 730 hari (SELECT count saja).
3. Sampaikan ke pemilik; eksekusi hanya setelah disetujui, dengan
   `retention_actions` terisi.

## B5. Dokumentasi rilis

- `CHANGELOG.md` entri v2.151.0.
- `docs/internal/SECURITY.md`: rotasi secret, backup terenkripsi.
- `docs/internal/BACKUP.md` (baru): prosedur drill manual + lokasi kunci.

## B6. Deploy v2.151.0

1. Bump 7 titik versi (`python scripts/check_version_stamps.py`).
2. Suite penuh di container uji terpisah + DB staging.
3. Build image `bpf-workhub-web:v2.151.0`, tag `pre-v2.151.0` untuk rollback.
4. Smoke staging (`scripts/staging_smoke.sh`), lalu produksi
   `docker compose up -d web`.
5. Verifikasi: `/api/health`, stamp versi, log 0 error, SW cache baru.

---

# Phase C — Pengerasan lanjutan (P2/P3)

## C1. ADR dan runbook

`docs/internal/adr/0001-backup-terenkripsi.md`,
`0002-ssrf-peer-verification.md`, `0003-audit-hash-chain.md`, plus
`docs/internal/INCIDENT_RUNBOOK.md` diperbarui (rollback image, restore
backup).

## C2. Test otorisasi route global + CI

1. Test yang mengimpor `app` dan memeriksa setiap route non-publik punya
   dekorator role/step-up (kecuali daftar putih eksplisit).
2. Jalankan `pytest tests/ -q` di staging.
3. Aktifkan CI pada push (butuh menit GitHub) atau jadwalkan manual
   mingguan.

## C3. Image signing, pin digest, read-only rootfs

1. Pin base image dengan digest di `Dockerfile`.
2. cosign keyless di CI (`id-token: write`), verifikasi di host sebelum
   `docker compose up`.
3. Eksperimen read-only rootfs **hanya di staging**: tambahkan `read_only:
   true` + `tmpfs: /tmp` + volume tulis untuk `uploads`, `data/*`, `logs`;
   jalankan smoke 24 jam.

## C4. Rantai hash audit log

1. Migrasi: `ALTER TABLE activity_logs ADD COLUMN prev_hash VARCHAR(64) NULL,
   ADD COLUMN row_hash VARCHAR(64) NULL` untuk master + tiap cabang.
2. `modules/audit_chain.py`: `append_hash(cursor, row_id)` memakai
   `SELECT row_hash FROM activity_logs ORDER BY id DESC LIMIT 1 FOR UPDATE`.
3. Hook di `log_activity` (dan jalur async) — kegagalan hash tidak
   menggagalkan aksi bisnis, tetapi menulis warning + metrik.
4. `scripts/verify_audit_chain.py` — laporan baris pertama yang putus per DB.
5. Backfill baris lama sebagai `NULL` (dianggap "pra-rantai"), verifikasi
   mulai dari baris pertama ber-hash.

## C5. Test frontend OpsMapView

Perbaiki environment test agar `leaflet` tersedia (mock modul), lalu
`npm test` hijau. Tidak menyentuh produksi.

---

## Urutan eksekusi yang disarankan

1. A1–A6 (backup) — satu blok, karena saling bergantung.
2. A7–A8 (cleanup + push/tag) — cepat, tanpa downtime.
3. A9–A10 (secret + monitoring) — begitu pemilik menyiapkan akun/akses.
4. B1–B6 (satu rilis).
5. C1–C5 (bertahap; C3/C4 boleh ditunda tanpa memblokir).

## Definisi selesai

- Semua backup di `/srv/bpf-workhub-backups` berakhiran `.gpg`, mode 600,
  folder 700; satu drill restore terbukti.
- Tidak ada file uji di akar `uploads`; tidak ada dump SQL di `uploads`.
- Commit + tag `v2.150.0` ada di remote; bundle tersimpan.
- Webhook secret baru aktif dan teruji.
- Healthcheck eksternal melaporkan "up" dan pernah melaporkan "down" saat
  diuji.
- NIK placeholder ditolak oleh test; tidak ada NIK placeholder di DB.
- Rilis v2.151.0 di produksi, rollback teruji.
- ADR/runbook diperbarui.
