# Backup & Restore BPF WorkHub (terenkripsi GPG)

Sejak v2.151.0 semua dump database dan arsip uploads di
`/srv/bpf-workhub-backups` disimpan terenkripsi GPG. Dokumen ini menjelaskan
kunci, alur harian, dan cara drill restore.

## 1. Kunci

| Item | Nilai |
|---|---|
| UID | `BPF WorkHub Backup <bpf-backup@nasbpfsby.duckdns.org>` |
| Fingerprint | `0DFB4D40C468A751A793DC39C57559937B0CD2A2` |
| Tipe | RSA 4096, enkripsi saja, tanpa kedaluwarsa |
| Kunci publik (NAS) | `/home/it-ef/.config/bpf-backup/gnupg` (di-mount ke `/gpg` di container backup) |
| Recipient | `/home/it-ef/.config/bpf-backup/recipient.gpgid` (600) |
| Kunci privat | **Di luar NAS** — salinan offline milik pemilik |

Kunci privat **tidak boleh** disimpan di NAS, image, repo, atau backup.
Salinan offline milik pemilik disimpan terpisah dari NAS; salinan sementara
di mesin agen dipindahkan ke penyimpanan offline dan tidak boleh disalin ke
NAS.

## 2. Alur backup harian

Service `backup` (image `bpf-workhub-backup:2.151.0`, `Dockerfile.backup`)
menjalankan `scripts/backup-db.sh` tiap hari pukul 03:00 WIB.

Per database:
1. `mysqldump` → `gzip` → file sementara mode 600.
2. `gpg --encrypt` ke `bpf_<db>_<stamp>.sql.gz.gpg`.
3. Verifikasi paket dengan `gpg --list-packets --list-only` (tidak butuh
   kunci privat; membuktikan file adalah paket OpenPGP utuh).
4. Hapus plaintext. Bila langkah 2/3 gagal, plaintext **dipertahankan** dan
   backup keluar non-zero.

Retensi: file `bpf_*.sql.gz*` lebih tua dari `BACKUP_RETENTION_DAYS`
(default 30 hari) dihapus, baik plaintext maupun `.gpg`.

`backup-freshness-check.sh` (dipanggil di akhir backup) memeriksa:
- file terbaru ≤ `BACKUP_MAX_AGE_HOURS` (default 30 jam),
- plaintext lulus `gzip -t`, `.gpg` lulus `--list-packets --list-only`,
- `last-backup.txt` mencantumkan minimal satu database.

`RESTORE_TEST_CRON` default `off`: drill otomatis tidak bisa berjalan tanpa
kunci privat. Ganti dengan drill manual di bagian 4.

## 3. Melihat isi backup tanpa kunci privat

```sh
docker exec bpf-workhub-backup sh -c \
  'ls -lt /backups | head; cat /backups/last-backup.txt'
```

## 4. Drill restore manual (bulanan)

Dilakukan dari mesin yang memegang kunci privat. Jangan menyalin kunci privat
ke NAS.

1. Ambil satu dump terbaru dari NAS (lewat `docker exec ... cat` atau scp
   sebagai root):
   ```sh
   ssh nas "docker exec bpf-workhub-backup cat \
     /backups/bpf_bpf_asset_system_<stamp>.sql.gz.gpg" > /tmp/drill.sql.gz.gpg
   ```
2. Dekripsi dan uji gzip di mesin berkunci:
   ```sh
   gpg --decrypt /tmp/drill.sql.gz.gpg > /tmp/drill.sql.gz
   gzip -t /tmp/drill.sql.gz
   ```
3. Salin `drill.sql.gz` ke NAS `/tmp`, lalu restore ke MariaDB sementara:
   ```sh
   ssh nas 'docker run -d --name bpf-restore-drill \
     -e MARIADB_ROOT_PASSWORD=drill mariadb:10.11'
   # tunggu siap
   ssh nas 'docker exec bpf-restore-drill mariadb -uroot -pdrill \
     -e "CREATE DATABASE drill CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"'
   ssh nas 'gunzip -c /tmp/drill.sql.gz | docker exec -i bpf-restore-drill \
     mariadb -uroot -pdrill drill'
   ssh nas 'docker exec bpf-restore-drill mariadb -uroot -pdrill -N -e \
     "SELECT COUNT(*) FROM drill.users; SELECT COUNT(*) FROM drill.first_work_submissions;"'
   ssh nas 'docker rm -f bpf-restore-drill; rm -f /tmp/drill.sql.gz'
   ```
   Harapan: kedua angka > 0 (pada 2026-12-18: users 75,
   first_work_submissions 1957, employees 2025).
4. Hapus file lokal `/tmp/drill.sql.gz*` setelah selesai.
5. Catat tanggal, nama file, dan hasil di laporan operasional.

## 5. Pemulihan darurat penuh

1. Dekripsi dump master + cabang yang diperlukan di mesin berkunci.
2. Restore ke database target setelah menghentikan container web dan
   mengambil snapshot volume DB.
3. Untuk uploads, arsip terenkripsi (`uploads-*.tar.gz.gpg`,
   `bw15-uploads-*.tar.gz.gpg`, `uploads-root-cleanup-*.tar.gz.gpg`)
   didekripsi lalu diekstrak ke `/srv/bpf-workhub/uploads` dengan pemilik
   `it-ef:it-ef`.

## 6. Rotasi kunci

1. Buat kunci baru di mesin offline, ekspor kunci publik.
2. Impor ke `/home/it-ef/.config/bpf-backup/gnupg`, perbarui
   `recipient.gpgid` dan `BACKUP_GPG_RECIPIENT` di environment compose.
3. Backup berikutnya otomatis memakai kunci baru. Backup lama tetap bisa
   dibuka dengan kunci lama.
4. Setelah retensi 30 hari menghapus backup lama, arsipkan kunci lama atau
   musnahkan sesuai kebijakan.

## 7. Mode darurat plaintext

Bila `BACKUP_GPG_RECIPIENT` dikosongkan, `backup-db.sh` kembali ke perilaku
lama (`.sql.gz` terbuka, mode 600). Hanya untuk pemulihan darurat; aktifkan
kembali enkripsi secepatnya.
