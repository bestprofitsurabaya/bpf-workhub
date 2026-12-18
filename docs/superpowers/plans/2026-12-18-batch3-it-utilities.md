# Batch 3 — Inventaris IT & Utilitas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Menyamakan lima halaman IT/utilitas (`ItEfView`, `ItInventoryView`, `ItAssetDetailView`, `ItScanView`, `TranscoderView`) dengan bahasa visual Batch 1–2, tanpa mengubah API, logika bisnis, izin, atau data.

**Architecture:** Setiap halaman menjadi meja kerja modul: `PageHeader` (ikon registri) → `TabsNav` → `StatCard`/`SectionCard` → `FilterBar` → `DataTable` → `Modal`/`ConfirmDialog` → state `EmptyState`/`LoadingState`/`ErrorState`. `ItInventoryView` dan `ItEfView` memakai tablist aksesibel + panel `role=tabpanel`. Utilitas aset IT menyediakan nama ikon registri + tone badge; `DataTable` mendapat slot `header-<key>` untuk checkbox select-all. Tidak ada komponen ikon/dependensi baru.

**Tech Stack:** Vue 3 `<script setup>`, Vite, Vitest + @vue/test-utils, Playwright (screenshot), ESLint, Flask/Pytest untuk gerbang versi.

**Referensi:** `docs/internal/UI_REDESIGN.md` §5 (rollout) dan §10 (definisi selesai).

## Global Constraints

- Hanya `frontend/src/**`, `frontend/e2e/**`, `docs/internal/ui/batch3/**`, dan berkas versi/CHANGELOG/dokumen rilis. Tidak menyentuh API, modul backend, izin, atau data.
- Tanpa dependensi npm baru, tanpa font baru, tanpa nama ikon baru di `config/icons.js`.
- Tanpa emoji sebagai ikon; ikon dari registri `Icon.vue` (nama registri, stroke 1,5 px). Tombol ikon wajib `aria-label` + `title`.
- Tanpa `alert()`/`confirm()`/`prompt()` native; aksi destruktif berlabel teks + `ConfirmDialog`.
- Satu aksi primer per layar (per tab = satu layar); angka/jam memakai `tabular-nums`.
- Tabel wajib `<caption>` (boleh `sr-only`) + `<th scope="col">`; teks kunci tes lama dipertahankan.
- Layout utuh 1440/768/390 px + dark mode; tanpa gulir horizontal halaman.
- Versi rilis **v2.152.0**; wajib lolos `scripts/check_version_stamps.py --with-db` (9/9) dan staging sebelum produksi.
- Setiap task berakhir dengan tes hijau dan commit sendiri.

## Review Focus

1. **Emoji dari API** — `/api/it/meta` mengirim `icon` beremoji; UI wajib memetakan `code` → nama registri (`categoryIcon`) dan `COND_META.icon` hanya berisi nama registri.
2. **Tabel padat di 390 px** — `DataTable` membungkus tabel dengan `.table-wrap`; caption dan slot kolom tetap ada, select-all lewat slot `header-select`.
3. **Fokus keyboard & tab** — `TabsNav` roving tabindex, panel `role=tabpanel` ber-`aria-labelledby`, tombol ikon (log, bantuan, cetak label, sandi situs) ber-`aria-label` + `title`.
4. **Konfirmasi** — hapus situs, hapus semua/duplikat artikel, bersihkan log, abaikan kandidat, akhiri stok opname, batalkan/hapus job transcoder memakai `ConfirmDialog`.
5. **Tes lama yang mencocokkan emoji/kelas** — `ItEfView.test.js` (`📝` → `aria-label="Log aktivitas"`) dan `TranscoderView.test.js` (`.tab` → `[role="tab"]`) diperbarui di task yang sama.
6. **Perilaku tetap** — endpoint, parameter query, `route.query.tab`/`router.replace`, progress scraping, cakupan agen, CSRF FormData kondisi, dan mode stok opname tidak berubah.

---

## File Structure

| Berkas | Tanggung jawab |
|---|---|
| `frontend/src/utils/itAssets.js` | `CATEGORY_ICON`/`categoryIcon`, `STATUS_TONE`/`statusTone`, `condTone`; `COND_META.icon` nama registri + `tone`; `label`/`color`/`badge` tetap. |
| `frontend/src/components/DataTable.vue` | Slot `header-<key>` di dalam `<th scope="col">`. |
| `frontend/src/views/ItEfView.vue` | News Scraper: tab Dashboard/Sites/Scrape/Upload/SEO/Analytics/Report, stat, tabel report, modal, konfirmasi. |
| `frontend/src/views/ItInventoryView.vue` | Inventaris IT: dashboard, aset, jaringan, label & QR, stok opname. |
| `frontend/src/views/ItAssetDetailView.vue` | Detail aset: identitas, penempatan, jaringan, ubah kondisi cepat, riwayat, edit/catatan. |
| `frontend/src/views/ItScanView.vue` | Scan QR/kamera + input tag manual + ubah kondisi + mode stok opname. |
| `frontend/src/views/TranscoderView.vue` | Form job multi-link/format, histori job, filter tab, pembatalan/hapus. |
| `frontend/src/views/It*View.test.js`, `TranscoderView.test.js` | Tes Vitest kelima view (tab, modal, konfirmasi, API, aksesibilitas, emoji). |
| `frontend/e2e/batch3-visual.spec.ts` | Tangkapan layar + pemeriksaan overflow, dark mode, label aksesibel, tanpa emoji. |
| `frontend/e2e/fixtures/batch3.ts` | Stub `**/api/**` untuk kelima view (tanpa backend/data asli). |
| `docs/internal/ui/batch3/` | 72 PNG: 6 halaman × 1440/768/390 × terang/gelap × before/after. |

---

### Task 1: Utilitas ikon/tone aset IT dan slot header `DataTable`

**Files:**
- Modify: `frontend/src/utils/itAssets.js`
- Modify: `frontend/src/components/DataTable.vue`
- Test: `frontend/src/components/DataTable.test.js`

**Interfaces:**
- Consumes: `config/icons.js` (nama ikon yang sudah ada), token `main.css`.
- Produces: `categoryIcon(code) -> string`, `statusTone(status) -> 'neutral'|'success'|'info'|'warning'|'danger'`, `condTone(cond) -> tone`; `COND_META[key] = { label, icon, tone, color, badge }`; `DataTable` slot `header-${col.key}` dengan `column` sebagai slot prop.

- [x] **Step 1: Tambah tes slot header yang gagal**

`DataTable.test.js`: mount `columns=[{key:'select',label:'Pilih'}, ...]` + slot `header-select` berisi checkbox `aria-label="Pilih semua"`; assert `th[scope=col]` memuat checkbox, teks kosong, dan kolom tanpa slot tetap memakai label.

- [x] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/DataTable.test.js`
Expected: FAIL — checkbox tidak dirender karena `th` hanya `{{ col.label }}`.

- [x] **Step 3: Implementasikan perubahan**

`DataTable.vue`: di `<th>` ber-`scope="col"` render `<slot :name="\`header-${col.key}\`" :column="col">{{ col.label }}</slot>`.
`itAssets.js`: tambah `CATEGORY_ICON` + `categoryIcon`, `STATUS_TONE` + `statusTone`, `condTone`; ubah `COND_META.icon` dari emoji ke `check-circle`/`alert-triangle`, tambah `tone`; pertahankan `label`/`color`/`badge` untuk kompatibilitas.

- [x] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/DataTable.test.js`
Expected: PASS (9 tes).

---

### Task 2: News Scraper (`ItEfView`)

**Files:**
- Modify: `frontend/src/views/ItEfView.vue`
- Modify: `frontend/src/views/ItEfView.test.js`

**Interfaces:**
- Consumes: `PageHeader`, `TabsNav`, `StatCard`, `SectionCard`, `DataTable`, `FilterBar`, `StatusBadge`, `EmptyState`, `LoadingState`, `ErrorState`, `Modal`, `ConfirmDialog`, `Icon`.
- Produces: tidak ada API baru; endpoint `/api/scraper/*` tetap.

- [x] **Step 1: Perbarui tes lama yang mencocokkan emoji**

`ItEfView.test.js`: tombol log dicari lewat `button[aria-label="Log aktivitas"]`.

- [x] **Step 2: Tulis ulang tampilan**

Hapus header gelap lokal, deklarasi lokal `.card/.btn/.badge/.tab-*/.stat-card`, dan emoji di script/template/pesan. Pakai `PageHeader icon="newspaper"` + `StatusBadge` jadwal + tombol ikon Log/Panduan ber-`aria-label`+`title`; `TabsNav` 7 tab + panel `role=tabpanel`; `StatCard` dashboard; `SectionCard` Pengaturan/Aktivitas; `DataTable` untuk report (caption + slot kolom); `FilterBar` untuk filter report; `EmptyState`/`LoadingState`/`ErrorState`; `Modal`/`ConfirmDialog` (bukan `confirm`/`prompt` native). Pertahankan `route`/tab, progress, upload log, duplikat, backlinks, history, log, dan teks kunci (`Hapus Semua`, `Check`, `Hapus 2 duplikat`, `Simpan Terbaru`, `Konfirmasi final`).

- [x] **Step 3: Jalankan tes**

Run: `cd frontend && npx vitest run src/views/ItEfView.test.js`
Expected: PASS (12 tes).

---

### Task 3: Inventaris IT (`ItInventoryView`)

**Files:**
- Modify: `frontend/src/views/ItInventoryView.vue`
- Create: `frontend/src/views/ItInventoryView.test.js`

**Interfaces:**
- Consumes: semua komponen bersama + `categoryIcon`, `statusTone`, `condTone`.
- Produces: tidak ada API baru; endpoint `/api/it/*` tetap; tab dari `route.query.tab`, pindah tab → `router.replace`.

- [x] **Step 1: Tulis tes yang gagal**

Tes dengan mock `vue-router` + `api`: (a) PageHeader/TabsNav/StatCard tanpa emoji/ikon hilang; (b) pindah tab memperbarui URL, tabel aset memakai caption + `th[scope=col]` + slot status/kondisi/ikon kategori registri + badge label; (c) filter cari/reset mengirim `q`; (d) modal tambah memanggil `POST /api/it/assets`; (e) jaringan menampilkan cakupan agen/progressbar + kandidat + adopsi; (f) abaikan kandidat memakai `ConfirmDialog`, bukan `confirm` native; (g) stok opname menampilkan detail sesi + tabel riwayat; (h) tab Label & QR tanpa emoji.

- [x] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/ItInventoryView.test.js`
Expected: FAIL (struktur/komponen baru belum ada).

- [x] **Step 3: Tulis ulang tampilan**

`PageHeader icon="box"` + aksi Tambah/Impor/Scan/Cetak; `TabsNav` 5 tab + panel `role=tabpanel`; dashboard `StatCard` + `SectionCard` Aksi Cepat/Garansi/Aktivitas; tab Aset `FilterBar` + `DataTable` dengan slot `#header-select` (checkbox select-all ber-`aria-label`), aksi baris tombol ikon cetak ber-`aria-label`+`title`; tab Jaringan `SectionCard` cakupan agen + `DataTable` agen/kandidat; tab Label prosedur; tab Stok Opname `DataTable` sesi/aset; `Modal` impor/adopsi/tambah; `ConfirmDialog` untuk abaikan kandidat dan akhiri sesi. Semua emoji dihapus dari flash; `switchTab` tetap memanggil loader per tab.

- [x] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/ItInventoryView.test.js`
Expected: PASS (9 tes).

---

### Task 4: Detail Aset (`ItAssetDetailView`) dan Scan Aset (`ItScanView`)

**Files:**
- Modify: `frontend/src/views/ItAssetDetailView.vue`
- Modify: `frontend/src/views/ItScanView.vue`
- Create: `frontend/src/views/ItAssetDetailView.test.js`
- Create: `frontend/src/views/ItScanView.test.js`

**Interfaces:**
- Consumes: `PageHeader`, `SectionCard`, `StatusBadge`, `EmptyState`, `LoadingState`, `ErrorState`, `Modal`, `Icon`.
- Produces: tidak ada API baru; endpoint `/api/it/assets/:tag*`, `/lookup`, `/condition`, `/stocktake/:id/scan` tetap.

- [x] **Step 1: Tulis tes yang gagal**

`ItAssetDetailView.test.js`: (a) PageHeader/SectionCard/StatusBadge/riwayat tanpa emoji/ikon hilang; (b) loading → error dengan tombol coba lagi; (c) ubah kondisi cepat memakai `fetch` FormData + header CSRF, `rusak_berat` mengirim `status=service` saat `aktif`; (d) tambah catatan lewat modal POST events; (e) edit data lewat modal PATCH lalu modal tertutup.
`ItScanView.test.js`: (a) PageHeader + tombol kamera + input manual tanpa emoji/ikon hilang; (b) lookup manual menormalisasi huruf kecil; (c) QR berupa URL mengambil segmen tag; (d) tag tidak ditemukan → alert error; (e) `?session=5` menampilkan mode stok opname dan POST scan; (f) ubah kondisi `rusak_berat` mengirim `status: service` + badge baru; (g) `BarcodeDetector` tidak ada → pesan ramah.

- [x] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/ItAssetDetailView.test.js src/views/ItScanView.test.js`
Expected: FAIL (tes baru belum ada / emoji masih ada).

- [x] **Step 3: Tulis ulang kedua view**

Detail: `PageHeader` dinamis (ikon kondisi), grid `SectionCard` Identitas/Penempatan/Jaringan/Ubah Kondisi Cepat + `SectionCard` Riwayat, `StatusBadge` + `Icon` registri, loading/error/empty, `Modal` edit & catatan, tanpa emoji.
Scan: `PageHeader icon="camera"`, `SectionCard` Kamera QR + Input Tag Manual + hasil scan, `StatusBadge`, `LoadingState`, tombol kondisi ber-`aria-pressed`, fallback kamera aman, tanpa emoji.

- [x] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/views/ItAssetDetailView.test.js src/views/ItScanView.test.js`
Expected: PASS (5 + 7 tes).

---

### Task 5: Transcoder (`TranscoderView`)

**Files:**
- Modify: `frontend/src/views/TranscoderView.vue`
- Modify: `frontend/src/views/TranscoderView.test.js`

**Interfaces:**
- Consumes: `PageHeader`, `SectionCard`, `TabsNav`, `StatusBadge`, `EmptyState`, `ErrorState`, `LoadingState`, `ConfirmDialog`, `Icon`.
- Produces: tidak ada API baru; endpoint `/api/transcoder/*` tetap.

- [x] **Step 1: Perbarui tes lama yang mencocokkan kelas**

`TranscoderView.test.js`: tab filter dicari lewat `[role="tab"]`.

- [x] **Step 2: Tulis ulang tampilan**

Hapus `.card/.btn/.badge/.tabs/.tab` lokal dan emoji; pakai `PageHeader icon="film"`, `SectionCard` Job Baru + Histori & Hasil, `TabsNav` filter (`Semua`, `Berjalan`, `Selesai`, `Gagal/Batal`), `StatusBadge` status meta dari nama ikon registri, `EmptyState`/`LoadingState`/`ErrorState`, `ConfirmDialog` untuk batalkan/hapus. Pertahankan `.job`, `.chip`, `.bar/.fill` progress manual (`.fill` width 42% pada tes), copy link, unduh semua, dan `Share publik` form.

- [x] **Step 3: Jalankan tes**

Run: `cd frontend && npx vitest run src/views/TranscoderView.test.js`
Expected: PASS (9 tes).

---

### Task 6: Gerbang kualitas frontend

**Files:** tidak ada berkas baru.

- [x] **Step 1: Jalankan tes target + penuh**

Run: `cd frontend && npx vitest run`
Expected: seluruh tes PASS (97 berkas, 809 tes dengan `node_modules` bersih).

Run (NAS): `npx vitest run src/views/ItEfView.test.js src/views/TranscoderView.test.js src/views/ItInventoryView.test.js src/views/ItAssetDetailView.test.js src/views/ItScanView.test.js src/components/DataTable.test.js`
Expected: 6 berkas, 51 tes PASS.

- [x] **Step 2: Lint, build, dan audit statis**

Run: `cd frontend && npm run lint && npm run build`
Expected: lint bersih, build sukses.

Audit kelima view: emoji kosong, tidak ada deklarasi lokal `.card/.btn/.badge/.tab/.stat-card`, tidak ada dialog native, semua tabel ber-caption/scope, semua tombol ikon ber-`aria-label` + `title`, tidak ada `data-icon-missing`.

---

### Task 7: Artefak visual Batch 3

**Files:**
- Create: `frontend/e2e/batch3-visual.spec.ts`
- Create: `frontend/e2e/fixtures/batch3.ts`
- Create: `docs/internal/ui/batch3/` (PNG)

**Interfaces:**
- Consumes: Playwright + fixture `**/api/**`; dev server setelah (5173) dan basis `c2c488e1` (5174).
- Produces: 6 halaman (`news-scraper`, `inventaris`, `inventaris-aset`, `aset-detail`, `scan`, `transcoder`) × 1440/768/390 × terang/gelap × before/after = 72 PNG.

- [x] **Step 1: Tulis fixture + spec**

Fixture mengembalikan data contoh untuk `/api/scraper/*`, `/api/it/*`, `/api/transcoder/*`, dan endpoint umum kerangka (`auth/me`, identity, branches, nav badges). Spec memeriksa heading, teks tunggu tiap halaman, tidak ada overflow horizontal, kelas `dark` pada varian gelap, tombol ikon ber-`aria-label`+`title`, dan konten tanpa emoji.

- [x] **Step 2: Ambil `before-*` dari basis**

Run: `BATCH3_SHOT_PREFIX=before E2E_BASE_URL=http://127.0.0.1:5174 E2E_CHROMIUM_PATH=<chromium> npx playwright test e2e/batch3-visual.spec.ts --grep-invert "aksi ikon"`
Expected: 12 tes screenshot PASS (tes aksesibilitas sengaja tidak dijalankan pada basis karena masih beremoji).

- [x] **Step 3: Ambil `after-*` dan jalankan**

Run: `BATCH3_SHOT_PREFIX=after E2E_BASE_URL=http://127.0.0.1:5173 E2E_CHROMIUM_PATH=<chromium> npx playwright test e2e/batch3-visual.spec.ts`
Expected: 13 tes PASS; 36 PNG per prefix, total 72.

---

### Task 8: Rilis v2.152.0

**Files:**
- Modify: `CHANGELOG.md`, enam titik stamp (via `scripts/bump_version.py`), `docs/internal/UI_REDESIGN.md`, `docs/internal/STAGING.md`.

**Interfaces:**
- Consumes: `scripts/bump_version.py`, `scripts/check_version_stamps.py`, staging stack, `scripts/staging_smoke.sh`.
- Produces: commit rilis, image `bpf-workhub-web:v2.152.0`, tag rollback `pre-v2.152.0`.

- [x] **Step 1: Tambah heading CHANGELOG**

`## v2.152.0 — 18 Desember 2026 (Batch 3 UI: inventaris IT & utilitas)` berisi ringkasan lima view, komponen/aksesibilitas, dan gerbang tes.

- [x] **Step 2: Bump versi**

Run: `python3 scripts/bump_version.py v2.152.0 --date 20261218`
Expected: enam berkas stamp berubah, termasuk `frontend/public/sw.js` (`bpf-spa-20261218-v2.152.0`).

- [x] **Step 3: Verifikasi stamp**

Run: `python3 scripts/check_version_stamps.py`
Expected: `✅ Semua titik stamp konsisten.`

- [x] **Step 4: Perbarui dokumen**

`docs/internal/UI_REDESIGN.md`: tandai Batch 3 selesai, tambah §13 hasil Batch 3 (cakupan, komponen, artefak, verifikasi, sisa). `docs/internal/STAGING.md`: contoh versi kandidat menjadi v2.152.0.

- [x] **Step 5: Build kandidat + staging smoke**

Build `bpf-workhub-web:v2.152.0` di NAS, nyalakan staging dengan kandidat, jalankan `EXPECTED_VERSION=v2.152.0 bash scripts/staging_smoke.sh`.
Expected: `SMOKE OK — running_version v2.152.0`.

- [x] **Step 6: Promosikan ke produksi + verifikasi**

Tag `pre-v2.152.0` → `v2.152.0` sebagai `latest`; `docker compose up -d web`; verifikasi `/api/health`, `/api/system-config/identity`, `check_version_stamps.py --with-db` (9/9), cache SW, log tanpa error. Push `main` + tag + bundle memakai akun GitHub `bilidarnanto`, lalu kembalikan `bestprofitsurabaya`.
