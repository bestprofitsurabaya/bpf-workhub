# Admin UX Fase 0–1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin Pusat dan admin cabang dapat mengenali lingkup kewenangannya dan menemukan tugas administrasi tanpa salah menu.

**Architecture:** Perubahan frontend-only pada shell (`AppLayout.vue`) dan dashboard admin, ditambah tes visibilitas per peran. Tidak ada perubahan rute, API, atau data. Satu banner tiga keadaan menggantikan banner terpisah agar tidak saling bertentangan.

**Tech Stack:** Vue 3 + Pinia + Vue Router + Vitest (@vue/test-utils)

**Spec:** `docs/superpowers/specs/2026-12-07-admin-ux-enterprise-design.md`

## Global Constraints

- Tidak ada deploy pada fase ini; berhenti setelah tes + build lulus.
- Tidak ada perubahan backend, rute, atau data produksi.
- Isolasi cabang tidak boleh melemah: menu lintas cabang tetap HO-only.
- Hanya satu banner konteks peran yang tampil pada satu waktu.
- Versi rilis fase ini: `v2.137.0` (7 titik stamp + CHANGELOG).

## Review Focus

- Admin cabang membuka langsung URL HO: menu tetap tersembunyi; banner menyatakan lingkup cabang.
- HO yang sedang membuka cabang tertentu: banner peringatan lama tetap menang, bukan banner “akses semua cabang”.
- Label menu berubah tetapi rute lama tetap sama (bookmark tidak rusak).
- Dashboard admin tanpa antrean: kartu tugas administrasi tetap tampil.
- Role non-admin tidak melihat banner lingkup maupun kartu tugas administrasi.

---

### Task 1: Banner lingkup peran tiga keadaan

**Files:**
- Modify: `frontend/src/layouts/AppLayout.vue`
- Test: `frontend/src/layouts/AppLayout.test.js`

**Interfaces:**
- Produces: computed `scopeBanner` → `{ kind: 'ho'|'ho-branch'|'branch', text: string } | null`
- Consumes: `auth.isHoAdmin`, `auth.role`, `auth.user.branch_name`, `branchActive`, `showBranchSwitcher`, `openHelp()`

- [ ] **Step 1: Write failing tests** — HO tanpa konteks cabang menampilkan “akses semua cabang”; HO di cabang menampilkan peringatan “sedang melihat”; admin cabang menampilkan “hanya data cabang ini”; role GA tidak menampilkan banner; hanya satu `.scope-banner`/`.ho-ctx`.
- [ ] **Step 2: Run tests** — `npx vitest run src/layouts/AppLayout.test.js` → FAIL.
- [ ] **Step 3: Implement** — ganti blok banner HO tunggal dengan satu `v-if` berprioritas: konteks cabang aktif → peringatan lama `.ho-ctx`; HO → `.scope-banner` info; admin cabang → `.scope-banner` terkunci; lainnya `null`. Sertakan tombol teks “Apa bedanya?” yang memanggil `openHelp()`.
- [ ] **Step 4: Run tests** → PASS.
- [ ] **Step 5: Commit** — `feat(ux): banner lingkup peran admin`.

---

### Task 2: Penamaan menu berbasis tugas

**Files:**
- Modify: `frontend/src/layouts/AppLayout.vue`
- Modify: `frontend/src/views/AccessReviewView.vue`
- Modify: `frontend/src/content/help.js`
- Test: `frontend/src/layouts/AppLayout.test.js`, `frontend/src/views/AccessReviewView.test.js`

**Interfaces:**
- Produces: label menu `Data Master & Kendaraan` (path `/settings`), `Review Akses` (path `/access-review`), `Audit Log` (path `/logs`).
- Consumes: existing `MENU_GROUPS`.

- [ ] **Step 1: Write failing tests** — HO melihat `Data Master & Kendaraan` dan `Review Akses`; teks lama `Kendaraan & Pengaturan`/`Access Review` tidak muncul; judul halaman Review Akses = `Review Akses`.
- [ ] **Step 2: Run tests** → FAIL.
- [ ] **Step 3: Implement** — ubah label menu + judul `PageHeader`; samakan rujukan di `help.js`. Jangan ubah `path`.
- [ ] **Step 4: Run tests** → PASS.
- [ ] **Step 5: Commit** — `feat(ux): nama menu berbasis tugas`.

---

### Task 3: Kartu tugas administrasi + chip lingkup di dashboard

**Files:**
- Modify: `frontend/src/views/dashboard/AdminDashboard.vue`
- Test: `frontend/src/views/dashboard/AdminDashboard.test.js`

**Interfaces:**
- Produces: computed `adminTasks` → `[{ key, label, hint, icon, to, hoOnly }]`; section `Tugas Administrasi`; chip lingkup di slot `PageHeader`.
- Consumes: `auth.role`, `auth.isHoAdmin`, `router.push`.

- [ ] **Step 1: Write failing tests** — HO melihat kartu `Kelola User`, `Pengaturan`, `Review Akses`, `Audit Log` dan chip `Admin Pusat`; admin cabang melihat `Kelola User`/`Pengaturan` dan chip `Admin Cabang`, tanpa `Review Akses`/`Audit Log`; role GA tidak melihat seksi tersebut.
- [ ] **Step 2: Run tests** → FAIL.
- [ ] **Step 3: Implement** — daftar tugas difilter `hoOnly`; render setelah Ringkasan Angka; klik memanggil `router.push`; chip di dalam `<PageHeader>`.
- [ ] **Step 4: Run tests** → PASS.
- [ ] **Step 5: Commit** — `feat(ux): beranda tugas administrasi`.

---

### Task 4: Hapus label versi internal dari panel operasional

**Files:**
- Modify: `frontend/src/views/SettingsView.vue`
- Test: `frontend/src/views/SettingsView.test.js`

**Interfaces:**
- Produces: panel operasional tanpa badge `v2.41`, `v2.42`, `v2.112.0`.

- [ ] **Step 1: Write failing test** — render HO; teks tidak memuat badge versi internal tersebut.
- [ ] **Step 2: Run test** → FAIL.
- [ ] **Step 3: Implement** — hapus hanya `<span class="badge …">v2.xx</span>` pada judul panel; pertahankan input Versi di Identitas (dipindah ke `/system` pada Fase 2).
- [ ] **Step 4: Run test** → PASS.
- [ ] **Step 5: Commit** — `refactor(ux): sembunyikan label versi internal`.

---

### Task 5: Baseline Fase 0 — matriks visibilitas + skrip uji kegunaan

**Files:**
- Test: `frontend/src/layouts/AppLayout.test.js`
- Create: `docs/internal/admin-usability-baseline.md`

**Interfaces:**
- Produces: tes matriks tiga peran (HO, admin cabang, IT) dan dokumen 5 tugas uji.

- [ ] **Step 1: Write failing matrix test** — HO: `Review Akses`+`Audit Log`+`Data Master & Kendaraan`; cabang: tanpa dua menu HO; `it_sby`: `CCTV Surabaya` tetapi tanpa `User & Driver`.
- [ ] **Step 2: Run test** → PASS setelah Task 1–2 (bila belum, FAIL).
- [ ] **Step 3: Tulis dokumen** — 5 tugas, langkah, kriteria ≥90% tanpa bantuan, waktu baseline.
- [ ] **Step 4: Commit** — `test(ux): baseline visibilitas menu & skrip uji`.

---

### Task 6: Versi v2.137.0 + verifikasi

**Files:**
- Modify: `modules/company_identity.py`, `modules/pdf_generator.py`, `frontend/src/stores/identity.js`, `frontend/public/sw.js`, `CHANGELOG.md`, `docs/internal/USER_LIST.md`, `guides/USER_GUIDE.md`

- [ ] **Step 1: Bump 7 stamp + entri CHANGELOG.**
- [ ] **Step 2: Run** `python3 scripts/check_version_stamps.py` → 7/7 OK.
- [ ] **Step 3: Run** `cd frontend && npx vitest run` → semua lulus; `npm run build` → sukses.
- [ ] **Step 4: Commit** — `chore(release): v2.137.0`.
- [ ] **Step 5: STOP** — jangan deploy; laporkan siap deploy.
