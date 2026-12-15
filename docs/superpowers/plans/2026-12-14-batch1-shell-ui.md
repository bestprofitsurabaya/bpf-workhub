# WorkHub UI Redesign — Batch 1 (Shell + Halaman Inti)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Merapikan kerangka aplikasi dan tujuh halaman inti (shell, login, profil, pengaturan, user, matriks akses, audit log) memakai sistem desain yang sudah disetujui — tanpa mengubah API, izin, atau logika bisnis.

**Architecture:** Tiga lapis. (1) Primitif: token `main.css`, `Icon.vue` (SVG 1.5 px menggantikan emoji), `RowMenu.vue` (aksi sekunder tabel), `EmptyState`/`Modal` memakai `Icon`. (2) Kerangka: `AppLayout.vue` dengan drawer ponsel yang benar secara keyboard dan pencarian menu berbasis `Modal`. (3) Halaman: setiap view mengganti emoji, deklarasi gaya lokal, dan label tak terlihat; semua keadaan memuat/gagal/kosong eksplisit.

**Tech Stack:** Vue 3 `<script setup>`, Vite 8, Vitest + happy-dom, Playwright (screenshot), Flask (backend, tidak diubah).

**Spec:** `docs/internal/UI_REDESIGN.md` §2–§8 · Pilot: `docs/internal/ui/DECISION.md`

## Global Constraints

- Hanya `frontend/src/` yang diubah untuk tampilan. Backend, rute API, bentuk respons, izin, dan data **tidak berubah**. Pengecualian yang disengaja: `CHANGELOG.md`, dokumen versi, `docs/internal/UI_REDESIGN.md` (Task 12).
- Tidak menambah dependensi npm, tidak menambah font, tidak memakai gradient dekoratif.
- Emoji tidak dipakai sebagai ikon. Semua ikon adalah SVG garis 1,5 px, `aria-hidden="true"`; tombol ikon tetap punya `aria-label` + `title`.
- Satu aksi primer per layar. Pada layar yang terdiri dari beberapa kartu mandiri (Profil, Pengaturan), satu aksi primer **per kartu**.
- Aksi destruktif selalu berlabel teks dan memakai `ConfirmDialog`.
- Setiap kontrol punya label terlihat (`<label for>` / `FormField`). Tidak ada ALL-CAPS sebagai label.
- Angka, jam, dan nominal memakai `font-variant-numeric: tabular-nums` (kelas `.tnum`).
- Fokus keyboard selalu terlihat; ring memakai `--focus-ring`.
- Mode gelap utuh: tidak ada warna hex latar terang yang ditulis langsung di komponen.
- Layout wajib utuh pada 1440 / 768 / 390 px, tanpa gulir horizontal halaman.
- Versi rilis: **v2.147.0**. Rilis harus lolos `python3 scripts/check_version_stamps.py`.
- Deploy: bundle → NAS → `git merge --ff-only` → tag image rollback → `docker compose build web && up -d web` → health check → push GitHub.

## Review Focus

- **Drawer ponsel tertutup** tidak boleh bisa difokus dengan Tab; Escape menutup dan fokus kembali ke tombol menu.
- **Pencarian menu** memakai `Modal` (focus trap) dan hasil kosong memakai `EmptyState`, bukan `div.empty` mentah.
- **Login gagal** diumumkan (`role="alert"`), caps-lock diumumkan (`aria-live`), tombol `aria-busy` saat mengirim.
- **`/` (home)** tidak pernah merender kerangka kosong: peran dipetakan ke beranda di guard.
- **Tabel di 390 px** menggulir di dalam `.table-wrap`, bukan halaman; aksi baris tetap terlihat.
- **Pengaturan**: tab tidak lagi menutupi konten saat lengket; tidak ada emoji di tab/tombol/status.
- **Audit log**: tabel snapshot di dalam modal dibungkus `.table-wrap` + caption.
- **Tidak ada regresi tes**: `vitest` 680+ tes tetap lulus; tes baru menambah, bukan mengganti selektor yang masih bermakna.

---

### Task 1: Harness screenshot Batch 1 + baseline "sebelum"

**Files:**
- Create: `frontend/e2e/fixtures/admin.ts`
- Create: `frontend/e2e/batch1-visual.spec.ts`
- Create: `docs/internal/ui/batch1/` (hasil PNG)

**Interfaces:**
- Consumes: `api()` di `frontend/src/api.js`; bentuk respons nyata dari tiap view.
- Produces: `installAdminStubs(page, opts)` dengan `opts = { role?: 'admin' | 'it_sby', empty?: boolean, fail?: 'users' | 'logs' | null }`; `BATCH1_SHOT_PREFIX` (default `before`), dipakai ulang Task 4–11.

- [ ] **Step 1: Tulis fixture.** Ikuti pola `frontend/e2e/fixtures/cctv.ts`. Rute yang wajib dilayani (bentuk mengikuti view):
  - `/api/auth/me` → `{ authenticated: true, user: { user_name: 'admin_ho', role: opts.role ?? 'admin', is_ho_admin: true }, csrf_token: 'e2e' }`
  - `/api/system-config/identity` → `{ system_name: 'BPF WorkHub', company_name: 'PT BESTPROFIT FUTURES', company_motto: 'Satu Platform, Semua Operasional', system_version: 'v2.147.0' }`
  - `/api/nav/badges` → `{ ga_pending: 2, approvals_pending: 1, cash_pending: 3, water_pending: 1, assignments_pending: 2 }`
  - `/api/branches/current` → `{ code: 'SBY', name: 'Surabaya', is_ho: true }`; `/api/branches` → tiga cabang (SBY/JKT/SMG), satu nonaktif.
  - `/api/users` → 8 user: role `admin`, `ga`, `finance`, `marketing`, `driver`, `ob`, `security`, `it_sby`; dua nonaktif; `last_login` bervariasi.
  - `/api/audit-logs` → 6 baris; `/api/admin/audit-logs/all` → 5 baris dengan `branch` berbeda; `/api/audit-logs/:id` → `{ before: {...}, after: {...} }` dua kolom.
  - `/api/profile` → `{ user_name: 'admin_ho', full_name: 'Admin HO', role: 'admin', branch: 'Surabaya', mfa_enabled: false, recovery_left: 8, last_login: '2026-12-14 08:10:00' }`; `/api/auth/mfa/status` → `{ enabled: false, remaining: 8 }`.
  - `/api/admin/deploy-status` → `{ running_version: 'v2.147.0', repo_version: 'v2.147.0', stale: false, state: 'ok' }`.
  - `/api/admin/retention/overview` → `{ branches: [{ code: 'SBY', audit_rows: 12, oldest: '2026-08-01' }] }`; `/api/admin/doc-sequences` → 2 baris; `/api/admin/documents` → 2 baris.
  - `/api/security/mfa/settings` → `{ policy: 'optional', users: [{ user_name: 'admin_ho', enabled: false }, { user_name: 'ga_sby', enabled: true }] }`.
  - `/api/drivers` → 2 driver; `/api/vehicles` → 2 kendaraan; `/api/demo/status` → `{ seeded: false }`; `/api/pdfkit/report` → `{ total: 0, rows: [] }`.
  - Tangkap `**/api/**` sebagai catch-all: `[]` untuk path yang berakhiran `s`/`-logs`, `{}` untuk sisanya, `200`.
- [ ] **Step 2: Tulis spec.** Tes: `login` (1440/768/390), `shell-users` (1440/768/390 + gelap 1440), `profile` (1440/390), `settings` (1440/390), `users` (1440/390), `access-matrix` (1440/390), `logs` (1440/390). Nama file `${PREFIX}-batch1-<tes>-<lebar>.png`. `shot(page, name)` menyalin helper CCTV: `scrollTo(0,0)`, `blur()`, jeda 250 ms, `fullPage`.
- [ ] **Step 3: Tambah pemeriksaan luapan.** Untuk tiap tes 390 px:
  ```js
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
  ```
- [ ] **Step 4: Jalankan baseline.**
  `cd /tmp/opencode/workhub-ui && BATCH1_SHOT_PREFIX=before E2E_BASE_URL=http://127.0.0.1:5173 E2E_CHROMIUM_PATH=/usr/bin/chromium npx --prefix frontend playwright test --config frontend/playwright.config.ts e2e/batch1-visual.spec.ts`
  → semua tes lulus; PNG `before-batch1-*` ada.
- [ ] **Step 5: Commit** `test(ui): harness screenshot Batch 1 dengan fixture admin`.

---

### Task 2: Alternatif desain Stitch (shell + login)

**Files:**
- Create: `docs/internal/ui/batch1/stitch-brief.md`
- Create: `docs/internal/ui/batch1/stitch-A.png`, `stitch-A-view.png`, `stitch-B.png`, `stitch-B-view.png`
- Create: `docs/internal/ui/batch1/DECISION-batch1.md`

- [ ] **Step 1:** Pakai project Stitch `projects/15257528390691883594` dan design system `assets/8241255816511172669` (Inter, primary `#2563eb`, radius 12). Jika design system tidak memuat mode gelap, minta dua varian: terang dan gelap.
- [ ] **Step 2:** Tulis brief: pengguna staf internal; tugas shell = berpindah modul cepat; tugas login = masuk dengan username + PIN 6 digit. Data anonim: `admin_ho`, role Admin Pusat, cabang Surabaya, 5 grup menu (Ringkasan, SDM & Armada, Operasional, Administrasi, Perkakas IT), 27 item. Wajib: sidebar 244 px yang bisa menyempit ke rail 64 px, topbar 60 px, pencarian menu, status realtime, avatar + peran. Larangan: emoji, gradient, ALL-CAPS, dekorasi orbit/blob, font monospace.
- [ ] **Step 3:** Dua alternatif: **A — "Rak modul"** (sidebar bergrup dengan label kecil, rail 64 px saat sempit, pencarian sebagai tombol Command-K); **B — "Meja kerja"** (sidebar tunggal tanpa grup, item favorit di atas, pencarian selalu terlihat di topbar). Login: A memakai panel merek kiri + form kanan; B memakai kartu tunggal di tengah dengan garis aksen.
- [ ] **Step 4:** Unduh tangkapan 1440 untuk tiap alternatif ke `docs/internal/ui/batch1/`.
- [ ] **Step 5:** Tulis `DECISION-batch1.md` berisi pilihan, alasan, dan revisi wajib (mis. tanpa ikon dekoratif di dalam input, label tab terlihat). **Berhenti dan minta pengguna memilih A atau B sebelum Task 3.**

---

### Task 3: Primitif — token, ikon, menu baris, state

**Files:**
- Modify: `frontend/src/styles/main.css`
- Create: `frontend/src/components/Icon.vue`, `frontend/src/components/Icon.test.js`
- Create: `frontend/src/components/RowMenu.vue`, `frontend/src/components/RowMenu.test.js`
- Modify: `frontend/src/components/EmptyState.vue`, `frontend/src/components/Modal.vue`, `frontend/src/components/LoadingState.vue`
- Create: `frontend/src/components/Modal.test.js`, `frontend/src/components/EmptyState.test.js`

**Interfaces:**
- `Icon.vue`: props `{ name: String, size: Number=18, strokeWidth: Number=1.5 }`; render `<svg class="icon" :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" :stroke-width="strokeWidth" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" :data-icon="name">`; nama tak dikenal → tanpa isi + `data-icon-missing="true"`. Registri diekspor sebagai `ICON_PATHS` (objek `name → array<string d>`), tanpa `v-html`.
- `RowMenu.vue`: props `{ label: String='Lainnya' }`; `<details class="row-menu">` + `<summary class="btn btn-sm">`; slot default berisi `<button class="row-menu-item">`; menutup saat klik item, klik luar, dan Escape; `summary` punya `aria-label` = label.
- `EmptyState.vue`: prop baru `iconName` (default `'inbox'`); bila `icon` (emoji lama) diisi, tetap dirender demi kompatibilitas batch lain; default baru memakai `<Icon name="inbox" />`.

- [ ] **Step 1: Token `main.css`.**
  - `html.dark`: `--text-3: #94a3b8`, `--primary-dark: #60a5fa`, `--skeleton: #1e293b`, `color-scheme: dark`.
  - Root: `--skeleton: #e2e8f0`.
  - Tambah `.tnum { font-variant-numeric: tabular-nums; }`.
  - `.side-nav .nav-sec`: hapus `text-transform: uppercase`; `font-size: 11px; letter-spacing: 0;`.
  - `.tbl th`: hapus uppercase; `font-size: 11.5px; letter-spacing: 0;`.
  - `.btn-icon` jadi primitif global (pindahkan aturan `.topbar .btn-icon` ke `.btn-icon`), tetap 36×36, radius 9; `.topbar .btn-icon { font-size: 16px; }` menyusut jadi satu baris.
  - `.content { margin-inline: auto; }`
  - `.alert-warning` + `html.dark .alert-*` border token (`var(--border)`).
  - `.inp` disatukan dengan `.input` (satu selektor: `.input, .inp`); `.input:disabled, .select:disabled, .textarea:disabled { opacity: .6; cursor: not-allowed; }`.
  - `.chip { display:inline-flex; align-items:center; gap:4px; padding:2px 8px; border-radius:999px; font-size:11px; background:var(--surface-2); border:1px solid var(--border); color:var(--text-2); }`
  - `.row-menu` (relatif), `.row-menu[open] summary` (surface-2), `.row-menu-list` (absolute, kanan, kartu, z-index 30, min-width 180), `.row-menu-item` (lebar penuh, rata kiri, padding 8/10, hover surface-2).
- [ ] **Step 2: `Icon.vue` + tes.** Mulai dengan nama yang dipakai shell: `dashboard, receipt, wallet, megaphone, truck, users, car, settings, door, calendar, map, fuel, droplet, wrench, clock, check-circle, id-card, log, shield, box, camera, newspaper, film, file, video, search, bell, help, menu, x, sun, moon, logout, building, lock, user, alert-triangle, refresh, arrow-left, arrow-right, pin, chevron-down, chevron-right, plus, download, upload, edit, trash, save, key, eye, eye-off, link, filter, info, external-link, database, archive, printer, list, credit-card, globe, mail, phone`. Gambar manual grid 24×24. Tes: render satu `<path>`, `aria-hidden`, ukuran default 18, `stroke-width="1.5"`, nama tak dikenal menandai `data-icon-missing`.
- [ ] **Step 3: `EmptyState`, `Modal`, `LoadingState`.** `Modal` mengganti `✕` dengan `<Icon name="x" :size="16" />`; judul modal `<h3>` tetap. `LoadingState` memakai `var(--skeleton)`. Tes baru: `Modal` merender tombol Tutup berlabel, Escape memancarkan `close`; `EmptyState` merender `.icon` dan tetap menghormati prop `icon` lama.
- [ ] **Step 4: `RowMenu` + tes.** Tes: `details` tertutup awalnya; klik `summary` membuka (atribut `open`); klik item menutup; Escape menutup; `aria-label` ada.
- [ ] **Step 5: Verifikasi.** `cd frontend && npx vitest run src/components/Icon.test.js src/components/RowMenu.test.js src/components/Modal.test.js src/components/EmptyState.test.js && npm run lint`.
- [ ] **Step 6: Commit** `feat(ui): primitif ikon, menu baris, dan token batch 1`.

---

### Task 4: Shell aplikasi (`AppLayout.vue`)

**Files:**
- Create: `frontend/src/config/menu.js`, `frontend/src/config/menu.test.js`
- Modify: `frontend/src/layouts/AppLayout.vue`, `frontend/src/layouts/AppLayout.test.js`
- Modify: `frontend/e2e/batch1-visual.spec.ts` (tes shell: rail, drawer, pencarian)

**Interfaces:**
- `config/menu.js`: `export const MENU_GROUPS = [{ label, items: [{ label, path, icon, roles, keywords?, badge?, hoAdminOnly? }] }]` — pindahkan data dari `AppLayout.vue` baris 100–180; `icon` menjadi nama registri (bukan emoji).
- `AppLayout.vue` tetap mengekspor komponen yang sama; `open`, `dark`, `hc` tetap lokal.

- [ ] **Step 1: Pindahkan data menu.** Salin 27 item + 5 grup ke `config/menu.js`, ganti emoji dengan nama ikon: Dashboard `dashboard`, GA `receipt`, Finance `wallet`, Marketing `megaphone`, Chief Driver `truck`, User & Driver `users`, Penugasan `car`, Pengaturan `settings`, In-Out `door`, Agenda `calendar`, Log Perjalanan `map`, Peta Rute `pin`, BBM `fuel`, Air Minum `droplet`, Aset `wrench`, Overtime `clock`, ACC Atasan `check-circle`, Rekrutmen `id-card`, Review Akses `id-card`, Audit Log `log`, Matriks Akses `shield`, Sistem `shield`, Inventaris `box`, Scan `camera`, News Scraper `newspaper`, Transcoder `film`, PDF Kit `file`, CCTV `video`.
- [ ] **Step 2: Tes menu.** Setiap `icon` ada di `ICON_PATHS`; tidak ada label/item yang cocok `/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u`; jumlah item per grup utuh.
- [ ] **Step 3: Struktur sidebar.** `<nav aria-label="Menu utama">` → per grup `<section aria-labelledby>` dengan `<h2 class="nav-sec" :id>` dan `<ul><li>`. Item memakai `<Icon :name="it.icon" :size="18" />`, teks label; lencana memakai `<StatusBadge tone="danger" :label="String(count)" />`.
- [ ] **Step 4: Drawer ponsel.** `isMobile = ref(false)` dari `matchMedia('(max-width: 900px)')` + listener `change`. Sidebar `:inert="isMobile && !open ? true : undefined"`, `:aria-hidden="isMobile && !open ? 'true' : undefined"`. Burger: `aria-label="Buka menu"`, `:aria-expanded="open"`, `aria-controls="app-sidebar"`. Tombol `Esc` menutup; saat dibuka fokus ke item pertama; saat ditutup fokus kembali ke burger. Backdrop `<button class="backdrop" aria-label="Tutup menu">` bukan `div`.
- [ ] **Step 5: Topbar.** Tanggal `<time class="tnum" :datetime="...">`; `.topbar-title` `white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0`. Pada `@media (max-width: 640px)` sembunyikan `.topbar-date` dan teks `.rt-dot` (sisakan titik + `aria-label` status); gap 10 px. Chip peran memakai `<StatusBadge :tone="roleTone" :label="roleLabel" />` dengan peta `{ admin:'info', it_sby:'accent', ga:'success', finance:'warning', ... }`; hapus warna per-peran `auth.meta.color` dari shell.
- [ ] **Step 6: Pencarian menu.** Hapus overlay kustom 520–534 dan `.search-input` 535–538. Render `<Modal v-if="searchOpen" title="Cari menu" @close="closeSearch">`; input `id="menu-search"` + `<label class="sr-only">` + `placeholder="Cari menu…"`, `v-model`, `aria-controls="menu-results"`, `aria-activedescendant`; daftar `role="listbox"`, item `role="option"` `:aria-selected`, `aria-hidden` pada ikon. Kosong → `<EmptyState icon-name="search" message="Menu tidak ditemukan" hint="Coba kata lain." />`.
- [ ] **Step 7: Lain-lain.** `.menu-badge`/`.ho-ctx`/`.scope-banner` memakai `.badge`/`.alert .alert-warning`/`.alert`; error cabang memakai `.alert .alert-warning` + tombol "Coba lagi" + tombol tutup berlabel. Logout memakai `ConfirmDialog` ("Keluar dari WorkHub?", aksi "Keluar") dan `aria-busy` saat proses. Emoji 395–468 diganti `<Icon>`; `h1`/`h2` sesuai audit.
- [ ] **Step 8: Verifikasi.** `npx vitest run src/layouts/AppLayout.test.js src/config/menu.test.js src/components/Icon.test.js`; screenshot `BATCH1_SHOT_PREFIX=after ... -g "shell|pencarian|drawer"`; periksa 390 px tanpa luapan; `npm run lint`.
- [ ] **Step 9: Commit** `feat(ui): shell dengan ikon garis, drawer keyboard, dan pencarian modal`.

---

### Task 5: Beranda + Login

**Files:**
- Modify: `frontend/src/router/index.js`, `frontend/src/stores/auth.js`, `frontend/src/views/HomeView.vue`, `frontend/src/views/LoginView.vue`
- Modify: `frontend/src/views/LoginView.test.js`
- Create: `frontend/src/stores/auth.home.test.js`

**Interfaces:**
- `stores/auth.js`: `export function homePath(role)` → `ROLE_META[role]?.home || '/login'`.
- `router/index.js`: guard global memakai `homePath(auth.role)` untuk `to.name === 'home'`.

- [ ] **Step 1: Tes `homePath`.** `admin → '/dashboard'`, `finance → '/finance'`, role tak dikenal → `'/login'`.
- [ ] **Step 2: Guard.** Setelah blok `if (!auth.isAuthenticated)` dan sebelum `canAccessMeta`, tambahkan:
  ```js
  // '/' tidak merender kerangka kosong: peran diketahui setelah bootstrap.
  if (to.name === 'home') return { path: homePath(auth.role) }
  ```
  `HomeView.vue` menjadi fallback defensif: `<LoadingState label="Membuka beranda…" />` di dalam `<main role="status">`.
- [ ] **Step 3: Login — struktur.** Hapus `.bg-orb*` dan gradient. Dua kolom (panel merek + form) pada ≥900 px dalam satu `.login-card` radius 12; satu kolom di bawahnya. Tinggi `100dvh`. Merek: logo 40 px, `h1` nama sistem, nama perusahaan, motto; tidak ada `alt="BPF"` (pakai `alt=""` + teks nyata).
- [ ] **Step 4: Login — form.** Pakai `FormField` untuk Username dan PIN (`field-id="login-username"`, `"login-pin"`), ikon `user`/`key` di kiri sebagai `Icon` dengan padding input; tombol mata memakai `Icon name="eye|eye-off"` + `aria-label` + `title`. Error di `<div class="alert alert-error" role="alert">` dengan `Icon name="alert-triangle"`. Caps-lock: `role="status" aria-live="polite"`. Tombol submit: `aria-busy`, spinner `aria-hidden`, teks "Masuk" / "Memproses…". Hapus `.btn-spinner`, `.input-icon-field !important`, deklarasi `.field/.btn/.alert` lokal.
- [ ] **Step 5: Tes Login.** Pertahankan tes motto. Tambah: setiap input punya `aria-describedby` saat error; error punya `role="alert"`; tombol punya `aria-busy` saat submit tertunda.
- [ ] **Step 6: Verifikasi.** `npx vitest run src/views/LoginView.test.js src/stores/auth.home.test.js`; screenshot login 1440/768/390; 390 tanpa luapan.
- [ ] **Step 7: Commit** `feat(ui): login dua panel dan redirect beranda lewat guard`.

---

### Task 6: Profil

**Files:** `frontend/src/views/ProfileView.vue`, `frontend/src/views/ProfileView.test.js`

- [ ] **Step 1: Kartu.** Ganti empat `card card-pad` mentah (293, 304, 313, 340) dengan `SectionCard` berturut-turut: **Identitas**, **PIN**, **Autentikasi dua langkah**, **Kode pemulihan**. Ikon kartu memakai `Icon` (bukan `👤/🔑/🔐`). `PageHeader` tanpa aksi.
- [ ] **Step 2: Satu primer per kartu.** Identitas: `Simpan nama` (primer). PIN: `Ubah PIN` (primer). MFA: `Aktifkan MFA` atau `Ganti perangkat` (primer) + `Nonaktifkan` (outline bahaya + `ConfirmDialog`). Pemulihan: `Buat ulang kode` (sekunder) + `Unduh` (sekunder).
- [ ] **Step 3: Form dan label.** `FormField` untuk nama (`profile-name`), tiga input PIN (`profile-pin-old/new/repeat`), dan kode MFA (`mfa-code`); hapus `text-transform: uppercase` pada `.pf-grid span` (483). Status MFA memakai `StatusBadge` (`success` Aktif / `neutral` Nonaktif).
- [ ] **Step 4: Token warna.** `.pf-warn` → `.alert .alert-warning`. Grid kode pemulihan: satu kolom di bawah 480 px; font kode `.tnum`.
- [ ] **Step 5: State.** `LoadingState` untuk kartu yang memuat, `ErrorState` + "Coba lagi" untuk `mfaErr`, `role="status"` untuk pesan sukses.
- [ ] **Step 6: Tes + verifikasi.** Tambah tes: semua input punya `label` terhubung; tombol nonaktifkan MFA berlabel teks; tidak ada `text-transform: uppercase` di style. Jalankan `npx vitest run src/views/ProfileView.test.js`; screenshot profil 1440/390.
- [ ] **Step 7: Commit** `feat(ui): profil dengan kartu bagian dan form berlabel`.

---

### Task 7: Pengaturan — navigasi dan bahasa visual

**Files:** `frontend/src/views/SettingsView.vue`, `frontend/src/views/SettingsView.test.js`

- [ ] **Step 1: Navigasi tab.** `.settings-nav` tidak lagi `position: sticky` bertumpuk; jadikan satu baris bergulir horizontal (`overflow-x:auto`, tanpa scrollbar terlihat, `scroll-snap-type: x proximity`) dengan `.settings-nav-btn` memakai token (`--primary`, `--primary-soft`), `:focus-visible` ring global. Tambah `role="tablist"`, tiap tombol `role="tab"` + `:aria-selected` + `:id` + `:aria-controls`; panel `role="tabpanel"` + `:aria-labelledby` + `tabindex="0"`; panah kiri/kanan berpindah tab. Di bawah 768 px label tab boleh dua baris, ikon tetap.
- [ ] **Step 2: Emoji → ikon.** Tab 734–748, tombol aksi, judul modal, dan badge status memakai `Icon`/`StatusBadge`. Hapus prefiks `✅/❌/⚠️` dari pesan; pesan sukses/gagal cukup teks + `role="status"`.
- [ ] **Step 3: Kartu mentah.** Baris 829, 872, 902, 949, 1328, 1342 → `SectionCard` dengan `title`/`description`; hapus `h3` manual.
- [ ] **Step 4: Switch.** `.switch`/`.slider` memakai `--border`, `--success`, `--surface`; label ON/OFF menjadi "Aktif"/"Nonaktif" (bukan ALL-CAPS) dan `aria-checked` dipertahankan; ring fokus terlihat pada input tersembunyi (`:focus-visible + .slider`).
- [ ] **Step 5: Dua primer.** Tab master: hanya "Simpan pengaturan" primer; "Buat akun massal" menjadi sekunder. Hapus `.settings-nav-btn` gaya lokal yang menimpa token.
- [ ] **Step 6: Verifikasi.** `npx vitest run src/views/SettingsView.test.js`; screenshot settings 1440/390; cek tab tidak menutupi konten saat menggulir (ambil screenshot `fullPage` dua kali: atas dan setelah `scrollTo(0, 800)`).
- [ ] **Step 7: Commit** `feat(ui): pengaturan dengan tab bergulir dan ikon garis`.

---

### Task 8: Pengaturan — form, tabel, dan keadaan

**Files:** `frontend/src/views/SettingsView.vue`, `frontend/src/views/SettingsView.test.js`

- [ ] **Step 1: Label.** Input 958–976 (URL/secret webhook), 1432–1441 dan 1454–1464 (modal) memakai `FormField` dengan id unik; input pencarian MFA 1216 dan file 1115 memakai `FormField` (label terlihat), bukan hanya `aria-label`.
- [ ] **Step 2: Tombol ikon.** 965 (`💾`) dan 1380 (`💾`) → teks ("Simpan") atau ikon + `aria-label` + `title`; 813, 1014–1017, 1448 yang hanya `title` diberi `aria-label`; aksi baris bercabang (aktifkan/nonaktifkan/hapus) memakai `RowMenu` dengan item teks, dan hapus memakai `ConfirmDialog`.
- [ ] **Step 3: Tabel.** Semua tabel memakai `DataTable` dengan `:loading`, `:error`, `@retry`, dan slot `empty` → `EmptyState` (branch 1005, docseq 1039, retention 1073, docs 1132, MFA 1219). Hapus teks kosong manual (1022, 1052, 1089, 1146, 1233) dan bedakan "belum dimuat" dari "kosong".
- [ ] **Step 4: Pesan.** `demoMsg` (1338) memakai `role="status" aria-live="polite"`; `alert-warning` yang sebelumnya tidak terdefinisi kini ada (Task 3) dan dipakai dengan benar.
- [ ] **Step 5: Verifikasi.** `npx vitest run src/views/SettingsView.test.js`; tes baru: tabel gagal menampilkan `ErrorState` dan tombol coba lagi memanggil ulang; semua `input` punya label terhubung. Screenshot settings 390 (tabel menggulir di dalam `.table-wrap`).
- [ ] **Step 6: Commit** `feat(ui): form dan tabel pengaturan dengan label serta state eksplisit`.

---

### Task 9: User & Driver

**Files:** `frontend/src/views/UsersView.vue`, `frontend/src/views/UsersView.test.js`

- [ ] **Step 1: Hapus override lokal.** Buang `.row`, `.grow`, `.spacer`, `.select`, `.input` scoped (591–595) yang menimpa token dan merusak mode gelap.
- [ ] **Step 2: KPI.** Enam `StatCard` → `.stat-grid` dengan `minmax(160px, 1fr)` (maks. 3 kolom di 1440), ikon `Icon` (users, check-circle, alert-triangle, shield, key, clock), angka `.tnum`; kartu tidak lagi memakai emoji.
- [ ] **Step 3: Tabel.** Label peran tanpa emoji (peta 51–66) dan status memakai `StatusBadge` (Aktif/Nonaktif). Kolom aksi: dua tombol teks ("Ubah", "Reset PIN") + `RowMenu` berisi "Riwayat audit" dan "Nonaktifkan/Hapus user" (destruktif → `ConfirmDialog`). Hapus lima tombol ikon 449–453. Header kolom seleksi diberi label sr-only "Pilih".
- [ ] **Step 4: Filter.** `FilterBar` dipertahankan (tes memakainya); tiap kontrol diberi label terlihat (label kecil di atas input) atau `FormField` bila muat; placeholder pencarian bukan pengganti label.
- [ ] **Step 5: State.** Kosong → `EmptyState`; audit log gagal → `ErrorState` + coba lagi (jangan menelan error); "Terakhir login" `.tnum`.
- [ ] **Step 6: Verifikasi.** `npx vitest run src/views/UsersView.test.js`; tambah tes: tidak ada `.selector` lokal yang menimpa `.input`; aksi hapus tidak muncul sebelum menu dibuka; screenshot users 1440/390.
- [ ] **Step 7: Commit** `feat(ui): manajemen user dengan aksi berlabel dan KPI ringkas`.

---

### Task 10: Matriks Akses

**Files:** `frontend/src/views/AccessMatrixView.vue`, `frontend/src/views/AccessMatrixView.test.js`

- [ ] **Step 1: Ringkasan.** Empat badge ringkasan (82–85) → satu baris `.chip`/`StatusBadge` ringkas (jumlah peran, jumlah menu, jumlah lingkup); hapus `📌`.
- [ ] **Step 2: Filter berlabel.** Ketiga filter memakai label terlihat di atas kontrol (tetap `aria-label` untuk tes lama); susun dalam `FilterBar` dengan `reset`.
- [ ] **Step 3: Aksi.** `📥 Ekspor CSV` → aksi di `PageHeader` (sekunder) dengan `Icon name="download"`, teks "Ekspor CSV"; setelah ekspor tampilkan `rt.push('CSV ekspor diunduh', 'success')`.
- [ ] **Step 4: Ikon + heading.** `🔐/🔍/💡` → `Icon` (shield, search, info); heading daftar menjadi `<h3>` di dalam SectionCard; ikon peran dari `config/accessMatrix.js` diganti nama ikon registri.
- [ ] **Step 5: Verifikasi.** `npx vitest run src/views/AccessMatrixView.test.js`; tes baru: ketiga filter punya `<label for>`; tidak ada emoji di template. Screenshot 1440/390.
- [ ] **Step 6: Commit** `feat(ui): matriks akses dengan filter berlabel dan ringkasan ringkas`.

---

### Task 11: Audit Log

**Files:** `frontend/src/views/LogsView.vue`, `frontend/src/views/LogsView.test.js`

- [ ] **Step 1: Filter.** Ganti `sr-only` label + `aria-label` ganda menjadi label terlihat; hapus `r.toUpperCase()` (305) — tampilkan nama peran apa adanya. Di bawah 768 px, bungkus filter lanjutan dalam `<details>` "Filter lanjutan" agar baris pertama tetap ringkas.
- [ ] **Step 2: Tabel utama.** `tbl-stick` dipindah dari `<table>` ke pembungkus (atau dihapus); waktu `.tnum`; `EmptyState` dipertahankan; tambah `caption`.
- [ ] **Step 3: Snapshot di modal.** Tabel 384 dan 397 dibungkus `.table-wrap` + `caption`; kolom lama/baru memakai dua kolom bertoken (`--surface-2`, `--danger-soft`, `--success-soft`); hapus latar hex terang (317–325, 383, 396) agar mode gelap benar.
- [ ] **Step 4: Laporan PDF Kit.** Pisahkan menjadi `SectionCard` "Pemakaian PDF Kit" dengan kontrolnya sendiri (tidak bersaing dengan filter log); tombol ekspor memberi umpan balik `rt.push(..., 'success')`; nilai `null` tidak tampil sebagai 0.
- [ ] **Step 5: Ikon.** Semua emoji (235–395) → `Icon`; detail tetap `aria-label` + `title`.
- [ ] **Step 6: Verifikasi.** `npx vitest run src/views/LogsView.test.js`; tambah tes: tidak ada `toUpperCase()` untuk label peran; setiap tabel punya `.table-wrap` atau `DataTable`. Screenshot logs 1440/390 + modal snapshot 390.
- [ ] **Step 7: Commit** `feat(ui): audit log dengan filter berlabel dan snapshot bertoken`.

---

### Task 12: Verifikasi penuh, rilis v2.147.0, deploy

**Files:**
- Modify: `modules/company_identity.py`, `modules/pdf_generator.py`, `frontend/src/stores/identity.js`, `frontend/public/sw.js`, `docs/internal/USER_LIST.md`, `guides/USER_GUIDE.md`, `CHANGELOG.md`
- Modify: `docs/internal/UI_REDESIGN.md`, `.superpowers/sdd/2026-12-14-batch1-shell-ui/progress.md`

- [ ] **Step 1: Verifikasi penuh.** `cd frontend && npx vitest run && npm run lint && npm run build`; dari root `python3 -m pytest tests/ -q -x` (atau subset yang relevan bila suite panjang — catat yang dilewati). Screenshot `BATCH1_SHOT_PREFIX=after` untuk semua tes; periksa manual 1440/768/390 + gelap.
- [ ] **Step 2: Bump versi.** Tujuh titik: `company_identity.py` `'system_version': 'v2.147.0'`; `pdf_generator.py` `SYSTEM_VERSION = 'BPF WorkHub v2.147.0'`; `identity.js` `system_version: 'v2.147.0'`; `sw.js` `const CACHE = 'bpf-spa-20261214-v2.147.0';`; header `USER_LIST.md` dan `USER_GUIDE.md`.
- [ ] **Step 3: CHANGELOG.** Entri `## v2.147.0 — 14 Desember 2026 (Batch 1: kerangka, login, dan halaman inti)` berisi: ikon garis menggantikan emoji, drawer & pencarian keyboard, login dua panel, profil/pengaturan/user/matriks/log berlabel, state eksplisit, tanpa perubahan API.
- [ ] **Step 4: Cek stamp.** `python3 scripts/check_version_stamps.py` → 7/7 OK; commit `release: v2.147.0 — Batch 1 UI kerangka dan halaman inti`.
- [ ] **Step 5: Bundle + kirim.** `git bundle create /tmp/opencode/v2.147.0.bundle <base>..ui/batch1-shell`; `scp.sh -u` ke NAS; di NAS `git bundle verify`, `git fetch`, `git merge --ff-only`.
- [ ] **Step 6: Rollback tag.** `docker tag bpf-workhub-web:latest bpf-workhub-web:pre-v2.147.0`.
- [ ] **Step 7: Build + up.** `docker compose build web && docker compose up -d web`; tunggu 15 dtk; `docker exec bpf-workhub-web sh -c "curl -s http://127.0.0.1:5000/api/health"` → `status ok`, `database ok`, `deploy.stale false`, `running_version v2.147.0`; `python scripts/check_version_stamps.py --with-db` → 9/9.
- [ ] **Step 8: Smoke aset.** Pastikan `index-*.js` dan chunk halaman baru ada di `/app/static/app/assets`, `sw.js` memuat cache baru; `curl -o /dev/null -w '%{http_code}'` untuk `/app/app/` (SPA shell) tanpa sesi menampilkan 303 ke login (perilaku normal).
- [ ] **Step 9: Push + dokumentasi.** `git push origin main`; perbarui `UI_REDESIGN.md` dengan hasil Batch 1 (versi, artefak, temuan) dan ledger; commit `docs(ui): hasil Batch 1 v2.147.0`; push ulang.
- [ ] **Step 10: Gate.** Tunjukkan ringkasan + screenshot `before` vs `after`; minta persetujuan sebelum Batch 2 (aset/ops).

---

## Self-Review

- Setiap berkas audit Batch 1 punya tugas: AppLayout (4), Home/Login (5), Profile (6), Settings (7–8), Users (9), AccessMatrix (10), Logs (11), main.css (3).
- Tidak ada tugas yang mengubah API/izin; `homePath` hanya memindahkan keputusan yang sudah ada di `HomeView`.
- Setiap tugas punya perintah verifikasi dan commit sendiri.
- Emoji yang tersisa setelah Batch 1 hanya di halaman batch berikutnya; shell dan tujuh halaman ini bebas emoji.
