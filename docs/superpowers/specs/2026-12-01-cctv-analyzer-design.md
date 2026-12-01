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
  Nama contoh dari pengguna (`dvr2.<user>_19_20261127190000.h264`) memakai pola
  recorder–kanal–waktu yang sama, sehingga pola nama itu dipertahankan.
- Arsip tersusun dari segmen `[R]` 10 menit. Pemindaian 10 jam (60 file) pada
  kanal sibuk hanya menemukan `[R]`; tidak ada `[M]`. Fitur tidak boleh
  bergantung pada rekaman kejadian — deteksi dilakukan pada `[R]`.
- Unduhan DVRIP mengirim paket 32 KB secara burst, lalu diam tanpa penanda EOF.
  Sesi tetap hidup bila dikirimi keepalive. Karena itu akhir unduhan ditentukan
  oleh **idle timeout + verifikasi cakupan**, bukan oleh paket penutup.
- Hasil uji: permintaan 60 detik → 1.076 frame (67,25 dtk); 120 detik → 2.158
  frame (134,9 dtk). Setelah dimux, semuanya **16 fps** — kelebihan ~12% itu
  ekor GOP, bukan laju frame yang berbeda.
- **Permintaan di tengah file tidak bisa dipakai**: klip dimulai tanpa SPS/PPS
  (`non-existing PPS 0`) sehingga tidak dapat didekode. Unduhan harus dimulai
  dari awal file arsip, yang selalu diawali keyframe + SPS/PPS.
- **Satu file arsip 10 menit** terunduh 869 KB dalam **31 detik** dan menjadi
  tepat **9.600 frame / 600,0 detik** setelah dimux. Untuk 60 menit (6 file)
  perkiraan unduh 3–4 menit.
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
**“CCTV Surabaya”** di grup *Perkakas IT* dengan role `it_sby` + admin HO
(mengikuti `auth.isHoAdmin`).

### Alur job

Fase yang terlihat pengguna:
`antre → mencari arsip → mengunduh → menyusun MP4 → menganalisis → selesai`
(atau `gagal` / `dibatalkan`).

- `MAX_CONCURRENT = 1`, `MAX_JOBS = 100` (batas tampilan in-memory; tidak
  menghapus berkas).
- Setiap job punya folder `data/cctv/jobs/<job_id>/` berisi `source.h264`,
  `output.mp4`, `frames/`, `moments.json`, dan `meta.json`.
- Job berjalan di thread daemon; watchdog mematikan ffmpeg yang macet (pola
  `modules/transcoder/_proc.py`). Cancel dicek di antara tahap dan saat membaca
  socket.
- Saat startup, registry **dihidrasi ulang dari `meta.json`** untuk job yang
  sudah selesai, sehingga tetap tampil dan bisa diunduh sampai retensi habis.
  Job yang sedang berjalan saat restart ditandai `terputus` dan berkas
  sementaranya dibersihkan.

### 1. Cari arsip

`OPFileQuery` (pesan 1440) dengan `Channel` 0-based, `BeginTime`/`EndTime`
waktu lokal `Asia/Jakarta`, `Type: h264`.

- Rentang maksimum per job: **60 menit** (env `CCTV_MAX_WINDOW_MIN`).
- UI menampilkan segmen yang ditemukan (`[R]` kontinu, `[M]` kejadian) dengan
  jam mulai–selesai dan jumlah file. **Jangan menampilkan ukuran file dari
  `FileLength`**: pada uji, file 10 menit (869 KB) dilaporkan `0x1B8A`
  (7 KB), jadi nilai itu tidak dapat dipercaya.
- Jika `[M]` tersedia untuk rentang itu, segmen kejadian ditawarkan sebagai
  kandidat lebih dulu; saat ini tidak ditemukan, jadi alur tidak bergantung
  padanya.
- Tidak ada rekaman → pesan jelas, bukan error 500.

### 2. Unduh file arsip

`OPPlayBack` Claim + `DownloadStart` (pesan 1424/1420), `TransMode: TCP`,
`StreamType: 0` (main stream).

- **Selalu unduh file arsip utuh** yang beririsan dengan rentang (biasanya
  1–6 file `[R]` berdurasi 10 menit), bukan sub-rentang. Sub-rentang di tengah
  file dimulai tanpa SPS/PPS dan tidak bisa didekode; file utuh selalu dimulai
  keyframe + SPS/PPS dan terbukti tepat 600,0 detik.
- Baca paket 32 KB sampai **idle 15 detik** setelah ada data, atau batas keras
  per job `CCTV_FETCH_MAX_SECONDS` (default 900). Satu file 10 menit terukur
  ~31 detik.
- Kirim keepalive (pesan 1006) tiap 5 detik saat idle.
- Paket panjang 0 diperlakukan sebagai penanda, bukan akhir; lanjut membaca.
- Sambungkan file berurutan menjadi satu `source.h264`; jangan memotong di
  tengah NAL. Simpan `BeginTime` tiap file untuk perhitungan offset.
- Verifikasi: mux sementara, lalu `nb_frames` harus ≈ 16 × durasi file
  (9.600 frame untuk 600 detik). Bila < 90%, ulangi sekali; bila tetap gagal,
  job ditandai “cakupan rendah”.
- Kata sandi hanya ada di memori proses; tidak pernah ditulis ke `meta.json`.

### 3. Susun MP4 dan potong ke rentang

- Mux `-framerate 16 -i source.h264 -c:v copy` (16 fps dari SPS; bukan 25).
- Hitung `offset = requested_begin - BeginTime(file pertama)`. Sumber punya
  keyframe tiap **10 detik**, dan `-ss` + `-c copy` hanya bisa mulai di
  keyframe. Karena itu pilih `actual_start` = keyframe terdekat **sebelum**
  offset (via `ffprobe -skip_frame nokey`), lalu
  `-ss <actual_start> -t <requested_end - actual_start>`.
  Akibatnya klip bisa dimulai hingga 10 detik lebih awal; `actual_start`
  disimpan dan dipakai untuk menghitung waktu momen, dan UI memberi catatan.
- Verifikasi ffprobe: durasi ≈ rentang (+ pre-roll), resolusi tetap, `avc1` +
  `faststart`.
- Bila `-c copy` tidak bisa diputar/seek, ulangi dengan
  `-c:v libx264 -crf 20 -preset veryfast` pada resolusi sumber.
- Audio tidak ditambahkan: arsip DVRIP tidak membawa audio dan uji MP4
  video-only sudah valid untuk WhatsApp. Bila kelak perlu, track AAC senyap
  dapat ditambahkan sebagai opsi, bukan syarat.
- Nama file:
  `cctv_<recorder>_<kanal>_<YYYYMMDD-HHMMSS>_<judul>.mp4` (judul disanitasi).
- UI memberi catatan: untuk WhatsApp, potong ≤ 60 detik; kirim sebagai dokumen
  agar tidak dikompres ulang.

### 4. Analisis

**Zona.** Pengguna memilih kanal, melihat snapshot (RTSP, cache 30 detik), lalu
menggambar kotak. Zona disimpan ternormalisasi (0–1) sehingga tidak bergantung
resolusi, dengan nama bebas (`Meja Depan`, `Pintu Masuk`). Maksimal **3 zona
per job**; tiap zona dianalisis berurutan dengan pipe sendiri dan setiap momen
diberi `zone_id` + nama zona. Tanpa zona, analisis memakai seluruh frame (lebih
lambat dan lebih rawan false positive; UI menyarankan menggambar zona).
Fallback snapshot: frame pertama dari klip yang sudah diunduh.

**Pipeline frame.** Satu proses ffmpeg per zona menghasilkan `rawvideo rgb24`
agar tidak butuh OpenCV:
`fps=<n>, crop=<zona>, scale=<ukuran model>` → numpy.

1. **Penyaring gerakan** — pada 4 fps, bandingkan frame dengan latar berjalan
   (mean absolute difference + ambang area minimum). Hasil: interval kandidat.
   Langkah ini murah (tanpa model) dan boleh dilewati untuk klip < 5 menit.
2. **Deteksi objek** — pada **2 fps hanya di dalam interval kandidat**, jalankan
   model ONNX (Apache-2.0; default **Tiny YOLOv3** dari ONNX Model Zoo, input
   **256×256**). Kelas fase 1: **orang** (COCO 0) dan **kendaraan** (1, 2, 3,
   5, 7). NMS sudah tertanam di model; ambang keyakinan 0,35. Pelacakan centroid
   sederhana agar satu orang tidak dihitung berkali-kali.
   Benchmark nyata (CPU, 1 core logis): 256 px = **93 ms/frame**, 320 px =
   185 ms, 416 px = 286 ms. Dengan gerbang gerakan, 1 jam rekaman biasanya
   selesai 3–6 menit; kasus terburuk (gerakan terus-menerus) ~11 menit/jam.
   Bila benchmark di container > 150 ms/frame, turunkan `CCTV_DETECT_FPS` ke 1
   atau resolusi ke 224.
3. **Perubahan area** — di dalam zona, bandingkan latar awal/akhir dan tiap
   jendela; tandai bila piksel berubah dan **bertahan** (benda hilang/bertambah).
   Hasil menyertakan thumbnail “sebelum” dan “sesudah”.
4. **Penggabungan** — momen yang berdekatan (< 5 detik) digabung; tiap momen
   menyimpan awal, akhir, label, skor, zona, dan thumbnail. Saran klip: ±10
   detik di sekitar momen.

Model, lisensi Apache-2.0, dan checksum disimpan di `modules/cctv/models/`.
Model diunduh saat build dengan SHA-256 yang diverifikasi (bukan blob 35 MB di
git). `onnxruntime` ditambahkan ke `requirements.txt`; tidak ada
torch/ultralytics di image produksi. Detail I/O model ada di Lampiran B.

**Batas**: analisis maksimum 60 menit rekaman per job; target waktu proses
≤ 10 menit per jam rekaman pada 4 core, dengan batas keras jumlah inferensi
per job. Bila batas tercapai, analisis berhenti dan momen yang sudah ditemukan
tetap disimpan dengan catatan “analisis dipersingkat”. Progres ditampilkan per
persen; cancel menghentikan ffmpeg.

### 5. Hasil dan ekspor

- `moments.json` + thumbnail; UI menampilkan garis waktu sederhana.
- Setiap momen: tombol **Putar** (HTML5 dari MP4 job) dan **Unduh klip**
  (ffmpeg potong cepat, `-c copy` bila memungkinkan).
- Tombol **Unduh seluruh klip** untuk mode “Unduh cepat”.
- Semua unduhan lewat endpoint ber-auth dengan path guard; hanya berkas milik
  job itu yang boleh diambil.

### Penyimpanan dan retensi

- Root: `/app/data/cctv` → bind mount `/srv/bpf-workhub/data/cctv`.
- Retensi hasil: **7 hari** (`CCTV_RETENTION_DAYS`). Pembersihan berjalan saat
  startup dan saat job baru dibuat.
- Kuota lunak **50 GB** menghitung seluruh isi `data/cctv` (sumber, frame,
  MP4, thumbnail, audit). Saat kuota tercapai, job baru **ditolak** dengan pesan
  jelas; hasil lama tidak dihapus diam-diam.
- Setelah job selesai: hapus `source.h264` dan `frames/`, sisakan `output.mp4`,
  thumbnail, `moments.json`, dan `meta.json`.
- `MAX_JOBS=100` hanya membatasi entri in-memory; penghapusan berkas hanya
  lewat retensi/kuota.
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

Semua endpoint memakai pemeriksaan terpusat `cctv_allowed()` — role `it_sby`,
atau role `admin` yang juga **admin HO** (`is_ho_admin()`); `admin_<kode>`
cabang lain ditolak. CSRF bawaan aplikasi tetap berlaku. Validasi: rentang waktu
wajar, `begin < end`, kanal ada di daftar, zona di dalam 0–1, ukuran/format file
hasil diizinkan.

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

- `CCTV_ROLES = ('it_sby',)` ditambah **admin HO** lewat `is_ho_admin()`; role
  IT cabang lain dan `admin_<kode>` cabang ditolak di server, bukan hanya
  disembunyikan di menu.
- Admin HO boleh melihat semua job; `it_sby` hanya job miliknya.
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
CCTV_FETCH_IDLE_SECONDS=15
CCTV_FETCH_MAX_SECONDS=900
CCTV_MAX_ZONES=3
CCTV_DETECTOR=tiny_yolov3
CCTV_MOTION_FPS=4
CCTV_DETECT_FPS=2
CCTV_DETECT_SIZE=256
CCTV_MAX_INFERENCES=20000
```

Bila `CCTV_ENABLED=0` atau kredensial tidak lengkap, menu disembunyikan dan
endpoint mengembalikan 503 dengan pesan yang tidak membocorkan detail.

## Angka dan batas

| Hal | Nilai |
|---|---|
| Rentang per job | maks. 60 menit (dapat diubah) |
| Job berat bersamaan | 1 |
| Unduhan | 1 file 10 mnt ≈31 dtk; idle 15 dtk; batas 900 dtk/job; verifikasi 9.600 frame |
| Frame rate | 16 fps dari SPS; potong di keyframe (GOP 10 dtk), catat `actual_start` |
| Resolusi | sumber, tanpa penskalaan |
| Analisis | gerbang gerak 4 fps; deteksi 2 fps @256 px; target ≤ 10 mnt/jam |
| Deteksi | Tiny YOLOv3 ONNX, NMS internal, ambang 0,35, 93 ms/frame @256 |
| Retensi hasil | 7 hari / 50 GB |
| Retensi audit | 90 hari |

## Rencana uji

**Unit (tanpa perangkat)**
- `sofia_hash`, parsing header/paket DVRIP, penanganan paket panjang 0.
- Konversi kanal 0-based/1-based dan pemetaan judul.
- Perhitungan offset `BeginTime`, fps SPS, dan cakupan; pemilihan file arsip
  yang beririsan dan penolakan rentang tidak wajar.
- Geometri zona (normalisasi, crop, clipping).
- Decoding output ONNX: kelas/skor/kotak, skala balik ke koordinat zona,
  penolakan preprocessing 0–255.
- Pelacakan centroid dan penggabungan momen.
- Siklus hidup job: antre, cancel, retensi, kuota, path guard, hidrasi ulang
  dari `meta.json`.
- Otorisasi: `it_sby` boleh, `it_hu`/`it_bdg`/`admin_<kode>` 403, admin HO boleh.

**Integrasi (fixture)**
- Satu file arsip `.h264` uji utuh → mux MP4 → ffprobe: 9.600 frame, 600 detik,
  fps 16, resolusi sama, `faststart`; lalu potong 60 detik dengan offset dan
  verifikasi durasinya.
- Permintaan sub-rentang di tengah file ditolak oleh pemilih file (bukan
  dikirim ke DVR).
- Pipe frame → numpy: deteksi gerakan pada video sintetis dan pada klip uji.
- Inferensi ONNX pada gambar contoh: orang terdeteksi, latar kosong tidak.

**Uji hidup (baca-saja)**
- Cari + unduh satu file arsip utuh (10 menit) dari satu kanal, dua DVR;
  verifikasi 9.600 frame / 600 detik dan waktu unduh.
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
| Firmware DVR lambat/tidak konsisten | idle 15 dtk + keepalive + verifikasi 9.600 frame + retry sekali |
| fps sumber berbeda per kanal | fps diambil dari SPS dan diverifikasi tiap file |
| Model salah deteksi / False positive | zona + ambang keyakinan + tampilkan skor; mode perubahan area terpisah |
| RAM 1,5 GB container | satu job, frame deteksi 256 px, numpy streaming, tanpa torch |
| Disk penuh karena ekspor | retensi 7 hari + kuota (tolak job baru) + hapus perantara |
| Kredensial DVR bocor | hanya env, tidak di log/meta, akun DVR khusus |
| Rekaman berisi data pribadi | akses `it_sby` + HO admin, audit, tanpa tautan publik |
| Deploy guard menolak request | naikkan versi CHANGELOG sebelum rebuild |

## Keputusan yang diambil perancang

- **Akses `it_sby` + admin HO** (dikonfirmasi 1 Des 2026), bukan semua
  `admin_<kode>` cabang. Admin HO boleh melihat semua job; `it_sby` hanya
  miliknya.
- **Tanpa tabel DB baru**; zona/job/audit berupa berkas JSON/JSONL.
- **Mengunduh file arsip utuh lalu memotong**, bukan meminta sub-rentang —
  sub-rentang tidak membawa SPS/PPS dan tidak bisa didekode.
- **MP4 `-c copy`** sebagai default (kualitas utuh); re-encode hanya bila perlu.
- **MP4 video-only**: arsip DVRIP tidak membawa audio; MP4 tanpa audio sudah
  valid untuk WhatsApp. Track senyap hanya opsi bila nanti diperlukan.
- **Model default Apache-2.0** (bukan YOLOv8 AGPL) untuk menghindari kewajiban
  lisensi jaringan. Tiny YOLOv3 @256 px dengan gerbang gerakan; detail I/O di
  Lampiran B.
- **Batas 60 menit per job** dan satu job bersamaan; dapat dinaikkan lewat env
  bila server dipindah.

## Yang diserahkan ke builder

- Detail tampilan garis waktu momen (kartu vs timeline) selama tetap sederhana
  dan mobile-friendly.
- Penanganan berkas `[R]` yang tidak tepat 10 menit (mis. file terakhir yang
  masih terbuka) dan verifikasi offset per file.
- Apakah `[M]` (rekaman kejadian) tersedia di kemudian hari; saat ini tidak
  ditemukan, jadi alur tidak boleh bergantung padanya.
- Ekspor ulang YOLOX-Nano yang benar bila kelak ingin model lebih ringan;
  default Tiny YOLOv3 sudah terverifikasi (Lampiran B).

## Lampiran A — DVRIP yang sudah terbukti (baca-saja, 1 Des 2026)

Header 20 byte: `<BB2xII2xHI` = `FF`, versi, session ID, sequence, msg ID,
panjang payload. Payload = JSON + `\x0a\x00`. Semua nilai di bawah sudah
diuji pada kedua perangkat.

| Msg | Nama | Payload inti | Hasil |
|---|---|---|---|
| 1000 | Login | `EncryptType: MD5`, `LoginType: DVRIP-Web`, `PassWord: sofia_hash(pass)`, `UserName` | `Ret=100`, `SessionID` hex, `DeviceType ` (spasi di akhir) |
| 1020 | SystemInfo | `Name: SystemInfo` | `SerialNo`, `DigChannel=0`, `SoftWareVersion`, `HardWare` |
| 1042 | NetWork.ChnStatus | `Name: NetWork.ChnStatus` | 64 slot kosong pada HVR analog |
| 1048 | ChannelTitle | `Name: ChannelTitle` | 32 judul kamera |
| 1440 | OPFileQuery | `BeginTime`, `Channel` (0-based), `DriverTypeMask: 0x0000FFFF`, `EndTime`, `Event: *`, `StreamType: 0x00000000`, `Type: h264` | daftar file + `BeginTime`/`EndTime`/`FileName` |
| 1424 | OPPlayBack Claim | `Action: Claim`, `Parameter: {PlayMode: ByName, FileName, StreamType: 0, Value: 0, TransMode: TCP}`, `StartTime`, `EndTime` | `Ret=100` |
| 1420 | DownloadStart/Stop | struktur sama dengan Claim | mulai/stop aliran |
| 1426 | Paket media | payload Annex-B | potongan 32 KB |
| 1006 | KeepAlive | `Name: KeepAlive` | menjaga sesi saat idle |

Catatan yang wajib dipatuhi implementasi:

- `sofia_hash`: MD5 kata sandi, lalu tiap pasangan byte dipetakan ke alfabet
  `0-9A-Za-z` (8 karakter). Kata sandi asli tidak pernah dikirim.
- Kanal DVRIP **0-based**; folder arsip dan RTSP **1-based**.
- File arsip utuh = 600 detik = 9.600 frame pada 16 fps; sub-rentang di tengah
  file tidak membawa SPS/PPS dan gagal didekode.
- Perangkat mengirim burst lalu diam tanpa EOF; hentikan setelah idle dan
  verifikasi jumlah frame. Sesi tetap hidup dengan keepalive.
- `ChannelNum` hanya muncul di respons login; `SystemInfo` tidak memberikannya.
- RTSP snapshot: `rtsp://<user>:<pass>@<host>:554/user=<user>&password=<pass>&channel=<1-based>&stream=0.sdp?real_stream`.
  Jalur ini membawa audio `pcm_alaw`; arsip DVRIP tidak.

## Lampiran B — Model deteksi yang sudah diuji (1 Des 2026)

Model: **Tiny YOLOv3-11** dari ONNX Model Zoo, berkas
`tiny-yolov3-11.onnx`, 35.511.756 byte, SHA-256
`f715cc2d99740d22d312777e20d9de2b2ecdc250155be8fd3752ce7e8b823521`,
lisensi Apache-2.0.

I/O yang terverifikasi dengan `onnxruntime`:

| Item | Nilai |
|---|---|
| Input gambar | `input_1`, float32, `[1, 3, 256, 256]`, RGB, **dinormalisasi 0–1** |
| Input bentuk | `image_shape`, float32, `[[256.0, 256.0]]` (urutan tinggi, lebar) |
| Output kotak | `yolonms_layer_1`, float32, `[1, N, 4]`, urutan **y1, x1, y2, x2**, skala piksel input |
| Output skor | `yolonms_layer_1:1`, float32, `[1, 80, N]` |
| Output kelas | `yolonms_layer_1:2`, int32, `[1, N, 3]`, baris `[batch, class, box_index]` |

- NMS sudah di dalam model (ambang efektif ~0,5); tidak perlu NMS manual.
- Skor untuk kotak `i`, kelas `c`: `scores[0, c, i]`; kelas: `classes[0, i, 1]`.
- Kotak `boxes[0, i]` dikalikan `lebar_crop/256` dan `tinggi_crop/256` untuk
  kembali ke koordinat zona.
- Preprocessing yang salah (0–255 tanpa normalisasi) menghasilkan kotak
  sampah dengan skor 1,0 — ini pernah terjadi saat uji dan wajib dihindari.
- Kelas COCO yang dipakai: 0 orang, 1 sepeda, 2 mobil, 3 motor, 5 bus,
  7 truk.
- Benchmark CPU (1 core logis, 10 iterasi setelah warm-up):
  256 px = 93 ms, 320 px = 185 ms, 416 px = 286 ms per frame.
- `yolox_nano.onnx` (3,6 MB) diuji sebagai pembanding: 135 ms @416, tetapi
  output rilisnya tidak dapat dipakai langsung (kotak tidak valid), sehingga
  **Tiny YOLOv3 tetap menjadi default** sampai ada ekspor YOLOX yang benar.


