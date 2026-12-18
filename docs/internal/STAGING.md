# Staging BPF WorkHub

Lingkungan uji terpisah di NAS yang menjalankan **image kandidat rilis** dengan
**salinan data produksi**. Staging adalah gerbang terakhir sebelum produksi:
yang diuji di sini adalah image yang sama yang nanti dipromosikan.

- Desain: `docs/superpowers/specs/2026-12-16-staging-workhub-design.md`
- Compose: `docker-compose.staging.yml` (project `bpf-workhub-staging`)
- Skrip: `scripts/staging_sync.sh`, `scripts/staging_smoke.sh`

## Batas yang harus dipahami

| Hal | Staging |
|---|---|
| Port | `127.0.0.1:5002` (web), `127.0.0.1:3308` (DB) — **tidak** dibuka ke router |
| Data | salinan sekali jalan dari produksi, bukan replikasi; basi setelah sync |
| Uploads | `/srv/bpf-workhub/uploads` produksi di-bind **read-only** |
| Unggah berkas baru | akan gagal (read-only) — uji unggah tetap di produksi setelah rilis |
| CCTV | `CCTV_ENABLED=0` — staging tidak menyentuh DVR |
| Cron | dimatikan (container hanya menjalankan gunicorn), supaya scraper WP/cleanup tidak punya efek eksternal |
| MFA | memakai salinan `MFA_ENC_KEY` produksi agar akun MFA bisa login |
| Jaringan | hanya network compose staging; tanpa `nextcloud_net` |

Larangan:

- Jangan membuka port 5002/3308 ke router atau reverse proxy publik.
- Jangan menunjuk staging ke DB produksi (`DB_HOST` wajib `db`).
- Jangan menyimpan dump produksi secara permanen; skrip menghapusnya lewat
  `trap`, termasuk saat restore gagal.
- Jangan commit `.env.staging` (sudah di `.gitignore`).

## Akses

Dari komputer Anda, buat terowongan SSH ke NAS:

```bash
ssh -L 5002:127.0.0.1:5002 it-ef@<nas>
```

Lalu buka `http://127.0.0.1:5002/app/`. Tanpa terowongan, staging tidak bisa
diakses dari luar NAS.

## Berkas dan lokasi di NAS

| Item | Lokasi |
|---|---|
| Checkout staging | `/home/it-ef/bpf-workhub-staging-src` (git worktree, branch `chore/staging`) |
| Env staging | `/home/it-ef/bpf-workhub-staging-src/.env.staging` (mode 600) |
| Data tulis staging | `/srv/bpf-workhub-staging/{data/cctv,data/transcoder,data/subsidy_attest,data/news_scraper,apk,gate}` |
| Volume DB staging | `bpf-workhub-staging_db_data` |
| Volume redis staging | `bpf-workhub-staging_redis_data` |

Repo produksi (`/home/it-ef/bpf-workhub`) tetap di `main`; worktree staging
dipakai agar file staging tidak mengubah checkout yang dipakai produksi.

Worktree staging (`chore/staging`) selalu diperbarui ke `main` sebelum uji —
memakai `merge --ff-only` karena `chore/staging` adalah leluhur `main`:

```bash
git -C /home/it-ef/bpf-workhub-staging-src fetch origin
git -C /home/it-ef/bpf-workhub-staging-src merge --ff-only origin/main
```

Pembuatan folder root `/srv/bpf-workhub-staging` butuh sudo sekali, dan
sekaligus membuat semua subfolder bind-mount agar tidak jadi milik root:

```bash
sudo install -d -o it-ef -g it-ef \
  /srv/bpf-workhub-staging \
  /srv/bpf-workhub-staging/data/{cctv,transcoder,subsidy_attest,news_scraper} \
  /srv/bpf-workhub-staging/{apk,gate}
```

Kredensial DB staging **baru** (jangan menyalin `MYSQL_ROOT_PASSWORD` /
`MYSQL_PASSWORD` produksi). Pakai nilai acak hex supaya aman saat di-`source`
di shell:

```bash
openssl rand -hex 24   # sekali untuk MYSQL_ROOT_PASSWORD, sekali untuk MYSQL_PASSWORD
```

Hanya `MFA_ENC_KEY` yang disalin dari produksi (agar akun MFA bisa login).

## Menyalakan staging

Semua perintah dari `/home/it-ef/bpf-workhub-staging-src`:

```bash
# 1. DB + redis
docker compose -p bpf-workhub-staging --env-file .env.staging \
  -f docker-compose.staging.yml up -d db redis

# 2. Tunggu DB sehat
docker inspect -f '{{.State.Health.Status}}' bpf-workhub-staging-db

# 3. Salin data produksi (12 schema bpf_*; ±7 menit, dump 35 MB)
set -a; . ./.env.staging; set +a
bash scripts/staging_sync.sh

# 4. Nyalakan web dengan image kandidat
WEB_IMAGE=bpf-workhub-web:v2.152.0 \
  docker compose -p bpf-workhub-staging --env-file .env.staging \
  -f docker-compose.staging.yml up -d web

# 5. Smoke (cocokkan dengan tag kandidat)
EXPECTED_VERSION=v2.152.0 bash scripts/staging_smoke.sh
```

`staging_smoke.sh` lulus hanya bila `status=ok` (DB sehat, deploy tidak
stale, tanpa kegagalan integritas kritis), `running_version` berformat
`vX.Y.Z` (dan sama dengan `EXPECTED_VERSION` bila diisi), serta `/app/` dan
`/app/app/` HTTP 200. Sejak v2.150.0 `/api/health` publik hanya
`{"status":"ok"}`; versi berjalan diambil dari endpoint publik
`/api/system-config/identity`. Bila sesi admin dipakai dan payload rinci
tersedia, `database=ok` dan `deploy.stale=false` ikut diperiksa. Semua
kegagalan dicetak dalam satu baris, lalu `SMOKE OK — running_version <versi>`.

## Alur rilis (wajib berurutan)

1. **Build kandidat sekali** di NAS:
   `docker build -t bpf-workhub-web:v2.152.0 .`, lalu pastikan tidak ada
   `.env.staging` yang ikut ke image:
   `docker run --rm --entrypoint ls bpf-workhub-web:v2.152.0 -a /app/.env.staging`
   → harus `No such file or directory`.
2. **Uji di staging** dengan tag kandidat (`WEB_IMAGE=bpf-workhub-web:v2.152.0`),
   setelah `staging_sync.sh`.
3. **Smoke + uji manual**: `EXPECTED_VERSION=v2.152.0 bash scripts/staging_smoke.sh`,
   login (termasuk akun MFA), buka halaman yang berubah, lakukan satu aksi tulis
   per modul, cek tidak ada galat konsol.
4. **Tag rollback produksi**:
   `docker tag bpf-workhub-web:latest bpf-workhub-web:pre-v2.152.0`.
5. **Promosikan image yang sama**: `docker tag bpf-workhub-web:v2.152.0
   bpf-workhub-web:latest`, lalu di repo produksi
   `docker compose up -d web` (tanpa `build`).
6. **Health + stamp produksi**:
   `curl -s http://127.0.0.1:5001/api/health`,
   `docker exec -w /app bpf-workhub-web python3 scripts/check_version_stamps.py --with-db`.

## Mematikan dan membersihkan

```bash
# Matikan tanpa menghapus data
docker compose -p bpf-workhub-staging --env-file .env.staging \
  -f docker-compose.staging.yml down

# Hapus total (volume DB + redis staging ikut terhapus)
docker compose -p bpf-workhub-staging --env-file .env.staging \
  -f docker-compose.staging.yml down -v
rm -rf /srv/bpf-workhub-staging   # opsional, butuh sudo untuk root-nya
```

`down -v` tidak pernah menyentuh volume produksi `bpf-workhub_*`.

## Rollback

- **Produksi:** `docker tag bpf-workhub-web:pre-<versi> bpf-workhub-web:latest`
  lalu `docker compose up -d web`.
- **Staging:** `down -v` lalu `up` ulang + `staging_sync.sh`; tidak ada
  pengaruh ke produksi.

## Gangguan yang sering terjadi

| Gejala | Penyebab / tindakan |
|---|---|
| `menolak: container tujuan ...` dari sync | `STAGING_DB_CONTAINER` sama dengan produksi atau bukan pola `bpf-workhub-staging-*`; perbaiki env, jangan dipaksa |
| `SMOKE GAGAL: status=degraded` | health melaporkan degradasi; pesan yang sama juga menyertakan `database=...` dan/atau `deploy.stale=...` — baca seluruh baris untuk tahu penyebabnya |
| `SMOKE GAGAL: database=error` | DB staging belum sehat atau kredensial `.env.staging` salah; cek `docker logs bpf-workhub-staging-db` |
| `SMOKE GAGAL: deploy.stale=true` | `CHANGELOG.md` di worktree tidak cocok dengan image; perbarui checkout staging |
| `SMOKE GAGAL: running_version tidak valid` | health tidak melaporkan versi (deploy status `unknown`); cek bind `CHANGELOG.md` |
| `SMOKE GAGAL: versi ... beda dengan EXPECTED_VERSION` | image yang berjalan bukan kandidat yang dimaksud; cek `WEB_IMAGE` |
| Unggah berkas gagal | normal — uploads produksi read-only |
| Port 5002/3308 sudah dipakai | `ss -ltn \| grep -E ':(5002\|3308)'`; hentikan pemakai lama, jangan ganti ke port publik |
