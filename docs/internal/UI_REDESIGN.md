# UI Redesign BPF WorkHub — Rencana Kerja

Status: **disetujui**, pilot CCTV sedang dikerjakan
Tanggal: 14 Desember 2026
Pemilik: tim IT (it_sby / HO admin)

## 1. Tujuan

1. Menyamakan seluruh halaman pada satu bahasa visual yang sudah ada
   (`frontend/src/styles/main.css`), bukan 44 halaman yang masing-masing
   mendeklarasikan ulang `.card`, `.btn`, dan `.badge`.
2. Menghilangkan friksi nyata pada alur kerja: alur yang tidak jelas,
   kontrol yang tidak perlu, status yang tidak informatif, dan aksesibilitas.
3. Memberi setiap halaman satu elemen khas yang mengikuti subjeknya —
   bukan kartu SaaS generik yang sama di semua tempat.

**Bukan tujuan:** mengubah API, logika bisnis, izin akses, atau data.
Redesign hanya menyentuh `frontend/src/` (view, komponen, CSS).

## 2. Peran Stitch

Stitch adalah generator desain visual, **bukan auditor**. Audit heuristik
dikerjakan dari kode + tangkapan layar; Stitch membuat alternatif visual;
pemilihan arah oleh pengguna; porting ke Vue dan verifikasi oleh implementer.

Design system Stitch: `assets/8241255816511172669` (WorkHub Operations),
project `projects/15257528390691883594`.

## 3. Bahasa visual

### 3.1 Token

Dipakai apa adanya dari `main.css`: primary `#2563eb` (dark `#3b82f6`),
surface `#ffffff`, bg `#f1f5f9`, border `#e2e8f0`, text `#0f172a`,
text-2 `#475569`, text-3 `#64748b`, success `#059669`, warning `#d97706`,
danger `#dc2626`, info `#0891b2`; radius 12/10/8; spacing 4/8/12/16/24.

Tambahan hanya di dalam monitor media:

| Token | Nilai | Pakai |
|---|---|---|
| `--footage-bg` | `#0b1220` | latar monitor & timeline |
| `--footage-grid` | `#1e293b` | garis/jam timeline |
| `--footage-seg` | `#38bdf8` | segmen rekaman |
| `--footage-gap` | `#f59e0b` | celah rekaman (hatch) |
| `--footage-now` | `#fb7185` | penanda "sekarang" |

### 3.2 Tipografi

Satu keluarga: **Inter** (sudah di-host lokal). Tidak menambah font baru
dan tidak memakai monospace untuk label. Angka waktu memakai
`font-variant-numeric: tabular-nums`. Skala: 11 / 12.5 / 13.5 / 15 / 20 / 28.

### 3.3 Ritme halaman

```
PageHeader (judul, subjudul, aksi utama)
  └─ Workspace      : satu area kerja utama
  └─ Detail / Job   : hasil, progres, atau panel konteks
  └─ Riwayat        : tabel ringkas, bisa difilter
```

Aturan keras:

- Tidak ada definisi lokal `.card` / `.btn` / `.badge`.
- Satu aksi primer per layar; aksi destruktif berlabel teks + konfirmasi.
- Semua tombol ikon punya `aria-label` dan `title`.
- Setiap kontrol punya label terlihat.
- Fokus keyboard terlihat; urutan tab masuk akal.
- Dark mode diuji.
- Gerak hanya sebagai jawaban aksi; `prefers-reduced-motion` dihormati.

### 3.4 Elemen khas per domain

| Domain | Elemen khas |
|---|---|
| CCTV | Timeline jendela rekaman dengan segmen, celah terarsir, penanda waktu |
| Inventaris IT | Tabel padat + panel aset; status sebagai pita warna |
| Rekrutmen | Papan pipeline bertahap |
| Lembur / HR | Kalender beban + ringkasan angka |
| Keuangan / kas | Buku besar dua kolom dengan saldo berjalan |
| Peta operasional | Kontrol layer di atas peta |
| Admin / akses | Matriks izin yang benar-benar berbentuk matriks |

## 4. Pilot: CCTV Surabaya

Arah terpilih: **A — Konsol** (`docs/internal/ui/DECISION.md`).

### 4.1 Tata letak

```
┌ CCTV Surabaya ─────────────────── [2 DVR aktif] [Retensi 7 hari] ┐
├──────────────────────────────┬────────────────────────────────────┤
│ MONITOR (gelap)              │ KONTROL                            │
│  ┌────────────────────────┐  │  DVR / Kanal                       │
│  │ snapshot 16:9 + zona   │  │  Tanggal, jam mulai/selesai        │
│  └────────────────────────┘  │  Preset 5/15/30/60 mnt             │
│  timeline jendela terpilih   │  Tab mode: Unduh | Cari objek      │
│  legenda rekaman/celah/now   │  Zona + filter (hanya mode cari)   │
│  ringkasan segmen & celah    │  Ringkasan + satu CTA primer       │
├──────────────────────────────┴────────────────────────────────────┤
│ Job aktif: tahap, progress, ETA, [Batalkan job]                   │
├───────────────────────────────────────────────────────────────────┤
│ Riwayat job: filter status, tabel, aksi berlabel                  │
└───────────────────────────────────────────────────────────────────┘
```

Mobile: monitor lebih dulu, kontrol di bawahnya, timeline tetap dapat
digeser; daftar zona menjadi sheet di bawah gambar.

### 4.2 Perilaku

1. **Timeline jendela terpilih** (maks. `CCTV_MAX_WINDOW_MIN`, default 60
   menit) memakai data `POST /api/cctv/search` yang sama — tanpa permintaan
   tambahan dan tanpa perubahan API. Segmen proporsional, celah terarsir,
   klik segmen mengisi jam mulai, drag memilih rentang.
2. **Ringkasan sebelum eksekusi**: "2 segmen · 120 dtk · 1 celah".
3. **Mode mengubah kontrol**: unduh menyembunyikan zona; cari objek
   menampilkan zona + filter. Tidak ada kontrol mati.
4. **Snapshot punya state** memuat/gagal/coba lagi.
5. **Job**: ETA dari laju progress, tahap berjalan, satu tombol batal.
6. **Riwayat**: filter status, aksi berlabel, konfirmasi hapus.
7. Tanggal di luar retensi 7 hari diberi peringatan sebelum submit.

### 4.3 Komponen baru

- `ArchiveTimeline.vue` — segmen, celah, penanda sekarang, pemilihan rentang.
- `JobProgress.vue` — tahap, bar, ETA, aksi.

## 5. Rollout seluruh halaman

44 view di `frontend/src/views/`. Dikerjakan bertahap; setiap batch berhenti
untuk persetujuan.

| Batch | Halaman | Fokus |
|---|---|---|
| 0 (pilot) | `CctvView` | Timeline, job, konsistensi token |
| 1 | `AppLayout`, `HomeView`, `LoginView`, `ProfileView`, `SettingsView`, `UsersView`, `AccessMatrixView`, `LogsView` | Kerangka aplikasi + halaman tersibuk |
| 2 (selesai) | `AssetsView`, `AssignmentsView`, `TripsView`, `OpsMapView`, `WaterView`, `ApprovalsView`, `CashView` (+ panel BBM/kasbon/voucher/klaim), `RekapView`, `ExpensesView`, `AnalyticsView` | Aset & operasional, Cash penuh |
| 3 | `ItEfView`, `ItInventoryView`, `ItAssetDetailView`, `ItScanView`, `TranscoderView` | Inventaris IT & utilitas |
| 4 | `RecruitmentHubView`, `RecruitmentCasesView`, `RecruitmentLinksView`, `RecruitmentPortalView`, `CvOnlineView`, `CvOnlineFormView`, `ApplyView`, `TrainingFormView`, `FirstWorkView`, `FirstWorkFormView`, `AgendaView` | Pipeline rekrutmen |
| 5 | `OvertimeMeView`, `OvertimeFormView`, `PdfKitView`, `TkdView`, `TkdBankPanel`, `TkdResultsPanel`, `TkdSettingsPanel`, `MfaView`, `AccessReviewView`, `ForbiddenView`, `NotFoundView` | HR, keuangan & status |

Setiap halaman: audit → brief Stitch → 2 alternatif → pilih → port →
screenshot 1440/768/390 + dark → tes → deploy.

## 6. Verifikasi

- **Visual**: vite dev + Playwright mencegat `**/api/**` dengan fixture.
  Tidak perlu login produksi dan tidak menyentuh data asli. Tangkapan
  1440/768/390 serta dark disimpan di `docs/internal/ui/`.
- **Fungsi**: `npm run test` hijau; tes komponen baru untuk timeline.
- **Regresi**: `python3 -m pytest tests/test_cctv_*.py`.
- **Produksi**: bump versi, build image, `/api/health` `stale:false`,
  smoke manual, rollback image tersedia.

## 7. Risiko

| Risiko | Mitigasi |
|---|---|
| Interpretasi Stitch melenceng dari design system | Brief menyertakan token & larangan; port manual |
| Tampilan memutus alur biasa | Semua handler/endpoint dipertahankan |
| 44 halaman terlalu luas | Batch dengan gate persetujuan |
| Screenshot tidak mewakili data asli | Fixture dari bentuk respons produksi |
| Waktu deploy panjang | Satu batch = satu rilis; rollback per rilis |

## 8. Hasil pilot CCTV (14 Desember 2026)

- **Rilis produksi:** v2.146.0. Build terakhir termasuk perbaikan
  `ab909f8f` (klik segmen timeline). `/api/health` → `running_version
  v2.146.0`, `repo_version v2.146.0`, `stale:false`, `database:ok`.
- **Stamp versi:** 9/9 konsisten, termasuk DB master dan
  `branches.system_version` (`python3 scripts/check_version_stamps.py
  --with-db` di container).
- **Rollback:** image `bpf-workhub-web:pre-v2.146.0` tersimpan di NAS.
- **Artefak visual** (`docs/internal/ui/`): `before-*` dan `after-*` untuk
  1440/768/390 serta mode gelap; `after-cctv-search-1440/390.png`,
  `after-cctv-analyze-1440.png`, `after-cctv-finished-1440.png`,
  `after-cctv-empty-390.png`.
- **Verifikasi:** `npm run lint` bersih; 680 tes Vitest lulus; 64 tes
  pytest CCTV lulus (9 dilewati sesuai konfigurasi); 7 tes Playwright
  (screenshot + perilaku) lulus, termasuk tidak ada gulir horizontal di
  390 px dan ring fokus keyboard.
- **Belum tercakup:** sidebar/topbar masih memakai emoji sebagai ikon
  (Batch 1), dan uji login langsung ke produksi tidak dilakukan dari mesin
  ini — verifikasi produksi memakai health, stamp versi, dan aset hasil
  build.
- **Temuan yang diperbaiki saat pilot:** klik segmen timeline tidak pernah
  terpicu karena pointer capture memindahkan target klik ke track; pilihan
  yang jatuh di luar jendela arsip (mis. jam 00:00 hari berikutnya) kini
  ditolak dengan pesan.
- **Batch berikutnya:** Batch 1 (kerangka aplikasi + halaman tersibuk)
  menunggu persetujuan; rencana dipecah menjadi dokumen terpisah sebelum
  eksekusi.

## 9. Hasil Batch 1 (16 Desember 2026)

- **Rilis produksi:** v2.147.0. `/api/health` → `status:ok`,
  `database:ok`, `running_version v2.147.0`, `repo_version v2.147.0`,
  `deploy.stale:false`.
- **Stamp versi:** 9/9 konsisten (7 berkas + DB master +
  `branches.system_version`, dijalankan di dalam container).
- **Rollback:** image `bpf-workhub-web:pre-v2.147.0` tersimpan di NAS.
- **Cakupan:** kerangka aplikasi (`AppLayout`, `config/menu.js`) dan tujuh
  halaman inti — Beranda, Login, Profil, Pengaturan, User & Driver,
  Matriks Akses, Audit Log. Tanpa perubahan API, izin, atau data.
- **Komponen baru:** `Icon.vue` + registri `config/icons.js` (garis 24×24,
  stroke 1,5 px, tanpa `v-html`), `RowMenu.vue` (aksi sekunder tabel),
  `PageHeader`, `SectionCard`, `StatCard`, `EmptyState`, `ErrorState`, dan
  dialog pencarian menu berbasis `Modal`.
- **Artefak visual** (`docs/internal/ui/batch1/`): `before-*` dan `after-*`
  untuk 1440/768/390, mode gelap, drawer ponsel, pencarian menu, snapshot
  log, serta keadaan kosong dan gagal.
- **Verifikasi:** 729 tes Vitest lulus (88 berkas), `npm run lint` bersih,
  `npm run build` sukses, 10 tes Playwright lulus (termasuk tanpa gulir
  horizontal di 390 px dan fokus drawer). Pytest backend: 2093 lulus,
  41 dilewati; 4 gagal + 11 error seluruhnya karena sandbox tidak punya
  host MySQL `db`/`SECRET_KEY` (bukan perubahan UI) — diulang dengan
  `SECRET_KEY` tetap gagal pada `db:3306`.
- **Temuan:** kolom tabel kosong tidak lagi memaksa lebar minimum 640 px;
  `table.tbl.is-empty thead` disembunyikan agar EmptyState tidak memicu
  gulir horizontal. Filter lanjutan log memakai tombol, bukan `<details>`,
  karena Chromium mengabaikan `display:contents` pada ringkasan.
- **Batch berikutnya:** halaman aset dan operasional (Batch 2) menunggu
  persetujuan; emoji masih ada di halaman yang belum disentuh.

## 10. Definisi selesai (per halaman)

1. Tidak ada deklarasi lokal `.card` / `.btn` / `.badge`.
2. Semua tombol ikon ber-`aria-label`; fokus keyboard terlihat.
3. Layout utuh pada 1440, 768, 390 px; dark mode utuh.
4. State kosong, memuat, gagal, berhasil semuanya punya tampilan.
5. `npm run test` hijau; tidak ada perubahan perilaku API.
6. Tangkapan layar sebelum/sesudah dilampirkan.
7. Batch 2 dan seterusnya wajib lulus staging sebelum produksi — lihat
   [STAGING.md](STAGING.md).

## 11. Hasil Batch 2 (16 Desember 2026)

- **Rilis:** v2.148.0 (Batch 2: aset, operasional, dan Cash penuh); gerbang
  staging wajib lulus sebelum promosi produksi.
- **Cakupan:** tujuh halaman — Aset & Pemeliharaan, Penugasan Driver, Log
  Perjalanan, Peta Rute, Air Minum, ACC Atasan, BBM/Kasbon/SPBU — plus Cash
  penuh (KPI, antrean tindakan, panel BBM/kasbon, voucher rekanan, subsidi
  tepat, laporan Rekap/Realisasi/Analisis). Tanpa perubahan API, izin, atau
  data.
- **Komponen:** `TabsNav.vue` untuk tablist aksesibel lintas halaman; panel
  Cash memakai `SectionCard`, `FilterBar`, `DataTable`, `StatCard`,
  `StatusBadge`, `EmptyState`, `Modal`, dan `ConfirmDialog`; `ReportMeta`
  memakai ikon registri.
- **Perubahan alur:** pelepasan kendaraan pindah ke aksi baris `Lepas
  kendaraan` + dialog alasan (default "Dilepas"); destructive action lain di
  cakupan ini berlabel teks dan terkonfirmasi.
- **Artefak visual** (`docs/internal/ui/batch2/`): `before-*` dan `after-*`
  untuk 7 halaman × 1440/768/390 × terang/gelap = 84 PNG.
- **Verifikasi:** 769 tes Vitest lulus (93 berkas), `npm run lint` bersih,
  `npm run build` sukses, 14 tes Playwright Batch 2 lulus (tanpa gulir
  horizontal di semua viewport dan kelas dark aktif pada varian gelap).
- **Temuan:** KPI Cash dipertahankan lima kartu agar tidak ada angka yang
  hilang; ambang kesehatan aset 50/70 dengan fixture uji di 55; tombol Tolak
  tetap nonaktif tanpa catatan sambil menampilkan petunjuk inline.
- **Batch berikutnya:** inventaris IT & utilitas, pipeline rekrutmen, lalu
  HR/keuangan/status; emoji di luar cakupan Batch 2 masih ada.


## 12. Audit keseragaman UI (17 Desember 2026)

Audit kode + `impeccable detect` atas `frontend/src` menemukan:

- **Sudah diperbaiki (Batch 0–2 + komponen bersama):** warna status/latar di
  Water/Cash/Analytics/Expenses kini memakai token (`--success`, `--warning`,
  `--danger`, `--primary`, `--border`); tabel mentah di Settings/Users/Water
  diberi `<caption class="sr-only">` + `scope="col"`; override lokal
  `.badge*` di GaDashboard/BBMTab/ServiceTab dihapus sehingga memakai badge
  global beserta varian gelapnya.
- **Belum masuk batch (43 dari 61 view):** batch 3 (inventaris IT & utilitas),
  batch 4 (pipeline rekrutmen, CV, FirstWork, Agenda), batch 5 (HR, keuangan,
  status), ditambah dashboard per peran dan tab driver. Masih ada definisi
  lokal `.card`/`.btn` di ItEfView, PdfKitView, TranscoderView, MfaView;
  emoji pada 49 berkas; `alert()`/`confirm()`/`prompt()` di OvertimeView,
  FirstWorkView, RecruitmentCasesView, GaDashboard, DriverView; dan tabel
  mentah tanpa caption di sebagian view tersebut.
- **Catatan verifikasi:** `npm test` 777 tes lulus; satu berkas
  (`OpsMapView.test.js`) gagal karena `frontend/node_modules` host CSS NAS
  belum memuat `leaflet` (stale), bukan kegagalan kode — build Docker memakai
  `npm install` bersih dari `package*.json`.
- **`impeccable detect`:** 16 temuan ringan (border-left aksen dekoratif,
  em-dash berlebih di teks FirstWork); tidak ada pelanggaran kontras atau
  anti-pattern berat.

Langkah berikutnya tetap sesuai bagian 5: batch 3 → 4 → 5 dengan persetujuan
per batch; audit ini tidak mengubah API, izin, atau data.

## 13. Hasil Batch 3 (18 Desember 2026)

- **Rilis:** v2.152.0 (Batch 3: inventaris IT & utilitas); staging lulus
  sebelum promosi produksi.
- **Cakupan:** lima halaman — News Scraper (`ItEfView`), Inventaris IT
  (`ItInventoryView`), Detail Aset (`ItAssetDetailView`), Scan Aset
  (`ItScanView`), dan Transcoder (`TranscoderView`). Tanpa perubahan API,
  izin, atau data.
- **Komponen:** kelima halaman memakai `PageHeader`, `TabsNav` (`role=tab` +
  panel `role=tabpanel`), `SectionCard`, `StatCard`, `FilterBar`,
  `DataTable` (caption + `th[scope=col]` + slot `header-<key>`),
  `StatusBadge`, `Modal`, `ConfirmDialog`, `EmptyState`/`LoadingState`/
  `ErrorState`, dan `Icon`. `utils/itAssets.js` memetakan kategori/kondisi
  ke nama ikon registri dan tone badge, sehingga emoji dari `/api/it/meta`
  tidak lagi tampil.
- **Kebersihan UI:** deklarasi lokal `.card`/`.btn`/`.badge`/`.tab`/
  `.stat-card` dihapus dari kelima view; emoji dihapus; tombol ikon
  ber-`aria-label` + `title`; `alert()`/`confirm()`/`prompt()` native
  diganti `ConfirmDialog` atau pesan inline.
- **Artefak visual** (`docs/internal/ui/batch3/`): `before-*` dan `after-*`
  untuk 6 tangkapan (news-scraper, inventaris, inventaris-aset, aset-detail,
  scan, transcoder) × 1440/768/390 × terang/gelap = 72 PNG.
- **Verifikasi:** 809 tes Vitest lulus (97 berkas) dengan `node_modules`
  bersih, `npm run lint` bersih, `npm run build` sukses, 13 tes Playwright
  Batch 3 lulus (tanpa gulir horizontal, dark mode aktif, label aksesibel,
  konten tanpa emoji).
- **Catatan audit §12:** definisi lokal `.card`/`.btn` di ItEfView dan
  TranscoderView sudah hilang; OvertimeView, FirstWorkView,
  RecruitmentCasesView, GaDashboard, DriverView, dan PdfKitView/MfaView
  tetap menjadi pekerjaan Batch 4–5.
- **Batch berikutnya:** pipeline rekrutmen (batch 4), lalu HR/keuangan/status
  (batch 5), dengan persetujuan per batch.

## 14. Upgrade UI + PWA (30 Desember 2026)

- **Rilis:** v2.154.0. Audit ulang dengan Graphify (3.949 node/6.575 edge),
  `impeccable detect`, dan penelusuran manual; rincian di
  [`UI_AUDIT_20261230.md`](UI_AUDIT_20261230.md).
- **PWA:** manifest diberi `id`, `display_override`, `shortcuts` (Driver,
  Agenda, Profil), prefix `/workhub/app/`, ikon lengkap; halaman
  `offline.html` masuk cache shell; tombol **Pasang aplikasi** di topbar dan
  header driver (prompt Android/Chromium + petunjuk Safari iOS); service
  worker menolak cache untuk `/api/` maupun `/workhub/api/`, memakai
  `updateViaCache: 'none'`, dan mengecek pembaruan saat tab kembali aktif.
- **Dialog & tabel:** seluruh `window.alert/confirm/prompt` di view diganti
  `ConfirmDialog`, toast, atau banner inline; 16 tabel mendapat caption
  sr-only dan `scope="col"`.
- **Konsistensi visual:** temuan border aksen samping `impeccable detect`
  dihapus/diganti border penuh atau latar; deklarasi lokal `.card/.btn/.badge`
  di MfaView/PdfKitView dibersihkan.
- **Verifikasi:** lint bersih, **814 tes Vitest lulus** (98 berkas), build
  sukses, staging smoke lulus; promosi produksi v2.154.0 dengan tag rollback.


## 15. Hasil Batch 4–5 (30 Desember 2026)

- **Rilis:** v2.155.0. Seluruh 22 view Batch 4–5 dibersihkan dari emoji
  sebagai ikon: pipeline rekrutmen (hub, kasus, CV, FirstWork, TKD, tautan,
  portal/form publik) dan Agenda, lalu HR/keuangan/status (Overtime, PDF Kit,
  MFA, Review Akses, 403/404).
- **Navigasi:** `RecruitmentHubView`, `TkdView`, dan tab Agenda memakai
  `TabsNav` bersama (`role=tablist`, `aria-selected`, panel `role=tabpanel`);
  `TabsNav` mendapat atribut `data-tab`/`data-active` untuk harness uji.
- **Ikon:** semua `PageHeader`/`SectionCard`/`StatCard`/`EmptyState` memakai
  nama ikon registri; ilustrasi sukses/gagal form publik, ikon kamera upload,
  dan halaman 403/404 memakai komponen `Icon` SVG.
- **Verifikasi:** lint bersih, 814 tes Vitest lulus, build sukses,
  `impeccable detect` hanya menyisakan advisory Inter (design brief) dan
  em-dash; staging smoke lulus sebelum promosi produksi.


## 16. Overhaul PWA driver (30 Desember 2026)

- **Rilis:** v2.156.0. Header driver, kartu status, panel serah terima, dan
  navigasi bawah 4 tab dirombak memakai `Icon` SVG serta token WorkHub;
  indikator online/offline berupa titik status, pill antrean, dan tombol
  sinkron yang lebih jelas.
- **Isi tab:** `BBMTab`, `KasbonTab`, `TripTab`, `ServiceTab`,
  `OvertimeDriverTab`, `RaporTab`, `FlowGuide`, `DriverNotifBell`, dan
  `DriverProfileSheet` dibersihkan dari emoji; input/select minimal 44px dan
  tombol minimal 40px; ikon kamera, sukses, telepon, peta, dan notifikasi
  memakai registri `Icon`.
- **Verifikasi:** lint bersih, 814 tes Vitest lulus, build sukses, staging
  smoke lulus sebelum promosi produksi.
