# Batch 2 — Aset & Operasional Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyamakan tujuh halaman aset/operasional (termasuk Cash penuh) dengan bahasa visual Batch 1, tanpa mengubah API, logika bisnis, izin, atau data.

**Architecture:** Setiap halaman disusun ulang menjadi "meja kerja modul": `PageHeader` → `TabsNav` → strip `StatCard` (hanya bila angkanya sudah ada) → `FilterBar` → `DataTable` → `RowMenu` → `Modal`/`ConfirmDialog`. Satu komponen bersama baru (`TabsNav`); sisanya memakai komponen Batch 1 yang sudah ada. Perubahan terbatas pada `frontend/src/**`, tes, dan artefak visual.

**Tech Stack:** Vue 3 `<script setup>`, Vite, Vitest + @vue/test-utils, Playwright (screenshot), ESLint, Flask/Pytest untuk gerbang versi.

**Spec:** `docs/superpowers/specs/2026-12-16-batch2-ops-assets-design.md`

## Global Constraints

- Hanya `frontend/src/**`, `frontend/e2e/**`, `docs/internal/ui/batch2/**`, dan berkas versi/CHANGELOG saat rilis. Tidak menyentuh API, modul backend, izin, atau data.
- Tanpa dependensi npm baru, tanpa font baru, tanpa ikon baru di `config/icons.js`.
- Tanpa emoji sebagai ikon. Ikon dari registri `Icon.vue` (stroke 1,5 px). Tombol ikon wajib `aria-label` + `title`.
- Satu aksi primer per layar (per tab = satu layar). Aksi destruktif berlabel teks + dikonfirmasi.
- Layout utuh 1440/768/390 px + dark mode; tanpa gulir horizontal halaman.
- Angka/jam `tabular-nums`; tanpa ALL-CAPS; tanpa `alert()`/`confirm()` native.
- Teks kunci yang dipakai tes dipertahankan: `Keputusan`, `ACC`, `Tolak`, `Berikutnya`, `Halaman x / y · n pengajuan`, atribut `data-field` (OpsMap), `data-testid="workspace-tab-*"`, `report-tab-*`, `action-*`, kelas `.cash-item`.
- Versi rilis **v2.148.0**; wajib lolos `scripts/check_version_stamps.py --with-db` (9/9) dan staging sebelum produksi.
- Setiap task berakhir dengan tes hijau dan commit sendiri.

## Review Focus

1. **Gulir horizontal di 390 px** — tabel padat, modal `wide`, dan tabel di dalam modal tidak boleh memaksa halaman melebar; tabel bergulir di dalam wrapper-nya.
2. **Aksi destruktif tanpa konfirmasi** — pelepasan kendaraan, hapus pengajuan/merk air minum, hapus kasbon/voucher, hapus log servis: harus berlabel teks + `ConfirmDialog`.
3. **Keyboard/fokus** — `TabsNav` panah/Home/End, `RowMenu` Esc, `Modal` focus trap: tanpa jebakan fokus dan tanpa urutan tab aneh.
4. **Emoji tersisa di komponen anak Cash** — shell bisa bersih sementara `BbmKasbonPanel`/`VoucherPanel`/laporan masih beremoji; diperiksa dengan gerbang grep.
5. **Tes lama yang mencocokkan emoji** — label berubah; semua tes yang menyebut emoji harus diperbarui di task yang sama, bukan ditinggal merah.

---

## File Structure

| Berkas | Tanggung jawab |
|---|---|
| `frontend/src/components/TabsNav.vue` (baru) | Tablist aksesibel: `role=tablist`, panah, badge, ikon. |
| `frontend/src/views/dashboard/AssetsView.vue` | Meja kerja aset: tab AC/Kendaraan/Rekomendasi/Komponen. |
| `frontend/src/views/AssignmentsView.vue` | Meja kerja penugasan: assign, tukar, lepas, pengajuan. |
| `frontend/src/views/TripsView.vue` | Log perjalanan + verifikasi. |
| `frontend/src/views/OpsMapView.vue` | Peta + riwayat + legenda. |
| `frontend/src/views/ApprovalsView.vue` | Antrean ACC + keputusan. |
| `frontend/src/views/WaterView.vue` | Pengajuan/verifikasi air minum + master merk. |
| `frontend/src/views/CashView.vue` | Shell Cash: tab, kasbon, laporan. |
| `frontend/src/components/BbmWorkspaceKpi.vue` | Strip KPI BBM. |
| `frontend/src/components/BbmActionQueue.vue` | Antrean tindakan BBM. |
| `frontend/src/components/BbmKasbonPanel.vue` | Panel klaim BBM & subsidi. |
| `frontend/src/components/ClaimVerifyCard.vue` | Kartu verifikasi klaim. |
| `frontend/src/components/VoucherPanel.vue` | Panel voucher rekanan. |
| `frontend/src/views/RekapView.vue`, `ExpensesView.vue`, `AnalyticsView.vue` | Laporan di tab Laporan Cash. |

---

### Task 1: `TabsNav` — tablist aksesibel

**Files:**
- Create: `frontend/src/components/TabsNav.vue`
- Test: `frontend/src/components/TabsNav.test.js`

**Interfaces:**
- Consumes: `Icon.vue` (nama registri), token `main.css`.
- Produces: `TabsNav` dengan props `items: Array<{key:string,label:string,icon?:string,count?:number,badge?:string|number}>`, `modelValue: String`, `ariaLabel: String`; emit `update:modelValue`.
  Markup: `<div class="tabs-nav" role="tablist" :aria-label="ariaLabel">`, tiap tombol `role="tab"`, `:aria-selected`, `:tabindex="active ? 0 : -1"`, `:aria-controls="'panel-'+item.key"`.

- [ ] **Step 1: Tulis tes yang gagal**

`TabsNav.test.js`: mount dengan `items=[{key:'ac',label:'AC',icon:'wrench',count:3},{key:'veh',label:'Kendaraan',icon:'car',count:0},{key:'rec',label:'Rekomendasi',icon:'chart',badge:2}]`, `modelValue:'ac'`.
Tes: (a) tiga `[role=tab]`, `aria-selected` hanya pada AC; (b) badge angka tampil untuk count>0 dan **tidak** tampil untuk count 0; (c) `ArrowRight`/`ArrowLeft`/`Home`/`End` memindahkan seleksi dan mengemit `update:modelValue`; (d) roving: hanya tab aktif `tabindex=0`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/TabsNav.test.js`
Expected: FAIL — `Failed to resolve import "./TabsNav.vue"`.

- [ ] **Step 3: Implementasikan `TabsNav.vue`**

Tombol: `class="tab-btn"` + `class="active"`; ikon `<Icon :name="item.icon" :size="16" />` dengan `aria-hidden="true"`; label teks; badge `<span class="tab-count">{{ item.badge ?? item.count }}</span>` hanya bila nilai > 0. Handler `onKey` memakai `items` berurutan; fokus dipindah ke tombol tujuan (`nextTick`).

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/TabsNav.test.js`
Expected: PASS (4 tes).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/TabsNav.vue frontend/src/components/TabsNav.test.js
git commit -m "feat(ui): TabsNav tablist aksesibel untuk Batch 2"
```

---

### Task 2: Aset & Pemeliharaan

**Files:**
- Modify: `frontend/src/views/dashboard/AssetsView.vue` (542 baris)
- Test: `frontend/src/views/dashboard/AssetsView.test.js` (baru)

**Interfaces:**
- Consumes: `PageHeader`, `TabsNav` (Task 1), `SectionCard`, `StatCard`, `FilterBar`, `DataTable`, `RowMenu`, `StatusBadge`, `EmptyState`, `Modal`, `ConfirmDialog`.
- Produces: tidak ada API baru; endpoint tetap `/api/assets/*`.

- [ ] **Step 1: Tulis tes yang gagal**

Tes dengan `api` di-mock (`vi.mock('../../api')`), `ConfirmDialog` nyata:
(a) tab "Kendaraan" memanggil `GET /api/assets/vehicles`; (b) tombol `Log servis` membuka modal berjudul memuat `Log Servis`; (c) hapus AC memanggil `ask` (dialog) sebelum `DELETE /api/assets/ac/:id` — assert `api` belum dipanggil sebelum konfirmasi; (d) `GET /api/assets/summary` gagal → teks `Ringkasan gagal dimuat` tampil dan tombol `Coba lagi` memanggil ulang; (e) health 45 → badge teks `Perlu servis`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/dashboard/AssetsView.test.js`
Expected: FAIL (teks/struktur baru belum ada).

- [ ] **Step 3: Ubah `AssetsView.vue`**

Ganti blok header/tab dengan `PageHeader icon="wrench"` + `TabsNav` (AC, Kendaraan, Rekomendasi dengan badge `summary.pending`, Komponen). `StatCard` per tab AC/Kendaraan memakai ikon registri (`wrench`, `check-circle`, `alert-triangle`, `chart`). Filter AC → `FilterBar` (`Cari`, `Status`, `Terapkan`, `Reset`, `resultCount`). Tabel → `DataTable` dengan `:columns`, `:rows`, `:loading`, `:error="err"`, `empty-text`, slot aksi: tombol teks `Log servis` + `RowMenu` (`Edit`, `Hapus`). Health → `StatusBadge` (`success` ≥70 / `warning` 50–69 / `danger` <50) dengan label `Sehat`/`Perlu servis`/`Kritis`. Ekspor PDF pindah ke `RowMenu` kartu (`Ekspor PDF`). Ringkasan gagal → `alert alert-error` + `Coba lagi`. Hapus log servis di modal jadi tombol teks `Hapus`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/dashboard/AssetsView.test.js`
Expected: PASS (5 tes).

- [ ] **Step 5: Gerbang emoji + commit**

Run: `grep -P '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]' frontend/src/views/dashboard/AssetsView.vue`
Expected: tidak ada keluaran.

```bash
git add frontend/src/views/dashboard/AssetsView.vue frontend/src/views/dashboard/AssetsView.test.js
git commit -m "feat(ui): meja kerja Aset & Pemeliharaan"
```

---

### Task 3: Penugasan Driver

**Files:**
- Modify: `frontend/src/views/AssignmentsView.vue`
- Test: `frontend/src/views/AssignmentsView.test.js`, `frontend/src/views/AssignmentsView.swapRequests.test.js` (perbarui)

**Interfaces:**
- Consumes: `TabsNav`, `SectionCard`, `StatCard`, `DataTable`, `RowMenu`, `Modal`, `ConfirmDialog` (opsi `input:true`), `StatusBadge`.
- Produces: alur `release` baru — `POST /api/assignments/release` body `{nopol, reason, ga_name}` dengan `reason` dari dialog (default `Dilepas`).

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) Baris aktif → `RowMenu` berisi `Lepas kendaraan`; klik membuka dialog berisi input alasan; setelah konfirmasi `POST /api/assignments/release` menerima `{nopol, reason:'Ban bocor', ga_name:'GA Surabaya'}`; `api` tidak dipanggil bila dialog dibatalkan.
(b) Polling: dengan fake timer, setelah muat pertama `LoadingState` tidak muncul lagi saat interval 60 dtk berjalan (`text()` tidak memuat `Memuat penugasan`), dan caption `Diperbarui` tampil.
(c) Tolak tanpa catatan → teks galat inline `Catatan penolakan wajib diisi` (bukan diam).
(d) Perbarui tes lama: `✅ Tukar` → `Tukar`, `Catatan` tetap, `.modal-overlay` dan `[aria-label="Keputusan pengajuan"]` tetap valid.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/AssignmentsView.test.js src/views/AssignmentsView.swapRequests.test.js`
Expected: FAIL pada kasus (a)–(c).

- [ ] **Step 3: Ubah `AssignmentsView.vue`**

Hapus input "Lepas" bebas dari kartu atas; `SectionCard "Assign kendaraan"` berisi dua select berlabel + tombol primer `Assign`. Tambah strip `StatCard` (Aktif, Belum konfirmasi, Pengajuan menunggu). Tab → `TabsNav` (badge pengajuan). Tabel → `DataTable`; kolom Serah Terima → `StatusBadge`. Aksi baris aktif: tombol `Tukar driver` + `RowMenu` (`Catatan kendaraan`, `Lepas kendaraan`). `Lepas` memakai `confirmRef.ask({input:true, required:true, danger:true, ...})`. Ganti tiga overlay buatan sendiri dengan `Modal` (judul `Tukar Driver`, `Keputusan pengajuan`, `Catatan Kendaraan — <nopol>`). Polling: `loading` hanya saat muat pertama (`firstLoad`), refresh berikutnya diam-diam + `lastLoadedAt`; `load()` diberi guard `refreshing`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/AssignmentsView.test.js src/views/AssignmentsView.swapRequests.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/AssignmentsView.vue frontend/src/views/AssignmentsView.test.js frontend/src/views/AssignmentsView.swapRequests.test.js
git commit -m "feat(ui): meja kerja Penugasan Driver dengan lepas terkonfirmasi"
```

---

### Task 4: Log Perjalanan

**Files:**
- Modify: `frontend/src/views/TripsView.vue`
- Test: `frontend/src/views/TripsView.test.js` (baru)

**Interfaces:**
- Consumes: `PageHeader`, `FilterBar`, `DataTable`, `StatusBadge`, `Modal`, `ConfirmDialog`.
- Produces: tidak ada API baru (`/api/trips`, `/api/trip-detail/:id`, `/api/trips/:action/:id`).

- [ ] **Step 1: Tulis tes yang gagal**

(a) `GET /api/trips` dipanggil dengan `{status:'pending'}` saat mount; tombol `Terapkan` mengirim filter isian. (b) baris tabel → tombol `Detail` membuka modal dan memanggil `/api/trip-detail/:id`; (c) `Verifikasi` memunculkan `ConfirmDialog` lalu `POST /api/trips/verify/:id`; (d) `Tolak` tanpa alasan → galat inline `Alasan penolakan wajib diisi`; dengan alasan → `POST /api/trips/reject/:id` body `{reason}`; (e) tidak ada `window.alert` terpanggil (spy).

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/TripsView.test.js`
Expected: FAIL.

- [ ] **Step 3: Ubah `TripsView.vue`**

`PageHeader icon="map"`; `FilterBar` dengan label terlihat untuk driver/tanggal/status + `Terapkan`/`Reset` + jumlah hasil; `DataTable` (ID, Driver, Tanggal, Rute, `StatusBadge`, `Detail`); modal `wide` dengan ringkasan + `DataTable` stop (menggantikan `table.tbl` telanjang), tombol `Verifikasi`/`Tolak`, alasan wajib + galat inline, sukses/gagal lewat banner dekat header.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/TripsView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/TripsView.vue frontend/src/views/TripsView.test.js
git commit -m "feat(ui): meja kerja Log Perjalanan"
```

---

### Task 5: Peta Rute

**Files:**
- Modify: `frontend/src/views/OpsMapView.vue`
- Test: `frontend/src/views/OpsMapView.test.js` (perbarui)

**Interfaces:**
- Consumes: `TabsNav`, `StatCard`, `FilterBar`, `DataTable`, `StatusBadge`.
- Produces: legenda peta `.map-legend` (bukan komponen baru) dengan entri teks `Rencana`, `Realisasi`, `Riwayat`, `Garis rute`.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) Legenda tampil dengan empat label di atas; (b) KPI memakai ikon registri — assert `svg` ada di dalam kartu `1 riwayat`; (c) tab `Riwayat` memakai `DataTable` (`table.tbl` ada dan berada di dalam `.table-wrap`); (d) semua `data-field` lama tetap ada (`driver`, `nopol`, `show-history`, `hist-from`, `hist-to`, `hist-marketing`, `hist-q`, `hist-result`, `hist-nopol`); (e) teks `Riwayat disembunyikan`, `Tanpa koordinat`, `Tiba`, `Belum ada rute` dipertahankan.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/OpsMapView.test.js`
Expected: FAIL pada legenda dan wrapper riwayat.

- [ ] **Step 3: Ubah `OpsMapView.vue`**

Tab → `TabsNav` (Peta, Riwayat); filter map/riwayat → `FilterBar` (label terlihat, `data-field` dipertahankan); KPI → `StatCard` ikon registri; kartu peta diberi `SectionCard`; legenda titik warna memakai CSS `.map-dot--planned|actual|history`; tinggi `.ops-map` 520 px, `@media (max-width:900px)` → 360 px; panel samping tetap, badge check-in → `StatusBadge`; tabel riwayat → `DataTable`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/OpsMapView.test.js src/utils/opsMap.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/OpsMapView.vue frontend/src/views/OpsMapView.test.js
git commit -m "feat(ui): meja kerja Peta Rute dengan legenda"
```

---

### Task 6: ACC Atasan

**Files:**
- Modify: `frontend/src/views/ApprovalsView.vue`
- Test: `frontend/src/views/ApprovalsView.test.js` (perbarui minimal)

**Interfaces:**
- Consumes: `PageHeader`, `StatCard`, `DataTable`, `Pager`, `LoadingState`, `EmptyState`, `Modal`, `StepUpModal` (lewat store).
- Produces: tidak ada perubahan API/kontrak.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) Loading memakai `LoadingState` (teks `Memuat` + elemen skeleton) bukan kartu teks; (b) error tampil di `alert alert-error` (bukan `alert-success`); (c) kosong memakai `EmptyState`; (d) teks lama tetap: `Keputusan`, `Halaman 1 / 2 · 20 pengajuan`, `Berikutnya`, `ACC`, `Tolak`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/ApprovalsView.test.js`
Expected: FAIL pada (a)–(c).

- [ ] **Step 3: Ubah `ApprovalsView.vue`**

KPI `StatCard` (ikon `inbox`, `fuel`, `clock`); tabel → `DataTable`; error/msg → `alert-error`/`alert-success`; loading → `LoadingState`; kosong → `EmptyState icon="inbox"`; modal keputusan tetap (`Tolak`/`ACC`, catatan wajib saat menolak).

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/ApprovalsView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/ApprovalsView.vue frontend/src/views/ApprovalsView.test.js
git commit -m "feat(ui): meja kerja ACC Atasan"
```

---

### Task 7: Air Minum

**Files:**
- Modify: `frontend/src/views/WaterView.vue`
- Test: `frontend/src/views/WaterView.test.js` (perbarui)

**Interfaces:**
- Consumes: `TabsNav`, `SectionCard`, `FilterBar`, `RowMenu`, `StatusBadge`, `Modal`, `ConfirmDialog`, `EmptyState`, `LoadingState`, `ErrorState`.
- Produces: tidak ada perubahan API; label tombol baru (`Verifikasi`, `Tolak`, `PDF`, `Hapus`, `Simpan perubahan`).

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) label baru lolos: `Verifikasi`, `Tolak`, `Hapus`, `PDF`; (b) hapus pengajuan: `RowMenu` → `Hapus` membuka `ConfirmDialog` sebelum `DELETE`; (c) hapus merk memakai dialog yang sama dan tombol berlabel `Nonaktifkan`; (d) `window.alert` tidak terpanggil pada submit kosong/verifikasi gagal (galat inline); (e) tab `Master` hanya untuk finance (testid `water-tab-master` tetap).

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/WaterView.test.js`
Expected: FAIL pada label baru dan konfirmasi.

- [ ] **Step 3: Ubah `WaterView.vue`**

Header `icon="droplet"`; aksi primer per tab (`Ajukan pengiriman` / `Tambah merk`); ekspor ke `RowMenu` (`Ekspor PDF`, `Ekspor Excel`); tab → `TabsNav`; filter → `FilterBar`; baris pengajuan: aksi primer `Verifikasi` (finance, pending) atau `Detail`, `RowMenu` (`Edit`, `Tolak`, `PDF`, `Hapus`); badge status → `StatusBadge`; master merk: tombol teks `Nonaktifkan` + `ConfirmDialog`; tombol hapus item `aria-label="Hapus item"`; 10 `alert()` → `msg` banner; foto gagal → ikon `alert-triangle`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/WaterView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/WaterView.vue frontend/src/views/WaterView.test.js
git commit -m "feat(ui): meja kerja Air Minum"
```

---

### Task 8: Cash — shell, tab, dan kasbon

**Files:**
- Modify: `frontend/src/views/CashView.vue`
- Test: `frontend/src/views/CashView.test.js` (perbarui)

**Interfaces:**
- Consumes: `TabsNav`, `SectionCard`, `StatCard`, `RowMenu`, `Modal`, `ConfirmDialog`, `BbmWorkspaceKpi`, `BbmActionQueue`, `BbmKasbonPanel`, `VoucherPanel`.
- Produces: `TabsNav` untuk tab Cash dengan `data-testid="workspace-tab-<key>"` (atribut dipasang pada tombol di dalam `TabsNav` lewat slot `data-testid`? — implementasi: `TabsNav` menerima `item.testid` dan memasang `:data-testid="item.testid"`).

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) lima tab dengan ikon (bukan emoji) dan jumlah (`3 klaim`, `2 kasbon`) tetap; (b) tab `laporan` menampilkan sub-tab `report-tab-*` tetap; (c) baris kasbon: aksi primer sesuai status + `RowMenu` berisi `Hapus`; hapus membuka `ConfirmDialog` sebelum `POST /api/cash/delete/:id`; (d) tidak ada `window.alert` (spy) saat validasi kode harian gagal — galat inline.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/CashView.test.js`
Expected: FAIL pada (a), (c), (d).

- [ ] **Step 3: Ubah `CashView.vue`**

Tab → `TabsNav` dengan ikon (`fuel`, `receipt`, `wallet`, `shield`, `chart`) + `count`; pertahankan deep link `?tab`/`?view`; kartu kode harian → `SectionCard`; ringkasan kasbon → chip angka (bukan StatCard); baris `.cash-item` dipertahankan, aksi: primer per status + `RowMenu` (`Detail`, `PDF`, `Edit`, `Hapus`, `Batal`); `alert()` → `msg`; modal detail memakai label + tombol teks.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/CashView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/CashView.vue frontend/src/views/CashView.test.js frontend/src/components/TabsNav.vue
git commit -m "feat(ui): shell Cash dan tab kasbon"
```

---

### Task 9: Cash — KPI dan antrean

**Files:**
- Modify: `frontend/src/components/BbmWorkspaceKpi.vue`, `frontend/src/components/BbmActionQueue.vue`
- Test: `frontend/src/components/BbmWorkspaceKpi.test.js`, `frontend/src/components/BbmActionQueue.test.js` (baru bila belum ada)

**Interfaces:**
- Consumes: `StatCard`, `SectionCard`, `StatusBadge`.
- Produces: `BbmWorkspaceKpi` merender 4 `StatCard` (props lama tetap: `scope`); `BbmActionQueue` merender `SectionCard` + baris aksi dengan testid `action-*` tidak berubah.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) `BbmWorkspaceKpi`: 4 kartu, tiap kartu memuat `svg` (ikon registri) dan tidak memuat emoji; (b) `BbmActionQueue`: baris memiliki tombol berlabel teks dan testid `action-*` tetap; tombbol aksi memanggil emit yang sama seperti sebelumnya.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/BbmWorkspaceKpi.test.js src/components/BbmActionQueue.test.js`
Expected: FAIL.

- [ ] **Step 3: Ubah kedua komponen**

Ganti markup kartu lokal dengan `StatCard`/`SectionCard`, ikon registri, tanpa emoji; pertahankan props, emit, dan testid.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/BbmWorkspaceKpi.test.js src/components/BbmActionQueue.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/BbmWorkspaceKpi.vue frontend/src/components/BbmActionQueue.vue frontend/src/components/BbmWorkspaceKpi.test.js frontend/src/components/BbmActionQueue.test.js
git commit -m "feat(ui): KPI dan antrean Cash memakai komponen Batch 1"
```

---

### Task 10: Cash — panel BBM/Subsidi dan kartu verifikasi

**Files:**
- Modify: `frontend/src/components/BbmKasbonPanel.vue`, `frontend/src/components/ClaimVerifyCard.vue`
- Test: `frontend/src/components/BbmKasbonPanel.test.js`, `frontend/src/components/ClaimVerifyCard.test.js`

**Interfaces:**
- Consumes: `DataTable`, `FilterBar`, `StatusBadge`, `Modal`, `ConfirmDialog`, `EmptyState`.
- Produces: props/emit yang sama; tabel memakai `DataTable`; label tombol tanpa emoji.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) tabel panel memakai `table.tbl` di dalam `.table-wrap`; (b) aksi hapus/batal membuka `ConfirmDialog` sebelum memanggil API; (c) label tanpa emoji (`Verifikasi`, `Tolak`, `Hapus`); (d) state kosong memakai `EmptyState`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/BbmKasbonPanel.test.js src/components/ClaimVerifyCard.test.js`
Expected: FAIL.

- [ ] **Step 3: Ubah kedua komponen**

Ganti tabel/markup lokal dengan `DataTable` + `RowMenu`; form tetap `Modal`; hapus emoji; `alert()` → banner; tambah konfirmasi pada aksi destruktif.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/BbmKasbonPanel.test.js src/components/ClaimVerifyCard.test.js`
Expected: PASS.

- [ ] **Step 5: Gerbang emoji + commit**

Run: `grep -P '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]' frontend/src/components/BbmKasbonPanel.vue frontend/src/components/ClaimVerifyCard.vue`
Expected: tidak ada keluaran.

```bash
git add frontend/src/components/BbmKasbonPanel.vue frontend/src/components/ClaimVerifyCard.vue frontend/src/components/BbmKasbonPanel.test.js frontend/src/components/ClaimVerifyCard.test.js
git commit -m "feat(ui): panel BBM/Subsidi dan verifikasi klaim"
```

---

### Task 11: Cash — panel voucher

**Files:**
- Modify: `frontend/src/components/VoucherPanel.vue`
- Test: `frontend/src/components/VoucherPanel.test.js`

**Interfaces:**
- Consumes: `SectionCard`, `DataTable`, `RowMenu`, `Modal`, `ConfirmDialog`, `StatusBadge`.
- Produces: props/emit sama; empat tabel → `DataTable`.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) empat tabel memakai `DataTable` dan berada di `.table-wrap`; (b) hapus voucher membuka dialog konfirmasi lebih dulu; (c) tanpa emoji pada tombol; (d) testid/teks kunci yang sudah dipakai tes tetap.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/VoucherPanel.test.js`
Expected: FAIL.

- [ ] **Step 3: Ubah `VoucherPanel.vue`**

Struktur `SectionCard` per kelompok, tabel `DataTable`, aksi sekunder `RowMenu`, hapus dengan `ConfirmDialog`, form `Modal`, banner menggantikan `alert()`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/VoucherPanel.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/VoucherPanel.vue frontend/src/components/VoucherPanel.test.js
git commit -m "feat(ui): panel voucher rekanan"
```

---

### Task 12: Cash — laporan (Rekap, Realisasi, Analisis)

**Files:**
- Modify: `frontend/src/views/RekapView.vue`, `frontend/src/views/ExpensesView.vue`, `frontend/src/views/AnalyticsView.vue`
- Test: `frontend/src/views/ExpensesView.test.js`, `frontend/src/views/AnalyticsView.test.js` (perbarui); `frontend/src/views/RekapView.test.js` (baru)

**Interfaces:**
- Consumes: `FilterBar`, `DataTable`, `SectionCard`, `StatusBadge`.
- Produces: props lama (`scope`, emit `open-tab`) tetap; tidak ada perubahan parameter API.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

(a) `RekapView` memakai `DataTable` (satu `table.tbl` di `.table-wrap`) dan tombol ekspor berlabel teks tanpa emoji; (b) `ExpensesView`: tiga tabel `DataTable`, label `Ekspor` tanpa emoji; (c) `AnalyticsView`: dua tabel `DataTable`; (d) semua teks angka/label lama yang diassert tetap.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/RekapView.test.js src/views/ExpensesView.test.js src/views/AnalyticsView.test.js`
Expected: FAIL.

- [ ] **Step 3: Ubah ketiga view**

`SectionCard` sebagai bingkai, `FilterBar` untuk rentang, `DataTable` untuk tabel, ikon registri, tanpa emoji; pertahankan query/parameter dan emit.

- [ ] **Step 4: Jalankan seluruh suite + gerbang emoji**

Run: `cd frontend && npx vitest run`
Expected: seluruh tes PASS (termasuk tes lama yang tersisa).

Run: `grep -rP '[\x{1F300}-\x{1FAFF}\x{2600}-\x{27BF}]' frontend/src/views/{CashView,TripsView,OpsMapView,ApprovalsView,WaterView}.vue frontend/src/views/dashboard/AssetsView.vue frontend/src/views/{RekapView,ExpensesView,AnalyticsView,AssignmentsView}.vue frontend/src/components/{BbmKasbonPanel,BbmActionQueue,BbmWorkspaceKpi,VoucherPanel,ClaimVerifyCard}.vue`
Expected: tidak ada keluaran.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/RekapView.vue frontend/src/views/ExpensesView.vue frontend/src/views/AnalyticsView.vue frontend/src/views/RekapView.test.js frontend/src/views/ExpensesView.test.js frontend/src/views/AnalyticsView.test.js
git commit -m "feat(ui): laporan Cash memakai komponen Batch 1"
```

---

### Task 13: Artefak visual Batch 2

**Files:**
- Create: `frontend/e2e/batch2-visual.spec.ts`
- Create: `frontend/e2e/fixtures/batch2.ts`
- Create: `docs/internal/ui/batch2/` (PNG)

**Interfaces:**
- Consumes: fixture `**/api/**` (pola `batch1-visual.spec.ts` + `fixtures/admin.ts`), dev server Build 1.
- Produces: 7 halaman × 1440/768/390 × terang/gelap; `before-*` dari worktree basis `96c79a1`.

- [ ] **Step 1: Tulis spec yang gagal**

Spec: untuk tiap rute (`/assets`, `/assignments`, `/trips`, `/ops-map`, `/water`, `/approvals`, `/cash`) dan tiap viewport, buka halaman dengan fixture peran yang sesuai (`ga` untuk aset/penugasan/perjalanan/peta, `finance` untuk air minum/kas, `ga` untuk ACC), screenshot ke `docs/internal/ui/batch2/${prefix}-<nama>-<lebar>.png`. Assert: `document.documentElement.scrollWidth <= clientWidth + 1` untuk semua viewport, dan `localStorage.theme='dark'` untuk varian gelap.

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `cd /home/it/workhub-ui && E2E_BASE_URL=http://127.0.0.1:5173 E2E_CHROMIUM_PATH=/usr/bin/chromium npx --prefix frontend playwright test --config frontend/playwright.config.ts e2e/batch2-visual.spec.ts`
Expected: FAIL karena fixture belum ada.

- [ ] **Step 3: Tulis fixture + ambil `before-*` dari basis**

Fixture mengembalikan data contoh untuk tiap endpoint (`/api/assets/*`, `/api/assignments/*`, `/api/trips*`, `/api/ops/*`, `/api/water/*`, `/api/approvals`, `/api/cash/*`). Jalankan spec dengan `BATCH2_SHOT_PREFIX=before` pada worktree basis `96c79a1` (dev server port 5174).

- [ ] **Step 4: Ambil `after-*` pada branch ini dan jalankan**

Run: `BATCH2_SHOT_PREFIX=after E2E_BASE_URL=http://127.0.0.1:5173 E2E_CHROMIUM_PATH=/usr/bin/chromium npx --prefix frontend playwright test --config frontend/playwright.config.ts e2e/batch2-visual.spec.ts`
Expected: PASS; 42 PNG (7 halaman × 3 lebar × 2 mode) per prefix.

- [ ] **Step 5: Commit**

```bash
git add frontend/e2e/batch2-visual.spec.ts frontend/e2e/fixtures/batch2.ts docs/internal/ui/batch2
git commit -m "test(ui): artefak visual Batch 2 1440/768/390 dan gelap"
```

---

### Task 14: Rilis v2.148.0

**Files:**
- Modify: `CHANGELOG.md`, enam titik stamp (via skrip), `docs/internal/UI_REDESIGN.md`, `docs/internal/STAGING.md` bila perlu.

**Interfaces:**
- Consumes: `scripts/bump_version.py`, `scripts/check_version_stamps.py`.
- Produces: commit rilis `release: v2.148.0`.

- [ ] **Step 1: Tambah heading CHANGELOG**

`## v2.148.0 — 16 Desember 2026 (Batch 2 ...)` berisi ringkasan tujuh halaman, komponen `TabsNav`, dan catatan perubahan alur lepas kendaraan.

- [ ] **Step 2: Bump versi**

Run: `cd /home/it/workhub-ui && python3 scripts/bump_version.py v2.148.0`
Expected: enam berkas berubah, termasuk `frontend/public/sw.js` (`bpf-spa-20261216-v2.148.0`).

- [ ] **Step 3: Verifikasi stamp**

Run: `python3 scripts/check_version_stamps.py`
Expected: `✅ Semua titik stamp konsisten.`

- [ ] **Step 4: Perbarui dokumen**

`docs/internal/UI_REDESIGN.md`: tambah §11 hasil Batch 2 dan sesuaikan tabel rollout (Batch 2 = aset & operasional; IT pindah ke batch berikutnya). `docs/internal/STAGING.md`: contoh versi kandidat menjadi v2.148.0.

- [ ] **Step 5: Commit**

```bash
git add CHANGELOG.md frontend/public/sw.js modules/company_identity.py modules/pdf_generator.py frontend/src/stores/identity.js docs/internal/USER_LIST.md guides/USER_GUIDE.md docs/internal/UI_REDESIGN.md docs/internal/STAGING.md
git commit -m "release: v2.148.0 — Batch 2 aset dan operasional"
```

---

### Task 15: Staging, produksi, dan push

**Files:**
- Tidak ada berkas repo baru; artefak: bundle git, tag image.

**Interfaces:**
- Consumes: staging stack (`bpf-workhub-staging`) + `scripts/staging_sync.sh`, `scripts/staging_smoke.sh`.
- Produces: produksi v2.148.0 dengan tag rollback `bpf-workhub-web:pre-v2.148.0`.

- [ ] **Step 1: Build kandidat di NAS**

Run: `cd /home/it-ef/bpf-workhub-staging-src && git fetch origin && git merge --ff-only origin/main && docker build -t bpf-workhub-web:v2.148.0 .`
Expected: build sukses; `docker run --rm --entrypoint ls bpf-workhub-web:v2.148.0 -a /app/.env.staging` → *No such file*.

- [ ] **Step 2: Segarkan data + jalankan staging**

Run: `set -a; . ./.env.staging; set +a; bash scripts/staging_sync.sh` lalu
`WEB_IMAGE=bpf-workhub-web:v2.148.0 docker compose -p bpf-workhub-staging --env-file .env.staging -f docker-compose.staging.yml up -d web` lalu
`EXPECTED_VERSION=v2.148.0 bash scripts/staging_smoke.sh`
Expected: `SMOKE OK — running_version v2.148.0`.

- [ ] **Step 3: Uji manual di staging (SSH tunnel)**

Login admin + satu akun MFA; assign lalu lepas kendaraan (konfirmasi alasan), verifikasi satu perjalanan, ajukan + verifikasi satu air minum, setujui satu kasbon, putuskan satu ACC. Expected: semua tercatat di DB staging, tanpa galat konsol.

- [ ] **Step 4: Promosikan ke produksi**

Run (NAS): `docker tag bpf-workhub-web:latest bpf-workhub-web:pre-v2.148.0`; `docker tag bpf-workhub-web:v2.148.0 bpf-workhub-web:latest`; `cd /home/it-ef/bpf-workhub && docker compose up -d web` (tanpa build).

- [ ] **Step 5: Verifikasi produksi**

Run: `curl -s http://127.0.0.1:5001/api/health` → `ok`, `database ok`, `running_version v2.148.0`, `stale false`;
`docker exec -w /app bpf-workhub-web python3 scripts/check_version_stamps.py --with-db` → 9/9;
`docker top bpf-workhub-web | head` → cron + gunicorn (produksi tetap normal).

- [ ] **Step 6: Push dan catat**

Push `main` ke GitHub lewat bundle NAS (`git push origin main`), lalu catat di ledger: hash rilis, tag rollback, hasil smoke, hasil uji manual.

---

## Self-Review

- **Cakupan spec:** pola bersama (Task 1 + tiap halaman), 7 halaman (Task 2–12), Cash penuh (Task 8–12), migrasi label/tes (tiap task + Task 12), artefak visual (Task 13), rilis + staging (Task 14–15), risiko (Review Focus).
- **Langkah:** tiap task punya tes yang menuliskan assertion, perintah run + hasil yang diharapkan, dan commit; tidak ada "TBD".
- **Konsistensi nama:** `TabsNav` props `items/modelValue/ariaLabel`; `ask({input:true})`; teks `Ringkasan gagal dimuat`, `Lepas kendaraan`, `Catatan penolakan wajib diisi`, `Nonaktifkan`; testid dipertahankan.
- **Review Focus:** gulir 390 (Task 13), destruktif (Task 3, 7, 10, 11), keyboard (Task 1, 3), emoji anak Cash (Task 10, 12), tes emoji (Task 12 seluruh suite).
- **Proporsi:** rincian visual ada di spec; rencana menetapkan interface, selector, dan assertion, bukan menyalin isi komponen.
