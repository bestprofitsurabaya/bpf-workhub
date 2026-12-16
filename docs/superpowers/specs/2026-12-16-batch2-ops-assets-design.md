# Batch 2 — Aset & Operasional (desain)

Tanggal: 16 Desember 2026
Status: menunggu persetujuan
Arah: **1 — Meja kerja modul** (dipilih pengguna)
Cakupan: **A — 7 halaman + Cash penuh** (dipilih pengguna)

## 1. Tujuan

Menyamakan bahasa visual Batch 1 ("Rak modul") pada halaman aset dan
operasional, tanpa mengubah API, logika bisnis, izin, atau data:

| # | Halaman | Berkas | Baris |
|---|---|---|---|
| 1 | Aset & Pemeliharaan | `views/dashboard/AssetsView.vue` | 542 |
| 2 | Penugasan Driver | `views/AssignmentsView.vue` | 427 |
| 3 | Log Perjalanan | `views/TripsView.vue` | 126 |
| 4 | Peta Rute | `views/OpsMapView.vue` | 496 |
| 5 | Air Minum | `views/WaterView.vue` | 668 |
| 6 | ACC Atasan | `views/ApprovalsView.vue` | 200 |
| 7 | BBM, Kasbon & SPBU | `views/CashView.vue` + 4 komponen + 3 view laporan | ±3.200 |

## 2. Non-goal

- Tidak menyentuh halaman di luar daftar (Overtime, In-Out, Driver, Rekrutmen,
  Inventaris IT) — emoji di sana tetap sampai batch berikutnya.
- Tidak ada perubahan endpoint, parameter, bentuk respons, izin, atau aturan
  transisi status.
- Tanpa dependensi npm baru, tanpa font baru, tanpa ikon baru (`config/icons.js`
  sudah memuat semua nama yang dibutuhkan).
- Tidak mengubah struktur data peta (`utils/opsMap.js`) atau perhitungan laporan.

## 3. Pola bersama (meja kerja modul)

Setiap halaman mengikuti urutan yang sama:

```
PageHeader        judul + subjudul + satu aksi primer
TabsNav (bila ada) role=tablist, panah kiri/kanan, badge jumlah
StatCard strip    hanya bila angkanya sudah tersedia (tidak mengarang metrik)
FilterBar         kontrol berlabel + Terapkan + Reset + jumlah hasil
DataTable         tabel standar: loading, error, kosong, sel slot, aksi baris
RowMenu           aksi sekunder (Edit/Hapus/Unduh) — item selalu teks
Modal             form/detail, focus trap bawaan
ConfirmDialog     aksi destruktif, input alasan bila API menerimanya
```

Aturan yang diwarisi dari Batch 1 dan tetap berlaku:

- Tanpa emoji sebagai ikon; ikon dari registri (`Icon.vue`), stroke 1,5 px.
- Tanpa deklarasi lokal `.card`/`.btn`/`.badge`.
- Satu aksi primer per layar (per tab dihitung satu layar).
- Aksi destruktif: label teks + konfirmasi; tombol ikon wajib `aria-label`
  dan `title`.
- Angka dan jam `tabular-nums`; tanpa ALL-CAPS.
- Umpan balik memakai `alert alert-success|error` di dekat header (pola Batch 1),
  bukan `alert()`/`confirm()` native.
- State kosong/gagal/memuat selalu ada dan terlihat.

### Komponen baru: `TabsNav.vue`

Satu komponen untuk 6 halaman (Aset, Penugasan, Peta, Air Minum, Cash, ACC-kosong):

```
props : items [{ key, label, icon, count, badge }], modelValue, ariaLabel
emit  : update:modelValue
```

Perilaku: `role=tablist`, tiap tab `role=tab` + `aria-selected` + `aria-controls`,
panah kiri/kanan/Home/End, roving `tabindex`, ikon `aria-hidden`, badge hanya
bila > 0. Tes komponen sendiri untuk keyboard dan `aria-selected`.

## 4. Rincian per halaman

### 4.1 Aset & Pemeliharaan

- **Header:** ikon `wrench`; aksi primer per tab: `Tambah AC`, `Tambah
  Kendaraan`, `Perbarui rekomendasi`, `Tambah komponen`.
- **Tab:** `TabsNav` — AC, Kendaraan, Rekomendasi (badge pending), Komponen.
- **KPI:** AC: total unit, aktif, rusak/maintenance, rekomendasi tertunda.
  Kendaraan: total, aktif, tidak aktif, rekomendasi tertunda. Tab lain tanpa KPI.
- **Filter:** hanya AC — cari (ID/merk/lokasi), status, Terapkan, Reset,
  jumlah hasil. "Ekspor PDF" pindah ke `RowMenu` header kartu (aksi sekunder).
- **Tabel:** `DataTable`; kolom tetap. Health memakai `StatusBadge` (Sehat /
  Perlu servis / Kritis) berisi skor. Aksi baris: `Log servis` (tombol teks)
  + `RowMenu` (Edit, Hapus).
- **Rekomendasi:** `RowMenu` (Selesai, Batalkan); Batalkan bisa dikembalikan →
  tanpa konfirmasi. **Komponen:** `RowMenu` (Edit).
- **Modal log servis:** tombol hapus log menjadi teks `Hapus` + `aria-label`,
  dikonfirmasi `ConfirmDialog` (hari ini ikon tanpa label dan tanpa konfirmasi).
- **State:** ringkasan gagal dimuat hari ini disembunyikan diam-diam → jadi
  banner `alert-error` + tombol Coba lagi.

### 4.2 Penugasan Driver

- **Header:** ikon `car`; aksi primer `Assign` di `SectionCard` "Assign kendaraan"
  (pilih kendaraan + driver berlabel).
- **Pelepasan kendaraan** pindah dari input nopol bebas ke aksi baris
  `Lepas kendaraan` (`RowMenu`, danger) memakai `ConfirmDialog` dengan input
  alasan (default "Dilepas") — API tetap `{nopol, reason, ga_name}`.
- **KPI:** aktif, belum konfirmasi, pengajuan menunggu (dihitung dari data
  yang sudah dimuat).
- **Tab:** `TabsNav` — Saat Ini, Pengajuan (badge), Riwayat Tukar.
- **Polling 60 dtk:** refresh diam-diam setelah muat pertama (tabel tidak
  diganti skeleton); caption `Diperbarui HH:MM`; cegah tumpang tindih.
- **Kegagalan sebagian:** endpoint yang gagal dicatat → banner "Sebagian data
  gagal dimuat" + Coba lagi (hari ini ditelan `.catch(() => [])`).
- **Modal:** tiga overlay buatan sendiri → `Modal` (focus trap). Judul
  "Keputusan pengajuan" dipertahankan agar `aria-label` tes lama tetap valid.
  Tolak tanpa catatan menampilkan galat inline (hari ini diam).

### 4.3 Log Perjalanan

- **Header:** ikon `map`; tanpa KPI (tidak ada endpoint agregat).
- **FilterBar:** driver, tanggal, status, Terapkan, Reset; caption jumlah.
- **Tabel:** `DataTable` (ID, Driver, Tanggal, Rute, Status badge, Detail).
- **Detail:** `Modal wide` — ringkasan meta + tabel stop (dibungkus gulir yang
  benar; hari ini tabel 640 px di dalam modal 520 px).
- **Aksi:** `Verifikasi` (primer, `ConfirmDialog`) dan `Tolak` (danger, alasan
  wajib, galat inline). `alert()` native dihapus.

### 4.4 Peta Rute

- **Header:** ikon `pin`; tab `Peta` / `Riwayat` via `TabsNav`.
- **Filter:** tanggal, driver, nopol, `Tampilkan`; atribut `data-field` yang
  dipakai tes dipertahankan.
- **KPI:** rute, stop, check-in, belum ditugaskan, riwayat — `StatCard` dengan
  ikon registri.
- **Peta:** tinggi 520 px desktop / 360 px ponsel; **legenda baru** (Rencana,
  Realisasi, Riwayat, garis rute) memakai titik warna, bukan emoji; tetap
  `role="img"` + `aria-label`.
- **Panel samping:** kartu rute, nomor stop, badge check-in, "Tanpa koordinat".
- **Riwayat:** `FilterBar` + `DataTable` (hari ini memakai kelas `.table` yang
  tidak ada CSS-nya dan tanpa wrapper gulir).

### 4.5 Air Minum

- **Header:** ikon `droplet`; aksi primer per tab: `Ajukan pengiriman` (OB) /
  `Tambah merk` (Finance). Ekspor PDF/Excel menjadi `RowMenu` "Ekspor".
- **Tab:** `TabsNav` — Pengajuan (jumlah), Master Merk (jumlah).
- **Filter:** Dari, Sampai, Status, Cari, Tampilkan, Bulan ini.
- **Daftar pengajuan:** kartu dokumen (bukan tabel) dirapikan: badge status,
  meta (tanggal, OB, jumlah item), aksi primer `Verifikasi` (Finance, pending)
  atau `Detail`; `RowMenu`: Edit, Tolak, PDF, Hapus (danger + `ConfirmDialog`).
- **Master merk:** kartu per jenis; `Nonaktifkan` jadi tombol teks + konfirmasi
  (hari ini ikon `✖` tanpa `aria-label`).
- **Modal:** 4 modal + lightbox dipertahankan; tombol hapus item diberi
  `aria-label`; 10 `alert()` native diganti banner inline.
- **Foto:** fallback "Foto gagal dimuat" memakai ikon `alert-triangle`.

### 4.6 ACC Atasan

- **Header:** ikon `check-circle`; aksi `Muat ulang` (sekunder).
- **KPI:** Menunggu saya, Kasbon/BBM, Overtime — `StatCard` + ikon.
- **State:** memuat → `LoadingState`; error → banner `alert-error` (hari ini
  banner hijau); kosong → `EmptyState` (ikon `inbox`).
- **Tabel:** `DataTable` + `Pager`; tombol `Keputusan`.
- **Modal keputusan:** `Tolak` / `ACC`, catatan wajib saat menolak, galat inline;
  teks `Keputusan`, `ACC`, `Tolak`, `Berikutnya`, dan `Halaman x / y · n pengajuan`
  dipertahankan (dipakai tes).

### 4.7 Cash penuh (BBM, Kasbon & SPBU)

Ukuran sebenarnya: `CashView` 622 + `BbmKasbonPanel` 805 + `VoucherPanel` 473 +
`BbmWorkspaceKpi` 163 + `BbmActionQueue` 150 + `ClaimVerifyCard` 466 +
`RekapView` 216 + `ExpensesView` 470 + `AnalyticsView` 308.

- **Header/tab:** `TabsNav` dengan ikon + jumlah: BBM, Kasbon, Voucher, Subsidi
  (Finance), Laporan. `data-testid="workspace-tab-*"` dan `report-tab-*`
  dipertahankan (tes + deep link `?tab`/`?view`).
- **KPI:** `BbmWorkspaceKpi` menjadi strip `StatCard` (scope tetap).
- **Antrean:** `BbmActionQueue` menjadi `SectionCard` dengan baris aksi
  berlabel; testid `action-*` dipertahankan.
- **Kasbon:** kode harian (`SectionCard`), ringkasan 4 status sebagai chip
  angka, filter chip tetap; baris `cash-item` dipertahankan (dipakai tes) tapi
  aksi pindah: satu aksi primer sesuai status + `RowMenu` (Detail, PDF, Edit,
  Hapus, Batal). Hapus/Batal → `ConfirmDialog`.
- **BBM/Subsidi:** `BbmKasbonPanel` + `ClaimVerifyCard` — tabel ke `DataTable`,
  form ke `Modal`, emoji dihapus, `alert()` diganti banner.
- **Voucher:** `VoucherPanel` — 4 tabel ke `DataTable`, aksi ke `RowMenu`,
  hapus dengan konfirmasi.
- **Laporan:** `RekapView`, `ExpensesView`, `AnalyticsView` — `FilterBar` +
  `DataTable` + ekspor; tanpa perubahan query/parameter.
- **Modal detail/aksi Cash:** label beremoji dihapus; `Konfirmasi` tetap.

## 5. Migrasi label & tes

Label tombol menjadi teks tanpa emoji, jadi tes yang mencocokkan emoji ikut
diperbarui pada task yang sama (bukan di akhir):

| Berkas tes | Perubahan |
|---|---|
| `views/WaterView.test.js` | `✅ Verifikasi` → `Verifikasi`, `✖ Tolak` → `Tolak`, `🗑️` → `Hapus`, `📄 PDF` → `PDF`, `💾 Simpan Perubahan` → `Simpan perubahan` |
| `views/CashView.test.js` | `📄 PDF` → `PDF`; testid tetap |
| `components/{BbmKasbonPanel,VoucherPanel,BbmWorkspaceKpi,ClaimVerifyCard}.test.js` | label tanpa emoji |
| `views/{AnalyticsView,ExpensesView}.test.js` | label/ekspor tanpa emoji |
| `views/AssignmentsView*.test.js` | `✅ Tukar` → `Tukar`; `.modal-overlay` + `aria-label="Keputusan pengajuan"` tetap |
| `views/ApprovalsView.test.js` | tetap (teks dipertahankan) |
| `views/OpsMapView.test.js` | `data-field` + teks dipertahankan; tambah tes legenda |
| baru | `AssetsView.test.js`, `TripsView.test.js`, `TabsNav.test.js` |

## 6. Urutan kerja (gelombang)

1. **Fondasi:** `TabsNav` + tes, token/kartu bersama bila perlu.
2. **Gelombang A:** Aset, Penugasan, Log Perjalanan.
3. **Gelombang B:** Peta Rute, ACC Atasan, Air Minum.
4. **Gelombang C:** Cash — shell/tab kasbon → `BbmWorkspaceKpi` +
   `BbmActionQueue` → `BbmKasbonPanel` + `ClaimVerifyCard` → `VoucherPanel`
   → tiga view laporan.
5. **Verifikasi & rilis:** tes, lint, build, screenshot, staging, produksi.

Setiap gelombang berakhir dengan `npm run test` hijau dan commit terpisah.

## 7. Verifikasi

- **Unit:** seluruh Vitest hijau; tes baru untuk `TabsNav`, Aset, Perjalanan,
  legenda peta; tes lama diperbarui.
- **Visual:** Playwright fixture `**/api/**` untuk 7 halaman × 1440/768/390 ×
  terang/gelap; tanpa gulir horizontal halaman di 390 px; drawer/menu baris
  dan modal diperiksa fokusnya. Artefak di `docs/internal/ui/batch2/`.
- **Keyboard:** tablist (panah/Home/End), `RowMenu` (Esc), modal (focus trap),
  tombol ikon punya nama aksesibel.
- **Staging:** `staging_sync.sh` → smoke `EXPECTED_VERSION=v2.148.0`, lalu uji
  manual: assign + lepas kendaraan, verifikasi perjalanan, ajukan + verifikasi
  air minum, setujui kasbon, putuskan ACC.
- **Produksi:** build kandidat sekali → staging → tag rollback
  `bpf-workhub-web:pre-v2.148.0` → promosikan image yang sama → health + 9/9
  stamp.

## 8. Risiko

| Risiko | Mitigasi |
|---|---|
| Label berubah → tes merah | tes diperbarui di task yang sama; teks kunci (`Keputusan`, `ACC`, `Tolak`, `Berikutnya`, `data-field`) dipertahankan |
| Cash 3.200 baris | dipecah 5 task; tidak menyentuh query/parameter; tes panel jadi jaring |
| Polling Penugasan mengedip | refresh diam-diam + caption waktu |
| Pelepasan via baris mengubah kebiasaan | tombol jelas di `RowMenu` + konfirmasi beralasan; dicatat di CHANGELOG |
| Peta Leaflet di tes | logika peta tidak diubah, hanya markup/legenda |
| Tabel padat di ponsel | `DataTable` sudah punya wrapper gulir; uji 390 px tiap halaman |

## 9. Definisi selesai

1. Tujuh halaman bebas emoji-ikon, memakai `PageHeader`/`TabsNav`/`StatCard`/
   `FilterBar`/`DataTable`/`RowMenu`/`Modal`/`ConfirmDialog`.
2. Semua aksi destruktif berlabel teks dan dikonfirmasi; tidak ada `alert()`
   atau `confirm()` native di tujuh halaman dan komponen Cash.
3. Layout utuh 1440/768/390 + gelap, tanpa gulir horizontal halaman.
4. Tes hijau (termasuk tes baru), lint bersih, build sukses.
5. Screenshot `before-*`/`after-*` Batch 2 tersimpan.
6. Lulus staging dan tayang sebagai v2.148.0 dengan tag rollback.
