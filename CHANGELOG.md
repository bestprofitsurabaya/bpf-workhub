# 📋 Changelog — BPF WorkHub

Riwayat perubahan BPF WorkHub. Ditulis untuk manusia, bukan untuk robot.

> Dokumen ini direkonstruksi (12 Okt 2026) setelah isi historisnya hilang
> saat pengeditan massal — ringkasan di bawah disarikan dari commit log
> `git log` yang tetap utuh. Lihat `git log --oneline` untuk rincian
---

## v2.156.0 — 30 Desember 2026 (Overhaul PWA driver)

- **Header & status:** header driver dirapikan dengan tombol ikon garis (bantuan,
  tema, keluar), kartu status online/offline dengan titik indikator, pill antrean,
  dan tombol sinkron yang lebih jelas; panel serah terima kendaraan memakai ikon.
- **Navigasi bawah:** empat tab (BBM, Trip, OT, Service) memakai ikon registri
  SVG (`fuel`, `map`, `clock`, `wrench`), label lebih tebal, area sentuh ≥52px,
  indikator aktif berbentuk pill.
- **Konten tab:** seluruh emoji lama di BBM/Kasbon & LPJ, Trip, Overtime, Service,
  Rapor, FlowGuide, notifikasi, dan panel profil driver dibersihkan; formulir
  memakai token warna WorkHub, input/select minimal 44px, tombol minimal 40px.
  Ilustrasi sukses/gagal dan ikon kamera/lokasi/sampah/telepon/peta memakai
  komponen `Icon` SVG; notifikasi memakai ikon status berdasarkan jenis kejadian.
- **Verifikasi:** lint bersih, **814 tes Vitest lulus**, build sukses, staging
  smoke lulus sebelum promosi produksi. Tanpa perubahan API, izin, atau data.

---

## v2.155.0 — 30 Desember 2026 (Batch 4–5 UI: rekrutmen, HR, status)

- **Batch 4 — pipeline rekrutmen & Agenda:** `RecruitmentHubView` memakai
  `PageHeader` dan `TabsNav` aksesibel (tab panel ARIA), `TkdView` dan tab
  Agenda memakai `TabsNav` yang sama. Seluruh emoji lama di 22 view Batch 4–5
  diganti ikon registri atau teks bersih; status ikon di `PageHeader`/
  `SectionCard`/`StatCard`/`EmptyState` memakai nama `Icon`.
- **Batch 5 — HR, keuangan & status:** `AccessReviewView` memakai ikon status
  registri dan pesan sukses/gagal bertipe; `PdfKitView`, `MfaView`,
  `OvertimeMeView`, `OvertimeFormView`, `ApplyView`, form CV/FirstWork, serta
  halaman 403/404 memakai `Icon` untuk ilustrasi/ikon yang sebelumnya emoji.
  Caption tabel dan dialog konfirmasi dari rilis sebelumnya tetap dipakai.
- **Verifikasi:** `npm run lint` bersih, **814 tes Vitest lulus** (98 berkas),
  build sukses, `impeccable detect` menyisakan 2 advisory (font Inter sesuai
  brief dan em-dash). Staging dan smoke lulus sebelum promosi produksi.

---

## v2.154.0 — 30 Desember 2026 (Upgrade UI, aksesibilitas, dan PWA)

- **PWA:** manifest diberi `id`, `display_override`, `shortcuts` (Driver, Agenda,
  Profil Saya), `start_url`/`scope` `/workhub/app/`, dan ikon lengkap. Halaman
  `offline.html` masuk cache shell service worker. Tombol **Pasang aplikasi**
  tersedia di topbar dan header driver (prompt Android/Chromium, petunjuk
  Safari iOS). Service worker tidak meng-cache `/api/` maupun `/workhub/api/`,
  memakai `updateViaCache: none`, dan mengecek pembaruan saat tab aktif kembali.
- **Aksesibilitas & dialog:** `alert()`/`confirm()`/`prompt()` native di view
  Overtime, GA, FirstWork, Kasus Rekrutmen, dan Driver diganti `ConfirmDialog`,
  toast, atau banner inline (fokus terkelola, Escape menutup). Enam belas tabel
  mentah mendapat caption `sr-only` dan `scope="col"`; tombol ikon driver
  diberi `aria-label`.
- **Konsistensi visual:** temuan `impeccable detect` (border aksen samping,
  deklarasi font lokal) dibersihkan; deklarasi ulang `.card`/`.btn`/`.badge`
  di MfaView dan PdfKitView dihapus agar memakai design system global.
- **Verifikasi:** peta Graphify 3.949 node/6.575 edge dicatat di
  `docs/internal/UI_AUDIT_20261230.md`; `npm run lint` bersih, **814 tes
  Vitest lulus** (98 berkas), `npm run build` sukses, staging dan smoke lulus
  sebelum promosi produksi. Tanpa perubahan API, izin, atau data.

---

## v2.153.0 — 18 Desember 2026 (Sapuan jaringan Inventaris IT lintas OS)

- **Agen discovery lintas OS:** `scripts/it_discovery_agent.py` berjalan di
  Linux dan Windows (stdlib + `librouteros` opsional). Tabel ARP dibaca dari
  `/proc/net/arp` di Linux atau `arp -a`/`arp -an` sebagai fallback; entri
  nol/broadcast/multicast ditolak. Config JSON per cabang (`--config` atau
  `IT_DISCOVERY_CONFIG`, prioritas CLI > environment > config > default),
  batas aman 1024 target IP, validasi token, dan mode `--dry-run`.
- **Installer Linux & Windows:** `scripts/install_it_discovery_agent.ps1`
  (Scheduled Task 12:05/20:05, ACL `icacls`) dan
  `scripts/install_it_discovery_agent.sh` (systemd service + timer, config
  mode 600). Keduanya mendeteksi Python 3 lebih dulu dan berhenti dengan
  `Python 3 tidak terdeteksi` (exit 2) berisi instruksi pemasangan; token
  tidak pernah dicetak.
- **Guard tombol sapuan server:** tombol **Pindai Jaringan Sekarang** hanya
  untuk cabang lokal `IT_DISCOVERY_SERVER_BRANCH` (default `SBY`) dengan
  subnet dari `IT_DISCOVERY_SUBNETS`. Cabang lain mendapat HTTP 409 dari
  `/api/it/discovery/scan` dan panduan agen Linux/Windows di tab Jaringan.
  `/api/it/meta` menyertakan `server_scan`. Tanpa perubahan izin atau logika
  bisnis.
- **Dokumentasi:** `docs/internal/IT_DISCOVERY_AGENT.md` (arsitektur,
  contoh perintah per cabang, verifikasi, troubleshooting Python 3 tidak
  terdeteksi/riwayat kosong/ARP kosong), `.env.example`, dan compose
  meneruskan `IT_DISCOVERY_SERVER_BRANCH`.
- **Tes:** backend target 112 tes lulus (container dengan `segno`), frontend
  target 52 tes lulus, lint dan build bersih; staging smoke lulus dan uji
  nyata agen cabang `BDG` tercatat di Riwayat Sapuan/kandidat cabang `BDG`
  (data uji dibersihkan). Uji manual installer Windows di PC cabang tetap
  perlu dijalankan.

---

## v2.152.0 — 18 Desember 2026 (Batch 3 UI: inventaris IT & utilitas)

- **Cakupan:** lima halaman IT/utilitas dirapikan ke bahasa visual Batch 1–2
  tanpa perubahan API, izin, atau data — News Scraper (`ItEfView`), Inventaris
  IT (`ItInventoryView`), Detail Aset (`ItAssetDetailView`), Scan Aset
  (`ItScanView`), dan Transcoder (`TranscoderView`).
- **Komponen:** kelima halaman memakai `PageHeader`, `TabsNav`, `SectionCard`,
  `StatCard`, `FilterBar`, `DataTable`, `StatusBadge`, `Modal`,
  `ConfirmDialog`, `EmptyState`/`LoadingState`/`ErrorState`, dan `Icon`.
  `DataTable` mendapat slot `header-<key>` untuk kontrol select-all di kolom
  tabel; `utils/itAssets.js` memetakan kategori/kondisi ke nama ikon registri
  dan tone badge (`categoryIcon`, `statusTone`, `condTone`).
- **Aksesibilitas & kebersihan UI:** deklarasi lokal `.card`/`.btn`/`.badge`/
  `.tab`/`.stat-card` dihapus, emoji diganti ikon registri (termasuk ikon dari
  `/api/it/meta`), tombol ikon ber-`aria-label` + `title`, tab memakai
  `role=tablist` + panel `role=tabpanel`, tabel ber-caption dan `scope="col"`,
  serta konfirmasi memakai `ConfirmDialog` (tanpa `confirm`/`prompt` native).
- **Tes:** tes Vitest baru untuk Inventaris IT, Detail Aset, dan Scan Aset;
  tes News Scraper/Transcoder diperbarui mengikuti label aksesibel; suite
  penuh 809 tes lulus (97 berkas) dengan `node_modules` bersih, lint dan build
  bersih. Playwright Batch 3: 13 tes lulus (6 halaman × 1440/768/390 ×
  terang/gelap, 72 PNG `before`/`after` di `docs/internal/ui/batch3/`).

---

## v2.151.0 — 17 Desember 2026 (Pengerasan P0–P3: backup, NIK, signed URL, SSRF)

- **Backup terenkripsi GPG**: seluruh dump database dan arsip uploads
  (termasuk arsip BW-15 berisi KTP) disimpan `.gpg` (mode 600, folder 700)
  memakai kunci khusus WorkHub. `backup-freshness-check.sh` memverifikasi
  struktur paket OpenPGP dengan `gpg --list-packets --list-only` tanpa
  membutuhkan kunci privat; kunci privat tidak pernah ada di NAS. Drill
  restore menjadi prosedur manual bulanan di `docs/internal/BACKUP.md`.
- **NIK placeholder ditolak**: `normalize_nik` menolak NIK dummy produksi
  (8 nilai placeholder) dan pola berulang (blok 2/3/4/8 digit diulang, digit
  semua sama) di FirstWork, CV Online, dan impor karyawan; `nik_raw` tetap
  disimpan untuk audit.
- **Tautan berkas bertanda tangan**: `/uploads/overtime/...` dan
  `/uploads/agenda/...` wajib membawa `?t=<exp>&s=<sig>` HMAC-SHA256
  berumur 10 menit. Sesi + role tetap gerbang pertama; respons JSON overtime
  merender URL bertanda tangan tanpa mengubah path di database. Kategori
  uploads lain tidak berubah.
- **SSRF anti-DNS-rebinding**: semua pengambilan HTTP eksternal memverifikasi
  IP peer socket yang benar-benar terhubung sebelum membaca isi respons,
  mengikuti redirect manual maksimal 3 hop dengan validasi ulang setiap
  `Location`, serta menegakkan batas ukuran saat streaming.
- **Retensi**: laporan backlog 17 Des 2026 — dry-run retensi foto KTP 0
  berkas, pelamar `applicants` > 730 hari 0 baris; prosedur dilengkapi di
  `docs/internal/RETENTION_POLICY.md`.
- **Dokumentasi**: `docs/internal/SECURITY.md` dan
  `docs/internal/BACKUP.md` diperbarui untuk backup terenkripsi, tautan
  bertanda tangan, validasi SSRF, dan rotasi rahasia.
- **Smoke staging**: `scripts/staging_smoke.sh` menerima `/api/health` publik
  yang ringkas (`{"status":"ok"}`, audit BW-11) dan mengambil versi berjalan
  dari `/api/system-config/identity`; payload rinci tetap didukung.
- **Keseragaman UI**: warna status di Water/Cash/Analytics/Expenses memakai
  token (dark mode utuh), tabel mentah Settings/Users/Water diberi caption,
  dan override badge lokal GaDashboard/BBMTab/ServiceTab dihapus agar memakai
  badge global. Audit mencatat sisa cakupan: 43 view belum masuk batch
  redesign (Batch 3–5), emoji/dialog native masih ada di halaman lama.

## v2.150.0 — 17 Desember 2026 (Perbaikan temuan audit keamanan)

- **Kontrol konfigurasi sensitif**: `/api/system-config/<key>` memblokir key
  rahasia/MFA/URL sheet/webhook; key di luar allowlist hanya untuk Admin Pusat
  dan perubahan non-allowlist wajib step-up PIN. Konfigurasi webhook
  Receptionist tidak lagi mengirim secret plaintext; reveal dan rotasi
  terpisah dengan Admin Pusat + step-up + audit.
- **URL sumber sheet & SSRF**: pengaturan URL sheet wajib step-up dan
  validasi URL publik; semua pengambilan HTTP eksternal (sheet, bridge
  FirstWork, KTP) memakai validasi DNS/IP, redirect diperiksa per hop, dan
  batas ukuran respons.
- **Endpoint publik**: `form-meta` overtime tidak lagi membocorkan nomor
  roster; submit publik divalidasi ke roster; lookup rekrutmen publik hanya
  mengembalikan boolean tanpa token cabang sah; `check-nik` dan lookup
  dibatasi kuota per-NIK lintas IP; NIK placeholder ditolak.
- **Sesi & login**: `CF-Connecting-IP` hanya dipercaya bila
  `TRUST_CF_CONNECTING_IP=1` (nginx produksi juga menimpa header); lockout
  per-akun lintas IP; mismatch UA/IP sesi non-driver mencabut sesi;
  `/api/health` publik hanya status ringkas.
- **Kasbon & akses berkas**: role back-office dibatasi `ga/finance/admin`,
  driver selalu dari sesi, reject LPJ wajib step-up; `/uploads` dibatasi
  pemilik/role; backup database wajib Admin Pusat + step-up; parsing angka
  menolak NaN/Infinity.
- **Container non-root**: proses aplikasi berjalan sebagai `appuser`
  (uid/gid 1000) dengan entrypoint `setpriv`; cron berjalan sebagai
  `appuser`; folder tulis tetap disiapkan saat start.

---

## v2.149.0 — 17 Desember 2026 (Kontrol MFA per user oleh admin)

- **Admin dapat menonaktifkan, mengaktifkan, melihat QR, dan mereset MFA per
  user** lewat halaman `/security/mfa`. Semua aksi sensitif wajib step-up PIN,
  tercatat di Audit Log, dan tidak memuat rahasia TOTP/kode pemulihan. Admin
  tidak dapat menonaktifkan MFA akunnya sendiri.
- **Cakupan mengikuti peran admin**: Admin Pusat mengelola semua user; Admin
  Cabang hanya user non-admin di cabangnya. `PUT /api/security/mfa/settings`
  dan reset destruktif tetap khusus Admin Pusat.
- **Nonaktif MFA hanya melepas kewajiban**: `mfa_enabled`, `mfa_secret`,
  `mfa_enrolled_at`, dan kode pemulihan tetap utuh. Override per user
  (`inherit`/`required`/`disabled`) disimpan di `users.mfa_override` dan
  menang atas kebijakan berbasis peran.
- **Reaktivasi mandiri**: user terdaftar cukup memakai PIN + kode authenticator
  (tanpa mendaftar ulang); user belum terdaftar mendaftarkan authenticator baru
  (QR + kunci manual). Banner di layout dan status di Profil Saya menampilkan
  keadaan "Dinonaktifkan Admin" serta tombol `Aktifkan kembali MFA` /
  `Daftarkan MFA`.
- **Kill switch global** `mfa_policy=off` tetap menang atas semua override dan
  menyembunyikan banner penanda.
- **Lihat QR** hanya untuk user terdaftar: QR dan kunci manual berasal dari
  rahasia yang sama tanpa rotasi, respons `Cache-Control: no-store`, dan
  rahasia tidak masuk audit, log, maupun penyimpanan browser.
- **Dokumentasi**: `docs/internal/PANDUAN_MFA_USER.md` diperbarui dengan
  kontrol per-user, banner, reaktivasi, dan batas cakupan Admin Cabang.

## v2.148.0 — 16 Desember 2026 (Batch 2: aset, operasional, dan Cash penuh)

- **Tujuh halaman menjadi meja kerja modul**: Aset & Pemeliharaan, Penugasan
  Driver, Log Perjalanan, Peta Rute, Air Minum, ACC Atasan, serta
  BBM/Kasbon/SPBU. Urutan seragam: header → tab → KPI → filter → tabel →
  menu baris → modal/konfirmasi, satu aksi primer per layar.
- **Cash penuh**: KPI periode dan antrean "Perlu Tindakan" memakai kartu
  standar, tab BBM/Kasbon/Voucher/Subsidi/Laporan, panel verifikasi klaim,
  subsidi tepat, dan voucher rekanan memakai tabel, filter bar, lencana status,
  serta dialog konfirmasi. Laporan Rekap, Realisasi, dan Analisis memakai
  `DataTable` dengan ekspor CSV.
- **Komponen `TabsNav`**: tablist aksesibel (role tab, `aria-selected`,
  navigasi panah/Home/End, roving tabindex) untuk Aset, Penugasan, Peta, Air
  Minum, dan Cash.
- **Alur lepas kendaraan berubah**: pelepasan tidak lagi lewat input nopol
  bebas, melainkan aksi baris `Lepas kendaraan` di menu baris dengan dialog
  alasan (default "Dilepas"). API tetap `{nopol, reason, ga_name}`; perilaku
  dan izin tidak berubah.
- **Aksi destruktif terkonfirmasi**: hapus pengajuan/merk air minum, hapus
  rekomendasi/komponen, hapus kasbon/voucher, dan putus rantai subsidi memakai
  label teks + `ConfirmDialog`; `alert()`/`confirm()` native di halaman ini
  diganti banner dan galat inline.
- **Tanpa emoji di cakupan Batch 2**; ikon memakai registri `Icon`, deklarasi
  lokal `.card/.btn/.badge` dihapus, state memuat/gagal/kosong konsisten, angka
  dan jam memakai angka tabular, peta tetap muat 390 px tanpa gulir horizontal,
  dan mode gelap utuh. `ReportMeta` ikut memakai ikon registri.
- **Tanpa perubahan API, izin, atau data.** Artefak sebelum/sesudah ada di
  `docs/internal/ui/batch2/`.

## v2.147.0 — 16 Desember 2026 (Batch 1: kerangka, login, dan halaman inti)

- **Ikon garis menggantikan emoji** pada kerangka aplikasi, menu, tombol, dan
  tujuh halaman inti (Beranda, Login, Profil, Pengaturan, Manajemen User,
  Matriks Akses, Audit Log). Satu registri ikon 24×24 stroke 1,5 px; tombol
  ikon selalu punya label teks atau `aria-label` + `title`.
- **Kerangka baru**: sidebar bergrup dengan label kecil, item aktif berupa pil
  biru lembut, topbar memuat penanda peran, dan drawer ponsel dengan fokus
  terkurung. Pencarian menu kini dialog dengan navigasi keyboard
  (combobox/listbox) dan pintasan Ctrl+K.
- **Login dua panel**: panel navy berisi identitas dan semboyan layanan,
  panel putih berisi formulir; tetap satu aksi primer dan pesan galat yang
  terbaca pembaca layar.
- **Halaman inti berlabel**: setiap isian memakai label terlihat (bukan hanya
  placeholder), tabel punya caption, angka dan jam memakai angka tabular,
  status memakai lencana seragam, dan aksi sekunder tabel pindah ke menu baris
  berlabel teks. Aksi destruktif (nonaktifkan user, hapus cabang, cabut MFA)
  memakai konfirmasi eksplisit.
- **State eksplisit**: memuat, galat dengan tombol coba lagi, dan kosong dengan
  arahan tampil konsisten; tabel kosong tidak lagi memaksa gulir horizontal.
- **Tanpa perubahan API, izin akses, maupun data.** Batch ini hanya menyentuh
  `frontend/src/`; halaman batch berikutnya menyusul.

## v2.146.0 — 14 Desember 2026 (CCTV: konsol dua kolom, timeline rekaman)

- **Tampilan CCTV dirombak** menjadi konsol dua kolom: monitor gelap di kiri
  dengan snapshot berstatus dan timeline jendela terpilih, kontrol rekaman di
  kanan dengan preset 5/15/30/60 menit, tab mode, dan satu aksi primer.
- **Timeline rekaman** menggambarkan segmen dan celah pada jendela yang
  dicari (maks. 60 menit, sesuai batas backend). Klik segmen mengisi rentang
  tepat segmen itu; seret pada pita untuk memilih rentang lain. Legenda
  membedakan rekaman, celah, dan penanda "sekarang".
- **Ringkasan sebelum eksekusi**: jumlah segmen, durasi konten, dan jumlah
  celah muncul di monitor dan di blok siap unduh.
- **Panel job** menampilkan tahap berbahasa Indonesia, bar progres, dan ETA
  yang dihitung dari laju progres; tombol batal hanya muncul saat job
  berjalan. Riwayat job menjadi tabel dengan filter status dan aksi berlabel.
- **Mode mengubah kontrol**: zona dan filter objek hanya tampil di mode
  "Cari objek"; mode unduh menyembunyikan kontrol yang tidak berlaku.
- Snapshot kini punya keadaan memuat, gagal, dan coba lagi; jam default
  mengikuti 15 menit terakhir, bukan jam statis.
- Semua deklarasi lokal `.card/.btn/.badge` di halaman CCTV dihapus; tampilan
  memakai komponen global dan token `main.css`. Tidak ada perubahan API.

## v2.145.1 — 11 Desember 2026 (CCTV: worker tidak membekukan web, model persisten)

- **Perbaikan penting:** ffprobe, snapshot RTSP, pembacaan frame, dan
  penggabungan berkas besar tidak lagi berjalan di greenlet hub. Dengan
  gunicorn `gevent -w 1`, pekerjaan ini sebelumnya bisa menahan seluruh
  WorkHub (termasuk `/api/health`) sampai puluhan detik/menit. Kini
  dijalankan di thread pool gevent.
- **Model ONNX persisten:** `CCTV_MODEL_PATH` default diarahkan ke
  `/app/data/cctv/models/tiny-yolov3-11.onnx` (volume `data/cctv`), jadi
  model tidak hilang saat image di-rebuild. Pesan galat jelas bila model
  belum disalin.
- **Timeline ekspor benar saat arsip bolong:** durasi output menghitung
  konten yang benar-benar ada; celah antar segmen tidak lagi menggeser
  isi video setelahnya.
- **Batas disk dan retensi:** job ditolak bila sisa disk < 8 GB
  (`CCTV_MIN_FREE_GB`); pembersihan retensi/audit berjalan berkala tiap
  6 jam, bukan hanya saat job baru dibuat.
- Snapshot dan potongan momen ditulis atomik agar dua permintaan paralel
  tidak menyajikan berkas separuh.

## v2.145.0 — 9 Desember 2026 (Peta: layer riwayat kunjungan & filter)

- **Layer riwayat kunjungan** — peta menampilkan kunjungan selesai berkoordinat
  sebagai layer abu-abu yang bisa dinyalakan/dimatikan; rute aktif tetap per
  tanggal.
- **Rentang & filter riwayat** — rentang maks. 31 hari, filter marketing,
  hasil kunjungan, dan pencarian nasabah/alamat/ID; layer disembunyikan saat
  filter driver/nopol aktif.
- **Detail klik informatif** — popup marker menampilkan jadwal, marketing,
  status/hasil, catatan, driver/nopol, check-in tiba/selesai, dan data mentah
  legacy (HASIL/CATAT/JALUR).

## v2.144.0 — 8 Desember 2026 (APP 2.0: kunjungan, kendaraan, peta)

- **Master jalur per cabang** — `route_corridors` + alias untuk menyeragamkan
  data lama (`PERAK`, `Perak`, `perak` → satu koridor); marketing memilih
  jalur saat membuat appointment.
- **Penugasan driver + kendaraan** — chief driver memilih nopol per baris;
  bentrok jadwal driver/kendaraan ditolak `409` dengan menyebut appointment
  yang bertabrakan.
- **Check-in tiba/selesai driver** — `appointment_checkins` menyimpan bukti
  tiba dan selesai beserta GPS; retry bersifat idempoten, check-in driver lain
  ditolak `403`.
- **Peta rute harian (L1)** — peta Leaflet rencana vs aktual per driver/nopol,
  tetap menampilkan titik tanpa koordinat, plus riwayat rute per kendaraan.
- **Arsip APP legacy** — `legacy_app_visits` menyimpan seluruh baris lama apa
  adanya; `scripts/import_legacy_app.py` melakukan dry-run, arsip, lalu impor
  bertahap ke `appointments` dengan `legacy_ref` sebagai kunci idempoten.

## v2.143.0 — 8 Desember 2026 (Fase 2: lint baseline)

- **Python** — `ruff` dengan aturan `E9,F63,F7,F82` dijalankan di CI;
  baseline bersih tanpa `# noqa`.
- **Frontend** — ESLint flat config + `eslint-plugin-vue` dengan
  `no-undef`/`no-unused-vars`; 42 temuan baseline dirapikan tanpa
  mengubah perilaku.
- **CI** — lint berjalan sebelum tes pada job Frontend dan Backend.

## v2.142.0 — 7 Desember 2026 (Fase 1: CI hijau & tooling rilis)

- **CI** — seed DB memakai `--skip-ssl` dan user root service; workflow
  berjalan pada branch `feat/**`, dengan permission read-only, concurrency,
  timeout per job, dan cache pip.
- **Rilis** — `scripts/bump_version.py` menyinkronkan 6 titik stamp mekanis
  dengan satu perintah; isi CHANGELOG tetap ditulis manusia lalu diverifikasi.
- **Sinkron GitHub** — branch kerja dikirim ke GitHub dan PR dibuka; `main`
  disamakan lewat fast-forward tanpa rewrite history.
- **Tes**: tes bump versi dan kontrak workflow CI.

## v2.141.0 — 7 Desember 2026 (Fase 4: Bukti Enterprise)

- **Matriks Akses** (`/access-matrix`, HO) — halaman bukti dokumentasi
  peran × menu × lingkup. Sumbernya konfigurasi eksplisit yang diuji
  terhadap meta rute frontend; backend tetap penentu izin. Filter peran,
  lingkup, pencarian, dan ekspor CSV.
- **Pusat Audit** — Audit Log mendapat filter aktor dan rentang tanggal di
  sisi tampilan, ekspor CSV hanya untuk baris terfilter, serta catatan
  cakupan (7 hari terakhir, maks. 50/cabang) dan retensi 5 tahun.
- **Review Akses** — CSV paket bukti kini memuat tanggal dibuat, review
  terakhir + reviewer, dan ringkasan status sebelum tabel user, sehingga
  file dapat berdiri sendiri sebagai bukti audit.
- **MFA & Keamanan** — panel `/system` menampilkan perubahan kebijakan MFA
  terakhir (dari `activity_logs`) dan badge HO-only. Tidak ada perubahan
  kebijakan/form.
- **Akses HO** — `/access-review`, `/logs`, dan `/access-matrix` ditandai
  `hoAdminOnly`; admin cabang ditolak dan tidak melihat menunya.
- **Tes**: matriks akses vs meta rute, filter/ekspor audit, paket bukti
  review, dan `last_change` MFA. Seluruh suite frontend + tes backend
  terkait hijau.

## v2.140.0 — 7 Desember 2026 (Fase 3B: Audit Log, Dashboard, Pengaturan & Sistem)

- **Audit Log** memakai `FilterBar`, `DataTable`, `StatusBadge`, dan
  `SectionCard`; filter cabang/aksi/peran, reset filter, detail snapshot, dan
  laporan PDF Kit tetap sama. Tabel audit tetap memakai kelas `.tbl-logs`
  sehingga selector lama dan bookmark tidak berubah.
- **Dashboard admin** memakai `SectionCard` untuk panel Pusat, Ringkasan
  Cabang, dan Antrean Kerja; `DataTable` untuk ringkasan cabang & antrean;
  `StatusBadge` untuk status database, status transaksi, dan anomali. Aksi
  (verifikasi, tolak, cairkan, arsip, ekspor) tidak berubah.
- **Pengaturan & Sistem** memakai `SectionCard`, `DataTable`, `StatusBadge`,
  dan `FormField` pada panel cabang, nomor dokumen, retensi, registri
  dokumen, MFA, deploy, versi, identitas, air minum, voucher, dan sheet.
  Navigasi tab mendapat `aria-current`, pesan sukses/gagal mendapat
  `role="status"`/`aria-live`.
- **DataTable** menerima prop `tableClass` dan slot `table-footer` agar
  migrasi bertahap tetap menjaga kelas tabel lama.
- **Tes**: suite Audit Log, Dashboard admin, dan Pengaturan diperluas untuk
  komponen standar, label form terprogram, dan `aria-current`. Seluruh suite
  frontend hijau.

## v2.139.0 — 7 Desember 2026 (Fase 3A: design system & migrasi awal)

- **Token semantik** di `styles/main.css`: warna status (soft), spasi, radius,
  tipografi kecil, dan focus ring; utilitas `.sr-only` untuk pembaca layar.
- **Komponen standar baru**: `StatusBadge` (tone dengan fallback netral),
  `SectionCard` (judul/deskripsi/aksi/footer), `FormField` (label–input
  terhubung, hint, required, error `role="alert"`), `FilterBar` (jumlah hasil
  `aria-live` + reset), dan `DataTable` (loading, error+retry, empty, slot sel,
  paginasi).
- **Review Akses** memakai `FilterBar`, `DataTable`, `StatusBadge`, dan
  `SectionCard`; filter/paginasi/aksi tidak berubah.
- **Manajemen User** memakai komponen yang sama; checkbox bulk, aksi baris,
  dan filter tetap identik. Form user memakai `FormField` sehingga label
  terhubung ke input dan error PIN terbaca pembaca layar.
- **Tes**: 5 suite komponen baru + tes integrasi kedua layar (75 file,
  614+ tes frontend hijau).

## v2.138.0 — 7 Desember 2026 (Fase 2 UX: Pengaturan vs Sistem)

- **Rute baru `/system`.** Kebijakan dan teknis dipisah dari operasional:
  `/settings` kini hanya data master, tarif, integrasi, cabang, identitas, dan
  armada. `/system` memuat MFA, Deploy, Versi, Retensi (ISO), dan Data Demo.
- **Akses `/system`** = Admin Pusat + role IT (read-only pada Deploy/Versi).
  Admin cabang mendapat 403 ramah; menu `Sistem & Tata Kelola` tidak tampil.
- **Tab berbasis URL** `?tab=`. Tab aktif bisa di-bookmark; bookmark lama
  `/settings?tab=mfa` otomatis diarahkan ke `/system?tab=mfa` untuk Admin Pusat.
  Tab tidak dikenal kembali ke tab pertama tanpa error.
- **Identitas vs Versi.** Input Versi dihapus dari panel Identitas operasional;
  versi sistem kini tampil read-only di `/system?tab=versi` (berubah lewat
  rilis, bukan form).
- **Guard backend** untuk panel sistem: `/api/demo/*` dan
  `/api/admin/documents` kini HO-only; `/api/admin/deploy-status` menerima
  Admin Pusat dan IT, menolak admin cabang. Tes guard baru:
  `tests/test_admin_system_guards.py`.
- **Tes**: matriks tab/scope frontend (operasional, sistem HO, IT read-only,
  redirect bookmark, fallback tab) dan guard backend 9 tes.

## v2.137.0 — 7 Desember 2026 (Fase 1 UX administrasi)

- **Banner lingkup peran.** Satu banner tiga keadaan: Admin Pusat tanpa konteks
  cabang ("akses semua cabang"), Admin Pusat yang sedang membuka cabang
  (peringatan lama, aksi tercatat atas nama cabang), dan Admin Cabang ("hanya
  data cabang ini"). Tidak ada lagi dua banner yang saling bertentangan.
- **Beranda tugas administrasi.** Dashboard admin menampilkan kartu Kelola User,
  Pengaturan, Review Akses, dan Audit Log. Menu lintas cabang hanya muncul untuk
  Admin Pusat; chip lingkup "Admin Pusat"/"Admin Cabang" tampil di header.
- **Nama menu berbasis tugas.** "Kendaraan & Pengaturan" menjadi "Data Master &
  Kendaraan"; "Access Review" menjadi "Review Akses" (judul halaman ikut
  diselaraskan). Path rute tidak berubah sehingga bookmark lama tetap aman.
- **Label versi internal dihapus** dari panel operasional Pengaturan (v2.41,
  v2.42, v2.112.0). Versi sistem tetap tersedia di Identitas sampai pemisahan
  `/settings` vs `/system` pada Fase 2.
- **Baseline Fase 0**: tes matriks visibilitas menu untuk Admin Pusat, admin
  cabang, dan IT; skrip uji kegunaan 5 tugas di
  `docs/internal/admin-usability-baseline.md`.

## v2.136.4 — 7 Desember 2026 (perbaikan regresi pendaftaran MFA)

- **Kritis — pendaftaran MFA 500 karena lebar kolom.** Hash kode pemulihan v2
  berukuran 67 karakter (`v2$` + 64 hex), sedangkan tabel
  `mfa_recovery_codes.code_hash` masih `CHAR(64)` warisan v1. Setiap
  `enroll/confirm`, rotasi dari Profil, dan regenerasi kode gagal dengan
  `DataError 1406: Data too long`, lalu dibalas 500. Skema kini
  `VARCHAR(128)` dan migrasi `ALTER TABLE ... MODIFY` berjalan idempoten saat
  startup untuk tabel lama. Tes skema menahan agar hash tidak lagi melebihi
  kolom.
- **Error MFA tidak lagi hilang dari log.** Kegagalan simpan/verifikasi MFA
  sebelumnya hanya `print()` (stdout worker ter-buffer) sehingga tidak muncul
  di `docker logs`. Semua jalur kini memakai `logger.exception` sehingga
  traceback dan pesan asli tercatat.
- Tidak ada perubahan format kode pemulihan; kode v1 tetap valid.

## v2.136.3 — 7 Desember 2026 (hardening MFA + scraper)

- **Kritis — MFA bypass ditutup.** `enroll/start` dan `enroll/confirm` kini
  menolak sesi pending mode `verify`. Sebelumnya siapa pun yang tahu
  username + PIN bisa mendaftarkan authenticator baru, menimpa rahasia lama,
  dan mendapat sesi penuh tanpa TOTP lama. `enroll/confirm` juga menolak bila
  akun sudah terdaftar (defense-in-depth).
- **Kritis — isolasi cabang untuk admin MFA.** `GET/PUT
  /api/security/mfa/settings` dan `POST /api/security/mfa/users/<u>/reset`
  kini hanya untuk Admin Pusat (`is_ho_admin`). Admin cabang tidak bisa lagi
  mematikan kebijakan MFA global atau mereset MFA Admin Pusat.
- Rotasi authenticator dari Profil Saya wajib kode TOTP lama (bukan hanya
  step-up PIN); UI menambahkan tombol "Ganti perangkat authenticator".
- Kode pemulihan naik ke 80-bit, di-hash HMAC-SHA256 dengan kunci server
  (format `v2$…`); kode lama tetap valid. Rahasia TOTP baru memakai
  AES-256-GCM; blob lama tetap dibaca.
- Anti-replay TOTP memakai `UPDATE ... WHERE mfa_last_step < %s` sehingga dua
  request paralel dengan kode sama tidak bisa dua-duanya lolos.
- Scraper — featured image tidak lagi hilang. Sejak Desember 2026 seluruh
  `og:image` newsmaker.id menunjuk host `portalnews.newsmaker.id` yang
  NXDOMAIN, sehingga unggahan gagal pada percobaan pertama dan artikel terbit
  tanpa hero. `WpClient.upload_image` kini mencoba URL asli lalu proxy image
  optimizer Next.js `newsmaker.id/_next/image?url=…`; nama berkas diturunkan
  dari Content-Type (bukan URL) sehingga `.jfif`/`%20` tidak ditolak
  WordPress. Pipeline upload juga mencoba gambar pertama di konten sebagai
  kandidat cadangan dan mencatat alasan bila semua gagal.
- Ringkasan auto-scrape menampilkan jumlah gambar yang dilewati (tidak lagi
  terlihat "0 errors" padahal ada featured image gagal).
- Kebijakan MFA yang gagal dibaca kini menulis `[mfa][ALERT]` (tetap
  fail-open demi ketersediaan login) agar bisa dipantau.
- Guard versi: titik stamp `pdf_generator`, `identity.js`, dan `sw.js` yang
  tertinggal di v2.136.1 diselaraskan.

---

## v2.136.2 — 7 Desember 2026 (MFA: sesi pendaftaran tidak lagi tertimpa)

- Perbaikan: sesi pending MFA tidak lagi `permanent`. Sebelumnya Flask
  mengirim ulang cookie sesi pada **setiap** response, sehingga request yang
  dikirim sebelum `/api/auth/mfa/enroll/start` (mis. `/api/auth/me` atau aset
  service worker) bisa menimpa cookie yang baru berisi rahasia QR — pengguna
  melihat "Sesi pendaftaran tidak ditemukan" saat konfirmasi, kadang berganti
  "Kode salah". Sesi penuh setelah MFA tetap `permanent` (12 jam).
- Test regresi: login wajib MFA tidak menandai sesi `permanent`, dan GET biasa
  selama pending tidak mengirim ulang cookie sesi.

## v2.136.1 — 1 Desember 2026 (CCTV: akses it_sby dan verifikasi hidup)

- Perbaikan akses: `it_sby` kembali bisa membuka halaman CCTV. Aturan
  `hoAdminOnly` kini hanya menolak Admin Cabang, bukan semua peran non-admin.
- Unduhan arsip berhenti tepat di jumlah frame yang diharapkan; DVR yang
  mengirim penanda kosong atau terus meneteskan data setelah file selesai
  tidak lagi membuat job menggantung.
- Analisis perubahan area memakai baseline yang diperbarui sehingga satu
  perubahan tidak memicu momen di setiap bingkai. Foto sebelum/sesudah
  disimpan, ditampilkan di UI, dan thumbnail tak terpakai dibersihkan.
- Inferensi ONNX berjalan di thread pool gevent agar request lain tetap
  responsif; ffmpeg diberi batas waktu dan ikut berhenti saat job dibatalkan.
- Saat batas inferensi tercapai, pesan job menyebut "analisis dipersingkat".
  Job yang masih berjalan harus dibatalkan sebelum bisa dihapus.
- Audit 90 hari dibersihkan di dalam lock yang sama dengan penulisannya.

---

## v2.136.0 — 1 Desember 2026 (CCTV Surabaya: unduh MP4 dan cari objek)

- Modul CCTV untuk `it_sby` dan Admin Pusat (HO): pilih DVR dan kanal,
  tentukan rentang waktu maksimal 60 menit, lalu unduh MP4 resolusi sumber
  atau cari objek di zona tertentu.
- Deteksi objek memakai gerbang gerakan + Tiny YOLOv3 ONNX (Apache-2.0) di
  CPU, dengan filter orang, kendaraan, dan perubahan area (barang
  hilang/bertambah). Maksimal 3 zona per job.
- Hasil disimpan di volume host `/srv/bpf-workhub/data/cctv` (retensi 7 hari,
  kuota lunak 50 GB, audit 90 hari). Kredensial DVR hanya dari `.env`.
- Satu job berat berjalan sekaligus; progres dan pembatalan tersedia di UI.

---

## v2.135.19 — 28 November 2026 (Daftar artikel kembali menyertakan featured media)

- Perbaikan: parameter `_fields` pada daftar artikel ternyata membuang
  `_embedded`, sehingga tiap artikel memicu satu permintaan media tambahan
  (≈9.700 permintaan per pemindaian penuh) dan memicu pembatasan laju host.
  Parameter itu dihapus; `_embed=wp:featuredmedia` kembali bekerja.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## v2.135.18 — 27 November 2026 (Jeda permintaan agar host tidak membatasi laju)

- Opsi `--delay` (default 0,5 detik) mengatur jeda antar halaman dan antar
  penulisan, sehingga pembersihan tidak memicu pembatasan laju hosting.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## v2.135.17 — 27 November 2026 (Pembersihan artikel bertahap dan bisa dilanjutkan)

- Skrip pembersih gambar dobel kini mengambil halaman lebih kecil (50
  artikel) dengan field seperlunya, sehingga host tidak kelebihan beban.
- Opsi baru `--min-id` dan `--max-id` untuk membagi pembersihan besar
  menjadi beberapa putaran yang bisa dilanjutkan tanpa memproses ulang.
- Nama berkas cadangan kini unik per proses, jadi dua proses paralel tidak
  saling menimpa.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## v2.135.16 — 27 November 2026 (Pembersih artikel tahan gangguan jaringan)

- Skrip pembersih gambar dobel kini mencoba ulang saat hosting membalas
  HTTP 429/5xx sesaat (pernah terjadi 507) dan melewati satu artikel yang
  gagal karena DNS/timeout, tanpa menghentikan seluruh pembersihan.
- Tidak ada perubahan pada kode aplikasi, skema DB, alur portal, atau PDF.

## v2.135.15 — 27 November 2026 (Pembersih gambar lama + tautan sumber yang valid)

- Pembersih gambar dobel kini mengenali format paling lama: tag `<img>`
  telanjang di awal konten. Sebelumnya hanya blok `<figure>`/Gutenberg yang
  terdeteksi, sehingga beberapa artikel lama masih menyimpan gambar featured
  di dalam konten.
- Tautan otoritas tidak lagi disisipkan di dalam tautan yang sudah ada.
  Baris "Sumber: Newsmaker.id" bisa menghasilkan `<a>` bersarang yang tidak
  valid; kini hanya teks di luar tautan yang ditautkan.
- Tidak ada perubahan skema DB, alur portal, atau cakupan PDF.

## v2.135.14 — 27 November 2026 (Artikel lebih rapi: satu gambar, meta SEO, tautan internal)

- Artikel hasil scraper tidak lagi menampilkan gambar yang sama dua kali.
  Gambar sumber hanya dipasang sebagai *featured image*; blok gambar di
  awal konten dihapus. Tema yang menampilkan featured image (Newsup dan
  turunannya) kini menampilkan satu gambar saja.
- Meta Rank Math benar-benar tersimpan lewat endpoint plugin Rank Math
  (REST post meta biasa mengabaikannya): fokus keyword dari judul dan meta
  description ringkas maksimal 155 karakter. Tanda `$` pada angka seperti
  `US$3.641` dirapikan menjadi `USD 3.641` agar tidak hilang saat diproses.
- Setiap artikel baru mendapat hingga dua tautan kontekstual ke artikel
  lain di situs yang sama. Tautan hanya disisipkan di paragraf badan,
  tidak di header, CTA, disclaimer, atau tautan yang sudah ada.
- Artikel tanpa subjudul tetap mendapat satu H2 "Detail Perkembangan"
  agar struktur bacaan lebih jelas.
- Skrip pemeliharaan baru (dry-run default, cadangan saat menulis):
  `cleanup_duplicate_featured_images.py` dan `optimize_existing_posts.py`.
- Tidak ada perubahan skema DB, alur portal, atau cakupan PDF.

## v2.135.13 — 27 November 2026 (Tanggal tahap portal dalam bahasa Indonesia)

- Waktu penyelesaian tahap di portal tidak lagi tampil sebagai
  "Wed, 25 Nov 2026 19:28:30 GMT". Backend kini mengirim tanggal ISO dan
  halaman menampilkannya sebagai "25 November 2026, 19.28".
- Berlaku untuk ringkasan kartu dan keterangan "Lihat keterangan"; tidak
  mengubah status, alur, token, atau skema DB.

## v2.135.12 — 27 November 2026 (Info riwayat cabang lain di portal)

- Setelah NIK dicocokkan lewat tautan portal cabang, pelamar melihat satu
  catatan tenang bila datanya pernah tercatat di cabang lain: nama cabang,
  jumlah cabang, dan tanggal pertama tercatat.
- Catatan bersifat informasi saja. Empat tahap tetap dapat dibuka dan
  dilanjutkan seperti biasa; tidak ada tahap yang dikunci.
- Riwayat hanya dihitung bila token portal cabang sah. Tanpa token atau
  token palsu, lookup tetap menjawab seperti sebelumnya tanpa info riwayat.
- Respons hanya memuat nama tampilan cabang dan tanggal; NIK, `case_id`, dan
  kode cabang tidak pernah dikirim ke halaman publik.
- Data lama tanpa baris kasus tetap terbaca dari CV Online/FirstWork.

## v2.135.11 — 26 November 2026 (Stamp versi PDF kembali seragam)

- Audit rilis menemukan `system_config` master dan kolom
  `branches.system_version` masih di v2.135.4, sehingga footer PDF
  menampilkan versi lama walau kode sudah baru.
- Startup kini menyinkronkan kedua stamp itu ke versi kode lewat
  `sync_version_stamps()`; DB cabang tetap memakai `write_branch_identity()`.
- Idempoten dan best-effort: kegagalan DB tidak menggagalkan startup.
- Tidak ada perubahan tampilan portal maupun isi kartu.

## v2.135.10 — 26 November 2026 (Kartu First Work selaras portal)

- Kartu BPF First Work menampilkan blok **Status Rekrutmen**: empat simpul
  (CV Online, Training, TKD, First Work) dengan garis penghubung dan status
  satu kata **Selesai / Berikutnya / Belum**.
- Simpul selesai memakai ✓ hijau; ruas garis setelahnya hijau redup. Simpul
  berikutnya memakai aksen merah, sama dengan portal.
- Ringkasan diambil dari kasus rekrutmen dan dibatasi ke cabang kartu,
  sehingga capaian cabang lain tidak ikut tercetak.
- Tanpa kasus rekrutmen, kartu tetap dicetak seperti biasa (tanpa blok).
- NIK lengkap, nomor HP, dan token tetap tidak muncul di PDF.
- Hanya kartu First Work yang berubah; laporan pelamar lama tidak diubah.

## v2.135.9 — 26 November 2026 (Empat tahap portal seragam)

- Empat tahap memakai satu anatomi: simpul, judul + badge, baris status,
  aksi di kanan, dan kaki keterangan yang sama.
- Garis timeline menyambung simpul 1–4; ruas setelah tahap selesai berwarna
  hijau redup.
- Badge satu kata: **Selesai**, **Berikutnya**, **Belum**, **Terkunci**.
  Centang hanya di simpul.
- Header menampilkan “N dari 4 tahap selesai” setelah NIK dikenal.
- Aksi seragam “Buka →” untuk semua tahap; “Lihat keterangan” selalu di kaki
  kartu sehingga tidak pernah ikut bernavigasi.
- Alur, token, backend, dan aturan tahap tidak berubah.

## v2.135.8 — 26 November 2026 (Tampilan portal rekrutmen)

- Portal rekrutmen memakai tampilan resmi PT Bestprofit Futures: logo dan nama
  perusahaan, latar terang, warna navy tenang, serta aksen merah tipis pada
  langkah berikutnya.
- Empat tahap tampil sebagai daftar vertikal; status selesai, terkunci, dan
  berikutnya mudah dibedakan.
- Nama tetap disamarkan; NIK lengkap, cabang, dan token tidak pernah
  ditampilkan.
- Alur, token, dan aturan tahap tidak berubah.

## v2.135.7 — 26 November 2026 (Form FirstWork dari portal)

- Kartu **FirstWork Absensi** di portal rekrutmen kini bisa dibuka langsung.
  Sebelumnya form menolak tautan karena portal membawa token CV Online,
  sedangkan FirstWork hanya menerima tokennya sendiri.
- Server mengenali cabang dari token portal yang sah, sehingga tautan satu
  cabang tetap membuka cabang yang benar tanpa parameter tambahan.
- Token cabang lain dan token asing tetap ditolak; isolasi cabang tidak
  dilonggarkan.

## v2.135.6 — 26 November 2026 (Isolasi cabang rekrutmen)

- Token portal satu cabang tidak lagi bisa membaca atau menulis data kasus
  cabang lain. NIK yang tidak terikat ke cabang token diperlakukan sama
  seperti NIK tidak ditemukan, sehingga identitas cabang tidak bocor.
- Absensi training dan sesi TKD kini memeriksa kecocokan cabang kasus
  (cabang asal, riwayat, atau langkah) sebelum menyimpan bukti.
- Staff non-HO hanya melihat kasus yang terikat ke cabangnya; Admin Pusat
  tetap melihat seluruh cabang.
- Pengecualian langkah rekrutmen ikut dibatasi ke cabang staff, dan status
  langkah cabang lain tidak lagi terbaca lewat kode galat.
- Perbaikan ini menutup celah lintas cabang; tidak ada perubahan skema
  database maupun data historis.

## v2.135.5 — 26 November 2026 (Pemeriksaan cukup NIK)

- Portal rekrutmen, absensi training, dan buka TKD kini cukup memakai NIK
  16 digit. Tanggal lahir tidak lagi diminta pada alur pemeriksaan karena
  sudah terenkode di NIK dan tidak menambah keamanan.
- Tanggal lahir tetap dikumpulkan sebagai data diri di CV Online dan
  FirstWork; skema database tidak berubah.
- Copy bahasa Indonesia dirapikan agar lebih ramah: pesan NIK tidak ditemukan,
  tautan tidak berlaku, pernyataan absensi, dan ajakan mengisi CV Online.
- Hitungan soal TKD diselaraskan: intro menyebut "21 soal (20 dinilai)",
  sama dengan "Soal 1 dari 21" saat ujian berlangsung.
- Rate limit, penyamaran NIK, token cabang, dan larangan membocorkan kunci
  jawaban tetap dipertahankan.

## v2.135.4 — 26 November 2026 (Portal rekrutmen ramah HP)

- Kartu tahap jadi ringkas: badge status, ringkasan satu baris, dan tombol
  native `Lihat keterangan` untuk pesan humanis lengkap. Urutan kartu tetap
  CV → Training → TKD → FirstWork.
- Header dipadatkan, tombol/input minimal 44 px, satu kolom di layar < 640 px,
  serta padding bawah mengikuti safe-area HP.
- Kartu selesai tetap redup, tanpa tautan, dan tidak menampilkan ajakan
  "Buka langkah"; kartu langkah berikutnya diberi border biru tipis.

## v2.135.3 — 26 November 2026 (Perbaikan status tahap portal)

- Perbaikan bug pada `portal_summary`: baris `recruitment_steps` difilter ulang
  di Python berdasarkan `case_id` yang tidak ikut di-SELECT, sehingga semua
  tahap tampil `BELUM` di produksi. Filter gugur; `WHERE case_id=%s` yang jadi
  satu-satunya pembatas.
- Tes kini memakai baris langkah tanpa `case_id`, meniru hasil SELECT asli,
  supaya bug ini tidak terulang.

## v2.135.2 — 26 November 2026 (Portal rekrutmen: status tahap)

- `GET /api/recruitment/lookup` tetap satu kali cek NIK+DOB+token cabang,
  kini mengembalikan status CV/Training/TKD/FirstWork dari `recruitment_steps`,
  waktu selesai, `nama_masked`, dan `next_action`. Kunci lama dipertahankan.
- Kartu tahap selesai ditandai `✓ Selesai · waktu · tidak perlu diulang`,
  tampil redup, dan tidak bisa dibuka atau diisi ulang dari portal. Tahap
  yang belum selesai memuat pesan konfirmasi singkat dan tetap bisa diisi.
- Tambah pesan konfirmasi humanis untuk tiap kondisi: data cocok, NIK belum
  dikenal, tanggal lahir tidak cocok, tautan cabang mati, dan batas cek.

## v2.135.1 — 26 November 2026 (Absensi training: H1/H2 di DB cabang)

- **Rollback 26 Nov:** kode dikembalikan ke titik ini dari v2.136.0 sesuai
  permintaan — menu Rekrutmen kembali dengan enam tab utuh (Pelamar, Kasus,
  CV Online, FirstWork, TKD, Tautan). Skema aditif dan data hasil Rilis C/D di
  database sengaja dibiarkan, tidak dihapus.
- Perbaikan hasil audit setelah uji langsung di NAS: bila data Pelamar sebuah
  cabang disimpan di database cabang (bukan master), absensi training kini
  mencari dan menulis H1/H2 ke database cabang itu. Sebelumnya pencarian
  selalu ke master, sehingga cabang non-SBY tidak akan pernah terhubung.
- Bila penulisan ke database cabang gagal, bukti absensi tetap tersimpan dan
  ditandai “belum terhubung ke Pelamar” — tidak ada klaim palsu bahwa H1/H2
  sudah terisi.
- Tidak ada perubahan pada alur peserta: NIK + tanggal lahir, pilih hari,
  konfirmasi.

## v2.135.0 — 25 November 2026 (Absensi training portal, 2 hari)

- Portal rekrutmen kini punya langkah **Training Absensi** yang benar-benar
  aktif. Peserta cukup memasukkan NIK dan tanggal lahir, memilih **Hari 1**
  atau **Hari 2**, lalu menandai kehadiran — tanpa PIN dan tanpa unggah
  berkas.
- **Hari 2 terkunci** sampai Hari 1 tercatat. Penjagaan ada di server, jadi
  tidak bisa dilewati dari browser.
- Setiap absensi disimpan sebagai bukti di tabel `training_attendance`
  (satu baris per orang, per cabang, per hari). Langkah `TRAINING` pada kasus
  berubah menjadi `PENDING` setelah Hari 1 dan `SELESAI` setelah Hari 2.
- Bila nama dan nomor HP peserta sama persis dengan data Pelamar milik
  receptionist, kehadiran otomatis mengisi kolom **H1/H2** di dashboard
  Pelamar. Bila belum ada yang cocok, absensi tetap tercatat dan ditandai
  “belum terhubung ke Pelamar”.
- Detail kasus di hub menampilkan Hari 1/Hari 2 beserta waktu dan status
  tautannya. Tidak ada NIK penuh yang dikirim ke browser.
- Cabang selalu diambil dari token portal; token tidak valid atau nonaktif
  ditolak, dan percobaan berulang dibatasi per IP.

---

## v2.134.0 — 25 November 2026 (Hub rekrutmen dan TKD online)

- Satu menu **Rekrutmen** berisi tab `pelamar | kasus | cv | firstwork | tkd |
  tautan`. Route lama tetap hidup sebagai redirect/guard, jadi bookmark dan
  tautan yang sudah dibagikan tidak putus.
- Satu link portal per cabang `/app/recruitment-portal?token=…`. Tab **Tautan**
  menampilkan satu link dan QR per cabang; link CV/FirstWork tidak lagi
  dibagikan terpisah.
- **TKD online**: bank soal berisi 30 soal bernilai + 1 soal motivasi (seed
  sebagai draft), ujian menampilkan 20 soal + 1 motivasi dengan waktu 25 menit
  dan ambang lulus 70. Kuota `REGULASI 7 · PERUSAHAAN 4 · PRODUK 6 · HITUNG 3`,
  tier modal $30k/$50k/$100k.
- Maksimal **2 percobaan**. Skor resmi otomatis memakai nilai tertinggi;
  koreksi manual Traineer selalu menang. Pelamar bisa melihat skor lagi dengan
  NIK + tanggal lahir.
- Penilaian dilakukan di server: kunci jawaban tidak pernah dikirim ke browser.
  Setiap attempt menyimpan snapshot soal, opsi, kunci, dan poin; attempt yang
  kedaluwarsa difinalisasi saat dibuka kembali (lazy).
- Staff mendapat tab bank soal (CRUD, impor, ekspor), tab hasil dengan detail
  dan koreksi skor, serta pengaturan khusus admin plus indikator kesiapan bank.
- **Deploy**: `tkd_settings.active=0` saat rilis — TKD tetap tertutup. Bank
  soal di-seed sebagai draft dan wajib di-review/diaktifkan sebelum ujian
  dibuka.

---

## v2.133.1 — 24 November 2026 (Paritas & rekonsiliasi rekrutmen)

- FirstWork: 13 field demografi dari unitedw kini tersedia di form publik,
  review, dan ekspor; data lama tetap bisa dibaca (kolom nullable).
- ID FP / ID BPF baru memakai prefix cabang (12 kode: EI, EA, EB, EC, ED, EF,
  EG, EH, EJ, EK, EL, EM) dengan counter per cabang; nomor lama tidak diubah.
- Kartu BPF FirstWork: PDF dengan kop resmi, NIK 4 digit terakhir, QR
  `BPF-FW:<registration_no>`, dan 13 field demografi.
- Import 226 pengajuan unitedw (13–24 Nov) dengan kunci alami idempoten;
  3 NIK ganda digabung dengan `merged_from`, 9 email ganda ditandai.
- Backfill 1.738 kasus lama tanpa mengubah `first_work_submissions`.
- Training & TKD bisa dicatat lewat evidence generik (tanggal, catatan),
  langkah dibuat otomatis bila belum ada.

---

## v2.133.0 — 24 November 2026 (Fondasi kasus rekrutmen lintas cabang)

- WorkHub menjadi rumah alur rekrutmen: portal **satu tautan per cabang**,
  NIK sebagai kunci identitas global, dan 4 langkah (CV, Training, TKD,
  FirstWork) yang boleh selesai tidak berurutan.
- Tabel `recruitment_cases`, `recruitment_steps`, `case_branch_history` di DB
  master; perpindahan cabang hanya tercatat, tidak memblokir proses.
- CV Online sekarang mewajibkan NIK 16 digit; lookup publik NIK mengembalikan
  hanya `known`/`can_continue` (tanpa cabang/tahap, `no-store`, rate limit).
- Submit CV/FirstWork mengisi kasus & langkah dalam transaksi yang sama.
- Petugas Traineer/GA HR/Admin dapat menandai pengecualian langkah per orang
  dengan alasan, melihat dashboard kasus, dan riwayat cabang.
- Belum termasuk Rilis B: 13 field demografi, kode cabang ID FP/BPF, cetak
  kartu, impor 226 data unitedw, dan backfill 1.738 data lama.

---

## v2.132.0 — 23 November 2026 (Driver mengajukan ganti kendaraan)

- **Profil & Kendaraan di header driver.** Blok nama + nopol kini membuka panel
  yang menampilkan kendaraan aktif, daftar **kendaraan kosong**, daftar
  **kendaraan yang sudah ada driver**, pengajuan saya, dan kartu serah terima.
  Tidak ada tab navigasi baru — empat tab bawah tetap.
- **Dua jenis pengajuan:** `move` (pindah ke kendaraan kosong; nopol lama masuk
  pool) dan `exchange` (tukar dua arah dengan rekan satu cabang). Wajib
  kategori + alasan minimal 10 karakter.
- **GA tetap pemutus.** Approve/reject hanya role `ga`/`admin`; finance hanya
  baca. Approve berjalan dalam satu transaksi: tutup assignment lama, buat
  assignment baru, sinkronkan `drivers.nopol/vehicle_type/bbm_type`, dan tulis
  dua baris `assignment_swaps` ber-`request_id`.
- **Bukti serah terima wajib.** Masing-masing penerima mengirim odometer + foto
  kendaraan yang diterima; `exchange` butuh dua kiriman, `move` satu. Tombol
  konfirmasi biasa diblokir (`handover_required`) selama bukti belum lengkap.
- **Pengajuan berantai aman.** Pengajuan `approved` yang belum selesai ditutup
  `superseded` setelah GA mencentang peringatan; guard konfirmasi otomatis
  melepas kunci bila assignment sudah berubah.
- **Alur GA lama ikut dikunci.** `create`/`swap`/`release` memakai transaksi,
  `SELECT ... FOR UPDATE`, menutup pengajuan yang tersentuh, dan memeriksa
  invarian satu kendaraan aktif per driver sebelum commit.
- Tabel baru `assignment_swap_requests` + kolom `assignment_swaps.request_id`
  (aditif & idempoten; dibuat di master dan semua cabang saat startup).
- **Header driver ikut assignment aktif.** `/api/driver/me` kini membaca
  `vehicle_assignments.is_current = 1` lebih dulu, sehingga nopol di header
  tidak lagi basi terhadap cache `drivers.nopol` (kasus DRIVERSBY_ABIEM:
  `L 1415 CBI` → `B 1126 DFC`).
- **Seed `vehicle_bbm_allowed` yang diam-diam gagal diperbaiki.** Tabel
  `bbm_types` memakai kolom `name`, tetapi seed memilih `b.bbm_type` → error
  1054 setiap tabel kosong (cabang baru / pasca-restore) dan tabel tetap
  kosong. Seed kini memakai `b.name`; cabang tanpa `bbm_types`/`vehicles`
  tetap kosong secara wajar.
- Verifikasi: 55 tes backend baru (termasuk DB scratch), 13 tes frontend baru;
  pytest penuh 1591 lulus (6 skip), vitest 442 lulus, stamp 7 titik + DB
  konsisten, skema master sesuai `init.sql`, smoke Rekap Pengeluaran lulus.
  Smoke PDF BBM tidak dapat lulus pada dataset ini: seluruh 12 skema berisi
  **0 baris `transactions`**, sehingga cek "tx is_reported=TRUE" dan rekap PDF
  berbasis data tidak punya subjek; jalur render tetap tercakup pytest
  (`tests/test_pdf_compact.py`, `tests/test_water.py`).

---

## v2.131.6 — 23 November 2026 (Drift skema semua cabang + self-heal kolom)

- `scripts/check_schema_drift.py` kini memeriksa **setiap DB cabang aktif**,
  bukan hanya master: tabel, kolom, dan unique constraint dilaporkan dengan
  kode cabang. CI yang tidak punya baris `branches` tetap aman (dilewati).
- `ensure_anti_fraud_schema` menambal 5 kolom alamat GPS
  (`gps_kelurahan`…`gps_kode_pos`) yang dipakai INSERT klaim driver;
  `ensure_overtime_schema` menambal `overtime_driver.display_id` & `source`.
  DB cabang lama (MALANG) belum punya kolom-kolom itu sehingga klaim/PDF
  berisiko gagal "Unknown column". Startup menambal otomatis (idempoten).
- Verifikasi: `check_schema_drift.py` menemukan 7 kolom hilang di MLG sebelum
  perbaikan, lalu ✅ 0 drift untuk master + 11 cabang setelah restart.

---

## v2.131.5 — 23 November 2026 (Skema kendaraan selaras produksi)

- `init.sql` tidak lagi menuntut `vehicles.vehicle_type` UNIQUE. Produksi
  menyimpan **satu baris per nopol** (banyak AVANZA), sehingga fresh install
  gagal saat menambah kendaraan kedua bertipe sama dan FK ke
  `vehicles(vehicle_type)` mustahil.
- Hapus FK `vehicle_bbm_allowed.vehicle_type` dan `transactions.vehicle_type`
  ke `vehicles(vehicle_type)`; FK ke `bbm_types(name)` tetap dipertahankan.
- `scripts/check_schema_drift.py` kini ikut membandingkan unique constraint
  (PK/UNIQUE) terhadap `init.sql`, bukan hanya tabel & kolom — drift yang
  memicu insiden BBM 20 Nov bisa tertangkap sebelum rilis. Prefix index
  (`address(255)`) dan nama index berbeda tetap dianggap sama.
- Verifikasi: fresh install di DB scratch menerima 2 kendaraan AVANZA;
  drift checker produksi ✅ 45 tabel; pytest + vitest + smoke lulus.

---

## v2.131.4 — 23 November 2026 (Pulihkan klaim BBM SBY/MALANG)

- Insiden produksi: tabel `vehicle_bbm_allowed` hilang dari DB master
  (DB untuk cabang SBY & MALANG) saat rekonsiliasi 20 Nov. Akibatnya
  `validate_bbm_for_vehicle` menolak **semua** klaim BBM driver dengan 400
  "Table ... doesn't exist"; tidak ada transaksi 21–23 Nov.
- Tabel dipulihkan di master dengan struktur yang sama seperti DB cabang
  (tanpa foreign key, karena `vehicles.vehicle_type` di master tidak unik)
  dan diisi 4 kombinasi standar (AVANZA/INNOVA × PERTALITE/PERTAMAX).
- `modules/vehicle_bbm_schema.py`: ensure idempoten saat startup untuk master
  dan seluruh cabang; `validate_bbm_for_vehicle` membuat ulang tabel sekali
  bila error 1146 lalu mengulang query.
- `scripts/overall_check.sh`: cek drift skema master terhadap `init.sql`
  supaya tabel hilang tertangkap sebelum rilis.
- `check_version_stamps.py --with-db` kini membandingkan stamp DB dengan
  versi kode; sebelumnya DB tertinggal tetap dilaporkan ✅ asal seragam.
- Verifikasi: 8 driver aktif SBY valid; pytest + vitest + smoke lulus;
  drift checker ✅ (45 tabel).
- Rilis B (optimasi lanjutan): QR verifikasi pada PDF resmi service
  (`qrcode[pil]==8.2`, payload `BPF-SERVICE:<id>:<sha256>`), perbaikan
  nilai form yang terkliping, dan lazy-load `chart.js` pada Analytics
  (chunk 215 → 13 kB; halaman driver tidak ikut memuatnya).

---

## v2.131.3 — 23 November 2026 (Optimasi CI, E2E & alur harian)

- CI: `scripts/check_schema_drift.py` + seed `init.sql` sebelum `Run tests`;
  job E2E Playwright untuk 3 alur kritis (driver service, GA review+PDF,
  Finance lihat klaim siap bayar) dengan guard anti-produksi.
- GA: filter status/tanggal/pencarian dan bulk review pada Catatan Service
  (maks. 50 ID, all-or-nothing, audit via `activity_logs`).
- Finance: notifikasi realtime `new_finance_task` saat klaim disetujui GA;
  store realtime kini berlangganan event tersebut dan `new_service_report`.
- Driver: riwayat 5 feedback km/L terakhir di bawah kartu feedback BBM,
  dengan pembatasan kepemilikan nopol (anti-IDOR).
- Perbaikan audit service: `activity_logs.transaction_id = NULL` agar tidak
  melanggar FK ke `transactions`.

---

## v2.131.2 — 23 November 2026 (Seragamkan tab Service)

- `ServiceTab.vue` — tampilan diselaraskan dengan tab BBM/Trip/OT: field
  tanpa kartu abu, label + input polos, tombol full-width, riwayat tetap
  memakai kartu. ID `svc-km` ditambahkan untuk kemudahan uji/aksesibilitas.
- Generator panduan ditambah screenshot modal detail klaim GA dan detail
  air minum Finance; penomoran gambar dirapikan.

---

## v2.131.1 — 23 November 2026 (KM manual & keluhan bernomor)

- PWA driver: **KM Kendaraan** tidak lagi dipaksa dari profil. Field tetap
  di-prefill dari ODO terakhir sebagai referensi, tetapi wajib dikonfirmasi /
  diisi manual dan harus > 0 sebelum bisa dikirim.
- Catatan keluhan kini berupa **daftar bernomor** yang bisa ditambah
  (maks. 10 poin) dan dikurangi. Backend menyimpannya sebagai teks
  `1. … / 2. …`, sehingga tampil rapi di riwayat driver, panel GA, dan PDF resmi.
- Kompatibel dengan klien lama yang masih mengirim `keluhan` sebagai string.

---

## v2.131.0 — 23 November 2026 (Tab Service driver & feedback BBM)

- PWA driver: tab **Rapor** diganti **Service**. Driver mengisi form
  "Catatan Tambahan Service Mobil" (nama driver, nopol, jenis mobil, KM,
  catatan keluhan) sesuai contoh formulir Word GA; data terkirim langsung
  ke antrean GA lewat `/api/driver/service`.
- GA: panel baru di Dashboard GA untuk melihat, menyelesaikan/menolak, dan
  mencetak **PDF dokumen resmi** (`DriverServicePDF`, kop perusahaan +
  kolom tanda tangan Driver & GA).
- Feedback km/L (dulu tab Rapor) kini muncul otomatis sebagai kartu setelah
  driver berhasil mengirim laporan BBM.
- Tabel baru `driver_service_reports` (idempoten, dibuat saat startup).

---

## v2.130.1 — 20 November 2026 (Deteksi OTP agen Subsidi Tepat)

- `agent/subsiditepat/scripts/otp_supervisor.mjs` — `logTail` tidak lagi
  memotong log di penanda `Browser TETAP hidup`. `login.mjs` menulis
  `STATUS: OTP_SENT` **sebelum** penanda itu, sehingga supervisor sebelumnya
  tidak pernah mendeteksi OTP terkirim dan state nyangkut di `starting` lalu
  `error` (padahal email sudah dikirim). Kini ekor log dibaca apa adanya;
  `session.txt` tetap menjadi gerbang bahwa sesi login aktif.
- Tidak ada perubahan skema/data aplikasi.

---

## v2.130.0 — 20 November 2026 (Laporan BBM tiga kanal, top-up km/L, 4 tab driver)

Laporan finance, pembacaan ODO, dan struktur PWA driver diperbaiki agar cocok
dengan data asli grup WhatsApp (72 transaksi, 4–19 Nov 2026).

**Laporan pengeluaran — tiga kanal, satu beban**
- Kanal baru **Klaim Tunai** (driver menalangi, kantor mengganti) dipisahkan
  dari **Voucher Rekanan** (SPBU mitra menagih kantor) dan **LPJ** (uang muka
  kasbon). `transaction_type='CLAIM'` + `voucher_value=0` = klaim tunai;
  `voucher_value>0` = voucher.
- **Total realisasi = LPJ sah + voucher sah + klaim dibayar**. Tidak ada yang
  dihitung dua kali; rincian per kanal tetap tampil di kartu, tabel bulanan,
  CSV, dan drill-down.
- `BASIS_VERSION` naik ke `bbm-scope-3` (backend + teks laporan frontend).

**Voucher rekanan — status tagihan yang benar**
- `archived` kembali berarti "transaksi final", bukan "tagihan sudah dibayar".
  Satu-satunya penanda lunas adalah `settlement_id`.
- Ringkasan open/settled dan daftar `unsettled` memakai aturan yang sama,
  sehingga voucher `archived` yang belum ditagihkan tidak lagi hilang dari
  daftar terbuka.

**ODO & km/L — top up tidak lagi merusak interval**
- Baris tanpa ODO (`odo_km=0`) tidak lagi dianggap jarak 0 km. Liternya
  diakumulasi ke pengisian penuh berikutnya, sehingga satu nota tanpa ODO
  tidak membuat km/L berikutnya ekstrem.
- Algoritma dipindah ke `modules/km_metrics.py` (`compute_km_metrics`) agar
  bisa diuji tanpa DB; 6 unit test mencakup pengisian penuh, top up, ODO
  kosong di tengah/awal, dan ODO mundur.

**PWA driver — 4 tab**
- Tab **Kasbon** dilebur ke dalam **BBM** sebagai sub-tab "Kasbon & LPJ".
  Navigasi bawah kini: BBM · Trip · OT · Rapor.
- Setelah kasbon cair, banner **kewajiban LPJ** muncul di atas form BBM dengan
  tombol "Isi LPJ sekarang". Deep link/tab tersimpan `kasbon` lama otomatis
  membuka sub-tab tersebut.
- Bantuan, onboarding, dan FlowGuide diperbarui (4 tab, kasbon di dalam BBM).

---

## v2.129.2 — 20 November 2026 (Nama driver memakai nama dari Pengaturan)

Halaman driver menampilkan `DRIVERSBY_AHMAD`, bukan **Ahmad** yang tersimpan di
Manajemen User.

- 🐞 `GET /api/driver/me` hanya mengirim `drivers.name` — kunci operasional
  `UPPER(username)` — sehingga UI memakai username sebagai nama tampilan.
  Padahal sejak v2.78.0 nama manusia sudah tersedia di
  `drivers.display_name` (= `users.full_name`).
- ✅ Endpoint kini mengirim `display_name` (fallback ke `name` bila kosong).
- ✅ Store driver menambah getter `driverDisplayName`; `driverName` **tetap**
  `UPPER(username)` karena dipakai sebagai kunci transaksi, penugasan, dan
  notifikasi. Header PWA, form BBM, form Kasbon, serta payload overtime
  memakai `driverDisplayName`.
- 🧪 Tes store (prioritas `display_name`, fallback username) dan DriverView
  (header menampilkan “Rivan”, bukan “RIVAN”).

---

## v2.129.1 — 20 November 2026 (Notifikasi HP akhirnya sampai: TTL push > 0)

Notifikasi driver lewat Web Push diterima server (FCM menjawab `201`) tetapi
tidak pernah muncul di HP. Penyebabnya bukan kunci VAPID, izin, atau service
worker — melainkan **TTL**.

- 🐞 **Akar masalah:** `pywebpush` memakai `TTL=0` bila tidak disebutkan.
  Arti TTL 0: "kirim sekarang, **buang** bila perangkat sedang tidak
  terhubung". HP driver hampir selalu dalam kondisi itu (layar mati, app di
  latar, sinyal buruk), sehingga FCM menerima pesan lalu membuangnya.
- ✅ `modules/webpush.py` kini mengirim dengan `ttl=86400` (24 jam) dan
  header `Urgency: high`, dapat diatur lewat `WEBPUSH_TTL` /
  `WEBPUSH_URGENCY`. Pesan diulang FCM saat perangkat kembali online.
- 🧪 Tes baru: `test_send_one_memakai_ttl_dan_urgency` memastikan `_send_one`
  tidak kembali ke TTL 0.
- 📄 Didokumentasikan di `docs/internal/WEB_PUSH_DRIVER.md` (bagian
  "Mengapa TTL wajib > 0").
- Dibuktikan di perangkat SM-A035F: TTL 0 → FCM `201` tetapi tidak tampil;
  TTL 86400 → notifikasi tampil di panel notifikasi.

---

## v2.129.0 — 19 November 2026 (Motto bisa diubah Admin + daftar panjang berpaginasi)

Tindak lanjut v2.128.4: motto login tidak lagi tertanam di kode, dan halaman
yang menampilkan daftar panjang tidak lagi menumpahkan semua baris sekaligus.

- ✨ **Motto halaman login kini bagian dari identitas**: key baru
  `company_motto` di `system_config`, dapat diubah Admin di
  **Pengaturan → 🎨 Identitas** (maks. 80 karakter). Halaman login membaca
  nilai server dari `GET /api/system-config/identity`; konstanta
  "Satu Platform, Semua Operasional" hanya cadangan bila API/DB belum siap.
- 📄 `company_subtitle` **tidak berubah** — masih dipakai kop dokumen resmi
  (PDF BBM, laporan air).
- 🔢 **Riwayat Overtime Security/OB berpaginasi**: 10 pengajuan per halaman.
  Tabel ini sebelumnya merender seluruh riwayat (818 baris di DB master; satu
  user bisa ratusan), sehingga halaman sangat panjang. Kini ada info
  "Halaman x / y · n pengajuan" + jumlah total di judul kartu.
- 🔢 **Daftar User & Review Akses berpaginasi**: 20 baris per halaman. Filter,
  pencarian, pilih-semua, dan ekspor CSV tetap memakai seluruh hasil filter,
  bukan hanya halaman yang terlihat.
- 🔢 **Antrean ACC (Approval Berjenjang) berpaginasi**: 15 pengajuan per
  halaman (`approval_requests` sudah 192 baris di DB master).
- 🔢 Halaman lain yang sudah berpaginasi (Logs, FirstWork, Rekap, Inventaris
  IT, Receptionist, GA/Finance dashboard) tidak diubah.
- 🧩 Komponen bersama `components/Pager.vue` dipakai ketiga halaman di atas.
- 🧪 Tes baru: `tests/test_identity_motto.py` (3 tes backend), `Pager.test.js`
  (4 tes), LoginView (motto dinamis + fallback), OvertimeMeView (2 tes
  paginasi).

---

## v2.128.4 — 19 November 2026 (Motto brand di halaman login)

Halaman login menampilkan kota kantor pusat ("Jakarta") di bawah nama
perusahaan. Teks itu tidak lagi mewakili sistem yang kini menaungi seluruh
cabang dan peran.

- ✨ Baris kota diganti **motto brand**: "Satu Platform, Semua Operasional" —
  satu platform untuk seluruh operasional (BBM, kas, aset, rekrutmen, absensi,
  IT) di semua cabang, dengan keamanan berlapis (MFA + audit ISO 27001).
- 🎨 Kelas `.brand-city` → `.brand-motto` (letter-spacing halus, tetap redup
  agar hierarki visual kartu login tidak berubah).
- 🧪 Tes baru `LoginView.test.js` (3 tes): motto tampil, "Jakarta"/"Kantor
  Pusat" tidak lagi muncul, dan login username+PIN tetap berjalan.
- 🧪 **Vitest kembali hijau tanpa unhandled rejection**: mock `../utils/gps` di
  `OvertimeMeView.test.js` belum menyediakan `loadLastPosition` (ditambah di
  v2.127.4), sehingga 5 tes mencatat unhandled rejection dan `vitest run`
  keluar dengan kode 1. Mock dilengkapi `loadLastPosition`/`saveLastPosition`.
- 🧪 **Tes health hermetis**: `test_health_endpoint_ok` gagal saat suite penuh
  (lulus sendiri) karena kegagalan kritis yang ditelan tes lain masih
  tercatat di `modules.integrity` (jendela 30 menit) sehingga status
  `degraded`. Fixture `app` kini memanggil `integrity.reset()` lebih dulu.
- Catatan: `company_subtitle` di identitas **tidak diubah** — nilai itu masih
  dipakai kop dokumen resmi (PDF BBM, laporan air), jadi tetap
  "Kantor Pusat | Jakarta".

---

## v2.128.3 — 19 November 2026 (Pengiriman push benar-benar berfungsi)

Ditemukan saat uji kirim nyata ke langganan FCM (Chromium).

- 🐞 **Semua push gagal terkirim**: pywebpush 2.5.0 + py-vapid 1.9.6 tidak
  menerima kunci privat berupa **string PEM** — `Vapid.from_string()`
  menganggap seluruh PEM sebagai base64 DER lalu gagal
  ("Could not deserialize key data"). Kini kunci dibaca lewat
  `Vapid.from_pem()` menjadi objek Vapid (di-cache) sebelum dikirim.
- ✅ **Terverifikasi nyata**: langganan FCM dibuat dari Chromium
  (`devices: 1`), FCM menerima push (HTTP 201), dan langganan mati dilaporkan
  `gone` serta terhapus — bukan lagi `error`.
- 🧪 **9 tes** Web Push lulus (2 tes baru: objek Vapid di-cache & diteruskan
  ke pywebpush, bukan string).

---

## v2.128.2 — 19 November 2026 (Bersihkan langganan push mati di DB cabang)

Temuan saat meninjau jalur kirim Web Push pasca v2.128.1.

- 🧹 **Langganan mati (404/410) kini benar-benar dihapus** — thread push
  berjalan tanpa sesi, sehingga koneksi generik selalu menunjuk DB master
  dan baris di DB cabang tidak pernah terhapus. DB asal dicatat
  (`SELECT DATABASE()`) dan dipakai untuk pembersihan.
- 🔌 `get_db_connection_by_name()` di `modules/config.py` untuk worker latar
  yang tidak punya konteks request/sesi.
- 🧪 Tes baru: pembersihan memakai DB asal (`db_name`) dan tidak menyentuh
  koneksi generik. **7 tes** webpush lulus.

---

## v2.128.1 — 19 November 2026 (Perbaikan urutan kunci VAPID)

Ditemukan saat verifikasi pasca-deploy v2.128.0.

- 🐞 **Kunci VAPID tertukar** saat dibuat otomatis: kunci privat (PEM)
  tersimpan di `vapid_public_key` dan kunci publik di `vapid_private_key`,
  sehingga frontend akan menerima kunci yang salah. Urutan diperbaiki.
- 🩹 **Pemulihan otomatis**: bila baris lama terdeteksi tertukar, nilainya
  ditukar kembali saat kunci dibaca — tanpa perlu intervensi manual.
- ✅ Baris `system_config` di NAS sudah dipulihkan: publik 87 karakter
  (titik EC P-256), privat PEM 227 karakter.

---

## v2.128.0 — 19 November 2026 (Notifikasi HP saat aplikasi tertutup)

Tahap 2 rencana multiplatform: **Web Push (VAPID)** untuk driver.

- 🔔 **Notifikasi tetap masuk walau app ditutup** — penugasan kendaraan,
  appointment baru, klaim disetujui/ditolak, dan kasbon. Android Chrome
  penuh; iPhone/iPad Safari **≥ 16.4** setelah PWA ditambahkan ke Layar
  Utama.
- 🔘 **Sakelar di panel 🔔** — "Aktifkan notifikasi HP" / "Matikan", dengan
  petunjuk khusus iPhone bila belum dipasang sebagai PWA.
- 🗄️ **Langganan per perangkat** disimpan di `push_subscriptions` (per DB
  cabang); endpoint unik, bisa banyak perangkat per driver.
- 🔐 **Kunci VAPID**: environment `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY`,
  atau dibuat otomatis sekali di `system_config` master.
- 🧵 **Tidak memblokir alur bisnis**: push dikirim di latar belakang dengan
  timeout 8 dtk; langganan mati (404/410) dihapus otomatis.
- 🧪 **Tes**: 6 tes backend (validasi langganan, payload, pasangan kunci
  P-256) + 3 tes frontend. Suite frontend **393 lulus**. Uji perangkat
  Android/iPhone menyusul — lihat `docs/internal/WEB_PUSH_DRIVER.md`.

---

## v2.127.5 — 19 November 2026 (Sync tidak macet saat `navigator.onLine` salah)

Ditemukan saat uji perangkat 19 Nov: setelah mode pesawat dimatikan,
`navigator.onLine` tetap `false` walau `/api/health` sudah 200 — driver
melihat status Offline dan antrean tidak pernah dikirim.

- 📡 **Probe konektivitas nyata**: `GET /api/health` (timeout 4 dtk) dipakai
  bila `navigator.onLine` bernilai `false`; jawaban 2xx/3xx/401/403 = online.
- 🔁 **Semua pemicu sync** (mount, `online`, `visibilitychange`, `pageshow`,
  timer 30 dtk, tombol manual) kini lewat jalur yang sama — tidak ada lagi
  keputusan offline hanya dari flag browser.
- 🧪 **Tes**: 3 tes probe + 1 regresi "onLine tertinggal false → antrean
  tetap terkirim". Suite frontend **390 lulus**.

---

## v2.127.4 — 19 November 2026 (Posisi terakhir saat GPS gagal)

Menutup temuan **G7** audit GPS.

- 📌 **Fallback posisi terakhir**: bila GPS tidak bisa dibaca (di dalam
  gedung, izin ditolak, perangkat lambat), driver memakai posisi terakhir
  yang tersimpan di HP — maksimal **24 jam** — dan aplikasi menampilkan
  peringatan bahwa itu posisi lama, bukan posisi sekarang.
- 🕒 **Tetap jujur ke GA**: `gps_at` yang dikirim adalah waktu posisi asli
  (bukan waktu submit), jadi umur bukti tetap terlihat.
- 🧭 **Panduan izin lokasi** Android & iPhone ditambahkan ke USER_GUIDE §4.4.
- 🧑‍💼 **GA melihat ketelitian bukti**: kartu verifikasi klaim kini
  menampilkan `akurasi ±N m` dan waktu posisi.
- 🧪 **Tes**: 2 tes fallback GPS (pakai cache, tolak cache > 24 jam) +
  pengecekan posisi sukses ikut tersimpan. Suite frontend **386 lulus**.

---

## v2.127.3 — 19 November 2026 (Bukti GPS: waktu & akurasi posisi)

Menutup temuan **G5** audit GPS: server selama ini hanya menerima koordinat
dan alamat, sehingga GA tidak bisa menilai kesegaran dan ketelitian posisi
bukti foto.

- 🗄️ **Kolom baru** `gps_at` (DATETIME) dan `gps_accuracy` (INT) di
  `transactions`, `trip_masters`, `overtime_driver`, dan
  `overtime_ob_security` — idempoten via `modules/gps_schema.py`, otomatis
  ditambahkan untuk master + tiap DB cabang saat startup/klaim.
- 🔌 **Semua jalur submit** mengisi kolom itu: klaim BBM/voucher, LPJ kasbon,
  log trip, lembur driver & OB (form publik dan `/app/driver`).
- 🧹 **Normalisasi server**: waktu ISO-8601 (`Z`/offset), MySQL, dan
  `DD/MM/YYYY HH:MM:SS` diterima lalu disimpan sebagai waktu lokal; nilai
  rusak disimpan NULL. Akurasi dibulatkan dan dibatasi 1–100.000 m.
- 📱 **Payload driver** (`TripTab`, `BBMTab`, `OvertimeDriverTab`) mengirim
  `gps_at` + `gps_accuracy` dari store GPS.
- 🧪 **Tes**: 5 tes `gps_schema` + regresi payload trip. Suite frontend
  **384 lulus**; tes backend dijalankan di container.

---

## v2.127.2 — 19 November 2026 (Validasi trip + GPS driver dirapikan)

Tindak lanjut audit GPS dan kegagalan trip yang tertangkap saat uji perangkat.

- 🛡️ **Server `/submit-trip`**: jam rute kosong (`pukul_berangkat[]`,
  `pukul_tujuan[]`) kini diisi dari **jam keberangkatan** (kolom `NOT NULL`),
  bukan NULL. Jam/KM divalidasi dengan pesan manusiawi (400), daftar
  multipart pendek tidak lagi memicu `IndexError`, dan error SQL **tidak**
  lagi bocor ke pengguna.
- 🛰️ **GPS satu reverse per lokasi**: `locate()` tidak lagi memanggil
  Nominatim tiga kali; hasil `detailedLocation` dipakai ulang untuk alamat,
  detail, dan watermark.
- ⏱️ **Timeout + cek status**: semua panggilan Nominatim dibatasi 8 dtk
  (`AbortController`) dan respons non-2xx dianggap gagal — locate tidak
  menggantung saat sinyal buruk.
- 🗃️ **Cache geocode** 10 menit per koordinat 4 desimal (±11 m), maksimal
  40 entri — menghemat kuota dan mematuhi batas 1 permintaan/detik.
- 📍 **Posisi lebih segar**: `maximumAge` 30 dtk (bukan 5 menit), accuracy
  dan waktu posisi disimpan di store; kegagalan GPS memunculkan toast
  petunjuk, bukan hilang diam-diam.
- 🧪 **Tes**: 4 tes GPS (cache, 429 tidak di-cache, satu reverse, accuracy)
  + 8 tes normalisasi trip. Suite frontend **384 lulus**; tes backend
  dijalankan di container.

---

## v2.127.1 — 19 November 2026 (Tombol Kirim Log Perjalanan berfungsi lagi)

Ditemukan saat uji perangkat Sync v2: tombol **📤 Kirim Log Perjalanan** di
tab Trip tidak punya handler klik sama sekali (bukan `<form>` seperti tab
BBM/Kasbon/OT), sehingga menekannya tidak melakukan apa pun — log trip
tidak pernah terkirim maupun masuk antrean.

- 🐞 **`TripTab.vue`**: tombol diberi `type="button"` + `@click="submit"`.
  Sekarang alur normal, fallback koneksi putus, dan antrean offline berjalan.
- 🧪 **Tes regresi** `TripTab.test.js`: tombol harus mengantrekan
  `trip_queue` saat offline. Suite frontend **380 lulus**.

---

## v2.127.0 — 19 November 2026 (Sync driver v2: antrean tahan sinyal buruk)

Input driver tidak lagi hilang atau menggantung saat sinyal buruk — di
Android maupun iPhone. Seluruh perbaikan ada di sisi klien; server tetap
memakai kunci idempotensi yang sudah ada.

- 🔁 **Mesin sync berstatus**: setiap item antrean kini punya
  `pending`/`failed`, jumlah percobaan, waktu coba berikutnya, dan pesan
  error terakhir. Data yang **ditolak server** (4xx validasi) berhenti
  diulang dan ditandai **Gagal**; data yang gagal karena jaringan/5xx/429
  dicoba ulang dengan **backoff eksponensial + jitter** (30 dtk → maks 1 jam).
- 🔒 **Sesi habis tidak membuang data**: 401/403 menghentikan seluruh sync,
  item tetap tersimpan, muncul banner **"Sesi berakhir"** dengan tombol
  Masuk. Setelah login ulang, antrean langsung dikirim.
- 📦 **Panel Sinkronisasi**: ketuk badge antrean untuk melihat jenis data,
  waktu, pesan error, ukuran total, serta tombol **Coba lagi** (paksa kirim
  satu item) dan **Hapus** (dengan konfirmasi). Status bar menunjukkan
  `Offline` / `Sinkron…` / `Perlu login` / `Ada data gagal`.
- 📸 **Foto diperkecil sebelum disimpan**: sisi terpanjang **1600 px**,
  JPEG kualitas **0.8** (dari resolusi asli 2–4 MB menjadi ±250–500 KB).
  Teks watermark tetap tergambar.
- 📱 **Pemicu sync lebih lengkap**: saat app dibuka, `online`,
  `visibilitychange`, `pageshow` (kembali dari background di iOS), dan
  interval 30 detik **hanya saat halaman terlihat**.
- 💾 **Penyimpanan lebih tahan**: `navigator.storage.persist()` diminta
  saat driver membuka halaman (best-effort; iOS terbatas).
- 📚 **Dokumen**: `docs/internal/DRIVER_SYNC_MULTIPLATFORM.md` (audit,
  desain, matriks platform Android/iPhone, rencana Web Push & TWA) dan
  bagian **4.6 Mode Offline** di `guides/USER_GUIDE.md` diperbarui.
- 🧪 **Tes**: 11 tes baru untuk backoff, klasifikasi error, item `failed`,
  `retryItem`, dan metadata `enqueue` — berkas
  `driverStore.test.js` **20 lulus**, suite frontend **379 lulus**.

---

## v2.126.0 — 19 November 2026 (BPF Agenda 2.0.5: responsif + CORS bridge)

Aplikasi Android akhirnya bisa menampilkan agenda lagi: penyebab "OFFLINE"
bukan jaringan, melainkan header CORS yang hilang di bridge. Sekalian
tampilannya dirombak agar nyaman di portrait maupun landscape.

- 🩺 **CORS bridge** (`modules/bridge_cors.py`): `Access-Control-Allow-Origin`
  untuk `/api/state`, `/api/month`, `/api/stream`, dan `/api/app/*`, plus
  preflight `OPTIONS` 204. WebView Cordova berjalan di origin
  `https://localhost`; tanpa header ini `fetch()`/`EventSource` diblokir
  walau server membalas 200 — inilah sebab layar **OFFLINE** dan pemeriksaan
  pembaruan tidak pernah jalan.
- 🛠️ **Pemasangan update dari dalam aplikasi**: dua lapis perbaikan.
  (1) Izin URI di-grant eksplisit ke paket installer (`bpfBridge` 1.2.1)
  karena `FLAG_GRANT_READ_URI_PERMISSION` dilepas sebelum `InstallStaging`
  membaca berkas. (2) Provider pindah ke FileProvider bawaan Cordova
  (`bpfBridge` 1.2.2) — dua `FileProvider` dengan class sama bertabrakan di
  satu record Android, sehingga authority `bpfmedia` ditolak. Sekarang APK
  dikenali installer (dialog "Do you want to update this app?" muncul).
  Catatan: di perangkat dengan **Play Protect aktif**, Google masih bisa
  memblokir APK internal yang belum dikenal (lihat `apk/README.md`).
- 📐 **UI responsif APK 2.0.5**: shell baru dengan panel agenda permanen.
  Portrait = kalender di atas + daftar agenda di bawah; landscape/tablet =
  kalender dan agenda berdampingan. Orientasi **tidak lagi dikunci**.
- 🧭 **Header ringkas**: status live (titik saat layar sempit), chip kategori
  (`BO`/`MKT` di ponsel), tombol **Hari ini**, dan menu ⋯ berisi ganti
  kategori, widget, tema, cek pembaruan, serta versi aplikasi.
- ♿ **Aksesibilitas & kenyamanan**: target sentuh ≥ 38–44 dp, sel tanggal
  bisa difokus & diaktifkan dengan Enter/Spasi, `aria-label` tanggal +
  jumlah agenda, safe-area iOS/Android, `prefers-reduced-motion`, dan tema
  gelap/terang yang konsisten.
- 🗓️ **Kalender lebih terbaca**: penanda jumlah agenda per tanggal, garis
  libur/cuti, swipe antar bulan tetap jalan, dan posisi track dipertahankan
  saat rotasi.
- 🔑 **PIN kategori**: kolom PIN dibersihkan setiap kali layar kategori dibuka
  (sebelumnya PIN lama tertinggal dan ketikan baru diabaikan `maxlength`).
- 📱 Versi aplikasi naik ke **2.0.5** (versionCode 20005); package id dan
  signature tetap sama sehingga update di perangkat terpasang aman.
- 📚 **Dokumen baru** `docs/internal/DISTRIBUSI_AGENDA.md`: peta lengkap
  siapa melihat agenda apa (role, cabang, PIN APK, PDF/ICS) beserta celah
  yang perlu diputuskan.

Tes: `tests/test_agenda.py` + `tests/test_app_release.py` (CORS & rilis APK)
lulus; 7 titik stamp + DB stamp konsisten; build release 2.0.5 diuji di
perangkat SM-A035F (portrait, landscape, tema terang, ganti kategori) dan
alur update di dalam aplikasi diuji sampai dialog pemasangan sistem.

---

## v2.125.0 — 19 November 2026 (Update APK otomatis via WorkHub)

Aplikasi Android kini memeriksa dan memasang pembaruannya sendiri dari
WorkHub; share Nextcloud lama dihapus karena tidak lagi dipakai.

- ⬆️ **Endpoint rilis** `GET /api/app/latest` (manifest versi + SHA-256) dan
  `GET /api/app/download/<file>.apk` di WorkHub, dibuka juga lewat bridge
  8444. Publik & read-only; hanya file rilis aktif yang bisa diunduh.
- 📦 **Folder rilis** `/srv/bpf-workhub/apk` di-mount ke container
  (`/app/data/apk`). `apk/scripts/publish-release.sh` menulis APK +
  `latest.json` (versi, catatan, wajib/tidak).
- 🔄 **Updater di aplikasi**: cek versi saat dibuka (maks. tiap 6 jam),
  banner "Pembaruan tersedia", unduh, verifikasi SHA-256, lalu buka
  installer sistem. Tombol "Nanti" mengingat versi yang ditolak; rilis
  bertanda wajib tidak bisa ditunda.
- 🔐 **Plugin `bpfBridge` 1.2.0**: aksi `appInfo`, `canInstall`,
  `openInstallSettings`, `installApk`, plus izin
  `REQUEST_INSTALL_PACKAGES`. Android tetap meminta konfirmasi pengguna.
- 🧹 **Share Nextcloud `qGCgbFAeDs6i735` dihapus** beserta foldernya; mirror
  Nextcloud dibatalkan karena WorkHub lebih stabil dan tercatat.
- 📱 Versi aplikasi naik ke **1.8.0** (versionCode 10800), signature sama.

Tes: `tests/test_app_release.py` (manifest, unduhan, traversal, rilis lama)
lulus; 7 titik stamp + DB stamp konsisten; build release 1.8.0 diuji.

---

## v2.124.0 — 19 November 2026 (Purge bpf-calendar; proyek APK pindah ke WorkHub)

Server agenda lama sudah tidak dipakai. Semua yang tersisa dari bpf-calendar
dibersihkan, dan aplikasi Android kini dibangun dari repo WorkHub.

- 🧹 **Purge total**: container & image `bpf-calendar`, folder kerja/repo lama di
  NAS, serta konfigurasi nginx lamanya dihapus. Port 8444 kini murni bridge
  read-only WorkHub.
- 📱 **Proyek APK di `apk/`**: sumber Cordova (`mobile/`), plugin native
  `bpfBridge-src/`, dan `scripts/build-android.sh` (debug/release) ikut repo
  WorkHub. Naikkan versi di `apk/mobile/config.xml` sebelum build rilis.
- 🔁 **Rebrand tampilan** menjadi **BPF Agenda**; package id tetap
  `id.co.bpf.calendar` agar APK yang sudah terpasang bisa di-update.
- 🔐 **Keystore release** dipindah ke `~/.config/bpf-workhub/` (di luar repo)
  dan wajib di-backup agar signature update tetap sama.
- 🌉 Konfigurasi nginx diganti nama menjadi `nginx/agenda-bridge.conf`.
- 🗑️ Skrip impor sekali pakai (`import_bpf_calendar.py`) dihapus setelah data
  lama masuk ke Agenda.
- ✅ Tes backend Agenda/versi/nav tetap lulus; health live dicek setelah deploy.

---

## v2.123.0 — 19 November 2026 (Agenda menggantikan bpf-calendar)

Modul **Agenda** masuk WorkHub: satu login, satu audit, lintas cabang. Aplikasi
Cordova lama tetap jalan lewat bridge read-only, jadi tidak perlu rebuild APK.

- 🗓️ **Kalender + kelola agenda per cabang.** Tabel `agenda_items` ada di
  setiap DB cabang. Semua role bisa membaca agenda cabangnya; menulis hanya
  **admin** dan role baru **`content_creator`**.
- 📝 **Content Creator = akun per cabang.** Boleh buat/edit/terbit/hapus agenda
  cabangnya sendiri + memakai Transcoder. **Tidak** boleh menerbitkan lintas
  cabang (hanya `admin_master`) dan tidak mendapat halaman admin Pusat lain.
- 🏢 **Terbit lintas cabang** memakai satu `batch_id`; saat dibaca lintas
  cabang, baris batch dideduplikasi agar tidak tampil 12 kali.
- 🔁 **Pengulangan** mingguan/bulanan (tanggal 31 dijepit ke akhir bulan),
  jendela tayang `now`/`scheduled` + `end_at`, kategori, audiens
  `all|marketing|backoffice|roles`, sematkan (pin), dan lampiran media.
- 🔔 **Notifikasi hari H opsional** per agenda (`notify_on_day`). Kartu Agenda
  di beranda/dashboard mengirim satu notifikasi lonceng per item per hari.
- 📊 **Matriks cakupan** agenda bulanan (admin master): 12 cabang × minggu.
- 🔒 **Hapus agenda memakai step-up PIN**; semua aksi tulis masuk audit log.
  Upload dibatasi 15 MB dan ekstensi media yang dikenal; nama file dibuat
  server-side di `uploads/agenda/`.
- 🖥️ **Kartu Agenda di dashboard** (dekat indikator realtime) — ringkas, bisa
  diklik untuk membuka `/agenda`.
- 📱 **Mobile PWA `/m/`** mendapat tab Agenda (kalender bulan + daftar hari).
- 🌉 **Bridge Cordova** `/api/state`, `/api/month`, `/api/stream`,
  `/assets/up/*`, `/assets/logo.png` dipertahankan di port 8444, read-only.
  Mode TV/kiosk **tidak** dibuat — agenda di WorkHub cukup lewat dashboard.
- 🧪 Tes: 36 tes backend Agenda (validasi, pengulangan, isolasi cabang,
  fan-out, dedupe, bridge, ICS, guard route, step-up, upload). Frontend build
  dan 369 tes lama tetap lulus.
- 📦 Data lama diimpor sekali lewat skrip sementara (idempoten via `legacy_id`,
  media disalin dengan nama aman, ada `--dry-run`). Item lama masuk sebagai
  agenda tunggal — tanpa `batch_id` — supaya semua item tetap tampil dan tidak
  saling menimpa saat digabung lintas cabang.

## v2.122.0 — 19 November 2026 (MPEG-2 untuk TV lama)

- 📺 **Format output baru: MPEG-2 (`.mpg`).** Transcoder IT kini bisa
  menghasilkan MPEG-2 Program Stream — video **720×576 25 fps** (PAL,
  DAR **16:9** seperti DVD widescreen), audio **MP2 48 kHz stereo**, bitrate 5 Mbps — profil paling aman untuk
  pemutar USB TV digital lama yang hanya mengenal MPEG, mis. **LG
  42LK450-TG**. Sumber diunduh maksimal 720p lalu diskalakan/dipad ke
  720×576 agar rasio gambar tetap.
- 🎛️ **Chip “MPEG-2 (TV lama)”** di tab Transcoder. Bisa dipilih bersama
  format lain dalam satu job, seperti format video yang sudah ada.
- 🔒 **Unduhan `.mpg` diizinkan.** Guard ekstensi kini memakai daftar
  ekstensi hasil (`FORMAT_EXTS`), bukan nama format — karena key `mpeg`
  berbeda dari ekstensi `mpg`. Tanpa ini hasil MPEG tidak bisa diunduh.
- 🧪 Profil ffmpeg divalidasi dengan ffprobe: `mpeg2video` 720×576 25 fps,
  `mp2` 48 kHz stereo, container `mpeg`.
- ✅ Tes: 4 tes backend baru (metadata, argumen ffmpeg, submit, unduhan
  `.mpg`) + 1 tes UI; suite terkait ditambah ke suite penuh.

## v2.121.0 — 18 November 2026 (Gerbang ACC tidak bisa dilewati)

Enam temuan dari peta alur GA/Verifikasi (18 Nov 2026) ditutup.

- 🚧 **Verifikasi penuh tidak lagi melewati ACC atasan.** Jalur
  `/api/queue/verify/<id>` dulu bisa mengubah klaim `pending` menjadi
  `verified_ga` walau ACC Chief Driver masih menunggu — tombol "Verifikasi
  penuh" menjadi pintu belakang. Sekarang jalur itu memakai gate yang sama
  dengan `approve-ga`: pending/ditolak → 409 `SUPERVISOR_APPROVAL_REQUIRED`.
- 🪪 **Identitas aksi uang selalu dari sesi.** `cash/handover` dan
  `cash/approve-lpj` berhenti membaca `ga_name` dari body. Nama pelaku diambil
  dari sesi; sesi tanpa nama ditolak 401. Nama generik "GA Officer"/"Admin"
  tidak pernah lagi masuk audit trail.
- 🔑 **ACC atasan & verifikasi voucher meminta PIN.** Endpoint keputusan ACC
  dan `/api/voucher/verify/<id>` kini `@stepup_required`. SPA
  (`ApprovalsView`, `VoucherPanel`) membuka modal PIN lalu mengulang aksi —
  sama seperti aksi uang lain.
- 🧾 **Approve LPJ mencatat jejak GA dan menolak sukses palsu.** Transaksi LPJ
  kini menyimpan `ga_approved_by`, `ga_approved_at`, dan `approved_by_user`;
  UPDATE yang tidak mengenai baris dibalas 409, bukan "success". LPJ ber-flag
  anomali ditahan `409 ANOMALY_NEEDS_CLEAR` sampai GA memeriksa foto dan
  meng-clear anomali.
- 🗺️ Peta `docs/internal/PETA_GA_VERIFIKASI_20261118.md` diperbarui — keenam
  temuan ditandai selesai, matriks step-up ikut disesuaikan.
- ✅ Tes: 8 tes kontrol GA baru + 2 tes step-up + 2 tes UI. Suite penuh
  **1374 lulus** (13 skip); frontend **368 lulus**. Sisa 4 gagal + 11 error
  adalah baseline environment (`segno`, `SECRET_KEY`, MySQL) — bukan regresi.

## v2.120.0 — 18 November 2026 (Klaim & LPJ setara, submit tak lagi dobel)

- 🛡️ **LPJ kasbon kini melewati guard yang sama dengan klaim BBM.** Sebelumnya
  jalur `/api/cash/submit-lpj/<id>` menyimpan bukti tanpa memeriksa isi file,
  hash foto yang pernah dipakai, ODO mundur, atau kapasitas tangki. Sekarang
  foto rusak dan foto bekas **ditolak**; ODO lebih rendah / pengisian > 90%
  kapasitas / tanpa EXIF menjadi **anomali** yang ditandai untuk GA — bukan
  penolakan, karena satu kasbon bisa menutup beberapa pengisian.
  `ml_anomaly_flag`, `proof_meta`, dan registri hash lintas cabang ikut diisi.
- 🔁 **Submit idempoten.** Klaim BBM, kasbon, LPJ, log trip, dan overtime
  menerima `client_uuid`. Retry manual, antrean offline, atau respons yang
  hilang tidak lagi membuat baris ganda: pengiriman ulang mengembalikan
  dokumen yang sama (`duplicate: true`). Bila masih diproses → 409, bukan
  salinan kedua. Klaim ikut rollback bila submit gagal, jadi retry tetap sah.
- 📴 **Antrean offline benar-benar lengkap.** `overtime_queue` dulu dipanggil
  kode tetapi store IndexedDB-nya tidak pernah dibuat (pengajuan OT offline
  selalu gagal), dan badge tidak menghitungnya. Kini ada 5 antrean — BBM, LPJ,
  trip, overtime, kasbon — dengan badge yang menghitung semuanya.
- 🧾 **Kasbon bisa diajukan offline.** Kode unik dan total dihitung server saat
  antrean dikirim, sehingga tidak memakai kode harian yang kedaluwarsa.
- 📶 **Koneksi putus di tengah submit tidak membuang data.** Keempat tab
  driver menyimpan payload ke antrean saat fetch/`api()` gagal karena jaringan;
  penolakan validasi server tetap ditampilkan sebagai error, bukan diantrekan.
- 📊 **Rapor tidak lagi menghitung klaim `rejected`** (dan status warisan
  `verified`) dalam rata-rata km/L. Definisi status memakai `bbm_scope`.
- 🔒 **Rapor driver hanya untuk nopol sendiri.** Driver yang mencoba membaca
  performa nopol lain mendapat 403; GA/Finance/Admin tetap lintas nopol.
- ✅ Tes: guard (6), idempotensi (5), antrean/badge/UUID (4) — suite penuh
  **1364 lulus**, 13 skip; sisa 4 gagal + 11 error adalah baseline environment
  (`segno`, `SECRET_KEY`, MySQL), bukan regresi. Frontend: **366 lulus**.

## v2.119.0 — 18 November 2026 (Kegagalan yang ditelan kini terlihat)

- 🔍 **Sinyal integritas di `/api/health`.** Sebelumnya ratusan
  `except Exception: pass` membuat kegagalan berdampak data menghilang tanpa
  jejak. Sekarang 25 titik berisiko mencatat ke penghitung di memori
  (`modules/integrity.py`): resolusi DB cabang, penomoran dokumen, rename
  driver, riwayat serah-terima Excel, validasi ulang cabang saat MFA, sinyal
  anti-fraud EXIF/GPS, lookup atasan ACC, registri PDF voucher, dan cakupan
  Admin Pusat.
- 🚦 **Health jadi jujur:** `checks.integrity` menampilkan total, rincian per
  konteks, dan 10 kejadian terakhir. Kegagalan **kritis** dalam 30 menit
  terakhir menurunkan `status` ke `degraded` — tanpa mengubah alur aplikasi.
- 🔐 **Satu perbaikan perilaku:** bila pemeriksaan `is_ho_admin` gagal di
  `/api/auth/me`, sesi admin kini **fail-closed** (dianggap admin cabang),
  bukan otomatis Pusat.
- 🧾 Kegagalan non-kritis (Redis mati → rate limit/lockout memori, identitas
  PDF default, alias referrer rusak) tetap dihitung tetapi tidak menurunkan
  status. Tidak ada kegagalan yang "hilang" tanpa angka.
- ✅ Tes: 7 tes baru (pencatatan, jendela 30 menit, `note()` tidak pernah
  melempar, health `degraded`, resolusi DB gagal, rate limit fallback).
  Suite penuh: **1353 lulus**; sisa kegagalan adalah baseline environment
  (modul `segno`, `SECRET_KEY`), bukan regresi.

## v2.118.2 — 18 November 2026 (Perbaikan tautan form untuk Admin Pusat)

- 🐞 **"Tautan form ber-token belum termuat — muat ulang halaman" muncul di
  akun Admin Pusat** saat menekan 🔗 Salin Link / ▦ QR di halaman **Registrasi
  CV Online** dan **Absensi FirstWork**. Penyebabnya: kedua halaman mencari
  tautan berdasarkan `scope_branch` (satu cabang sesi), sedangkan Admin Pusat
  memang tidak punya cabang sesi (`null`) karena melihat semua cabang. Tidak
  ada data yang gagal dimuat — pesannya saja yang salah.
- ✅ **Sekarang tautan mengikuti cabang yang dipilih.** Bila Admin Pusat memilih
  cabang di filter, tombol Buka Form Publik / Salin Link / QR menunjuk token
  cabang itu. Bila belum memilih, tombol tautan disembunyikan dan muncul
  petunjuk **"Pilih cabang untuk tautan form."** — bukan menyuruh reload.
- ✅ **Pesan diperjelas:** bila cabang sudah dipilih tetapi tokennya belum ada,
  pesannya menyebut cabang tersebut ("Cabang SBY belum punya tautan form
  ber-token"), bukan "muat ulang halaman".
- 🧪 Tes UI: 4 tes baru (CV Online & FirstWork) — Admin Pusat tanpa cabang tidak
  melihat tombol tautan & tidak ada pesan reload; setelah memilih cabang,
  tautan mengarah ke token cabang itu.

## v2.118.1 — 18 November 2026 (Pembersihan pasca-Fase 3)

Bukan fitur baru — membuang sisa yang menyesatkan dan menutup celah kecil
yang ditemukan saat audit kode sendiri.

- 🐞 **Bulan laporan tidak lagi "diam-diam" salah.** `?month=2026-13` dulu
  dianggap bulan ini; sekarang endpoint laporan/ekspor/email/status menjawab
  **400** dengan pesan format `YYYY-MM`. Parameter kosong tetap berarti bulan
  ini.
- 🐞 **Parameter angka audit lintas cabang aman.** `days=abc` / `per_branch=`
  rusak tidak lagi memicu 500; nilai tak valid kembali ke default dan tetap
  dijepit ke batas atas/bawah.
- 🐞 **Pesan error DB tidak bocor ke klien.** Kegagalan memakai token
  break-glass kini hanya "*Gagal memakai token*"; detail driver/SQL dicatat
  di log server. Kegagalan mencatat jejak unduh tidak lagi menggagalkan CSV.
- 🐞 **Email SMTP_PORT salah ketik** tidak lagi melempar error sebelum
  mengirim; port tidak valid jatuh ke 587.
- 🧹 **Kode mati dibuang:** konstanta `DEFAULT_DAYS`, helper `monthlyCsv()`
  yang tak terpakai (tautan CSV sudah `<a href>` biasa), `branchLoading` di
  LogsView, dan impor `generate_display_id` yang tak dipakai di FirstWork.
- 📚 **Nomor bab panduan dirapikan:** TOC §12.11/12.12 dulu menunjuk ke
  bagian yang salah dan nomor ganda; kini §12.11–12.16 berurutan (Admin
  per-cabang, Identitas Cabang, Sumber Sheet, MFA, Panel Pusat, Laporan
  Bulanan) dan rujukan teks ikut diperbarui.
- ✅ Tes: 8 tes laporan bulanan (termasuk 400 untuk bulan rusak) + 8 tes
  break-glass lulus; 37 tes UI Dashboard/Logs lulus.

## v2.118.0 — 18 November 2026 (Fase 3c: Laporan bulanan lintas cabang)

- 📊 **Laporan Bulanan Pusat** dari panel 🏛: satu tabel per cabang berisi
  klaim BBM (jumlah + nominal + arsip), kasbon (jumlah + nominal), air minum
  (jumlah + terverifikasi), CV Online, dan FirstWork untuk bulan yang dipilih.
  Tombol **⬇ CSV** mengunduh satu berkas siap Excel (UTF-8 BOM, ada baris
  TOTAL).
- ✉️ **Kirim email opsional.** Bila server punya `SMTP_HOST`/`SMTP_PORT`/
  `SMTP_USER`/`SMTP_PASS`/`SMTP_FROM` (dan `SMTP_SSL=1` bila perlu), laporan
  bisa dikirim sebagai lampiran CSV. Tanpa konfigurasi, endpoint menjawab
  **503 `EMAIL_NOT_CONFIGURED`** dan tombol kirim dinonaktifkan — tidak ada
  klaim "terkirim" palsu.
- 🗓 **Pengingat bulanan.** Status per bulan mencatat kapan terakhir diunduh /
  dikirim; bulan yang belum pernah dibuat ditandai ⚠️ di dialog. Penjadwalan
  otomatis di server masih membutuhkan cron/SMTP dari ops — aplikasi tidak
  memasang cron sendiri.
- 🧩 **Gagal sebagian boleh:** DB cabang yang mati ditandai `partial/error`
  dan tetap muncul di CSV dengan catatan; cabang lain tidak ikut kosong.
- ✅ Tes: 9 tes backend (agregasi, isolasi DB mati, CSV, bulan invalid, 403,
  email belum dikonfigurasi/alamat salah, status) + 2 tes UI.

## v2.117.0 — 18 November 2026 (Fase 3b: Break-glass untuk aksi destruktif Pusat)

- 🛡 **Pusat tidak lagi bisa menghapus transaksi permanen dengan sekali klik.**
  Admin Pusat wajib **break-glass**: menulis alasan darurat (min. 15 karakter),
  verifikasi **PIN ulang (step-up)**, lalu sistem menerbitkan **token sekali
  pakai** yang terikat pada cabang + aksi + ID transaksi dan kedaluwarsa dalam
  5 menit.
- 🔐 **Token disimpan sebagai hash**, bukan teks mentah; dipakai tepat sekali
  (`used_at`), dan ditolak bila cabang/aksi/target tidak cocok atau sudah lewat
  waktu. Admin cabang tetap memakai alur hapus normal.
- 🧾 **Jejak audit + notifikasi in-app:** `break_glass_issue` dan
  `break_glass_use` (dengan alasan, penerbit, target) masuk `activity_logs`
  cabang sehingga Admin cabang melihatnya di Log. Riwayat izin juga tersedia
  lewat `GET /api/admin/break-glass`. Email/WA belum dikonfigurasi — tidak
  diklaim ada.
- 🖥 **UI:** tombol 🗑 Hapus milik Pusat membuka dialog alasan, lalu modal PIN
  bila grant step-up sudah habis; setelah token sah, penghapusan berjalan dan
  pesan sukses/penolakan ditampilkan.
- ✅ Tes: 8 tes backend (step-up, 403 admin cabang, alasan pendek, allowlist,
  token sekali pakai, kedaluwarsa, target/cabang salah) + tes UI alur Pusat vs
  Admin cabang.

## v2.116.0 — 18 November 2026 (Fase 3a: Audit log lintas cabang untuk Pusat)

- 🌐 **Filter "Semua cabang (Pusat)" di halaman Log.** Admin Pusat tidak perlu
  lagi berpindah cabang 12 kali untuk menjawab "siapa mengubah apa hari ini".
  Log dari seluruh DB cabang aktif digabung, diurutkan waktu, dan tetap
  menampilkan kolom **Cabang**.
- 🧩 **Gagal sebagian boleh.** DB satu cabang mati tidak mengosongkan layar:
  ringkasan menunjukkan cabang mana yang tidak terbaca, cabang lain tetap
  tampil (`GET /api/admin/audit-logs/all`).
- 🔍 **Detail snapshot tetap utuh.** Klik 🔍 pada baris gabungan membaca DB
  cabang asal (`GET /api/admin/audit-logs/all/<cabang>/<id>`) — old_data /
  new_data tidak diambil massal agar respons ringan.
- 📏 **Batas wajar:** 7 hari terakhir & maks. 50 entri per cabang (bisa
  diubah lewat parameter; batas keras 90 hari/200 entri). Admin cabang tetap
  memakai tampilan per cabang dan ditolak 403 di endpoint baru.
- ✅ Tes: 6 tes backend (gabungan, isolasi DB mati, filter, 403, detail) +
  3 tes UI (opsi Pusat, gabungan, detail per cabang).

## v2.115.0 — 18 November 2026 (Fase 2: register lintas cabang CV & FirstWork)

- 🌐 **Filter cabang untuk Admin Pusat** di **Registrasi CV Online** dan
  **Absensi FirstWork**: pilihan **Semua cabang** atau satu cabang. Chip status,
  angka "Hari Ini", dan umur antrean ikut menyesuaikan cabang yang dipilih.
  Role cabang (traineer, GA/HR, finance) tetap terkunci — filter tidak muncul.
- ⬇️ **Ekspor CSV mengikuti layar.** Unduhan sekarang membawa filter cabang,
  pencarian, dan referensi/user yang sedang aktif — bukan lagi selalu seluruh
  data. CSV tetap punya kolom **Cabang**, jadi satu file bisa memuat semua
  cabang untuk rekonsiliasi.
- 🔒 **Tidak bisa dibelokkan lewat URL.** `?branch=…` hanya berlaku untuk Admin
  Pusat; role cabang selalu dipaksa ke cabang sesinya di server (bukan sekadar
  menyembunyikan pilihan di UI).
- ✅ Tes: 6 tes ekspor lintas cabang (scope, pencarian, statistik) + 6 tes UI
  filter/cabang.

## v2.114.0 — 18 November 2026 (Fase 1: Panel Pusat — antrean semua cabang)

- 🏛 **Panel "Pusat" di Dashboard Admin.** Satu tabel menjawab "cabang mana
  yang perlu ditindak" tanpa membuka 12 dashboard: klaim BBM menunggu GA,
  klaim siap dicairkan, kasbon yang masih di driver (dengan nominal), LPJ
  terlambat > 7 hari, SPBU mismatch, air minum, CV Online, dan FirstWork.
  Klik angka → langsung pindah ke cabang itu di halaman antreannya.
- 🔌 **`GET /api/branches/overview`** — fan-out ringan ke DB tiap cabang,
  **cache 60 detik** (`?refresh=1` untuk angka langsung). DB satu cabang mati
  atau tabel lama belum ada **tidak** mematikan panel: sinyal itu ditandai
  "tidak tersedia" dan sisanya tetap tampil. Definisi antrean sama dengan
  badge sidebar & tab Laporan (tidak ada aturan baru).
- 🏷 **Badge sidebar Admin Pusat = total lintas cabang**, bukan cabang sesi —
  dihitung dari cache overview yang sama (satu fan-out untuk semua badge).
- 🧭 **Switcher cabang di topbar + banner konteks.** Saat Pusat membuka
  cabang, banner kuning menandai bahwa aksi tercatat atas nama cabang itu,
  bertahan walau halaman dimuat ulang, dan tombol **🏛 Kembali ke Pusat**
  membersihkannya.
- 🔐 **Hak lintas cabang hanya dari flag.** Cek nama `admin_master` di modul
  CV Online & FirstWork dihapus; `is_ho_admin` (`admin_all_branches` /
  username Pusat) satu-satunya sumber. Akun bernama itu tanpa flag kini
  fail-closed sebagai Admin cabang.
- ✅ Tes: 6 unit `branch_overview` (cache, scope, DB mati, partial), badge
  Pusat vs cabang, switcher/banner layout, panel Pusat di dashboard.
- 🧹 Overtime sengaja **tidak** dihitung sebagai antrean: tabelnya mencatat
  kehadiran, bukan status persetujuan — tidak ada "menunggu" yang jujur.

## v2.113.2 — 18 November 2026 (Rapikan CSV & tautan laporan lama — Fase 4)

- 🧾 **Satu helper CSV** (`frontend/src/utils/csv.js`) dipakai Rekap, Realisasi,
  Analisis, dan daftar user. Menutup bug lama: ekspor user membungkus semua sel
  dengan kutip tanpa meng-escape kutip di dalamnya, sehingga nama seperti
  `Budi "BS" Santoso` merusak kolom.
- 📊 **CSV laporan kini seaudit layarnya.** Rekap, Realisasi, dan Analisis
  mencantumkan periode, cakupan cabang, **dasar hitung berversi**
  (`bbm-scope-2`), dan waktu dibuat di kepala file — teksnya diambil dari
  `frontend/src/content/reportBasis.js`, sumber yang sama dengan kartu meta di
  layar, jadi file ekspor tidak bisa lagi berbeda penjelasan.
- 🔗 **Tautan laporan lama tidak kehilangan periode.** Bookmark berbentuk
  `/rekap?start_date=…&end_date=…` atau `/expenses?from=…&to=…` dulu
  kehilangan rentang tanggal setelah dialihkan ke `/cash`; sekarang parameter
  lama dipetakan ke `start`/`end`. Query `tab`/`view` tidak bisa dibelokkan.
- ✅ Tes baru: 4 tes helper CSV + 3 tes pemetaan tautan lama.

## v2.113.1 — 18 November 2026 (Rapikan menu laporan ganda GA & Admin)

- 🧹 **Grup sidebar "Laporan & Analisis" dihapus.** Sejak v2.100.0 *Rekap Klaim
  BBM*, *Realisasi Pengeluaran*, dan *Analisis BBM & Armada* sudah hidup sebagai
  tab **Laporan** di `/cash`, dan v2.105.0 merampingkan sidebar **finance** —
  tetapi GA dan Admin (termasuk Admin Pusat) masih melihat tiga menu yang
  menuju halaman yang sama. Kini semua role memakai satu pintu:
  **BBM, Kasbon & SPBU → tab Laporan**.
- 🔗 **Tautan lama tetap hidup** — `/rekap`, `/analytics`, `/expenses` tetap
  dialihkan ke `/cash?tab=laporan&view=…`, jadi bookmark, tautan WA/email, dan
  tombol "Analytics" di Dashboard GA tidak putus.
- 🧭 **Bantuan halaman dirapikan** — entri bantuan `/rekap`, `/expenses`, dan
  `/analytics` (tidak pernah cocok lagi setelah redirect) dihapus; rinciannya
  dirangkum di entri `/cash`.
- 🧪 **Tes** — sidebar admin & GA dikunci agar tidak lagi memunculkan laporan
  ganda; tes rute memastikan ketiga redirect tetap membawa `tab=laporan` +
  `view` yang benar.
- ℹ️ Tidak ada perubahan data atau endpoint — murni navigasi.

---

## v2.113.0 — 18 November 2026 (Registrasi CV Online)

Form baru **Registrasi CV Online** — konsepnya sama dengan Absensi FirstWork,
isinya mengikuti Google Form "Registrasi CV Online": sumber informasi & undangan,
data pribadi, latar pendidikan, pendidikan formal, dan pengalaman bekerja.

**Akses**
- Hanya `traineer`, `ga_hr`, dan `admin` (termasuk Admin Pusat) yang dapat
  melihat data. Traineer & Admin memverifikasi/menolak; GA/HR hanya melihat
  dan mengekspor.
- Form publik tanpa login di `/app/cv-online-form?cabang=<KODE>&t=<token>` —
  token per cabang, sama seperti FirstWork. Tautan cabang A tidak bisa dipakai
  mengirim isian atas nama cabang B.

**Teknis**
- `modules/cv_online_schema.py` — tabel `cv_online_submissions`,
  `cv_online_events`, `cv_online_branch_forms` (idempoten tiap startup).
- `modules/routes_cv_online.py` — info form publik, submit (rate limit per IP,
  token cabang, validasi pilihan baku, persetujuan S&K wajib), daftar/detail,
  verifikasi/tolak/buka ulang, ekspor CSV, tautan+QR per cabang, hapus data uji.
- Frontend: `CvOnlineFormView.vue` (4 langkah + draf otomatis) dan
  `CvOnlineView.vue` (statistik, filter, detail, tombol WhatsApp, riwayat).
- Menu "Registrasi CV Online" + badge antrean; rute `/cv-online`.
- Tes: `tests/test_cv_online.py`, `CvOnlineView.test.js`, dan uji rute.

---

## v2.112.0 — 17 November 2026 (Verifikasi Dua Langkah / MFA TOTP)

Login kini bisa memakai **faktor kedua**: kode 6 digit dari aplikasi
authenticator (Microsoft Authenticator, Google Authenticator, Authy, dsb.).
Tidak ada email/SMS — tabel `users` memang tidak menyimpan kontak, jadi TOTP
adalah jalur paling murah dan tidak butuh vendor baru.

**Kebijakan fleksibel untuk Admin** (Pengaturan → 🔐 MFA):
- `Nonaktif` — kill switch; tidak ada yang diminta, termasuk yang sudah mendaftar.
- `Opsional` — user boleh mendaftar sendiri dari Profil Saya.
- `Wajib untuk role terpilih` — **default semua role kecuali marketing, ob,
  driver** (chief_driver tetap wajib).
- Masa tenggang (default 7 hari) agar kebijakan baru tidak mengunci massal;
  set `0` untuk menegakkan segera.
- Daftar status per user + tombol **Reset MFA** (wajib step-up PIN + audit).

**Teknis**
- `modules/mfa.py` — TOTP RFC 6238 (SHA1/6 digit/30 detik), toleransi ±1 step,
  anti-replay `users.mfa_last_step`, enkripsi rahasia encrypt-then-MAC dengan
  stdlib (kunci `MFA_ENC_KEY`), kode pemulihan sekali pakai (hash SHA-256).
- `modules/mfa_schema.py` — kolom `users.mfa_*`, tabel `mfa_recovery_codes`,
  kunci `system_config` (idempoten dijalankan tiap startup).
- `modules/routes_mfa.py` — login dua langkah (`/api/auth/mfa/verify`,
  `enroll/start|confirm`), self-service (`status`, `setup`, `disable`,
  `recovery/regenerate`), admin (`/api/security/mfa/*`).
- `modules/routes_spa.py` — PIN benar → sesi *pending* (tanpa `user_role`);
  `/api/auth/me` melaporkan `mfa_pending` sehingga SPA membuka `/mfa`.
- Rate limit kode: 5 gagal / 5 menit → lockout 15 menit per IP+username.
- Frontend: halaman `/mfa` (verifikasi, pendaftaran QR, kode pemulihan, panduan
  Microsoft Authenticator), kartu MFA di Profil Saya, seksi MFA di Pengaturan.
- Tes: 23 unit backend (`tests/test_mfa.py`) + 6 unit frontend
  (`MfaView.test.js`) + perluasan tes auth store.

**Catatan rilis:** default `required_roles` + tenggang 7 hari. Setelah tenggang,
user role wajib yang belum mendaftar diminta mendaftar saat login. Admin pusat
dapat mengubah kebijakan kapan saja; `Nonaktif` berfungsi sebagai kill switch.

---

## v2.111.0 — 17 November 2026 (OCR NIK lebih kuat: nilai dari crop label)

Laporan lapangan: NIK masih terbaca salah setelah v2.110.0.

Tambahan pada pipeline OCR (`modules/ktp_ocr.py`):

- Nilai NIK kini dibaca dari **crop kata-kata di kanan label** `NIK`
  (multi-scale upscale 3–4x + unsharp + whitelist angka + PSM 7/8/13).
- Validasi **tanggal lahir** (`DD MM YY`, `+40` untuk perempuan) sebagai
  penapis/penimbang kandidat — kandidat yang tidak cocok tanggal dilipat bobotnya.
- Penggabungan kandidat memakai bobot varian + ROI/token + konsistensi
  tanggal, lalu memilih nilai tertinggi.

---

## v2.110.0 — 17 November 2026 (OCR KTP lebih akurat)

Laporan lapangan: hasil OCR KTP masih sering salah. Setelah diuji pada foto
KTP asli, masalahnya memang nyata: model bawaan `tesseract-ocr-ind` yang
dipakai adalah **tessdata_fast** (ind 1,1 MB), dan praprosesnya hanya satu
jalur sederhana.

**Mesin:** image kini memasang model **tessdata_best** (ind 7,9 MB, eng
15 MB, diunduh saat build Dockerfile) sebagai pengganti model fast.

**Algoritma** (`modules/ktp_ocr.py`) diperbarui menjadi voting lintas varian:

- Empat varian gambar dibaca berurutan — `gray` (autocontrast), `sharp`
  (unsharp mask), `bin` (ambang adaptif lokal, meredam pola guilloche &
  hologram), dan `plain` (tanpa autocontrast) — lalu berhenti begitu NIK &
  nama terkumpul.
- NIK diambil dari area di kanan label "NIK" (whitelist angka) dan divoting
  dengan bobot: `sharp` 3, `bin` 2, `gray`/`plain` 1. Kandidat dibersihkan
  dari kekeliruan karakter umum (O→0, l→1, S→5, B→8, Z→2, G→6) dan
  difilter tanggal lahir sebelum dipilih.
- Nama diambil dari baris "Nama" halaman penuh (ROI hanya cadangan, karena
  crop sering memotong huruf), dibersihkan dari label sisa dan artefak satu
  huruf di ujung.
- Bila belum lengkap, dicoba rotasi 90/180/270 untuk foto HP yang miring
  atau tegak.

**Hasil pengujian** pada sampel KTP asli + 7 varian rusak (miring, blur,
JPEG, gelap, low-res, telepon): NIK 8/8 benar (sebelumnya 6/8), nama pada
sampel asli kini lengkap dan bersih. Waktu rata-rata ~1,5 detik per scan
(berhenti lebih cepat bila keyakinan sudah kuat).

---

## v2.109.1 — 17 November 2026 (Perbaiki OCR KTP yang selalu ditolak CSRF)

Laporan lapangan: tombol/scanner OCR di form FirstWork "tidak berfungsi".
Ternyata bukan mesin OCR-nya — Tesseract sehat dan membaca KTP sintetis
dengan benar — melainkan **permintaan OCR selalu ditolak CSRF sebelum
sempat diproses**.

`/api/first-work/ocr-ktp` adalah helper untuk form publik, tetapi tidak ikut
didaftarkan di `CSRF_EXEMPT_PREFIXES` padahal endpoint submit publik
(`/api/first-work/public`) sudah. Akibatnya:

- Pendaftar anonim: OCR jalan normal.
- Traineer/Admin yang membuka form sambil login: setiap POST ditolak
  **400 dalam 0 ms** dengan pesan "CSRF token tidak valid", sehingga fitur
  terlihat rusak justru saat diuji petugas.

Perbaikan: endpoint OCR kini dikecualikan dari CSRF seperti submit publik.
Pengamannya tetap: token cabang wajib, rate limit per IP, hanya JPG/PNG,
maksimal 5 MB, dan file tidak disimpan.

Sekalian: kuota OCR dinaikkan **6 → 10 per 10 menit per IP**, disamakan
dengan kuota submit. Satu kantor biasanya keluar lewat satu IP NAT, jadi
kuota 6 terlalu cepat habis saat beberapa pendaftar memindai KTP berurutan.

---

## v2.109.0 — 17 November 2026 (KTP dulu di form FirstWork, fitur PO dibuang)

Dua hal yang sama-sama soal urusan lapangan: pendaftar FirstWork tidak lagi
mengetik NIK sebelum KTP-nya dipindai, dan GA tidak lagi punya menu Pengadaan
yang memang tidak dipakai.

**Form FirstWork: scan KTP dulu, NIK & nama menyusul.** Selama ini langkah
Identitas (upload KTP) ada di urutan terakhir, sehingga OCR — yang justru
paling berguna saat NIK belum diisi — tidak pernah kepakai: pendaftar sudah
mengetik semuanya secara manual sebelum sampai ke langkah itu. Urutannya
sekarang:

1. **Identitas** — scan/foto KTP lebih dulu, baru NIK & nama.
2. **Kontak & Referensi** — HP, email, pendidikan, referensi.
3. **Ringkasan** — periksa data, centang persetujuan, kirim.

OCR dijalankan otomatis begitu hasil pindai dikonfirmasi lewat tombol
**Rapikan** (koreksi perspektif). Hasil OCR hanya mengisi kolom yang masih
kosong dan selalu bisa dikoreksi; tidak ada pengisian diam-diam. Bila NIK 16
digit dan nama sudah lengkap, OCR tidak dijalankan ulang. Unggahan PDF tidak
bisa dibaca otomatis — form menampilkan petunjuk untuk mengisi manual. Batas
berkas 12 MB untuk gambar (PDF 5 MB), dan langkah Identitas tidak bisa
dilewati tanpa KTP.

**Fitur PO (Pengadaan) dihapus.** Modul pengadaan tidak dipakai GA
(`purchase_orders` berisi 0 dokumen), jadi dibuang utuh alih-alih
disembunyikan:

- Menu sidebar, route `/procurement`, dan halaman ProcurementView hilang.
- Backend `modules/routes_procurement.py` beserta registrasi route dan
  pembuatan skema di `app.py` dihapus.
- Kategori **Pembelian Barang (PO)** hilang dari Rekap Pengeluaran — kartu,
  kolom tabel, rincian bulanan, CSV, dan basis perhitungan. Total realisasi
  sekarang murni **LPJ sah + voucher rekanan** (kasbon tetap dana muka).
- Tes, smoke, `overall_check.sh`, README, dan panduan pengguna ikut
  disesuaikan.

Tabel DB `suppliers`, `purchase_orders`, `po_items`, dan `po_receipts`
sengaja **tidak** di-drop — dibiarkan kosong dan tidak dipakai, agar tidak ada
operasi destruktif tanpa perlu.

---

## v2.108.2 — 13 November 2026 (Hapus data uji & demo per cabang)

Dua keluhan lapangan sekaligus: data uji tidak bisa dibuang, dan Admin Pusat
tidak bisa merapikan data demo di cabang lain.

**Data uji FirstWork bisa dihapus (admin & traineer).** Modul FirstWork sama
sekali tidak punya jalur hapus — satu kiriman uji ("UJI COBA", HP
081234567890) menetap selamanya dan hanya bisa dibuang lewat SQL manual,
padahal traineer yang menjalankan gladi resik justru yang membuatnya.
Sekarang ada `DELETE /api/first-work/<id>`:

- Wajib konfirmasi eksplisit `{"confirm": "HAPUS"}`.
- Cabang dikunci seperti endpoint lain: traineer/admin cabang hanya data
  cabangnya; Admin Pusat (`admin_master` atau flag `admin_all_branches=1`)
  semua cabang.
- Traineer hanya boleh menghapus data **belum final** (`submitted`/`rejected`).
  Data `verified` adalah arsip resmi — hanya Admin yang boleh menghapus.
- File KTP ikut dihapus dari disk, dibatasi ke folder unggahan (tidak bisa
  keluar lewat nama file aneh).
- Jejak audit ditulis lebih dulu ke `activity_logs` dengan NIK/HP tersamar.

Di UI, tombol 🗑️ Hapus Data muncul di detail FirstWork sesuai hak di atas.

**Demo per cabang: bersihkan tanpa ganti cabang.** Penanaman demo sudah bisa
per cabang (🧪 Demo), tetapi pembersihannya hanya berlaku untuk cabang sesi —
Admin Pusat bisa menanam ke MLG tetapi tidak bisa membersihkannya dari
Pengaturan. Sekarang ada `POST /api/branches/<code>/clean-demo` (Admin Pusat)
dan tombol 🧹 Demo di baris cabang. Hanya baris demo yang disentuh
(`DEMO-*`, `is_dummy=1`).

**Seed demo benar-benar idempoten.** `INSERT IGNORE` dipakai tanpa kunci unik,
jadi setiap klik "Buat Data Demo" menambah 2 transaksi dummy lagi (MLG sempat
punya 4 baris). Diganti `INSERT ... SELECT ... WHERE NOT EXISTS`, dan tes lama
yang mengunci perilaku `INSERT IGNORE` ikut diperbarui.

Tes: `tests/test_first_work_delete.py` (15) dan
`tests/test_branch_clean_demo.py` (10).

---

## v2.108.1 — 13 November 2026 (Validasi server trip & bukti foto)

Uji skenario form driver menemukan jalur API yang masih bisa melewati
validasi form. Perbaikan ini menutup celah tersebut tanpa mengubah alur
normal driver.

- 🗺️ **Trip divalidasi di server.** Tanggal harus `YYYY-MM-DD`, KM awal/akhir
  harus angka, KM akhir tidak boleh lebih kecil dari KM awal, dan minimal
  satu rute dengan lokasi berangkat & tujuan wajib ada. Sebelumnya trip
  kosong bisa tersimpan lewat API.
- ✅ **Verifikasi/penolakan trip tidak lagi buta status.** Trip yang sudah
  diverifikasi atau ditolak tidak bisa diproses ulang; endpoint menjawab
  409, bukan "sukses" palsu.
- 📊 **Anomali laporan dihitung nyata.** `/api/analytics/data` tidak lagi
  mengembalikan `anomaly_count: 0` hardcode; angka mengikuti filter periode,
  driver, dan kendaraan.
- 🖼️ **Foto bukti BBM divalidasi isinya.** File teks yang diberi ekstensi
  `.jpg` kini ditolak 400 dan file rusak dihapus; sebelumnya hanya ekstensi
  yang diperiksa.
- 🧪 **Uji 3 bulan.** 100 transaksi sintetis (50 klaim, 40 voucher, 10 LPJ)
  tersebar 14 Agu–12 Nov 2026 untuk menguji laporan, riwayat, dan rapor.

## v2.108.0 — 13 November 2026 (Klarifikasi alur BBM, verifikasi penuh anomali, KM awal kendaraan)

Audit uji voucher menemukan tiga hal yang membuat user ragu: istilah BBM,
Voucher Rekanan, Kasbon & LPJ, Subsidi Tepat, dan Laporan terlihat mirip;
voucher ber-flag anomali tidak punya jalan keluar di UI; dan kendaraan
operasional tidak punya KM awal sehingga ODO mulai dari 0.

- 🧭 **Panduan alur di aplikasi.** Komponen `FlowGuide` menjelaskan lima
  istilah dengan pola **Intinya / Kapan / Di mana**. Muncul di atas form
  driver dan meja kerja `/cash`; tab diberi sublabel tegas: BBM (klaim tunai),
  Voucher Rekanan (tagihan SPBU mitra), Kasbon & LPJ (uang muka), Subsidi
  Tepat (data SPBU), Laporan (melihat hasil). Glosarium dan panduan halaman
  ikut diperbarui.
- ✅ **F1 — voucher anomali tidak buntu.** `POST /api/voucher/verify/<id>`
  kini membaca `anomaly_cleared_by`: flag anomali yang belum diperiksa tetap
  ditolak 409 (`ANOMALY_NEEDS_CLEAR`), tetapi setelah GA menjalankan
  pemeriksaan penuh (step-up PIN) verifikasi dilanjutkan. Panel voucher
  menampilkan badge **⚠ Anomali** dan tombol **🛡 Verifikasi penuh** yang
  menjalankan pembersihan anomali + verifikasi dalam satu alur. Endpoint
  pembersihan anomali kini juga menerima role `admin`.
- 🔏 **F2 — registri dokumen satu versi.** PDF yang diunduh ulang
  menghasilkan hash berbeda untuk nomor dokumen yang sama. `register_pdf`
  kini menghapus versi lama untuk `(doc_type, doc_no, branch_code)` sebelum
  menyimpan hash terbaru, sehingga registri tidak menumpuk dan audit tahu
  versi resmi.
- 🚙 **KM awal kendaraan.** Kolom baru `vehicles.initial_odo_km` (idempoten
  di master + semua cabang). Bisa diisi di **Pengaturan → Kendaraan** atau
  **Aset & Pemeliharaan → Kendaraan** (odometer aset disinkronkan). Profil
  driver mengembalikan `initial_odo_km` + `last_odo_km`; form BBM dan Trip
  menampilkan acuan dan mengisi ODO awal secara otomatis. Mengubah KM awal
  tidak menulis ulang riwayat transaksi.
- 🧹 **Data uji.** Riwayat transaksi BBM produksi dibersihkan untuk pengujian
  fresh; data non-BBM (air minum, overtime, aset) tidak disentuh.
- ✅ Tes: kasus verifikasi voucher setelah anomali dibersihkan, dedupe
  registri dokumen, tombol Verifikasi penuh di panel voucher, dan acuan KM
  awal di aplikasi driver.

---

## v2.107.0 — 13 November 2026 (Voucher rekanan: label SPBU, bukan jenis transaksi baru)

SPBU mitra menyerahkan voucher + blanko ke driver; kantor membayar mitra per
periode. **Transaksi tidak dipisah menjadi jenis baru** — baris BBM tetap
`CLAIM` seperti biasa. Yang membedakan hanya label SPBU: **rekanan = voucher**,
**non-rekanan = cash**. Dengan begitu laporan BBM tetap satu alur, sementara
pembayaran ke mitra ditangani tagihan periode.

- ⛽ **Driver — mode Klaim / Voucher.** Di tab **BBM** ada tombol mode. Pada
  mode voucher, driver mengisi **nama SPBU mitra**, **nomor nota**, liter dari
  nota, dan foto yang sama seperti klaim (ODO sebelum, nota + ODO, struk).
  Nominal **tidak diisi driver**: server menghitung **nilai voucher cabang +
  kode harian unik** (satu kode per hari per cabang) dan menyimpannya per
  transaksi agar histori tidak berubah saat harga diperbarui.
- 🔒 **Anti dobel.** Voucher ditolak bila kombinasi driver + nopol + tanggal +
  ODO sudah ada, atau **nomor nota** yang sama sudah dipakai di hari itu.
  Voucher wajib bernomor nota dan berliter; tanpa itu server menolak.
- ✅ **Verifikasi GA → tagihan Finance.** Voucher tidak masuk antrean klaim
  kasbon (tidak ada pencairan ke driver). GA memverifikasi lewat tab baru
  **🎟 Voucher Rekanan** di `/cash`; Finance memilih voucher terverifikasi,
  membuat **tagihan periode** (mingguan/bulanan) dengan nomor invoice, lalu
  menandai **dibayar**. Tagihan yang masih draft bisa dibatalkan dan
  voucher-nya kembali ke antrean.
- 🧾 **Dokumen.** `GET /api/voucher/usage/<id>/pdf` — bukti pemakaian satu
  voucher (driver, kendaraan, SPBU mitra, nomor nota, nilai, kode harian,
  foto); `GET /api/voucher/settlements/<id>/pdf` — berita acara rekonsiliasi
  periode (rincian voucher + total + tanda tangan). Keduanya tercatat di
  `document_registry`.
- 📊 **Laporan tidak dobel.** Voucher dihitung **sekali** sebagai beban BBM
  saat statusnya sah (`verified_ga`/`archived`). Pembayaran tagihan ke mitra
  adalah **kas keluar**, bukan beban baru. Ember klaim/kasbon, antrean
  pencairan, badge GA, dan daftar "siap cair" mengecualikan baris voucher
  (`COALESCE(voucher_value, 0) = 0`), sedangkan Rekap & Realisasi memakai
  kategori **Voucher** tersendiri.
- ⚙️ **Settings.** Nilai voucher default cabang **Rp 130.000** bisa diubah di
  **Pengaturan → Voucher Rekanan**; perubahan hanya berlaku untuk transaksi
  berikutnya.
- 🗄 **Skema aditif.** Kolom `voucher_value`, `daily_code`, `voucher_partner`,
  `nota_no`, `settlement_id`, `settled_at`, `settled_by` + tabel
  `voucher_settlements`, idempoten di master dan tiap DB cabang. Tidak ada
  perubahan enum `transaction_type`.
- ✅ Tes baru: `tests/test_voucher.py` (16 kasus: config, ringkasan, verifikasi,
  tagihan, kunci anti dobel, PDF), plus penyesuaian `test_bbm_scope`,
  `test_expenses`, `test_nav_badges`, `test_bbm_action_queue`, dan tes frontend
  `VoucherPanel.test.js`.

---

## v2.106.0 — 13 November 2026 (Dokumen per kasbon & arsip yang bisa diselesaikan)

Tindak lanjut audit finance: modul kasbon satu-satunya yang tidak punya
dokumen per transaksi, dan aksi arsip punya endpoint tetapi tidak punya
tombol di UI.

- 📄 **PDF per kasbon.** Route baru `GET /api/cash/<id>/pdf` + kelas
  `CashReceiptPDF` menghasilkan bukti resmi satu kasbon: nomor, driver,
  rincian nominal (dasar + kode unik + total), alur ACC GA → ACC Finance →
  serah terima, LPJ terkait, dan tiga tanda tangan (Finance, GA, Driver).
  Tombol **📄 PDF** ada di setiap baris kasbon dan di modal **👁 Detail**.
  Kop mengikuti cabang sesi; hash dokumen dicatat ke `document_registry`.
- 🗄 **Arsip klaim bisa diselesaikan dari UI.** Klaim berstatus `os_finance`
  (sudah dibayar) kini punya tombol **🗄 Arsipkan klaim** di modal detail —
  memakai endpoint `POST /api/queue/archive/<id>` yang sebelumnya tidak
  pernah dipanggil frontend. Setelah diarsipkan, status menjadi **Selesai**
  dan dokumen tetap tersedia di **✅ Sudah diproses**.
- 🧭 **Daftar kosong tidak lagi buntu.** Bila tab **Masuk/Siap dicairkan**
  kosong tetapi ada riwayat, muncul tombol **Buka ✅ Sudah diproses (N)**
  sehingga dokumen transaksi lama tetap bisa ditemukan.
- ✅ Tes baru: `tests/test_cash_pdf.py` (PDF, 404, 401, 403), kasus
  `CashReceiptPDF` di `test_pdf_header_layout.py`, serta tes tombol PDF
  kasbon & arsip di `CashView.test.js` / `BbmKasbonPanel.test.js`.

---

## v2.105.0 — 13 November 2026 (Audit & perampingan frontend finance)

Audit fitur role **finance** menemukan tiga hal: menu laporan ganda, satu kartu
dashboard dengan label/link keliru, dan deep link yang tidak reaktif.

- 🧹 **Menu finance dirampingkan 7 → 4 item.** *Rekap Klaim BBM*, *Realisasi
  Pengeluaran*, dan *Analisis BBM & Armada* tidak lagi menjadi menu terpisah
  untuk finance — ketiganya sudah tersedia di dalam **BBM, Kasbon & SPBU →
  tab Laporan**. Tidak ada fitur yang hilang, hanya duplikasi menu.
- 🐞 **Kartu dashboard keliru dihapus.** Kartu *“Klaim menunggu LPJ”* memakai
  angka `finance_pending` yang sebenarnya menghitung `transactions` status
  `os_finance` — yaitu klaim yang **sudah dibayar**, bukan antrean kerja — dan
  menautkan ke tab kasbon. Prioritas finance kini tepat tiga: klaim siap
  dicairkan, kasbon menunggu finance, air minum menunggu.
- 🏷️ **Badge finance yang menyesatkan dibuang.** `finance_pending` (klaim
  sudah dibayar) dan `approvals_pending` (finance tidak punya halaman ACC)
  tidak lagi dihitung server — lebih hemat dua query per poll badge.
- 🔗 **Deep link `/cash?tab=&view=` kini reaktif.** Sebelumnya parameter hanya
  dibaca saat mount, sehingga klik menu laporan/redirect `/rekap`,
  `/expenses`, `/analytics` saat sudah berada di `/cash` tidak berpindah tab.
- ✅ Tes diperbarui: `tests/test_nav_badges.py`, `AppLayout.test.js`,
  `FinanceDashboard.test.js`.

---

## v2.104.0 — 12 November 2026 (Fase 3 selesai: angka → baris → aksi)

- 🎯 **Setiap KPI bisa diklik ke daftar baris sumber.** Baris KPI baru di
  meja kerja BBM: *Klaim dibayar · LPJ sah · Kasbon cair · Dana di driver*,
  semuanya dari `/api/bbm/workspace/summary` (definisi tunggal
  `modules/bbm_scope.py` — bukan angka terpisah). Klik kartu → tab operasional
  terbuka dengan daftar **terfilter** (mis. "Klaim dibayar" → tab BBM →
  riwayat → jenis CLAIM; "Dana di Driver" → tab Kasbon → hanya kasbon
  `FUNDS_WITH_DRIVER`/`LPJ_SUBMITTED`).
- 🖱️ Kartu di laporan **Realisasi** (Kasbon Cair, Realisasi LPJ, Sisa Kasbon)
  ikut bisa diklik. Kartu **Pembelian Barang** sengaja tidak — belum ada
  daftar operasional PO di meja kerja ini, jadi tidak ada baris tujuan.
- 🚨 **Antrean "Perlu Tindakan" membawa baris nyata, bukan hanya jumlah.**
  Setiap item bisa dibuka; baris menua tampil beserta umurnya, dan GA bisa
  langsung **Verifikasi Klaim** atau **Approve/Tolak LPJ** dari antrean.
  Aksinya memakai endpoint + step-up PIN yang **sudah ada** — tidak ada jalur
  uang baru, dan peran tetap menentukan tombol mana yang tampil.
- 🔴 **Antrean keempat: SPBU mismatch.** Aturannya **bukan aturan baru** —
  ini verdict yang sudah ditulis mesin auto-match
  (`transactions.subsidy_match = 'mismatch'`, `modules/routes_subsidy.py::_judge`:
  volume/nominal di luar toleransi). Antrean hanya membacanya; klaim yang
  sudah ditutup (arsip/ditolak) tidak dihitung. `no_record` sengaja tidak
  masuk antrean: itu berarti tidak ada kandidat SPBU sama sekali (bisa karena
  data belum ditarik), bukan selisih angka.
- 🧹 **Phase 4 (rapikan duplikasi):** definisi "LPJ sah" pada drill-down
  Realisasi kini diambil dari `bbm_scope.LPJ_VALID_STATUSES` (bukan ditulis
  ulang), lewat helper baru `bbm_scope.statuses_in()`. `/api/finance/bbm`
  mendapat parameter `type` (additive) supaya daftar bisa disaring per jenis.
- 🖨️ **PDF Rekap & CSV Rekap membawa meta**: dasar hitung, cabang, dan waktu
  dibuat — file export bisa diaudit sendiri tanpa membuka UI.
- 🧪 Tes: `tests/test_bbm_action_queue.py` (10 — ambang, cutoff, baris nyata,
  batas payload, mismatch membaca verdict yang sudah ada), `BbmWorkspaceKpi`
  (4), `CashView` (5 baru), `ExpensesView` (1 baru), `branch_scope` (11 baru —
  modul ini tadinya **tanpa tes** padahal ia penjaga satu-satunya di jalur
  laporan lintas-cabang). Full: **1244 pytest +
  307 vitest** hijau.
- 🐛 Test basi diperbaiki: `SettingsView` menyangkar 8 seksi padahal sudah 9
  (seksi *Deploy* masuk sejak v2.98.1) — selama ini merah di suite penuh.

## v2.103.0 — 12 November 2026 (Antrean “Perlu Tindakan” di meja kerja BBM)

- 🚨 **Panel Perlu Tindakan** di atas tab `/cash`: klaim menunggu verifikasi GA
  (> 2 hari), dana di driver yang LPJ-nya belum masuk (> 14 hari), dan LPJ
  menunggu verifikasi (> 7 hari). Umur dihitung dari waktu sekarang — bukan
  dari periode laporan — karena ini antrean kerja, bukan angka periode.
- 🔗 Setiap item hanya **menunjuk tab tujuan** (BBM / Kasbon & LPJ); aksi uang
  tetap lewat endpoint dan step-up yang sudah ada — tidak ada jalur baru.
- 📊 Kartu **Dana di Driver** di Realisasi kini bisa diklik untuk membuka
  antrean kasbon.
- 🧪 Tes kontrak `tests/test_bbm_action_queue.py`: ambang, cutoff, status yang
  dihitung, dan item kosong tidak menggeser item lain; tes UI untuk panel dan
  klik kartu.
- ⚠️ Tidak menghitung mismatch SPBU: di data saat ini `subsidy_match` hanya
  `linked`/kosong, sehingga aturan mismatch belum punya bukti untuk diuji.

## v2.102.0 — 12 November 2026 (Satu periode untuk semua laporan di /cash)

- 📅 **Context bar periode bersama** di tab Laporan: Rekap, Realisasi, dan
  Analisis kini memakai rentang tanggal yang sama — sebelumnya Rekap/Analisis
  default 30 hari sementara Realisasi default YTD, sehingga tiga tab bisa
  menampilkan angka dari periode berbeda tanpa disadari.
- 🔖 Periode tersimpan di URL (`?tab=laporan&start=…&end=…`) — bookmark dan
  refresh menampilkan angka yang sama.
- 📊 Realisasi memetakan rentang tanggal ke tahun + bulan; rentang lintas tahun
  dipotong ke tahun akhir dengan peringatan eksplisit, bukan diam-diam.
- 🧹 Filter tanggal ganda di tiga laporan dihapus. Filter driver/nopol/jenis
  (Rekap) dan pemilih cabang (Realisasi) tetap.
- ℹ️ Tidak ada pemilih cabang semu di bar: Rekap & Analisis memang ter-scope
  cabang sesi di server, jadi pilihan cabang hanya muncul di Realisasi.

## v2.101.0 — 12 November 2026 (Rekap Klaim BBM: definisi final, bukan hanya arsip)

- 📋 **Rekap Klaim BBM kini menjawab pertanyaan yang sama dengan Realisasi.**
  Definisi resmi: klaim `CLAIM` yang sudah dibayar (`os_finance`/`archived`)
  + LPJ kasbon yang sah (`verified_ga`/`archived`). Sebelumnya hanya baris
  `archived`, sehingga klaim yang sudah dibayar tapi belum diarsipkan — dan
  seluruh LPJ yang sah — tidak pernah muncul di Rekap.
- 🖨️ **PDF Rekap & engine memakai definisi yang sama** (`get_rekap_data`),
  jadi layar, CSV, dan PDF tidak lagi berbeda angka.
- 🏷️ Label diperjelas: "Klaim Final", dengan basis & pengecualian tertulis di
  header laporan.
- 🧪 Tes kontrak `rekap_scope_sql` ditambahkan: wajib memuat kedua kelompok
  status final dan tidak memuat `pending`/`rejected`.
- ⚠️ Angka Rekap akan **naik** setelah rilis ini — koreksi cakupan, bukan
  duplikasi. Tidak ada perubahan data.

## v2.100.1 — 12 November 2026 (Satu definisi angka BBM/kasbon/LPJ)

- 📐 **`modules/bbm_scope.py`** — satu sumber definisi metrik. Rekap, Realisasi,
  dan Analisis kini memakai pembangun query yang sama, sehingga tidak lagi
  menjawab pertanyaan yang sama dengan tiga angka berbeda.
- 🚗 **Dana di driver akhirnya terhitung.** Kasbon cair = `handover_at` terisi,
  bukan hanya status `COMPLETED`; kasbon yang masih di driver
  (`FUNDS_WITH_DRIVER`/`LPJ_SUBMITTED`) tampil sebagai `outstanding` di
  Realisasi dan Analisis, bukan hilang sampai LPJ disetujui.
- 📋 **LPJ sah = `verified_ga`/`archived`.** Sebelumnya semua LPJ non-rejected
  (termasuk yang belum diverifikasi) sudah dihitung sebagai realisasi.
- ➕ **`GET /api/bbm/workspace/summary`** — ringkasan satu periode: klaim per
  ember status, LPJ diajukan vs sah, kasbon diajukan/cair/selesai/outstanding,
  plus `meta.basis_version` agar laporan dapat ditelusuri.
- 🧪 `tests/test_bbm_scope.py` mengunci definisi dan identitas
  `kasbon cair = selesai + outstanding`.
- ⚠️ Angka **Sisa Kasbon/Dana di Driver akan naik** setelah rilis ini — itu
  koreksi, bukan anomali: uang yang sudah diserahkan memang sudah keluar.

## v2.100.0 — 12 November 2026 (Satu meja kerja: laporan masuk ke BBM, Kasbon & SPBU)

- 🧭 **Tab "Laporan" di `/cash`** — Rekap Klaim BBM, Realisasi Pengeluaran, dan
  Analisis BBM & Armada kini dirender di dalam meja kerja operasional sebagai
  sub-tab. Tab BBM / Kasbon & LPJ / SubsidiTepat tidak berubah.
- 🔗 **Tautan lama tetap hidup** — `/rekap`, `/expenses`, `/analytics` dialihkan
  ke `/cash?tab=laporan&view=…` dengan query lama dibawa, jadi bookmark dan
  tautan yang sudah beredar tidak putus.
- 🔒 **Isolasi cabang tidak berubah** — sub-tab Realisasi tetap khusus
  Finance/Admin, dan Finance cabang tetap terkunci ke cabangnya (v2.99.1).
  Sub-tab yang tidak boleh dilihat role tidak dirender sama sekali.
- 📦 **Dimuat malas** — halaman laporan di-`defineAsyncComponent` supaya tab
  BBM tidak menanggung chart.js.
- ℹ️ **Fase 1 belum menyamakan definisi/filter** antarhalaman — itu Fase 2
  (`docs/internal/DESIGN_BBM_WORKSPACE_20261112.md`).

## v2.99.1 — 12 November 2026 (Realisasi Pengeluaran: isolasi cabang Finance)

- 🔒 **Finance cabang tidak lagi bisa membaca cabang lain.** `/api/expenses/recap`
  dan `/api/expenses/detail` dulu hanya membatasi *role*, lalu menerima
  `?branch=` apa pun — termasuk `ALL`. Kini Finance cabang terkunci ke cabang
  sesinya: `ALL` atau kode cabang lain → **403**, dan daftar cabang yang
  dikirim ke UI hanya cabangnya sendiri.
- 🎯 **Default cabang mengikuti sesi, bukan SBY.** Sebelumnya Finance cabang
  mana pun yang membuka halaman tanpa parameter menerima data **Surabaya**.
  Kini default = cabang sesi (fail-closed 403 bila sesi tidak punya cabang).
- 🏢 **Yang boleh lintas cabang hanya Admin Pusat dan Finance HO**
  (`finance_hu`, dapat ditambah lewat `FINANCE_HO_USERNAMES`). Admin cabang
  tetap terbatas pada `managed_branches`/suffix username-nya.
- 🧾 **Berita Acara SPBU ikut ter-scope cabang.** Registry BA ada di DB master
  dan sebelumnya menampilkan 25 BA terakhir **semua cabang** — termasuk PDF-nya
  (nama driver, nopol, liter, nominal). Kini BA baru menyimpan `branch_code`;
  Finance cabang hanya melihat/mengunduh BA cabangnya, Admin Pusat/Finance HO
  melihat semua. BA lama tanpa `branch_code` tidak ditampilkan ke cabang
  (fail-closed) sampai dibuat ulang.
- 🧩 Aturan ini dipusatkan di `modules/branch_scope.py` agar endpoint laporan
  berikutnya memakai cakupan yang sama.

## v2.99.0 — 12 November 2026 (Laporan & analisis: definisi, rekonsiliasi, drill-down)

- 🧾 **Identitas laporan di tiga halaman.** Rekap, Realisasi Pengeluaran, dan
  Analisis kini menampilkan periode, cakupan cabang, sumber tabel, dasar hitung,
  pengecualian, waktu dibuat, dan jumlah baris — bukan lagi angka tanpa konteks.
- 💰 **Realisasi Pengeluaran memakai jembatan kas**, bukan satu total menyesatkan:
  Kasbon cair − Realisasi LPJ = Sisa dana; Total realisasi = Pembelian diterima +
  LPJ. Air minum & overtime ditampilkan sebagai pengecualian yang disengaja.
  Rentang bulan (default YTD), porsi per cabang, drill-down transaksi sumber,
  dan ekspor CSV ditambahkan.
- 📋 **Rekap Klaim BBM** kini punya filter driver/nopol/jenis, KPI liter & km/L,
  preset periode, ekspor CSV, serta PDF yang mengikuti filter dan memberi pesan
  jelas bila tidak ada data.
- 📈 **Analisis BBM & Armada**: rata-rata per hari memakai jumlah hari periode
  (bukan 30), grafik frekuensi benar-benar berdasarkan frekuensi, efisiensi dan
  Fleet Health mengikuti periode, kartu kasbon menampilkan nominal, dan label
  metrik diperjelas.
- 👥 **Akses disamakan**: GA/Finance dapat membuka Rekap Klaim BBM; Finance dapat
  membuka Realisasi Pengeluaran dan Analisis, sesuai role endpoint.

## v2.98.2 — 12 November 2026 (Perbaikan tab driver: Kasbon, OT, antrean overtime)

- 🩹 **Tab Kasbon tidak lagi tumpang tindih dengan tab lain.** Komponen ini punya
  dua root node sehingga `v-show` di DriverView tidak berfungsi — isi Kasbon
  ikut tampil di tab BBM/Trip/OT/Rapor. Root kini tunggal dan `switchTab`
  dideklarasikan di `emits`, jadi tombol **Isi LPJ** benar-benar berpindah ke
  tab BBM.
- 🔁 **Antrean overtime offline tidak lagi terkirim berulang.** `syncAll()`
  membaca hasil `api()` sebagai `{ok, data}` padahal `api()` mengembalikan body
  JSON langsung; item antrean tidak pernah terhapus dan terkirim tiap 30 detik.
- 📷 **Foto wajib BBM/LPJ ditegakkan di klien.** Foto ODO sebelum, nota+ODO
  sesudah, struk, dan dispenser (non-rekanan) harus dipilih sebelum kirim;
  pengiriman ditahan selama watermark masih diproses.
- 🔄 **Data Kasbon dimuat ulang setiap tab dibuka** (daftar LPJ pending dan
  riwayat tidak lagi basi karena tab tetap ter-mount).
- 🧭 **Tab tersimpan divalidasi**: nilai `driverTab` lama/tak dikenal jatuh ke
  BBM, bukan layar kosong.

## v2.98.1 — 12 November 2026 (Status guard deploy di health & Pengaturan)

- 📊 **`/api/health`** kini memuat `checks.deploy` — versi image berjalan, versi
  repo (`CHANGELOG.md`), status `stale`, dan mode guard. Bila image tertinggal,
  keseluruhan status menjadi `degraded` sehingga monitoring bisa membedakan
  "layanan hidup tapi kode lama" dari sehat sungguhan.
- ⚙️ **Pengaturan → Status Deploy** menampilkan versi berjalan vs repo, badge
  Sinkron/Tertinggal, mode guard, dan tombol muat ulang. Endpoint barunya
  `GET /api/admin/deploy-status` (admin-only), memakai data yang sama dengan
  `/api/health`.

## v2.98.0 — 12 November 2026 (Guard deploy: tolak request saat image tertinggal dari repo)

- 🛡️ **Guard deploy** — server membandingkan versi kode yang berjalan dengan
  entri teratas `CHANGELOG.md` repo (mount read-only `/app/deploy/CHANGELOG.md`).
  Bila versi repo lebih baru, request non-health ditolak **503** dengan pesan
  rebuild, sehingga container yang tertinggal tidak lagi diam-diam menyajikan
  perilaku lama (insiden 12 Nov: image v2.97.0 masih melayani request setelah
  repo naik ke v2.97.1).
- ⚙️ `DEPLOY_GUARD=block|warn|off` (default `block`); `/api/health` dan aset
  statis tetap dilayani agar monitoring dan halaman error tetap dapat dimuat.
- 🧪 Tes `tests/test_deploy_guard.py`: versi sama/lebih baru/rollback, mode
  warn/off, file pembanding hilang, dan health tetap 200 saat guard memblokir.

## v2.97.1 — 12 November 2026 (FirstWork: counter ID per cabang ter-scope + ID resmi di form publik)

- 🔐 **Counter ID per cabang kini benar-benar ter-scope** — daftar counter di
  tab ID Fingerprint & ID BPF hanya memuat cabang milik pengguna. Sebelumnya
  seluruh cabang beserta counter-nya terkirim ke traineer cabang mana pun.
- 👮 **Hak pengaturan** — admin cabang hanya dapat mengatur counter cabangnya
  sendiri (+ `managed_branches`); Admin Pusat mengatur semua cabang. Traineer
  hanya melihat (read-only), tidak punya tombol/izin mengubah.
- 🌐 **Pengaturan global hanya Admin Pusat** — pemetaan kolom counter & angka
  awal bersama ditolak 403 untuk admin cabang/traineer karena berlaku lintas
  cabang (cabang yang belum punya counter memakai angka itu).
- 🧾 Angka ringkas (terbit berikutnya, nomor terpakai, belum ber-ID) ikut
  ter-scope ke cabang pengguna; sesi tanpa cabang tidak menerima daftar/angka
  apa pun (fail-closed).
- 🎉 **Umpan balik ID di form publik** — layar sukses menampilkan ID Fingerprint
  & ID BPF sebagai nomor identitas kerja, dengan kalimat humanis bahwa pelamar
  resmi mulai bekerja, tombol salin kedua ID, serta arahan mendaftarkan kedua
  ID ke mesin fingerprint dibantu Traineer cabang.

## v2.97.0 — 12 November 2026 (FirstWork: buka verifikasi / unverify)

- ↩️ **Buka verifikasi** — baris `verified`/`rejected` dapat dikembalikan ke
  `submitted` dengan alasan wajib. `verified_by`, `verified_at`, dan catatan
  verifikasi dikosongkan; alasan tersimpan sebagai event `unverify`.
- 🧾 **Massal** — aksi “Buka verifikasi” tersedia di bar aksi massal; hanya
  baris berstatus verified/rejected yang disentuh, sisanya dilewati dan
  dilaporkan. Event per baris bernama `bulk_reopen`.
- 🔁 Status hasil buka-verifikasi kembali masuk antrean dan terhitung di
  statistik umur antrean.

## v2.96.0 — 12 November 2026 (FirstWork: unduhan KTP lewat tautan 5 menit)

- 🔗 **Tautan unduh KTP berumur pendek** — tombol “Unduh KTP” kini membuat
  tautan bertanda tangan HMAC yang berlaku **5 menit** dan hanya untuk satu
  baris, lalu membukanya di tab baru. Tautan mati sendiri setelah kedaluwarsa.
- 🧾 **Jejak audit** — pembuatan tautan (`ktp_link`) dan setiap unduhan
  (`ktp_download`) dicatat di riwayat baris, lengkap dengan IP dan aktor.
- 🚫 Tautan tidak dapat ditebak/diubah: tanda tangan diverifikasi dengan
  `hmac.compare_digest`; token kedaluwarsa ditolak (410) tanpa menyentuh file.
- 🔒 Respons tetap `no-store`, `nosniff`, dan dikirim sebagai attachment;
  unduhan lewat sesi (`/ktp`) tetap tersedia untuk kompatibilitas.
- ⚠️ Tautan masih dapat dipakai berulang selama 5 menit (belum sekali-pakai)
  karena tidak menambah tabel token; ini batas yang disengaja.

## v2.95.0 — 12 November 2026 (FirstWork: counter ID per cabang, opsional)

- 🏢 **Counter ID Fingerprint/BPF per cabang** — admin dapat menetapkan angka
  awal sendiri untuk tiap cabang. Cabang yang belum diatur tetap memakai
  counter global, sehingga format nomor dan data lama tidak berubah.
- 🛡️ **Pengaman nomor ganda** — alokasi tetap mengecek pemakaian lintas cabang;
  bila nomor dari counter cabang ternyata sudah terpakai, counter lanjut sampai
  nomor bebas. Nomor registrasi tidak berubah.
- ⛔ **Tidak boleh mundur** — angka awal ditolak bila lebih kecil dari posisi
  counter cabang saat ini atau menabrak nomor yang sudah dipakai cabang itu.
- 🔐 Pengaturan counter cabang hanya untuk **admin**; traineer tetap bisa
  melihat angka berikutnya dan memakai pengaturan global.
- 🧾 Perubahan counter dicatat di log aktivitas.

## v2.94.0 — 12 November 2026 (FirstWork: verifikasi/tolak massal untuk antrean migrasi)

- ✅ **Aksi massal** di tab Data: centang baris (atau "pilih semua di halaman"),
  isi satu catatan bersama, lalu verifikasi/tolak sekaligus — maksimal **100
  baris per permintaan**.
- 🔒 **Pengaman**: hanya baris berstatus `submitted` di cabang pengguna yang
  disentuh; baris lain dilewati dan dilaporkan jumlahnya. Catatan minimal 5
  karakter wajib, dan setiap baris mendapat event audit `bulk_verify` /
  `bulk_reject` beserta aktor dan IP.
- 🧾 Event massal tampil di riwayat detail dengan label tersendiri, sehingga
  verifikasi massal tidak menyamar sebagai verifikasi perorangan.
- 📋 Dipakai untuk membereskan backlog migrasi (1.799 baris >7 hari) secara
  sadar dan tercatat — bukan verifikasi otomatis tanpa keputusan manusia.

## v2.93.0 — 12 November 2026 (FirstWork: visibilitas umur antrean verifikasi)

- ⏳ **Statistik antrean menua** — daftar FirstWork kini menghitung pendaftar
  berstatus `submitted` yang sudah menunggu **>3 hari** dan **>7 hari**,
  mengikuti scope cabang pengguna.
- 🚩 **Banner peringatan** muncul bila ada antrean >7 hari, dengan tombol
  langsung membuka filter "Menunggu" — supaya penumpukan terlihat, bukan
  hanya total pendaftar.
- 👆 Kartu **Antrean >7 hari** bisa diklik untuk memfilter antrean.
- 🔒 Perhitungan memakai indeks `branch_code`/`submitted_at` yang sudah ada;
  tidak ada kolom baru dan tidak mengubah data.

## v2.92.0 — 12 November 2026 (FirstWork: sinyal anti-fraud No. HP & file KTP)

- 🚩 **No. HP ganda** — saat pengiriman, nomor yang sudah dipakai pendaftaran
  lain dicatat sebagai event `phone_reuse` berisi nomor registrasi pasangan
  (bukan data pribadi baru). Tidak memblokir: satu nomor bisa sah dipakai
  keluarga.
- 🖼️ **File KTP identik** — SHA-256 hasil scan dibandingkan dengan pengiriman
  lain; bila sama, tercatat event `ktp_reuse`. Berguna mendeteksi KTP yang
  dipakai ulang untuk pendaftaran berbeda.
- 🧾 Event tampil di riwayat detail dengan label ramah dan warna peringatan;
  deteksi bersifat idempoten (tidak menumpuk tiap kali detail dibuka).
- 🔁 Deteksi juga berjalan saat data lama pertama kali dibuka (scan dibuat
  lazy), bukan hanya untuk pengiriman baru.

## v2.91.0 — 12 November 2026 (FirstWork: OCR dua jalur — ROI NIK/nama + voting)

- 🎯 **Dua jalur OCR**: selain membaca halaman penuh (`--psm 6`), kini kata
  kunci "NIK" dan "Nama" dicari dari kotak kata Tesseract, area di kanannya
  dipotong, lalu dibaca ulang (`--psm 7`) — NIK memakai whitelist angka.
- 🧮 **Voting + filter tanggal lahir**: kandidat NIK dari semua jalur
digabung, yang tanggalnya tidak valid dibuang lebih dulu, lalu dipilih yang
  paling sering muncul dan paling yakin. Sebelumnya satu kandidat berlabel
  namun salah baca bisa membuat NIK valid lain ikut terbuang.
- 🔍 **Fallback sparse (`--psm 11`)** bila NIK tetap tidak ditemukan, dan
  **upscale** gambar KTP kecil (<900 px) sebelum OCR.
- 📈 Diukur dengan harness v2.90.0 pada 24 KTP sintetis (rotasi/blur/glare):
  akurasi NIK **66,7% → 75,0%**, nama **100%**, waktu OCR ~468 ms/berkas.
  Angka ini baseline sintetis, bukan akurasi lapangan; korpus nyata
  ber-consent masih perlu diukur dengan perintah yang sama.
- ⚠️ Pemilihan kandidat memakai skor (keyakinan + bonus label NIK +
  frekuensi), bukan semata voting — varian ini diuji dan menaikkan NIK dari
  70,8% ke 75,0%.

## v2.90.0 — 12 November 2026 (FirstWork: alat ukur scan + OCR KTP)

- 🧪 **Harness evaluasi** `scripts/eval_first_work_ktp.py` — mengukur laju
  sukses scan, akurasi NIK & nama (mentah vs hasil scan), dan latency.
- 🎭 Mode sintetis membuat KTP palsu ber-ground-truth dengan variasi rotasi,
  blur, pencahayaan, dan kompresi JPEG; mode korpus menerima foto KTP nyata
  ber-consent lewat `--corpus` + `truth.json`.
- 📊 Output JSON + ringkasan konsol, sehingga perubahan pipeline OCR bisa
  dibandingkan sebelum/sesudah — bukan diklaim tanpa angka.
- 🔒 Harness tidak menyimpan data pribadi: mode sintetis memakai identitas
  palsu, mode korpus hanya membaca folder yang diberikan admin.

## v2.89.0 — 12 November 2026 (FirstWork: OCR bantu isi NIK & nama — tetap diperiksa manusia)

- 🔍 **Tombol "Isi NIK & Nama otomatis"** di hasil scan — memanggil
  `POST /api/first-work/ocr-ktp` dengan foto hasil scan, lalu mengisi kolom
  yang masih kosong. Pengguna langsung diarahkan ke langkah 1 untuk
  memeriksa; tidak ada pengisian yang tak terlihat.
- 🧠 **Tesseract 5 + bahasa Indonesia** (`tesseract-ocr`, `tesseract-ocr-ind`)
  dengan praproses grayscale + autocontrast — mengikuti temuan riset bahwa
  akurasi KTP naik dari ~40% ke ~65–90% setelah praproses.
- ✅ **Hanya NIK yang lolos validasi tanggal lahir** yang dikembalikan;
  Teks tetap bisa salah — karena itu OCR bersifat bantuan, bukan gerbang
  verifikasi, dan kolom yang sudah terisi tidak pernah ditimpa.
- 🛡️ **Aman untuk publik**: wajib token cabang, kuota 6 OCR / 10 menit per
  IP, hanya JPG/PNG maks. 5 MB, file singgah di `/tmp` lalu dihapus — tidak
  disimpan dan tidak di-log.
- 🧪 Bila mesin OCR belum tersedia, endpoint mengembalikan 503 dengan pesan
  jelas; formulir tetap bisa diisi manual (tidak pernah memblokir kiriman).

## v2.88.0 — 12 November 2026 (FirstWork: normalisasi scan KTP di server + watermark & SHA-256)

- 🖥️ **Versi scan disiapkan server** (`modules/ktp_scan.py`) — orientasi EXIF,
  pemotongan margin latar seragam, kontras, dan penajaman ringan. File asli
  tetap disimpan sebagai bukti; yang disajikan ke traineer adalah versi scan.
- 📄 **PDF didukung** — halaman pertama dirender via poppler (`pdftoppm`,
  200 dpi) lalu menjalani pipeline yang sama, sehingga KTP hasil scan PDF
  juga rapi.
- 💧 **Watermark internal** tipis di pojok bawah (`INTERNAL · REKRUTMEN BPF`
  + nomor registrasi) — membantu penelusuran bila terjadi kebocoran, tanpa
  menutupi NIK/foto.
- 🔑 **SHA-256 hasil scan** disimpan di `first_work_submissions.ktp_sha256`
  untuk verifikasi integritas; kolom `ktp_scan_file` menyimpan turunannya.
- ♻️ **Retensi 90 hari ikut menghapus file turunan** dan mengosongkan
  `ktp_scan_file`/`ktp_sha256` — tidak ada salinan KTP yang tertinggal.
- ⚡ Normalisasi dibuat *best-effort*: kegagalan pemrosesan tidak pernah
  menggagalkan pengiriman form; data lama dinormalisasi saat pertama dibuka
  (lazy), tanpa migrasi massal.

## v2.87.0 — 12 November 2026 (FirstWork: scan KTP di perangkat — foto miring diluruskan, kualitas diperiksa)

- 📷 **Editor scan 4 sudut di form publik** — setelah memilih foto, pengguna
  menggeser 4 titik ke sudut KTP; browser menghitung homografi dan melakukan
  *perspective transform* sehingga hasilnya lurus dan terpotong rapi. Foto
  kamera juga di-auto-rotate mengikuti EXIF. Semua diproses di perangkat —
  tidak ada unggahan tambahan, tidak memakai layanan pihak ketiga.
- 🎚️ **Peningkatan kontras 2%–98%** agar tulisan KTP lebih terbaca, tetap
  berwarna supaya foto & tanda pengenal bisa diperiksa manusia.
- 🔍 **Pemeriksaan kualitas sebelum kirim** — deteksi kabur (varians
  Laplacian), pantulan cahaya, terlalu gelap, dan resolusi rendah. Peringatan
  bersifat informatif: pengguna bisa mengulang atau tetap memakai hasilnya.
- 🖼️ **Pratinjau hasil scan** ditampilkan di formulir, dengan tombol
  "Atur sudut" untuk mengulang. Tersedia juga "Foto asli" bila crop gagal.
- 📄 PDF tetap diterima apa adanya (normalisasi PDF menyusul di server).

## v2.86.2 — 12 November 2026 (FirstWork: tautan traineer ber-token + export memuat ID Fingerprint/BPF & cabang)

- 🔗 **Fix tuntas tautan form dari dashboard Traineer** — v2.86.1 hanya
  membuka endpoint `branch-forms` di backend, tetapi `FirstWorkView.vue`
  masih memanggilnya **hanya untuk admin** (`onMounted`). Akibatnya traineer
  tetap jatuh ke tautan tokenless `?cabang=...` yang lalu ditolak.
  Sekarang `loadBranchForms()` dipanggil untuk semua role yang boleh
  memverifikasi (traineer & admin).
- 🚫 **Tidak ada lagi fallback tautan tanpa token** — bila tautan ber-token
  belum termuat, tombol tautan/QR nonaktif (dan `Salin Link` memberi pesan),
  bukan membagikan tautan yang pasti ditolak backend.
- 📤 **Ekspor CSV memuat `Cabang`, `ID Fingerprint`, `ID BPF`** — sebelumnya
  ketiga kolom ini hilang sehingga hasil ekspor tidak bisa direkonsiliasi
  dengan sheet migrasi dan baris antar cabang rawan tertukar.

## v2.86.1 — 12 November 2026 (FirstWork: fix tautan dashboard trainer — endpoint branch-forms kini bisa diakses traineer)

- 🖥️ **Fix tautan form publik dari dashboard Traineer** — endpoint
  `GET /api/first-work/branch-forms` sebelumnya `@admin`-only, sehingga
  request dari role **traineer** gagal → frontend fallback membangun tautan
  **tanpa token** (`?cabang=JKT`) → akhirnya ditolak (v2.84.0+ wajib token).
- Sekarang `@role_required(['admin', 'traineer'])` — trainer mendapat tautan
  form publik ber-token cabangnya sendiri (scope via `_scope_branch`).
- Halaman penolakan penuh (`Tautan Form Tidak Valid`) tetap berlaku untuk
  tautan tanpa token / token tidak cocok.

---

## v2.86.0 — 12 November 2026 (FirstWork: audit publik — tautan cabang tidak sah kini ditolak jelas)

- 🔍 **Audit semua cabang selesai & backend diverifikasi** — seluruh 12 cabang
  aktif lolos validasi token (200 + nama cabang benar, JKT = Kantor Pusat Equity
  Tower, JKT2 = Pacific Place Mall, SBY = Surabaya, dst.), tautan tanpa token → 403,
  cabang asing → 400.
- 🖥️ **Fix UI: tautan form tidak sah kini halaman penolakan penuh** — URL publik
  `/app/first-work-form?cabang=<KODE>` (tanpa token / token salah) tidak lagi
  menampilkan form aktif dengan branding default, melainkan halaman jelas
  *"Tautan Form Tidak Valid"* + arahan meminta tautan resmi dari Traineer/Admin
  cabang tujuan. Subtitle header tidak lagi memakai fallback "Surabaya" — nama
  cabang hanya ditampilkan setelah tautan terverifikasi server (token valid).
- ✅ **Pengujian** — full pytest suite hijau (1181 passed, 6 skipped); backend matrix
  dipastikan live via curl untuk 12 cabang + tanpa token + cabang tidak dikenal.

---

## v2.85.0 — 12 November 2026 (FirstWork: kepatuhan UU PDP — persetujuan, retensi KTP, rate limit Redis)

Sistem kini menyimpan NIK, nama, no. HP, dan foto KTP pendaftar — tiga gap
kepatuhan UU PDP dari audit v2.82 ditutup.

- ✍️ **Persetujuan eksplisit wajib** — checkbox persetujuan pemrosesan data
  pribadi di langkah terakhir form publik; pengiriman tanpa persetujuan
  ditolak 400 *sebelum* menyentuh DB, dan setiap pengiriman sah mencatat
  event `consent` (timestamp = waktu setuju). Prinsip UU PDP: persetujuan
  harus afirmatif — diam bukan berarti setuju.
- 🗄️ **Retensi foto KTP** — cron harian (`scripts/first_work_ktp_retention.py`)
  menghapus foto KTP lokal **dan** referensi Drive 90 hari setelah keputusan
  verifikasi/penolakan; masa simpan bisa diubah lewat
  `system_config.first_work_ktp_retention_days`; tiap pemusnahan tercatat
  sebagai event `ktp_purge`. Kebijakan resmi ditulis di
  `docs/internal/RETENTION_POLICY.md` (kelas `first_work_ktp`).
- 🛡️ **Rate limit pindah ke Redis** — kuota submit publik (10/10 menit) dan
  cek NIK (10/menit) kini counter `INCR+EXPIRE` atomik
  (`helpers.redis_rate_hit`) dengan fallback memori; penghitung tidak lagi
  hilang setiap container restart.
- ✅ **Pengujian** — `tests/test_first_work_pdp.py`: consent afirmatif,
  penolakan tanpa consent sebelum DB, dan penegakan kuota fallback.

---

## v2.84.0 — 12 November 2026 (FirstWork: semua cabang wajib tautan ber-token)

Kebijakan v2.82.0 masih menerima tautan lama cabang utama (SBY) tanpa token
demi kompatibilitas. Isian lewat tautan lama tidak terpembedakan dari tautan
resmi, jadi pembedaan antar cabang tidak 100% ketat.

- 🔒 **Semua cabang kini wajib token** — tautan/QR lama SBY tanpa token
  ditolak 403 dengan pesan "Minta tautan terbaru ke Traineer/Admin".
  Token salah atau milik cabang lain tetap ditolak seperti sebelumnya.
- 🔗 **Tautan resmi per cabang** tersedia di Absensi FirstWork →
  Referensi & Sync (tombol salin), contoh:
  `/app/first-work-form?cabang=SBY&t=…`.
- 📱 **QR statis per cabang** — tombol ▦ QR di header & tabel cabang membuat
  QR tautan ber-token langsung di browser (unduh PNG / cetak). QR dibuat
  lokal, bukan lewat layanan QR online, karena URL memuat token rahasia.
  Token bersifat permanen sehingga QR yang sudah dicetak tetap sah.
- ✅ **Pengujian diperbarui** — test yang dulu menegaskan kompatibilitas
  tautan lama kini menegaskan penolakannya.

---

## v2.83.0 — 12 November 2026 (FirstWork: ID Fingerprint & ID BPF)

Setiap pengisian form kini mendapat **ID Fingerprint** dan **ID BPF** — dua
nomor yang dulu hanya hidup di dua kolom counter Google Spreadsheet (kolom
`28161` & `6495`) dan terbuang saat migrasi.

- 🔢 **Kolom baru `fingerprint_no` & `bpf_no`** di `first_work_submissions`
  (unik lintas baris) + tabel `first_work_id_counters` untuk penerbitan nomor
  atomik (pola `LAST_INSERT_ID` yang sama dengan nomor registrasi).
- 🧮 **Backfill 1.831 baris historis** — counter kolom B sudah tersimpan sejak
  v2.80.0 (`sheet_seq`), counter kolom C yang dulu dibuang dipulihkan dari
  staging `first_work_sheet_stage`. Script `scripts/first_work_backfill_ids.py`
  mengisi keduanya sesuai pemetaan aktif dan melanjutkan counter dari nomor
  terakhir sheet. ID yang sudah dikoreksi traineer tidak pernah ditimpa.
- ⚙️ **Bisa dikonfigurasi** — panel **ID Fingerprint & ID BPF** (tab baru untuk
  Traineer/Admin) memilih kolom counter mana yang menjadi sumber tiap ID dan
  mengatur **angka awal** kapan saja (nomor berikutnya yang terbit). Nomor yang
  sudah terpakai tidak akan diterbitkan dua kali.
- ✏️ **Koreksi per baris oleh Traineer/Admin** — kedua ID bisa diubah langsung
  dari modal detail (`PATCH /api/first-work/<id>/ids`), tervalidasi unik dan
  tercatat di riwayat.
- 🔄 **Sync sheet ikut membawa kedua counter** — `_normalize_sheet_row` tidak
  lagi membuang kolom kedua; baris baru dari sheet otomatis ber-ID, dan counter
  tidak pernah mundur (`GREATEST`).
- ✅ **Pengujian** — `tests/test_first_work_ids.py` memverifikasi pemetaan seri,
  kedua counter tersimpan, dan validasi angka.

---

## v2.82.0 — 11 November 2026 (FirstWork: isolasi cabang + perlindungan data pribadi)

Audit standar untuk fitur **Absensi FirstWork** yang menyimpan data pribadi
(NIK, nama, no. HP, foto KTP). Tiga kelas masalah ditutup: data pribadi yang
bisa dibaca terlalu luas, isian yang bisa nyasar ke cabang lain, dan form yang
sama untuk semua cabang.

- 🏢 **Tidak ada lagi "fallback diam-diam" ke SBY** — tautan dengan cabang yang
  tidak dikenal/nonaktif (`?cabang=MLGG`, cabang dipalsukan) kini ditolak 400.
  Dulu isian orang bisa masuk ke antrean SBY tanpa ada yang tahu.
- 🔗 **Satu cabang = satu tautan form ber-token** (`/app/first-work-form?cabang=X&t=…`).
  Tabel baru `first_work_branch_forms` menyimpan token unik per cabang; cabang
  non-default wajib memakai tokennya, dan token cabang lain ditolak. Tautan lama
  cabang utama tetap jalan (tanpa token) agar data historis tidak putus.
- 🔢 **Nomor registrasi memuat cabang** — `FW-<CABANG>-YYYYMMDD-####`, urutan
  per cabang. Registrasi cabang berbeda tidak pernah bernomor sama sehingga
  tidak mungkin tertukar saat dicetak/diarsipkan. Data lama tidak diubah.
- 🧑‍💼 **Referrer tidak bisa lintas cabang** — `referrer_id` dari cabang lain
  ditolak, dan daftar referrer/admin hanya menampilkan cabang sendiri. Admin
  Pusat wajib menyebut cabang saat menambah referrer (tidak lagi otomatis SBY).
- 📋 **Daftar akun di panel referrer ikut ter-scope** — admin cabang tidak lagi
  menerima seluruh daftar user semua cabang.
- 🪪 **Foto KTP tertutup** — `/uploads/first_work/*` hanya untuk Traineer/Admin
  (dulu cukup sesi login apa pun, termasuk driver/OB). Unduhan KTP kini tercatat
  di audit log, `no-store`, dan `nosniff`.
- 📤 **Ekspor CSV** — `no-store`, unduhan diaudit, dan NIK penuh hanya untuk
  Traineer/Admin; Finance & GA HR menerima NIK tersamar.
- 🔍 **Cek NIK diperketat** — 10 cek/menit per IP (dari 20) dan respons
  `no-store`, karena endpoint ini menjawab "NIK terdaftar atau tidak".
- 🧹 **Audit log tanpa PII** — koreksi admin mencatat nama field yang diubah,
  bukan nilai NIK/HP.
- ✅ **Pengujian** — 22 unit test baru (`tests/test_first_work_isolation.py`)
  untuk resolusi cabang, token, penomoran, referrer, dan penyamaran NIK.

---

## v2.81.0 — 11 November 2026 (Profil Saya: ganti nama & PIN sendiri)

Sebelumnya mengganti nama atau PIN selalu lewat Admin, sehingga user di cabang
harus menunggu dan Admin memegang PIN banyak orang. Kini setiap user — semua
role di semua cabang — punya halaman **Profil Saya** untuk merawat akunnya
sendiri tanpa membuka akses administratif.

- 👤 **Profil Saya** (`/app/profile`, ikon 👤 di kartu user) — menampilkan
  username, peran, cabang, dan login terakhir; nama lengkap bisa langsung diubah
  dan dipakai di sidebar, dokumen PDF, serta audit log.
- 🔑 **Ganti PIN mandiri** — wajib memasukkan PIN saat ini, PIN baru 6 digit yang
  lolos kebijakan (bukan `123456`/angka berulang), dan konfirmasi ulangan. PIN
  disimpan sebagai hash; nilai PIN tidak pernah masuk audit log (hanya catatan
  `profile_pin_change`).
- 🛡️ **Batas percobaan** — endpoint profil dibatasi 10 percobaan per 5 menit per
  perangkat, dan percobaan PIN salah dicatat sebagai `profile_pin_change_failed`.
- 🔒 **Tetap least privilege** — username, peran, dan cabang tidak bisa diubah
  sendiri (hanya Admin lewat Manajemen User); sesi langsung memakai nama baru.
- ✅ **Pengujian** — 9 test backend (`tests/test_profile.py`: semua role, PIN
  salah/lemah/berulang, hash tersimpan, audit tanpa PIN) dan 5 test vitest
  (muat profil, simpan nama, validasi & ganti PIN).

Akun uji lintas cabang (Semarang) dibuat untuk verifikasi: `traineer_smg_uji`,
`finance_smg_uji`, `gahr_smg_uji`, `admin_smg_uji` — keempatnya hanya melihat
data cabangnya sendiri (0 antrean) dan semua percobaan tulis ditolak 403.

---

## v2.80.0 — 11 November 2026 (Rekrutmen & Absensi FirstWork: satu pintu, read-only aman)

Merapikan area pelamar/trainee setelah fitur Absensi FirstWork masuk. Menu
"Rekrutan Saya" dihapus — isinya menduplikasi FirstWork dan memakai scope teks
UPLINE yang tidak bisa dijamin.

- 🧭 **Menu dirapikan** — grup *Rekrutmen & Trainee* kini hanya berisi
  **Rekrutmen** (pelamar kerja) dan **Absensi FirstWork**. In-Out Karyawan
  pindah ke *SDM & Armada*, ACC Atasan punya grup *Persetujuan* sendiri.
- 👁 **Rekrutmen satu halaman** — Receptionist/Admin mengelola penuh; Traineer
  membuka halaman yang sama dalam mode **lihat saja** (tanpa tombol verifikasi,
  edit, kehadiran, status, hapus, atau PDF). Endpoint tulis tetap 403 untuk
  Traineer.
- 🏢 **Scope per cabang, bukan upline** — data pelamar mengikuti DB cabang sesi;
  `/api/first-work` dan meta referrer dibatasi `branch_code` sesi. Admin Pusat
  saja yang melihat semua cabang.
- 🐞 **Perbaikan hitungan** — kartu statistik pelamar dulu dihitung dari 1.000
  baris pertama (LIMIT), sekarang COUNT/GROUP BY SQL dengan filter yang sama.
- 🔢 **Badge antrean FirstWork** — menu *Absensi FirstWork* menampilkan jumlah
  pendaftar berstatus menunggu verifikasi (traineer/admin, dibatasi cabang sesi;
  sumber data tabel master).
- 🌐 **Agregasi pelamar Admin Pusat** — Admin Pusat melihat pelamar dari SEMUA
  cabang dalam satu daftar (kolom Cabang + filter cabang, baris selalu membawa
  `branch_code`). Tampilan agregat bersifat lihat-saja agar aksi tidak menulis
  ke cabang yang salah; pengelolaan tetap per cabang. Admin cabang, receptionist,
  dan traineer tidak berubah — tetap satu cabang.
- ✨ **UX FirstWork** — chip status (Semua/Menunggu/Terverifikasi/Ditolak) untuk
  antrean verifikasi, kolom tabel digabung agar ringkas; halaman ini tidak lagi
  dipakai sebagai tab di halaman lain.
- 🐞 **Form publik pindah ke `/app/first-work-form`** — dulu form publik memakai
  path yang sama dengan halaman data (`/first-work`), sehingga Router memilih
  form lebih dulu dan Traineer/Finance/GA HR yang membuka menu *Absensi FirstWork*
  justru melihat form, bukan daftar data. Sekarang `/app/first-work` selalu
  menampilkan data, dan tautan form hanya muncul untuk Traineer & Admin.
- ✅ **Pengujian** — test backend terkait (pelamar, badge, doc integrity) dan
  vitest Rekrutmen + navigasi lulus, build SPA sukses, serta verifikasi lintas
  cabang dengan akun uji (traineer MLG/SBY, admin cabang MLG, admin pusat)
  membuktikan tidak ada kebocoran data. Akun uji dinonaktifkan setelah verifikasi.

Catatan data lama (diverifikasi 11 Nov 2026): hanya cabang SBY yang berisi data
pelamar (3.023) dan FirstWork (1.831, semua menunggu); 11 cabang lain kosong,
sehingga agregasi menampilkan data SBY tanpa duplikasi.

---

## v2.79.0 — 11 November 2026 (Inventaris IT: rollout agen terkontrol & cakupan)

Melengkapi modul Inventaris IT v2.78.0 dengan cara memperluas pemantauan ke PC
Windows **tanpa** propagasi otomatis — allowlist, kredensial, dan log per host.

- 🚀 **Deployer allowlist** — `scripts/deploy_it_agent.ps1`: wajib `-Targets`
  CSV, maks 25 host per eksekusi (`-Force` untuk melebihi), hanya WinRM
  (5985/5986), tolak baris CIDR/rentang/wildcard, `-DryRun` untuk uji rencana.
- 📊 **Registry cakupan** — tabel `it_agent_hosts` + endpoint
  `/api/it/agents` dan `/api/it/agents/coverage`: persentase PC tercakup,
  host basi (>7 hari), gagal, dan versi agen lama.
- 🧾 **Allowlist siap pakai** — `GET /api/it/agents/targets.csv` hanya berisi
  PC yang belum tercakup, siap diumpankan ke deployer.
- 🔄 **Self-update agen** — agen v1.1.0 memasang Scheduled Task harian,
  memeriksa `/api/it/agents/version`, dan menarik paket baru (token-gated).
  Token tidak tampil di command line remote; config di-ACL ke SYSTEM/Admins.
- 🖥️ **Panel “Cakupan Agen”** di tab Jaringan: progres, tabel host, unduhan
  targets.csv, dan instruksi deploy (token selalu disamarkan).
- ✅ **Pengujian** — 41 test rollout baru (cakupan, allowlist, keselarasan
  versi Python↔PowerShell, penjaga skrip); total 91 test IT lulus, vitest 270
  lulus, build SPA sukses.

Catatan: PC domain sebaiknya lewat GPO/Intune; WinRM hanya untuk
workgroup/standalone. Detail di `docs/internal/IT_INVENTORY_RESEARCH.md` §9.

---

## v2.77.0 — 3 November 2026 (OTP SubsidiTepat: kirim ulang & verifikasi terpercaya)

Perbaikan alur OTP login agen SubsidiTepat setelah user melaporkan OTP
tidak sampai ke email, dan pengamanan request ganda:

- 🔁 **Anti request ganda OTP** — backend menolak minta login baru saat
  agen masih `starting`/`waiting_otp` (dan saat OTP < 180 s sejak kirim —
  cooldown `timeToResend` portal MyPertamina). Frontend menonaktifkan
  tombol “Minta OTP Email” selama agen memproses.
- 🛡️ **Supervisor agen jujur status** — `otp_supervisor.mjs` kini
  memvalidasi status dari log login (`STATUS: OTP_SENT`, rate-limit
  `Please wait N seconds`, `INDUKSI_MANUAL`/`CRED_ABNORMAL`/`FATAL`) sebelum
  menulis `waiting_otp`; sesi OTP yang valid tidak dibunuh oleh permintaan
  ganda.

Verifikasi: siklus OTP end-to-end berjalan — OTP diterima email
(`bbm.sby@bestprofit-futures.co.id`), kode diverifikasi, token baru
disimpan, riwayat SPBU ditarik (150 transaksi baru → status akhir 192
transaksi terimpor) & diimpor.

---

## v2.76.0 — 3 November 2026 (Menu bar seragam + pemulihan Data SPBU/BA/OTP)

Merombak navigasi tiga halaman kerja Finance menjadi **menu bar tab** dengan
satu bahasa visual (ikon, label, keterangan singkat, hitungan antrean) agar
alur kerja tidak lagi tersebar di kartu-kartu panjang:

- 🧭 **Dashboard Finance** — tab **Ringkasan** (sapaan, kartu prioritas yang
  bertaut langsung ke antrean, pintasan modul) dan **Air Minum** (rekap,
  filter tanggal, antrean verifikasi, sebaran per OB/jenis/merk; dimuat
  lazy saat tab dibuka).
- ⛽ **BBM, Kasbon & SPBU** (`/cash`) — tab **BBM** (klaim masuk → siap
  dicairkan → konfirmasi LPJ → riwayat), **Kasbon & LPJ** (kode harian +
  seluruh pengajuan dengan ringkasan status), dan **SubsidiTepat**
  (Data SPBU, pencocokan otomatis, akses OTP, Berita Acara). Deep link
  `?tab=bbm|kasbon|subsidy` dipakai kartu prioritas dashboard.
- 🚰 **Air Minum** (`/water`) — tab **Pengajuan** (filter + verifikasi) dan
  **Master Merk**; form edit memakai tanggal ISO yang benar.

Perbaikan yang ikut dibawa:

- 🔁 **Data SPBU/BA/OTP dipulihkan** ke tab SubsidiTepat (refactor sempat
  memindahkannya keluar): status kesegaran data, chip cakupan, banner
  peringatan bila tarikan >2 hari beserta tombol minta OTP, dan daftar
  Berita Acara. Setelah OTP selesai, status SPBU + antrean BBM disegarkan.
- 🗓️ **Normalisasi tanggal air minum** — nilai GMT seperti
  `"Mon, 02 Nov 2026 00:00:00 GMT"` tidak lagi terpotong menjadi
  `"Mon, 02 No"`; tampilan memakai `id-ID`.
- 🖼️ **Fallback foto bukti hilang** — kartu verifikasi menampilkan
  “File bukti tidak ditemukan” alih-alih ikon gambar rusak.
- 🎯 **Pesan `no_record` sadar cakupan** — bila klaim berada di luar rentang
  data SPBU terimpor, pesan menjelaskan hal itu (bukan menyiratkan
  transaksi tidak ada). `/api/subsidy/match/<id>` kini mengirim `data_range`
  (`total`, `oldest`, `newest`).
- 🏷️ **Label status klaim** diberi warna/label konsisten (menunggu GA,
  disetujui GA, dibayar · menunggu LPJ, selesai, ditolak) dan tanggal
  memakai `formatDateTime`.

Verifikasi: **270 Vitest** (38 file) dan **1024 pytest + 6 skipped** hijau.
Arsip final klaim Ahmad (`BPF-SBY-20261022-*`, id 234/235) tidak disentuh.

---

## v2.75.0 — 28 Oktober 2026 (Audit UI role Finance — keselarasan FE↔BE dipastikan fungsi)

Audit menyeluruh akses UI role **finance**: semua halaman SPA yang bisa
dibuka finance (Antrean Verifikasi, Dashboard Finance, Trips, Rekap,
Kasbon BBM, Analytics, ACC, Air Minum, Pengadaan, Rekap Pengeluaran)
di-cross-check satu per satu — panggilan `api()` di tiap view ↔ rute
backend ↔ `@role_required` ↔ wiring step-up. Laporan:
`docs/internal/AUDIT_UI_FINANCE_20261028.md`.

- ✅ **Read-walk 25 endpoint finance lulus** terhadap DB live cabang:
  semuanya dapat 200 (bukan 401/403/500) — tidak ada halaman finance yang
  putus backend.
- ✅ **Write-flow terlindungi konsisten**: payout klaim & ACC finance
  kasbon & verifikasi air minum membalikkan **428 STEPUP_REQUIRED** tanpa
  grant PIN (modal PIN di FE sudah wired); tombol yang bukan urusan
  finance (Setujui/Edit/Tolak GA) memang disembunyikan FE dan
  ditolak 403 di BE — dua lapis.
- 🔒 **1 celah kecil ditutup [LOW]**: `GET /api/cash/daily-code` dulu
  bisa dipanggil **tanpa sesi sama sekali** (baca mode manual + tulis
  get-or-create kode harian oleh anonim). Kini wajib sesi login (driver
  maupun back-office); POST sudah lama hanya finance/admin.
- 📝 Terverifikasi juga: `approvals` memang mengizinkan finance (ACC
  Atasan hanya disembunyikan dari sidebar sejak wave-18A, URL langsung
  tetap dibaca modul — desain tetap, dicatat); `/api/branches/stats`
  admin-only dengan fallback `catch` di FE (status kosong, tanpa error).
- 🧪 **Smoke baru** `scripts/smoke_finance_ui.py` (37 uji): read-walk +
  guard negatif tanpa mutasi data uang + siklus tulis merk air minum
  yang dibersihkan sendiri. Ditambah 3 test unit
  (`tests/test_finance_ui_audit_v275.py`) untuk guard baru daily-code.

### Workspace Finance BBM/kasbon + Air Minum (29 Okt)

- 🧭 **Menu Finance dirapikan** ke pekerjaan nyata: Dashboard Finance
  (klaim BBM + kasbon), Kasbon/BBM, Air Minum, dan Arsip/Rekap BBM.
  Menu di luar lingkup itu tidak lagi ditampilkan untuk role finance.
- 📋 **Dashboard Finance jadi satu meja kerja BBM**: tab *Klaim masuk*
  (pipeline driver/GA — tampil read-only), *Siap dicairkan*, *LPJ
  kasbon*, dan *Sudah diproses*. Data dibaca dari `/api/finance/bbm`
  (tab incoming/ready/history, pencarian + paginasi) dengan filter
  `is_dummy` agar data demo tidak pernah ikut.
- 🗂️ **Transaksi selesai tidak perlu diarsipkan dulu**: riwayat
  pembayaran tetap tercari dan tiap baris punya tombol **Detail** dan
  **📄 PDF** (`/admin/report/<id>`); LPJ kasbon yang disetujui ikut
  muncul sebagai selesai (tidak menawarkan pencairan ulang).
- ⛽ **Lampiran verifikasi Subsidi Tepat per transaksi**:
  `POST /api/finance/bbm/<id>/subsidy-evidence` menerima
  JPG/PNG/WEBP/GIF/PDF, menolak tipe lain, mencatat aktivitas
  `finance_subsidy_evidence`, dan **tidak mengubah status** transaksi.
  Tombol *Lampirkan/Ganti bukti* ada di baris daftar maupun modal
  Detail; gambar tampil sebagai thumbnail dan ikut tercetak di PDF
  transaksi, berkas PDF sumber dibuka lewat tautan. Status lampiran
  terlihat di daftar sehingga finance tahu mana yang belum ada buktinya.
- 🚫 **Data DEMO (`BPF-DEMO-*`) disembunyikan** dari seluruh daftar
  finance: arsip/rekap (`/api/transactions/archive`), PDF rekap
  (`get_rekap_data`), analytics, vehicle-health, dan performa nopol —
  semua memakai filter `is_dummy=0 OR is_dummy IS NULL`. Purge manual
  tetap tersedia di `scripts/demo_cleanup.sql`.
- 🧪 Verifikasi: 264 test frontend, test API finance (workspace +
  lampiran), smoke `scripts/smoke_finance_ui.py` (37 uji) dan uji live
  role `finance_sby` — termasuk unggah bukti → tampil di Detail → PDF
  200 `%PDF`, dan tab history tetap terbaca setelah restart.

### Operasional BBM satu halaman (29 Okt)

- 🧩 **BBM & Kasbon + Data SPBU—Subsidi Tepat dipindah dari Dashboard
  Finance ke halaman Operasional** `/cash` (`BbmKasbonPanel`): klaim
  masuk/siap dicairkan/LPJ/riwayat, lampiran MyPertamina, Data SPBU,
  login ulang agen (OTP), dan Berita Acara kini satu tempat dengan
  kasbon. Menu sidebar menjadi **BBM, Kasbon & SPBU**.
- 🔢 **Kode Harian kasbon dipertahankan** di atas halaman (kode unik
  pengajuan kasbon hari ini, editable finance saat mode manual) —
  tidak berubah oleh penggabungan.
- 🏠 **Dashboard Finance** sekarang ringkasan air minum + kartu
  pintasan ke halaman operasional BBM; blok BBM dan SPBU tidak lagi
  dirender ganda di sana.
- 🧪 Test: 267 vitest (panel BBM `BbmKasbonPanel.test.js` 16 uji,
  `CashView.test.js` memastikan panel + kode harian, dashboard 6 uji);
  live `finance_sby` setelah deploy: `/app/cash` memuat panel & kode
  harian, daily-code 200 (nilai 2000), finance/bbm + subsidy + water 200.


---

## v2.74.0 — 27 Oktober 2026 (Pentest Hardening — temuan penetration test diperbaiki semua)

Hasil penetration test sistem sendiri (2026-10-26/27; laporan lengkap
`docs/internal/AUDIT_PENTEST_20261026.md`):

- 🔒 **Endpoint penugasan tidak lagi publik [HIGH]** — selama ini
  `/api/assignments/{active,pending,history,unassigned,swap-history}` bisa
  dibaca TANPA login (nama driver, nopol, catatan, riwayat tukar bocor).
  Kini wajib sesi: back-office (ga/finance/admin) melihat semua, role driver
  hanya melihat **assignment pending miliknya sendiri** (identitas dari
  sesi via `resolve_driver_scope` — tidak bisa dimanipulasi via query).
- 🔒 **Master data tidak lagi publik [MED]** — `/api/vehicles`,
  `/api/bbm_types`, `/api/vehicles/with-nopol` wajib ga/finance/admin;
  `/api/vehicle-allowed-bbm` dibuka untuk driver + back-office (dipakai
  form BBM driver); `/api/get-feedback` kini melayani driver juga
  (mobile legacy tetap hidup karena login-nya tetap via `/api/auth/login`).
- 🔒 **PIN tidak lagi plaintext [HIGH]** — kolom `users.pin` selama ini
  menyimpan PIN 6-digit polos (TODO lama). Kini semua penulisan PIN
  (reset-pin, bulk-create, reset PIN massal driver, users/sync)
  menyimpan **hash PBKDF2** (`modules/pin_security.py`); login & step-up
  memverifikasi hash di Python (konstan-waktu) dengan **lazy-upgrade**:
  akun lama PIN plaintext otomatis di-hash saat login/step-up pertama
  kali sukses — tanpa reset massal, tanpa mematahkan siapa pun.
- 🔒 **Anti-SSRF di generator PDF [HIGH]** — `_load_photo_image` dulu
  mem-fetch URL foto apa pun server-side dari data sheet-migrasi (bisa
  dipakai menodong endpoint internal/metadata). Kini: host yang
  me-resolve ke IP privat/loopback/link-local ditolak (semua hasil
  resolve wajib global), redirect dimatikan, dan file lokal hanya
  diterima dari dalam folder `uploads/` (traversal/jalur arbitrer ditolak).
- 🔒 **CSRF token dibandingkan konstan-waktu** (`hmac.compare_digest`) dan
  **HSTS** ikut terkirim saat HTTPS termasuk lewat reverse proxy
  (`X-Forwarded-Proto`) — menambah lapisan di atas CSP/X-Frame yang
  sudah ada.
- ✅ Yang sudah baik sejak awal (tetap, hanya didokumentasikan): CSP ketat,
  cookie `HTTPOnly`+`Secure`+`SameSite`, rate-limit login & step-up,
  webhook secret `compare_digest`, guard traversal `/uploads`, seed-demo/
  activate `ho_only`, subsidy token guard, whitelist CSRF kecil.
- 🧪 **29 test baru** (`tests/test_pentest_hardening_v274.py`): unaut 401
  di 10 endpoint, driver hanya pending sendiri (SQL ter-filter), PIN
  roundtrip/lazy-upgrade/reset/bulk hash, anti-SSRF (DNS privat/publik/
  gagal-resolve aman + jalur lokal di luar `uploads/` ditolak), test
  terdampak v247/v273/users-sync/db-resilience/branches/bulk diperbarui.
- 🔎 Yang dipilih TIDAK diubah: `/api/health` (payload per-cabang sudah
  terkunci admin), daftar pengecualian CSRF (hanya GET & `/socket.io`),
  IP-driver session-binding (kebijakan jaringan mobile — dicatat sebagai
  risiko diterima).

---

## v2.73.0 — 26 Oktober 2026 (Assignment Konfirmasi & Swap — hidupkan fitur terbenam)

- 🔄 **Tukar Driver di UI** — tombol "Tukar Driver" di halaman Penugasan
  (`/app/assignments`): pilih kendaraan aktif + driver baru + kategori
  (permintaan driver / masalah kendaraan / mutasi / lainnya) + alasan wajib.
  Endpoint `/api/assignments/swap` kini benar-benar dipakai; identitas GA
  diambil dari sesi, semua perubahan tercatat di audit log dan notification
  driver lama-baru terkirim otomatis.
- 📜 **Tab Riwayat Tukar Driver** — 100 tukar terakhir dari
  `/api/assignments/swap-history` (nama GA, kategori, alasan, waktu).
- ✅ **Serah terima kendaraan oleh driver** — banner + tombol "Konfirmasi
  Serah Terima" di aplikasi Driver bila ada penugasan yang belum
  dikonfirmasi; identitas dari sesi (v2.47.1) — kolom `confirmed_by_driver`
  akhirnya terisi dari UI, konsisten dengan badge nav
  `assignments_pending` (GA melihat siapa yang belum pegang mobil).
- ✍️ **Catatan GA per kendaraan** — modal "Catatan" (driver_notes) via
  `/api/assignment-remark`; catatan ini dibaca laporan PDF cross-check.
- 🧱 **Tabel `assignment_swaps` dijamin ada** — `ensure_assignment_tables`
  (idempoten) dipanggil di startup untuk master + seluruh DB cabang; dulu
  tabel baru dibuat oleh init.sql sehingga DB lama error 1146 begitu
  swap/riwayat dipakai. Tertutup test baru `tests/test_assignment_swap_v273.py`.
- 🧹 **Cleanup endpoint legacy (temuan audit fitur terbenam)** —
  `POST /api/verify-pin` (punya pengganti `/api/step-up`) dan
  `GET /api/vehicle_bbm/<t>` (duplikat `/api/vehicle-allowed-bbm/<t>`)
  dihapus; uji hardening diperbarui: 404 & penggantinya hidup.
- 📄 Dokumen: `guides/USER_GUIDE.md` 5.x GA & seksi Catatan kendaraan
  diperbarui; `docs/internal/AUDIT_FITUR_TERBENAM_20261026.md` ditandai
  selesai untuk temuan #1–#5 + #B.

---

## v2.72.0 — 26 Oktober 2026 (restorasi fitur rekap BBM yang tenggelam)

- 🛢️ **Rekap BBM PDF** (`/admin/rekap/pdf`) — hasil engine `get_rekap_data`
  kembali ditampilkan setelah sebelumnya tenggelam oleh perombakan template:
  kolom **KM ISI / KM AKHIR / JARAK KM / KM/L** kini memakai hasil deteksi
  multifill engine (`km_awal`, `km_akhir`, `total_km`, `rata_rata`,
  `is_multifill`, threshold `multifill_km_threshold`), bukan saja ODO mentah.
  Kolom **M-FILL** menandai pengisian beruntun (amber) dan ada keterangan
  cara baca di kaki tabel.
- 🚫 **STATUS keputusan Finance tampil** — kolom status ditambahkan;
  klaim yang **DITOLAK** tetap masuk rekap berwarna merah (reject adalah
  kewenangan sah Finance, bukan data sampah yang wajib hilang dari rekap),
  sehingga pembaca tahu dana tidak cair atas baris tersebut.
- 🔤 **TIPE teks polos** — `'💰 Kasbon'` diganti `'KASBON'`: emoji tidak pernah
  ter-render karena `clean_text` hanya meluluskan ASCII (terbukti unit test,
  `'💰 Kasbon' → 'Kasbon'`). Sekarang KLAIM juga tampil eksplisit, bukan `-`.
- 🧹 **Filter `?type=` hidup** — sebelumnya parameter dead: route tidak
  membacanya dan `get_rekap_data(tx_type=...)` menerimanya tanpa pernah
  memakainya. Sekarang ditulis sebagai `AND t.transaction_type = %s`
  (semantik `CLAIM` vs `CASH_LPJ`, sama dengan `/api/transactions/archive`).
- 🗑️ **Budget Bulanan dihapus** dari cross-check PDF per-transaksi — angka
  tidak dipakai lagi; sisa slot dipakai Catatan GA. Penghapusan sekaligus
  buang bug salah hitung (SUM per MONTH tanpa pembanding YEAR).
- ✅ Test baru `tests/test_pdf_rekap_bbm.py` (13 kasus: header/kolom
  multifill, pewarnaan DITOLAK, mapping status, fallback non-engine, filter
  type, penghapusan budget) + test PDF lain tetap lulus (17 passed).

## v2.71.0 — 26 Oktober 2026 (wave-20: Rekap Pengeluaran lintas modul)

- 📊 **Halaman Rekap Pengeluaran** (`/app/expenses`, Finance/Admin) — gabungan
  biaya TERUKUR per bulan/cabang: **Pembelian Barang** (Σ qty diterima × harga
  item PO) dan **Kasbon BBM** (Σ total_amount kasbon yang sudah COMPLETED,
  bulan mengikuti penyerahan dana). Tanpa DDL baru — murni agregasi atas tabel
  yang sudah dijamin schema ensure modul lain (PO + kasbon), di seluruh DB
  cabang aktif; kegagalan koneksi satu cabang dilaporkan per-cabang tanpa
  merusak cabang lain (kartu peringatan di halaman).
- 🧮 Sumber yang sengaja DI LUAR cakupan (didokumentasikan eksplisit): air
  minum (water_purchases tidak menyimpan harga) dan overtime (tanpa nominal)
  — akan diikuti begitu kolom nominal tersedia; tidak ada angka yang dikarang.
- 🔎 Detail tampilan: kartu total kategori + grand total, tabel
  12 bulan dengan baris total tahun, ringkasan per cabang saat scope Semua
  Cabang, filter tahun & cabang (admin default Semua, finance default
  cabangnya).
- ✅ pytest test_expenses (vektor 12 bulan, role gate, bentuk response,
  gabungan lintas cabang) + vitest ExpensesView; smoke E2E di container.

## v2.70.0 — 25 Oktober 2026 (modul Pengadaan: supplier + Purchase Order + penerimaan bertahap)

- 🛒 **Modul Pengadaan (fondasi ERP)** — dokumen pembelian kini terkontrol di
  dalam BPF WorkHub: master **Supplier** (nama, kategori, PIC, telepon,
  alamat) dikelola Finance/Admin; **Purchase Order** rinci per item
  (deskripsi, qty, satuan, harga/unit) dengan nomor `PO-SBY-…` dari
  doc_sequences; **penerimaan barang bertahap** (partial → closed) per item
  yang tidak boleh melebihi sisa. Pembatalan PO wajib alasan + step-up PIN,
  dan semua aksi tercatat di audit log.
- 🗂️ Tabel baru per-cabang: `suppliers`, `purchase_orders`, `po_items`,
  `po_receipts` (ensure idempoten di master + tiap DB cabang, pola modul lain).
- 🔁 Realtime `po_new`/`po_received`/`po_cancelled` + kartu statistik
  (open/partial/closed beserta nilai rupiahnya).
- ✅ Vitest `ProcurementView` + pytest `test_procurement` (normalisasi item,
  rekonsiliasi status, dan kebijakan 4 role).

## v2.69.0 — 23 Oktober 2026 (login ulang agen Subsidi Tepat via OTP, langsung dari dashboard Finance)

- 🔑 Panel **Login ulang agen** di kartu ⛽ Data SPBU: Finance klik
  *Minta OTP Email* → supervisor host menjalankan `login.mjs` (headful
  Chrome, Xvfb) → OTP dari MyPertamina masuk email akun → Finance ketik
  6 digitnya di dashboard → *Kirim OTP*: `verify.mjs` menaut token baru,
  lalu otomatis `pull` → `import` → `auto-match`. Tanpa sentuh CLI.
- 🔀 **Gate** `agent/subsiditepat/gate/` di-bind-mount ke container web
  (`/app/subsidy_gate`): endpoint `/api/subsidy/otp/request|status|submit`
  (auth finance/admin) bertukar berkas JSON dengan supervisor host;
  state: `idle→starting→waiting_otp→verifying→syncing→done|error`.
- ⏱ Supervisor host `otp_supervisor.mjs` (cron `@reboot` + nohup) —
  watchdog deteksi browser login mati/session hilang. Chrome headful
  memakai Xvfb `:98` khusus agen (tanpa -auth) — display `:99` bawaan
  `xvfb-run` ber-Xauthority & menolak klien ("Missing X server").
- ✔️ vitest FinanceDashboard 18 (16 + 2 OTP), pytest 16 (9 + 7 OTP),
  stamp v2.69.0.

## v2.68.0 — 23 Oktober 2026 (agen subsiditepat disatukan + pencocokan otomatis BBM)

- 🤝 **Subsiditepat masuk ke bpf-workhub** sesuai arahan user: agen tarik riwayat
  SPBU (MyPertamina Subsidi Tepat) kini hidup di `agent/subsiditepat/` repo ini
  (login/verify/pull/push + `scripts/daily_sync.sh`); repo mandiri lama jadi
  arsip. Cron harian **06:15** memasang pull → import → auto-match.
- ✍️ `/api/subsidy/import` kini menghormati `pulledAt` tingkat payload — status
  "tarik terakhir" di master tidak lagi NULL.
- 🤖 **`POST /api/subsidy/auto-match` (ADVISORY)**: sekali klik Finance / dipanggil
  agen: seluruh klaim BBM terbuka diadu ke master `subsidy_transactions`
  (nopol + rentang tanggal) dan ditandai match/close/mismatch/no_record;
  klaim yang sudah dijodohkan dilewati — putusan tetap di tangan Finance di
  modal Detail. Auth paritas token agen (X-SUBSIDY-TOKEN) atau sesi
  finance/admin.
- 📊 `/api/subsidy/status` kini merangkum **coverage klaim** (dijodohkan/match/
  close/dll) dan UI Dashboard Finance mendapat kartu **⛽ Data SPBU — Subsidi
  Tepat**: jumlah & rentang data, tarik terakhir agen, chip coverage, dan
  tombol 🤝 Cocokkan Klaim Otomatis.
- ✅ tests: pytest `test_subsidy_match.py` (9 test) + vitest FinanceDashboard
  (widget & pencocokan otomatis). Termasuk juga pendaratan file wave-18
  (verifikasi finance bertingkat + PDF rekonsiliasi per-transaksi) yang
  tertahan di working tree dari sesi sebelumnya.

## v2.67.0 — 23 Oktober 2026 (fase-3 gelombang 18: verifikasi finance bertingkat + PDF rekonsiliasi per-transaksi)

- 💳 Verifikasi **bertingkat** di modal Detail Dashboard Finance: chip pipeline
  1️⃣ Verifikasi GA → 2️⃣ Pencairan (konfirmasi + PIN step-up; anomali tanpa
  clear GA ditahan 409 oleh backend) → 3️⃣ LPJ/Arsip → 4️⃣ Arsip selesai;
  langkah aktif menyala sesuai status klaim.
- 🏠 Landing Dashboard Finance informatif: kartu **⛽ Klaim BBM Menunggu
  Finance** (Siap Cair / Menunggu LPJ) + tautan Antrean Verifikasi.
- 🖼 `ClaimVerifyCard`: **grid foto bukti penuh** (ODO sebelum, nota+ODO
  sesudah, struk, dispenser, MyPertamina) dengan lightbox CSS murni.
- 📄 Tombol **PDF per transaksi** (`/admin/report/<id>`) di modal GA + Finance.
- ⛽ `PDFReportCompact` + seksi **REKONSILIASI SUBSIDI TEPAT (MyPertamina)**:
  konfrontasi klaim ↔ riwayat SPBU (volume/nominal, selisih merah), status
  penjodohan + aktor, peringatan `no_record`, fallback DB master offline.
- 🚫 `ACC Atasan` dihapus dari navigasi finance (bertahan: GA/GA HR/chief driver).
- 🔓 `api_tx_detail` menerima `chief_driver` (entitlement foto bukti; komponen
  konfirmasi chief driver menyusul).
- ✔️ 236 vitest (224 + 12), pytest digelar pada build, stamp v2.67.0.

## v2.66.0 — 23 Oktober 2026 (fase-3 gelombang 17: rantai verifikasi per-peran)

- ⛓ Blok **Rantai Verifikasi** di `ClaimVerifyCard` — jejak per-peran pada
  setiap klaim: driver (submit) → GA (verifikasi/klarifikasi anomali) →
  Finance (verifikasi, penjodohan SPBU Subsidi Tepat) → Arsip; langkah
  belum terlaku tampil redup dengan aktor pengerjain berikutnya, ditambah
  baris koreksi (`modified_by`) dan langkah merah saat ditolak.
- 🔌 Detail endpoint `api_tx_detail` dikembangkan additif (waktu + aktor:
  ga/anomaly/finance/subsidy/archived/modified).
- ✔️ 224 vitest (220 + 4 baru), stamp v2.66.0.

## v2.65.0 — 23 Oktober 2026 (fase-3 gelombang 16: instrumen verifikasi turun ke GA & Finance)

- 🔬 Komponen baru `ClaimVerifyCard.vue` — kartu verifikasi keabsahan klaim
  (data klaim + foto bukti, cross-check otomatis ODO/KM-L/budget + sinyal
  EXIF/GPS, panel Subsidi Tepat: riwayat SPBU terpasang atau kandidat dengan
  verdict selisih liter/nominal) — pola menu yang semula hanya ada di
  Dashboard Admin.
- 👁 GA: tombol Detail per baris antrean kini membuka kartu verifikasi
  (read-only untuk penjodohan Subsidi Tepat; keputusan tetap tombol lama).
- 🏦 Finance: Detail per baris antrean BBM + tombol Jodohkan/Putuskan link
  riwayat SPBU (`/api/subsidy/link|unlink`), plus section **Berita Acara
  Rekonsiliasi — Subsidi Tepat** (daftar BA terakhir + unduh PDF).
- ✔️ 220 vitest (217 + 3 baru), stamp v2.65.0.

## v2.64.1 — 23 Oktober 2026 (pembersihan Palembang dari sistem)

- 🗑️ Cabang Palembang (PLM) dihapus permanen sesuai konfirmasi user —
  tidak ada di situs resmi: row `branches` + database `bpf_branch_plm`
  di-drop (dump nightly 03:00 pagi itu tersimpan di
  `/srv/bpf-workhub/backups_migrasi/branch_plm_last_backup_20261023_030001.sql.gz`).
- 🧹 Role `it_plm` dikeluarkan dari semua whitelist (nav, master, access
  review, news scraper, transcoder, pdfkit, home-map) + mapping berita
  region Palembang; DDL ENUM role `appointment` tanpa `it_plm`.
- 📄 Catatan: prefix dokumen pelamar `PLM-` (doc_sequences 'Pendaftaran
  Pelamar') TIDAK diubah — itu kode dokumen, bukan kode cabang; ID lama
  tetap bermakna.
- ✔️ stamp v2.64.1.

## v2.64.0 — 23 Oktober 2026 (fase-3 gelombang 12–15: tabel, halaman publik, guard demo, registry cabang)

- 📊 Sticky header tabel panjang: utility `.tbl-stick` (thead menempel saat
  scroll, latar `var(--surface-2)` opak) + `.ta-c`/`.ta-r` — dipakai di
  Overtime (Driver & OB/Security) dan Logs; opt-in, tabel lain tak tersentuh.
- 🌐 Halaman publik ikut token: LoginView gradient brand →
  `var(--primary)/var(--primary-dark)`, ApplyView & OvertimeFormView radius →
  `var(--radius)`, warna raw → token; NotFound/Forbidden sudah patuh.
- 🛡️ Guard anti-baris-demo: 2 query `api_stats` yang bocor (`total` &
  ringkasan hari ini) kini memfilter `(is_dummy=0 OR is_dummy IS NULL)` —
  plus test `tests/test_demo_guard.py` (pytest) yang meng-intersep SQL nyata
  api_stats + nav badges dan menolak query transaksi tanpa filter dummy.
- 🏢 Registry cabang dikoreksi sesuai situs resmi (hubungi-kami): JKT
  `Kantor Pusat Equity Tower` (SCBD), JKT2 `Cabang Pacific Place Mall`,
  aktivasi kembali Jambi (Abunjani, Sipin), Pekanbaru (Sudirman City
  Square), Pontianak (Megamall A. Yani) + alamat/telepon tiap cabang;
  Palembang tetap nonaktif (tidak ada di situs resmi).
- ✔️ 217 vitest + 913 pytest hijau.

## v2.63.0 — 23 Oktober 2026 (fase-3 gelombang 10: PWA mobile driver)

- 📱 Shell driver: safe-area iPhone (nav bawah + toast), target sentuh ≥44px
  dengan highlight transparan, item nav aktif ber-token + indikator latar
  soft, warna raw → token design system — tanpa menyentuh logic offline.
- ✔️ 217 vitest hijau (driver test lulus).

## v2.62.0 — 23 Oktober 2026 (fase-3 gelombang 9: sweep loading/error selesai)

- ⏳ 7 view terakhir (Assets, Traineer, EmployeeInOut, Receptionist,
  Marketing, Overtime, Water) memakai LoadingState/ErrorState; file Logs
  sudah terkonversi — denyut "status memuat/galat" kini khusus bersatu di
  seluruh SPA.
- ✔️ 217 vitest hijau.

## v2.61.0 — 23 Oktober 2026 (fase-3 gelombang 8: status memuat/galat standar)

- ⏳/🛑 8 view (Trips, Assignments, Analytics, AccessReview, Users,
  Settings, Cash, ChiefDriver) kini memakai LoadingState + ErrorState
  dengan tombol coba lagi — tidak lagi div skeleton/alert mentah.
- ✔️ 217 vitest hijau.

## v2.60.0 — 23 Oktober 2026 (fase-3 gelombang 7: header bespoke → standar)

- 🎬 TranscoderView & 📄 PdfKitView: header kustom kini memakai PageHeader
  (meta pil & tombol share ke slot) — SATU-satunya page SPA tersisa dengan
  header bespoke adalah /it (konsol scraper, desain sendiri by design).
- ✔️ 217 vitest hijau.

## v2.59.0 — 23 Oktober 2026 (fase-3 gelombang 6: perapihan visual global)

- 🎨 `main.css` menerima pola primitif: baris tabel melembut (hover sedar
  light/dark), semua tombol & input bertransisi halus dengan ring fokus
  halo primary (:focus-visible, aksesibilitas), tombol sekunder punya hover,
  scrollbar bersih, ikon stat-card dirapikan — efeknya menyapu semua
  halaman tanpa mengubah struktur view mana pun.
- ✔️ 217 vitest hijau.

## v2.58.0 — 23 Oktober 2026 (fase-2 gelombang 5: sisa view SPA — rollout selesai)

- 12 view terakhir masuk standar: Trips, Assignments, Cash, Settings,
  AccessReview, Assets, ChiefDriver, Marketing, Receptionist, EmployeeInOut,
  Overtime (GA HR), Traineer — **seluruh halaman utama SPA kini memakai
  PageHeader yang sama**.
- Publik & PWA mobile (Login/Apply/Form OT/driver/*) sengaja tidak — punya
  layout sendiri; TranscoderView & PdfKitView bertahan desain bespoke-nya.
- ✔️ 217 vitest hijau. Fase-2 design system: SELESAI; lanjut fase-3 polish.

## v2.57.0 — 23 Oktober 2026 (fase-2 gelombang 4: view operasional)

- 🚰 WaterView · 👥 UsersView · 📝 LogsView · ✅ ApprovalsView ·
  ⏰ OvertimeMeView — semuanya kini memakai PageHeader standar
  (tombol aksi di slot header, teks dipertahankan persis).
- Skipped yang aman: Trips/Cash/Assignments/AccessReview (tanpa header
  klasik — akan menyusul pattemplannya di gelombang lanjut).
- ✔️ 217 vitest hijau.

## v2.56.0 — 23 Oktober 2026 (fase-2 gelombang 3: Admin + kebersihan hitungan badge)

- 🧭 **AdminDashboard** memakai PageHeader (binding dinamis per role,
  role-chip di slot aksi) — seluruh halaman Ringkasan kini satu standar.
- 🧮 **Badge/hitungan anti-corup**: `/api/stats` (8 COUNT kategori klaim) dan
  3 badge nav (`ga_pending`, `finance_pending`, `bbm_verify_pending`) kini
  mengecualikan baris `is_dummy=1` — sebelumnya baris demo ter-count padahal
  tak tampil di antrean (badge "2", antrean kosong).
- ✅ test `test_nav_badges` diperbarui (4 lulus) + vitest 217 hijau.

## v2.55.0 — 23 Oktober 2026 (fase-2 gelombang 2: GA · Rekap · Analytics)

- 🧾 **Dashboard GA** — header diberi PageHeader standar
- 📄 **Rekap** + 📈 **Analytics** — kini punya identitas halaman (PageHeader
  dengan subtitle), filter card tetap sebagai aksi periode
- ✔️ 217 vitest hijau

## v2.54.0 — 23 Oktober 2026 (fase-2 perombakan UI/UX: design system global — gelombang 1 Finance)

- 🧱 **Komponen `PageHeader.vue`** — header halaman standar (ikon + judul +
  subtitle + slot aksi) dengan utilitas CSS token di `styles/main.css`
  (`.page-header/.ph-*`), light & dark mode otomatis ikut token.
- 🎨 **Kelas bersama baru**: `.attention-card` (kartu perhatian ala pintasan
  klaim BBM, warna dari `--warning`), sekaligus aturan `.card-pad h3` agar
  judul kartu tidak perlu inline style; kelas lama tetap bekerja (additive).
- 💰 **Dashboard Finance** jadi view pertama yang memakai standard: header →
  `PageHeader`, kartu pintasan Klaim BBM → `.attention-card`.
- ➕ 3 test `PageHeader` — total **217 vitest** hijau.

Versi lanjut: gelombang 2 (GA/Rekap/Analytics), 3 (Admin), 4 (polish wizard
onboarding & PWA).

## v2.53.1 — 22 Oktober 2026 (standardisasi infrastruktur: semua container & volume memakai pola `bpf-workhub`)

Permintaan ops: saat melakukan recreate, *semua* resource Docker memakai nama
`sistem` yang satu dan mudah dilanjutkan programmer baru sebelumnya masih
mencampur prefix lama (`bpf-bbm-system` project, `bbm_web/bbm_mariadb/
bbm_redis/bbm_backup`, volume `bbm_db_data` dst).

- 🐳 **Docker Compose**: `name: bpf-workhub`; container `bpf-workhub-web`,
  `bpf-workhub-db`, `bpf-workhub-redis`, `bpf-workhub-backup`; volume dengan
  **nama eksplisit** `bpf-workhub_db_data`, `bpf-workhub_redis_data`,
  `bpf-workhub_backups` (tidak ikut double-prefix nama project).
- 🥇 **Migrasi data tanpa dump**: stack lama dihentikan (`docker compose down`),
  isi volume dicopy 1:1 via container alpine (`cp -a`), ukuran verifikasi byte
  MATCH (315.559.671 B), lalu stack baru start — DB cabang & arsip utuh.
- 🔧 Skrip & doc operasional ikut direname (`scripts/*`, `docs/public/
  PELATIHAN.md`, `nginx_bbm_system.conf`); dokumen historis PROGRESS tidak
  disinggung (jejak audit tetap asli).
- 📖 **`docs/DEVELOPER.md` baru** — onboarding programmer lanjutan (quickstart,
  peta DB 10 database, 7 titik stamp, cara deploy, uji Berita Acara, agen
  subsiditepat).

## v2.53.0 — 22 Oktober 2026 (fase-1 perombakan UI/UX: akses & navigasi Finance)

**Temuan audit visual** (screenshot dashboard Finance): halaman utama Finance
sama sekali tidak memuat alur klaim BBM, sementara seluruh alur payout,
Subsidi Tepat, dan Berita Acara hidup di `/app/dashboard` yang kunci routenya
`roles: ['admin']` — finance tidak pernah bisa membukanya. Inilah akar protes
"UI finance sangat buruk": bukan kosmetik, tapi akses & klasifikasi navigasi.

- 🔓 `/app/dashboard` dibuka untuk role **finance** (antrean klaim BBM:
  payout, konfirmasi driver, panel Subsidi Tepat, Berita Acara).
- 🧭 Menu sidebar baru **"🕐 Antrean Verifikasi"** (finance) + badge
  `bbm_verify_pending` = jumlah klaim `verified_ga` siap pencairan
  (`routes_nav.py`).
- ⛽ Dashboard Finance: kartu pintasan **"Klaim BBM menunggu keputusan
  Anda"** — hitungan klaim siap cair & menunggu arsip + tombol langsung
  buka antrean (tidak lagi mencari-cari halaman).

Fase berikutnya roadmap perombakan total UI/UX: fase-2 design system global
(token warna/typografi/komponen dasar), fase-3 polish onboarding & PWA.

## v2.52.0 — 22 Oktober 2026 (perombakan modal verifikasi Finance — checklist, tab klasifikasi, zoom bukti)

Audit masukan Finance: modal detail berupa tumpukan linier (badge → data → foto →
form → 3 panel analisis → tombol campur semua role) tanpa urutan kerja —
pemegang keputusan harus bergulir panjang dan menggabungkan info sendiri.

- ✅ **Ringkasan Verifikasi (checklist) di atas modal**: 4 chip status —
  Verifikasi GA (nama+waktu), Anomali ML (diperiksa GA atau tidak ber-flag),
  Subsidi Tepat (tertaut / verdict), Health Score & Budget. Keputusan payout
  cukup melihat satu panel.
- 🗂 **Tab klasifikasi konten**: `📋 Bukti & Data` (data klaim, foto, form
  verifikasi anomali & edit), `⛽ Subsidi Tepat` (kandidat SPBU + taut,
  finance/admin), `💰 Analisis Keuangan` (cross-check + finance review +
  catatan). Bar aksi keputusan selalu tampak di bawah.
- 📷 **Zoom foto bukti**: thumbnail 120px + overlay perbesar full-screen
  (Finance memeriksa nota tanpa membuka tab baru).
- Semua 16 test AdminDashboard tetap lolos (tombol & alur tidak berubah).

## v2.51.0 — 22 Oktober 2026 (Berita Acara Rekonsiliasi Subsidi Tepat — dokumen resmi kantor pusat)

Finance kini dapat menerbitkan **Berita Acara Rekonsiliasi** (PDF landscape, berkop) untuk
satu periode: semua klaim yang **ditaut Finance** di periode itu disandingkan dengan data
sistem Pertamina — dibuat sulit dibantah:

- 🧾 **Bukti pihak ketiga per baris**: `transactionId` SPBU, timestamp server SPBU,
  verifikasi QR, SPBU/witel, volume & nominal menurut sistem Pertamina + selisih vs klaim.
  Kantor pusat bisa mencerminkan setiap nomor langsung di portal
  subsiditepat.mypertamina.id → Riwayat.
- 🔐 **Rantai hash SHA-256**: `hash_n = SHA-256(hash_n-1 + record_n)` (JSON kanonik),
  ROOT = SHA-256(hash terakhir + 'records=N') — ditulis di PDF; mengubah satu angka di
  DB mana pun membuat ROOT tidak cocok dengan cetakan yang sudah diteken.
- 📦 **Snapshot arsip JSON read-only** (`data/subsidy_attest/`) + hash file tercantum
  di dokumen — salinan mentah tarikan portal yang tak dapat diubah dari aplikasi.
- ✍️ **TTD bertingkat** diambil dari data: nama GA (verifikasi masuk) + Finance
  (verifikator final) sebagaimana tercatat di audit trail.
- Modul baru `modules/subsidy_attest.py` (registry `subsidy_attestations` di master,
  builder rantai hash, snapshot, persist), endpoint `POST/GET /api/subsidy/attest` +
  `GET /api/subsidy/attest/<id>/pdf` (unduh dari arsip; bila file arsip hilang,
  PDF dibangun ulang hanya bila ROOT masih cocok — BA lama tak bisa dipalsukan).
- UI: tombol **🖨 Berita Acara SPBU** di header Antrean Kerja (finance/admin) + modal
  periode bulanan, daftar BA tersimpan, unduh PDF.

## v2.50.1 — 22 Oktober 2026 (hotfix: driver gagal submit klaim — 500 & antrean offline)

Ditemukan saat uji klaim nyata driver "ahmad" (user laporan `NotFoundError`
IndexedDB + `POST /driver` 500):

- 🐞 **`POST /driver` 500 — tabel `vehicle_fuel_prices` tak pernah dibuat.**
  Refactor 25 Agu (commit `584ba88`, security review) memindahkan harga ke
  lookup server-side tabel `vehicle_fuel_prices`, tapi migration tabelnya
  tertinggal di SEMUA DB (master + cabang) → `ProgrammingError 1146` setiap
  driver submit klaim.
  - `ensure_fuel_prices_schema()` idempoten (master + tiap cabang saat startup):
    buat tabel + seed harga default per kombinasi kendaraan×BBM dari
    `bbm_types.price_per_liter` (dapat ditimpa Admin per kendaraan nanti).
  - Guard di `driver_form`: bila tabel/lookup gagal → fallback harga 10.000
    (tak 500 lagi).
- 🐞 **IndexedDB store "not found" berulang (antrean offline driver)** — DB di
  browser dibuat bundel lama; bundel baru menagih store yang tak ada, upgrade
  tak jalan karena versi sama → `NotFoundError` tiap sync.
  - `frontend/src/utils/idb.js` v5 + self-heal: deteksi store yang hilang,
    buka ulang dengan versi lebih tinggi dan buat semua store otomatis;
    tangani `VersionError` (DB browser versi lebih tinggi dari kode).

## v2.50.0 — 22 Oktober 2026 (integrasi Subsidi Tepat MyPertamina: verifikasi klaim ↔ riwayat SPBU resmi)

Integrasi dengan akun **Subsidi Tepat (MyPertamina)** milik perseroan: riwayat
transaksi BBM resmi dari SPBU (hasil agen `subsiditepat` di host) kini bisa
dipakai **Finance** saat verifikasi klaim untuk memastikan kecocokan data:

- 🗄️ **Tabel `subsidy_transactions` (master DB)** — arsip otoritatif riwayat
  SPBU lintas cabang: transactionId, tanggal SPBU, nopol, produk, volume,
  nominal, SPBU, kota, tipe verifikasi (QR), + raw payload lengkap.
  Kolom tautan baru `transactions.subsidy_tx_id/match/linked_by/at` (master +
  semua cabang, dibuat idempoten saat startup).
- ⬆️ **`POST /api/subsidy/import`** — upsert data oleh agen (header
  `X-SUBSIDY-TOKEN` == env `SUBSIDY_IMPORT_TOKEN`) atau admin (sesi); idempoten,
  anti-duplikat (`ON DUPLICATE KEY`), jelaskan audit trail `subsidy_import`.
- 🤖 **`GET /api/subsidy/match/<tx>`** — kandidat kecocokan otomatis:
  nopol dinormalisasi ('B 2731 SRQ'='B2731SRQ'), jendela tanggal ±1 hari,
  verdict **MATCH** (selisih ≤0.05 L & ≤Rp 2.000) / **CLOSE** (≤2 L) /
  **NO_MATCH**/**NO_RECORD**. Bersifat ADVISORY — membantu Finance, tidak memblok payout.
- 🔗 **`POST /api/subsidy/link|unlink/<tx>`** — Finance menautkan klaim ke
  transaksi SPBU saat verifikasi (audit trail); UI panel **"⛽ Verifikasi
  Subsidi Tepat"** di modal detail antrean (Finance/admin) di AdminDashboard.
- 📊 **`GET /api/subsidy/status`** — kesiapan data (jumlah row, tarikan terakhir).

## v2.49.3 — 22 Oktober 2026 (audit anti-kecurangan klaim BBM: bukti foto, ODO, kapasitas, cap, joint sign-off)

Tindak lanjut diskusi rute BBM (Finance/GA/Driver/Chief Driver) — menutup celah
dari pembedahan kode 22 Okt 2026:

- 🖼️ **Bukti foto punya sidik jari** — hash SHA-256 konten tiap foto klaim
  dicatat ke `proof_registry` (master DB, lintas cabang). Foto struk/ODO yang
  **sama dipakai ulang klaim mana pun ≤30 hari → DITOLAK** (400) saat submit.
- 📷 **PWA live camera + watermark** — antrean foto di `/m/` kini membuka kamera
  belakang langsung (getUserMedia) dengan cap **tanggal-jam-GPS-nopol yang
  di-burn ke pixel** (atas+bawah, anti-crop). Bila kamera gagal, fallback picker
  galeri — tapi GA menerima sinyal `tanpa EXIF`.
- 🏗️ **EXIF digali & di-flag** — waktu/GPS kamera sediakan dalam `proof_meta`;
  `/api/cross-check` kini menampilkan `proof_signals`: waktu kamera beda jam dari
  klaim, kamera >5 km dari GPS klaim, tanpa EXIF.
- 🏗️ **ODO mundur DITOLAK** dan **baseline ODO hanya dari status tervalidasi**
  (`verified_ga/os_finance/archived`) — klaim rejected/pending tidak lagi
  menjadi pembanding (bug nyata di `routes_driver.py`).
- 🏗️ **Batas fisik** — liter klaim > 100% `fuel_capacity` ditolak; > 90% dan
  ODO tak berubah + cap nominal klaim `bbm_daily_cap_driver` /
  `bbm_weekly_cap_driver` memakai flag anomali (soft cap; default off, diatur
  Admin per cabang via system_config).
- 🚦 **Joint sign-off anomali** — payout (Finance) kini minta klaim ber-flag
  anomali **sudah di-clear GA** (`/api/queue/anomaly-clear`, step-up PIN).
  Unverify kembali mereset clear — payout otomatis tertahan lagi.
- 🚧 **Self-approval level orang** — jurnal ACC kini juga memblok keputusan bila
  full_name akun aktor == nama pengaju (jebol via 2 akun ditutup).
- Kolom baru `transactions.proof_meta/anomaly_cleared_by/at` dibuat idempoten
  (master + semua DB cabang) di startup; registrasi hash best-effort.

## v2.49.2 — 22 Oktober 2026 (temuan audit sysadmin: backup drill, werzeug guard, dokumentasi env, kebersihan repo)

Tindak lanjut audit sistem (security + ops) 22 Oktober 2026:

- 🧹 **Kebersihan repo**: hapus 2 file sisa backup `modules/*.bak-*`
  (`routes_applicants.py.bak-stepup`, `routes_spa.py.bak-last-login`);
  pindahkan snapshot data runtime 7 MB
  (`backup_overtime_driver_sheet_20260906.json`) keluar repo →
  `/srv/bpf-workhub/backups-repo-root/` (disk besar 1.7 TB).
- 🔐 ** Werkzeug dev-runner guard (app.py)**: blok `python app.py` kini
  refuser di produksi (`SystemExit` + instruksi gunicorn) — menghapus
  risiko menambah server dev tanpa proxy di jalur produksi.
  Produksi tetap selalu via gunicorn (`CMD` Dockerfile).
- 🗄️ **Backup lebih diuji, bukan diandalkan**:
  - *backup-freshness-check.sh* — uji gzip -t semua dump hari ini +
    umur file terbaru ≤ `BACKUP_MAX_AGE_HOURS` (default 30 jam), dipanggil
    otomatis di akhir `backup-db.sh`, bertindak lintas (bila check gagal,
    backup exit 1).
  - *restore-test.sh* — drill restore mingguan (Minggu 04:00 WIB,
    `RESTORE_TEST_CRON`) ke DB sementara `restore_dr_tmp` yang di-drop sehabis
    verifikasi row; drill pertama sukses (users=53, transactions=135).
  - Integrasi **Uptime Kuma** opsional: `BACKUP_KUMA_HEARTBEAT` (push tiap
    backup OK) & `BACKUP_KUMA_ALERT_URL` (push saat gagal) di `.env`.
- 📄 **README**: bagian baru *"Variabel Environment"* (termasuk `MIKROTIK_*`
  — kredensial di `.env`, tidak hardcode, saat ini belum dipakai kode) +
  bagian *"Menjalankan Test di Host"* via `scripts/run-tests.sh`.
- 🧪 **run-tests.sh**: default aman (skipp 2 file test butuh DB yang di CI
  sukses dan di host perlu env) dan mode `--db` dengan kredensial `.env`.
  Membenahkan 11 error lama saat pytest di host (root cause: test tanpa
  `DB_PASSWORD`; **CI-parity** kini tersedia lokal).

## v2.49.1 — 22 Oktober 2026 (patch keamanan dependensi: Pillow 13.0.0 + vite/vitest 5.0.3 untuk CI hijau)

Tindak lanjut CI merah (npm audit + pip-audit, Tahap 4/6 ISO 27001):

- `requirements.txt`: **Pillow 12.3.0 → 13.0.0** — menutup **24 CVE** yang
  dilaporkan `pip-audit` (semua fix `13.0.0`). Uji lokal: 161 pytest pada modul
  yang memakai PIL (overtime, PDF Kit, duplikasi foto, scraper layanan, water)
  → lulus.
- `frontend`: **vite 8.2.2 → 8.2.4+**, **vitest 5.0.0 → 5.0.3** — mematikan
  1 vuln high (launch-editor) + 2 moderate (`@vitest/mocker`); `npm audit
  --audit-level=high` → **0 vulnerabilities**, vitest **214 passed**, build SPA
  hijau.
- Stamp versi ikut di-bump **v2.49.1** (7 titik + stamp DB disinkron saat
  redeploy).

## v2.49.0 — 22 Oktober 2026 (UI/UX Admin Cabang P0–P5: dashboard tindakan, modal konfirmasi, onboarding & panduan in-app)

Batch usability UI/UX untuk admin cabang (`admin_<kode>`, P0–P5) + instrumentasi
uji kegunaan. Protokol uji: `docs/internal/USABILITY_TEST_P5.md`.

- **P0 — scoping data & aksi cabang**: admin cabang kini benar-benar terkunci di
  cabangnya — `/api/branches`, `/stats`, `/report-pdf` difilter `admin_branches()`,
  8 aksi lintas cabang (save/seed-demo/activate/deactivate/ensure-db/consolidated*)
  dilindungi `@ho_only` (403), `branch_stats()` dibatasi DB cabangnya, Settings
  read-only untuk admin cabang.
- **P1 — information architecture**: 25 menu datar → **6 grup** per role;
  **badge angka antrean** di sidebar + hasil pencarian; **pencarian menu**
  `Ctrl/Cmd+K`; **breadcrumb**; `GET /api/nav/badges` (ringan, per role, refresh
  realtime + 60 dtk). Tests: `tests/test_nav_badges.py` + AppLayout.test.js.
- **P2 — dashboard berbasis tindakan**: blok **⚡ Perlu Tindakan Hari Ini**
  3–5 kartu klikabel dari utilisation stats — kartu 0 disembunyikan, semua bersih
  → banner sukses. KPI 6 → 3, **Aksi Cepat** dihapus (duplikat sidebar), tabel
  antrean **10 → 6 kolom** (ODO/liter/BBM/foto pindah ke modal Detail).
- **P3 — bahasa manusiawi & modal konfirmasi**: komponen **ConfirmDialog**
  (termasuk mode input wajib) menggantikan **semua** `confirm()`/`prompt()` native
  di 14 view; tombol antrean berteks (Setujui/Tolak/Cairkan/Arsipkan); format
  Rupiah/tanggal/status memakai `utils/format.js` di 5 view; alasan tolak wajib
  dengan validasi inline; label role & status lebih manusiawi.
- **P4 — onboarding & bantuan in-app**: **Help Center** (`❓` / tombol `?`) —
  panduan per halaman (19 halaman) + **glosarium 20 istilah** + pencarian; tur
  onboarding 4 langkah role-aware otomatis sekali per akun/perangkat; aplikasi
  Driver juga dapat bantuan + tur sendiri. Tests: HelpCenter, OnboardingTour.
- **P5 — perangkat uji kegunaan**: protokol 5 tugas + target
  **time-to-first-action < 30 dtk**; instrumentasi `utils/usability.js` hanya
  aktif dengan `?p5=1` (`sessionStorage`, tidak dikirim ke server) dan panel
  diagnostik di Help Center. Sesi 5 partisipan menyusul dengan pengguna nyata.
- **Uji**: `npx vitest run` → **214 passed** (termasuk test Transcoder yang
  flaky-fake-timer diperbaiki); `npm run build` hijau; `pytest tests/test_branches.py
  tests/test_admin_scope.py tests/test_nav_badges.py` → 38 passed. Tanpa perubahan
  dependensi.

## v2.48.0 — 21 Oktober 2026 (PWA Mobile: Driver, OB & Security)

**Fitur baru** — aplikasi **PWA mobile** di `/m/` (satu shell, otomatis deteksi role
driver / ob / security setelah login PIN). Sumber: `mobile/` (bind-mount
`./mobile:/app/mobile:ro` — edit statik tanpa rebuild image; route Python
`/m/` di `modules/routes_spa.py`).

- **Driver** (5 tab): BBM (foto ODO/struk, harga dari server, GPS + reverse
  geocode Nominatim), Trip (multi-rute + muat appointment hari ini), Overtime
  Driver (foto mulai/selesai base64 + GPS), Kasbon (pengajuan & daftar LPJ →
  isi LPJ lewat tab BBM), Rapor (feedback).
- **OB & Security**: submit overtime (nama & posisi diambil dari sesi server,
  foto mulai wajib, GPS) + riwayat sendiri (`/api/overtime/mine`).
- **Offline queue** di localStorage: BBM/TRIP/OVERTIME antre saat offline dan
  dikirim ulang otomatis saat kembali online (mirip perilaku SPA).
- **Service worker** (`/m/sw.js`): app shell cache-first, `/api/` & Nominatim
  selalu network; manifest standalone + ikon maskable 192/512.
- Keamanan tetap di server: sesi + `X-CSRF-Token`, validasi & harga BBM dari
  `vehicle_fuel_prices`, identitas driver dari sesi (bukan body).
- Diverifikasi E2E dari NAS (21 Okt): login driver `wicak` & OB `ob_febri_sby`
  sukses, endpoint yang dipakai app semua 200, portal `/app/` tidak ada regresi,
  `pytest tests/test_driver_session.py tests/test_driver_context.py` 12 passed.

## v2.47.0 — 16 Oktober 2026 (PDF Kit: kompres PDF untuk IT + daftar lindungi otomatis)

**Fitur baru** — halaman **📄 PDF Kit** (`/app/pdfkit`, menu sidebar IT) untuk role IT
cabang (`it_sby` … `it_lpg`) + admin.

- **Enam mode kompresi**: `lossless` (qpdf — struktur & stream dirapikan; teks, tautan,
  dan gambar asli tidak disentuh), `ringan` 150 dpi, `sedang` 120 dpi, `kuat` 100 dpi,
  `maksimal` 72 dpi + JPEG (Ghostscript `pdfwrite`), dan `target` (rantai otomatis
  lossless → ringan → kuat → maksimal yang **berhenti begitu target ukuran tercapai**).
  Pada semua mode Ghostscript teks & vektor tetap teks sehingga masih bisa dicari.
- **Daftar lindungi otomatis** — berkas yang sha256-nya terdaftar di
  `document_registry` (dokumen terbitan aplikasi: kuitansi air minum, laporan overtime,
  laporan in-out) **dilewati** karena mengompresnya mematahkan verifikasi keaslian
  `POST /api/documents/verify`. PDF **bertanda tangan digital** (`pdfsig`) dan
  **terenkripsi** (`pdfinfo`) juga tidak diproses. Statusnya tampil sebagai
  🛡️ *Dilindungi* / ➖ *Dilewati* beserta alasannya — jadi dokumen yang tidak boleh
  dikompres ditolak sistem, bukan bergantung kedisiplinan operator.
- **Berkas asli tidak pernah ditimpa**: hasil selalu berkas baru `*_kompres.pdf`.
  Hasil yang tidak menyusut ≥2% dibuang dan ditandai "sudah optimal" supaya IT tidak
  mengunduh berkas sia-sia. Tiap berkas dilaporkan: jumlah halaman, ukuran sebelum →
  sesudah, persen hemat, mode yang dipakai, dan apakah teks masih bisa diekstrak.
- **REST**: `GET /api/pdfkit/modes`, `POST /api/pdfkit/jobs` (multipart 1–10 berkas,
  maks 100 MB/berkas & 250 MB sekali submit), `GET /api/pdfkit/jobs`,
  `GET/DELETE /api/pdfkit/jobs/<id>`, `POST /api/pdfkit/jobs/<id>/cancel`,
  `GET /api/pdfkit/download/<job_id>/<file>` (path-guard + hanya milik job). Job
  memakai registry in-memory pola Transcoder, antrean `MAX_CONCURRENT=1` (Ghostscript
  haus RAM), hasil di `data/transcoder/pdfkit/` (volume persisten, retensi 48 jam).
- **Laporan pemakaian** — panel **📄 Pemakaian PDF Kit** di halaman **Audit Log**: per user
  menampilkan jumlah job, berkas, byte sebelum → sesudah, byte & persen yang dihemat,
  lengkap dengan filter tanggal & cabang. Sumbernya `activity_logs` (`pdfkit_submit` dari
  route + `pdfkit_done` yang ditulis worker saat job selesai), jadi angkanya tetap ada
  walau berkas hasil sudah kedaluwarsa (retensi 48 jam). Endpoint: `GET /api/pdfkit/report`.
  Submit & selesai memakai **identitas yang sama** (nama lengkap user, cadangan username)
  supaya satu orang tidak terpecah jadi dua baris di laporan.
- **Dependensi image**: `ghostscript` + `qpdf` ditambahkan di Dockerfile; `poppler-utils`
  yang sudah terpasang dipakai untuk `pdfinfo`/`pdfsig`/`pdftotext` (deteksi sifat PDF).
- `modules/doc_integrity.py`: fungsi baru **`lookup_sha256()`** (cari registri dari hash
  tanpa memuat isi PDF) — dipakai PDF Kit, dan `lookup_pdf()` kini memakainya juga.
- **Uji**: 36 pytest (`tests/test_pdfkit.py` — helper, guard, API, logika rantai target,
  agregasi laporan, kompresi nyata gs/qpdf) + vitest (`PdfKitView.test.js`, `LogsView.test.js`)
  lulus; uji nyata: PDF scan 240 dpi 1,7 MB → 121 KB (maksimal), teks tetap terekstrak.
  Fixture autouse menambal `log_activity_async` sehingga menjalankan suite **tidak** menulis
  jejak uji ke `activity_logs` produksi.

---

## v2.46.5 — 30 September 2026 (Scraper: template meta description & SEO title + skrip WP-CLI konversi artikel lama)

- **Template meta Rank Math** — dua field baru di panel upload: template
  *meta description* (`rank_math_description`, dipotong 160 karakter) dan
  *SEO title* (`rank_math_title`, dipotong 60 karakter). Placeholder:
  `{judul}`, `{kategori}`, `{sumber}`, `{tanggal}`. Kosong = Rank Math
  memakai default (judul post / excerpt).
- Meta description & title juga ikut terkirim saat **update** artikel
  duplikat (dulu hanya focus keyword yang diteruskan).
- **Skrip WP-CLI** `tools/wp-cli/convert-classic-to-blocks.php` — konversi
  massal artikel lama classic → blok (mekanisme identik tombol "Convert
  to blocks", via filter `rest_pre_insert_post` → `do_blocks()`), dengan
  dry-run default, gerbang verifikasi konten (HTML asli harus utuh),
  opsi `--post_type/--limit/--offset/--search/--ids/--force`. Scraper
  sejak v2.46.4 memancarkan blok langsung — skrip ini hanya untuk stok
  artikel lama.
- Test: +1 pytest (template meta) → 70 lulus; 12 vitest lulus.

---

## v2.46.4 — 30 September 2026 (Scraper: artikel Gutenberg-ready + fokus keyword Rank Math)

**Masalah:** artikel hasil scraper terbit sebagai HTML polos tanpa komentar
blok `<!-- wp:... -->` → WordPress menganggap seluruh artikel SATU blok
Classic → tata letak terlihat rusak di editor, dan normal kembali hanya
setelah redaksi menekan "Convert to blocks" manual satu per satu.

- **`wp_block()`** — helper baru di `seo_optimizer` yang membungkus segmen
  HTML dalam komentar blok inti yang sesuai: `<p>` → `wp:paragraph`,
  `<h1>`–`<h6>` → `wp:heading` (+ atribut level), `<figure>` ber-`<img>` →
  `wp:image`, `ul/ol` → `wp:list`, `blockquote` → `wp:quote`, sisanya
  (div styling, `<script>` progress bar, CTA) → `wp:html`.
- **`build_article_html()`** kini memancarkan rangkaian blok per segmen:
  header meta, daftar isi, tiap paragraf/H2, disclaimer, dan blok script
  — semua blok valid dan berpasangan, tidak perlu "Convert to blocks"
  lagi. Efek samping: `<script>` tak lagi mengotori meta description
  Rank Math di editor (hanya di blok Custom HTML).
- **Featured image, tautan sumber, dan CTA** di `routes.py` ikut dibungkus
  blok — penyisipan sumber tak lagi memenggal blok lewat penggantian
  marker di tengah blok lain.
- **Truncation konten >120 KB** kini memotong pada batas blok (baris
  kosong) — dulu bisa meninggalkan blok tanpa penutup (error validasi).
- **Rank Math SEO** — post kini mengirim `meta.rank_math_focus_keyword`
  (diturunkan otomatis dari judul, maks 4 kata bermakna) via REST API
  yang sama. Toggle "🎯 Keyword Rank Math" di panel upload (default ON,
  tersimpan di settings). Bila plugin tidak aktif (WP membalas
  `rest_invalid_param`) upload otomatis diulang tanpa meta — artikel
  tetap terbit.
- Test: +23 pytest (blok Gutenberg, pasangan komentar, derivasi keyword,
  meta & fallback e2e) → 69 pytest scraper lulus; 12 vitest ItEfView lulus.

---

## v2.46.3 — 30 September 2026 (Transcoder: auto-delete salinan share publik — retensi cermin)

- Hasil job yang di-*cleanup* (usia >48 jam, atau job dihapus kapan pun)
  ikut menghapus foldernya di share publik Nextcloud — tautan unduh
  publik mati bersamaan dengan hasil lokal, tidak ada berkas yatim.
- `ncshare.delete_folder(job_id)` (best-effort): gagal jaringan/izin tidak
  menggagalkan pembersihan lokal; status `purged`/`purge_detail`
  tercatat di detail job untuk inspeksi.
- Test: +2 pytest (purge sukses & purge gagal tidak menggagalkan hapus job).

---

## v2.46.2 — 30 September 2026 (Transcoder: tautan unduh publik via share Nextcloud)

**Masalah:** tautan unduhan hasil transcode terikat login WorkHub — tidak
bisa dibagikan ke pihak luar (mis. vendor, tim konten) tanpa memberi
akun.

- Panel **share publik** di UI Transcoder (khusus admin): tempel URL
  Nextcloud share `https://…/index.php/s/<token>` + password →
  `POST /api/transcoder/ncshare`; tersimpan di
  `data/transcoder/nc_share.json` (volume persisten). Password tidak
  dikirim balik ke browser (hanya flag `password_set`).
- **Unggah otomatis** — saat job selesai, setiap hasil langsung diunggah
  ke folder share Nextcloud (best-effort: gagal jaringan tidak
  menggagalkan job). URL publik tersedia via tombol "Tautan publik"
  (`GET /api/transcoder/jobs/<id>/public-links`).
- Test: +8 pytest (config share, unggah, public-links, unconfigured).

---

## v2.46.1 — Desember 2026 (Transcoder: polling adaptif tab hidden + AbortController)

- Polling progres job berhenti saat tab dokumen *hidden*
  (`document.visibilitychange`) — hemat request di latar belakang.
- `AbortController` membatalkan fetch in-flight saat komponen unmount
  (hilang warning setState-unmounted).
- Test: 12 vitest TranscoderView lulus.

---

## v2.46.0 — 26 September 2026 (Transcoder: konversi link YouTube multi-format untuk role IT)

Fitur baru untuk role IT cabang (`it_sby` … `it_lpg`) + admin: konversi link
YouTube ke berbagai format audio/video.

- **Engine** `modules/transcoder/` — job manager in-memory thread-safe
  (pola news_scraper): tiap job = worker daemon (unduh yt-dlp → transcode
  ffmpeg), antrean `MAX_CONCURRENT=1` (server 3.8GB). Progres streaming
  via `-progress pipe:1` + `--newline`.
- **Format output**: mp3 (192k), m4a (128k), wav, mp4 720p, mp4 1080p,
  webm (VP9 + Opus, cpu-used 8 utk CPU lemah), mkv (stream copy).
- **REST API** (ber-session + CSRF): submit 1–10 link sekali submit
  (multi-link, strip duplikat, validasi URL YouTube), daftar job (milik
  user; admin semua), polling detail, cancel, delete (hapus hasil),
  unduh hasil (auth + path-guard + batas ekstensi).
- **Hasil disimpan** di `data/transcoder/` (volume `./data`),
  retensi 48 jam lalu auto-cleanup; nama file di-sanitize (anti
  traversal).
- **Docker**: ffmpeg & ffprobe via apt di Dockerfile; RAM limit web
  dinaikkan 1g → 1536m; volume `./data/transcoder`.
- **UI** `TranscoderView.vue`: form submit multi-link + pilih format,
  daftar job + progres per item realtime (polling 2s), cancel/delete,
  unduh hasil. Menu sidebar 🎬 di `AppLayout`, route `/transcoder`
  role IT + admin only.
- Test: 36 pytest transcoder lulus (lifecycle, antrean, cancel, unduh,
  path-traversal, ncshare); 12 vitest TranscoderView lulus.

---

## v2.45.3 — detail lengkap lihat `git show <commit>` (Scraper: cron auto-scrape aktif ulang dgn filter usia)

- Cron auto-scrape (jam 6,10,14,18 WIB) kini hanya meng-upload artikel
  maksimal `AUTO_SCRAPE_MAX_AGE_DAYS` hari (default 1) sehingga backlog
  lama tidak pernah diterjunkan ke site — pelajaran dari rollback batch
  278 artikel backdate di v2.45.2.
- Mode uji: `--dry-run` di `scripts/auto_scrape.py`.

---

## v2.45.2 (Scraper: cron auto-scrape dimatikan sementara)

- Batch catch-up 278 artikel backdate ter-rollback; cron dinonaktifkan
  sampai filter usia siap (aktif kembali di v2.45.3).

---

## v2.45.1 (Docker: cron auto-scrape — wrapper ekspor PATH)

- `python3: not found` di log cron: PATH default cron tanpa
  `/usr/local/bin` → wrapper `auto_scrape.sh` kini mengekspor PATH.

---

## v2.45.0 (Scraper: auto-scrape cron 6,10,14,18 WIB)

- Cron di image: `scripts/auto_scrape.sh` → scrape + upload terjadwal ke
  site cabang; log `data/news_scraper/auto_scrape.log`.

---

## v2.44.0 — Frontend polish & pembersihan

- Telemeetri in-out (v2.41–v2.44): mode **hybrid** (catat manual + impor
  sheet) vs **sheet** (read-only) via `system_config.inout_mode` — UI
  menyesuaikan tombol sort & input; sinkronisasi manual dari sheet
  dipicu tombol "Sinkron" (refresh roster + last_sync).
- Regresi v2.46.6 (12 Okt 2026): mode dibaca SETELAH `conn.close()`
  sehingga nilai selalu fallback 'hybrid' — fix baca selagi koneksi
  hidup + 3 pytest regresi tersendiri (`test_receptionist_inout.py`).

---

> Catatan rekonstruksi: entri v2.46.5 turun (historis) disarikan dari
> commit log `git log --grep 'v2.4'` — rincian penuh tiap versi lihat
> `git show <hash>`.

---

## v2.41.0 — In-Out Karyawan (receptionist)

Fitur pencatatan kehadiran in-out karyawan di meja resepsionis:

- Roster karyawan aktif dengan status datang/pergi hari ini,
  pencatatan keluar/masuk sekali klik, rekap harian.
- Sinkronisasi dari data sheet (impor massal) + pencatatan manual
  (hybrid) — mode dibaca dari `system_config`.
- Route: `/inout` (role receptionist/admin) di dashboard resepsionis.
- Test: pytest `test_receptionist_inout.py` (schema, mode, roster,
  stats); vitest `EmployeeInOutView`.
