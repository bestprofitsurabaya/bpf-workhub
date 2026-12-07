# Admin UX Fase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Memisahkan pekerjaan operasional (`/settings`) dari kebijakan/teknis (`/system`) dengan URL tab yang bisa di-bookmark dan akses HO-only (IT read-only pada Deploy/Versi).

**Architecture:** `SettingsView.vue` menerima prop `scope` (`operational`|`system`) dan menampilkan hanya seksi miliknya. Tab aktif disimpan di `?tab=`. Rute `/system` memakai `hoAdminOnly` + role IT. Endpoint sistem yang belum HO-only ditutup dengan tes.

**Tech Stack:** Vue 3, Vue Router, Pinia, Vitest; Flask route guards + pytest.

**Spec:** `docs/superpowers/specs/2026-12-07-admin-ux-enterprise-design.md` (D2, D5, D6)

## Global Constraints

- Tidak deploy pada fase ini.
- Tidak mengubah definisi peran atau skema DB.
- Path lama tetap hidup; bookmark `?tab=` sistem diarahkan ke `/system` untuk HO.
- Admin cabang tidak boleh membuka `/system` (403 ramah).
- IT hanya melihat tab Deploy/Versi, read-only.

## Review Focus

- Admin cabang membuka `/system` langsung: 403, bukan halaman kosong/error.
- Bookmark `/settings?tab=mfa` milik HO: pindah ke `/system?tab=mfa`.
- Tab tidak valid: fallback ke tab pertama, tidak error.
- IT membuka `/system`: hanya Deploy, tanpa tombol aksi mengubah data.
- Panel operasional tidak lagi memuat MFA/deploy/retensi/demo.

---

### Task 1: Rute `/system`, menu, dan guard
- Modify: `frontend/src/router/index.js`, `frontend/src/layouts/AppLayout.vue`
- Test: `frontend/src/layouts/AppLayout.test.js`, `frontend/src/router/routes.test.js`
- Steps: tes menu HO/cabang/IT → gagal; tambah rute `props:{scope:'system'}`, meta `roles:[...IT,'admin']` + `hoAdminOnly`; menu `Sistem & Tata Kelola`; rename menu `/settings` menjadi `Pengaturan`; jalankan tes; commit.

### Task 2: Tab berbasis query + filter scope
- Modify: `frontend/src/views/SettingsView.vue`
- Test: `frontend/src/views/SettingsView.test.js`
- Steps: tes scope system hanya MFA/Deploy/Retensi/Demo, operational tanpa itu; tes `?tab=mfa`; implement `ALL_SECTIONS` + `SECTIONS` + `activeTab` + `selectTab`; ganti scroll map dengan tab; commit.

### Task 3: Panel dipisah + versi read-only
- Modify: `frontend/src/views/SettingsView.vue`
- Test: `frontend/src/views/SettingsView.test.js`
- Steps: tes panel operational tidak merender MFA/deploy/demo; versi tidak editable; implement `v-if="activeTab===…"` per panel, pindahkan demo/deploy/MFA/retensi ke scope system, jadikan input Versi read-only; commit.

### Task 4: Guard backend panel sistem
- Modify: `modules/routes_api_master.py` (demo), `modules/routes_documents.py`, `modules/security.py` (deploy)
- Test: `tests/test_admin_system_guards.py`
- Steps: tes branch admin 403 untuk demo/documents/deploy; tes HO 200; tes IT 200 hanya deploy; implement `is_ho_admin` + izin IT read-only; commit.

### Task 5: Versi v2.138.0 + verifikasi
- Bump 7 stamp + CHANGELOG; `check_version_stamps`; full vitest; targeted pytest; build; commit; STOP (no deploy).
