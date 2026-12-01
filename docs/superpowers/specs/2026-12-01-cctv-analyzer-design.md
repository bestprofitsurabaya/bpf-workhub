# Design — Penganalisis Rekaman CCTV Surabaya (1 Desember 2026)

## Intent

Tim IT Surabaya perlu menjawab pertanyaan operasional dari rekaman CCTV tanpa
menonton berjam-jam: siapa yang masuk ke suatu area pada rentang waktu tertentu,
kapan sebuah benda berpindah atau hilang, dan bagaimana mengambil potongan
kejadian itu dalam bentuk yang bisa langsung dikirim lewat WhatsApp.

Saat ini jawabannya hanya bisa didapat lewat aplikasi Windows VMS di komputer
tertentu: cari manual, putar, rekam ulang layar, lalu kirim. Hasil rekam layar
jelek, tidak ada penanda waktu yang rapi, dan bergantung pada satu PC.

Fitur ini membuat WorkHub menjadi jalan masuk resmi untuk mencari dan
mengekspor rekaman dua DVR cabang Surabaya, khusus untuk pengguna `it_sby`.
Analisis objek dilakukan **saat diminta** (on-demand) pada klip yang dipilih,
bukan dengan mengindeks seluruh kanal sepanjang waktu.

## Goals

- Cari arsip rekaman berdasarkan **DVR, kanal, tanggal, dan rentang jam**.
- **Unduh cepat**: hasil pencarian langsung dijadikan MP4 H.264 resolusi sumber
  (tanpa diperkecil), bisa diunduh dari browser.
- **Cari objek**: pengguna menggambar/memilih **zona** pada kanal, memilih filter
  (orang, kendaraan, perubahan area), lalu sistem menampilkan daftar momen.
  Setiap momen bisa diputar dan diunduh sebagai klip pendek.
- Nama kanal memakai nama asli dari DVR (mis. `PANTRY`, `KORIDOR MUSHOLLA`,
  `SERVER`), bukan nomor kanal saja.
- Hasil selalu berupa **unduhan**, tidak dikirim otomatis ke WhatsApp.
- Akses dibatasi ke role `it_sby` (dan `admin` kantor pusat), dengan jejak audit
  setiap pencarian dan ekspor.

## Non-goals

- Tidak menampilkan dinding live view / video wall. Live view tetap lewat
  aplikasi yang ada; fitur ini untuk arsip.
- Tidak mengindeks 24/7 seluruh 64 kanal.
- Tidak melakukan pengenalan wajah, pencarian "semua orang mirip X", atau
  pencarian semantik bebas ("cari orang pakai baju merah").
- Tidak mengubah pengaturan DVR (encoding, jadwal rekam, PTZ, dsb.).
- Tidak mengirim ke WhatsApp API; tidak membuat tautan publik.
- Tidak melayani cabang lain; role `it_hu`, `it_bdg`, dst. ditolak.

## Anti-goals

- Menyimpan footage lebih lama dari kebutuhan (risiko privasi dan disk).
- Menampilkan atau mencatat kata sandi DVR di log, API, atau pesan error.
- Menjanjikan "temukan benda apa pun". Deteksi hanya untuk kelas yang benar-
  benar didukung; kasus benda kecil diselesaikan lewat mode perubahan area.
- Menjalankan lebih dari satu job berat bersamaan di server 4 core.
- Menyusun MP4 dengan asumsi 25 fps bila laju frame sumber berbeda (video akan
  tampak dipercepat dan waktu kejadian jadi salah).

## Constraints

- **Server**: NAS 4 core, RAM total 3,8 GB; container `web` dibatasi 1,5 GB;
  tanpa GPU. `/srv` masih ~1,7 TB kosong.
- **Perangkat**: dua HVR Xiongmai/JFTech (XMeye/DVRIP), firmware
  `V4.03.R11.C6380249...`, 32 kanal analog masing-masing, judul kanal terisi.
  DVRIP di port 34567, RTSP di 554.
- **Protokol**: DVRIP memakai `sofia_hash` (MD5 + base62), pesan JSON dengan
  header biner. Login tidak memakai salt; firmware membocorkan hash kata sandi
  ke setiap akun yang login. Karena itu akun DVR harus akun khusus dan kata
  sandi tidak boleh dipakai ulang.
- **Penomoran kanal tidak konsisten**: DVRIP/OPMonitor 0-based, RTSP 1-based,
  folder arsip 1-based. Konversi harus eksplisit.
- **Arsip**: file `.h264` Annex-B, video saja (audio tidak terbukti terbawa
  lewat DVRIP), laju frame **16 fps** (dari SPS; terukur 1.076 frame =
  67,25 detik), resolusi sumber 960×1080 atau 928×576 tergantung kanal.
- **Deploy**: ada deploy guard; image harus di-rebuild dan `CHANGELOG.md`
  dinaikkan versinya sebelum rilis.
- **Tanpa perubahan skema DB**: status zona, job, dan audit disimpan sebagai
  berkas di `data/cctv/`.

## Temuan lapangan (uji baca-saja, 1 Des 2026)

- Kedua perangkat menjawab `DeviceType "HVR"`, `ChannelNum=32`, `DigChannel=0`,
  dan mengembalikan 32 judul kamera. Contoh: DVR1 punya `SECRETARY`,
  `TRAINING DEPAN`, `PANTRY`, `KORIDOR UTARA 1`, `MEETING`; DVR2 punya
  `LOUNGE 1`, `TRAINER`, `FINANCE`, `KORIDOR MUSHOLLA`, `IT`, `SERVER`.
- `NetWork.ChnStatus` kosong untuk semua slot (ciri perangkat analog), jadi
  ketersediaan kanal ditentukan dari judul + hasil pencarian arsip, bukan dari
  status digital.
- Pencarian arsip berhasil. Contoh: DVR2 kanal fisik 20 pada 27 Nov 2026
  menghasilkan `/idea0/2026-11-27/020/19.00.00-19.10.00[R][@140002][26].h264`.
  Nama contoh dari pengguna (`dvr2.bpfsby_19_20261127190000.h264`) memakai pola
  recorder–kanal–waktu yang sama, sehingga pola nama itu dipertahankan.
- Arsip tersusun dari segmen `[R]` 10 menit. Pemindaian 10 jam (60 file) pada
  kanal sibuk hanya menemukan `[R]`; tidak ada `[M]`. Fitur tidak boleh
  bergantung pada rekaman kejadian — deteksi dilakukan pada `[R]`.
- Unduhan DVRIP mengirim paket 32 KB secara burst, lalu diam tanpa penanda EOF.
  Sesi tetap hidup bila dikirimi keepalive. Karena itu akhir unduhan ditentukan
  oleh **idle timeout + verifikasi cakupan**, bukan oleh paket penutup.
- Hasil uji: permintaan 60 detik menghasilkan 1.076 frame; permintaan 120 detik
  menghasilkan 2.158 frame. Setelah dimux, keduanya konsisten **16 fps**, dan
  durasinya ~112% dari rentang yang diminta (67,25 dtk untuk 60 dtk). Artinya
  DVR mengirim sedikit lebih banyak dari yang diminta; klip harus dipotong ke
  durasi yang diminta.
- RTSP 554 hidup untuk live/snapshot dan membawa audio `pcm_alaw`; jalur ini
  dipakai untuk mengambil gambar acuan zona, bukan untuk arsip.

## Pendekatan yang dipertimbangkan

### Bentuk analisis

1. **Indeks terus-menerus** — semua kanal dianalisis 24/7, metadata disimpan,
   pencarian bebas tanpa tahu jam. Paling nyaman, tetapi butuh GPU, storage
   besar, dan daya listrik; tidak mungkin di NAS ini.
2. **Analisis sesuai permintaan** — pengguna memilih rentang waktu, klip ditarik,
   lalu dianalisis. Murah, realistis, dan cocok dengan pola kerja "saya tahu
   kejadiannya kira-kira jam berapa".
3. **Ekspor saja tanpa AI** — cari berdasarkan waktu lalu unduh. Cepat dibangun,
   tetapi tidak menjawab "siapa/apa".

**Dipilih: 2 + 3 dalam satu modul.** Mode "Unduh cepat" adalah fondasi; mode
"Cari objek" menambahkan analisis pada klip yang sama. Indeks 24/7 ditolak
karena biaya perangkat, bukan karena tidak diinginkan.

### Mesin deteksi

1. **Sampling + YOLO kecil di dalam zona** — ambil 1–2 frame/detik, potong ke
   zona, jalankan model ONNX ringan di CPU; di sekitar momen yang terdeteksi,
   periksa lebih rapat. Akurasi baik untuk "orang masuk area".
2. **Gerakan dulu, YOLO kemudian** — frame-difference mencari bagian yang
   berubah, YOLO hanya dijalankan pada segmen itu. Jauh lebih cepat untuk
   rekaman statis; bisa terpicu cahaya/bayangan.
3. **Perubahan area murni** — tanpa model objek; membandingkan latar belakang
   di dalam zona. Paling tepat untuk "barang hilang/bertambah".

**Dipilih: 1 sebagai jalur utama, 2 sebagai penyaring untuk klip panjang, dan 3
sebagai mode "perubahan area".** Ketiganya berbagi satu pipeline frame; pengguna
memilih filternya di UI.

## Desain

### Modul dan pendaftaran

Mengikuti pola `modules/transcoder` yang sudah ada:

```
modules/cctv/
  __init__.py      # blueprint, CCTV_ROLES, folder kerja, registrasi
  dvrip.py         # klien DVRIP stdlib: login, info, judul kanal, cari, unduh
  recorder.py      # daftar recorder dari env + cache judul kanal
  jobs.py          # registry job in-memory, antrean, progres, cancel, retensi
  media.py         # ffmpeg/ffprobe: mux MP4, snapshot, frame pipe
  analyze.py       # zona, gerakan, objek ONNX, perubahan area, penggabungan momen
  zones.py         # simpan/baca zona per recorder+kanal
  audit.py         # jejak audit JSONL
  routes.py        # endpoint REST
  models/          # model ONNX + lisensi/checksum
```

Registrasi di `app.py` melalui `register_cctv_routes(app)`, seperti transcoder.
Frontend: `frontend/src/views/CctvView.vue`, rute `/cctv`, menu
**“CCTV Surabaya”** di grup *Perkakas IT* dengan role `['it_sby', 'admin']`.

### Alur job

Fase yang terlihat pengguna:
`antre → mencari arsip → mengunduh → menyusun MP4 → menganalisis → selesai`
(atau `gagal` / `dibatalkan`).

- `MAX_CONCURRENT = 1`, `MAX_JOBS = 100` (job lama dibuang).
- Setiap job punya folder `data/cctv/jobs/<job_id>/` berisi `source.h264`,
  `output.mp4`, `frames/`, `moments.json`, dan `meta.json`.
- Job berjalan di thread daemon; watchdog mematikan ffmpeg yang macet (pola
  `modules/transcoder/_proc.py`). Cancel dicek di antara tahap dan saat membaca
  socket.
- Restart container menghapus registry in-memory; hasil yang sudah selesai
  tetap ada di disk dan bisa diunduh sampai retensi habis.

### 1. Cari arsip

`OPFileQuery` (pesan 1440) dengan `Channel` 0-based, `BeginTime`/`EndTime`
waktu lokal `Asia/Jakarta`, `Type: h264`.

- Rentang maksimum per job: **60 menit** (env `CCTV_MAX_WINDOW_MIN`).
- UI menampilkan file yang ditemukan (`[R]` kontinu, `[M]` kejadian) beserta
  perkiraan ukuran/waktu sebelum pengguna menekan unduh.
- Jika `[M]` tersedia untuk rentang itu, segmen kejadian ditawarkan sebagai
  kandidat lebih dulu; ini bisa mempersingkat analisis secara besar.
- Tidak ada rekaman → pesan jelas, bukan error 500.

### 2. Unduh klip

`OPPlayBack` Claim + `DownloadStart` (pesan 1424/1420), `TransMode: TCP`,
`StreamType: 0` (main stream).

- Baca paket 32 KB sampai **idle 12 detik** setelah ada data, atau batas keras
  `CCTV_FETCH_MAX_SECONDS` (default 300).
- Kirim keepalive (pesan 1006) tiap 5 detik saat idle agar sesi tidak mati.
- Paket panjang 0 diperlakukan sebagai penanda, bukan akhir; lanjut membaca.
- Setelah unduh: mux sementara dengan `-c copy`, lalu baca `avg_frame_rate`
  (terbukti 16 fps) dan `duration` dari MP4. Potong ke durasi yang diminta
  dengan `-t <detik>`. Bila hasil potong tidak masuk akal (0 frame atau jauh
  lebih pendek), job ditandai “cakupan rendah” dan pengguna diberi tahu; bila
  < 40% dari rentang, job gagal dengan saran mempersempit rentang.
- Sambungkan beberapa file arsip (`[R]` berurutan) menjadi satu `source.h264`.
- Kata sandi hanya ada di memori proses; tidak pernah ditulis ke `meta.json`.

### 3. Susun MP4

- `ffmpeg -framerate 16 -i source.h264 -c:v copy -movflags +faststart` sebagai
  jalur utama: tanpa generasi ulang, kualitas sumber utuh. Nilai `-framerate`
  diambil dari SPS/`r_frame_rate` perangkat (16 fps pada uji), bukan 25 fps.
- Setelah mux, **potong ke durasi yang diminta** (`-t <detik>`), karena DVR
  mengirim ~112% dari rentang. Verifikasi dengan ffprobe: durasi ≈ rentang,
  resolusi tetap, `avc1` + `faststart`.
- Bila hasil copy tidak bisa diputar/seek (mis. SPS/PPS terpotong), ulangi
  dengan `-c:v libx264 -crf 20 -preset veryfast` pada resolusi sumber.
- Audio tidak ditambahkan: arsip DVRIP tidak membawa audio dan uji MP4
  video-only sudah valid untuk WhatsApp. Bila kelak perlu, track AAC senyap
  dapat ditambahkan sebagai opsi, bukan syarat.
- Nama file:
  `cctv_<recorder>_<kanal>_<YYYYMMDD-HHMMSS>_<judul>.mp4` (judul disanitasi).
- UI memberi catatan: untuk WhatsApp, potong ≤ 60 detik; kirim sebagai dokumen
  agar tidak dikompres ulang.

### 4. Analisis

**Zona.** Pengguna memilih kanal, melihat snapshot (RTSP, cache 30 detik), lalu
menggambar satu atau lebih kotak. Zona disimpan ternormalisasi (0–1) sehingga
tidak bergantung resolusi, dengan nama bebas (`Meja Depan`, `Pintu Masuk`).
Fallback snapshot: frame pertama dari klip yang sudah diunduh.

**Pipeline frame.** Satu proses ffmpeg menghasilkan `rawvideo rgb24` agar tidak
butuh OpenCV:
`fps=<n>, crop=<zona>, scale=<ukuran model>` → numpy.

1. **Penyaring gerakan** — pada 2 fps, bandingkan frame dengan latar berjalan
   (mean absolute difference + ambang area minimum). Hasil: interval kandidat.
   Untuk klip < 5 menit, langkah ini boleh dilewati.
2. **Deteksi objek** — pada 4 fps di dalam interval kandidat, jalankan model
   ONNX (Apache-2.0; default Tiny YOLOv3 dari ONNX Model Zoo, upgrade ke
   YOLOX-Nano bila akurasi kurang). Kelas fase 1: **orang** dan **kendaraan**.
   NMS + ambang keyakinan 0,35; pelacakan centroid sederhana agar satu orang
   tidak dihitung berkali-kali.
3. **Perubahan area** — di dalam zona, bandingkan latar awal/akhir dan tiap
   jendela; tandai bila piksel berubah dan **bertahan** (benda hilang/bertambah).
   Hasil menyertakan thumbnail “sebelum” dan “sesudah”.
4. **Penggabungan** — momen yang berdekatan (< 5 detik) digabung; tiap momen
   menyimpan awal, akhir, label, skor, dan thumbnail. Saran klip: ±10 detik di
   sekitar momen.

Model dan file lisensi disimpan di `modules/cctv/models/` dengan checksum.
`onnxruntime` ditambahkan ke `requirements.txt`; tidak ada torch/ultralytics di
image produksi.

**Batas**: analisis maksimum 60 menit rekaman per job; target waktu proses
≤ 10 menit per jam rekaman pada 4 core (diukur dan dicatat saat implementasi).
Progres ditampilkan per persen; cancel menghentikan ffmpeg.

### 5. Hasil dan ekspor

- `moments.json` + thumbnail; UI menampilkan garis waktu sederhana.
- Setiap momen: tombol **Putar** (HTML5 dari MP4 job) dan **Unduh klip**
  (ffmpeg potong cepat, `-c copy` bila memungkinkan).
- Tombol **Unduh seluruh klip** untuk mode “Unduh cepat”.
- Semua unduhan lewat endpoint ber-auth dengan path guard; hanya berkas milik
  job itu yang boleh diambil.

### Penyimpanan dan retensi

- Root: `/app/data/cctv` → bind mount `/srv/bpf-workhub/data/cctv`.
- Retensi hasil: **7 hari** (`CCTV_RETENTION_DAYS`), kuota lunak 50 GB; pembersihan
  saat job baru dibuat dan saat startup.
- Audit: `data/cctv/audit.jsonl`, retensi 90 hari, berisi waktu, user, role, IP,
  aksi, recorder, kanal, rentang, job, dan nama berkas. Tanpa kata sandi.

### API

```
GET  /api/cctv/status                      → aktif/tidak, versi, batas
GET  /api/cctv/recorders                   → recorder + kanal + judul
GET  /api/cctv/snapshot?recorder=&channel= → JPEG (cache 30 dtk)
POST /api/cctv/search                      → cari arsip (tanpa unduh)
GET  /api/cctv/zones?recorder=&channel=
POST /api/cctv/zones                       → simpan zona
POST /api/cctv/jobs                        → buat job (export | analyze | both)
GET  /api/cctv/jobs                        → daftar job milik user (admin: semua)
GET  /api/cctv/jobs/<id>                   → detail + progres + momen
POST /api/cctv/jobs/<id>/cancel
DELETE /api/cctv/jobs/<id>
GET  /api/cctv/jobs/<id>/download/<file>   → unduh hasil (path guard)
```

Semua endpoint memakai `@role_required(['it_sby', 'admin'])` dan CSRF bawaan
aplikasi. Validasi: rentang waktu wajar, `begin < end`, kanal ada di daftar,
zona di dalam 0–1, ukuran/format file hasil diizinkan.

### UI

Satu halaman, dua tab:

```
[CCTV Surabaya]                         (•) Unduh cepat   ( ) Cari objek
Recorder [DVR2 ▾]   Kanal [KORIDOR MUSHOLLA ▾]
Tanggal [27/11/2026]  Jam [19:00] – [19:05]        [Cek arsip]
┌──────────────── snapshot + kotak zona ────────────────┐
│  (gambar kotak; simpan sebagai: [Meja Depan    ])      │
└───────────────────────────────────────────────────────┘
Filter: [x] Orang  [ ] Kendaraan  [ ] Perubahan area
[ Unduh MP4 ]   [ Analisis ]
────────────────────────────────────────────────────────
Job: mengunduh 62%  [Batal]
Hasil: 3 momen · 19:00:47 · orang · 91%   [Putar] [Unduh]
```

Responsif untuk ponsel; menggambar zona memakai pointer/touch. Istilah UI
berbahasa Indonesia.

### Akses, peran, audit

- `CCTV_ROLES = ('it_sby', 'admin')`. Role IT cabang lain ditolak di server,
  bukan hanya disembunyikan di menu.
- Admin kantor pusat boleh melihat semua job; `it_sby` hanya job miliknya.
- Setiap pencarian, analisis, dan unduhan dicatat di audit.
- Tidak ada tautan publik. Bila nanti perlu berbagi ke WhatsApp, pengguna
  mengunduh lalu mengirim sendiri.

### Konfigurasi

Rahasia di `.env` NAS (tidak di-commit); compose meneruskan ke container:

```
CCTV_ENABLED=1
CCTV_DVR1_HOST=...   CCTV_DVR1_PORT=34567
CCTV_DVR1_USER=...   CCTV_DVR1_PASS=...
CCTV_DVR1_LABEL=DVR1
CCTV_DVR2_HOST=...   CCTV_DVR2_PORT=34567
CCTV_DVR2_USER=...   CCTV_DVR2_PASS=...
CCTV_DVR2_LABEL=DVR2
CCTV_MAX_WINDOW_MIN=60
CCTV_RETENTION_DAYS=7
CCTV_QUOTA_GB=50
CCTV_FETCH_IDLE_SECONDS=12
CCTV_FETCH_MAX_SECONDS=300
CCTV_DETECTOR=tiny_yolov3
```

Bila `CCTV_ENABLED=0` atau kredensial tidak lengkap, menu disembunyikan dan
endpoint mengembalikan 503 dengan pesan yang tidak membocorkan detail.

## Angka dan batas

| Hal | Nilai |
|---|---|
| Rentang per job | maks. 60 menit (dapat diubah) |
| Job berat bersamaan | 1 |
| Unduhan | burst; berhenti setelah idle 12 dtk; verifikasi cakupan |
| Frame rate | 16 fps dari SPS (terukur); durasi dipotong ke rentang yang diminta |
| Resolusi | sumber, tanpa penskalaan |
| Analisis | 2 fps penyaring, 4 fps deteksi; target ≤ 10 mnt per jam |
| Retensi hasil | 7 hari / 50 GB |
| Retensi audit | 90 hari |

## Rencana uji

**Unit (tanpa perangkat)**
- `sofia_hash`, parsing header/paket DVRIP, penanganan paket panjang 0.
- Konversi kanal 0-based/1-based dan pemetaan judul.
- Perhitungan fps terukur dan cakupan; penolakan rentang tidak wajar.
- Geometri zona (normalisasi, crop, clipping).
- NMS, pelacakan centroid, penggabungan momen.
- Siklus hidup job: antre, cancel, retensi, kuota, path guard.
- Otorisasi: `it_sby` boleh, `it_hu`/`it_bdg` 403, `admin` boleh.

**Integrasi (fixture)**
- Klip `.h264` uji (dari unduhan baca-saja) → mux MP4 → ffprobe: codec h264,
  fps 16, resolusi sama, durasi ≈ rentang setelah dipotong, `faststart`.
- Pipe frame → numpy: deteksi gerakan pada video sintetis dan pada klip uji.
- Inferensi ONNX pada gambar contoh: orang terdeteksi, latar kosong tidak.

**Uji hidup (baca-saja, setelah persetujuan)**
- Cari + unduh 10 detik dari satu kanal, dua DVR.
- Snapshot RTSP, simpan zona, jalankan mode perubahan area pada klip 1 menit.
- Pastikan tidak ada tulisan ke pengaturan DVR.

**Regresi**
- Transcoder, PDF Kit, dan menu IT lain tetap berjalan.
- `pytest` penuh hijau; tidak ada perubahan skema DB.

## Rilis dan rollback

- Naikkan `CHANGELOG.md` (usul `v2.136.0`) dan `IDENTITY_DEFAULTS`; rebuild
  image; `docker compose up -d web`.
- Tambah volume `/srv/bpf-workhub/data/cctv` dan variabel `.env`.
- Rollback: tag image sebelumnya, `docker compose up -d web` dengan tag itu;
  data CCTV tetap di volume dan tidak memengaruhi fitur lain. `CCTV_ENABLED=0`
  mematikan fitur tanpa rollback kode.

## Risiko

| Risiko | Mitigasi |
|---|---|
| Firmware DVR lambat/tidak konsisten | idle timeout + keepalive + verifikasi cakupan + retry sekali |
| fps sumber berbeda per kanal | fps dihitung per job dari frame/durasi |
| Model salah deteksi / False positive | zona + ambang keyakinan + tampilkan skor; mode perubahan area terpisah |
| RAM 1,5 GB container | satu job, frame 640 px, numpy streaming, tanpa torch |
| Disk penuh karena ekspor | retensi 7 hari + kuota + pembersihan saat job baru |
| Kredensial DVR bocor | hanya env, tidak di log/meta, akun DVR khusus |
| Rekaman berisi data pribadi | akses `it_sby`/`admin`, audit, tanpa tautan publik |
| Deploy guard menolak request | naikkan versi CHANGELOG sebelum rebuild |

## Keputusan yang diambil perancang

- **`admin` disertakan** di samping `it_sby` untuk operasi kantor pusat. Bila
  harus benar-benar hanya `it_sby`, hapus dari `CCTV_ROLES` dan menu.
- **Tanpa tabel DB baru**; zona/job/audit berupa berkas JSON/JSONL.
- **MP4 `-c copy`** sebagai default (kualitas utuh); re-encode hanya bila perlu.
- **MP4 video-only**: arsip DVRIP tidak membawa audio; MP4 tanpa audio sudah
  valid untuk WhatsApp. Track senyap hanya opsi bila nanti diperlukan.
- **Model default Apache-2.0** (bukan YOLOv8 AGPL) untuk menghindari kewajiban
  lisensi jaringan.
- **Batas 60 menit per job** dan satu job bersamaan; dapat dinaikkan lewat env
  bila server dipindah.

## Yang diserahkan ke builder

- Pilihan final model ONNX (Tiny YOLOv3 vs YOLOX-Nano) setelah uji akurasi pada
  klip nyata; keduanya Apache-2.0 dan berbentuk satu berkas.
- Cara tepat mendeteksi akhir unduhan per firmware (idle vs jumlah frame target)
  — sudah ada dua sinyal, tinggal dipilih yang paling stabil.
- Strategi penyambungan beberapa file `[R]` dan penanganan potongan SPS/PPS di
  batas file.
- Detail tampilan garis waktu momen (kartu vs timeline) selama tetap sederhana
  dan mobile-friendly.
- Apakah `[M]` (rekaman kejadian) tersedia dan layak dijadikan kandidat utama;
  bila tidak, alur tetap berjalan tanpa itu.
