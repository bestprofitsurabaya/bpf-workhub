# Admin UX Fase 3A Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyediakan fondasi design system (token, badge, kartu, filter, tabel) dan memigrasikan Manajemen User + Review Akses agar konsisten, aksesibel, dan tidak mengubah perilaku.

**Architecture:** Komponen presentasional baru di `frontend/src/components/` menerima data lewat props dan slot; tidak ada logika otorisasi atau API di dalamnya. Layar lama memakai komponen baru tanpa mengubah state, filter, paginasi, atau endpoint.

**Tech Stack:** Vue 3 `<script setup>`, Vitest + @vue/test-utils, CSS variable yang sudah ada di `src/styles/main.css`.

**Spec:** `docs/superpowers/specs/2026-12-07-admin-ux-enterprise-design.md` (Fase 3)

## Global Constraints

- Tidak deploy pada fase ini.
- Tidak mengubah rute, API, skema DB, atau definisi peran.
- Isolasi cabang & HO-only tidak boleh melemah.
- Migrasi per layar; perilaku filter/paginasi/aksi harus identik.
- Teks yang diuji tes lama (label, tombol, nama) dipertahankan.
- Versi rilis: `v2.139.0`.

## Review Focus

- Baris tanpa `id` unik: DataTable memakai fallback indeks, bukan crash.
- Dataset kosong setelah filter: tampil empty state, bukan tabel tanpa pesan.
- Error API: tetap ada tombol coba lagi.
- Status tak dikenal: StatusBadge jatuh ke netral, bukan tanpa warna.
- Keyboard/screen reader: hasil filter diumumkan (`aria-live`), label form terhubung.

---

### Task 1: Token semantik + StatusBadge + SectionCard + FormField

**Files:** `frontend/src/styles/main.css`, `frontend/src/components/StatusBadge.vue`, `SectionCard.vue`, `FormField.vue` + tests.

- [ ] Tes StatusBadge: tone→class, label, ikon; tone tak dikenal→netral.
- [ ] Tes SectionCard: judul, deskripsi, slot aksi & isi.
- [ ] Tes FormField: label `for`, required, hint, error role alert.
- [ ] Implementasi minimal; jalankan tes; commit `feat(ux): primitif design system`.

### Task 2: FilterBar + DataTable

**Files:** `frontend/src/components/FilterBar.vue`, `DataTable.vue` + tests.

- [ ] Tes FilterBar: jumlah hasil `aria-live`, reset emit.
- [ ] Tes DataTable: render kolom/baris, slot sel, empty, loading, error+retry, paginasi.
- [ ] Implementasi; tes; commit `feat(ux): tabel & filter standar`.

### Task 3: Migrasi Review Akses

**Files:** `frontend/src/views/AccessReviewView.vue`, test.

- [ ] Tes tetap hijau + tes baru: FilterBar jumlah hasil, StatusBadge status akun.
- [ ] Ganti filter card, loading/error/table, pager dengan komponen; StatusBadge untuk status akun.
- [ ] Tes; commit `refactor(ux): Review Akses memakai komponen standar`.

### Task 4: Migrasi Manajemen User

**Files:** `frontend/src/views/UsersView.vue`, test.

- [ ] Tes tetap hijau + tes baru: StatusBadge aktif/nonaktif & filter reset.
- [ ] Ganti filter card & tabel/Pager dengan FilterBar/DataTable/StatusBadge; pertahankan checkbox bulk & aksi baris.
- [ ] Tes; commit `refactor(ux): Manajemen User memakai komponen standar`.

### Task 5: Aksesibilitas & verifikasi rilis

**Files:** `AccessReviewView.vue`, `UsersView.vue`, 7 titik versi + CHANGELOG.

- [ ] Pesan sukses/error memakai `role="status"`/`aria-live`; form field baru memakai FormField bila disentuh.
- [ ] Naikkan versi ke `v2.139.0`; `check_version_stamps.py`.
- [ ] Full vitest, focused pytest guard, build; commit `chore(release): v2.139.0`; STOP tanpa deploy.
