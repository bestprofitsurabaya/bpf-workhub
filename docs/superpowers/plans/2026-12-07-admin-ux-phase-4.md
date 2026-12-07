# Fase 4 — Bukti Enterprise Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan bukti tata kelola akses (matriks akses, pusat audit dengan filter/tanggal/ekspor, panel MFA dengan perubahan terakhir, dan paket bukti review akses) tanpa menduplikasi logika otorisasi.

**Architecture:** Matriks akses adalah halaman dokumentasi read-only yang dibangun dari konfigurasi eksplisit dan diuji terhadap meta rute frontend; backend tetap sumber kebenaran izin. Audit Log diperluas di sisi tampilan (aktor/tanggal + ekspor CSV dari hasil terfilter) dengan catatan retensi. Panel MFA menampilkan perubahan kebijakan terakhir dari `activity_logs`. Export review akses menambahkan metadata tanggal, reviewer, dan ringkasan.

**Tech Stack:** Vue 3 + Pinia + Vitest (frontend), Flask + pytest (backend), `utils/csv.js` untuk ekspor.

**Spec:** `docs/superpowers/specs/2026-12-07-admin-ux-enterprise-design.md` (Fase 4, baris 229–256).

## Global Constraints

- Tidak ada migrasi DB, skema baru, atau perubahan model peran.
- Backend hanya penambahan read-only; tidak ada endpoint yang mengubah otorisasi.
- Isolasi cabang tidak boleh melemah: menu/halaman HO tetap tersembunyi dari admin cabang, dan endpoint HO menolak admin cabang 403.
- Label matriks akses harus menyatakan “bukti/dokumentasi, bukan mesin otorisasi kedua”.
- Ekspor tidak boleh memuat snapshot sensitif (`old_data`/`new_data`), rahasia MFA, atau data pribadi di luar kolom yang sudah ada.
- Setiap fase dirilis dengan bump versi + 7 titik stamp + DB; jangan deploy tanpa persetujuan eksplisit.
- TDD wajib: tes ditulis dan dilihat gagal sebelum implementasi.

## Review Focus

- Pengguna memfilter audit berdasarkan aktor/tanggal yang tidak mengembalikan baris: UI harus menampilkan empty state yang jelas, bukan tabel kosong tanpa konteks.
- Ekspor CSV saat filter aktif: file harus berisi baris yang terlihat, bukan seluruh data tanpa filter.
- Nama aktor berisi koma/kutip: CSV harus tetap valid (pakai `csvLine`/`csvCell`).
- Admin cabang membuka URL HO langsung (`/access-matrix`, `/system`, `/logs`): harus ditolak, bukan menampilkan data kosong yang membingungkan.
- Review akses belum pernah selesai: export tetap harus valid dan menyatakan “Belum pernah review”, bukan tanggal kosong/error.

---

### Task 1: Konfigurasi peran bersama + matriks akses eksplisit

**Files:**
- Create: `frontend/src/config/roles.js`
- Create: `frontend/src/config/accessMatrix.js`
- Create: `frontend/src/config/accessMatrix.test.js`
- Modify: `frontend/src/router/index.js:6`
- Modify: `frontend/src/layouts/AppLayout.vue:95-101`

**Interfaces:**
- Consumes: `ROLE_META` dari `stores/auth.js` (hanya untuk label di tes/view, bukan sumber izin).
- Produces:
  - `IT_ROLES: string[]` (10 role IT tanpa `admin`)
  - `IT_ROLES_WITH_ADMIN: string[]`
  - `AGENDA_ROLES: string[]`
  - `ACCESS_MATRIX: Array<{group,label,path,icon,roles:string[],scope:'HO'|'Cabang',actions:string[]}>`
  - `MATRIX_ROLE_ORDER: string[]`

- [ ] **Step 1: Tulis tes konsistensi matriks**

Buat `frontend/src/config/accessMatrix.test.js` yang mengimpor `router`, `ACCESS_MATRIX`, `MATRIX_ROLE_ORDER`, dan `ROLE_META`. Tes:
  1. setiap `path` unik;
  2. setiap role di setiap baris ada di `ROLE_META`;
  3. untuk setiap baris, rute terdaftar (`router.resolve(path).matched.length > 0`) dan `new Set(route.meta.roles)` sama dengan `new Set(row.roles)`;
  4. baris `scope === 'HO'` memiliki `route.meta.hoAdminOnly === true`;
  5. `MATRIX_ROLE_ORDER` memuat seluruh key `ROLE_META`;
  6. matriks memuat minimal 25 menu dan memuat path `/access-matrix`, `/logs`, `/system`, `/users`, `/settings`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/config/accessMatrix.test.js`
Expected: FAIL karena modul belum ada.

- [ ] **Step 3: Buat `roles.js` dan `accessMatrix.js`**

`roles.js` memuat daftar role IT yang sama dengan router dan AppLayout. `accessMatrix.js` memuat seluruh menu sidebar (Ringkasan, SDM & Armada, Operasional, Persetujuan, Rekrutmen, Administrasi, Perkakas IT) dengan `roles`, `scope`, dan ringkasan `actions`. Baris Administrasi: Review Akses, Audit Log, Matriks Akses, Sistem & Tata Kelola semuanya `scope: 'HO'`. CCTV juga `scope: 'HO'`; menu internal lain `scope: 'Cabang'`.

- [ ] **Step 4: Ubah router & AppLayout memakai konstanta bersama**

Router mengimpor `IT_ROLES` dari `config/roles.js`. AppLayout mengimpor `IT_ROLES_WITH_ADMIN` dan `AGENDA_ROLES`. Hapus definisi lokal. Perilaku menu tidak berubah.

- [ ] **Step 5: Jalankan tes**

Run: `cd frontend && npx vitest run src/config/accessMatrix.test.js src/router/routes.test.js src/layouts/AppLayout.test.js`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/config/roles.js frontend/src/config/accessMatrix.js frontend/src/config/accessMatrix.test.js frontend/src/router/index.js frontend/src/layouts/AppLayout.vue
git commit -m "feat(governance): konfigurasi matriks akses eksplisit"
```

---

### Task 2: Halaman Matriks Akses + menu + rute

**Files:**
- Create: `frontend/src/views/AccessMatrixView.vue`
- Create: `frontend/src/views/AccessMatrixView.test.js`
- Modify: `frontend/src/router/index.js` (route `/access-matrix`)
- Modify: `frontend/src/layouts/AppLayout.vue` (menu Administrasi)
- Modify: `frontend/src/router/routes.test.js`
- Modify: `frontend/src/layouts/AppLayout.test.js`

**Interfaces:**
- Consumes: `ACCESS_MATRIX`, `MATRIX_ROLE_ORDER`, `ROLE_META`, `downloadCsv`, `csvLine`, `csvMeta`, `canAccessMeta`.
- Produces: route name `access-matrix`, path `/access-matrix`, meta `{ roles: ['admin'], hoAdminOnly: true, title: 'Matriks Akses' }`.

- [ ] **Step 1: Tulis tes halaman**

`AccessMatrixView.test.js` (mount dengan Pinia/auth admin HO):
  1. menampilkan `.section-card`, `.data-table`, `.filter-bar`, dan badge “Bukti dokumentasi”;
  2. memuat minimal 25 baris dan menampilkan “Matriks Akses”;
  3. filter role `ga` mengurangi baris dan hanya menampilkan baris yang mengizinkan `ga`;
  4. filter scope `HO` hanya menampilkan baris HO;
  5. tombol “Export CSV” memanggil `downloadCsv` (mock `../utils/csv.js`) dengan nama file berawalan `matriks_akses_`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/AccessMatrixView.test.js`
Expected: FAIL modul tidak ditemukan.

- [ ] **Step 3: Implementasikan halaman**

Gunakan `PageHeader`, `SectionCard` (deskripsi tegas “bukti/dokumentasi, bukan mesin otorisasi kedua”), `FilterBar` (cari menu, filter role, filter scope, reset), `DataTable` dengan kolom Menu/Grup/Lingkup/Peran/Tindakan, dan `StatusBadge` untuk lingkup (`HO` danger/info, `Cabang` neutral). Export CSV memakai `csvMeta` untuk judul + tanggal + catatan, lalu `csvLine` per baris.

- [ ] **Step 4: Daftarkan rute dan menu**

Rute baru di `router/index.js` dengan meta di atas. Menu “🔐 Matriks Akses” di grup Administrasi dengan `roles: ['admin']`, `hoAdminOnly: true`.

- [ ] **Step 5: Perbarui tes rute & menu**

`routes.test.js`: `/access-matrix` name/meta/hoAdminOnly. `AppLayout.test.js`: Admin Pusat melihat “Matriks Akses”; admin cabang dan IT tidak melihatnya.

- [ ] **Step 6: Jalankan tes**

Run: `cd frontend && npx vitest run src/views/AccessMatrixView.test.js src/router/routes.test.js src/layouts/AppLayout.test.js src/router/guard.test.js`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/views/AccessMatrixView.vue frontend/src/views/AccessMatrixView.test.js frontend/src/router/index.js frontend/src/layouts/AppLayout.vue frontend/src/router/routes.test.js frontend/src/layouts/AppLayout.test.js
git commit -m "feat(governance): halaman matriks akses HO"
```

---

### Task 3: Audit Log — filter aktor/tanggal, ekspor CSV, catatan retensi

**Files:**
- Modify: `frontend/src/views/LogsView.vue`
- Modify: `frontend/src/views/LogsView.test.js`

**Interfaces:**
- Consumes: `downloadCsv`, `csvLine`, `csvMeta` dari `utils/csv.js`; `filtered` computed; `fBranch`, `fAction`, `fRole`.
- Produces: filter baru `fActor` (string), `fFrom` (YYYY-MM-DD), `fTo` (YYYY-MM-DD); tombol `📥 Export CSV`; catatan cakupan.

- [ ] **Step 1: Tulis tes baru**

`LogsView.test.js`:
  1. `filters aktor dan tanggal mempersempit log`: isi input aktor dengan `admin`, set tanggal dari `2026-08-11` sampai `2026-08-11`, hasil hanya baris yang cocok; reset mengembalikan semua.
  2. `export CSV mengunduh hasil terfilter`: mock `downloadCsv`, pilih aksi, klik “Export CSV”, assert `downloadCsv` dipanggil dengan nama `audit_log_*.csv` dan isi hanya baris terfilter.
  3. `menampilkan catatan cakupan dan retensi`: teks memuat “7 hari terakhir”, “maks.”, dan “retensi”.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/views/LogsView.test.js`
Expected: FAIL (filter/tombol belum ada).

- [ ] **Step 3: Implementasikan filter & ekspor**

Tambahkan `fActor`, `fFrom`, `fTo` ke filter (client-side, aman untuk data yang sudah dimuat). `filtered` mencocokkan `user_name` (case-insensitive), `action`, `user_type`, dan rentang tanggal (`created_at`). `hasActiveFilter` mencakup field baru. Tambah input pencarian aktor dan dua `FormField` tanggal di `FilterBar`. Tombol Export CSV membuat baris meta (judul, dibuat, mode cabang, filter aktif, jumlah) + header + baris `filtered` memakai `csvLine`. Tambah catatan di bawah tabel: fan-out 7 hari/maks 50 per cabang (mode semua cabang) dan retensi audit 5 tahun/arsip.

- [ ] **Step 4: Jalankan tes LogsView**

Run: `cd frontend && npx vitest run src/views/LogsView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/LogsView.vue frontend/src/views/LogsView.test.js
git commit -m "feat(audit): filter aktor tanggal dan ekspor CSV"
```

---

### Task 4: Paket bukti review akses (metadata CSV)

**Files:**
- Modify: `modules/routes_accessreview.py`
- Modify: `tests/test_access_review.py`

**Interfaces:**
- Consumes: `_build_report(rows)`, `_fetch_review_info(conn)`.
- Produces: `_build_csv(report, review=None)` — CSV dengan baris meta:
  1. `Laporan Review Akses (ISO/IEC 27001 A.5.15)`
  2. `Dibuat,<YYYY-MM-DD HH:MM:SS>`
  3. `Review terakhir,<last_at atau "Belum pernah">,Oleh,<last_by atau "—">`
  4. `Ringkasan,Total <n>; Aktif <n>; Nonaktif <n>; OK <n>; Basi <n>; Belum Pernah Login <n>`
  5. baris kosong
  6. header kolom user
  lalu baris user.

- [ ] **Step 1: Tulis tes yang gagal**

Ubah `tests/test_access_review.py::TestBuildReport::test_csv_lengkap` agar mencari header user setelah baris meta, dan menambahkan asersi `Laporan Review Akses`, `Dibuat`, `Review terakhir`, `Ringkasan`. Tambah tes route `test_export_csv` agar memuat `review.last_by` (mis. “Administrator”) dan `Ringkasan`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd /root/w7/repo && python3 -m pytest tests/test_access_review.py -q`
Expected: FAIL karena format CSV lama.

- [ ] **Step 3: Implementasikan `_build_csv(report, review=None)`**

Tambahkan parameter opsional (default `None` agar pemanggil lama tetap aman), tulis baris meta dengan `csv.writer` yang sudah ada, lalu header + data. Route export mengambil `review = _fetch_review_info(conn)` sebelum membangun CSV.

- [ ] **Step 4: Jalankan tes**

Run: `cd /root/w7/repo && python3 -m pytest tests/test_access_review.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_accessreview.py tests/test_access_review.py
git commit -m "feat(governance): paket bukti review akses"
```

---

### Task 5: Panel MFA — perubahan kebijakan terakhir

**Files:**
- Modify: `modules/routes_mfa.py`
- Modify: `tests/test_mfa.py`
- Modify: `frontend/src/views/SettingsView.vue`
- Modify: `frontend/src/views/SettingsView.test.js`

**Interfaces:**
- Consumes: tabel `activity_logs` (read-only).
- Produces: helper `_last_policy_change(conn) -> {at, by} | None`; field respons GET `last_change`.

- [ ] **Step 1: Tulis tes backend yang gagal**

Di `tests/test_mfa.py`, perluas `FakeConn`/`FakeCursor` agar query `FROM activity_logs` mengembalikan `last_change`, lalu tambah tes `test_admin_settings_menampilkan_perubahan_terakhir`:
- sesi admin HO, `get_master_connection` menghasilkan `FakeConn(last_change={'created_at': '2026-12-01 10:00:00', 'user_name': 'admin'})`;
- `GET /api/security/mfa/settings` → 200 dan `last_change == {'at': '2026-12-01 10:00:00', 'by': 'admin'}`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd /root/w7/repo && python3 -m pytest tests/test_mfa.py -q`
Expected: FAIL (`last_change` tidak ada).

- [ ] **Step 3: Implementasikan helper & respons**

`_last_policy_change(conn)` menjalankan `SELECT created_at, user_name FROM activity_logs WHERE action='mfa_policy_change' ORDER BY created_at DESC, id DESC LIMIT 1`, mengembalikan dict atau `None`. GET settings menambahkan `last_change` (query aman: kegagalan tidak menggagalkan respons).

- [ ] **Step 4: Tulis tes frontend yang gagal**

`SettingsView.test.js`: mock `/api/security/mfa/settings` menyertakan `last_change: { at: '2026-12-01 10:00:00', by: 'admin' }`; tes memastikan panel MFA menampilkan “Perubahan terakhir” dan “admin”, serta badge “HO-only”.

- [ ] **Step 5: Implementasikan tampilan**

Di `SectionCard` MFA, tambah baris metadata `Perubahan terakhir: <by> · <at>` (atau “Belum ada perubahan tercatat”) dan `StatusBadge` “HO-only”. Tidak mengubah form.

- [ ] **Step 6: Jalankan tes**

Run: `cd /root/w7/repo && python3 -m pytest tests/test_mfa.py -q`
Run: `cd frontend && npx vitest run src/views/SettingsView.test.js`
Expected: PASS keduanya.

- [ ] **Step 7: Commit**

```bash
git add modules/routes_mfa.py tests/test_mfa.py frontend/src/views/SettingsView.vue frontend/src/views/SettingsView.test.js
git commit -m "feat(security): tampilkan perubahan kebijakan MFA terakhir"
```

---

### Task 6: Rilis v2.141.0 & verifikasi penuh

**Files:**
- Modify: `CHANGELOG.md`
- Modify: 7 titik stamp (lihat `modules/version_stamp.py`)
- Modify: DB stamps via `scripts/sync_version_stamp.py` (saat deploy, bukan sekarang)

- [ ] **Step 1: Bump versi ke v2.141.0**

Perbarui `modules/company_identity.py`, `modules/pdf_generator.py`, `frontend/src/stores/identity.js`, `frontend/public/sw.js` (`bpf-spa-20261207-v2.141.0`), `CHANGELOG.md`, `docs/internal/USER_LIST.md`, `guides/USER_GUIDE.md`. Tambah entri CHANGELOG Fase 4.

- [ ] **Step 2: Verifikasi stamp**

Run: `cd /root/w7/repo && python3 scripts/check_version_stamps.py`
Expected: 7/7 OK.

- [ ] **Step 3: Jalankan seluruh tes & build**

Run: `cd frontend && npx vitest run`
Run: `cd /root/w7/repo && python3 -m pytest tests/test_access_review.py tests/test_mfa.py tests/test_admin_system_guards.py tests/test_version_stamp_guard.py -q`
Run: `cd frontend && npm run build`
Expected: semua lulus, build sukses.

- [ ] **Step 4: Commit rilis**

```bash
git add -A
git commit -m "chore(release): v2.141.0"
```

- [ ] **Step 5: Laporan**

Laporkan “selesai dan siap deploy”, sebutkan NAS masih v2.140.0, dan tunggu persetujuan sebelum deploy.
