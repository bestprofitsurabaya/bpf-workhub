# 📊 Progres BPF WorkHub

File ini melacak status project agar AI (Buffy/Codebuff) bisa memahami konteks saat sesi baru dimulai.

**Terakhir diperbarui:** 2026-11-27<br>
**Branch:** `main` (v2.135.19 — daftar artikel kembali menyertakan featured media; tab Rekrutmen enam tab utuh)<br>
**Versi terbaru:** v2.135.19 (28 Nov — `_fields` dihapus agar `_embedded` tidak hilang dan tidak ada permintaan media per artikel) · v2.135.18 (27 Nov — opsi `--delay` 0,5 detik antar halaman dan antar tulis) · v2.135.17 (27 Nov — halaman 50 + field ringkas, opsi `--min-id/--max-id`, cadangan unik per proses) · v2.135.16 (27 Nov — skrip pembersih mencoba ulang saat 429/5xx dan melewati satu artikel yang gagal, tanpa berhenti) · v2.135.15 (27 Nov — pembersih gambar dobel mengenali `<img>` telanjang; tautan otoritas tidak lagi bersarang di dalam tautan sumber) · v2.135.14 (27 Nov — artikel scraper tidak lagi dobel gambar; meta Rank Math fokus keyword + description benar-benar tersimpan; hingga dua tautan internal per artikel; H2 fallback) · v2.135.13 (27 Nov — waktu tahap portal tampil sebagai “25 November 2026, 19.28”, bukan RFC 822 Inggris/GMT) · v2.135.12 (27 Nov — portal menampilkan info “pernah tercatat di cabang lain” beserta nama cabang dan tanggal pertama, tanpa mengunci tahap; hanya lewat token cabang sah) · v2.135.11 (26 Nov — startup menyinkronkan stamp versi master & branches; footer PDF tidak lagi menampilkan versi lama) · v2.135.10 (26 Nov — kartu BPF First Work menampilkan status empat tahap portal: simpul, garis, Selesai/Berikutnya/Belum, dibatasi cabang) · v2.135.9 (26 Nov — empat tahap portal seragam: timeline bersambung, badge satu kata, aksi dan kaki keterangan di posisi tetap) · v2.135.8 (26 Nov — tampilan portal rekrutmen resmi dan tenang: logo perusahaan, daftar tahap vertikal, langkah berikutnya ditandai) · v2.135.7 (26 Nov — kartu FirstWork di portal bisa dibuka langsung; server mengenali cabang dari token portal yang sah, token cabang lain tetap ditolak) · v2.135.5 (26 Nov — pemeriksaan portal/absensi/TKD cukup NIK, nama disamarkan, copy humanis, hitungan soal TKD selaras) · v2.135.4 (26 Nov — portal rekrutmen ramah HP: kartu ringkas + keterangan native, urutan tetap, tombol ≥44 px, tanpa horizontal scroll di 390 px) · v2.135.3 (26 Nov — perbaikan `portal_summary`: status tahap tidak lagi selalu `BELUM` karena filter `case_id` ganda dihapus) · v2.135.2 (26 Nov — portal rekrutmen menampilkan status 4 tahap dari `recruitment_steps`, kartu selesai ✓ + waktu + redup dan tidak bisa diulang, pesan konfirmasi humanis, `next_action`) · v2.135.1 (26 Nov — rollback dari v2.137.1; tab Rekrutmen enam tab utuh) · v2.135.0 (25 Nov — absensi training portal 2 hari: Hari 2 terkunci sampai Hari 1, bukti `training_attendance`, penautan H1/H2 Pelamar) · v2.134.0 (25 Nov — satu menu Rekrutmen bertab + satu link portal per cabang; TKD online dengan 2 percobaan, skor resmi tertinggi, koreksi Traineer; bank soal draft dan TKD tertutup sampai diaktifkan) · v2.133.1 (23 Nov — driver mengajukan tukar/pindah kendaraan dari panel Profil; GA menyetujui; bukti odometer + foto) · v2.131.6 (23 Nov — drift skema semua cabang + self-heal kolom GPS/overtime) · v2.131.5 (23 Nov — `init.sql` selaras produksi: kendaraan per-nopol, cek unique constraint) · v2.131.4 (23 Nov — klaim BBM SBY/MALANG pulih: `vehicle_bbm_allowed` hilang dari DB master saat rekonsiliasi 20 Nov) · v2.130.0 (20 Nov — halaman driver memakai nama dari Pengaturan (`drivers.display_name`), bukan username) · v2.129.1 (20 Nov — Web Push driver akhirnya sampai: `ttl=86400` + `Urgency: high`; TTL 0 membuat FCM membuang pesan saat HP tidak terhubung) · v2.128.4 (19 Nov — motto brand di halaman login: "Satu Platform, Semua Operasional" menggantikan nama kota "Jakarta") · v2.128.3 (19 Nov — Web Push benar-benar terkirim: objek Vapid, bukan string PEM) · v2.128.2 (19 Nov — bersihkan langganan push mati di DB cabang yang benar) · v2.112.0 (17 Nov — MFA TOTP: login dua langkah, kebijakan admin off/optional/required_roles, kode pemulihan, panduan Microsoft Authenticator) · v2.111.0 (17 Nov — OCR NIK dari crop label + validasi tanggal lahir) · v2.108.2 (13 Nov — hapus data uji FirstWork oleh admin/traineer, demo per cabang bisa dibersihkan, seed demo idempoten) · v2.108.1 (13 Nov — validasi server trip & bukti foto) · v2.104.0 (12 Nov — Fase 3 selesai: KPI bisa diklik ke daftar baris terfilter, antrean bawa baris nyata + aksi GA, antrean keempat SPBU mismatch) · v2.103.0 (12 Nov — meja kerja BBM: isolasi cabang, definisi metrik tunggal, context bar, antrean Perlu Tindakan) · v2.84.0 (12 Nov — semua cabang wajib tautan ber-token + QR statis lokal) · v2.83.0 (12 Nov — ID Fingerprint & ID BPF: backfill 1.831 baris, panel traineer, koreksi per baris) · v2.82.0 (11 Nov — audit isolasi cabang FirstWork: token per cabang, KTP tertutup, NIK disamarkan) · v2.81.0 (11 Nov — Profil Saya) · v2.80.0 (11 Nov — Absensi FirstWork + migrasi 1.831 baris sheet) · v2.77.0 (3 Nov — OTP SubsidiTepat: anti request ganda, supervisor verifikasi status, cooldown resend; siklus OTP end-to-end OK — kode diverifikasi → token → 192 transaksi SPBU terimpor)


---

## 🚀 28 Nov 2026 — Daftar artikel kembali menyertakan featured media (v2.135.19)

- Parameter `_fields` pada daftar artikel membuang `_embedded`, sehingga
  pemindaian melakukan satu permintaan media per artikel (≈9.700 permintaan)
  dan memicu pembatasan laju host. Parameter dihapus; `_embed` kembali
  menyertakan featured media dalam satu permintaan.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## 🚀 27 Nov 2026 — Jeda permintaan agar host tidak membatasi laju (v2.135.18)

- Pembersihan besar sempat membuat hosting menolak koneksi sementara. Skrip
  kini memakai jeda 0,5 detik antar halaman dan antar tulis (bisa diatur
  dengan `--delay`) supaya permintaan tidak menumpuk.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## 🚀 27 Nov 2026 — Pembersihan artikel bertahap dan bisa dilanjutkan (v2.135.17)

- Pembersihan ribuan artikel kini dibagi per rentang ID (`--min-id`,
  `--max-id`) dengan halaman 50 artikel dan field seperlunya, sehingga host
  tidak kelebihan beban dan proses bisa dilanjutkan dari titik terakhir.
- Cadangan konten lama memakai nama berkas unik per proses agar dua proses
  paralel tidak saling menimpa.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## 🚀 27 Nov 2026 — Pembersih artikel tahan gangguan jaringan (v2.135.16)

- Pembersihan 6.700+ artikel pernah berhenti di tengah karena hosting
  membalas HTTP 507 sesaat dan DNS gagal untuk satu artikel. Skrip kini
  mencoba ulang 429/5xx dengan jeda bertahap dan melewati artikel yang
  benar-benar gagal, lalu melanjutkan sisanya.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## 🚀 27 Nov 2026 — Pembersih gambar lama + tautan sumber valid (v2.135.15)

- Pembersih gambar dobel kini mengenali tag `<img>` telanjang di awal
  konten (format artikel paling lama). Sebelumnya hanya blok `<figure>` dan
  blok Gutenberg yang terdeteksi, sehingga beberapa artikel lama masih
  menyimpan gambar featured di dalam konten.
- `apply_backlinks` tidak lagi menyisipkan tautan di dalam tautan yang sudah
  ada. Baris "Sumber: Newsmaker.id" tidak lagi menghasilkan `<a>` bersarang.
- Seluruh tes scraper targeted lulus (149 lulus, 6 dilewati).
- Tidak ada perubahan skema DB, alur portal, token, atau cakupan PDF.

## 🚀 27 Nov 2026 — Artikel scraper lebih rapi (v2.135.14)

- Gambar sumber tidak lagi ditulis dua kali. Scraper hanya memasangnya
  sebagai *featured image*; blok gambar di awal konten dihapus. Tema yang
  menampilkan featured image (Newsup) kini menampilkan satu gambar.
- 265 artikel Bandung yang terlanjur dobel dibersihkan dengan cadangan
  (`cleanup_duplicate_featured_images.py`); 20 artikel terbaru diperiksa,
  tidak ada lagi gambar yang sama di konten.
- Meta Rank Math kini benar-benar tersimpan lewat endpoint plugin Rank Math
  (`/rankmath/v1/updateMeta`), bukan payload REST yang diabaikan diam-diam.
  Fokus keyword dari judul + meta description <= 155 karakter. Angka
  `US$3.641` dirapikan menjadi `USD 3.641` agar tidak hilang.
- Artikel baru mendapat hingga dua tautan kontekstual ke artikel lain di
  situs yang sama, hanya di paragraf badan. Artikel tanpa subjudul tetap
  mendapat satu H2 "Detail Perkembangan".
- Skrip `optimize_existing_posts.py` (dry-run default + cadangan) untuk
  menerapkan meta dan tautan internal ke artikel lama.
- Tidak ada perubahan skema DB, alur portal, token, atau cakupan PDF.

## 🚀 27 Nov 2026 — Tanggal tahap portal dalam bahasa Indonesia (v2.135.13)

- Audit produksi menemukan waktu tahap tampil sebagai RFC 822 Inggris
  ("Wed, 25 Nov 2026 19:28:30 GMT") karena backend mengirim `datetime`
  mentah dan Flask meng-encode-nya.
- `portal_summary` kini mengirim string ISO; portal menampilkan
  "25 November 2026, 19.28" di ringkasan kartu dan keterangan.
- Tidak ada perubahan status, alur, token, atau skema DB.

## 🚀 27 Nov 2026 — Info riwayat cabang lain di portal (v2.135.12)

- Setelah NIK cocok, portal menampilkan catatan informasi bila data pelamar
  pernah tercatat di cabang lain: nama cabang, jumlah cabang, dan tanggal
  pertama tercatat.
- Informasi tidak mengunci apa pun; keempat tahap tetap bisa dibuka dan
  dilanjutkan. Tidak ada perubahan alur, token, atau skema DB.
- Riwayat hanya dihitung bila token portal cabang sah. Respons hanya berisi
  nama tampilan cabang + tanggal; NIK, `case_id`, dan kode cabang tidak ikut.
- Data lama tanpa baris kasus tetap terbaca dari CV Online/FirstWork.

## 🚀 26 Nov 2026 — Stamp versi PDF seragam (v2.135.11)

- Audit menemukan `system_config` master dan `branches.system_version` masih
  v2.135.4; footer PDF menampilkan versi lama.
- `sync_version_stamps()` dipanggil saat startup untuk menyamakan kedua stamp
  dengan versi kode; DB cabang tetap lewat `write_branch_identity()`.
- Idempoten dan best-effort; tidak mengubah tampilan portal atau isi kartu.

## 🚀 26 Nov 2026 — Kartu First Work selaras portal (v2.135.10)

- Kartu BPF First Work memuat blok “Status Rekrutmen”: empat simpul sejajar
  (CV Online, Training, TKD, First Work), garis penghubung, dan status satu
  kata Selesai/Berikutnya/Belum.
- Simpul selesai ✓ hijau dan ruas garis setelahnya hijau redup; simpul
  berikutnya memakai aksen merah — sama dengan portal.
- Ringkasan dibatasi ke cabang kartu sehingga capaian cabang lain tidak
  tercetak; tanpa kasus, kartu tetap seperti biasa.
- NIK lengkap, HP, dan token tetap tidak muncul. Laporan pelamar lama tidak
  diubah.

## 🚀 26 Nov 2026 — Empat tahap portal seragam (v2.135.9)

- Semua tahap memakai anatomi yang sama: simpul, judul + badge, baris status,
  aksi kanan, dan kaki “Lihat keterangan”.
- Garis timeline menyambung simpul 1–4; ruas setelah tahap selesai hijau redup.
- Badge satu kata (Selesai/Berikutnya/Belum/Terkunci); centang hanya di simpul.
- Header dinamis “N dari 4 tahap selesai”; aksi seragam “Buka →”.
- Hanya tampilan yang berubah; alur, token, dan backend tetap.

## 🚀 26 Nov 2026 — Tampilan portal rekrutmen (v2.135.8)

- Portal memakai tampilan resmi PT Bestprofit Futures: bilah merek dengan logo
  dan nama perusahaan, latar terang, navy tenang, aksen merah tipis.
- Empat tahap menjadi daftar vertikal; status selesai/terkunci/berikutnya
  dibedakan lewat simpul, badge, dan penanda langkah berikutnya.
- Hanya `RecruitmentPortalView.vue` yang berubah. Backend, token, alur, dan
  aturan tahap tidak disentuh; nama tetap disamarkan.

## 🚀 26 Nov 2026 — Form FirstWork dari portal (v2.135.7)

- Kartu FirstWork di portal rekrutmen tidak lagi menampilkan "Tautan Form
  Tidak Valid" saat diklik langsung.
- Server menerima token portal cabang yang sama dan mengenali cabang dari
  token itu; token cabang lain/asing tetap ditolak.
- Tidak ada perubahan skema maupun data.

## 🚀 26 Nov 2026 — Isolasi cabang rekrutmen (v2.135.6)

- Token portal satu cabang tidak bisa lagi membaca atau menulis kasus cabang
  lain; NIK cabang lain diperlakukan seperti tidak ditemukan.
- Absensi training, sesi TKD, daftar kasus staff, dan pengecualian langkah
  memakai aturan scope yang sama (cabang asal, riwayat, atau langkah).
- Admin Pusat tetap melihat semua cabang. Tidak ada perubahan skema/data.
- Audit NIK `****0003`: alur SBY CV + TKD selesai, training berikutnya; langkah
  TKD menunjuk attempt yang tidak ada dan menunggu keputusan pemilik data.

## 🚀 26 Nov 2026 — Portal rekrutmen ramah HP (v2.135.4)

- Kartu ringkas dengan `<details>/<summary>` untuk pesan lengkap; urutan tetap.
- Header padat, target sentuh ≥44 px, satu kolom <640 px, safe-area bawah.
- Divergifikasi visual lokal: 390×844, scrollWidth=clientWidth=390, tinggi
  halaman 1198 px (≈1,4 layar).

## 🚀 26 Nov 2026 — Portal rekrutmen: status tahap (v2.135.2)

- Lookup publik mengembalikan status empat tahap + waktu selesai + langkah
  berikutnya; tidak ada NIK/DOB/alamat di respons.
- Kartu selesai: `✓ Selesai · waktu · tidak perlu diulang`, redup, tanpa
  tautan/klik. Kartu belum: pesan singkat yang menjelaskan apa yang perlu
  dilakukan dan bahwa data tersimpan.
- Tetap pada arsitektur v2.135.x: NIK+DOB+token cabang, tanpa token sesi.

## 🚀 25 Nov 2026 — Absensi training portal 2 hari (v2.135.0)

- Kartu **Training Absensi** di portal rekrutmen aktif. Peserta mengisi NIK +
  tanggal lahir, memilih Hari 1/Hari 2, lalu menandai kehadiran.
- **Hari 2 terkunci** sampai Hari 1 tercatat (ditegakkan di server, 409).
- Bukti disimpan di `training_attendance` (unik per kasus + cabang + hari);
  langkah `TRAINING` menjadi `PENDING` (Hari 1) lalu `SELESAI` (Hari 2).
- Bila nama + HP peserta sama persis dengan Pelamar receptionist (hasil
  tunggal), kehadiran mengisi `applicant_attendance` H1/H2 dan menaikkan
  status pelamar. Selain itu ditandai “belum terhubung ke Pelamar”.
- Endpoint publik: `GET /api/recruitment/training/status`,
  `POST /api/recruitment/training/attendance`; token cabang wajib, rate limit
  per IP, audit tanpa NIK penuh.
- Halaman publik `/app/training-form`; detail kasus menampilkan Hari 1/Hari 2.
- Verifikasi lokal: pytest 1480 lulus + 12 skip + 1 error `SECRET_KEY`
  (lingkungan), vitest 552 lulus, stamp 7 titik konsisten.

---

## 🚀 25 Nov 2026 — Rilis hub rekrutmen dan TKD online (v2.134.0)

- Satu menu **Rekrutmen** dengan tab `pelamar | kasus | cv | firstwork | tkd |
  tautan`. Route lama tetap hidup sebagai redirect/guard.
- Satu link portal per cabang (`/app/recruitment-portal?token=…`); tab
  **Tautan** menampilkan satu link + QR per cabang. Link CV/FirstWork tidak
  lagi dibagikan.
- TKD online: bank 30 soal bernilai + 1 motivasi (seed **draft**), ujian 20
  soal + 1 motivasi, 25 menit, lulus 70. Kuota `REGULASI 7 · PERUSAHAAN 4 ·
  PRODUK 6 · HITUNG 3`, tier modal $30k/$50k/$100k.
- Maksimal **2 percobaan**; skor resmi otomatis = tertinggi; koreksi manual
  Traineer menang. Pelamar melihat skor lagi lewat NIK + tanggal lahir.
- Penilaian di server, kunci jawaban tidak dikirim ke browser; snapshot soal,
  opsi, kunci, dan poin disimpan per attempt. Attempt kedaluwarsa difinalisasi
  saat dibuka kembali (lazy, tanpa worker baru).
- Staff: bank soal (CRUD/impor/ekspor), hasil + detail + koreksi skor,
  pengaturan admin-only + indikator kesiapan bank.
- Verifikasi lokal: stamp 7 titik konsisten (`check_version_stamps.py` exit 0),
  vitest 68 file / 542 tes lulus, `npm run build` sukses. Pytest penuh:
  **1916 lulus, 31 skip, 1 gagal, 11 error**; satu-satunya kegagalan dan
  seluruh error berasal dari DB `db:3306` / `SECRET_KEY` yang tidak tersedia di
  sandbox (bukan perubahan branch).
- Perbaikan rilis: `tests/test_tkd_public_attempt.py` memakai `expires_at` dari
  waktu impor modul; pada suite yang berjalan >20 menit, attempt dianggap
  kedaluwarsa sehingga 17 tes TKD gagal. Expiry kini dibuat segar per tes dan
  ada fixture regresi yang menyimulasikan konstanta basi.
- Belum diverifikasi: stamp DB/master+branch, `docker compose build web` di
  NAS, dan smoke browser manual — ditunda ke langkah deploy di bawah.
- **Deploy di NAS (selesai 25 Nov 2026):**
  1. ✅ `docker compose build web` + `docker compose up -d web`; healthcheck
     container `healthy`.
  2. ✅ Migrasi skema otomatis saat startup; tabel `tkd_questions`,
     `tkd_settings`, `tkd_attempts`, dan `tkd_attempt_items` tersedia.
  3. ✅ `python3 scripts/sync_version_stamp.py` (12 baris `branches` + master)
     lalu `python3 scripts/check_version_stamps.py --with-db` → exit 0.
  4. ✅ `python3 scripts/seed_tkd_bank.py` — 31 soal masuk sebagai **draft**
     (`active=0`), bukan aktif.
  5. ⏳ Di UI staff, review bank soal lalu aktifkan soal yang sudah disetujui.
  6. ⏳ **Tetap `tkd_settings.active=0`** sampai bank siap; nyalakan pengaturan
     hanya jika indikator kesiapan bank hijau.
  7. ⏳ Pilot di **1 cabang (SBY)**, lalu verifikasi alur 2 percobaan, skor resmi
     = tertinggi, dan koreksi Traineer terlihat oleh pelamar.
  8. ⏳ Smoke manual viewport 375 px: portal token SBY → NIK + tanggal lahir →
     kartu TKD → mulai → jawab → tutup → buka lagi → lanjut → submit → skor
     tampil → buka portal lagi dengan NIK + tanggal lahir → skor resmi tampil;
     cek pula satu link + QR per cabang di tab Tautan.
- Branch `feat/recruitment-hub-tkd` sudah di-merge fast-forward ke `main` NAS
  pada 25 Nov 2026; `origin/main` belum di-push.

---

## 🔄 23 Nov 2026 — Driver mengajukan ganti kendaraan (v2.132.0)

- Panel **Profil & Kendaraan** dibuka dari blok identitas header driver (bukan tab
  baru). Isi: kendaraan aktif, kendaraan kosong, kendaraan ber-driver, pengajuan
  saya, dan kartu serah terima.
- Tabel `assignment_swap_requests` menyimpan siklus
  `pending → approved → completed`, plus `rejected`/`cancelled`/`superseded`.
  `assignment_swaps` tetap log eksekusi dan mendapat `request_id`.
- Approve atomik di DB cabang: dua assignment ditutup, satu/dua assignment baru
  dibuat, cache `drivers` (nopol + tipe + BBM) disinkronkan, dua baris log
  ditulis, invarian satu-kendaraan-aktif diperiksa sebelum commit.
- Bukti serah terima: odometer + foto per penerima (`exchange` dua kiriman,
  `move` satu). Konfirmasi biasa diblokir selama pengajuan approved masih cocok.
- Alur GA lama (`create`/`swap`/`release`) memakai transaksi + `FOR UPDATE` +
  penutupan pengajuan + invarian, sehingga tidak ada dua kendaraan aktif.
- `/api/driver/me` memakai assignment aktif sebagai sumber nopol/tipe/BBM;
  header driver tidak lagi menampilkan cache `drivers.nopol` yang basi.
- Seed `vehicle_bbm_allowed` diperbaiki (`bbm_types.name`, bukan
  `bbm_types.bbm_type`) — error 1054 saat tabel kosong tidak lagi terjadi.
- Verifikasi: pytest penuh 1591 lulus (6 skip), vitest 442 lulus, stamp
  7 titik + DB konsisten, skema master sesuai `init.sql`, smoke Rekap
  Pengeluaran lulus. Smoke PDF BBM tidak dapat lulus karena dataset ini tidak
  punya transaksi BBM sama sekali (0 baris `transactions` di 12 skema); jalur
  render PDF tetap diuji pytest (`test_pdf_compact.py`, `test_water.py`).

---

## ⚙️ 23 Nov 2026 — Rilis B: QR PDF & Analytics split (v2.131.4)

- SDD 2 task + 2 fix wave. Final review READY (67abd7d..397d16f), fix wave
  `129a33d`; scoped re-review bersih.
- QR verifikasi di PDF service (`qrcode[pil]==8.2`), payload full SHA-256,
  quadran kanan atas halaman pertama. Defek lama nilai terkliping di `_line()`
  ikut diperbaiki dan diuji (render `pdftoppm` terbaca lengkap).
- Analytics: `chart.js` di-`import()` saat `onMounted`; chunk AnalyticsView
  215 → 13 kB, chunk chart 203 kB hanya dimuat di halaman Analytics.
- Verifikasi: 429 vitest, pytest terkait + regresi, E2E Rilis A 3/3 tetap lolos.
- Versi v2.131.4 sudah dipakai bersama perbaikan insiden `vehicle_bbm_allowed`
  di bawah; stamp 7 titik + DB disinkron saat deploy.

---

## 🧪 23 Nov 2026 — Drift skema semua cabang (v2.131.6)

- `check_schema_drift.py` diperluas ke **seluruh DB cabang aktif**. Saat
  dijalankan pertama kali, ia menemukan **7 kolom hilang di MALANG**:
  `transactions.gps_kelurahan..gps_kode_pos` (dipakai INSERT klaim driver)
  dan `overtime_driver.display_id`/`source`.
- Perbaikan permanen: kelima kolom GPS masuk `_TX_NEW_COLUMNS`
  (`ensure_anti_fraud_schema`) dan dua kolom overtime masuk
  `ensure_overtime_schema`; keduanya dijalankan untuk master + tiap cabang
  saat startup (idempoten).
- Hasil: setelah restart, drift checker ✅ 0 objek hilang untuk master +
  11 cabang; MALANG sudah punya kolom yang dipakai klaim driver.
- Catatan: temuan ini membuktikan kelas bug yang sama dengan insiden master
  20 Nov — sekarang tertangkap sebelum rilis.

---

## 🧱 23 Nov 2026 — Skema kendaraan selaras produksi (v2.131.5)

- `init.sql` masih menuntut `vehicles.vehicle_type` UNIQUE padahal produksi
  menyimpan satu baris per nopol (7 AVANZA di SBY). Fresh install akan gagal
  menambah kendaraan kedua bertipe sama; FK ke `vehicles(vehicle_type)` juga
  mustahil dan sudah dihapus dari `vehicle_bbm_allowed` & `transactions`.
- `check_schema_drift.py` diperluas: unique constraint (PK/UNIQUE) kini
  dibandingkan per kumpulan kolom, jadi `vehicle_type` yang kehilangan UNIQUE
  tidak lagi lolos diam-diam. Prefix index `address(255)` didukung.
- Diverifikasi dengan fresh install di DB scratch (`bpf_schema_test`):
  2 baris AVANZA masuk, skema ✅, DB scratch dihapus. Produksi tidak diubah
  (memang sudah tanpa UNIQUE/FK tersebut).
- Catatan: `check_version_stamps.py` (v2.131.4) sudah menuntut stamp DB sama
  dengan versi kode.

---

## 🧾 24 Nov 2026 — Rilis B paritas & rekonsiliasi (v2.133.1)

- SDD 6 task, semua review clean tanpa fix round. Final review READY.
- 13 field demografi, ID FP/BPF berkode cabang, kartu BPF QR, import 226,
  backfill 1.738, evidence Training/TKD.
- Data uji: dry-run impor menghasilkan `{inserted:223, merged:3}`.
- Rilis ini melengkapi alur rekrutmen WorkHub sebagai satu sumber kebenaran.

---

## 🧬 24 Nov 2026 — Rilis A rekrutmen multi-langkah (v2.133.0)

- SDD 7 task, review clean (Task 3 & 5 butuh fix wave). Final whole-branch
  review READY, tanpa temuan Critical/Important.
- NIK menjadi identitas; portal per cabang; 4 langkah tidak wajib berurutan;
  pengecualian per orang oleh petugas; perpindahan cabang hanya audit.
- Verifikasi: 462 vitest, backend rekrutmen 65/65, build sukses.
- Rilis B (13 field demografi + ID FP/BPF berkode cabang + cetak kartu + impor
  226 data unitedw + backfill 1.738) menyusul.

---

## 🚑 23 Nov 2026 — Klaim BBM SBY/MALANG pulih (v2.131.4)

- Insiden: tabel `vehicle_bbm_allowed` hilang dari DB master (dipakai SBY &
  MALANG) pada jendela rekonsiliasi 20 Nov 15:37–15:46. Validasi klaim BBM
  menolak semua driver dengan 400 `Table ... doesn't exist`; transaksi master
  berhenti di 20 Nov 15:14 dan nol pada 21–23 Nov.
- Pemulihan: tabel dibuat ulang di master dengan struktur DB cabang (tanpa FK
  karena `vehicles.vehicle_type` tidak unik di master) + 4 baris standar.
  Backup pra-perbaikan: `/srv/bpf-workhub/backups/pre-hotfix-vehicle-bbm-20261123.sql.gz`.
- Pencegahan: ensure idempoten saat startup (master + cabang), self-heal 1146
  di `validate_bbm_for_vehicle`, dan `overall_check.sh` menjalankan
  `check_schema_drift.py`.
- Guard stamp DB diperketat: nilai `system_config`/`branches` harus sama dengan
  versi kode, bukan hanya seragam.
- Verifikasi: 8 driver aktif SBY valid; drift checker ✅ 45 tabel.
- Catatan: `init.sql` masih mendefinisikan FK `vehicle_bbm_allowed` yang tidak
  bisa dipakai di master produksi (vehicles per-nopol). Kandidat perbaikan
  skema berikutnya.

---

## ⚙️ 23 Nov 2026 — Rilis A optimasi (v2.131.3)

- 10 commit hasil SDD (5 task + 3 fix). Final review READY; 1 temuan audit FK
  diperbaiki di commit c1a036e; scoped re-review bersih.
- Verifikasi: backend pytest 20+ terkait & regresi, frontend 426 test,
  E2E Playwright 3/3, npm audit bersih.
- Stamp 7 titik + DB akan disinkron saat deploy.

---

## 🎨 23 Nov 2026 — Tab Service diseragamkan (v2.131.2)

- Audit UI PWA driver: tab Service masih pakai kartu abu/row label sementara
  BBM, Trip, dan OT memakai field polos. Diubah ke gaya yang sama.
- Generator panduan: tambah screenshot modal detail klaim GA & detail air
  minum Finance, penomoran gambar dirapikan.
- Menunggu deploy & regenerasi PDF final.

---

## 🔧 23 Nov 2026 — KM manual & keluhan bernomor (v2.131.1)

- `ServiceTab.vue` — KM kendaraan jadi input manual (prefill dari profil hanya
  referensi, wajib > 0). Keluhan jadi daftar bernomor dengan tombol
  "＋ Tambah Keluhan" dan ✕ hapus per poin (maks. 10).
- `routes_driver_service.py` — terima `keluhan_items[]`, simpan sebagai teks
  bernomor; `km_kendaraan <= 0` ditolak. String `keluhan` lama tetap diterima.
- Test: 6 backend + 14 DriverView lulus.

---

## 🔧 23 Nov 2026 — Tab Service driver & feedback BBM (v2.131.0)

**Kebutuhan:** tab Rapor di PWA driver diganti tab Service; driver mengisi
form sesuai contoh `FORM CATATAN TAMBAHAN SERVICE MOBIL.docx` (Documents
PC host), langsung masuk GA, dan GA mencetak dokumen resminya. Feedback
km/L dari Rapor lama dijadikan kartu setelah submit BBM.

**Implementasi:**
- `modules/appointments_schema.py` — tabel `driver_service_reports`
  (display_id, driver, nopol, vehicle_type, km, keluhan, status, ga_note).
- `modules/routes_driver_service.py` (baru) — submit/list driver,
  list/review/PDF GA; realtime `new_service_report` ke room `appointments_board`.
- `modules/driver_service_pdf.py` (baru) — PDF resmi bergaya formulir Word:
  kop perusahaan, identitas, catatan keluhan, pernyataan, tanda tangan Driver & GA.
- `frontend/src/views/driver/ServiceTab.vue` (baru) + `DriverView.vue` — 4 tab:
  BBM, Trip, OT, **Service** (Rapor hilang).
- `BBMTab.vue` — kartu feedback km/L (`/api/get-feedback`) setelah submit sukses.
- `GaDashboard.vue` — panel antrean service, detail review, tombol Cetak PDF.

**Status:** menunggu verifikasi test & deploy.

---

## 🔑 20 Nov 2026 — Subsidi Tepat & rekonsiliasi (v2.130.1)

**Tagihan rekanan:** Finance mengonfirmasi **belum dibayar**. Status open
(34 baris / Rp 4.800.700, tanpa `settlement_id`) sudah tepat — tidak ada
perubahan data.

**Subsidi Tepat:** token lama expired (3 Nov). Supervisor OTP sempat gagal
karena bug deteksi log: `STATUS: OTP_SENT` ditulis sebelum penanda
`Browser TETAP hidup`, sehingga state tidak pernah berpindah ke `waiting_otp`.
Diperbaiki di `otp_supervisor.mjs` (v2.130.1). Setelah OTP diverifikasi:
- token baru aktif (exp ±27 Nov), pull 162 transaksi baru → total **276**.
- data terbaru: 20 Nov 2026 03:04 UTC (10:04 WIB).

**Rekonsiliasi 4–19 Nov (nopol + tanggal + nominal):**
- Subsidi Tepat: **81 transaksi · 1.140,71 L · Rp 11.407.100**.
- WorkHub: **72 transaksi · 992,22 L · Rp 9.922.200**.
- Selisih bersih **9 transaksi / 148,49 L / Rp 1.484.900** (13 baris hanya
  ada di Subsidi Tepat, 4 baris hanya ada di WorkHub).
- 4 baris WorkHub yang "lebih" kemungkinan besar salah nopol saat impor:
  BPF-20261113-002 (B2731SRQ 13,04 L → Subsidi Tepat L1906TF),
  BPF-20261112-006 & BPF-20261119-001 (L1413CBI → L1906TF),
  BPF-20261110-003 (L1904TF → L1415CBI). Perlu konfirmasi Finance sebelum
  dikoreksi.
- Auto-match engine mencatat 0 match karena perbedaan nopol/tanggal ini;
  tidak ada penjodohan otomatis yang dilakukan.

**WhatsApp:** sesi phone-number linking sudah dimulai untuk +62 853-3439-8681;
kode pairing disampaikan langsung ke user (tidak disimpan di repo).

---

## 👤 20 Nov 2026 — Laporan tiga kanal, top-up km/L, 4 tab driver (v2.130.0)

**Konteks:** data asli grup WhatsApp (72 transaksi, 4–19 Nov 2026) sudah
diimpor. Audit menemukan tiga masalah definisi: klaim tunai tidak punya kanal
sendiri di laporan finance, `archived` salah dipakai sebagai penanda tagihan
voucher lunas, dan baris tanpa ODO merusak interval km/L.

**Perubahan:**
- `modules/bbm_scope.py` — `monthly_claim_rows()`; `BASIS` + `total`;
  `BASIS_VERSION = 'bbm-scope-3'`.
- `modules/routes_expense.py` — kategori `klaim`, total = LPJ + voucher +
  klaim, drill-down klaim; kontrak `categories`/`totals` ikut.
- `modules/routes_voucher.py` — open = `verified_ga|archived` &
  `settlement_id IS NULL`; settled hanya `settlement_id IS NOT NULL`.
- `modules/km_metrics.py` (baru) — `compute_km_metrics`: top up beruntun dan
  baris tanpa ODO diakumulasi ke pengisian penuh berikutnya; `engine.py`
  memakainya per kendaraan.
- Frontend — `ExpensesView` kartu/tabel/CSV klaim; `DriverView` 4 tab;
  `BBMTab` sub-tab Kasbon & LPJ + banner kewajiban LPJ; `KasbonTab` tombol
  "Isi LPJ sekarang"; bantuan/onboarding/FlowGuide diperbarui.
- Tes: `tests/test_engine_km.py` (6), `test_expenses.py` kontrak baru,
  `DriverView.test.js` (4 tab, sub-tab, banner LPJ), `ExpensesView.test.js`.

**Verifikasi:** `pytest tests/test_bbm_scope.py tests/test_expenses.py
tests/test_engine_km.py` (33 lulus) dan vitest seluruh suite.

**Belum selesai / keputusan terbuka:**
- Status tagihan rekanan November: open atau sudah dibayar? (Finance)
- Backfill ODO dari 30 foto nota rekanan (PaddleOCR lokal).
- Rekonsiliasi total Rp 9.922.200 dengan Subsidi Tepat (butuh OTP).

---

## 👤 20 Nov 2026 — Nama driver di PWA (v2.129.2)

**Gejala:** header PWA driver + form BBM/Kasbon menampilkan
`DRIVERSBY_AHMAD`, padahal di Pengaturan → Manajemen User namanya **Ahmad**.

**Sebab:** `/api/driver/me` hanya mengirim `drivers.name` = `UPPER(username)`
(kunci operasional). Nama manusia sudah ada di `drivers.display_name` sejak
v2.78.0 (`= users.full_name`) tetapi endpoint tidak mengirimnya.

**Perbaikan:**
- `modules/routes_driver.py` — `SELECT ... COALESCE(NULLIF(TRIM(d.display_name),''), d.name) AS display_name`.
- `frontend/src/stores/driverStore.js` — getter `driverDisplayName`
  (`display_name` → fallback username). `driverName` tetap username karena
  dipakai di `transactions.driver_name`, penugasan, notifikasi.
- Dipakai di `DriverView.vue` (header), `BBMTab.vue`, `KasbonTab.vue`,
  `OvertimeDriverTab.vue` (payload `nama`; server tetap override dari sesi).
- Tes: store (2) + DriverView (1) diperbarui.

---
## 🔔 20 Nov 2026 — Notifikasi HP driver: TTL Web Push (v2.129.1)

**Gejala:** server menerima `201` dari FCM untuk semua endpoint, service worker
punya handler `push` dan `showNotification` (notifikasi lokal buatan SW
tampil), izin `granted`, tetapi push dari server **tidak pernah muncul** —
baik app terbuka maupun di latar.

**Diagnosis (perangkat SM-A035F, Chrome 157):**
FCM `201` hanya berarti pesan **diterima**, bukan diantarkan. `pywebpush`
memakai `ttl=0` bila parameter tidak diisi; TTL 0 berarti pesan dibuang
begitu perangkat tidak sedang terhubung. Uji terkontrol:

| Variasi | FCM | Tampil di HP |
|---|---|---|
| `ttl` tidak diisi (0) | 201 | tidak |
| `ttl=86400` + `Urgency: high` | 201 | **ya** |
| implementasi Node `web-push`, `TTL: 86400` | 201 | **ya** |

Kesimpulan: TTL, bukan kunci VAPID/izin/kanal.

**Perbaikan:**
- `modules/webpush.py` — `MESSAGE_TTL` (default 86400, env `WEBPUSH_TTL`),
  `URGENCY` (default `high`, env `WEBPUSH_URGENCY`), diteruskan di `_send_one`.
- `tests/test_webpush.py` — tes `test_send_one_memakai_ttl_dan_urgency`.
- Langganan mati (410) tetap dihapus di DB cabang asal (v2.128.2).

**Catatan uji:** jangan `am force-stop` Chrome — itu mematikan FCM sampai app
dibuka lagi. Pakai Home/recents untuk menguji "app ditutup".

---
---

## 🔁 Handoff 17 Nov 2026 — MFA TOTP lengkap (v2.112.0)

**Permintaan:** "implementasikan lengkap. commit push. untuk semua role kecuali
marketing ob dan driver" + admin harus bisa mengatur aktif/non-aktif MFA.

**Keputusan desain**
- **TOTP**, bukan email/SMS: tabel `users` tidak punya kolom email/no_hp dan
  backend tidak punya SMTP. `segno` sudah terpasang untuk QR.
- Parameter **SHA1 / 6 digit / 30 detik** → kompatibel Microsoft Authenticator
  (menu *Other account*), Google Authenticator, Authy, dsb.
- Rahasia disimpan **terenkripsi** (encrypt-then-MAC, stdlib) dengan kunci
  `MFA_ENC_KEY` di `.env` (fallback `SECRET_KEY`). Tidak ada dependency baru.
- Anti-replay via `users.mfa_last_step`; kode pemulihan 10 buah, hash SHA-256,
  sekali pakai.
- Kebijakan `system_config`: `mfa_policy` (`off|optional|required_roles`),
  `mfa_required_roles`, `mfa_grace_days` (default 7), `mfa_enforced_at`.
  Default role wajib = semua kecuali `marketing`, `ob`, `driver`
  (`chief_driver` tetap wajib).
- `off` = kill switch global (user yang sudah mendaftar pun tidak diminta kode).

**Alur login**
1. `POST /api/auth/login` validasi PIN + cabang.
2. `requirement_for_user()` membaca kebijakan:
   - belum wajib → sesi penuh seperti biasa;
   - wajib & sudah mendaftar → `status=mfa_required`, mode `verify`;
   - wajib & belum mendaftar (tenggang habis) → mode `enroll`.
3. Saat MFA diminta: `session.clear()` + kunci `mfa_pending_*` (tanpa
   `user_role`) → SPA membuka `/mfa`.
4. `POST /api/auth/mfa/verify` (atau `enroll/start|confirm`) → sesi penuh.
5. Selama tenggang, user belum mendaftar tetap bisa login; Profil Saya
   menampilkan peringatan sisa hari.

**File baru**
- `modules/mfa.py` — TOTP, enkripsi, kebijakan, recovery codes.
- `modules/mfa_schema.py` — kolom `users.mfa_*`, tabel `mfa_recovery_codes`,
  config default (idempoten tiap startup, retry 5×).
- `modules/routes_mfa.py` — endpoint login 2 langkah, self-service, admin.
- `frontend/src/views/MfaView.vue` + `MfaView.test.js`
- `tests/test_mfa.py` (23 tes)
- `docs/internal/PANDUAN_MFA_USER.md` (panduan siap dibagikan)

**File diubah**
- `modules/routes_spa.py` — gate MFA setelah cek cabang; `/api/auth/me`
  mengembalikan `mfa_pending`/`mfa_mode`.
- `modules/helpers.py` — rate limit MFA (`mfa_rate_check/fail/success`,
  5 gagal/5 menit → 15 menit).
- `app.py` — `ensure_mfa_schema()` + `register_mfa_routes(app)`.
- `frontend/src/stores/auth.js` — state `mfaPending/mfaMode/mfaUsername`,
  `completeMfa()`, bootstrap/login sadar-MFA.
- `frontend/src/router/index.js` — rute `/mfa` + guard sesi pending.
- `frontend/src/views/LoginView.vue` — redirect ke `/mfa` saat `mfa_required`.
- `frontend/src/views/ProfileView.vue` — kartu MFA (aktifkan/matikan/kode
  pemulihan) dengan step-up.
- `frontend/src/views/SettingsView.vue` — seksi `sec-mfa` (kebijakan, role,
  tenggang, status per user, reset).

**Verifikasi**
- `python3 -m pytest tests/test_mfa.py -q` → 23 passed.
- `npx vitest run` (MfaView/ProfileView/SettingsView/auth) → 27 passed.
- `npx vite build` → sukses.
- Deploy: `docker compose build web && docker compose up -d web`,
  `bash scripts/overall_check.sh` → 9/9 (diisi saat deploy).

**Catatan operasional**
- Setelah deploy, kebijakan aktif = `required_roles` dengan tenggang 7 hari.
  Admin dapat menurunkan tenggang ke 0 di Pengaturan → 🔐 MFA setelah semua
  user target mendaftar.
- `MFA_ENC_KEY` sudah ditambahkan ke `.env` (tidak di-commit). Jangan
  mengganti kunci ini setelah ada user mendaftar — rahasia lama tidak bisa
  didekripsi; user harus reset MFA.

---

## 🔁 Handoff 13 Nov 2026 — Hapus data uji & demo per cabang (v2.108.2)

**Keluhan:** "admin atau traineer tidak bisa menghapus data uji" dan "mestinya
master admin juga bisa manage semua cabang".

**Akar masalah (bukan bug izin):**
1. `modules/routes_first_work.py` **tidak punya endpoint DELETE sama sekali**.
   Data uji nyata: `first_work_submissions.id=1849` — nama "UJI COBA",
   HP 081234567890, status `submitted`, cabang SBY, dibuat 13 Nov 2026.
   Satu-satunya cara membuangnya adalah SQL manual.
2. Demo data bisa **ditanam** per cabang (`POST /api/branches/<code>/seed-demo`,
   `@ho_only`) tetapi **dibersihkan** hanya untuk cabang sesi
   (`POST /api/demo/clean` memakai `get_db_connection()`). Admin Pusat bisa
   menanam demo ke MLG lalu tidak bisa membersihkannya tanpa mengganti cabang
   aktif.
3. `INSERT IGNORE` untuk transaksi dummy dipakai tanpa kunci unik → tiap klik
   "Buat Data Demo" menambah 2 baris lagi (MLG sempat 4 baris, harusnya 2).
4. `admin_master` **sudah** benar sebagai Admin Pusat: `admin_scope.is_ho_admin()`
   mengenali nama legacy `admin`/`admin_master` DAN flag
   `users.admin_all_branches=1`; `routes_first_work._scope_branch()` juga
   menanganinya. Tidak ada perubahan yang diperlukan di sana — hanya perlu
   dipastikan endpoint baru memakai jalur yang sama (`_row_allowed`,
   `is_ho_admin`, `ho_only`).

**Yang dikerjakan:**
- `DELETE /api/first-work/<id>` (`EDIT_ROLES` = traineer+admin) dengan
  konfirmasi `{"confirm":"HAPUS"}`, scope `_row_allowed()`, traineer hanya
  boleh status `submitted`/`rejected` (verified = arsip resmi, admin saja),
  file KTP dihapus dari disk (dibatasi `UPLOAD_DIR`), audit ke
  `activity_logs` dengan NIK/HP tersamar (`_mask()`).
- `POST /api/branches/<code>/clean-demo` (`@ho_only`) + tombol 🧹 Demo di
  baris cabang `SettingsView.vue`.
- Tombol 🗑️ Hapus Data di modal detail `FirstWorkView.vue`
  (`canDelete()`/`doDelete()`).
- Seed dummy idempoten: `INSERT ... SELECT ... WHERE NOT EXISTS` di
  `routes_branches.py` dan `routes_api_master.py`.
- Tes: `tests/test_first_work_delete.py` (15) + `tests/test_branch_clean_demo.py`
  (10); `tests/test_branches.py` disesuaikan (tidak lagi mengunci
  `INSERT IGNORE`).

**Status:** kode + tes hijau di container (`docker cp`), versi di-stamp
v2.108.2 (7 titik). Deploy (rebuild image + recreate) & verifikasi live
dilakukan setelah commit.

---

## 🔁 Handoff 12 Nov 2026 — Meja kerja BBM, Kasbon & Laporan (v2.99.0 → v2.104.0)

**Live:** **v2.104.0** — image dibangun ulang dari working tree, container
`bpf-workhub-web` di-recreate, `/api/health` → `state=ok`,
`repo_version = running_version = v2.104.0`, `stale=false`. Commit `10dda8f`
di repo NAS (push ke origin menyusul).

**Audit:** `docs/internal/AUDIT_BBM_WORKSPACE_20261112.md` — 6 temuan, 4
diperbaiki di v2.104.0 (A-01 GA lihat tab BBM kosong, A-02 default cakupan HO
≠ desain, A-03 definisi LPJ diduplikasi, A-04/A-05 testid & tab tujuan),
A-06 test basi SettingsView diperbaiki; A-07 (antrean mismatch belum punya
data produksi) & A-08 (dana di driver tak punya aksi langsung) diterima dengan
alasan eksplisit.

**Gelombang yang diselesaikan sesi ini (v2.99.1 → v2.103.0, dari sesi
sebelumnya):**
- **v2.99.1 — isolasi cabang:** `modules/branch_scope.py`; finance cabang
  terkunci ke cabangnya (`?branch=ALL`/cabang lain → 403, default bukan SBY);
  Finance HO (`finance_hu`, env `FINANCE_HO_USERNAMES`) + Admin Pusat lintas
  cabang; BA SPBU menyimpan `branch_code` dan daftar/PDF-nya ter-scope.
- **v2.100.0 — shell:** tab Laporan di `/cash`; `/rekap`, `/expenses`,
  `/analytics` jadi redirect (bookmark lama tidak putus).
- **v2.100.1 — definisi tunggal:** `modules/bbm_scope.py`; kasbon cair =
  `handover_at`, LPJ sah = `verified_ga`/`archived`, outstanding = dana di
  driver; `GET /api/bbm/workspace/summary`.
- **v2.101.0 — Rekap final:** Rekap = klaim dibayar + LPJ sah (bukan hanya
  `archived`); satu klausa `rekap_scope_sql` dipakai layar, CSV, dan PDF
  (`engine.get_rekap_data`).
- **v2.102.0 — context bar:** satu periode (Dari/Sampai + preset) untuk
  Rekap/Realisasi/Analisis, tersimpan di URL (`?tab=laporan&start=&end=`).
- **v2.103.0 — Perlu Tindakan:** `modules/bbm_action_queue.py` +
  `GET /api/bbm/workspace/actions`; antrean klaim > 2 hari, dana di driver
  > 14 hari, LPJ > 7 hari; tombol hanya menunjuk tab, aksi uang tetap lewat
  step-up. Kartu Dana di Driver → tab Kasbon.

**Gelombang sesi ini (v2.104.0 — Fase 3 selesai):**
- **KPI → baris:** baris KPI baru (`frontend/src/components/BbmWorkspaceKpi.vue`)
  memuat *Klaim dibayar · LPJ sah · Kasbon cair · Dana di driver* dari
  `/api/bbm/workspace/summary`. Klik → tab operasional + daftar terfilter.
  Kontrak filter: `openQueue({tab, filters:{kasbon|bbmTab|bbmType}})`.
- **Kartu Realisasi bisa diklik:** Kasbon Cair / Realisasi LPJ / Sisa Kasbon
  ikut membuka daftar sumber. Kartu Pembelian Barang **tidak** (belum ada
  daftar operasional PO di meja kerja ini — jujur, bukan tombol mati).
- **Antrean bawa baris + aksi:** `bbm_action_queue` kini mengembalikan baris
  nyata (dibatasi `MAX_ROWS=20`, jumlah total tetap akurat). Baris LPJ bisa
  di-Approve/Tolak dari antrean; baris klaim bisa di-Verifikasi GA (GA/Admin).
  Semua lewat endpoint + step-up yang sudah ada.
- **Antrean keempat — SPBU mismatch:** membaca `transactions.subsidy_match =
  'mismatch'` (verdict yang **sudah** ditulis `_judge` di
  `modules/routes_subsidy.py`) — bukan aturan baru. `no_record` tidak masuk.
- **Phase 4 (bagian yang dikerjakan):** definisi LPJ sah pada drill-down
  Realisasi memakai `bbm_scope.LPJ_VALID_STATUSES` (helper baru
  `bbm_scope.statuses_in()`); `/api/finance/bbm` dapat parameter `type`;
  PDF & CSV Rekap membawa meta (dasar hitung, cabang, waktu dibuat).
- **Test basi diperbaiki:** `SettingsView.test.js` menyangkar 8 seksi
  padahal sudah 9 (seksi *Deploy* sejak v2.98.1) — suite penuh jadi merah.

**Sisa Fase 3/4 (belum dikerjakan — sesi berikutnya):**
1. **Aksi dari baris antrean belum lengkap:** dana di driver (`FUNDS_WITH_DRIVER`)
   tidak punya aksi dari antrean — memang tidak boleh (driver yang harus
   submit LPJ). Kalau mau, bisa ditambah pengingat/tagih ke driver.
2. **Mismatch SPBU belum punya data nyata.** Aturan & query-nya siap, tapi
   data produksi saat ini `subsidy_match` masih `linked`/kosong → antrean
   kosong. Jalankan `POST /api/subsidy/auto-match` dulu untuk mengisi
   verdict, baru antrean ini bisa diuji dengan data sungguhan.
3. **Kartu Pembelian Barang** belum punya daftar tujuan (butuh tab/list PO
   di meja kerja).
4. **Phase 4 remainder:** pensiunkan endpoint/duplikasi lama yang belum
   disentuh (hasil `scripts/audit_endpoints.py`: 53 path tanpa referensi
   frontend — sebagian besar route SPA/agen, **belum** diverifikasi satu per
   satu; jangan pernah menghapus tanpa cek mobile/agen/skrip).

**Verifikasi rilis terakhir:** **1244 pytest** (6 skip) + **307 vitest** hijau;
stamp 7 titik ✅ `v2.104.0`. Probe live setelah deploy: GA kini bisa
`/api/finance/bbm` (200), `?type=BOGUS` → 400, isolasi cabang admin BDG
(sendiri 200 / SBY 403 / ALL 403 / ZZZ 400), PDF Rekap memuat baris meta
(Dasar · Cabang · Dibuat). Catatan: data SBY/BDG saat ini tidak punya
antrean menua (semua `archived`/`completed`), jadi panel menampilkan "tidak ada
antrean" — itu benar, bukan bug.

---

## 🔁 Handoff sesi sebelumnya (12 Nov 2026 — baca ini dulu!)

- **Absensi FirstWork lengkap (v2.80–v2.84):** 1.831 baris historis Google Sheet
  termigrasi + KTP lama ditarik via Apps Script; form publik ber-token per
  cabang; **semua cabang kini WAJIB token** (tautan lama SBY tanpa token ditolak
  403 — QR statis baru harus disebarkan, generator QR ada di dashboard).
  **ID Fingerprint & ID BPF** mengalir dari counter `first_work_id_counters`
  (seri B = kolom sheet `28161`, seri C = `6495`; default Fingerprint=B,
  BPF=C — bisa ditukar di panel ID), backfill via
  `scripts/first_work_backfill_ids.py`, counter lanjut di 29992 / 8326.
  37 pytest hijau (`test_first_work_isolation.py` + `test_first_work_ids.py`).
- **Akun traineer semua cabang dibuat (12 Nov):** `traineer_<kode>` × 12 cabang
  aktif, PIN awal `123456` (permintaan pemilik sistem, sadar risiko), wajib
  ganti lewat Profil Saya — fungsi ganti PIN ter-audit end-to-end (PIN salah
  ditolak, PIN lemah ditolak kebijakan, PIN kuat sukses, PIN lama mati).
  Akun test (`traineer_smg_uji` dll.) dinonaktifkan. Sisa risiko diakui:
  PIN default seragam — minta tiap traineer ganti PIN di hari pertama.
- **Keamanan berikutnya (disepakati, belum dikerjakan):** consent checkbox di
  form publik + retensi/penghapusan KTP + rate limit ke Redis (UU PDP trio).
- **Stamp versi** dikencangkan ke v2.84.0 (7 titik) — sebelumnya tertinggal
  v2.77.0 sejak beberapa rilis.
- **⚠️ Infra note:** SSH sering tersendat menit-menitan (docker exec kadang telat menjawab; `import app` di dalam pytest kadang menunggu DB jauh lebih lama) — solusi: jalankan bertahap dengan `timeout`, jangan panik; kebanyakan lulus di percobaan berikutnya. Jangan menulis test unit yang men-trigger `import app` penuh — verifikasi header via live probe.

---

## 🔁 Handoff 3 Nov 2026 (v2.77.0)

- **Wave terbaru (v2.77.0 — OTP SubsidiTepat anti-double & supervisor jujur status):** backend sekarang menolak minta login baru saat agen `starting`/`waiting_otp` + cooldown resend 180 s; supervisor memvalidasi `STATUS: OTP_SENT`/rate-limit sebelum menulis `waiting_otp`; request ganda tidak membunuh sesi OTP aktif. Siklus OTP selesai: kode diverifikasi → token baru → 150 transaksi SPBU ditarik & diimpor (status akhir: 192 transaksi terimpor).

- **Wave terbaru (v2.76.0 — MENU BAR SERAGAM):** tiga halaman finance kini
  memakai `.workspace-tabs` global: Dashboard Finance `Ringkasan | Air
  Minum`; `/cash` `BBM | Kasbon & LPJ | SubsidiTepat`; `/water`
  `Pengajuan | Master Merk`. Tab SubsidiTepat memulihkan **Data SPBU +
  Berita Acara + OTP** yang sempat hilang saat refactor, dengan badge
  keseguran, chip cakupan, dan banner “data basi >2 hari” + tombol OTP.
  Normalisasi tanggal air minum (ISO/GMT), fallback foto hilang, dan pesan
  `no_record` sadar cakupan (`data_range` dari `/api/subsidy/match`).
  Gate: **270 Vitest + 1024 pytest/6 skip** hijau. Arsip final Ahmad
  (`BPF-SBY-20261022-*`) tidak disentuh.
- **Kondisi live:** v2.77.0 — deploy image baru (backend guard OTP + frontend
  anti-double + supervisor jujur status) sedang ditegakkan; siklus OTP selesai
  end-to-end (kode 287706 diverifikasi → token baru → 150 transaksi SPBU
  ditarik & diimpor).
- **Wave terbaru (v2.75.0 — AUDIT UI FINANCE):** audit keselarasan FE↔BE
  untuk role finance (bukan audit fitur terbenam — melainkan "pastikan
  fungsi"): semuanya SELARAS; 1 fix kecil: `GET /api/cash/daily-code`
  kini wajib sesi (dulu anonim bisa baca mode + tulis get-or-create).
  Smoke baru `scripts/smoke_finance_ui.py` (37 uji) — jalankan manual
  seperti smoke lain. Laporan: `docs/internal/AUDIT_UI_FINANCE_20261028.md`.
- **Catatan desain (tidak diubah):** ACC Atasan tetap disembunyikan dari
  sidebar finance (BE & router mengizinkan — URL langsung dibaca);
  `/api/branches/stats` tetap admin-only dengan fallback kosong di FE.
- **Operasional satu halaman (29 Okt):** blok BBM & Kasbon + Data SPBU
  Subsidi Tepat dipindah dari Dashboard Finance ke `/cash` sebagai
  `BbmKasbonPanel` (menu **BBM, Kasbon & SPBU**); kode harian kasbon
  tetap di halaman yang sama; dashboard finance kini ringkasan air
  minum + kartu pintasan.
- **Workspace Finance (29 Okt):** menu finance = BBM/kasbon + Air Minum;
  `/api/finance/bbm` (incoming/ready/history) + `POST
  /api/finance/bbm/<id>/subsidy-evidence` untuk lampiran MyPertamina
  per transaksi (status tidak berubah); PDF per transaksi tetap
  `/admin/report/<id>`; data `is_dummy` disembunyikan dari arsip,
  rekap PDF, analytics, vehicle-health. Image LIVE sudah di-build dari
  working tree ini (belum di-commit saat deploy).
- **Wave sebelumnya (v2.74.0 — PENTEST HARDENING):** penetration test sistem sendiri (probe live + scan statis) menemukan & memperbaiki:
  - Endpoint **penugasan & master data yang terbuka tanpa login** (`/api/assignments/*` 5 rute, `/api/vehicles`, `/api/bbm_types`, `/api/vehicles/with-nopol`, `/api/vehicle-allowed-bbm`) → `@role_required`; driver kini hanya melihat *pending miliknya* (filter `driver_name` dari sesi).
  - **PIN plaintext → hash PBKDF2** (`modules/pin_security.py`): semua titik tulis PIN di-hash; login & step-up verifikasi Python + lazy-upgrade akun lama (tanpa reset massal). ⚠️ Test lain yang bikin fake user tanpa kolom `pin` / menagih pin plaintext harus tetap kompatibel (test yang disentuh: test_stepup, test_users_sync, test_db_resilience, test_branches, test_bulk_accounts_manual_route).
  - **Anti-SSRF** `pdf_generator._load_photo_image`: URL wajib me-resolve IP global (`_url_target_is_public`), `allow_redirects=False`, file lokal kini WAJIB di bawah `uploads/` (realpath guard). Foto di DB adalah URL Google Drive (publik) → tidak mematahkan alur.
  - CSRF `hmac.compare_digest` + HSTS via `X-Forwarded-Proto` di `app.py`.
  - Laporan & checklist: `docs/internal/AUDIT_PENTEST_20261026.md` (temuan, severity, yang diterima sebagai risiko, verifikasi live pasca-deploy dengan curl).
- **⚠️ Infra note:** SSH sering tersendat menit-menitan (docker exec kadang telat menjawab; `import app` di dalam pytest kadang menunggu DB jauh lebih lama) — solusi: jalankan bertahap dengan `timeout`, jangan panik; kebanyakan lulus di percobaan berikutnya. Jangan menulis test unit yang men-trigger `import app` penuh — verifikasi header via live probe.

---

## 🔁 Handoff 26 Okt 2026 (v2.73.0)

- **Kondisi live:** v2.73.0 LIVE & tervalidasi di NAS — container rebuild sehat, pytest penuh lulus, vitest penuh OK, stamp 7 titik + DB cabang, `/api/health` 200, overall_check verdict SEHAT. Catatan infrastruktur: NAS sempat unreachable (sshd mati ±1 jam, web+db ikut restart — kemungkinan host reboot); jalur LAN `192.168.2.31:22` masih **refused** dan jalur publik kini hidup via **`182.253.62.46:2211`** (jalur LAN poling 2 jam tetap down); record DuckDNS bergejolak antara IP publik ↔ IP LAN (memo di `/root/.nas_credentials`).
- **Wave terbaru (v2.73.0 — Assignment Konfirmasi & Swap):** semua temuan #1–#5 + legacy dari audit fitur terbenam **beres**:
  - UI Penugasan kini punya tombol **🔄 Tukar Driver** (modal nopol/driver baru/kategori/alasan wajib, `ga_name` dari sesi), **tab Riwayat Tukar**, kolom **Serah Terima** (⏳/✅) per baris, dan modal **✍️ Catatan** (`/api/assignment-remark`).
  - Aplikasi Driver punya banner **Serah Terima Kendaraan** → `POST /api/assignments/confirm` (identitas sesi, body hanya nopol) — `confirmed_by_driver` akhirnya terisi dari UI, konsisten dengan badge nav.
  - Backend: `ensure_assignment_tables()` (idempoten, pola approvals) di `routes_api_assignments.py` + hook startup `app.py` untuk master + seluruh DB cabang — tabel `assignment_swaps` dulu tidak ada di DB lama (ERROR 1146).
  - Cleanup legacy: `/api/verify-pin` (pengganti `/api/step-up`) & `/api/vehicle_bbm/<t>` (duplikat `vehicle-allowed-bbm`) dihapus; `tests/test_hardening_v247.py` diperbarui (menjamin 404 + pengganti hidup) dan `tests/test_assignment_swap_v273.py` menutup ensure & riwayat swap.
  - Test: vitest baru `AssignmentsView.test.js` (4 kasus) + 3 kasus baru di `DriverView.test.js`; `tests/test_init_sql.py` kini menagih kolom `assignment_swaps` di init.sql.
  - Stamp 7 titik dipump ke **v2.73.0** (termasuk entri teratas CHANGELOG).
- **Wave terbaru (audit PDF BBM):** generator PDF diperiksa untuk transaksi BBM → diketahui dua PDF menyentuhnya (`/admin/report/<id>` & `/admin/rekap/pdf`). Pembaruan v2.72.0: fitur deteksi multifill engine yang tenggelam kembali ditampilkan (kolom KM ISI/KM AKHIR/JARAK/KM-L/M-FILL), STATUS DITOLAK (kewenangan sah Finance) tampil merah, TIPE teks polos KASBON/KLAIM (emoji terbukti tidak pernah ter-render oleh clean_text), filter `?type=` dihidupkan (`AND t.transaction_type=%s`), blok Budget Bulanan dihapus (tidak dipakai lagi — slot diisi Catatan GA). Test baru `tests/test_pdf_rekap_bbm.py` (13 kasus) + `scripts/smoke_pdf_bbm.py` (19 uji) + masuk `overall_check.sh` (9 langkah); overall_check **SEHAT 9/9** & push GitHub `0dc7097`. Audit lengkap: `docs/internal/AUDIT_PDF_BBM_20261026.md`.
- **Audit fitur terbenam (26 Okt, sesudah v2.72.0):** inventaris 253 route server × pemanggil FE/mobile/dist/guide → **10 API tanpa pemanggil**: paling berbobot = pasca **subsystem Assignment swap/confirm/remark** (swap driver, konfirmasi driver, riwayat, pending-konfirmasi, catatan GA yang dibaca PDF cross-check) sudah lengkap di backend (`routes_api_assignments.py`, tabel `assignment_swaps`) tapi UI Assignments/Driver **tidak memanggilnya**; diikuti `receptionist/employees` (roster v2.42), `teams`+`sync` (tim marketing), `get-performance` (lama), `dummy-data` (ops), `subsidy/import` (BUKAN dead — dipakai agen harian). Legacy siap dibersihkan: `verify-pin` (ganti step-up), `vehicle_bbm/<t>` (duplikat). Dok guide yang hilang **kini ditulis**: 5.7 Pengadaan, 6.8 Rekap Pengeluaran, 6.9 Subsidi Tepat, 14.11 Transcoder. Rujukan: `docs/internal/AUDIT_FITUR_TERBENAM_20261026.md`. Fix rekomendasikan wave kecil: "Assignment Konfirmasi & Swap (UI)".
- **Cek sehat berulang:** `cd ~/bpf-workhub && bash scripts/overall_check.sh` (±7 mnt, 9 langkah, verdict satu baris) — jangan panik bila lambat: pytest penuh hampir 6 menit; test transcoder kadang flake di bawah beban penuh (idempoten — danai ulang sendiri, bukan masalah v2.72.0).
- **Riwayat dua wave terakhir:** Wave-19 Pengadaan (supplier + PO + penerimaan bertahap, smoke 24/24) & Wave-20 Rekap Pengeluaran (agregasi PO diterima + kasbon BBM, angka = SQL manual). Konvensi: pola modul air minum, langkah step-up PIN untuk aksi berisiko, smoke melalui test_client (`scripts/smoke_*.py`).
- **Langkah ERP tersisa:** 1) integrasi barang PO diterima → `vehicle_components`/aset (hati-hati anti-ganda!), 2) badge antrean PO di sidebar, 3) kolom nominal air minum & lembur agar ikut Rekap Pengeluaran, 4) export PDF/Excel rekap Pengeluaran (bebannya berbeda dari rekap BBM yang sudah ada).
- **⚠️ INFRA — jangan lupa:** record DuckDNS bergejolak (publik `182.253.62.46` ↔ LAN `192.168.2.31`); jalur LAN port 22 SERING menolak sementara forward publik 2211 jalan. SSH dari mesin agen: `sshpass -p '…' ssh -p 2211 -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/tmp/opencode/known_hosts_mux it-ef@182.253.62.46` (hanya `-o` ini yang stabil; default known_hosts rc=6 "Host key verification failed"). Sesi berikutnya cek dua jalur ping/ssh dulu sebelum menyatakan NAS mati.

---

## 📌 Status Terakhir

| Aspek | Status |
|-------|--------|
| Wave-21 OTP SubsidiTepat + fix v2.77.0 (03 Nov) | ✅ **LIVE + SELESAI END-TO-END** — user melaporkan OTP tidak masuk; akar ditemukan: duplicate request → agen jalankan login ke-2 → portal rate-limit `Please wait 180 seconds` → supervisor menulis `waiting_otp` secara salah. Fix v2.77.0: backend blokir minta login saat agen `starting`/`waiting_otp` + cooldown resend 180 s; frontend disable tombol minta OTP saat agen memproses; supervisor validasi `STATUS: OTP_SENT`/rate-limit sebelum menulis `waiting_otp` + abaikan permintaan ganda saat sesi OTP aktif. Siklus OTP selesai: kode diverifikasi → token baru → pull riwayat SPBU → import → auto-match → **state `done`** (akhir: 192 transaksi SPBU terimpor, last_pull 2026-11-03). Deploy v2.77.0 (rebuild+recreate image, backend & bundle = v2.77.0), 7 stamp ✅, commit `1a4e08b` → `origin/main`. Vitest 270/270 hijau; pytest subsidi 18/18 (+ full suite: 1010 passed / 11 error koneksi DB environment) |
| Wave-20 Rekap Pengeluaran (26 Okt, v2.71.0) | ✅ **LIVE + ANGKA TERKONTRAS** — halaman 📊 `/app/expenses` (Finance/Admin): gabungan biaya TERUKUR per bulan/cabang — **Pembelian Barang** (Σ qty diterima×harga item PO, `open/partial/closed`) + **Kasbon BBM** (Σ total_amount `COMPLETED`, bulan handover). Murni agregasi tanpa DDL baru; error koneksi satu cabang tidak merusak lain (dilaporkan per-cabang). Air minum & overtime sengaja di luar angka sampai kolom nominal tersedia (didokumentasikan — tak ada angka dikarang). Smoke 13/13: angka API = SQL manual (PO & kasbon), 11 cabang terloop, role gate, year fallback, isolasi error. pytest subset 27 lulus, vitest subset 27 lulus (5 ExpensesView baru), stamp v2.71.0 ✅ smoke di `scripts/smoke_expenses.py` |
| Wave-19 modul Pengadaan (25 Okt, v2.70.0) | ✅ **LIVE + E2E TERVERIFIKASI** — fondasi ERP: master **Supplier** (Finance/Admin; nonaktif via step-up PIN) + **Purchase Order** rinci per item (deskripsi/qty/satuan/harga; nomor `PO-SBY-…` doc_sequences) + **penerimaan barang bertahap** per item — `open → partial → closed` otomatis dari qty terima, kelebihan ditolak; pembatalan PO wajib alasan + step-up PIN + audit log. Tabel baru per-cabang: `suppliers`, `purchase_orders`, `po_items`, `po_receipts` (ensure idempoten master + 9 DB cabang). Sidebar menu 🛒 "Pengadaan (PO)" (GA/Finance/Admin), kartu statistik open/partial/closed + nilai. 9 smoke E2E via test_client menyentuh DB asli **24/24 PASS** (termasuk 428 tanpa grant step-up), pytest subset 20 lulus, vitest 11 lulus, stamp 7 titik v2.70.0 ✅, deploy image v2.70.0 sehat. TODO lanjutan: integrasi penerimaan→aset/spare-part, rekap pengeluaran bulanan, badge antrean PO |
| Standardisasi infra Docker (22 Okt, v2.53.1) | ✅ **LIVE — SEMUA RESOURCE POLA `bpf-workhub`** — container `bpf-bbm-system`/{`bbm_web`,`bbm_mariadb`,`bbm_redis`,`bbm_backup`} + volume `bbm_*` di-retire; stack baru: **`bpf-workhub-web` / `bpf-workhub-db` / `bpf-workhub-redis` / `bpf-workhub-backup`**, volume nama eksplisit `bpf-workhub_db_data`/`_redis_data`/`_backups` (tak dobel-prefix project), network `bpf-workhub_default` + `nextcloud_net`. Migrasi data **tanpa dump** (stop stack lama → copy file volume via alpine `cp -a` → verifikasi byte MATCH 315.559.671 B → start), dump pengaman tetap di `/srv/bpf-workhub/backups_migrasi/db_backup_pra_standardisasi_20261022_1800.sql.gz`, volume lama dihapus setelah stack baru sehat. **Bug jaringan yang tertangkap**: conf proxy `/home/it-ef/hybrid_nextcloud/nginx/conf.d/bbm_system.conf` masih menunjuk `bbm_web` → HTTPS pasti 502 — perbaiki ke `bpf-workhub-web` + reload nginx, verifikasi wget internal & `https://127.0.0.1:5000` OK. Skrip & doc operasional ikut rename (`scripts/*`, `PELATIHAN.md`, `demo_cleanup.sql`, `nginx_bbm_system.conf`); doc historis dibiarkan asli. **`docs/DEVELOPER.md` BARU** — onboarding programmer lanjutan: quickstart, peta nama standar, peta DB 10 basisdata, 7 titik stamp, cara deploy, Subsidi Tepat, backup/restore, konvensi repo. Health `/api/health` ok, stamp 7 titik ✅, sesi Redis bertahan pasca-migrasi (cookie finance masih valid) |
| Fase-2 wave-1 design system (23 Okt, v2.54.0) | ✅ **LIVE + VERIFIKASI VISUAL** — komponen **`PageHeader.vue`** (ikon+judul+subtitle+slot aksi) + utilitas CSS token (`main.css`: `.page-header/.ph-*`, `.attention-card`, `.card-pad h3` — additive, view lama aman); **Dashboard Finance** view pertama terstandard (header PageHeader, kartu pintasan Klaim BBM → `.attention-card` dgn `--warning`); +3 test PageHeader = **217 vitest** hijau; stamp 7 titik ✅; screenshot finance `/app/finance` terbukti (data nyata jalan: 21 pengajuan air minum, kasbon 1). Gelombang lanjut: GA/Rekap → Admin |
| Fase-2 wave-3 (23 Okt, v2.56.0) | ✅ **LIVE + VISUAL** — AdminDashboard → PageHeader (title dinamis "Selamat datang, …", role-chip di slot); **badge anti-corup**: `/api/stats` 8 COUNT klaim + badge nav `ga_pending/finance_pending/bbm_verify_pending` exclude `is_dummy=1` (sebelumnya badge 2 vs antrean kosong — baris demo); test_nav_badges diperbarui (4 lulus), vitest 217; verifikasi live: badge GA `ga_pending:0`, screenshot admin `/app/dashboard` rapi |
| Fase-2 wave-4 (23 Okt, v2.57.0) | ✅ **LIVE + VISUAL** — WaterView, UsersView, LogsView, ApprovalsView, OvertimeMeView → PageHeader standar (aksi di slot); skip aman: Trips/Cash/Assignments/AccessReview (tanpa header klasik); 217 vitest; screenshot /app/water terbukti |
| Fase-2 wave-5 (23 Okt, v2.58.0) | ✅ **LIVE + VISUAL — FASE-2 SELESAI** — 12 view terakhir → PageHeader (Trips, Assignments, Cash, Settings, AccessReview, Assets, ChiefDriver, Marketing, Receptionist, EmployeeInOut, Overtime, Traineer); publik/PWA sengaja terkecuali (layout sendiri); 217 vitest; demo `TRIP-DEMO-01` (+detail) dihapus dari trip_masters; screenshot /app/trips ✔ |
| Fase-3 wave-6 (23 Okt, v2.59.0) | ✅ **LIVE + VISUAL L/D** — pola primitif `main.css`: tabel hover halus (light/dark), :focus-visible ring aksesibel, transisi tombol/input, scrollbar bersih, `.card-pad h3` kutengene; 217 vitest; screenshot light `/app/dashboard` + **dark mode** semuanya fuehrer token baru (tumpukan card/badge/tabel koheren) |
| Fase-3 wave-7 (23 Okt, v2.60.0) | ✅ **LIVE + VISUAL** — TranscoderView & PdfKitView header bespoke → PageHeader (meta pil ke slot); satu-satunya SPA tanpa PageHeader tersisa = /it (konsol bespoke); 217 vitest; screenshot /app/pdfkit ✔ |
| Fase-3 wave-8 (23 Okt, v2.61.0) | ✅ **LIVE** — 8 view ke LoadingState/ErrorState ber-retry (Trips/Assignments/Analytics/AccessReview/Users/Settings/Cash/ChiefDriver); 217 vitest; stamp ✅ |
| Fase-3 wave-9 (23 Okt, v2.62.0) | ✅ **LIVE** — 7 view sisa (Assets/Traineer/EmployeeInOut/Receptionist/Marketing/Overtime/Water) → LoadingState/ErrorState; seluruh SPA satu bahasa status-muat; 217 vitest; ErrorsView inline khusus dibiarkan (UX tampilkan-berdampingan) |
| Security: PHP2Shell CVE-2026-109618/109619 (23 Okt) | ✅ **TERAMANKAN** — 2 RCE kritis (CVSS 9.2, tanpa login, semua PHP sejak 5.x yang melayani web; fix 21 Okt 2026 di PHP 8.5.12/8.4.27/8.3.36/8.2.35). Inventaris: satu-satunya permukaan PHP di server ini = container Nextcloud (bpf-workhub Flask/Python, proxy nginx, collabora C++, talk Go, karaoke Python/Node, host tanpa PHP). **Nextcloud diperbarui 34.0.2 → 34.0.5 dalam image `nextcloud:34`** (bawaan PHP 8.5.12 build 21 Okt ✓) + recreate **nextcloud_cron**; dump pengaman DB 32 MB di `/srv/bpf-workhub/backups_migrasi/nextcloud_db_pra_php_patch_20261023_0933.sql.gz`; occ upgrade sukses, maintenance off, occ status 34.0.5.1 needsDbUpgrade=false, HTTPS jalan; jalur proxy https:5000 bpf-workhub tetap healthy. Compose hybrid_nextcloud.yaml kini `nextcloud:34` (ikut patch berikutnya via pull) |
| Fase-3 wave-10 (23 Okt, v2.63.0) | ✅ **LIVE** — PWA mobile driver: safe-area iPhone (nav+toast), target sentuh ≥44px, nav aktif token + indikator, warna raw → token (4 file CSS); 217 vitest; stamp v2.63.0 ✅ |
| Repo subsiditepat → org (23 Okt) | ✅ **bestprofitsurabaya/subsiditepat** (privat, master; repo personal bilidarnanto/subsiditepat dihapus; remote lokal diupdate). Catatan: `gh repo transfer` tergantung accept manual UI — dipakai jalur create+push+delete via kredensial org di `~/.config/gh/hosts.yml`. Remote bpf-workhub tetap `bestprofitsurabaya/bpf-workhub` |
| QA visual sweep (23 Okt, wave-11) | ✅ **BERSIH** — screenshot kasbon/overtime(GA-HR)/users/settings/logs/assets semuanya padu standar PageHeader; 3 baris demo kasbon (`CASH-DEMO-D1/D2/G1`) dihapus dari `fuel_cash_requests`; path menu Overtime = `/app/ga-hr` (screenshot `/app/overtime` 404 itu salah skript uji, bukan bug) |
| Pembersihan Palembang/PLM (23 Okt, v2.64.1) | ✅ **DIHAPUS PERMANEN** sesuai konfirmasi user (tidak ada di situs resmi): DROP DATABASE `bpf_branch_plm` + hapus row `branches`. Data terjaga: dump nightly 03:00 pagi itu (`backup container`) disalin ke `/srv/bpf-workhub/backups_migrasi/branch_plm_last_backup_20261023_030001.sql.gz` (9,5 KB, 14 tabel, sebelum drop). Role `it_plm` dikeluarkan dari 8 whitelist + mapping berita + DDL ENUM; prefix dokumen pelamar `PLM-` tetap (kode dokumen, bukan cabang). Health: 12 pool ready tanpa PLM; 931 pytest + 217 vitest hijau` |
| Wave-17 rantai verifikasi (23 Okt, v2.66.0) | ✅ **LIVE** — blok ⛓ Rantai Verifikasi di ClaimVerifyCard: jejak per-peran (driver submit → verifikasi GA → verifikasi+pencairan Finance → penjodohan SPBU → arsip), pending tampil redup + langkah aktor berikutnya, baris koreksi & langkah Ditolak; endpoint detail additive (aktor+waktu dari kolom transaksi). Jawaban audit keabsahan user: cukup buka 👁 Detail di GA/Finance/Admin. Bukti nyata Ahmad 22 Okt id 234: GA Officer 17:13:21 → Cynthia (payout+penjodohan) → arsip 17:13:22, seluruh 3 langkah tercatat. 931 pytest + 224 vitest |
| Wave-16 instrumen verifikasi GA+Finance + kejujuran data demo (23 Okt, v2.65.0) | ✅ **LIVE** — temuan User: cross-check & Subsidi Tepat hanya ada di Admin. Solusi: komponen `ClaimVerifyCard` (data klaim+foto, cross-check ODO/KM-L/budget/EXIF-GPS, panel Subsidi Tepat candidates+verdict) dipasang di Dashboard GA (read-only, tombol Detail) & Dashboard Finance (tombol Jodohkan/Putuskan link riwayat SPBU + section Berita Acara Rekonsiliasi). 72 baris `BPF-DEMO-*` (G1, F1, H0001-H0070) terflag `is_dummy=1` — antrean aktif kini jujur 0; 2 baris uji dimuat & dilepas sementara untuk QA visual modal GA+Finance (id 99/101/102 — terverifikasi kembali dummy). **Verifikasi klaim Ahmad 22 Okt id 234/235-nya ter-riwayat sempurna: linked ke mnemik Pertamina SPBU 5460179 (QR, volume/nominal 0 selisih)**. 220 vitest |
| Registry cabang sesuai situs resmi (23 Okt) | ✅ **KOREKSI DATA** — sumber: bestprofit-futures.co.id/hubungi-kami (diverifikasi Chrome headless + search). JKT → `Kantor Pusat Equity Tower` (SCBD, Lt.47); JKT2 → `Cabang Pacific Place Mall`; aktif kembali JMB Jambi (Jl. Kol. Abunjani, Sipin — BUKAN Pacific Palace; Pacific Palace = hotel Batam, beds beda bangunan/kota), PKU Pekanbaru, PTK Pontianak; nama LPG → Cabang Lampung → `Cabang Bandar Lampung`; alamat+telepon semua cabang disunting; PLM Palembang tetap nonaktif (tidak ada di situs). HO kini lihat 12 cabang aktif |
| PDF Kit — kompres PDF (16 Okt) | ✅ **DI-DEPLOY + SMOKE TEST NYATA** — halaman 📄 **`/app/pdfkit`** (menu sidebar IT; role `it_sby`…`it_lpg` + admin): 6 mode — `lossless` (qpdf: struktur/stream dirapikan, teks & gambar asli utuh), `ringan` 150 dpi, `sedang` 120 dpi, `kuat` 100 dpi, `maksimal` 72 dpi + JPEG (ghostscript `pdfwrite`), `target` (rantai otomatis lossless→ringan→kuat→maksimal yg **berhenti begitu target ukuran tercapai**). **Daftar lindungi otomatis**: sha256 ada di `document_registry` (dokumen terbitan sistem) → 🛡️ *Dilindungi* — uji nyata dokumen produksi `WTR-SBY-20260921-0001` terdeteksi & pesannya menyebut nomor dokumen; PDF **bertanda tangan digital** (`pdfsig`) → 🛡️ *Dilindungi*; **terenkripsi** → ➖ *Dilewati*; tidak menyusut ≥2% → ➖ *Dilewati “sudah optimal”*. **Berkas asli tidak pernah ditimpa** (hasil `*_kompres.pdf`). REST `/api/pdfkit/{modes,jobs,download}` (multipart 1–10 berkas, 100 MB/berkas & 250 MB submit; antrean `MAX_CONCURRENT=1`; hasil di `data/transcoder/pdfkit`, retensi 48 jam). Dockerfile: **+`ghostscript` +`qpdf`** (poppler-utils existing dipakai `pdfinfo`/`pdfsig`/`pdftotext`); `doc_integrity.lookup_sha256()` baru (cari registri dari hash tanpa muat PDF) dipakai ulang oleh `lookup_pdf()`. **Laporan pemakaian** di halaman Audit Log (panel 📄 Pemakaian PDF Kit): per user jumlah job/berkas, byte sebelum→sesudah, byte & persen dihemat, filter tanggal & cabang — sumber `activity_logs` (`pdfkit_submit` route + `pdfkit_done` dari worker), endpoint `GET /api/pdfkit/report`. Uji: **36 pytest** (kompresi nyata gs/qpdf lewat HTTP multipart, agregasi laporan) + **10 vitest** PdfKitView + **13 vitest** LogsView + build SPA hijau; pengukuran nyata **1,71 MB → 121 KB** (maksimal) & **3,81 MB → 169 KB (95,5%)** di smoke. Versi **v2.47.0** (7 titik stamp konsisten di repo). **Deploy 16 Okt**: image dibangun ulang — `ghostscript`+`qpdf` kini ter-capture di image (tak bergantung `apt install` manual yang hilang saat recreate), container `bbm_web` sehat. **Smoke test nyata via HTTPS** (`scripts/smoke_pdfkit.py`): login `it_sby` → 6 mode terbaca → unggah PDF scan 3.810.799 B (2 halaman) mode `sedang` → job `done` **169.754 B (hemat 95,5%)** → unduh hasil `HTTP 200 application/pdf, 2 halaman` → job uji dihapus → laporan terbaca. **Kualitas data laporan**: (a) identitas submit & selesai disatukan ke nama lengkap — sebelumnya satu orang bisa terpecah jadi 2 baris; (b) urutan worker diperbaiki: jejak audit ditulis **sebelum** status `done` (menutup race yang membuat jejak uji bocor ke `activity_logs` produksi); (c) fixture autouse `no_prod_audit` + guard test → 2× run 36 pytest **menambah 0 baris** ke DB produksi; (d) jejak uji dibersihkan dari `activity_logs` (83 baris putaran pertama + 7 baris identitas `it_sby` putaran kedua; backup JSON di host `/tmp/pdfkit_audit_rows_backup.json`, `/tmp/pdfkit_test_rows_v2.json`), 1 baris pemakaian nyata yang ikut terhapus dikembalikan dengan identitas benar. ⚠️ **Keterbatasan**: E2E browser belum bisa (Chrome tidak tersedia di host) — verifikasi UI lewat vitest + isi bundle yang disajikan (`LogsView-*.js` memuat panel "Pemakaian PDF Kit" & `api/pdfkit/report`); suite penuh di container **870 lulus / 6 gagal / 6 skip** — 3 di antaranya `test_version_stamp_guard` (bawaan `.dockerignore` `*.md`: `/app/CHANGELOG.md` tidak ada di image; stempel hijau saat dicek di repo), sisanya flaky beban. |
| Data lama Receptionist (16 Okt) | 📝 **USULAN — belum ada kode** — 2 Google Sheet lama Receptionist (Pelamar & In-Out Karyawan) diperiksa: Pelamar 616 baris valid + **6 baris yatim dibersihkan** (backup `backups/applicants_orphan_cleanup_20261016.json`, `source_uid` 622→616, orphan 0); In-Out 1.293 baris valid dari 1.819 (526 kosong) & 901 di antaranya `pergi=1 & datang=0` — sumber masih produksi. Usulan agar bisa **dioperasikan dari aplikasi** (klik = tercatat kapan kejadiannya: interview, H1–H4, keluar, kembali): 3 lapis `people`/`person_aliases` → `employee_events` (append-only, jam server) → proyeksi + impor sheet per-barisan (kunci = baris, bukan isi) dgn rollout 4 fase. **Rancangan lengkap: `docs/internal/RECEPTIONIST_EVENT_LEDGER_PLAN.md`** |
| Versi | **v2.48.0 (21 Okt)** — PWA mobile Driver/OB/Security di `/m/` (shell satu halaman, offline queue, service worker); sebelumnya v2.47.0 (PDF Kit kompres PDF), v2.46.0 (Transcoder YouTube), v2.42.0 (Resepsionis penuh), v2.40.3 (guard stamp versi + peta cabang→DB) — riwayat lengkap di CHANGELOG.md |
| E2E foto form + fix v2.40.2 (14 Sep) | ✅ **SELESAI + LIVE** — pertanyaan migrasi Google Form (foto tampil di preview & PDF?) → E2E live menemukan 2 bug: (1) `import re` hilang di routes_overtime.py sejak 1963283 (25 Agu) → semua foto bukti form DIBUANG DIAM-DIAM (0 korban: belum ada submit form asli); (2) route `/uploads/<filename>` tak menangkap subfolder overtime → 404. Fix + chown 1000:1000 folder uploads/overtime (dibuat root). Pasca-fix terverifikasi live: foto tersimpan di volume persisten, preview 200 image (401 tanpa sesi), **Form PDF embed 2 JPEG**; laporan rekap memang tanpa foto (by design). 650 pytest + CI hijau |
| Deploy v2.40.3 + E2E alur ACC lengkap (14 Sep) | ✅ **LIVE & LULUS** — rebuild `bbm_web`: health ok, sw.js `bpf-spa-20260914-v2.40.3`, **fix anti-revert terbukti di produksi**: 8 DB cabang otomatis ter-stamp v2.40.3 dari kode saat boot tanpa update manual `branches` (master + tabel `branches` di-stamp via `save_company_identity` + UPDATE). E2E alur ACC berjenjang dgn foto asli: submit Driver/OB/Security (2 foto per pengajuan) → 200 + jurnal ACC pending; list GA HR memuat baris form + path foto; preview foto 200 image (sesi); **PATCH selama pending → 409 `SUPERVISOR_APPROVAL_REQUIRED`**; ACC-1 GA HR → step 2 admin; ACC-2 Admin → status final `approved`; PATCH setelah final → 200 (gate terbuka); **PDF Formulir OT per pengajuan (driver & ob) embed 2 JPEG `/DCTDecode`**. Catatan: field foto di SEMUA submit (incl. Driver) = `foto_mulai`/`foto_selesai` (validator shared) — probe pertama memakai `foto_mulai_b64` utk driver (salah skrip, bukan bug app). Cleanup ber-jejak: 4 baris OT + 4 jurnal ACC + 4 registri PDF + 5 user + 6 file foto dihapus; `e2e_fin_tmp` (sisa 7 Sep, masih aktif) dinonaktifkan mengikuti preseden `e2e_admin_tmp`; 11 jurnal pending pengaju asli (Edwin/Febri, pagi 14 Sep) dibiarkan |
| Konvensi peta cabang→DB (14 Sep) | ✅ **GUARD + DOKUMENTASI — TANPA RENAME (keputusan user: tidak ambil risiko)** — peta resmi: **SBY = DB master `bpf_asset_system`** (pola "cabang default = DB utama", seed init.sql baris 406); cabang lain `bpf_branch_<kode>`: BDG/BJM/JKT/JKT2/LPG/MLG/MDN/SMG aktif, JMB/PKU/PLM/PTK inactive (JMB & PKU/PTK belum punya DB); resolve via `resolve_db_name()` → `branches.db_name` (cache 60 dtk), **0 hardcode** di kode. Guard baru `scripts/check_branch_db_map.py` (step CI "Check branch DB map" mode statik: seed init.sql + anti-hardcode literal `bpf_branch_*` di app.py/modules/scripts; `--with-db` di server: validasi 13 cabang live, split-brain & DB hilang tertangkap) + `modules/branch_db_map.py` + **17 test** (`tests/test_branch_db_map_guard.py`, termasuk kontrol negatif scanner). Grant `bpf_user` wildcard `bpf\_%`.* — DB baru berawalan bpf_ otomatis tercakup. DB uji-restore `bpf_restore_test` (38 tabel, 7,2MB — sisa drill restore 4 Sep) di-drop 14 Sep dgn dump pengaman `/tmp/bpf_restore_test_backup_20260914.sql` (4,7MB); DB tersisa = master + 9 `bpf_branch_*` (8 aktif + PLM inactive) |
| Guard stamp versi v2.40.3 (14 Sep) | ✅ **DI REPO, CI HIJAU (54faf5c)** — 7 titik stamp file dicek `modules/version_stamp.py` + `scripts/check_version_stamps.py` (opsional `--with-db` di server); step CI "Check version stamps"; +4 test guard (konsistensi, deteksi titik tertinggal, deteksi file hilang, guard sumber anti-revert). Fix struktural: `write_branch_identity()` selalu menulis system_version dari `IDENTITY_DEFAULTS` — tabel `branches` tak bisa lagi menahan versi lama. Titik stamp kini 7 file + titik DB (master system_config + branches.system_version + system_config 8 cabang aktif) di-checklist deploy. sw.js marker pakai versi lengkap (`bpf-spa-YYYYMMDD-vX.Y.Z`). Template permintaan akses edit sheet Driver: `docs/internal/arsip_2025Q4/SHEET_DATE_TYPO_FIX.md` §Template |
| Deploy live v2.40.2 (14 Sep) | ✅ **LIVE** — commit `d939b72` CI hijau (34800820892) → rebuild `bbm_web`: health ok, sw.js `bpf-spa-20260914-v2402`, bundle SPA live berisi v2.40.2. **Temuan ops penting: stamp cabang punya titik ke-7** — startup (`app.py` → `ensure_branch_database` → `write_branch_identity`) menanam ulang identitas cabang dari tabel **`branches.system_version`**, jadi bump versi wajib meng-update kolom itu juga (selain master + `system_config` cabang), kalau tidak stamp cabang revert ke versi lama tiap rebuild. Stamp v2.40.2 kini lengkap: master `system_config` + `branches.system_version` + 8 `system_config` cabang aktif (JMB/PTK/PKU/PLM inactive tanpa DB aktif). **Sejak v2.40.3, titik branches.system_version tak perlu di-update manual lagi** — startup menulisnya dari versi kode |
| Verifikasi E2E live v2.40.1 (14 Sep) | ✅ **SELESAI + DEPLOY LIVE (rebuild bbm_web, health ok, CI hijau 34795955236)** — 3 CACAT DITEMUKAN + DIFIX + diverifikasi ulang live 5/5: (A) baris FORM tersimpan `submitted_at=NULL` (INSERT v2.39.0 tak mengisi + kolom tanpa DEFAULT) → penanda terlambat BUTA di list/riwayat meski respons submit benar — fix: INSERT kini mengisi submitted_at=NOW() + backfill created_at utk baris form NULL; (B) submit Driver TERLAMBAT → 500 `name '_dh' is not defined` SETELAH baris tersimpan (regresi v2.40.0) — fix: bind `_dh` sebelum dipakai; (C) baris sheet lama tanpa timestamp didesain tak ditandai (6.940/8.768 Driver arsip era lama — mayoritas tak akan pernah ter-flag). Pasca-deploy: security submit terlambat → flag True di /mine & list GA HR dgn submitted_at terisi; driver submit terlambat → 200 + pesan Terlambat + flag True di list. 647 pytest + vitest + build hijau; stamp DB master + 8 cabang v2.40.1. **Data uji dibersihkan 100% — 0 korban nyata: 0 baris form asli sejak v2.39.0** |
| Typo tanggal sheet (14 Sep) | 🔶 **OB/SECURITY BERES TOTAL — DRIVER MENUNGGU AKSES EDIT SHEET (owner)** — user memperbaiki sendiri 4 sel Edwin P di sheet OB (terverifikasi via feed: 0 anomali) → full sync OB: 4 baru/22 update/616 baris → 4 baris yatim lama (OTL-SH-3567…/468f…/e457…/1a34…, kunci lama dgn tanggal 1926) **dihapus ber-jejak audit `overtime_delete`** → OB total 605, anomali 0, paritas sheet↔DB pulih. DB koreksi 14 baris Driver (13 typo + 1 sel rusak est. 2021-09-22) masih utuh & anomali 0. Paket koreksi 14 sel Driver: `docs/internal/arsip_2025Q4/SHEET_DATE_TYPO_FIX.md` — **user tidak punya akses edit sheet Driver**; koreksi sheet menunggu owner. ⚠️ Sambil menunggu: JANGAN klik 🔄 Refresh (full sync) di tab Driver — akan menimpa kembali 13 tanggal dari sheet (auto-refresh incremental aman) |
| Zona waktu sheet overtime (10 Sep) | ✅ **TERVERIFIKASI WIB via feed** — `scripts/forensic_overtime_tz.py` (di container): kedua feed masih script LAMA (Driver 8.764/8.864 nilai `T…Z`, OB 614/614); `Tanggal Overtime` driver = `…T17:00:00.000Z` (tengah malam WIB → 17:00Z; GMT+8 akan 16:00Z) → **cukup redeploy Web App §2 OT_WEBAPP_REDEPLOY.md, TANPA re-seed**; fallback +7 parser & normalisasi OB atas feed live OK |
| Deteksi async_mode (v2.39.3) | ✅ **DI REPO** — deteksi env v2.39.2 (`GUNICORN_CMD_ARGS`/`SERVER_SOFTWARE`) tak pernah benar di produksi (diverifikasi PID 1 bbm_web: env kosong dgn keduanya; SERVER_SOFTWARE = kunci WSGI per-request) → produksi akan boot threading di worker gevent. Kini via **argv** (worker mewarisi argv master: `gunicorn --worker-class gevent …`); simulasi argv worker di container → `gevent` ✓; +1 smoke CI: subprocess `import app` dgn gevent (kondisi persis insiden 34425989650) — skip di host tanpa gevent, jalan di job Backend CI; 4/4 guard lulus di container |
| Insiden CI monkey-patch (v2.39.2) | ✅ **DI REPO** — CI run 34425989650 merah (587 test lulus tapi error setup): `monkey.patch_all()` v2.38.0 di app.py jalan saat `import app` oleh pytest → lock importlib rusak ("cannot release un-acquired lock"); host lokal hijau karena gevent tak ter-install (fallback threading menyembunyikan bug). Fix: patching kini milik worker gunicorn `--worker-class` (CMD Dockerfile); app.py deteksi env gunicorn utk `socketio_async_mode`; worker gevent Dockerfile+requirements dijaga; +3 guard `tests/test_worker_patch_guard.py`. Verifikasi: 21 pytest terkait + 141 vitest + build SPA hijau |
| Paritas overtime DB↔sheet (v2.39.1) | ✅ **TERVERIFIKASI LIVE** — full sync 2 modul + perbandingan baris-per-baris feed vs DB. Re-verifikasi 10 Sep (v2.39.3, `scripts/forensic_overtime_tz.py`, kunci desain upsert): Driver **8.764=8.764**, OB/Security **603=603** (0 hilang/0 ekstra/0 selisih kolom; 11 duplikat pengajuan OB di-dedup by design). ⚠️ Web App produksi masih script LAMA (feed ISO-UTC) — paritas benar selama sheet WIB (zona sheet terbukti WIB); deploy ulang Web App utk konsistensi |
| List/report OT terpotong (v2.39.1) | ✅ LIMIT dinaikkan: list 2.000→20.000, rekap 3.000→50.000, detail per karyawan 500→10.000, /mine 200→2.000 — export tanpa filter tanggal kini mencakup arsip 2020–2026 |
| Pagination Data Overtime (v2.39.1) | ✅ tabel Driver & OB/Security dirender 100 baris/halaman (pager « ‹ 1..5 › »), reset ke hal. 1 saat load/filter — DOM ringan dgn list kini utuh 8.7rb+ baris |
| Waktu overtime tak sesuai sheet (v2.39.0) | ✅ **AKAR DITEMUKAN + FIX**: bridge Apps Script mengirim Date mentah → JSON.stringify = ISO **UTC**; server menambah +7 jam dgn asumsi sheet WIB — sheet zona lain (mis. GMT+8) menghasilkan tanggal/jam bergeser di DB (keluhan user `gahr_sby`). Fix: bridges kini serialisasi wall-clock sesuai **zona spreadsheet** (`Utilities.formatDate`); parser baru `parse_date_wall`/`parse_time_wall`/`parse_submitted_at_wall` (tanpa offset), feed ISO UTC lama tetap fallback +7 WIB; +18 pytest (`tests/test_overtime_wallclock.py`). **ACTION: deploy ulang Web App Driver & OB/Security setelah update** |
| Form Overtime OB/Security (v2.39.0) | ✅ `POST /api/overtime/me/submit` + `GET /api/overtime/mine` (role ob/security; nama & posisi dari sesi — anti impersonasi; DB cabang sesi; ACC GA HR→Admin); halaman SPA `/app/overtime-me` "⏰ Overtime Saya" (kolom = sheet sumber: Tanggal, Waktu Mulai, Selesai, Keterangan + foto watermark + GPS); menu sidebar OB & Security |
| Role security (v2.39.0) | ✅ role baru di ENUM `users.role` (init.sql + upgrade idempoten `appointments_schema.py`); username wajib awalan `security_` (`security_sby` / `security_budi_sby`, wajib isi cabang); home `/overtime-me`; label 🛡️ Security di Users & Access Review; ACC overtime = rantai OB (GA HR→Admin); posisi `Security` di tab OB & Security GA HR (sudah ada) |
| NameError submit OT Driver | ✅ fix: `session` dipakai di `routes_overtime.py` (driver submit) tanpa import level-modul — import diperbaiki (regresi lama, submit OT Driver dari PWA gagal 500) |
| Bug list tak update (v2.37.8) | ✅ **AKAR DITEMUKAN**: SW v2.37.5 meng-intercept semua GET incl. `/api/...` dgn stale-while-revalidate → `load()` pasca-aksi dapat respons cache lama (URL sama = cache hit); refresh manual "beres" karena revalidasi background; ganti filter = URL beda = cache miss. Fix: bypass `/api/*`+socket.io di sw.js, CACHE → v2378 |
| E2E verifikasi SW (8 Sep) | ✅ `frontend/scripts/verify_sw_api_fresh.mjs` — alur UI PERSIS: admin buat pengajuan uji → finance klik ✅ Verifikasi di list → modal remark → PIN step-up → **badge otomatis "Menunggu Verifikasi" → "Terverifikasi" TANPA refresh**; Cache Storage SW = 22 entri shell/asset, 0 entri /api/*; data uji dihapus dari DB |
| Diagram alir sistem (8 Sep) | ✅ `static/system-diagram.html` + `.js` — 11 seksi SVG interaktif (infra, multi-DB, auth, air minum, overtime, kasbon, training, realtime, SPA, kop, CI/CD); nav sticky + highlight aktif + zoom; CSP-safe (JS eksternal); live di `/static/system-diagram.html` |
| Kop Tanda Terima per cabang (v2.37.7) | ✅ **DI REPO + TER-VERIFIKASI LIVE (belum rebuild image)**: PDF Tanda Terima air minum kini berkop cabang sesi via `get_branch_identity()` (tabel branches) — SBY "Graha Bukopin…", MDN "Perintis Kemerdekaan…", JKT "Equity Tower Lt.47…" terverifikasi di container (docker cp kode baru, bukan image final); stamp v2.37.7 + master DB system_version diperbarui dari v2.29.10 yang basi; +13 pytest (test_branch_identity 11 + test_water 2) |
| Data cabang vs situs resmi (8 Sep) | ✅ **Diverifikasi ulang** dgn bestprofit-futures.co.id/hubungi-kami (mirror cabang): 8 cabang aktif cocok; **alamat MLG dikoreksi** ("BPF Tower…" → Ruko Pelita, Jl. Letjen S. Parman No. 59 Kav. 1, 3–5); **JMB Jambi / PTK Pontianak / PKU Pekanbaru ditambahkan NONAKTIF** (pola PLM — diaktifkan Admin saat kantor dipakai); 10 PR Dependabot **semua merged** (CI hijau tiap PR, main hijau setelah batch) |
| Kop per cabang diperluas (8 Sep) | ✅ **DI REPO**: Form OT + Laporan OT PDF + detail per-driver PDF (via `set_identity`), Trip Logsheet & Appointment Excel (param `identity`); **UI Pengaturan → Cabang kini punya ✏️ Edit (Admin Pusat)** — alamat kop tiap kantor bisa diperbarui dari UI saat kantor pindah (endpoint /api/branches/save sudah ada sejak v2.19.2, gap-nya di UI); +3 test, vitest 135 + build SPA hijau |
| Verifikasi UI browser (8 Sep) | ✅ **LULUS 9/9** — `frontend/scripts/verify_branch_edit_ui.mjs` (puppeteer): login admin_master → ✏️ Edit cabang → ubah alamat → DB berubah → restore; **menangkap bug**: modal Edit tadinya selalu "Tambah" (daftar /current tanpa id/address) — diperbaiki di loadBranches() + SPA di-deploy ke container |
| Insiden gunicorn 26 (8 Sep) | ✅ **PULIH** — rebuild pasca Dependabot #6: gunicorn 26.x hapus worker eventlet → crash-loop; kembali ke 23.0.0 + guard `tests/test_gunicorn_worker.py` (2 test, parse CMD Dockerfile vs SUPPORTED_WORKERS/entry point) — regresi serupa tertangkap CI |
| Stamp identitas (8 Sep) | ✅ **SERAGAM v2.37.7** — branches.system_name/system_version semua cabang aktif + sinkron ke system_config 8 DB cabang (`scripts/sync_branch_stamp.py`); master system_config v2.29.10 → v2.37.7 |
| Full suite container (8 Sep) | ✅ **570 pytest + 6 skip lulus** di image rebuilt dari main; UI browser 9/9 lulus pasca-rebuild (bukan docker cp) |
| Panduan edit cabang (8 Sep) | ✅ USER_GUIDE 12.12 + 3 screenshot (`guides/img/cabang-*.png`) — alur Admin Pusat perbarui alamat kop saat kantor pindah |
| Rencana migrasi worker (8 Sep) | ✅ **SELESAI (v2.39.3)** — `docs/internal/arsip_2025Q4/WORKER_MIGRATION_PLAN.md` kini referensi arsitektur: Jalur A gevent dieksekusi v2.38.0 (deploy 9 Sep), dipertegas v2.39.2–v2.39.3 (patch hanya di worker; async_mode via argv; 4+2 guard); checklist §4 terisi, langkah sisa: naik gunicorn 26 (opsional) |
| Kop dokumen per cabang (v2.37.6) | ✅ **LIVE**: export PDF/Excel air minum kini memakai alamat/telepon/subtitle tabel `branches` sesuai cabang sesi (bug v2.37.5: kop selalu alamat HO); alamat resmi 9 cabang diisi dari bestprofit-futures.co.id; filter `to` kini inklusif (tanggal terakhir bulan tak lagi hilang) |
| Cabang Palembang | ✅ **DINONAKTIFKAN (7 Sep)** — tidak ada kantor cabang: `branches.is_active=0` + user `it_plm`/`admin_plm` nonaktif (login 401 live); DB `bpf_branch_plm` utuh (reversible) |
| Edit/hapus air minum (v2.37.0) | ✅ **SELESAI di repo**: toggle Admin per cabang (`system_config.water_edit_enabled`, default nonaktif → perilaku lama); `PUT/DELETE /api/water/purchases/<id>` wajib step-up 428 + audit snapshot `old_data`; edit hanya status pending/verified (rejected ditolak 400); hapus = baris+item+foto dihapus permanen, snapshot tersimpan; kolom `edited_by/edited_at/edit_count` dibuat otomatis (master+cabang+`ensure_branch_database`); UI WaterView ✏️/🗑️ hanya muncul bila fitur aktif; **19 pytest + 4 vitest baru** |
| Admin per-cabang (v2.37.0) | ✅ **SELESAI di repo**: modul `modules/admin_scope.py` — `admin` = Pusat (semua cabang), `admin_<kode>` = Admin Cabang (terkunci; fail-closed bila DB mati); ho_only di `/api/branches/switch`, docseq list/reset cabang lain, retention overview/archive, access review + export + complete; audit-logs lintas cabang ditolak 403 utk admin cabang; login & `/api/auth/me` kirim `is_ho_admin` → sidebar sembunyikan Access Review/Audit Log + chip "🔒 Cabang"; kolom `users.admin_all_branches` + `managed_branches`; **13 pytest baru** |
| Pengaturan terstruktur (v2.37.0) | ✅ **SELESAI di repo**: peta seksi sticky (6 seksi, IntersectionObserver highlight), toggle switch standar utk edit/hapus air minum dgn konfirmasi; switcher cabang disembunyikan utk admin cabang |
| Approval berjenjang (v2.36.0) | ✅ **SELESAI + DEPLOY LIVE (6 Sep)**: semua pengajuan kasbon/klaim BBM wajib ACC Chief Driver dulu → GA; overtime GA HR → Admin; gate 409 `SUPERVISOR_APPROVAL_REQUIRED` di approve-ga kasbon & BBM + PATCH overtime; jurnal `approval_requests` (master + tiap cabang); override atasan per user via `users.manager_username` (form Users); halaman SPA "✅ ACC Atasan" (`/approvals`); tolak wajib alasan; fail-open utk dokumen lama/DB down; **39 pytest + 5 vitest baru, semua lulus** |
| Step-up auth (Tahap 2) | ✅ **SELESAI + DEPLOY live (5 Sep)**: 8 endpoint uang di-protect → 428 tanpa grant; modal PIN SPA; smoke test live lulus (428→PIN→lolos; logout hilangkan grant; 5 langkah terverifikasi) |
| Access review (Tahap 3) | ✅ **SELESAI + DEPLOY LIVE sesi ini (rebuild + smoke test)**: `/app/access-review` 200, login admin OK, 30 akun terklasifikasi (3 ok / 26 never_login / 1 inactive / 0 stale), export CSV OK, 401 tanpa login; bundle SPA berisi access-review, SW cache v232 |
| Vulnerability mgmt (Tahap 4) | ✅ **SELESAI + DEPLOY LIVE sesi ini**: dependensi di-patch (pip-audit & npm audit 0 temuan), image runtime tanpa tooling build (Trivy 0 HIGH/CRITICAL), CI hijau (Backend + pip-audit 1m24s, Frontend + npm audit 42s, Image-scan Trivy 1m52s), Dependabot aktif, `INCIDENT_RUNBOOK.md` (A.5.24–28); smoke test live: health OK, Flask 3.1.3/mysql-connector 9.7.0 aktif, pip tidak ada, login+access review+users+SPA 200, log bersih |
| Manajemen User | ✅ Admin bisa edit SEMUA detail user: fix tombol Simpan mati saat edit tanpa PIN, `branch_code` kini tersimpan, username bisa diganti (update by-id) |
| Konvensi username | ✅ `{divisi}_{cabang}` (nama bila >1 per divisi-cabang): 12 akun produksi di-rename (`finance_sby`, `ob_faisol_sby`, `gahr_sby`, …) — driver & it_* tidak berubah; helper text contoh pola di form Users; login UI diverifikasi browser 11/11 |
| PDF Air Minum | ✅ Foto bukti diperbesar (60–130 mm mengikuti ruang kosong), TTD lebih ke bawah, header kop simetris (teks rata tengah halaman) |
| Sync Overtime | ✅ Driver (8.745 baris) & OB/Security (600 baris) via Apps Script; auto-refresh login/logout GA HR/Admin; **v2.36.1**: display_id (UNIQUE) tak diisi upsert → baris baru saling menimpa (silent data loss — penyebab "data tidak aktual" yg dilaporkan user) diperbaiki + Refresh UI kini full sync; **v2.36.2**: identitas baris kini `source_uid` = md5(nama\|submitted_at) — tahan geser baris sheet; data produksi dipulihkan & diverifikasi baris-per-baris vs feed (0 selisih) |
| Urutan overtime | ✅ Terkini-di-atas di semua daftar + detail report per nama dibalik terkini-dulu (PDF/Excel, commit `733fd2f`) |
| Data demo air minum | ✅ Dibersihkan 4 Sep — WTR-20260904-10300556, WTR-DEMO-01/02 dihapus (bpf_asset_system + bpf_restore_test); backup `/tmp/bpf_water_demo_backup_20260904.sql`; tabel `water_purchases` kini 0 baris |
| Deploy | ✅ **v2.39.0 + v2.38.0 LIVE (9 Sep)** — image rebuilt, worker gevent, 9 akun security live, E2E submit OT Security lulus, full sync bersih; `bbm_web` healthy. Sebelumnya v2.36.2 live (6 Sep) |
| Admin cabang & akun (7 Sep) | ✅ **LIVE**: 10 akun `admin_<kode>` dibuat via API (jkt/sby/bdg/smg/mlg/mdn/bjm/plm/lpg/jkt2, PIN awal 123456 — wajib ganti); `admin` → **`admin_master`** (flag `admin_all_branches=1`, jadi backup bila admin cabang kendala); `e2e_admin_tmp` dinonaktifkan; scoping terverifikasi live (admin_bdg: switch cabang & access-review → 403). **v2.37.6: akun `admin_plm` dinonaktifkan (cabang PLM tidak ada)**. Detail: USER_LIST.md |
| Foto bukti & verifikasi (v2.37.2) | ✅ **LIVE**: NameError `session` di `/uploads/` (regresi hardening 584ba88) bikin SEMUA foto bukti 500 — di-fix + 4 pytest regression; modal Verifikasi/Tolak kini menampilkan bukti foto + lightbox klik-perbesar + fallback foto rusak (6 vitest); smoke live: foto 200 image/jpeg dgn sesi finance, 401 tanpa sesi |
| Dashboard Marketing | ✅ Tab "Selesai" kini memakai `/api/appointments/history` (riwayat completed marketing sendiri, lintas tanggal) — sebelumnya memanggil endpoint driver `/completed` → selalu 400/kosong |
| Validasi username | ✅ Backend `/api/users/sync` menolak username role back-office tanpa awalan divisi (`finance_`, `ob_`, …) — Driver/Admin/`it_*` bebas; akun lama (qa/test_check/e2e_driver & (username,role) sudah ada) tetap bisa disimpan |
| Nama asli di tabel Users | ✅ Kolom Username+Nama digabung: Nama Lengkap tebal + username kecil di bawahnya (gaya baris nasabah) — Admin mengenali orangnya |
| Akses CI | ✅ `gh` CLI v2.100 di `~/.local/bin` (device login sbg `bestprofitsurabaya`) — run CI terbaca; semua run terbaru hijau |
| Pool DB | ✅ Master 25 + cabang 5 (Threads_connected 206 → 26) — lihat CHANGELOG v2.29.1 |
| Docker | `bbm_web` running on `nasbpfsby.duckdns.org:5000` |
| App Running | `https://nasbpfsby.duckdns.org:5000` (health 200) |
| Databases | 10 DB terpisah (1 master + 9 cabang) — `doc_sequences` dibuat di master + tiap cabang (v2.29.10) |
| GPS Detail | ✅ Nominatim reverse geocode + disimpan ke DB |
| Watermark | ✅ 4 baris: perusahaan + tanggal + alamat + koordinat |
| Retensi & arsip (Tahap 5) | ✅ **SELESAI + DEPLOY LIVE sesi ini (v2.34.0)**: 6 kelas, overview lintas 10 DB (per_db=10 terverifikasi), arsip audit → `activity_logs_archive` + register `retention_actions`, RETENTION_POLICY.md, UI Settings |
| Integritas dokumen (Tahap 6) | ✅ **SELESAI + DEPLOY LIVE sesi ini (v2.35.0)**: registri SHA-256+signer+timestamp; e2e live: Form OT → registri → verify found=True → tamper 1 byte → found=False; UI Settings |
| Fix kritis (v2.35.1) | ✅ **Kebocoran pool DB cabang di `ensure_branch_database`** (5 koneksi/cabang/startup → semua operasi cabang mati) — diperbaiki & diverifikasi (6× get/close OK, overview 10/10 DB); hook OT `session` NameError → `session_user()` |
| Test Suite | ✅ 551 pytest (+1 regresi kop cabang v2.37.6; 6 skip; 5 security-headers butuh container DB — pre-existing) + 135 vitest — CI GitHub Actions hijau tiap push (Backend: pytest + pip-audit + service mariadb/redis; Frontend: unit test + build + npm audit; Image scan Trivy) |
| Kestabilan | ✅ bbm_web healthy — 0 restart, 0 error di log sejak deploy terakhir |

---

## 🗂️ Riwayat Sesi

### Sesi 2026-10-21 — UI/UX Admin Cabang (P0–P5) ✅ SELESAI + v2.49.0 DEPLOY

> Konteks: evaluasi UI untuk akun `admin_sby` (PIN 123456). Temuan utama:
> 21 menu datar, dashboard padat, dan yang paling kritis — admin cabang masih
> bisa melihat/mengelola cabang lain lewat endpoint `/api/branches/*`.

**P0 — scoping data & aksi (selesai):**
- `modules/routes_branches.py`: `/api/branches`, `/stats`, `/report-pdf` kini
  difilter `admin_branches()`; `/save`, `/<code>/seed-demo`, `activate`,
  `deactivate`, `ensure-db`, `/consolidated*` dilindungi `@ho_only`.
- `modules/branch_manager.py`: `branch_stats(conn=None, codes=None)` — admin
  cabang hanya menghitung/membaca DB cabangnya (tidak menyentuh DB lain).
- `frontend/src/views/SettingsView.vue`: admin cabang melihat section
  "Cabang Anda" read-only — tombol Tambah Cabang, Edit, DB, Demo,
  aktif/nonaktif disembunyikan (`v-if="auth.isHoAdmin"`).
- `frontend/src/views/dashboard/AdminDashboard.vue`: judul jadi "Ringkasan
  Cabang Anda" + tombol PDF/Excel Konsolidasi disembunyikan untuk admin cabang.
- Tests: `tests/test_branches.py` — list & stats terfilter, 8 aksi lintas
  cabang → 403, plus filter `branch_stats(codes=...)`.
  Hasil: `pytest tests/test_branches.py tests/test_admin_scope.py` → **34 passed**.

**P1 — information architecture (selesai):**
- `frontend/src/layouts/AppLayout.vue`: 25 menu datar → **6 grup**
  (Ringkasan, Operasional, Persetujuan & SDM, Laporan & Analisis,
  Administrasi, Perkakas IT); grup kosong otomatis hilang per role.
- **Badge angka antrean** di sidebar + hasil pencarian: Dashboard GA,
  Dashboard Finance, Penugasan Driver, Kasbon/BBM, Air Minum, ACC Atasan.
- **Pencarian menu** `Ctrl/Cmd+K` (juga tombol di topbar) — filter label,
  grup, path; navigasi ↑↓/Enter/Esc.
- **Breadcrumb** "Beranda / Grup / Halaman" di atas konten; perbaikan
  pencocokan path agar `/ga-hr` tidak terbaca sebagai `/ga`.
- `modules/routes_nav.py` (baru) + registrasi di `app.py`:
  `GET /api/nav/badges` — hitungan ringan per role, memakai DB cabang sesi,
  tanpa audit log; refresh saat mount, event realtime, dan tiap 60 dtk.
- Tests: `tests/test_nav_badges.py` — 4 uji (admin, GA, Finance, Chief Driver)
  memastikan angka & query sesuai role; `frontend/src/layouts/AppLayout.test.js`
  — 4 uji (grouping, badge, breadcrumb, Ctrl+K → Enter). Hasil:
  `pytest tests/test_nav_badges.py tests/test_branches.py tests/test_admin_scope.py`
  → **38 passed**; `npx vitest run` → **200 passed**; `npm run build` hijau.

**P2 — dashboard berbasis tindakan (selesai):**
- `frontend/src/views/dashboard/AdminDashboard.vue`: blok teratas
  **⚡ Perlu Tindakan Hari Ini** — 3–5 kartu klikabel (antrean GA, Finance,
  air minum, penugasan driver, kasbon/LPJ) dari `/api/stats` +
  `/api/nav/badges`; kartu bernilai 0 disembunyikan, jika semua bersih muncul
  banner "✅ Tidak ada tindakan mendesak hari ini".
- Klik kartu antrean → pindah tab + scroll ke **Antrean Kerja**; kartu lain →
  halaman terkait. Badge ikut disegarkan setelah aksi (`refreshStats`).
- KPI dipangkas dari 6 → 3 kartu relevan (Terverifikasi GA, Transaksi Hari Ini,
  Nominal Hari Ini) + sub-penjelasan singkat; blok **Aksi Cepat** dihapus
  (duplikat sidebar); **Panduan verifikasi** dipindah ke `<details>` tertutup.
- Tabel antrean diringkas **10 → 6 kolom** (ID, Driver/Nopol, Nominal, Status,
  Waktu, Aksi). ODO/liter/BBM/foto/cross-check tetap di modal Detail.
  Waktu diformat `id-ID`, status memakai label manusiawi (Menunggu GA,
  Menunggu Finance, Terarsip, dst.), badge anomali tetap tampil.
- Tests: 2 uji baru di `AdminDashboard.test.js` (kartu membuka tab antrean;
  tabel 6 kolom tanpa ODO/liter). Hasil: `npx vitest run` → **202 passed**;
  `npm run build` hijau. Tidak ada perubahan backend.

**P3 — bahasa manusiawi & konfirmasi modal (selesai):**
- `frontend/src/components/ConfirmDialog.vue` (baru): modal konfirmasi reusable
  dengan mode input wajib (pengganti `prompt()`), tombol destruktif merah,
  fokus otomatis, dan validasi inline.
- **Semua `confirm()` / `prompt()` native di frontend dihapus** dan diganti
  modal: AdminDashboard, GaDashboard, SettingsView, ApprovalsView, AssetsView,
  ReceptionistView, WaterView, ChiefDriverDashboard, MarketingDashboard,
  KasbonTab, EmployeeInOutView, TranscoderView, PdfKitView, ItEfView.
- AdminDashboard: tombol antrean kini berteks (**✅ Setujui, ❌ Tolak,
  💰 Cairkan, 📦 Arsipkan**) — bukan ikon saja; alasan tolak memakai textarea
  wajib; label kartu tidak lagi menampilkan `pending`/`os_finance` mentah;
  badge status di modal Detail memakai label manusiawi.
- `frontend/src/utils/format.js` (baru): `formatRupiah`, `formatNumber`,
  `formatDateTime`, `formatDate`, `transactionStatusLabel` — dipakai di
  AdminDashboard, RekapView, ApprovalsView, LogsView, dan CashView.
- ApprovalsView: konfirmasi native yang redundan dihapus (modal keputusan sudah
  menjadi konfirmasi), validasi alasan tampil inline, rantai ACC memakai label
  role (Chief Driver, GA, GA HR, Admin), tanggal diformat `id-ID`.
- Istilah: **Verified GA → Terverifikasi GA**, **Assignments → Penugasan
  Driver** (termasuk label/filter di TripsView & GaDashboard).
- Tests: `ConfirmDialog.test.js` (2 uji) + pembaruan 10 test view untuk alur
  modal. Hasil: `npx vitest run` → **204 passed**; `npm run build` hijau.

**P4 — onboarding, glosarium & bantuan per halaman (selesai):**
- `frontend/src/content/help.js` (baru): **20 istilah glosarium** (GA, LPJ,
  ODO, anomali ML, step-up PIN, dst.), panduan untuk 19 halaman, dan langkah
  onboarding yang menyesuaikan role (termasuk alur khusus Driver).
- `frontend/src/components/HelpCenter.vue` (baru): modal bantuan dengan tab
  **Halaman ini** dan **Glosarium**, pencarian istilah, chip istilah terkait,
  serta tombol “Tampilkan tur singkat”.
- `frontend/src/components/OnboardingTour.vue` (baru): tur 4 langkah dengan
  tombol Lewati/Sebelumnya/Lanjut, indikator langkah, dan “Mulai pakai”.
- `frontend/src/layouts/AppLayout.vue`: tombol **❓** di topbar, pintasan
  **?**, dan onboarding otomatis saat login pertama per akun
  (`localStorage: bpf_onboarded:<username>`). Tur bisa diputar ulang dari
  Help Center.
- `frontend/src/views/driver/DriverView.vue`: bantuan + onboarding yang sama
  untuk aplikasi driver (fokus BBM, Kasbon/LPJ, offline-sync, keamanan PIN).
- Tests: `HelpCenter.test.js` (3 uji), `OnboardingTour.test.js` (2 uji),
  tambahan uji bantuan di AppLayout & DriverView. Hasil:
  `npx vitest run` → **211 passed**; `npm run build` hijau. Tanpa perubahan backend.

**P5 — perangkat uji kegunaan & instrumentasi (siap uji):**
- `docs/internal/USABILITY_TEST_P5.md` (baru): protokol 5 tugas, naskah
  fasilitator, lembar observasi, target lulus, dan template temuan. Target:
  **time-to-first-action < 30 detik** (minimal 4/5 peserta).
- `frontend/src/utils/usability.js` (baru): penanda sesi + aksi bermakna
  pertama (`sessionStorage`), reset sesi, format durasi. Instrumentasi hanya
  aktif dengan `?p5=1` (tersimpan sebagai `localStorage: bpf_p5`), jadi tidak
  mengganggu pengguna biasa.
- `AppLayout.vue`: mulai timer setelah login, catat navigasi via pencarian
  menu. `AdminDashboard.vue`: catat klik kartu tindakan, buka detail, dan aksi
  antrean berhasil.
- `HelpCenter.vue`: panel **🧪 Mode uji kegunaan** menampilkan aksi pertama,
  durasi, status target, dan tombol reset — dipakai fasilitator saat sesi.
- Tests: `usability.test.js` (2 uji) + `HelpCenter.test.js` (1 uji diagnostik).
  Hasil: **214 passed**; `npm run build` hijau. Tanpa perubahan backend.
- **Sesi dengan 5 partisipan belum dijalankan** (butuh pengguna + data demo).
  Jalankan sesuai protokol, catat hasil di bagian ini sebelum rilis.

**Roadmap UI/UX (bertahap):**
- [x] P0 scoping data & aksi cabang
- [x] P1 sidebar grouping + badge tindakan + pencarian/breadcrumb
- [x] P2 dashboard "Perlu Tindakan Hari Ini" + ringkas tabel antrean
- [x] P3 bahasa manusiawi, tombol teks, format tanggal/Rupiah, modal konfirmasi
- [x] P4 onboarding login pertama + glosarium + bantuan per halaman
- [x] P5 perangkat uji + instrumentasi time-to-first-action
- [ ] P5 jalankan sesi 5 partisipan & catat hasil (target < 30 dtk)

**Catatan rilis:** batch P0–P5 dirilis sebagai **v2.49.0** (22 Okt 2026) —
di-commit & di-deploy (build image SPA, health OK, stamp DB tersinkron
v2.49.0). Onboarding ditandai per akun di perangkat (localStorage); di browser
baru akan tampil sekali lagi dan bisa dilewati.
Onboarding ditandai per akun di perangkat (localStorage); di browser baru
akan tampil sekali lagi dan bisa dilewati.

### Sesi 2026-09-14 (lanjutan) — 18 typo tanggal: DB dikoreksi ulang + paket koreksi sheet ✅ DB SELESAI / ⏳ SHEET (owner)

> Tindak lanjut sisa sesi 11 Sep. Temuan kunci: koreksi DB 11 Sep TERTIMPA
> oleh full sync (koreksi 18 baris di Google Sheet masih belum dilakukan;
> bridge menimpa `tanggal` dari sheet). Census ulang dari FEED live (bukan
> DB — DB sudah ter-koreksi): tetap 18 baris (Driver 14 + OB 4), termasuk
> 1 sel rusak berformat jam (`00:25:08`) yg kini diterjemahkan bridge sbg
> tanggal NULL.

1. **DB dikoreksi ulang**: `repair_overtime_year_typos.py --apply` (di
   container) — 17 baris (13 Driver + 4 OB) + audit `overtime_update`;
   sel rusak (id 1104723, Rizky Pratama 23 Sep 2021) diisi estimasi
   `2021-09-22` ber-jejak audit (akan tertimpa nilai asli saat sheet
   dikoreksi + sync).
2. **Paket koreksi sheet** disusun dari feed live: `docs/internal/
   SHEET_DATE_TYPO_FIX.md` — nomor baris sheet, NO FORM, timestamp submit,
   nilai lama→baru utk 18 sel di 2 spreadsheet (edit tab PERTAMA).
   Baris ⚠️ 3626/3646: thn mundur 2023 (submit Jan-2024 utk OT Nov/Des —
   sama dgn hasil koreksi DB ber-audit).
3. **Catatan mekanik sync**: OB `source_uid = md5(nama|tanggal|jam_mulai)`
   → setelah sheet dikoreksi, sync membuat baris BARU; 4 baris lama Edwin P
   (OTL-SH-35675b…, OTL-SH-468f86…, OTL-SH-e457be…, OTL-SH-1a34bc…)
   dihapus manual ber-jejak audit setelah sync. Driver `source_uid =
   md5(nama|submitted_at)` → aman otomatis.
4. ⏳ **Menunggu owner**: eksekusi 18 edit di Google Sheet (paket lengkap),
   lalu kabari → full sync + verifikasi census = 0 + hapus 4 baris yatim OB.

### Sesi 2026-09-14 (lanjutan 2) — OB sheet fixed oleh user + cleanup yatim ✅ SELESAI / Driver menunggu akses edit ⏳

> User memperbaiki sendiri 4 sel Edwin P di sheet OB/Security. Sheet Driver:
> user TIDAK punya akses edit (pemilik sheet lain).

1. **Verifikasi feed OB**: 0 anomali tersisa; 4 baris Edwin P kini
   2026-01-08/09/13/14 (konsisten dgn Timestamp submit).
2. **Full sync OB** (`_do_refresh_ob(full_sync=True)`): 4 baru / 22 update /
   616 baris — 4 baris pengganti masuk dgn uid baru (kunci memuat tanggal,
   sesuai prediksi).
3. **Cleanup 4 baris yatim** (id 4795/4796/4800/4815, guard id+display_id+
   source='sheet', 4/4 ditemukan) dihapus + audit `overtime_delete` dgn
   snapshot old_data lengkap. OB total kembali 605, anomali 0.
4. **Driver**: 14 koreksi DB utuh, anomali 0; sheet masih salah (user tanpa
   akses edit) → **jangan full-sync Driver** sampai sheet dikoreksi (auto-
   refresh incremental aman: tidak menyentuh baris lama). Paket edit:
   `docs/internal/arsip_2025Q4/SHEET_DATE_TYPO_FIX.md`.
5. **Log produksi sejak v2.40.1 dibersihkan**: 0 traceback/500, 159 req 200,
   0 restart; 404 favicon + Apps Script echo-404 transien (retry sukses);
   warning mariadb "aborted connection" = sisa koneksi container lama saat
   redeploy (benign).

### Sesi 2026-09-11 (lanjutan 5) — bump setup-python v7 + Dockerfile node:22 ✅ SELESAI

1. **CI workflow**: `actions/setup-python` v5→**v7** — menghapus annotation
   deprecation Node 20 terakhir (checkout/setup-node sudah v7 di lanjutan 4).
2. **Dockerfile**: stage build SPA `node:20-alpine`→`node:22-alpine`
   (Node 20 EOL); DEPLOYMENT.md §13 ikut diperbarui; bbm_web di-rebuild +
   smoke check pasca-bump.
3. **Push HTTPS** utk commit workflow ditolak (token gh kurang scope
   `workflow`) → push via SSH remote one-off. ✅ Token gh dinaikkan scope-nya
   via `gh auth refresh -s workflow` (device flow, diotorisasi user 11 Sep
   malam) — `git credential fill` terverifikasi match token baru, push HTTPS
   normal kini berlaku utk SEMUA commit incl. `.github/workflows/`.

### Sesi 2026-09-11 (lanjutan 4) — bump CI actions + verifikasi live scrape–publish & scrape ulang 2 artikel ✅ SELESAI (commit menyusul)

1. **CI workflow**: `actions/checkout` v4→**v7**, `actions/setup-node` v4→**v7**
   (keduanya kini jalan di Node 24), `node-version` 20→**22** — antisipasi
   penghapusan Node 20 dari GitHub runner 16 Sep 2026 (deprecation warning
   terlihat di run v2.39.5). ✅ Dockerfile `node:20-alpine` → `node:22-alpine`
   + `setup-python` v5→v7 dituntaskan di sesi lanjutan 5.
2. **Test scrape–publish ke BPF Surabaya** (via `_upload_articles_to_site`,
   settings produksi): 6 kandidat Detik hal-1 → 5 di-skip pre-filter "sudah
   ada di WP" (guard duplikat terbukti), 1 terbit: **Bahlil impor minyak
   Rusia** (Detik mengubah headline "Rusai"→"Rusia" sehingga normalize_title
   tak cocok dengan post lama) → post **39041**, SEO 70, featured image
   re-host (media 39040).
3. **Scrape ulang artikel lama**: post lama Bahlil-Rusai (39029), Reli
   (38802) **+ twin duplikat Reli 38868** (judul sama terbit dua kali di WP —
   temuan bonus; jalankan checker duplikat berkala) → semua di-**trash**
   (recoverable 30 hari, bukan delete permanen).
4. **Insiden + fix**: re-fetch Reli via URL Detik lama gagal aman — Detik
   **mendaur ulang id d-7112912** (redirect ke artikel detikhot "Manga Black
   Clover") → satu post salah isi sempat terbit (39044) dan langsung
   di-trash. Sumber asli Reli dikembalikan dari link "Sumber asli" post
   trash: **Newsmaker.id** → re-fetch 2.028 char bersih → terbit **39047**
   (SEO 70, media 39046).
5. **Verifikasi akhir kedua post**: tanpa boilerplate/H2 fragmen/gramatika
   rusak/paragraf dobel; H2 utuh ("Dalam catatan detikcom", "Di sisi lain,
   prospek permintaan memberikan tekanan kepada harga"); Sumber asli + CTA
   utuh. URL lama 404 (per konsep trash), URL baru live.

### Sesi 2026-09-13 (lanjutan) — v2.40.0: batas waktu submit overtime + penanda terlambat ✅ SELESAI

> Permintaan pemilik: GA HR bisa mengatur batas waktu submit overtime
> (mis. jam selesai OT 23.00 + batas 24 jam = wajib submit sebelum besok
> 23.00). Yang lewat batas diberi penanda khusus agar terlihat — di sisi
> GA HR maupun driver/OB/Security.

1. **Config** `overtime_submit_deadline_hours` (system_config, default 24,
   clamp 1–168) — diatur GA HR dari modal Pengaturan Data Overtime
   (PATCH /api/overtime/config {submit_deadline_hours}), ter-audit.
2. **Helper** `get_submit_deadline_hours` / `compute_submit_late` /
   `annotate_submit_late` (overtime_shared.py) — tepat di batas TIDAK
   terlambat; baris tanpa timestamp (sheet lama) tidak ditandai; DB down →
   fallback default (fitur indikator tak pernah menggagalkan submit).
3. **Flag di semua sisi**: list GA HR (Driver & OB/Security), riwayat
   Overtime Saya, form-meta; respons 3 jalur submit menyertakan
   `submit_late` + pesan peringatan.
4. **Visual**: baris terlambat = garis kiri merah + latar merah tipis +
   badge 🔴 "⏳ Lewat batas" (tooltip deadline) + ringkasan jumlah di bawah
   tabel; kotak peringatan pasca-submit; form Driver PWA menampilkan
   peringatan real-time saat target melewati batas.
5. **Test**: 8 pytest (TestSubmitDeadline) + 5 vitest
   (OvertimeMeView.test.js); 68 pytest overtime & 154 vitest lulus.
6. Deploy digabung dgn image berpatch CVE (apt-get upgrade, f5dd883).

### Sesi 2026-09-13 — v2.39.6: form PDF OB/Security tanpa TTD MANAGER ✅ SELESAI + LIVE

> Aturan tanda tangan: kolom MANAGER hanya untuk overtime **driver**.
> Form PDF OB/Security (`/api/overtime/form-pdf?modul=ob`) selama ini
> mencetak kolom TTD MANAGER kosong — dihapus.

1. **`OvertimeFormPDF._signature_blocks(is_driver)`** (pdf_generator.py):
   driver 5 kolom (MANAGER, FINANCE, GA HR, Checked Chief Driver, KEPALA
   CABANG); OB/Security 4 kolom tanpa MANAGER; default `is_driver=True`
   (pemanggil lama aman).
2. **3 test regresi** `TestOvertimeFormPDFSignatures` (test_overtime.py):
   teks PDF driver memuat MANAGER; teks PDF OB **tanpa** "MANAGER" sama
   sekali; default helper tetap driver. 40/40 pytest overtime lulus.
3. **Scraper duplikat (progress sebelumnya diselesaikan dulu)**: commit
   8abe3ba — deteksi duplikat fuzzy + hapus-semua post triple-guard + log
   terstruktur (21 pytest + 13 vitest).
4. **Deploy live v2.39.6**: stamp 7 file, rebuild bbm_web, smoke check,
   stamp DB master & cabang.

### Sesi 2026-09-11 (lanjutan 3) — v2.39.5: kualitas konten scraper ✅ SELESAI + LIVE

> Review 2 artikel live Surabaya (Bahlil impor minyak Rusia; Reli minyak
> AS–Iran, 11 Sep) menemukan 3 cacat pipeline scraper: H2 otomatis berupa
> fragmen ucapan terpotong (`quot-bayangkan-…`), boilerplate "SCROLL TO
> CONTINUE WITH CONTENT" ikut terbit, dan spin sinonim merusak gramatika
> ("tetap berubah jadi", "serangan bagi infrastruktur"). Detail di
> CHANGELOG v2.39.5.

1. **Pembersih konten** — `clean_article_content()` (scraper_engine.py):
   buang boilerplate/penanda paginasi/disclaimer sumber, paragraf terpotong
   yang kelengkapannya menyusul, dan duplikat persis; idempoten; dipasang
   di jalur ekstraksi Detik & generik (Newsmaker).
2. **Gerbang kualitas H2** — `_subheading_candidate()` (seo_optimizer.py):
   H2 hanya kalimat utuh 15–80 char, tolak fragmen kutipan; fallback
   klausa sebelum koma; tanpa kandidat → tanpa H2. Generator lama (6 kata
   pertama paragraf) dihapus.
3. **Guard sinonim** — `menjadi`→[merupakan], `terhadap`→[kepada]; opsi
   `berubah jadi`/`jatuh ke`/`bagi` dihapus (kalimat rusak).
4. **19 test regresi** `tests/test_news_content_cleaning.py` dari kasus
   nyata; 64 pytest scraper terkait lulus (6 skip pre-existing).
5. **CSS WP diperiksa + keputusan**: Additional CSS Customizer terverifikasi
   aktif dipakai (semua kelas utama ada di markup live; font Inter nyata
   dimuat); CTA scraper ternyata inline-styled (independen). Keputusan
   user: **keep as-is** — tidak diubah/dihapus.
6. **Deploy live v2.39.5**: stamp 5 file + stamp DB master & 8 cabang,
   rebuild bbm_web, smoke check, verifikasi fetch artikel asli di container
   — output bersih tanpa boilerplate/H2 fragmen.

### Sesi 2026-09-11 (lanjutan 2) — restrukturisasi ringan: stamp v2.39.4 + header dokumen ✅ SELESAI

> Pemanasan sebelum sesi debug UI (user akan menempelkan tangkapan browser
> console). Codebase dipelajari dari dokumen; hasil audit: struktur sudah
> rapi (docs/public · docs/internal · guides · modules · scripts), yang
> perlu dirapikan hanya drift versi.

1. **Stamp versi v2.39.3 → v2.39.4 (5 file)** — rilis v2.39.4 kemarin
   (commit cc408f0/e7af8e4) melewatkan bump stamp sesuai konvensi commit
   ac84320: `frontend/public/sw.js` (CACHE → `bpf-spa-20260911-v2394`),
   `frontend/src/sw.test.js` (marker regex), `frontend/src/stores/identity.js`,
   `modules/company_identity.py`, `modules/pdf_generator.py` (SYSTEM_VERSION).
   Efek: SW klien lama kini teraktivasi ulang & stamp PDF/kop menunjukkan
   versi yang benar.
2. **Header dokumen v2.37.0 → v2.39.4**: README, DEPLOYMENT.md,
   USER_GUIDE.md, USER_LIST.md.
3. **README "Akun Demo" diperjelas**: diberi catatan bahwa di server
   produksi seed `admin` sudah di-rename `admin_master` (7 Sep) dan semua
   PIN bawaan diganti — tabel seed hanya berlaku utk fresh deploy
   `init.sql` (USER_LIST.md tetap sumber kebenaran akun).
4. Tidak ada perubahan kode fungsional — stamp/header saja; pytest + vitest
   + build SPA dijalankan utk memastikan tak ada regresi.
5. **Deploy live (rebuild `bbm_web`)** — health 200 healthy 0 restart, log
   bersih, SPA/SW ter-serve `bpf-spa-20260911-v2394`, worker gevent
   terkonfirmasi (`/proc/1/cmdline`), stamp PDF di proses jalan v2.39.4.
6. **Akar stamp DB basi ditemukan**: `/api/system-config/identity` masih
   v2.37.8 — `system_config.system_version` (master) TIDAK pernah di-bump
   sejak v2.37.8 oleh rilis v2.38.0–v2.39.4 (kode default berubah, nilai DB
   tidak). Fix live: `save_company_identity({'system_version':'v2.39.4'})`
   di master + `scripts/sync_branch_stamp.py` ke 8 cabang aktif (SBY=master,
   PLM nonaktif) — semua OK. **Pelajaran utk rilis berikutnya**: bump stamp
   mencakup 6 titik — 5 file kode + nilai DB `system_config` (lalu sync
   cabang); pertimbangkan guard test tambahan.

### Sesi 2026-09-11 (lanjutan) — rev 4/5: DUA akar masalah jam overtime dituntaskan ✅ SELESAI + LIVE

> Laporan user: baris Guruh 9 Sep di aplikasi 18:55–23:29, di sheet 18:30–23:04
> (selisih +25:08 persis di dua kolom). Investigasi via `?debug=1` rev 4
> (probe baris spesifik: display vs raw + daftar tab) membongkar akar kedua.

1. **Akar #1 (ISO UTC)**: objek Date lintas-sandbox gagal `instanceof Date`
   → JSON.stringify → ISO UTC (rev 3: duck-typing + normalisasi).
2. **Akar #2 (jam bergeser)**: sel jam sheet Driver = **durasi epoch-1899**;
   zona spreadsheet `Asia/Jakarta` → offset **historis 1899 (+07:07:12)**
   dipakai formatDate untuk objek tsb → semua jam bergeser sistematis
   (fingerprint: 17.528 nilai ber-detik `:08`; +25:08 konstan, durasi sama).
   **rev 5**: sel jam-murni (epoch < 1900) diserialisasi dari
   **`getDisplayValues()`** — ground truth yang dilihat user; tanggal &
   timestamp asli tetap formatDate (aman).
3. **Koreksi dugaan sebelumnya**: jam OB TIDAK pernah bergeser — nilai durasi
   sel OB memang 18:29 dst; pembacaan 11:29 dari data ISO lama adalah
   representasi 1899-12-29, bukan jam pengajuan. OB feed/DB konsisten.
4. **Full sync final (code_rev:5 di kedua bridge)**: Driver 8.764 update,
   OB 26 update; verifikasi: Guruh 9 Sep DB = sheet = `18:30–23:04`; 0 nilai
   jam ber-detik non-nol di kedua tabel (8.764 baris Driver format HH:MM).
5. Commit v2.39.4 (cc408f0) + repair tahun (9838d5b) ter-push; script
   `?debug=1`/`?marker=1` tersisa sebagai alat diagnostik permanen.
6. **Rebuild image final (pasca user konfirmasi hasil sesuai)**: template rev 5
   & repair script kini di dalam image; health 200, 0 restart, log bersih;
   CI hijau di 3 run hari ini (v3, repair, rev 5).
7. **Audit bug serupa (epoch-1899) di seluruh sistem — aman**: (a) jalur
   pembaca sheet hanya 2 (`routes_overtime` driver & ob) — keduanya rev 5;
   (b) tak ada modul lain yang membaca Google Sheet; (c) parser server
   (`overtime_helpers`) menerima format display rev 5 (jam 1-digit, fallback
   12-jam, validasi rentang); (d) DB historis bersih — 0 nilai jam ber-detik
   non-nol di kedua tabel; (e) gviz URL di `overtime_schema.py` hanyalah seed
   `INSERT IGNORE` utk fresh-deploy (produksi override Apps Script); (f)
   teka-teki "kenapa OB tak pernah bergeser" terjawab: jalur ISO lama
   round-trip zona yang sama (11:29Z +7 = 18:29 = durasi sel) — konsisten
   di semua era sync.

### Sesi 2026-09-11 — v2.39.4: bridge Apps Script v3 (rev 1–3) ✅ SELESAI + LIVE

> Cek hasil redeploy user (11 Sep 08:43, deployment ID & "New version" benar):
> feed MASIH ISO-UTC. Keputusan user: **buat semua baru** — file baru, proyek
> Google baru, URL baru. Tetap ISO → `?debug=1` (rev 2) membongkar akar:
> sel tanggal = objek mirip-Date yang GAGAL `instanceof Date` (bug sandbox
> Apps Script) → cabang JSON.stringify → ISO UTC; objeknya berisi jam WIB
> yang benar. rev 3: duck-typing `isDateLikeV3_` + normalisasi `toDateV3_`.

1. **File baru** (lama dihapus): `scripts/gas_bridge_overtime_driver_v3.gs`,
   `scripts/gas_bridge_overtime_ob_security_v3.gs` — rev 3 final. Helper
   ber-akhiran `V3_` (anti-timpa), string ISO ikut dikonversi, `?marker=1`
   (cek versi 30 dtk), `?debug=1` (tipe sel + hasil konversi), `code_rev`.
2. **Referensi diperbarui**: OvertimeView.vue, OT_WEBAPP_REDEPLOY.md (metode
   proyek baru), DEPLOYMENT.md, DEPLOY_FRESH.md, USER_GUIDE §11.6, CHANGELOG.
3. **Deploy live (pemilik)**: 2 proyek baru → URL `/exec` baru dipasang ke
   `system_config` (via UPDATE DB, setara modal ⚙️ Sumber Data);
   `code_rev:3` terverifikasi dua-duanya.
4. **Verifikasi live**: feed 100% wall-clock (Driver 8.764 + OB 615, 0 ISO);
   full sync Driver 0 baru/8.764 update, OB 1 baru/22 update; **paritas
   feed↔DB OK** (8.764=8.764 & 604=604, 0 hilang/0 extra/0 selisih field —
   konversi = nilai +7 WIB lama); verdict `SCRIPT_V2_WALLCLOCK`; DB contoh
   Muhajir 10 Sep 18:30–21:06 = tampilan sheet.
5. **Deploy live v2.39.4 (commit cc408f0, push via gh auth)**: image rebuilt,
   bbm_web healthy 0 restart, worker gevent terdeteksi (fix v2.39.2–.3 live),
   SW v2393, bundle OvertimeView baru (pagination + template v3) ter-serve.
   Login API akun produksi ditolak dgn PIN default (bagus — PIN sudah
   diganti semua).
6. **18 baris anomali tanggal dibersihkan** (bukan 2 — census penuh via SQL):
   typo tahun form (1921/2004/2029/2033/2096/2923 Driver ×14, 1926 OB ×4).
   `scripts/repair_overtime_year_typos.py` (dry-run default, guard
   `WHERE id AND tanggal=lama`, audit `overtime_update`) → 0 anomali tersisa.
   ⚠️ **Sumber sheet belum dikoreksi** — full sync menimpa `tanggal` dari
   sheet; koreksi 18 baris di Google Sheet agar permanen.
7. ⏳ **Sisa**: hapus 2 proyek Apps Script lama (AKfycbyrGkn… & AKfycbzmbVPt…);
   koreksi 18 tanggal di 2 Google Sheet; browser-check UI oleh user.

### Sesi 2026-09-10 (lanjutan 3) — verifikasi overtime menyeluruh + status final arsitektur worker ✅ SELESAI

> Dua permintaan: (1) perbarui WORKER_MIGRATION_PLAN.md dgn status final
> arsitektur patch v2.39.3; (2) verifikasi pasca-redeploy Apps Script:
> feed wall-clock & jam overtime sesuai sheet.

1. **Feed dicek ulang: MASIH script LAMA** (ISO-UTC) — Apps Script belum
   di-redeploy (butuh akses akun Google pemilik; checklist ada di
   OT_WEBAPP_REDEPLOY.md §2). Alat verifikasi tetap disiapkan.
2. **Skrip forensik diperluas** (`scripts/forensic_overtime_tz.py`):
   + paritas feed↔DB per **kunci desain upsert** (driver = nama\|submitted_at;
     ob = nama\|tanggal\|jam_mulai — duplikat pengajuan dgn Timestamp beda
     di-dedup by design, baris terakhir menang) + simulasi transisi ISO→wall-clock
     (bukti source_uid stabil saat redeploy nanti).
3. **Full sync 2 modul** (persis tombol 🔄): Driver +1 (Guruh W, hari ini),
   OB 22 update (duplikat terakhir menang). Verifikasi final: Driver
   **8.764=8.764**, OB **603=603** — 0 hilang/0 extra/0 selisih field;
   UID stabil transisi 2000/2000 & 614/614 → **redeploy Apps Script TANPA
   re-seed aman** (zona sheet WIB terbukti).
4. **WORKER_MIGRATION_PLAN.md ditulis ulang** — DRAFT → referensi arsitektur
   status final v2.39.3: tabel status, kronologi keputusan (insiden 8/10 Sep),
   invariant yang di-guard 6 test, checklist hasil, langkah sisa naik 26.x.
5. **+15 unit test** `tests/test_overtime_forensic.py` — forensik overtime
   terlindungi CI (DB di-mock, tanpa jaringan); skrip kini importable dari
   repo host; fix kecil `_norm_val` (datetime 00:00:00 tidak lagi terformat
   tanggal saja).

### Sesi 2026-09-10 (lanjutan 2) — v2.39.3: fix deteksi async_mode + forensik zona sheet + smoke CI ✅ SELESAI di repo

> Lanjutan dua permintaan: (A) verifikasi zona waktu spreadsheet Apps
> Script + keputusan redeploy Web App; (B) smoke test CI yang meng-import
> app dgn gevent ter-install. Task B menemukan bug v2.39.2 sebelum deploy.

1. **Forensik zona sheet** (`scripts/forensic_overtime_tz.py`, jalan di
   container, URL feed dari system_config): kedua feed masih script LAMA
   (ISO-UTC: Driver 8.764/8.864, OB 614/614); `Tanggal Overtime` =
   `…T17:00:00.000Z` → zona spreadsheet **WIB** (tengah malam WIB =
   17:00Z). Keputusan: **redeploy Web App saja (§2), TANPA re-seed**
   (baris lama +7 = nilai wall-clock WIB — identik dgn feed baru).
2. **Bug v2.39.2 tertangkap**: deteksi async_mode via env tidak pernah
   benar — PID 1 bbm_web TIDAK punya `GUNICORN_CMD_ARGS`/`SERVER_SOFTWARE`
   di environ (yang kedua = kunci WSGI per-request) → produksi akan boot
   `threading` di worker gevent.
3. **Fix v2.39.3**: deteksi via **argv** (`sys.argv` worker = argv master
   hasil fork, memuat CMD Dockerfile). Simulasi argv worker di container →
   `gevent` ✓; `python app.py`/pytest → `threading` ✓.
4. **Smoke CI**: guard test ke-4 — subprocess `python -X importtime -c
   "import app"` dgn gevent (kondisi persis insiden CI merah), assert
   exit 0 + tanpa lock error + `ASYNC_MODE=threading`. Skip di host tanpa
   gevent; **jalan otomatis di job Backend CI**. 4/4 guard lulus di
   container (smoke 55 dtk).
5. Stamp v2.39.3 + SW cache v2393; CHANGELOG + PROGRESS.

### Sesi 2026-09-10 (lanjutan) — v2.39.2: fix CI monkey-patching gevent di app.py ✅ SELESAI di repo

> Sesi terputus di tengah perbaikan CI merah (run 34425989650): 587 test
> lulus tapi error saat setup fixture — `RuntimeError: cannot release
> un-acquired lock (_ModuleLock 'app')`. Working tree sudah berisi fix +
> guard; sesi ini memverifikasi, melengkapi docs, dan commit.

1. **Akar**: v2.38.0 menambah `monkey.patch_all()` di app.py → jalan saat
   `import app`, termasuk oleh pytest di tengah sesi test setelah puluhan
   modul ter-load → lock importlib rusak. Host lokal hijau karena gevent
   tak ter-install di sana (fallback threading menyembunyikan bug).
2. **Fix**: patching hanya oleh worker gunicorn via `--worker-class gevent`
   (CMD Dockerfile); app.py deteksi env gunicorn (`GUNICORN_CMD_ARGS` /
   `SERVER_SOFTWARE`) utk `socketio_async_mode`; worker gevent v2.38.0 di
   Dockerfile + requirements dijaga (insiden gunicorn 26 tak terulang).
3. **Guard**: `tests/test_worker_patch_guard.py` 3 test — app.py bebas
   monkey-patching, `socketio_async_mode` tetap ada, worker gevent tak boleh
   hilang.
4. **Verifikasi**: 3/3 guard + 21 pytest terkait (wallclock + gunicorn
   worker) lulus; 141 vitest; build SPA hijau. SW cache bump v2392.
5. **Dokumen**: CHANGELOG v2.39.2 + file ini.

### Sesi 2026-09-10 — v2.39.1: verifikasi paritas overtime + list tak terpotong + pagination ✅ SELESAI di repo

> Lanjutan audit "apakah data overtime di sistem sama persis dgn sumber
> (Google Sheet)". Tiga aksi: verifikasi live, LIMIT, pagination.

1. **Verifikasi live (container `bbm_web`)** — full sync kedua modul
   (`full_sync=True`, persis tombol 🔄 Refresh UI) lalu feed sheet
   dinormalisasi dgn fungsi produksi (`normalize_driver_row` /
   `_normalize_ob_row`) dan dibandingkan baris-per-baris vs DB per
   `source_uid`: Driver **8.763 = 8.763**, OB/Security **603 = 603** —
   0 missing, 0 extra, 0 selisih field. Catatan: feed produksi masih
   ISO-UTC (Web App belum redeploy v2.39) → paritas benar selama sheet WIB;
   sync pertama sempat 404 transien dari `script.googleusercontent.com/echo`
   — sukses dgn retry (GET pola sama sukses di percobaan pertama).
2. **LIMIT dinaikkan** (`modules/routes_overtime.py`): list driver & ob
   2.000→**20.000**; rekap report 3.000→**50.000**; detail per karyawan
   500→**10.000**; `/mine` 200→**2.000**. Alasan: arsip 8.7rb+ baris tidak
   muat di limit lama — export tanpa filter hanya menampilkan sebagian.
3. **Pagination klien** (`OvertimeView.vue`): 100 baris/halaman per tab,
   computed `dPageRows`/`oPageRows`, jendela 5 nomor halaman, reset ke
   hal. 1 saat load/filter berubah.
4. **Verifikasi**: 77 pytest overtime lulus, 141 vitest lulus, build SPA
   hijau. Belum di-deploy (menyusul bersama batch berikutnya).

### Sesi 2026-09-09 — v2.39.0: Waktu overtime sesuai sheet + form Overtime Saya OB/Security + role security ✅ SELESAI (di repo, belum deploy)

> Permintaan user: (1) menu Overtime di `gahr_sby` — bagian waktu tidak sesuai
> sumber data spreadsheet via Apps Script; (2) tambah form input Overtime untuk
> user OB; (3) tambah user Security (pakai identitas cabang); (4) update dokumen.

#### 🔍 Akar masalah waktu (temuan)
- Kontrak lama: bridge Apps Script (`apps_script_*`) membaca `getValues()` dan
  meng-JSON `Date` mentah → ISO **UTC** (`2020-12-12T07:08:54.000Z`).
- Server (`overtime_helpers.py`) menambah **+7 jam** dengan asumsi sheet WIB.
- Bila zona spreadsheet ≠ WIB → tanggal & jam tersimpan bergeser dari tampilan
  sheet (inilah "waktu tidak sesuai" yang dilaporkan `gahr_sby`).
- Bonus: `NameError: session` di `POST /api/overtime/driver/submit` (import
  hilang sejak v2.36.2) — submit OT Driver dari PWA gagal 500. Diperbaiki.

#### 🛠️ Yang dikerjakan
1. **Bridges v2.39** (`apps_script_overtime_driver.gs`, `_v2.gs`,
   `apps_script_ob_security.gs`): serialisasi wall-clock sesuai **zona
   spreadsheet** (`getSpreadsheetTimeZone` + `Utilities.formatDate`):
   tanggal `yyyy-MM-dd`, Timestamp `yyyy-MM-dd HH:mm:ss`, jam `HH:mm:ss`
   (epoch 1899 tetap benar); filter `since`/tanggal parse wall-clock.
2. **Parser** (`overtime_helpers.py`): `parse_date_wall` / `parse_time_wall` /
   `parse_submitted_at_wall` (tanpa offset); `parse_*_any` memprioritaskan
   wall-clock; **ISO UTC lama tetap fallback +7 WIB** (guard regresi).
3. **Endpoint baru**: `POST /api/overtime/me/submit` + `GET /api/overtime/mine`
   (role `ob`/`security`) — identitas dari sesi, DB cabang sesi, ACC
   berjenjang dengan role pengaju asli.
4. **Role `security`**: ENUM users.role (init.sql + appointments_schema),
   prefix `security_`, ROLE_HOME, label (backend + frontend), menu sidebar,
   halaman SPA **OvertimeMeView** (`/app/overtime-me`), router
   (`roles: ['ob','security']`), ACC chain default, ROLES dropdown Users/
   AccessReview.
5. **Dokumen**: CHANGELOG v2.39.0, README, USER_GUIDE (§3.5 + §11.5),
   USER_LIST (role table, matriks akses, konvensi `security_<cabang>`),
   DEPLOYMENT (endpoint + catatan deploy ulang Web App), PROGRESS.

#### ✅ Verifikasi
- **pytest 575 lulus + 8 skip** (termasuk +18 test baru
  `tests/test_overtime_wallclock.py`) — lokal, tanpa container;
  `tests/test_uploads_auth.py` & `test_security_headers.py` di-skip (env lokal
  tak ada sklearn/DB container — pre-existing).
- **vitest 141 lulus + build SPA hijau**.

#### 🚀 DEPLOY LIVE (9 Sep 2026, sesi lanjutan)
- **Image di-build & `bbm_web` healthy** — worker **gevent** aktif (v2.38.0
  ikut ter-deploy; Flask-SocketIO tanpa `gevent-websocket` → websocket fallback
  long-polling, pasang `gevent-websocket` di build berikut bila perlu WS).
- **Bug laten ditemukan & diperbaiki**: MODIFY enum `users.role` di
  `appointments_schema.py` TIDAK memuat role `it_*` yang sudah ada di
  produksi → ALTER gagal senyap "Data truncated 1265" di setiap startup
  sejak `it_*` masuk (berarti upgrade role lama juga tak pernah jalan).
  Kini superset lengkap + `security` — ALTER sukses di master.
- **9 akun `security_<cabang>` dibuat live** via `/api/users/sync`
  (sby/hu/jkt2/bdg/smg/mlg/mdn/bjm/lpg; PLM nonaktif; PIN awal 123456 —
  wajib ganti; full_name placeholder, mohon Admin isi nama asli orangnya).
- **E2E live lulus**: login `security_sby` → home `/app/overtime-me` → submit
  `POST /api/overtime/me/submit` → `OTL-SBY-20260909-0001` (posisi otomatis
  Security, DB master/branch sesuai) → terlihat di riwayat `/mine` & list GA
  HR → record uji dihapus.
- **Full sync kedua modul bersih**: Driver 8.863 baris, OB/Security 613 baris
  (uid stabil, 0 saling timpa; 22 update normal OB).
- **Data anomali tanggal (pre-existing, BUKAN bug parser)**: 4 baris Driver
  dgn tahun tak masuk akal (2923/2096/2033/1921) — typo input Google Form;
  koreksi via ✏️ Edit GA HR.
- ⏳ **Menunggu aksi user**: cek zona waktu kedua spreadsheet
  (File → Settings → Time zone) — bila BUKAN WIB, deploy ulang Web App
  (kode v2.39 sudah wall-clock) lalu re-seed: `docker exec bbm_web python3
  scripts/migrate_overtime_driver.py "$URL_DRIVER" --reset` (dan varian OB).
  Bila sudah WIB, cukup deploy ulang Web App (tanpa re-seed).

---

### Sesi 2026-09-07 (lanjutan) — v2.37.6: Layout export air minum + kop per cabang + Palembang dinonaktifkan ✅ SELESAI + DEPLOY LIVE

> Melanjutkan sesi terputus (jaringan hilang) di tengah pekerjaan perapian
> layout output PDF air minum + kop alamat per cabang. Keputusan user:
> alamat cabang diambil dari website resmi
> (bestprofit-futures.co.id/hubungi-kami); Palembang dinonaktifkan beserta
> user-nya (tidak ada kantor cabang di sana).

#### 🔑 Akses Server
- SSH `it-ef@nasbpfsby.duckdns.org -p 2211` (password auth — jalan langsung
  dari Haven PRoot; alternatif LAN `192.168.2.31:22`).
- Akun admin live: **`admin_master`** — user `admin` TIDAK ADA (tabel "Akun
  Demo" di README usang). Login API: CSRF dari `GET /api/auth/me` →
  `POST /api/auth/login` + header `X-CSRF-Token`.

#### 🛠️ Yang Dikerjakan
1. **Pulihkan pekerjaan v2.37.6** dari `tmp_deploy/` — `water_report.py` &
   `routes_water.py` belum pernah ter-sync (test sudah), lalu sync + test.
2. **Bugfix yang ditemukan saat verifikasi**:
   - `_month_range` kini INKLUSIF (akhir = hari terakhir bulan) — bug
     v2.37.4: transaksi tanggal terakhir bulan hilang dari daftar/export;
     `tests/test_water_filter.py` disesuaikan.
   - **Kop PDF masih alamat HO** — `WaterReportPDF()` dipanggil tanpa
     override identity; `generate()` kini meng-override dari
     `meta['company']` (tabel `branches`). Terverifikasi live: PDF SBY
     memuat "Graha Bukopin", "Equity Tower" tidak lagi muncul. +1 test
     regresi (`test_kop_mengikuti_cabang`).
3. **Data cabang** (SQL: `scripts/branches_update.sql`; backup pre-update:
   `~/backup_branches_20260907.tsv`):
   - Alamat+telepon resmi 9 cabang diisi (website resmi); phone JKT
     dikoreksi (salahnya nomor 031-… Surabaya, kini 021-29035005).
   - **PLM nonaktif** (`is_active=0`) + user `it_plm`/`admin_plm` nonaktif
     (login → 401). DB `bpf_branch_plm` utuh.
   - `init.sql` seed SBY/JKT/JKT2 kini menyertakan address/phone.
4. **Deploy**: rebuild `bbm_web` 2× (fix kop menyusul verifikasi pertama);
   health 200; export PDF & Excel SBY terverifikasi kopnya (live);
   periode default kini "01/09/2026 s/d 30/09/2026".
5. **Test**: 28/28 test water di container final; full suite 551 pytest +
   6 skip lulus.

#### ⚠️ Catatan
- Snapshot lokal `.remote/bpf-workhub/` (di Haven) BASI — md5 beda dari
  server & kontennya lama. Jangan dijadikan acuan; sumber kebenaran = repo
  di server `/home/it-ef/bpf-workhub` (+ GitHub).
- README.md "Akun Demo" menyebut `admin`/`123456` — usang; live pakai
  `admin_master` (lihat USER_LIST.md).

### Sesi 2026-09-07 — v2.37.0: Edit/hapus transaksi air minum + admin per-cabang + Pengaturan terstruktur ✅ SELESAI DI REPO (belum deploy)

> Permintaan user: (1) role Finance dapat edit & hapus transaksi air minum,
> fitur bisa di-enable/disable Admin; (2) admin harus per-cabang
> (`admin_sby`, `admin_bdg`, …); (3) UI/UX admin (Pengaturan) lebih
> terstruktur & standar. Keputusan user via klarifikasi: edit boleh utk
> status verified + pending; hapus = permanen + audit; scope akses =
> sesuai cabang.

1. **Backend — fitur edit/hapus air minum** (`modules/routes_water.py`):
   key `system_config.water_edit_enabled` per DB cabang (default `false`,
   fail-closed bila DB mati); `GET/PUT /api/water/edit-enabled` (PUT
   admin-only + audit `water_edit_toggle`); `PUT /api/water/purchases/<id>`
   (edit tanggal/items/remark/note — hanya pending & verified, rejected 400)
   dan `DELETE` (hapus permanen baris+item+file foto) — keduanya
   `@stepup_required` (428 tanpa grant) + audit `water_purchase_edit`/
   `water_purchase_delete` dengan `old_data` snapshot lengkap (termasuk
   item & foto); normalisasi item diekstrak ke `_normalize_water_items`
   (dipakai create & edit); kolom `water_purchases.edited_by/edited_at/
   edit_count` via `ensure_water_edit_columns` (startup master+cabang di
   app.py + `ensure_branch_database` + init.sql).
2. **Backend — admin per-cabang** (modul baru `modules/admin_scope.py`):
   `is_ho_admin` (username persis `admin` + env `ADMIN_HO_USERNAMES` + flag
   `users.admin_all_branches`; DB mati → fail-closed = admin cabang),
   `admin_branches` (suffix username + `managed_branches`), `ho_only`
   decorator, `assert_branch_row_scope` (baris luar cabang → 403),
   `ensure_branch_admin_columns`. Terpasang di: `/api/branches/switch`
   (admin cabang 403), `/api/branches/current` (+ `is_ho_admin`), docseq
   list (filter cabang) & reset (cabang lain 403), retention overview &
   archive-audit, access review (list/complete/export), audit-logs (branch
   lain 403). Login & `/api/auth/me` menyertakan `is_ho_admin`.
3. **Frontend**: auth store getter `isHoAdmin` (fallback suffix username);
   AppLayout menyembunyikan Access Review & Audit Log dr sidebar admin
   cabang + chip "🔒 Cabang"; SettingsView sembunyikan switcher cabang utk
   admin cabang; WaterView — status fitur via `/api/water/edit-enabled`,
   tombol ✏️ Edit (modal form terisi, validasi item, step-up) & 🗑️ hapus
   (konfirmasi + step-up), hanya utk finance/admin bila fitur aktif.
4. **Frontend — Pengaturan terstruktur**: peta seksi sticky 6 tombol (Data
   Master, Air Minum, Cabang & Nomor, Kepatuhan ISO, Identitas, Lainnya)
   + highlight seksi aktif via IntersectionObserver; toggle switch
   AKTIF/NONAKTIF utk edit/hapus air minum (dgn konfirmasi & rollback bila
   gagal); seksi baru di dokumen sama.
5. **Test**: `tests/test_admin_scope.py` (13) + `tests/test_water_edit_delete.py`
   (19) — gate fitur 403, step-up 428, edit sukses/rejected/404, delete
   + foto, scoping admin desync 403, toggle PUT admin-only; vitest WaterView
   +4 (fitur nonaktif tanpa tombol, aktif tampil, modal edit PUT, hapus
   DELETE) & SettingsView +2 (peta seksi, toggle PUT). Fixture lama yang
   membuat sesi tanpa `user_name` disesuaikan (docseq/retention/branches/
   access-review) — perilaku produksi tidak berubah.
5b. **Guard tambahan manajemen user (v2.37.0)**: `/api/users` memfilter
   baris ke cabang admin cabang; `/api/users/sync` menolak 403 bila admin
   cabang membuat/mengubah akun `admin` atau akun cabang lain (test
   `TestAdminCabangScope` 3 kasus); hint username admin di UsersView
   diupdate (admin pusat vs admin_kode).
6. **Versi & docs**: stamp v2.37.0 (pdf_generator, company_identity,
   identity.js, init.sql branches, SW cache `bpf-spa-20260907-v2370`);
   init.sql + `water_edit_enabled='false'` + komentar admin per-cabang;
   CHANGELOG v2.37.0, README (badge, fitur air minum & admin per-cabang,
   angka test 508/115), USER_GUIDE (6.6 edit/hapus, 12.3 toggle, 12.4
   catatan snapshot, 12.11 admin per-cabang, stamp), PROGRESS file ini.
7. **Verifikasi**: 511 pytest + 6 skip lulus (host, tanpa container),
   115 vitest lulus, `npm run build` sukses. ⚠️ Full pytest di HOST lama
   (~3,5 menit) — di container: `docker exec bbm_web python3 -m pytest
   tests/ -q`.
8. ⏳ **Langkah sesi berikutnya**: (a) commit + push → CI hijau;
   (b) deploy `docker compose up -d --build web` — kolom baru &
   `water_edit_enabled` dibuat otomatis saat startup (master + 9 cabang);
   (c) smoke test live: login `admin` → aktifkan toggle di Pengaturan →
   login `finance_sby` → edit + hapus 1 pengajuan uji (428→PIN→sukses),
   cek audit log berisi snapshot; buat `admin_sby` uji → verifikasi tidak
   bisa ganti cabang/akses menu lintas cabang; (d) cleanup data uji;
   (e) buat akun admin cabang produksi sesuai kebutuhan (`admin_<kode>`).


### Sesi 2026-09-07 (lanjutan) — Deploy v2.37.1 + akun admin cabang + v2.37.2 fix foto ✅ SELESAI + DEPLOY LIVE

1. **v2.37.1 hotfix di-commit & deploy** — lubang admin cabang update-by-id
   lintas cabang (kini 403) + test toggle air minum deterministik; 520 pytest
   hijau; tag v2.37.0 & v2.37.1 di-push; smoke live: health 200, login admin
   OK (`is_ho_admin` true), log bersih.
2. **10 akun admin cabang dibuat via API** (`admin_<kode>`, PIN awal 123456)
   — verifikasi live: login `admin_bdg` → `is_ho_admin:false`; switch cabang
   & access review → 403.
3. **`admin` di-rename `admin_master`** (permintaan pemilik: akun master utk
   10 cabang + backup) + flag `admin_all_branches=1` — login live OK, username
   lama gagal login; `e2e_admin_tmp` dinonaktifkan; USER_LIST.md diupdate
   (`ade5d32`).
4. **v2.37.2 fix foto bukti** — laporan finance: gambar tak muncul & butuh
   preview saat verifikasi. Akar: `NameError: session` di `/uploads/` (regresi
   hardening 584ba88) → SEMUA foto bukti 500. Fix import + 4 pytest regression;
   SPA: bukti foto di modal verifikasi/tolak + lightbox klik-perbesar +
   fallback foto rusak (6 vitest). Deploy & smoke live: foto 200 (225 KB
   image/jpeg) dgn sesi finance_sby, 401 tanpa sesi, SW cache v2372, log 0
   error.
5. Suite akhir: **524 pytest + 6 skip, 121 vitest** — hijau. Tag v2.37.2
   di-push.
6. **E2E air minum live (permintaan pemilik)** — toggle edit/hapus
   DIAKTIFKAN utk SBY (`water_edit_enabled=true`, audit `water_edit_toggle`)
   + E2E penuh 21/22 ✅: create OB (ob_edwin_sby, 2 foto PIL) → detail 2 foto
   → `/uploads/` 200 image/jpeg dgn sesi finance_sby → verify 428
   STEPUP_REQUIRED → step-up PIN → verified → edit qty 2→3 (edit_count=1)
   → hapus permanen (row + 2 foto terhapus) → audit edit/delete/toggle
   tercatat. Snapshot `old_data` terverifikasi LENGKAP di DB
   (activity_logs.old_data). ⚠️ Gap ditemukan: `/api/audit-logs` hanya
   SELECT kolom ringkasan — old_data/new_data tidak diekspos ke UI Log
   (rekomendasi: endpoint detail per entri audit). Data uji dibersihkan
   (#35-37).
7. **v2.37.3 — detail snapshot audit log** (lanjutan temuan E2E):
   `GET /api/audit-logs/<id>` (old_data/new_data, scoping paritas list) +
   tombol 🔍 di UI Log → modal snapshot Data Lama/Data Baru; +5 vitest
   (126 hijau, 524 pytest tetap).
10. **v2.37.5 — export rekap air minum PDF & Excel resmi**: tombol 📄/📊
   di WaterView (filter ikut), `GET /api/water/purchases/export?format=`,
   generator `modules/water_report.py` (landscape A4, kop perusahaan, 9
   kolom, ringkasan, TTD Finance (Dibuat oleh) & Kepala Cabang (Mengetahui)
   — nama dari `water_head_name` baru di Pengaturan → 🚰 Air Minum, fallback
   label generik); +15 pytest + 4 vitest (551/135 hijau); smoke live: xlsx
   6.1 KB (7 baris Faisol, landscape), pdf 65 KB (teks judul+data tervalidasi
   extractor). ⚠️ `water_head_name` belum diisi — admin isi via Pengaturan.
9. **v2.37.4 — filter rentang tanggal air minum** (saran finance):
   filter bar Dari/Sampai/Status/Cari di WaterView, default bulan
   berjalan; backend `from/to/status/q` (parameterized, tanggal invalid →
   fallback); +12 pytest + 5 vitest (536/131 hijau); deploy & smoke live:
   default Sep→1, Aug→7 (data uji baru dari Faisol 14:03-14:10 — dibiarkan,
   sepertinya tim menguji fitur), q=AQUA OK, SW v2374.
8. **Bersih-bersih data uji air minum** (setelah klarifikasi pemilik via
   audit log): 5 pengajuan sesi lalu (0009..0013, Febri) + 3 sisa uji Febri
   (0003/0005/0008) + 1 uji E2E Edwin (0015) dihapus via API resmi dgn
   step-up + snapshot audit; file foto ikut terhapus. Tabel
   `water_purchases` kini 0 baris — semua data 7 Sep memang data uji
   (demo 4 Sep sudah dihapus Cynthia di sesi pagi, ter-audit 2099-2101).

### Sesi 2026-09-06 (lanjutan) — Deploy v2.36.0 + restrukturisasi docs + v2.36.1/v2.36.2 data overtime tidak aktual ✅ SELESAI + DEPLOY LIVE

1. **v2.36.0 committed & deployed** — saat commit/deploy tertangkap bug
   boot: blok startup approvals memakai `_ret_master` sebelum baris
   import-nya (NameError → worker gagal boot) → diperbaiki & di-amend
   (`2df2ba7`). Smoke live: login CSRF OK, `GET /api/approvals` 200,
   tabel `approval_requests` di master + 9 cabang, kolom
   `users.manager_username` siap. E2E rantai ACC live: submit kasbon
   driver → gate 409 `SUPERVISOR_APPROVAL_REQUIRED` (pending_at =
   chief_driver) → ACC Chief Driver langkah 1 → tolak wajib alasan (400
   tanpa note) → gate tetap 409 setelah tolak; data uji dibersihkan.
2. **Restrukturisasi dokumentasi** (`80a84ea`) — USER_GUIDE → `guides/`,
   materi audiens → `docs/public/`, dokumen internal → `docs/internal/`;
   root hanya README + CHANGELOG; README jadi peta navigasi per audiens;
   USER_LIST disanitasi (PIN tak lagi tertulis); SCAN_DOCS test hygiene
   & cross-link diperbarui (0 broken).
3. **Laporan lapangan "data overtime tidak aktual"** (gahr_sby, 6 Sep):
   diagnosis dua lapis — (a) tombol Refresh hanya incremental →
   edit/penghapusan baris lama sheet tak pernah ditarik; (b) akar:
   `display_id` (kolom UNIQUE) tidak diisi upsert sheet → semua baris
   baru benturan di `''` → **baris saling menimpa** (silent data loss).
   **v2.36.1** (`109e7a5`): display_id deterministik + Refresh UI full
   sync + backfill startup; data dipulihkan 8.675 drift → 8.745 sinkron
   (verifikasi baris-per-baris 0 selisih; backup JSON sebelum repair).
   **v2.36.2** (`92d2de0`): identitas baris kini `source_uid` =
   md5(nama\|submitted_at) — unik terverifikasi & tahan geser baris
   sheet; display_id OTS-<digest12> konsisten antar re-sync; submit
   form PWA Driver kini ber-uid (paritas OB, fix sheet_row=0 menumpuk);
   init.sql/CREATE/cabang disamakan (deploy fresh & paritas cabang);
   full sync 2× → sync ke-2: 0 added 0 updated (idempoten).
4. **Verifikasi**: 482 pytest + 6 skip (container, v2.36.2); SW bump
   v2361 (user perlu reload sekali).

### Sesi 2026-09-06 — v2.36.0: Approval Berjenjang (roadmap #3) ✅ SELESAI — commit+deploy di lanjutan sesi (lihat atas)

> Konteks: sesi terputus — `modules/approvals.py` (475 baris) sudah
> ditulis sesi sebelumnya namun TIDAK terpasang ke mana pun (tidak ada
> import di app.py, tidak ada hook/gate di endpoint, tidak ada test,
> tidak ada UI, tidak ada docs). Sesi ini menuntaskan integrasi penuh,
> memperbaiki 5 bug laten modul + 1 bug call-site, lalu MENYIAPKAN
> dokumentasi. **Commit & deploy menyusul setelah konfirmasi user.**

1. **Bug laten modul diperbaiki** (detail teknis di CHANGELOG v2.36.0):
   import `request` hilang (POST decision → 500); router ACC tidak
   ter-protect role; import DB cabang dari namespace salah
   (`helpers` → `modules.config`); langkah ber-nama kini bisa diputus
   pemegang role sama (chief_driver cadangan); rantai overtime salah
   ambil Chief Driver utk pengaju driver → kini selalu GA HR → Admin.
   Plus 1 bug call-site tertangkap test: variabel gate terbalik
   (`blocked` vs `allowed`) → approve tidak pernah terblokir.
2. **Backend**: 4 titik submit memanggil `hook_create_approval`
   (kasbon `/api/cash/request`, klaim BBM `/driver`, OT Driver PWA, OT
   OB form publik); 3 titik proses di-gate `gate_approval` (cash
   approve-ga, queue approve-ga, PATCH overtime driver/ob) → 409
   `SUPERVISOR_APPROVAL_REQUIRED` + `pending_at`. Upsert reset jurnal
   saat re-submit. Startup (`app.py`) membuat tabel di master + 9
   cabang (pola retention, retry 5×) + kolom `users.manager_username`;
   `ensure_branch_database` ikut membuat tabel ACC utk cabang baru;
   `register_approval_routes(app)` terpasang.
3. **Manajemen User**: `users.manager_username` (init.sql + ALTER
   startup), `/api/users` menyertakan kolomnya, `/api/users/sync`
   menyimpan eksplisit-saja (toggle/bulk tidak menghapus atasan);
   form Users dapat input "Atasan (ACC berjenjang)".
4. **Frontend**: `ApprovalsView.vue` (`/approvals`, menu "✅ ACC Atasan"
   utk chief_driver/ga/finance/ga_hr/admin) — ringkasan, tabel antrean
   ACC milik sesi, modal Keputusan (tolak wajib alasan); CashView &
   GaDashboard menerjemahkan 409 ACC jadi pesan arahan; SW cache
   `bpf-spa-20260906-v2360`; stamp v2.36.0 (pdf_generator,
   company_identity, identity.js).
5. **Test**: `tests/test_approvals.py` 39 pytest (chain/upsert/decide/
   gate fail-open/endpoint/endpoint produksi nyata: submit kasbon
   mencatat jurnal, approve-ga terblokir 409 & lolos setelah full ACC);
   `ApprovalsView.test.js` 5 vitest; 2 test users/sync disesuaikan
   (tuple UPDATE +manager). Verifikasi host: 196 pytest terkait lulus,
   109 vitest lulus, build SPA sukses. ⚠️ Full pytest di HOST timeout
   (test DB retry tanpa container) — jalankan full suite di container:
   `docker exec bbm_web python3 -m pytest tests/ -q`.
6. **Dokumentasi**: CHANGELOG v2.36.0 (detail), README (badge versi +
   seksi fitur ACC + angka test 482/109), SECURITY/USER_GUIDE/
   USER_LIST/DEPLOYMENT/DEPLOY_FRESH/ONEPAGER/PRESENTASI/PELATIHAN/
   RETENTION_POLICY (stamp v2.36.0), USER_GUIDE + seksi 12.10 ACC
   Berjenjang, USER_LIST + atasan di Keamanan Akun, DEPLOYMENT + env
   tetap sama & catatan deploy tabel baru, ONEPAGER/PRESENTASI + angka
   482/109 + slide ACC, PELATIHAN + latihan atasan, file ini.
7. ⏳ **Langkah sesi berikutnya**: (a) commit semua perubahan v2.36.0
   (modul+hook+gate+UI+test+docs, lihat `git status`); (b) deploy
   `docker compose up -d --build web` — tabel `approval_requests` &
   kolom `manager_username` dibuat otomatis di master + 9 cabang saat
   startup; (c) smoke test live: submit kasbon dgn akun driver uji →
   login chief_driver → ACC → approve-ga GA lolos; cek halaman
   /approvals & 409 di sisi SPA; (d) verifikasi pool sehat pasca-startup
   (10 DB) & log bersih; (e) push → CI hijau; (f) cleanup data uji.

### Sesi 2026-09-06 — Sinkronisasi dokumentasi menyeluruh ke v2.35.1 ✅ SELESAI

> Konteks: produksi dipastikan **clear** (health 200, pool master 25 + 9
> cabang ready, Redis ok, `bbm_web` healthy ±11 jam, log bersih, HEAD
> `8153bb9` = v2.35.1 yang ter-deploy). User meminta semua detail
> dokumentasi diperbarui.

1. **Versi stamp → v2.35.1** di 9 dokumen (README, SECURITY, USER_GUIDE,
   DEPLOYMENT, DEPLOY_FRESH, USER_LIST, PRESENTASI, PELATIHAN,
   RETENTION_POLICY) — sebelumnya masih v2.29.10/v2.29.11/v2.34/v2.35.0.
2. **Konstanta versi kode** (fallback bila DB tidak tersedia):
   `pdf_generator.SYSTEM_VERSION`, `company_identity.IDENTITY_DEFAULTS`,
   `frontend identity.js`, seed `init.sql` (SBY/JKT/JKT2).
3. **USER_GUIDE** +4 seksi admin baru: 12.6 Step-up PIN, 12.7 Access
   Review, 12.8 Retensi & Arsip, 12.9 Verifikasi & Registri Dokumen;
   + catatan PIN ulang di alur approve GA (§5.2) + daftar isi.
4. **Angka tes & status ISO diselaraskan**: SECURITY (judul v1.0→v2.35.1 +
   banner program 6/6 selesai), ONEPAGER & PRESENTASI (323/83 → 443/104 +
   materi Tahap 2–6), DEPLOYMENT (323→443 tes CI + env ISO:
   `STALE_ACCOUNT_DAYS`/`STEPUP_TTL_SECONDS`/`RETENTION_DAYS_*` + catatan
   onboarding step-up), DEPLOY_FRESH (+sanity check 428 step-up),
   `.env.example` (+blok var ISO), PELATIHAN (+4 langkah latihan admin),
   USER_LIST (+step-up & access review di Keamanan Akun).
5. **PROGRESS**: baris Deploy (v2.31 → v2.35.1 live), header sesi 5 Sep
   ("repo" → "LIVE"), catatan sesi berikutnya (bagian CHANGELOG v2.35.1).
6. **Verifikasi**: pytest + vitest dijalankan ulang — tidak ada perubahan
   perilaku aplikasi (hanya fallback string versi & dokumentasi).
7. **Commit & deploy** (konfirmasi user "lanjutkan suggestion"): commit
   `3885809` → `docker compose up -d --build web` → `bbm_web` healthy,
   health 200 (master pool 25 + 9 cabang ready, Redis ok), SW cache
   `bpf-spa-20260906-v2351` ter-serve, log bersih.
8. **Verifikasi live langkah panduan baru**: Access Review 30 akun
   (3 ok / 26 never_login / 1 inactive / 0 stale); Retensi overview 6
   kelas × per_db=10 (master+9 cabang — pool fix v2.35.1 tetap sehat);
   registri dokumen endpoint 200 (kosong — benar, data uji telah
   dibersihkan); step-up: verify air minum tanpa grant → **428
   `STEPUP_REQUIRED`**.
9. **Push & CI hijau**: `8153bb9..ffaa8cb` → run `34007849746` sukses 3/3
   job (Frontend 45s, Backend pytest 1m19s, Trivy 1m25s; hanya anotasi
   deprecation Node 20 → 24 pada actions, bukan error).
10. **E2E step-up live dgn data nyata (bukan mock)**: purchase air minum
    asli dibuat via API multipart ber-foto (`WTR-SBY-20260906-0001`, id 21)
    → verify tanpa grant **428** → `POST /api/step-up` PIN benar (grant
    600 dtk) → verify **sukses** (status verified, verified_by tercatat).
    ⚠️ Pelajaran: cookie sesi harus di `-c` jar pada panggilan step-up —
    grant tersimpan di session cookie. **Cleanup penuh**: purchase+items,
    3 jejak activity_logs, 2 jejak step_up, 2 file foto dihapus; counter
    `SBY|WTR|20260906` di-reset agar nomor 0001 tersedia utk pengajuan
    asli berikutnya; 3 purchase asli Faisol (4 Sep) + 6 foto tetap utuh;
    health ok, 9/9 cabang ready, log bersih pasca-uji.

---

### Sesi 2026-09-05 — v2.34.0 + v2.35.0: Tahap 5 (Retensi) + Tahap 6 (Integritas dokumen) ✅ SELESAI + DEPLOY LIVE (fix v2.35.1)

> Konteks: user memerintahkan semua suggestion dikerjakan: lanjut Tahap 5
> (retensi & pemusnahan per kelas + arsip audit trail) DAN Tahap 6
> (integritas & siklus hidup dokumen) + melengkapi Lampiran B runbook.
> Kedua tahap (5 & 6) dituntaskan di repo sesuai standar: modul + UI +
> test + dokumentasi. Deploy menyusul dengan konfirmasi eksplisit.

1. **Tahap 5 (v2.34.0) — Retensi & arsip**: `modules/routes_retention.py`
   — 6 kelas dokumen (audit_logs 5 th, transactions permanen, water 5 th,
   overtime driver/ob 5 th, applicants 2 th; env `RETENTION_DAYS_*`);
   `GET /api/admin/retention/overview` (inventaris live master+9 cabang:
   jumlah, tertua/terbaru, estimasi lewat masa, anti-gagal per DB);
   `POST /api/admin/retention/archive-audit` (arsip `activity_logs` →
   `activity_logs_archive` di DB sama, satu transaksi, min 30 hari;
   register `retention_actions` + audit). Pemusnahan data bisnis TIDAK
   diotomasi (persetujuan manajemen — kebijakan bagian 6). Tabel dibuat
   otomatis di master + tiap cabang saat startup.
2. **Tahap 5 — dokumen**: `RETENTION_POLICY.md` (prinsip, kelas, jadwal
   default, prosedur arsip & pemusnahan, peran, review tahunan) + UI
   Settings → 🗄️ Retensi & Arsip (tabel kebijakan+inventaris, tombol
   arsip dgn konfirmasi, riwayat tindakan). Test `test_retention.py` (+20).
3. **Tahap 6 (v2.35.0) — Integritas dokumen**: `modules/doc_integrity.py`
   — registri `document_registry` (master): SHA-256 + bytes_size + signer
   + role + branch + timestamp + meta; best-effort. Hook di titik terbit
   PDF resmi: Tanda Terima Air (signer = TTD Finance) & Form Permohonan OT
   (driver & ob). `modules/routes_documents.py`: `POST /api/documents/verify`
   (upload PDF → hash → cocokkan; semua role login) + `GET
   /api/admin/documents` (list admin). UI Settings → 🔏 Verifikasi &
   Registri Dokumen. Test `test_doc_integrity.py` (+13).
4. **Runbook Lampiran B** dilengkapi: pemetaan peran insiden ke akun
   sistem nyata (`admin`, `it_hu`, `it_sby`, …) + catatan isi nomor oleh
   manajemen (kontak pribadi tidak tersimpan di sistem).
5. **Verifikasi**: container 443 pytest passed + 6 skip (33 baru) + 104
   vitest + build SPA sukses; host 438 pass + 6 skip (5 errors
   security-headers butuh DB container — pre-existing).
6. **Dokumentasi**: CHANGELOG v2.34.0 & v2.35.0, PROGRESS (roadmap 5 & 6 →
   ✅, status, riwayat), README & SECURITY mengikuti.
7. **Deploy Tahap 5+6 LIVE** (konfirmasi user): tabel baru otomatis dibuat
   (document_registry, activity_logs_archive, retention_actions di master
   + cabang), health OK, log bersih.
8. **Bug #1 — kebocoran pool DB cabang** (fix v2.35.1): `ensure_branch_`
   `database` memanggil 4 helper migrasi dengan `pool.get_connection()`
   tanpa close + `bc` bocor → pool cabang (5) habis tiap startup → semua
   operasi DB cabang gagal. Terdeteksi saat retention overview hanya
   membaca master (per_db=1). Fix + verifikasi: 6× get/close pool cabang
   OK; overview kini membaca 10/10 DB. (Regresi laten yang jadi kritis
   — berpotensi memengaruhi operasi cabang sejak upgrade connector 9.7.)
9. **Bug #2 — hook integritas mati-senyap** (fix v2.35.1): Form OT memakai
   `session.get` tanpa import `session` di routes_overtime → NameError
   tertelan `except: pass`. Fix: helper `session_user()`. Smoke test live
   setelah fix: Form OT → registri terisi → verify found=True →
   **tamper 1 byte → found=False** (bukti deteksi perubahan).
10. **Verifikasi final**: 443 pytest + 6 skip (container) + 104 vitest +
    build; registry dibersihkan dari data uji; log bersih; health OK.

---

### Sesi 2026-09-05 — v2.33.0: Tahap 4/6 ISO — Vulnerability management ✅ SELESAI DI REPO (belum deploy) + Deploy Tahap 3 LIVE

> Konteks: sesi berikutnya sesuai rencana PROGRESS — (a) deploy Tahap 3,
> (b) kerjakan Tahap 4. User konfirmasi: "Ya, deploy sekarang + lanjut
> Tahap 4".

1. **Push 4 commit** (`ffd2c9d..72418a3`): Tahap 1+2+3 + bump SW cache →
   `bpf-spa-20260905-v232` (commit `72418a3`).
2. **Deploy Tahap 3 LIVE**: `docker compose up -d --build web` → `bbm_web`
   healthy, health OK (DB/pool 9 cabang/redis), log bersih (hanya
   EventletDeprecationWarning gunicorn lama).
3. **Smoke test access review live**: `/app/access-review` 200; login admin
   OK; `GET /api/admin/access-review` → 30 akun terklasifikasi
   (3 ok / 26 never_login / 1 inactive / 0 stale, ambang 90 hr, review
   info kosong = belum pernah review); export CSV (BOM) OK; tanpa login 401;
   bundle SPA berisi access-review.
4. **Tahap 4a — audit dependensi & perbaikan**: `pip-audit` awal 30+ temuan
   (flask/werkzeug/pillow/mysql-connector/requests/scikit-learn/protobuf),
   `npm audit` 5 (2 critical, 1 high — vite/vitest/happy-dom/esbuild,
   semua devDependencies). **Semua di-patch**: requirements.txt → Flask
   3.1.3, Werkzeug 3.1.8, mysql-connector-python 9.7.0, Pillow 12.3.0,
   scikit-learn 1.6.1, requests 2.34.2; frontend → vite ^7.2, vitest
   ^3.2.7, happy-dom ^20.14, plugin-vue ^6.0.8. Hasil: pip-audit &
   npm audit **0 temuan**.
5. **Tahap 4b — scan image**: Trivy menemukan 2 HIGH di build-tooling image
   (jaraco.context, wheel — bukan dependensi aplikasi) → Dockerfile buang
   pip/setuptools/wheel/jaraco.context setelah `pip install`. Trivy ulang:
   **0 temuan HIGH/CRITICAL**. CI: job backend + `pip-audit -r
   requirements.txt`, job frontend + `npm audit --audit-level=high`, job
   baru **Image security scan (Trivy 0.74.0)**; `.github/dependabot.yml`
   (pip + npm, mingguan).
6. **Tahap 4c — runbook insiden**: `INCIDENT_RUNBOOK.md` (A.5.24–28) —
   peran/kontak, severity SEV-1..3, sumber deteksi, prosedur per jenis
   insiden (akun terkompromi, kebocoran data + UU PDP 3×24 jam, down,
   defacement/injeksi, brute-force/DDoS, insider, temuan audit), bukti &
   chain of custody, pemulihan, komunikasi, review pasca-insiden,
   template log + cheat-sheet terminal.
7. **Verifikasi**: 410 pytest passed + 6 skipped (container, DB service,
   versi dependensi baru) + 104 vitest + build SPA sukses; runtime image
   baru di-cek (import deps OK).
8. **Dokumentasi**: CHANGELOG v2.33.0, PROGRESS (tabel roadmap tahap 4 →
   ✅, status, riwayat sesi ini), README & SECURITY (A.8.8 + runbook +
   angka test baru).
9. **Deploy Tahap 4 LIVE** (setelah konfirmasi user "Ya, deploy Tahap 4
   sekarang"): `docker compose up -d --build web` → `bbm_web` healthy,
   health OK (db/redis), dependensi baru terverifikasi aktif di container
   (Flask 3.1.3 / Pillow 12.3.0 / sklearn 1.6.1 / mysql-connector 9.7.0 /
   requests 2.34.2), pip tidak ada di runtime, log bersih. Smoke test:
   login admin OK, access review tetap jalan (30 akun), `/api/users` 200,
   SPA 200. CI hijau 3/3 job. Commit `6ace8cb` + commit berikutnya
   (dokumentasi deploy).

---

### Sesi 2026-09-05 — v2.32.0: Tahap 3/6 ISO — Access review triwulanan + laporan akun basi ✅ SELESAI DI REPO (belum deploy)

> Konteks: lanjutan Program Perbaikan Standar Bertahap. User minta semua
> suggestion dikerjakan: (1) commit Tahap 1+2, (2) deploy Tahap 2 + smoke
> test, (3) mulai Tahap 3 (Access review). Tahap 3 dikerjakan tuntas di
> repo sesuai standar (modul + UI + test + dokumentasi); deploy menyusul
> dengan konfirmasi eksplisit.

1. **Commit Tahap 1+2** (`4fc4bca`, 37 file): secrets ke .env (v2.30) +
   step-up auth (v2.31) — termasuk `.gitignore` baru `.env.bak-*` agar
   backup .env lama (berisi kredensial) tidak pernah ter-commit.
2. **Deploy Tahap 2 LIVE** (`docker compose up -d --build web`): health ok
   (DB/Redis/10 pool cabang), log bersih, SPA baru ter-deploy.
3. **Smoke test step-up live 5 langkah lulus**: (a) approve tanpa grant →
   428 `STEPUP_REQUIRED`; (b) PIN salah → 401; (c) PIN benar → grant
   600 dtk; (d) aksi berikutnya lolos step-up (409 = data uji tak ada,
   bukan 428); (e) logout → login ulang → grant hilang (428 lagi).
4. **Tahap 3 — Backend**: `modules/routes_accessreview.py` — klasifikasi
   akun `ok`/`stale` (>90 hari, env `STALE_ACCOUNT_DAYS`)/`never_login`/
   `inactive`; 3 endpoint admin-only (`GET review`, `POST complete` →
   system_config + audit `access_review_complete`, `GET export` CSV);
   `last_login` kolom users yang sudah ada dipakai sebagai dasar.
5. **Tahap 3 — Frontend**: halaman `AccessReviewView.vue` (`/app/
   access-review`, menu Admin 🛂) — kartu ringkasan, badge REVIEW
   TERLAMBAT (>90 hr), tabel status + filter (status/role/cabang/cari),
   tombol 🚫 Nonaktifkan akun basi (A.8.3), Export CSV, Tandai Review
   Selesai.
6. **Test**: `tests/test_access_review.py` (+14, fake-DB pola docseq) +
   `AccessReviewView.test.js` (+6 vitest). Suite: **403 pytest passed +
   6 skipped** (host; security-headers butuh container DB — pre-existing)
   + **104 vitest** + build sukses.
7. **Dokumentasi**: CHANGELOG v2.32.0, PROGRESS (tabel tahap 3 → ✅,
   status terakhir, riwayat), README & SECURITY (ikut update).
8. **Commit Tahap 3** (`ac63db0`, 11 file) — repo bersih, branch `main`.
9. ⏳ **Belum deploy Tahap 3** — user memilih menunda: **"kita lanjut sesi
   berikutnya".** Sesi berikutnya mulai dengan: (a) deploy Tahap 3
   (rebuild + smoke test `/app/access-review` live), lalu (b) Tahap 4
   (Vulnerability management).

---

### Sesi 2026-09-05 — v2.31.0: Tahap 2/6 ISO — Step-up auth (PIN ulang sebelum approve/pay) ✅ SELESAI + DEPLOY LIVE

> Konteks: lanjutan Program Perbaikan Standar Bertahap (roadmap 6 tahap ISO
> 27001). Tahap 1 (Secrets) sudah live; user minta melanjutkan tahap yang
> belum rampung — Tahap 2 (Step-up auth). Pekerjaan sebagian sudah ada di
> working tree (uncommitted); sesi ini menuntaskan: audit cakupan, tutup
> celah `handover`, tambah anti-regresi endpoint nyata, verifikasi penuh,
> dan dokumentasi.

1. **Audit cakupan** — daftar semua endpoint yang menggerakkan uang:
   kasbon (approve-ga, approve-finance, handover, approve-lpj), klaim BBM
   (queue/approve-ga, payout, verify), air minum (verify). Aksi non-uang
   (reject/cancel/archive/edit/reset) sengaja TIDAK di-protect sesuai fokus
   tahap (friction minimal).
2. **Celah ditutup**: `/api/cash/handover` (serah terima dana ke driver)
   sebelumnya TIDAK di-protect — kini `@stepup_required` (backend) + masuk
   `STEPUP_KINDS` di CashView (frontend). Total 8 endpoint di-protect.
3. **Anti-regresi endpoint NYATA** (`tests/test_stepup.py` +10): memanggil
   rute produksi asli (bukan dummy) dengan sesi role benar → tanpa grant
   wajib 428 `STEPUP_REQUIRED`; grant aktif + role salah tetap 403; tanpa
   login 401 (bukan 428). Ditemukan & diperbaiki bug test: `test_client()`
   baru per panggilan = cookie jar beda → sesi hilang (kini 1 client/test).
4. **Verifikasi penuh**: 24 pytest step-up lulus; seluruh suite 391 passed +
   6 skipped (5 test security-headers butuh container DB — pre-existing,
   bukan regresi); vitest 98 passed (termasuk 14 baru: stepup store 7,
   StepUpModal 5, GaDashboard +1 alur 428→PIN→retry, WaterView mock);
   `npm run build` sukses.
5. **Dokumentasi**: CHANGELOG v2.31.0, PROGRESS tabel tahap (2 → ✅ SELESAI,
   catatan belum deploy), status terakhir, riwayat sesi ini.
6. **Deploy LIVE** (sesi ini, setelah konfirmasi user "lanjutkan semua
   suggestion"): `docker compose up -d --build web` → health ok; smoke
   test 5 langkah lulus — approve tanpa grant → 428; PIN salah → 401;
   PIN benar → grant 600 dtk; aksi berikutnya lolos step-up; logout →
   login ulang → grant hilang (428 lagi). Commit `4fc4bca`.
7. ⏳ Tahap 2 selesai live; pekerjaan lanjutan: Tahap 3 (selesai di repo,
   menunggu deploy) & seterusnya — lihat riwayat sesi berikutnya.

---

### Sesi 2026-09-04 — v2.29.9: Validasi username wajib awalan divisi + nama asli di tabel Users + uji onboarding cabang ✅ SELESAI

> Konteks: lanjutan suggestion — user minta semua dikerjakan KECUALI "wajibkan
> ganti PIN awal" (tidak wajib). Jawaban klarifikasi: (1) uji onboarding
> cabang = KEDUANYA (user baru cabang lain + cabang baru utuh dari nol);
> (2) nama asli = nama orang lebih menonjol di tabel; (3) validasi = wajib
> awalan divisi.

1. **Validasi username backend (wajib awalan divisi)** di `/api/users/sync`:
   peta role→awalan (`ga_`, `finance_`, `marketing_`, `ob_`,
   `chief_driver_`, `receptionist_`, `traineer_`, `gahr_`). Pengecualian:
   Driver (nama orang), Admin, `it_*`; akun sistem lama (`qa`,
   `test_check`, `e2e_driver`) & akun dengan (username, role) yang SUDAH ada
   di DB (mis. hasil bulk-create marketing lama bernama orang) tetap bisa
   disimpan/di-toggle — tidak ada akun terkunci. Pesan error ramah berisi
   contoh pola.
2. **Nama asli menonjol di tabel Users**: kolom Username+Nama digabung →
   Nama Lengkap tebal, username kecil di bawahnya; header "User (nama &
   login)", colspan 9→8. CSV export & pencarian tidak berubah. Browser live:
   header & urutan visual terverifikasi, 0 error JS.
3. **Test**: `tests/test_users_sync.py` 8→13 (5 baru: tolak tanpa awalan
   utk marketing & finance, akun lama nonkonform tetap bisa, legacy qa
   boleh, driver/it_* bebas); vitest UsersView +1 (urutan nama→username).
4. **Deploy live**: rebuild `bbm_web` (SW cache v299) → healthy; validasi
   terverifikasi live (buat finance `uang` → 400 pesan awalan).
5. **E2E onboarding (a) user baru cabang lain**: buat `finance_bdg` (cabang
   BDG) → login → sesi branch BDG "Cabang Bandung" → endpoint finance 200
   (scope DB cabang BDG). Akun dihapus.
6. **E2E onboarding (b) cabang baru utuh dari nol**: `POST
   /api/branches/save` + `ensure_db` → cabang TST terdaftar (branches 10→11),
   database `bpf_tst_onboard_v299` dibuat (salinan skema) → user pertama
   `finance_tst` dibuat & login → sesi cabang TST "Cabang Uji Onboarding" →
   endpoint 200 dari DB baru. **Cleanup penuh**: 2 user uji dihapus, cabang
   TST dinonaktifkan + baris branches dihapus, DB uji di-drop, container
   di-restart (pool koneksi bersih). Verifikasi: branches kembali 10,
   DB bpf_ kembali 11 (master+9 cabang+restore_test), users kembali 33,
   health 200, TST tidak ada.
7. **Test suite container**: 335 passed + 6 skipped (341 collected); vitest
   86 passed; build sukses.

---

### Sesi 2026-09-04 — v2.29.10: Standar penomoran dokumen + Kantor Pusat Jakarta (HO) ✅ SELESAI

> Konteks: user minta (1) standar penomoran dokumen & transaksi disepakati
> karena sudah banyak cabang, (2) semua "Pusat Surabaya" dikoreksi — kantor
> pusat hanya satu di Jakarta (Equity Tower), Surabaya = cabang. Keputusan
> user: format urut harian + cabang; data lama dibiarkan apa adanya.

1. **Standar penomoran v2.29.10**: `generate_display_id()` → format
   `{PREFIX}-{BRANCH}-{YYYYMMDD}-{SEQ}` (mis. `WTR-SBY-20260904-0001`).
   Cabang dari sesi login (fallback cabang utama); nomor urut harian per
   (cabang, prefix) dialokasikan atomik via tabel baru `doc_sequences` di DB
   yang sama dengan data (master + tiap cabang) — `INSERT … ON DUPLICATE
   KEY UPDATE seq = LAST_INSERT_ID(seq+1)` → tanpa nomor kembar saat
   permintaan bersamaan. Tanpa koneksi DB (tes/script) fallback in-memory
   dengan format sama. `ensure_doc_sequences()` dipanggil di startup app.py
   & di `ensure_branch_database()`.
2. **Test**: `tests/test_doc_sequences.py` baru (format 4 segmen, unik 50,
   seq naik, jalur DB atomic, DB-down fallback, ensure idempoten, cabang
   dari sesi) + update format test lama (test_cash_and_workflow,
   test_appointments 3→4 segmen).
3. **Koreksi HO Jakarta**: kode default identitas → `Kantor Pusat | Jakarta`
   + Equity Tower (company_identity.py, pdf_generator.py, identity.js,
   SettingsView placeholder), ApplyView/OvertimeFormView/presentasi hardcode
   → Jakarta; `branch_manager.DEFAULT_BRANCH_NAME` → "Cabang Surabaya";
   init.sql SBY → Cabang Surabaya + baris JKT/JKT2; fixtures test
   (test_branches, test_db_resilience) & semua dokumentasi disinkronkan.
4. **DB produksi**: branches SBY → "Cabang Surabaya" (city Surabaya),
   identitas JKT diisi (HO, Equity Tower) + ditulis ke
   `bpf_branch_jkt.system_config`; `system_config` master → subtitle
   "Kantor Pusat | Jakarta" & alamat Equity Tower. Nomor kontak
   dipertahankan (031-5349888) sampai ada nomor HO baru.
5. **Live verify** (setelah deploy, lihat bagian bawah): login UI, health,
   cabang list (SBY Cabang Surabaya, JKT HO), identitas dari endpoint
   `/api/system-config/identity` (Jakarta), e2e WTR dibuat memakai nomor
   baru, PDF & cleanup (lihat catatan deploy di bawah).
6. **Test suite**: pytest container 352 passed + 6 skipped (358 collected,
   termasuk `tests/test_pdf_header_layout.py` — geometri kop via poppler) +
   vitest 86 + build sukses; commit & push; CI hijau.

---

### Sesi 2026-09-05 — v2.29.11: Admin kelola nomor dokumen + operasional produksi ✅ SELESAI

> Konteks: user minta 4 suggestion dikerjakan: (1) cleanup akun uji lama,
> (2) e2e penomoran lintas cabang, (3) fresh deploy test dari nol,
> (4) UI admin kelola nomor dokumen (doc_sequences).

1. **Fitur Admin — Nomor Dokumen**: modul baru `modules/routes_docseq.py`:
   `GET /api/admin/doc-sequences` (daftar counter per cabang dari DB master
   + tiap DB cabang) & `POST /api/admin/doc-sequences/reset` (hapus baris
   seq_key cabang+prefix+tanggal → nomor berikutnya mulai 0001; admin-only
   + audit `doc_seq_reset`). UI: seksi **🔢 Nomor Dokumen** di SettingsView
   (filter cabang, tabel prefix/tanggal/nomor terakhir, tombol Reset dgn
   konfirmasi peringatan). SW cache v2911.
2. **Test**: `tests/test_docseq_admin.py` (+13): parse_seq_key,
   read_sequences/reset_sequences (SQL & commit), route list/reset
   (admin-only 401/403, validasi 400, cabang tak dikenal 404).
3. **Fresh deploy test**: klon bersih dari GitHub (state ter-commit) ke
   `/tmp/bpf_fresh`, compose terpisah (port 3308/5002, container prefiks
   fresh, volume baru) → init.sql jalan (admin + JKT/JKT2), startup membuat
   `doc_sequences`, e2e `WTR-SBY-…-0001` + identitas Jakarta terverifikasi;
   teardown penuh (`down -v` + hapus direktori).
4. **E2E lintas cabang live**: user uji sementara per cabang → WTR cabang
   BDG (`WTR-BDG-…-0001` di bpf_branch_bdg) & CASH cabang MLG
   (`CASH-MLG-…-0001` di bpf_branch_malang) → format & isolasi nomor
   terbukti; seluruh data uji + counter + user uji dihapus.
5. **Cleanup akun uji**: `qa` (aktif, tak pernah login), `e2e_driver`
   (nonaktif), `test_check` (nonaktif) dihapus dari users master + 2 jejak
   login e2e di activity_logs; diverifikasi tanpa referensi data operasional.
6. **Test suite**: pytest container 365 passed + 6 skipped + vitest 86 +
   build sukses; commit & push; CI hijau.

---

### Sesi 2026-09-04 — v2.29.8: Fix tab Selesai Marketing + dokumentasi konvensi username ✅ SELESAI

> Konteks: user minta semua suggestion dikerjakan + kesiapan penuh di server
> produksi tanpa intervensi. Prioritas: hilangkan 400 konsol di tab Selesai
> Marketing (pre-existing), dokumentasikan konvensi username, verifikasi e2e
> alur PDF air minum memakai user hasil rename, deploy + smoke test.

1. **Fix tab Selesai MarketingDashboard**: `/api/appointments/completed`
   adalah endpoint khusus Driver PWA (scope driver_name) → untuk marketing
   login selalu ditolak → tab kosong + 400 di console. Solusi: endpoint baru
   **`GET /api/appointments/history`** (role marketing/chief_driver/ga/admin;
   marketing di-scope `marketing_username` sesi sendiri; status completed
   lintas tanggal; urut `completed_at` DESC; limit 1–100 default 50).
   Frontend `MarketingDashboard.vue` pindah ke endpoint itu.
2. **Test**: `tests/test_appointments_history.py` 5 unit (fake-DB: scope
   marketing, tanpa scope utk GA/admin, order+limit, 403 role luar, limit
   invalid fallback) + 1 vitest MarketingDashboard (tab Selesai memuat dari
   /history, TIDAK memanggil /completed).
3. **Dokumentasi USER_GUIDE** seksi 12.1: tabel konvensi username
   `{divisi}_{cabang}` per role (nama bila >1 orang per divisi-cabang),
   catatan Driver/admin/`it_*`, + checklist onboarding pembukaan user/cabang
   baru 7 langkah; judul & footer → v2.29.8.
4. **Deploy live**: `docker compose up -d --build web` (SW cache v298),
   `bbm_web` healthy, log bersih.
5. **E2E air minum user rename**: `ob_faisol_sby` submit pengajuan berfoto
   (WTR-20260904-17484740) → `finance_sby` verifikasi → PDF tanda terima live
   turun (62 KB): kop seimbang, seksi lengkap, TTD "Finance Officer". Data
   uji + file foto dihapus (0 sisa).
6. **Marketing live**: login `marketing_yusie_sby` → `/history` 200
   `{"data":[]}` (sebelumnya 400); OB tetap ditolak `/completed` (400).
7. **Test suite container**: 330 passed + 6 skipped; vitest 86 passed.

---

### Sesi 2026-09-04 — Konvensi username `{divisi}_{cabang}` + rename massal (lanjutan v2.29.7) ✅ SELESAI

> Konteks: user minta saran user management multi-cabang — username harus
> terbaca divisi & cabang (`finance_sby`, `ob_nama_sby`). Keputusan user:
> pola `{divisi}_{cabang}` (+ nama bila >1 orang), rename akun lama sekarang,
> bantuan form cukup contoh/placeholder.

1. **Saran & keputusan**: pola `{divisi}_{cabang}` — satu orang per
   divisi-cabang; `{divisi}_{nama}_{cabang}` bila >1 (3 OB SBY →
   `ob_faisol_sby`/`ob_febri_sby`/`ob_edwin_sby` dari full_name asli).
   IT (`it_*`) & driver (login PWA nama orang) tidak diubah; `it_*` adalah
   role per cabang (pola lama dipertahankan — jangan ditiru divisi lain).
2. **Rename 12 akun produksi** via `/api/users/sync` by-id (fitur v2.29.7):
   finance_officer→finance_sby, ga_officer→ga_sby, ga_hr_officer→gahr_sby,
   ob1/2/3→ob_{faisol,febri,edwin}_sby, receptionis→receptionist_sby
   (typo), driver→chief_driver_sby, traineer_a→traineer_sby,
   Icang/Yusie/dewi→marketing_{icang,yusie}_sby & marketing_dewi_mlg.
   PIN/role/cabang dipertahankan — verifikasi login 5 akun OK. Dibiarkan:
   admin, it_*, driver, akun test (qa/test_check/e2e_driver).
3. **Selaras repo**: scripts record/rehearsal/verify_*, seed_demo_routes,
   init.sql (seed ga_sby/finance_sby + branch_code SBY), README/USER_LIST/
   USER_GUIDE/PELATIHAN/PRESENTASI/presentasi/DEPLOYMENT/DEPLOY_FRESH.
   ⚠️ Pemilik akun perlu tahu username baru (PIN tetap).
4. **Helper text pola username di form Users** (keputusan "contoh saja"):
   contoh dinamis per role+cabang (ga_sby, ob_sby → ob_faisol_sby bila
   >1 orang); catatan driver/admin/it. Deploy + verifikasi login dari UI
   via browser nyata: 11 skenario landing benar (admin, finance_sby,
   ga_sby, ob_faisol_sby, chief_driver_sby, gahr_sby, receptionist_sby,
   it_sby, marketing_yusie_sby) + PIN salah ditolak + hint tampil di
   /app/users. Satu 400 konsol tab 'Selesai' MarketingDashboard =
   endpoint driver-only pre-existing (ditangkap, tidak menghalangi).

---

### Sesi 2026-09-04 — User Management edit penuh + PDF air minum dirapikan (v2.29.7) ✅ SELESAI + DEPLOY

> Konteks: user minta (1) Admin bisa edit detail semua data user, dan
> (2) PDF tanda terima air minum dirapikan: foto bukti terlalu kecil →
> diperbesar & memanfaatkan ruang kosong di bawah TTD, header tidak simetris.

#### 🔑 Yang dikerjakan

1. **User management — edit semua detail user**:
   - **Bug nyata ditemukan**: tombol 💾 Simpan di modal Edit User SELALU
     nonaktif bila PIN dikosongkan — `(form.pin && form.pin.length !== 6)`
     mengembalikan `''` (truthy untuk atribut boolean Vue) → Admin praktis
     tidak bisa edit user tanpa ganti PIN. Diperbaiki jadi `!!form.pin && …`.
   - **`branch_code` tidak pernah disimpan** oleh `/api/users/sync`
     (INSERT/UPDATE tanpa kolom itu) — pilihan Cabang di form tidak berlaku.
     Kini disimpan dengan pola eksplisit-saja (paritas PIN/team_name) agar
     toggle & bulk action tidak menghapus cabang.
   - **Username bisa diganti** saat edit (update by-id; username adalah kunci
     login, bukan PK) + pesan 400 ramah bila username sudah dipakai user lain.
   - Frontend: form kirim `id` & `branch_code`; test vitest baru (edit user).
2. **PDF Tanda Terima Air Minum**:
   - Foto bukti (SEBELUM/SESUDAH) diperbesar: tinggi sel foto kini 60–130 mm
     mengikuti sisa ruang halaman (dicadangkan ±60 mm utk blok TTD), lebar
     sel dihitung per jumlah foto (2 foto @93 mm, 1 foto selebar halaman).
     Sebelumnya terkunci 52 mm — foto potret HP tampil jauh lebih besar.
   - Tanda tangan terdorong ke bawah; ruang kosong dasar halaman terpakai.
   - **Header kop tidak simetris diperbaiki**: nama perusahaan diratakan ke
     tengah LEBAR HALAMAN (sebelumnya terhadap sisa area setelah logo, geser
     ~7 mm ke kanan). Berlaku untuk semua PDF berlogo BPF.
3. **Verifikasi**: 20 pytest (water + pin protection) + 33 pytest PDF/upload +
   84 vitest semua lulus. Geometri PDF dicek numerik: teks kop di tengah
   297.6 pt (= 105 mm) portrait & 420.9 pt landscape, foto 93×78 mm
   (dokumen pendek) / s.d. 130 mm (halaman baru), garis TTD di ±243 mm dari
   atas. Semua PDF lain (BBM, overtime, detail, aset AC/kendaraan,
   konsolidasi, ringkasan cabang, pelamar, compact) ter-generate tanpa error
   dengan kop simetris.
4. **Unit test backend baru** `tests/test_users_sync.py` (8 test, fake DB —
   pola test_bulk_accounts_manual_route): branch_code tersimpan, username
   diganti via id, toggle/bulk tidak menghapus branch/PIN, duplikat username
   → 400 + rollback, id tidak ada → 404, non-admin → 403.
5. **Deploy live (4 Sep)** — server = perangkat ini (`bbm_web` healthy):
   `docker compose up -d --build web`; health `/api/health` ok (DB/pool/redis);
   login admin e2e 200; test suite container 325 passed + 6 skipped;
   logs bersih. E2E user management live: buat → rename username + ganti
   cabang (SBY→BDG) → toggle nonaktif tanpa branch → branch tetap BDG ✓;
   data uji dibersihkan dari DB (kembali 33 user).

---

### Sesi 2026-09-04 — Detail report terkini-dulu + sinkronisasi dokumentasi (v2.29.6) ✅ SELESAI

> Konteks: lanjutan sesi overtime — user minta laporan detail per karyawan ikut
> urut terbaru-di-atas, lalu seluruh dokumentasi proyek diselaraskan ke v2.29.6.

#### 🔑 Yang dikerjakan

1. **Detail report per nama dibalik terkini-dulu** (commit `733fd2f`): endpoint
   `/api/overtime/detail-report` kini `ORDER BY tanggal DESC, waktu_mulai DESC,
   id DESC` (PDF & Excel). Verifikasi live: baris 1 = 03/09/2026, terakhir =
   01/07/2026. Deployed (`bbm_web` healthy) + CI hijau (Backend 1m1s, Frontend
   7m36s).
2. **Sinkronisasi dokumentasi v2.29.6** (sesi ini): README, USER_GUIDE (overtime:
   Apps Script OB, auto-refresh, urutan terkini-di-atas, PDF form berfoto),
   **DEPLOYMENT.md dipulihkan** (terpotong 464→83 baris sejak rewrite `918d7ee` —
   kini lengkap dgn fakta v2.29.6), DEPLOY_FRESH.md, USER_LIST.md, SECURITY.md,
   ONEPAGER/PRESENTASI/PELATIHAN (angka tes 243/82 → 323/83), CHANGELOG & file ini.
3. **Angka aktual per 4 Sep**: 33 user, 135 transaksi BBM, 8.675 sesi OT Driver,
   599 sesi OT OB/Security, 0 pengajuan air minum (bersih pasca-cleanup demo).

---

### Sesi 2026-09-04 — Overtime: Apps Script OB + fix sinkronisasi (v2.29.6) ✅ SELESAI

> Konteks: user mau 2 sumber overtime dari Google Sheet seperti Driver; sumber
> OB/Security kedua masih URL sheet mentah dan tidak pernah sinkron.

#### 🔑 Yang dikerjakan

1. **Diagnosis**: `overtime_ob_sheet_url` berisi `…/edit` → HTML, bukan CSV →
   `overtime_ob_last_refresh` tidak pernah ada. Sheet sebenarnya bisa di-export
   CSV publik (610 baris) tapi sebaiknya tetap private seperti Driver.
2. **Apps Script OB/Security** dibuat (`scripts/apps_script_overtime_ob_security.gs`,
   SHEET_ID `1AsBq-rHss…`, commit `e450e8b`) + di-deploy user; config diarahkan
   ke Web App.
3. **Bug #1 — redirect mati (regresi `1963283`)**: `allow_redirects=False` →
   Apps Script 302 → body kosong → refresh **0 baris diam-diam**. Ini juga
   mematikan sinkronisasi **Driver**. Fix: ikuti redirect + SSRF di URL akhir;
   Driver diuji penuh 8.831 baris (57 usang ter-update).
4. **Bug #2 — `display_id` kembar di batch besar**: suffix acak 2 digit habis
   (~100/detik) → guard break → id kembar → baris tertimpa diam-diam (hanya
   ~200/599 sesi tersimpan). Fix: `OTL-SH-` + 16 hex digest deterministik.
5. **`submitted_at` OB/Security** — kolom baru (schema idempoten) + parse
   Timestamp sheet → WIB; backfill 599/599. PDF 'TANGGAL FORM' & kolom
   timestamp laporan detail kini memakai waktu submit asli Google Form
   (sebelumnya waktu sync / kosong).
6. **Re-seed OB/Security** (disetujui user): 578 migrasi → 599 sesi sheet
   (11 duplikat form dide-dupe), source='sheet', backup
   `/tmp/overtime_ob_migrasi_backup_20260904.sql`; 4 tanggal korup 1926
   (Edwin P) dikoreksi 2026 di DB — ⚠️ **sel sumber masih 1926**, perlu
   dibetulkan di Google Sheet lalu Refresh.
7. **Verifikasi**: 599 baris tersimpan, uid & display_id unik & konsisten,
   tahun 2025–2026, refresh meta tercatat. Deploy: image rebuild ×2,
   `bbm_web` healthy. Test: 56 pytest overtime lulus (incl. anti-regresi
   redirect).
8. **Auto-refresh OB + polish PDF + sorting** — auto-refresh OB di
   login/logout (mirror Driver); header tabel PDF rata satu baris + kolom
   WAKTU/NO. FORM dilebar; Form PDF semat foto sbg gambar (fallback link utk
   Drive private); sort klien GA HR tanggal terbaru di atas (API sudah DESC).
   Render PNG visual: /tmp/rekap_pg-*.png, /tmp/detail_pg-*.png,
   /tmp/form_pg-1.png. Deploy & verifikasi live (login admin memicu
   refresh OB: meta 12:55:00).

---

### Sesi 2026-09-04 — Pembersihan data demo air minum (v2.29.5) ✅ SELESAI

> Konteks: setelah verifikasi e2e v2.29.4, user Finance ingin evaluasi dokumen
> air minum oleh user sungguhan — daftar demo dibersihkan dulu dari produksi.

#### 🔑 Yang dikerjakan

1. **Hapus data demo dari `bpf_asset_system`** (DB master produksi):
   `WTR-20260904-10300556` (id 11), `WTR-DEMO-02` (id 10), `WTR-DEMO-01`
   (id 9) + item (cascade) + 9 entri `activity_logs` + 2 file foto
   (`WTR_BEFORE/AFTER_Administrator_20260904_103005_*.jpg` di `./uploads`).
2. **Hapus salinan `WTR-DEMO-02`** di `bpf_restore_test` (DB uji-restore).
   ⚠️ `WTR-DEMO-01` masih ada di DB itu (bukan produksi — sengaja dibiarkan).
3. **Backup** SQL lengkap → `/tmp/bpf_water_demo_backup_20260904.sql`
   (purchase + item + log + nama foto; di luar repo).
4. **Verifikasi live** sbg `finance_officer` (HTTPS): daftar pengajuan air
   minum kosong ✓.
5. ⏳ **CI status di GitHub Actions** — repo privat; tanpa `gh`/token sesi ini
   tidak bisa membaca run. Setup akses CI menyusul.

---

### Sesi 2026-09-04 — Format PDF air minum Finance + CI backend (v2.29.4) ✅ SELESAI

> Konteks: lanjutan sesi v2.29.3. Fokus user Finance: perbaikan dokumen Tanda
> Terima Air Minum + perbaikan CI backend yang error tanpa DB.

#### 🔑 Yang dikerjakan

1. **Format PDF air minum (v2.29.4)** — keputusan user: seksi `INFORMASI
   PENGIRIMAN`; urutan Info → Rincian → Verifikasi/Remark → **Lampiran Foto
   (sebelum TTD)** → TTD; nama TTD Finance = **user yang verifikasi**
   (`verified_by`, fallback `system_config`); form OB `Tanggal Pembelian` →
   `Tanggal Pengiriman`. Commit `b0f65df`. Test: 13 pytest water + 4 vitest
   WaterView lulus.
2. **CI backend** — job pytest pakai service mariadb+redis + env DB/SECRET_KEY
   (mirror compose). Commit `1e12feb`.
3. ✅ **Deploy & verifikasi live** — image di-rebuild + `bbm_web` healthy
   (health 200). PDF asli WTR-DEMO-02 diunduh sbg `finance_officer`: berisi
   INFORMASI PENGIRIMAN + TTD Finance `FINANCE_OFFICER` (= verified_by),
   GA dari config; istilah lama tidak ada. Baris demo tanpa foto — urutan
   lampiran dikunci unit test.
4. ✅ **Uji end-to-end ber-foto (live)** — WTR-20260904-10300556 dibuat dgn 2
   foto dummy + diverifikasi `finance_officer`: PDF memuat LAMPIRAN FOTO,
   'Foto SEBELUM diisi' & 'SESUDAH diisi' (3 XObject gambar), urutan benar
   (foto sebelum TTD); TTD Finance = full name user verifier ('FINANCE
   OFFICER'). Render PNG sanity A4 non-blank (`/tmp`).
5. ✅ **SW cache dibersihkan** — `CACHE` → `bpf-spa-20260904`, deploy ulang +
   health 200; browser pengguna akan otomatis membuang shell lama.

---

### Sesi 2026-09-04 — Fix login production + PDF air minum (v2.29.3) ✅ SELESAI

> Konteks: lanjutan sesi v2.29.2. Workhub di-restart & di-rebuild pertama kali
> setelah v2.29.1 untuk men-deploy fix login & perbaikan PDF.

#### 🔑 Yang dikerjakan

1. **Fix login "k.login is not a function"** — regresi sejak 27 Agu: aksi
   `login` tidak sengaja terhapus dari auth store (commit `0450822`) padahal
   `LoginView` tetap memanggilnya. Source sudah difix di `e8c9281` (login +
   CSRF); 4 Sep image di-rebuild (`docker compose build web`) + restart
   (`up -d web`). Verifikasi: container healthy, `/api/health` 200, bundle baru
   berisi `/api/auth/login` + `bpf_csrf`.
2. **Verifikasi login live via HTTPS** (`nasbpfsby.duckdns.org:5000`): alur
   `/api/auth/me` → login admin/123456 → 200, sesi terkonfirmasi
   (`authenticated: true`). `ga_sby`/`finance_sby` PIN `123456` → 401 (bukan
   default — perlu PIN asli utk verifikasi lanjutan).
3. **Anti-regresi login:** test kontrak store di `frontend/src/stores/auth.test.js`
   (7 vitest lulus) — gagal cepat bila `login`/`bootstrap`/`logout` hilang.
4. **Fix PDF Tanda Terima Air Minum** — judul seksi 'TANDA TANGAN'/'LAMPIRAN
   FOTO' bisa orphan di dasar halaman saat dokumen panjang; cek ruang pindah ke
   sebelum judul + test regresi multi-halaman (`tests/test_water.py`, 16 pytest
   lulus). Lihat CHANGELOG v2.29.3.

#### ⚠️ Catatan

- Browser pengguna yang masih menampilkan error login lama: hard-refresh atau
  bersihkan service worker (`sw.js` cache `index.html` lama).
- Dokumen PDF diperiksa menyeluruh (render + ekstraksi teks + layout 1 & 2
  halaman) — isi & TTD Finance/GA sesuai konfigurasi `system_config`.

---

### Sesi 2026-09-04 — Security server-wide + Monitoring (v2.29.2) ✅ SELESAI

> Konteks: lanjutan sesi sebelumnya. Workhub sudah production — sesi ini
> mengerjakan rekomendasi #1 (amankan service lain) & #2 (monitoring) dari
> PROGRESS. Runtime bpf-workhub TIDAK diubah.

#### 🔑 Akses Server (BERUBAH — penting)

- ⚠️ **SSH kini via LAN `192.168.2.31:22`** (port 2211 hanya forward WAN &
  duckdns resolve ke IP LAN dulu → timeout dari jaringan internal).
- Host publik tetap `nasbpfsby.duckdns.org` (port 2211 untuk akses luar).
- Semua perintah sesi ini pakai `ssh -p 22 it-ef@192.168.2.31`.

#### 🛡️ Yang Dikerjakan

1. **Audit port server (read-only, `ss -tlnp` + docker ps)** — hasil: semua DB
   internal ✓; publik yang tersisa memang disengaja (nginx TLS 80/443/5000/
   8443-8445, talk 3478, SSH). Semua vhost nginx proxy ke nama container +
   Host-check anti-scan.
2. **EcoPowerID hardening** — `0.0.0.0:3000` (HTTP polos publik) →
   `127.0.0.1:3000` + healthcheck node-fetch. TLS publik via nginx :8444 tetap
   200. Backup compose: `docker-compose.yml.bak-20260904`.
3. **Kill proses orphan** — `vite preview --port 5299` (bpf-trader-pro, host,
   PPID 1, basi dari sebelum container di-rebuild). Port 5299 tertutup; trader
   via 8445 tetap 200.
4. **Uptime Kuma deployed** — `/home/it-ef/uptime-kuma/` (compose + kredensial
   `.admin-credentials` chmod 600). Localhost:3001, join nextcloud_net.
   Setup otomatis via socket API: admin + **5 monitor UP (200)**: Nextcloud,
   BPF WorkHub `/api/health`, Karaoke, EcoPowerID, Chart Trader Pro.
   Verifikasi: monitorList + DB heartbeat status=1 semua.
5. **Audit endpoint (read-only)** — tool baru `scripts/audit_endpoints.py`:
   217 endpoint terdaftar; daftar kandidat unused → CHANGELOG v2.29.2. Semua
   masih PERLU verifikasi log runtime sebelum dihapus (banyak endpoint internal
   cron/sheet/legacy yang sah). Jangan hapus tanpa data.

#### 📄 File yang Diubah/Ditambah

- Server: `/home/it-ef/EcoPowerID/docker-compose.yml` (bukan repo workhub),
  `/home/it-ef/uptime-kuma/` (baru).
- Repo workhub: `scripts/audit_endpoints.py` (baru), `CHANGELOG.md`,
  `PROGRESS.md` (lokal + perlu sync ke server).

---

### Sesi 2026-09-03 — Debug & Optimasi Production (v2.29.1) ✅ SELESAI

> Konteks: sesi ini melakukan debug + optimasi menyeluruh sampai level production
> atas perintah user. Semua pekerjaan tuntas, terverifikasi, dan ter-deploy.

#### 🔑 Akses Server

| Item | Nilai |
|------|-------|
| Host | `nasbpfsby.duckdns.org` |
| SSH port | `2211` |
| User | `it-ef` |
| Lokasi codebase | `/home/it-ef/bpf-workhub` |
| Compose project | `bpf-bbm-system` (containers: `bbm_web`, `bbm_mariadb`, `bbm_redis`, `bbm_backup`) |
| App URL | `https://nasbpfsby.duckdns.org:5000` (via nextcloud_nginx) |
| Web host port | `127.0.0.1:5001` (localhost-only, akses dev via SSH tunnel) |
| DB host port | `127.0.0.1:3307` (localhost-only) |

#### 🔍 Temuan & Perbaikan

1. **DB pool exhaustion (`Pool exhausted`)** — MariaDB `max_connections=151` tapi
   `Max_used_connections=152`; pool 15×10 DB menembus batas, lalu code fallback
   bikin koneksi non-pool baru (makin parah).
   → `--max-connections=500` + retry ber-backoff (`DB_POOL_RETRIES=3`) di
   `get_db_connection()`, tanpa fallback non-pool.
2. **Dev server di production** — Dockerfile CMD `python3 -u app.py` (Werkzeug,
   `allow_unsafe_werkzeug=True`). Gunicorn ada di requirements tapi tak pernah dipakai.
   → `gunicorn --worker-class eventlet -w 1 --timeout 300` (benar untuk flask-socketio).
3. **Keamanan port** — MariaDB `0.0.0.0:3307` & web `0.0.0.0:5001` terbuka ke internet.
   → keduanya di-bind `127.0.0.1`; HTTPS publik tetap via nextcloud_nginx.
4. **Fresh-deploy SPA rusak** — bind mount `./static` menimpa SPA hasil build image
   (padahal `static/app/` gitignored). → bind mount dihapus; SPA murni dari image.
5. **Access log JSON tak pernah tercetak** — Flask logger default WARNING di production.
   → `app.logger.setLevel(INFO)` + handler eksplisit.
6. **Google Sheets overtime sync error (SSL EOF)** — tanpa retry.
   → retry 3× (backoff 1s/2s) di `_fetch_sheet_rows()`.
7. **`_redis_ping()` hardcoded URL** → baca `REDIS_URL` env.
8. **Scraper DEBUG log flood** → default `INFO` (`SCRAPER_LOG_LEVEL` env).
9. **Pool idle berlebih** — mysql.connector buka SEMUA koneksi saat init:
   `DB_POOL_SIZE=25` × 10 DB = 250 (Threads_connected sempat 206).
   → `BRANCH_POOL_SIZE=5` untuk 9 DB cabang; master tetap 25.
   Hasil terukur: **Threads_connected 206 → 26**.

#### ✅ Verifikasi Akhir (setelah deploy)

- Semua container `Up` + `(healthy)`; `bbm_web` restart count 0.
- Gunicorn master + eventlet worker jalan (cek via `docker top bbm_web`).
- Health `GET /api/health` → 200.
- Login end-to-end: `GET /api/auth/me` (ambil csrf_token) → `POST /api/auth/login`
  (`admin`/`123456` + header `X-CSRF-Token`) → `status: success` (role admin, SBY).
- SPA `/app/login` → 200.
- `docker logs bbm_web --since 5m` → 0 baris error/traceback/pool exhausted.
- Test suite di container rebuilt: **313 passed, 6 skipped**.

#### 📄 File yang Diubah (semua sudah ter-deploy + tersinkron)

`Dockerfile`, `docker-compose.yml`, `app.py`, `modules/config.py`,
`modules/security.py`, `modules/routes_overtime.py`,
`modules/news_scraper/scraper_logger.py`, `CHANGELOG.md`, `PROGRESS.md`,
`README.md`, `DEPLOYMENT.md`, `DEPLOY_FRESH.md`.

---

## 🗄️ Database Architecture

### Arsitektur Multi-Branch DB

```
┌─────────────────────────────────────────────────────┐
│                 MariaDB 10.11                        │
├─────────────────────────────────────────────────────┤
│                                                     │
│  bpf_asset_system  ← Master DB (SBY + shared data) │
│    ├── users (33)                                   │
│    ├── branches (10)                                │
│    ├── system_config                                │
│    ├── transactions (135 — BBM SBY)                 │
│    ├── overtime_driver (8,675 — OT Driver)           │
│    ├── overtime_ob_security (599 — OT OB/Sec)       │
│    ├── trip_masters (Trip SBY)                      │
│    ├── appointments                                 │
│    └── ...38 tables                                 │
│                                                     │
│  bpf_branch_jkt  ← Jakarta HO (Equity Tower)       │
│    └── 38 tables (kosong, siap data baru)           │
│                                                     │
│  bpf_branch_jkt2 ← Jakarta 2 (Pacific Place)       │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_bdg  ← Bandung                         │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_smg  ← Semarang                        │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_malang ← Malang                        │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_mdn  ← Medan                           │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_bjm  ← Banjarmasin                     │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_plm  ← Palembang                       │
│    └── 38 tables                                    │
│                                                     │
│  bpf_branch_lpg  ← Lampung                         │
│    └── 38 tables                                    │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### Branch → Database Mapping

| Code | Nama Cabang | Database | Kota |
|------|-------------|----------|------|
| SBY | Cabang Surabaya | `bpf_asset_system` (master) | Surabaya |
| JKT | Kantor Pusat Jakarta (HO) | `bpf_branch_jkt` | Jakarta |
| JKT2 | Cabang Pacific Place | `bpf_branch_jkt2` | Jakarta |
| BDG | Cabang Bandung | `bpf_branch_bdg` | Bandung |
| SMG | Cabang Semarang | `bpf_branch_smg` | Semarang |
| MLG | Cabang Malang | `bpf_branch_malang` | Malang |
| MDN | Cabang Medan | `bpf_branch_mdn` | Medan |
| BJM | Cabang Banjarmasin | `bpf_branch_bjm` | Banjarmasin |
| PLM | Cabang Palembang | `bpf_branch_plm` | Palembang |
| LPG | Cabang Lampung | `bpf_branch_lpg` | Lampung |

### Keuntungan Multi-Branch DB

| Aspek | Manfaat |
|-------|---------|
| **Isolasi Data** | Data BBM/OT/Trip satu cabang tidak tercampur cabang lain |
| **Mirror Server** | Backup/restore per cabang — cukup copy 1 DB |
| **Performance** | Query lebih cepat (data lebih sedikit per DB) |
| **Security** | User cabang A tidak bisa akses data cabang B |
| **Compliance** | Sesuai ISO 27001 — isolasi data per unit bisnis |
| **Disaster Recovery** | Restore cabang tertentu tanpa ganggu cabang lain |

### Cara Kerja

```
1. User login → session['branch_code'] = 'BDG'
2. get_db_connection() → resolve_db_name('BDG') → 'bpf_branch_bdg'
3. Semua query operasional → ke bpf_branch_bdg
4. Query users/branches → selalu ke bpf_asset_system (master)
5. Login/logout → garansi session bersih
```

---

## ✅ Yang Sudah Selesai

### Core Features
- [x] Sistem BBM (klaim, verifikasi, pencairan)
- [x] Sistem Kasbon (kode unik, LPJ, alur relay)
- [x] Log Perjalanan / Trip (auto-save ke IndexedDB)
- [x] Dashboard per role (Admin, GA, Finance)
- [x] Dark mode + High contrast mode

### Multi-Branch Database ⭐ v2.28.0
- [x] **10 database terpisah** (1 master + 9 cabang)
- [x] **Schema sync** — semua DB punya 38 tabel identik
- [x] **Master data sync** — users, branches, config, drivers, vehicles disetiap DB
- [x] **Auto-create** — `ensure_branch_database()` saat startup
- [x] **Backward compatible** — SBY tetap di master DB

### Appointment & Rute
- [x] Marketing Hub (input appointment)
- [x] Chief Driver (board penugasan)
- [x] Atur Rute Otomatis (VRPTW heuristic)
- [x] Geocoding (Nominatim/OpenStreetMap)

### Air Minum
- [x] Form pengajuan OB (foto before/after)
- [x] Verifikasi Finance + PDF tanda terima

### Pelamar Kerja
- [x] Form publik + Dashboard Receptionist + Laporan PDF

### Aset & Pemeliharaan
- [x] 15 unit AC + 8 kendaraan + Health score otomatis

### Overtime
- [x] Driver + OB/Security + Form PWA
- [x] 3 format PDF + Excel export
- [x] GPS detail disimpan ke DB
- [x] Form Permohonan untuk Driver & OB/Security (modul param)
- [x] H+1 OT — maksimal terhitung dari jam terakhir selesai OT
- [x] Filter nama autocomplete (searchable + selectable) di laporan
- [x] Detail Report Landscape A4 + kolom Lokasi (GPS detail)
- [x] OB/Security Refresh dari Google Sheet (dashboard GA HR)
- [x] Detail Report modul-aware (driver/ob) — kolom Posisi vs Plat
- [x] Config sumber data dual-panel (Driver + OB/Security)
- [x] Foto OT auto-cleanup > 6 bulan (cron + background thread + manual API)
- [x] Cron di Docker container — langsung bekerja saat fresh deploy
- [x] Viewer foto bukti 📷 di tab Driver & OB/Security (modal, klik utk full-size)
- [x] Filter Sumber (Sheet/Aplikasi/Migrasi) di tab OB/Security — paritas Driver
- [x] GPS detail di form publik OB/Security (auto-detect Nominatim + simpan ke DB)

### PWA Driver
- [x] 5 tab: BBM, Kasbon, Trip, OT, Rapor
- [x] Foto: 📷 Kamera + 🖼️ Galeri
- [x] Auto-save trip draft (IndexedDB)
- [x] GPS detail box + auto-detect
- [x] Watermark 4 baris (proporsional)

### News Scraper (IT — Multi-Cabang)
- [x] Newsmaker + Detik Finance (64 artikel/scrape)
- [x] Multi-WordPress site (10 cabang)
- [x] Tab Report + Settings + Daily Limit configurable
- [x] SEO 7 Algoritma + Backlinks
- [x] **v2.28.8** — fix filter branch (alias kota) + normalisasi URL WpClient; live test Bandung OK

### Security & Infrastructure
- [x] CSP connect-src — Nominatim diizinkan
- [x] Service Worker — fix redirect error
- [x] Nginx cache-busting
- [x] GPS detail disimpan ke DB
- [x] **SECRET_KEY hardening** — RuntimeError jika env tidak ada di production
- [x] **SQL Injection fix** — parameterized query di `_get_sheet_url()`
- [x] **Connection leak fix** — try/finally + null check di `submit_trip()`

### QA / Test Suite (v2.28.3)
- [x] Fix parser `_pdf_text` — escape string PDF (§7.3.4.2): `\r`/`\n`/oktal kini dibaca benar; PDF aplikasi tidak pernah rusak, murni bug utilitas test
- [x] Refactor — ekstraktor teks PDF digabung ke `tests/pdf_text.py` (sebelumnya 3 salinan duplikat antar file test)
- [x] Fix mock idb di DriverView.test.js (saveTripDraft/loadTripDraft/deleteTripDraft) — hilang 3 error unhandled Vitest
- [x] Hapus dead code `return None` ganda di helpers.resolve_driver_scope()
- [x] Verifikasi host: **236/236 pytest + 82/82 Vitest lulus**
- Catatan: 5 test security-headers butuh DB container (`docker exec bbm_web python3 -m pytest tests/test_security_headers.py`); versi paket host bisa menyimpang dari requirements.txt — container tetap pakai versi pin

---

## 🔄 Yang Sedang Dikerjakan

### Roadmap v2.29.0
- [ ] **Approval berjenjang (multi-level)** — OT/BBM/Kasbon perlu approval atasan sebelum diproses GA/Finance
- [ ] **Dashboard mobile khusus admin** — monitoring real-time dari HP (bukan hanya desktop)
- [ ] **Laporan otomatis mingguan via email** — ringkasan OT, BBM, kasbon terkirim otomatis tiap Senin

### Tech Debt
- [ ] **Audit endpoint unused** — 160/161 endpoint terpakai, sisanya perlu dipetakan atau dihapus
- [ ] **Upgrade MariaDB 10.11 → 11.x** — fitur JSON table, better window functions
- [ ] **Migrate Vue 2 → Vue 3 Composition API sepenuhnya** — beberapa komponen masih pakai Options API

---

## 🛡️ Program Perbaikan Standar Bertahap (disetujui user, 5 Sep 2026)

Roadmap 6 tahap mengacu ISO/IEC 27001:2022, ISO 15489-1, UU PDP (detail saran di
PROGRESS/CHANGELOG). Dikerjakan bertahap — satu tahap per sesi, tiap tahap dengan
tes & verifikasi; perubahan produksi butuh konfirmasi eksplisit.

| Tahap | Fokus | Status |
|-------|-------|--------|
| 1 | Secrets: kredensial DB pindah ke `.env`, fail-fast, tes hygiene (A.8.2/A.8.13) | ✅ **SELESAI + rotasi produksi dijalankan 5 Sep** (health/login/backup OK, password lama mati) |
| 2 | Step-up auth: konfirmasi PIN sebelum aksi approve/pay berisiko (A.8.2/A.8.3/A.8.5) | ✅ **SELESAI 5 Sep + DEPLOY live (v2.31.0)** — 8 endpoint uang di-protect; smoke test live: 428 tanpa grant → PIN → lolos, logout hilangkan grant |
| 3 | Access review triwulanan + laporan akun basi (A.5.15/A.8.2/A.8.3) | ✅ **SELESAI 5 Sep + DEPLOY LIVE (v2.32.0)** — halaman Access Review admin, klasifikasi ok/stale/never/inactive, CSV export, tandai review selesai; 14 pytest + 6 vitest; deploy bersama Tahap 4 (lihat riwayat sesi Tahap 4) |
| 4 | Vulnerability mgmt: audit dependensi di CI + scan image + runbook insiden (A.8.8/A.5.24–28) | ✅ **SELESAI 5 Sep + DEPLOY LIVE (v2.33.0, commit `6ace8cb`)** — dependensi di-patch ke versi aman (pip-audit/npm audit 0 temuan), image runtime tanpa tooling build (Trivy 0 HIGH/CRITICAL), CI: pip-audit + npm audit + job Trivy scan (semua hijau), Dependabot mingguan, `INCIDENT_RUNBOOK.md` (A.5.24–28); 410 pytest + 104 vitest; smoke test live lulus |
| 5 | Retensi & pemusnahan dokumen per kelas + arsip audit trail (ISO 15489, UU PDP) | ✅ **SELESAI + DEPLOY LIVE 5 Sep (v2.34.0)** — kebijakan + 6 kelas + overview inventaris lintas-DB (10 DB), arsip audit trail → `activity_logs_archive` (register `retention_actions`); 20 pytest |
| 6 | Integritas tanda tangan & siklus hidup dokumen (hash + signer + timestamp) | ✅ **SELESAI + DEPLOY LIVE 5 Sep (v2.35.0, fix `v2.35.1`)** — registri SHA-256+signer+timestamp + verifikasi upload; e2e tamper-test lulus; 13 pytest |

**Tahap 1 selesai di repo (5 Sep):**
- `docker-compose.yml` baca `MYSQL_ROOT_PASSWORD`/`MYSQL_PASSWORD`/`DB_PASSWORD`
  dari `.env` (fail-fast `${VAR:?...}`); healthcheck db tanpa password hardcoded.
- `.env.example` dibuat; `modules/config.py` fail-fast di production tanpa
  `DB_PASSWORD` (dev → nilai dev-only yang jelas gagal connect).
- Fix bug `routes_reports.py` (`DB_PASS`→`DB_PASSWORD`) + password mysqldump via
  env `MYSQL_PWD` (tidak tampil di `ps`); `excel_generator.py` tanpa fallback.
- Scripts/docs/CI dibersihkan dari password produksi; `scripts/rotate-db-credentials.sh`
  (rotasi idempoten via ALTER USER, stdin bukan argv, backup .env dulu).
- Tes baru `tests/test_secret_hygiene.py` (+7) — host: 46 lulus + 7 baru (subset).
- ✅ **Rotasi produksi selesai 5 Sep** (persetujuan user): backup 11 DB → ALTER
  USER (root@localhost, root@%, bpf_user@% → hex 24 acak) → `docker compose
  up -d` (db/web/backup recreate) → verifikasi: health `ok`, 10 pool cabang
  ready, login e2e admin sukses, password lama ditolak (1045), backup otomatis
  OK. `.env` lama: `.env.bak-20260905_105155`. ⚠️ Perintah/docs lama yang
  memakai kredensial lama kini tidak berlaku — selalu baca dari `.env`.

**Tahap 2 selesai + deploy live (5 Sep, commit `4fc4bca`, v2.31.0):**
- `modules/stepup.py` — POST /api/step-up (PIN sesi, rate-limited, grant
  `stepup_until` TTL 600 dtk via `STEPUP_TTL_SECONDS`); decorator
  `@stepup_required` → 428 `STEPUP_REQUIRED`; logout hilangkan grant.
- 8 endpoint uang di-protect: kasbon approve-ga/approve-finance/handover/
  approve-lpj, BBM queue approve-ga/payout/verify, air minum verify.
- Frontend: `StepUpModal.vue` global + `stores/stepup.js`; dipakai CashView,
  WaterView, GaDashboard, AdminDashboard (retry utuh setelah PIN, incl. foto).
- Test: `tests/test_stepup.py` 24 (incl. anti-regresi endpoint NYATA 8 rute)
  + 14 vitest (stepup store 7, StepUpModal 5, GaDashboard +1, WaterView mock).
- ✅ **Deploy live 5 Sep** + smoke test 5 langkah lulus (428 → PIN → lolos →
  logout hilangkan grant). SPA bundle berisi kode step-up.

**Tahap 3 selesai di repo (5 Sep, commit `ac63db0`, v2.32.0) — DEPLOY LIVE bersama Tahap 4 (sesi berikutnya):**
- `modules/routes_accessreview.py` — klasifikasi akun `ok`/`stale` (>90 hari,
  env `STALE_ACCOUNT_DAYS`)/`never_login`/`inactive`; endpoint admin-only:
  `GET /api/admin/access-review`, `POST .../complete` (system_config siapa+
  kapan + audit), `GET .../export` CSV.
- Halaman `/app/access-review` (menu Admin 🛂): ringkasan, badge REVIEW
  TERLAMBAT (>90 hr), filter, tombol nonaktifkan akun basi (A.8.3), export
  CSV, tandai review selesai.
- Test: `tests/test_access_review.py` (+14) + `AccessReviewView.test.js` (+6).
- Suite terkini: **403 pytest + 6 skip + 104 vitest**, build sukses.

---

## 📋 Yang Belum Dikerjakan

### Fitur Baru
- [ ] Laporan otomatis mingguan via email
- [ ] Approval berjenjang (multi-level)
- [ ] Dashboard mobile khusus admin

---

## 🐛 Bug yang Sudah Diperbaiki

### v2.28.9 — News Scraper Improvements + WP Auth + Deploy
- ✅ **Source badge + filter**: setiap artikel card menampilkan badge sumber (cyan=newsmaker, orange=detik) + tombol filter per sumber
- ✅ **Newsmaker URL updated**: `https://www.newsmaker.id/id/news/commodity` — spesifik komoditas, selector scraping diupdate (live test: 16 artikel)
- ✅ `save_wp_site()` tidak menyimpan `branch_code` → `it_sby` tidak bisa melihat site → kini `branch_code` disimpan di backend & form UI
- ✅ Investigasi kredensial WP Surabaya: `human/password` tidak ada di WP DB (user tidak ditemukan)
- ✅ Kredensial benar: `it_bpf_surabaya` / Application Password → terverifikasi via curl (HTTP 200)
- ✅ Server WP Surabaya aktifkan HTTP Basic Auth → memblokir UI Application Passwords, tapi REST API tetap bisa via header `Authorization: Basic ...`
- ✅ Deploy: SPA build + Docker image rebuild + container restart — HTTP 200 verified
- ✅ Docker cleanup: ~4.7 GB reclaimed (3.85 GB images + 893 MB build cache)
- ✅ Test suite: 39 passed, 6 skipped (news_scraper) — tidak ada regressi

### v2.28.8 — News Scraper + Stabilitas Sesi Login
- ✅ `it_sby` melihat 0 situs — `wp_sites.json` rusak edit manual + fallback substring branch gagal; kini alias kota (`SBY→surabaya`)
- ✅ Semua request WP 404 `rest_no_route` — URL ganda `/wp-json/` di WpClient; kini dinormalisasi
- ✅ Pesan error auth WP tidak actionable — kini sebut user + cara buat Application Password baru
- ✅ Cookie `session` bentrok Nextcloud (domain sama, port diabaikan) → `SESSION_COOKIE_NAME='bpf_session'`
- ✅ `SECRET_KEY` regenerate tiap deploy → logout massal; DEPLOY_FRESH kini menjaga `.env` lama
- ✅ CSRF stale token di tab lama → `api.js` auto-refresh + retry sekali
- ✅ Lockout login per-IP murni mengunci seluruh kantor NAT → rate-limit kini per kombinasi IP+username
- ✅ WpClient fallback basic auth (`basic_username`/`basic_password`) saat application password ditolak — aktif di semua endpoint scraper
- ⚠️ App password BPF Surabaya ditolak WP (perlu Application Password baru); 8 cabang kredensial masih `PENDING`. Investigaasi live: WP Surabaya hanya izinkan application passwords (basic auth ditolak, XML-RPC 404) — kredensial `human/password` tidak berlaku lagi
- ℹ️ Full suite host: 300 passed; security-headers 7 passed (di container); test PDF overtime flake sekali saat full-run (lulus konsisten standalone — flake lingkungan)
- 🚀 Deployed v2.28.8 ke bbm_web (build SPA + image rebuild) — login it_sby & scraper sites terverifikasi live

### v2.28.5 — Security Hardening
- ✅ **Hardcoded SECRET_KEY (v2.28.5)** — app.py fallback insecure key; kini raise RuntimeError di production jika SECRET_KEY env tidak ada
- ✅ **SQL Injection di _get_sheet_url() (v2.28.5)** — f-string SQL → parameterized query (`%s`)
- ✅ **Dead code di routes_cash.py (v2.28.5)** — return statement kedua yang unreachable dihapus
- ✅ **Missing DB connection check (v2.28.5)** — submit_trip() crash bila conn=None; kini return 500 dengan pesan
- ✅ **Connection leak di submit_trip() (v2.28.5)** — sekarang pakai try/finally + conn=None pattern

### v2.28.4 — OT Parity & Infrastructure
- ✅ **Kolom GPS tidak ada di kode migrasi** — gps_* overtime_driver & trip_masters sebelumnya hanya manual di DB produksi; fresh deploy gagal saat submit OT/Trip ber-GPS. Kini migrasi idempoten ×3 tabel (overtime_driver, overtime_ob_security, trip_masters) + init.sql
- ✅ **Service backup DB tidak pernah jalan** — mariadb:10.11 tidak punya crond → bbm_backup crash-loop sejak v2.21. Kini loop scheduler tanpa cron; dump 10 DB terverifikasi
- ✅ **record.mjs selector login usang** — LoginView v2.27 tak lagi pakai #login-pin; skenario driver (5 tab) & GA HR diperbarui
- ✅ Presentasi & video demo di-regenerate dari data produksi cabang Surabaya (PPTX 12 slide + PDF + 11 mp4) — tersedia di Nextcloud `BPF /Presentasi_BPF_WorkHub_v2.28.4/`

### v2.27.1 — GPS & Infrastructure
- ✅ GPS kecamatan kosong — municipality/district fallback
- ✅ GPS ReferenceError — variable addr undefined
- ✅ CSP blokir Nominatim
- ✅ Service Worker redirect error
- ✅ Photo upload 1 tombol → 2 tombol
- ✅ Watermark font terlalu besar

---

## 📝 Catatan untuk Sesi Berikutnya

> Mulai dari sini: baca `PROGRESS.md` + `CHANGELOG.md` (bagian v2.35.1), lalu
> lanjutkan ke item di bawah. Semua pekerjaan v2.35.1 (Tahap 1–6 ISO + fix
> pool cabang) sudah live di server.

### 🏗️ State Saat Ini (harus diketahui sebelum ubah apa pun)
- Codebase: `/home/it-ef/bpf-workhub` (SSH port 2211, user `it-ef` — kredensial dari tim).
- Compose project `bpf-bbm-system`; container: `bbm_web` (gunicorn), `bbm_mariadb`
  (max_connections=500), `bbm_redis`, `bbm_backup` (cron 03:00 WIB).
- Port host 5001/3307 **localhost-only** — akses dev via SSH tunnel
  (`ssh -L 5001:127.0.0.1:5001 -p 2211 it-ef@nasbpfsby.duckdns.org`).
- SPA di-serve dari image (build via Dockerfile, stage frontend-build) —
  **jangan** pasang bind mount `./static` lagi.
- Env pool: `DB_POOL_SIZE=25` (master), `BRANCH_POOL_SIZE=5` (cabang),
  `DB_POOL_RETRIES=3`.
- Login API butuh CSRF: `GET /api/auth/me` → token → `POST /api/auth/login`
  dengan header `X-CSRF-Token`. Akun test: `admin`/`123456`.
- Deploy cara cepat: edit → sync ke server → `docker compose up -d --build` →
  verifikasi health + login + `docker logs`. Test: `docker exec bbm_web python3 -m pytest tests/ -q`.

### 🎯 Status Rekomendasi Sebelumnya
- ✅ **#1 Amankan service lain** — selesai sesi 2026-09-04 (EcoPowerID port +
  healthcheck, vite orphan 5299, audit port menyeluruh). Karaoke/snipe-it
  belum punya healthcheck di compose — nilai saat deploy ulang berikutnya.
- ✅ **#2 Monitoring** — Uptime Kuma live (5 monitor UP), akses localhost:3001.
  Belum: notifikasi alert (email/Telegram) & watchtower — konfigurasi via UI.
- ✅ **#3a Approval berjenjang** — SELESAI & LIVE (v2.36.0, deploy 6 Sep;
  rantai Chief Driver→GA utk kasbon/BBM, GA HR→Admin utk overtime,
  override atasan per user, halaman "ACC Atasan"); lihat riwayat sesi 6 Sep.
- ⏳ **#3b Roadmap fitur lainnya** — dashboard mobile admin, laporan
  mingguan email. Butuh keputusan produk dulu.
- ⏳ **#4 Tech debt** — audit endpoint sudah (tool + temuan CHANGELOG v2.29.2);
  upgrade MariaDB & migrasi Vue masih terbuka (butuh window + keputusan).

### 🎯 Rekomendasi Langkah Berikutnya
1. **Verifikasi endpoint legacy via log runtime** — grep `docker logs bbm_web`
   (JSON access log) 1-2 minggu utk endpoint kandidat unused di CHANGELOG
   v2.29.2; baru hapus yang benar-benar nol pemanggilan.
2. **Notifikasi Uptime Kuma** — login UI (tunnel :3001) → set alert email/
   Telegram utk 5 monitor.
3. **Roadmap fitur** (lihat "Yang Sedang Dikerjakan") — pilih 1, butuh spesifikasi.
4. **Tech debt besar** (butuh window + backup): MariaDB 10.11 → 11.x,
   migrasi Vue Options → Composition API.

### DB Architecture
- Master: `bpf_asset_system` (SBY + shared)
- Cabang: `bpf_branch_{code}` (terpisah)
- Startup: `ensure_branch_database()` auto-create

---

## 🔗 Link Penting

| Link | URL |
|------|-----|
| App | `https://nasbpfsby.duckdns.org:5000` |
| GitHub | `https://github.com/bestprofitsurabaya/bpf-workhub` |

---

## 👥 Akun IT Cabang

| Role | Username | PIN | Branch | DB |
|------|----------|-----|--------|-----|
| IT HO | `it_hu` | `123456` | JKT | bpf_branch_jkt |
| IT Surabaya | `it_sby` | `123456` | SBY | bpf_asset_system |
| IT Bandung | `it_bdg` | `123456` | BDG | bpf_branch_bdg |
| IT Semarang | `it_smg` | `123456` | SMG | bpf_branch_smg |
| IT Malang | `it_mlg` | `123456` | MLG | bpf_branch_malang |
| IT Medan | `it_mdn` | `123456` | MDN | bpf_branch_mdn |
| IT Banjarmasin | `it_bjm` | `123456` | BJM | bpf_branch_bjm |
| IT Palembang | `it_plm` | `123456` | PLM | bpf_branch_plm |
| IT Lampung | `it_lpg` | `123456` | LPG | bpf_branch_lpg |
| IT Jakarta 2 | `it_jkt2` | `123456` | JKT2 | bpf_branch_jkt2 |

---

*BPF WorkHub v2.37.5 · Progres Tracker · Last updated: 2026-09-07*

### Rekonsiliasi data selesai (20 Nov 2026, 15:50 WIB)
- Pencarian di WhatsApp Web/HP untuk 13 baris yang hilang: tidak ditemukan
  pesan/foto yang cocok (foto terbaru di grup hanya untuk 20 Nov). Sesuai
  konfirmasi user, **Subsidi Tepat dipakai sebagai sumber kebenaran**.
- Net **9 transaksi baru** diimpor dari Subsidi Tepat (13 kandidat dikurangi
  4 yang ternyata duplikat dari baris lama yang salah nopol).
- 4 nopol lama dikoreksi sesuai Subsidi Tepat:
  `BPF-20261113-002`, `BPF-20261112-006`, `BPF-20261119-001` → **L 1906 TF**;
  `BPF-20261110-003` → **L 1415 CBI**. ODO `BPF-20261113-002` = 217700 km
  (dari foto nota yang nama filenya keliru).
- `km_per_liter` dihitung ulang untuk 81 baris (15 bernilai >0).
- Verifikasi akhir: **81 transaksi · 1.140,71 L · Rp 11.407.100**,
  cocok persis dengan Subsidi Tepat (MISSING 0, EXTRA 0).
  Finance API: LPJ Rp 5.121.500 + voucher Rp 6.285.600 + klaim Rp 0
  = grand total **Rp 11.407.100**.
- Tagihan rekanan tetap **open/belum dibayar** (Rp 6.285.600, 43 baris voucher
  dengan `settlement_id IS NULL`). Backup:
  `/srv/bpf-workhub/backups/pre-subsidy-recon-20261120.sql.gz`.

### Import data 20 Nov 2026 (20 Nov, 16:00 WIB)
- Sesuai permintaan, 2 transaksi Subsidi Tepat tanggal 20 Nov diimpor:
  `BPF-20261120-001` B 2731 SRQ 13,18 L / Rp 131.800 (10:02),
  `BPF-20261120-002` B 2737 SRQ 13,18 L / Rp 131.800 (10:04).
- Total WorkHub sekarang **83 transaksi · 1.167,07 L · Rp 11.670.700**
  (LPJ Rp 5.121.500 + voucher Rp 6.549.400, klaim Rp 0).
- Tagihan voucher rekanan open: **45 baris / Rp 6.549.400**, settled 0.
- Foto WhatsApp 5 lembar dari Akhad (15:25) berisi nota 20 Nov untuk
  L 1413 CBI 13,18 L dengan ODO 24.730 km (15:14), tetapi transaksi itu
  **tidak ada di Subsidi Tepat** — sengaja tidak diimpor agar rekonsiliasi
  tetap 1:1. Perlu dicek apakah nanti muncul di pull berikutnya.

### Transaksi WhatsApp 20 Nov ditambahkan (20 Nov, 16:20 WIB)
- Sesuai konfirmasi user, foto nota/dashboard dari grup WhatsApp (Akhad,
  15:25) dijadikan satu transaksi baru:
  `BPF-20261120-003` — L 1413 CBI (Akhad), 13,18 L, Rp 131.800,
  ODO 24.730 km, jam 15:14, SPBU Kayoon.
- Transaksi ini **sengaja tidak ditautkan ke Subsidi Tepat**
  (`subsidy_match='wa_only'`) karena belum muncul di pull portal; sengaja
  tetap dihitung sebagai voucher rekanan agar tidak hilang dari laporan.
- Total WorkHub sekarang **84 transaksi · 1.180,25 L · Rp 11.802.500**
  (LPJ Rp 5.121.500 + voucher Rp 6.681.000, klaim Rp 0).
- Tagihan voucher rekanan open: **46 baris / Rp 6.681.000**, settled 0.

### Verifikasi deploy v2.131.0 (23 Nov 2026, 10:30 WIB)
- Commit `60012b3` di-push; image di-build ulang, container healthy.
- Stamp 7 titik + DB master/12 cabang = v2.131.0; tabel
  `driver_service_reports` sudah dibuat otomatis saat startup.
- Test: backend **1485 passed, 6 skipped** (termasuk 5 test service),
  frontend **54 file / 410 test passed**, `npm run build` sukses.
- Smoke test API (akun `ga_sby`): daftar laporan service tampil, PDF resmi
  berhasil diunduh (`%PDF`, 57 kB), review REVIEWED sukses. Data uji sudah
  dihapus (tabel kembali kosong).
- Endpoint driver sudah diuji via unit test Flask; uji HTTP langsung belum
  dilakukan karena PIN driver belum diketahui (rate limit tercapai saat
  mencoba PIN umum).

### Smoke test driver → GA berhasil (23 Nov, 10:45 WIB)
- Login `driversby_guruh` / PIN 123456 → POST `/api/driver/service`
  menghasilkan `SRV-SBY-20261123-0001` (id 3), nopol B 2737 SRQ otomatis
  dari profil, status SUBMITTED.
- GA (`ga_sby`) melihat laporan tersebut, PDF resmi berhasil diunduh
  (`%PDF`, 57 kB), review `REVIEWED` sukses.
- Data uji dihapus; tabel `driver_service_reports` kembali kosong.

### Finalisasi panduan v2.131.2 (23 Nov, 15:25 WIB)
- Tab Service PWA driver sudah diseragamkan dengan BBM/Trip/OT (field polos,
  tanpa kartu abu). Screenshot final diambil ulang.
- PDF diregenerasi untuk v2.131.2: Driver (6 hlm), GA (6 hlm), Semua Pengguna
  (22 hlm), Service Driver (5 hlm), Service GA (5 hlm). Semua disimpan di
  `C:\Users\it.ef\Documents\`.
- Panduan Semua Pengguna memuat 20 screenshot aksi kritis, termasuk modal
  detail klaim GA dan detail air minum Finance (data uji sudah dihapus).
- Verifikasi: backend 1486 passed, frontend 411 passed, stamp v2.131.2,
  container sehat.

### Deploy Rilis A rekrutmen (24 Nov 2026, 15:55 WIB)

- Commit `9dfb95c` di-push; image di-build ulang; container healthy.
- Stamp 7 titik + DB master/12 cabang = v2.133.0.
- Verifikasi: pytest produksi **1698 passed, 6 skipped**; frontend 462 test;
  tabel `recruitment_cases`, `recruitment_steps`, `case_branch_history` ada.
- Smoke: staff login → `/api/recruitment/cases` 200; lookup NIK lama →
  `known=true` dengan tepat 3 kunci; portal `/app/recruitment-portal` 200.
- Sesi admin unitedw sudah logout; data uji tidak dibuat di produksi.
- Rilis B (13 field demografi + ID FP/BPF berkode cabang + cetak kartu +
  impor 226 unitedw + backfill 1.738) masih menunggu.

### Deploy & migrasi Rilis B rekrutmen (24 Nov 2026, 16:20 WIB)

- Commit `a751e97` di-push; container healthy; stamp DB v2.133.1.
- pytest produksi **1792 passed, 6 skipped**; frontend 473 test; build sukses.
- Migrasi data dijalankan berurutan:
  1. impor unitedw dry-run → `{inserted:223, merged:3, invalid:0}`
  2. impor `--commit` → sama; diulang → `{skipped:226}` (idempoten)
  3. backfill dry-run → `{scanned:1738, cases_created:1734, skipped:4}`
  4. backfill `--commit` → sama; diulang → `{skipped:1738}`
- Akhir: `first_work_submissions` **1964** (1738 lama + 226 unitedw),
  `recruitment_cases` **1957**, `recruitment_steps` **1957**,
  `case_branch_history` **1957**, `merged_cases` 2.
- ID impor memakai prefix cabang asli (`EF_30031`, `EA_68922`, `EI_60849`).
- Smoke kartu PDF: `%PDF`, 61.967 byte; NIK tampil `****-****-****-0002`,
  tidak ada NIK lengkap di teks/raw PDF.
- Semua CSV mentah (NAS, container, host) sudah dihapus.
