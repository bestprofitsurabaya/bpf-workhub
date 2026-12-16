# Staging BPF WorkHub — desain

Tanggal: 16 Desember 2026
Status: menunggu persetujuan
Terkait: Batch 2 UI (aset & operasional), rilis v2.147.0

## Tujuan

Menyediakan lingkungan staging di NAS yang menjalankan **image yang sama**
dengan kandidat rilis, memakai **salinan data produksi**, sehingga Batch 2
dan rilis berikutnya diuji (termasuk login dan aksi tulis) sebelum produksi
disentuh.

## Non-goal

- Bukan staging yang selalu hidup atau tersinkron real-time; data disegarkan
  manual sebelum uji.
- Bukan lingkungan publik: hanya `127.0.0.1` di NAS, diakses lewat SSH tunnel.
- Tidak menggantikan tes unit/e2e lokal; staging adalah gerbang terakhir.

## Keputusan

Pendekatan **A — stack staging penuh** (dipilih pengguna 16 Des 2026):
container terpisah, DB hasil dump produksi, redis sendiri, uploads read-only.

Alternatif yang ditolak: menunjuk DB produksi dengan user read-only (login dan
aksi tulis tidak teruji, risiko salah tulis), dan tanpa staging (verifikasi
lokal saja, tidak menguji jalur nyata).

## Arsitektur

Project compose terpisah `bpf-workhub-staging`, file
`docker-compose.staging.yml` di repo:

| Layanan | Detail |
|---|---|
| `web` | image `bpf-workhub-web:candidate-<versi>`; `127.0.0.1:5002:5000`; `DEPLOY_GUARD=off`; `SESSION_COOKIE_SECURE=false`; `DB_HOST=db`; uploads produksi di-bind **read-only** |
| `db` | `mariadb:10.11`; `127.0.0.1:3308:3306`; volume `bpf-workhub-staging_db_data` |
| `redis` | `redis:7`; tanpa port host |

- Direktori data yang ditulis aplikasi (CCTV, transcoder, subsidy attest, APK,
  news scraper, gate OTP) memakai folder staging di
  `/srv/bpf-workhub-staging/`, bukan folder produksi. Bind read-only
  (`mobile/`, `fonts/`, `CHANGELOG.md`) mengikuti compose produksi.
- `uploads` produksi (444 MB) di-bind `:ro`; unggahan baru dari staging akan
  gagal dengan pesan galat — batas yang diterima untuk uji UI.
- `.env.staging` disimpan di NAS (tidak di-commit), berisi kredensial DB
  staging, `SECRET_KEY` staging, dan salinan `MFA_ENC_KEY` produksi agar akun
  MFA bisa login.
- `CHANGELOG.md` staging di-bind dari repo staging agar guard versi konsisten
  (guard sendiri dimatikan).

## Sinkronisasi data

Skrip `scripts/staging_sync.sh` (dijalankan di NAS):

1. `mysqldump --single-transaction --databases` untuk 12 schema `bpf_*`
   (master + 11 cabang) dari container produksi ke file sementara di NAS.
2. Restore ke container DB staging; buat user aplikasi staging dengan grant
   `ALL` pada `bpf_asset_system.*` dan `bpf_%.*` (meniru produksi).
3. Hapus file dump setelah restore berhasil.

Data staging adalah **salinan**; jangan dibagikan, dan dump tidak disimpan
permanen. Refresh dilakukan tepat sebelum uji rilis.

## Alur rilis

1. Build kandidat sekali: `docker build -t bpf-workhub-web:candidate-<versi> .`
2. `docker compose -p bpf-workhub-staging -f docker-compose.staging.yml up -d`
   (image kandidat).
3. Smoke staging: `/api/health`, login admin, buka halaman yang berubah,
   lakukan satu aksi tulis per modul, cek tidak ada request ke DB produksi.
4. Tag rollback produksi: `docker tag bpf-workhub-web:latest
   bpf-workhub-web:pre-<versi>`.
5. Tag image kandidat sebagai `latest`, jalankan compose produksi `up -d web`
   **tanpa build ulang** → image yang diuji identik dengan yang dirilis.
6. Health + stamp produksi; staging boleh dimatikan
   (`docker compose -p bpf-workhub-staging ... down`) setelah rilis stabil.

## Rollback

- Produksi: image `bpf-workhub-web:pre-<versi>` + `up -d web`.
- Staging: `down -v` menghapus volume staging; tidak memengaruhi produksi.

## Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Salah tunjuk DB produksi | Nama project/container berbeda; `.env.staging` terpisah; cek `DB_HOST=db` dan port 3308 |
| Data produksi bocor | Bind localhost + SSH tunnel; dump dihapus; staging tidak dipublikasikan |
| Unggahan gagal karena `:ro` | Diterima; uji unggah dilakukan di produksi setelah rilis |
| MFA tidak bisa login | `MFA_ENC_KEY` disalin dari produksi |
| Disk penuh | Volume DB staging ±150 MB; matikan dan `down -v` setelah uji |

## Verifikasi selesai

- `docker compose -p bpf-workhub-staging ps` → web healthy, db healthy.
- `/api/health` staging → `status ok`, `database ok`, versi kandidat.
- Login admin berhasil; satu halaman baru terbuka tanpa galat konsol.
- Satu aksi tulis (mis. setujui klaim) tercatat di DB staging, bukan produksi.
- Produksi tetap `running_version v2.147.0` selama uji staging.

## Yang diserahkan ke pelaksana

- Penamaan skrip dan lokasi `.env.staging` di NAS.
- Isi `docker-compose.staging.yml` (healthcheck, logging, mem_limit) mengikuti
  pola compose produksi.
- Urutan perintah smoke yang dicatat di dokumentasi rilis.
