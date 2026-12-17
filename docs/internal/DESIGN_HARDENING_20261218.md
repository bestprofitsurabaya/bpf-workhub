# Desain Pengerasan BPF WorkHub P0–P3

Status: draf untuk direview · 2026-12-18
Konteks: tindak lanjut audit keamanan 2026-12-17 (rilis v2.150.0) dan
pembersihan BW-15. Program ini **bukan** perbaikan bug yang sedang terbuka;
ini pengurangan risiko sisa (residual risk).

## 1. Tujuan

1. Backup tidak lagi menyimpan PII dalam bentuk terbuka.
2. Rahasia yang pernah berpotensi terbaca diganti.
3. Kegagalan total (server mati) terdeteksi dari luar.
4. Data pribadi tidak masuk lagi sebagai placeholder dan tidak disimpan
   melebihi kebijakan.
5. Tautan berkas sensitif berumur pendek; SSRF tidak bisa diakali DNS
   rebinding.
6. Jejak audit dapat dibuktikan tidak diubah.
7. Rilis punya gerbang uji yang berjalan otomatis, bukan ingatan manusia.

## 2. Non-goals

- Bukan redesign UI/alur kerja pengguna.
- Bukan migrasi database atau perubahan skema besar.
- ClamAV/antivirus upload: **ditunda** — RAM host 3,6 GB, signature ClamAV
  > 1 GB. Pengganti sementara: validasi magic byte + re-encode gambar yang
  sudah ada.
- Read-only root filesystem: eksperimen staging, bukan target produksi
  sampai terbukti aman dengan cron/scraper/transcoder.

## 3. Batasan

- Satu host, RAM 3,6 GB, swap hampir penuh. Satu proses berat pada satu waktu.
- Kunci privat backup **tidak boleh** berada di NAS (aturan yang sama dengan
  EUDR). Konsekuensinya drill restore otomatis tidak bisa dilakukan di NAS.
- Repo privat; GitHub Actions belum pernah jalan (butuh menit).
- Produksi tidak dipakai untuk test suite. Uji tulis data hanya di staging
  (`docker-compose.staging.yml`, port 5002/3308) atau container uji terpisah.
- Jangan commit `.env`/secret; jangan cetak NIK mentah.

## 4. Keputusan

### D1 — Enkripsi backup dengan GPG, di dalam container backup

`mariadb:10.11` tidak punya `gpg`. Tambah `Dockerfile.backup`
(`FROM mariadb:10.11` + `gnupg`), ubah service `backup` di
`docker-compose.yml` dari `image:` ke `build:`.

Alur: `mysqldump | gzip` → `gpg --encrypt --recipient <fpr>` →
`gpg --list-packets --list-only` (verifikasi tanpa kunci privat) →
hapus plaintext. Nama: `bpf_<db>_<stamp>.sql.gz.gpg`, mode 600, folder 700.

Kunci: **khusus WorkHub** (bukan kunci EUDR). Alasan: blast radius — bocornya
satu kunci offline tidak membuka dua sistem. Kunci publik diimpor ke keyring
`it-ef`; fingerprint di `/home/it-ef/.config/bpf-backup/recipient.gpgid`
(mode 600). Kunci privat dibuat di mesin agen, lalu pemilik memindahkannya
offline dan menghapusnya dari mesin.

### D2 — Drill restore otomatis dimatikan untuk backup terenkripsi

`RESTORE_TEST_CRON=off` (default baru). Drill menjadi prosedur manual bulanan
dari mesin yang memegang kunci privat, didokumentasikan di
`docs/internal/BACKUP.md`. Freshness check tetap otomatis: umur file, ukuran
wajar, dan struktur paket GPG valid (bukan isi).

Alasan: memaksa drill otomatis berarti menaruh kunci privat di NAS.

### D3 — Backup lama dienkripsi di tempat

396 file `bpf_*.sql.gz` yang ada (≈200 MB) dienkripsi dengan recipient yang
sama, diverifikasi, lalu plaintext dihapus. Folder backup 700. Backup BW-15
(`bw15-uploads-*.tar.gz`) juga dienkripsi karena berisi KTP.

### D4 — NIK placeholder ditolak di sumber

`modules/helpers.py:normalize_nik` diperluas: selain semua digit sama, tolak
pola berulang (`1234567891234567` = blok 8 digit diulang 2×) dan daftar NIK
dummy yang sudah terbukti ada di produksi. `nik_raw` tetap disimpan untuk
audit. Tidak ada perubahan pada baris lama (sudah dibersihkan).

Titik pakai: FirstWork, CV Online, impor karyawan (`source=unitedw`), dan
lookup NIK publik (cek + submit). Test regresi: NIK asli acak tetap lolos.

### D5 — Signed URL: KTP sudah, sisanya opsional

KTP **sudah** punya tautan berumur 5 menit
(`/api/first-work/<id>/ktp-link` → `/api/first-work/ktp-download?token=`,
HMAC-SHA256 atas `id.expires`). Tidak ada pekerjaan baru di sana.

Sisa celah: `/uploads/<path>` masih berupa URL statis yang berlaku selama
sesi (dipakai untuk overtime, agenda, bukti BBM). Rencana: token
`HMAC-SHA256(SECRET_KEY, path|exp)` TTL 10 menit, **wajib hanya** untuk
`overtime/` dan `agenda/`, sementara kategori lain tetap seperti sekarang.
Pemeriksaan sesi+role tetap gerbang pertama. Tanpa perubahan nginx.

Prioritas: P2. Bila waktu terbatas, celah ini diterima karena tetap butuh
sesi + role; yang hilang hanyalah perlindungan terhadap tautan yang
diteruskan ke pihak lain.

### D6 — SSRF: verifikasi peer setelah koneksi

`_check_public_url` tetap memeriksa sebelum fetch. Tambahan di
`_fetch_sheet_rows`: redirect tidak diikuti otomatis (maks 3 hop, tiap hop
divalidasi), dan setelah koneksi, `sock.getpeername()[0]` harus IP global.
Alasan: resolusi DNS saat validasi dan saat connect bisa berbeda (rebinding).

### D7 — Retensi: laporan dulu, hapus kemudian

Cron KTP 90 hari tetap. Untuk `applicants` (2 tahun) dan backlog lama:
jalankan mode laporan (`--dry-run`) dan sampaikan jumlahnya. Penghapusan
hanya setelah pemilik menyetujui, dengan jejak `retention_actions`.

### D8 — Rantai hash audit log

Tabel `activity_logs` mendapat `prev_hash` dan `row_hash` (varchar 64).
`row_hash = sha256(prev_hash || kanonik kolom)`, dihitung di lapisan aplikasi
di dalam transaksi yang sama dengan insert, memakai `SELECT ... FOR UPDATE`
pada baris terakhir per DB cabang. Skrip verifikasi
`scripts/verify_audit_chain.py` melaporkan baris pertama yang putus.

Trigger MySQL tidak dipakai: butuh state lintas baris dan sulit diuji.

### D9 — Monitoring eksternal

Healthchecks.io (atau sejenis) untuk `/api/health` dan freshness backup.
Uptime Kuma tetap internal. Skrip host `scripts/external_healthcheck.sh`
meng-curl health lalu ping URL; cron tiap 5 menit; URL di
`/home/it-ef/.config/bpf-workhub-monitor/healthcheck.env` (600).

### D10 — CI dan rilis

CI yang ada dipertahankan. Tambah test otorisasi route global agar BW-01/02/03
tidak kembali. Tag `v2.151.0` setelah Phase B. Image signing (cosign keyless)
dan pin digest base image masuk Phase C dan bersifat opsional sampai alur
keyless diuji.

## 5. Alur kerja

- Phase A (operasional, tanpa rilis aplikasi) — bisa jalan sekarang.
- Phase B (kode, satu rilis v2.151.0) — TDD, staging, lalu produksi.
- Phase C (pengerasan lanjutan) — bertahap, tiap item punya rollback.

## 6. Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Kunci privat hilang → backup tidak bisa dibuka | Dua salinan offline; uji dekripsi sebelum plaintext dihapus |
| Enkripsi massal merusak backup lama | Enkripsi ke file `.gpg` baru, verifikasi, baru hapus asli; hentikan pada error pertama |
| Signed URL mematahkan tampilan gambar | Helper Jinja dipakai konsisten; test render template; rollback = hapus syarat token |
| Verifikasi peer IP memblokir Google Sheets | Uji staging dengan URL sheet nyata; log alasan penolakan |
| Hash chain membuat insert gagal | Gagal insert audit tidak boleh menggagalkan aksi bisnis: fallback tulis tanpa hash + alert |
| Read-only rootfs mematikan cron/scraper | Hanya di staging, dengan daftar path tulis eksplisit |

## 7. Rollback

- Backup: image lama `mariadb:10.11` + `BACKUP_GPG_RECIPIENT=` kosong =
  perilaku lama. File `.gpg` tetap bisa didekripsi manual.
- Aplikasi: tag `pre-v2.151.0` (image) dan `git revert` commit rilis.
- Signed URL: hapus blok syarat token di `/uploads` (2 baris), deploy ulang.
- Hash chain: kolom nullable; verifikasi hanya membaca; tidak ada rollback
  data.
