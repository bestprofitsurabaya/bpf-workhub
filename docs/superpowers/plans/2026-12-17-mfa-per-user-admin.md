# Kontrol MFA Per-User oleh Admin — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin Pusat dan Admin Cabang dapat menonaktifkan/mengaktifkan kewajiban MFA per user tanpa menghapus rahasia TOTP, user melihat penanda dan dapat mengaktifkan kembali sendiri dengan PIN ulang + kode authenticator (atau mendaftar baru bila belum terdaftar), dan admin dapat menampilkan QR/kunci manual dari rahasia TOTP aktif.

**Architecture:** Tambah kolom override per user di `users` (`inherit` / `required` / `disabled`) dan baca di `requirement_for_user()`. Aksi admin memakai endpoint scoped di `/api/security/mfa/users/<username>/*` dengan step-up PIN + audit; reaktivasi user memakai endpoint self-service `/api/auth/mfa/reenable` atau melanjutkan `setup/start` + `setup/confirm`. SPA menerima flag banner di payload auth, mengekstrak panel MFA menjadi komponen bersama untuk `/security/mfa` dan `/system?tab=mfa`.

**Tech Stack:** Flask, MySQL (master), pytest, Vue 3 `<script setup>`, Pinia, Vue Router, Vitest + @vue/test-utils, Vite.

**Spec:** `docs/superpowers/specs/2026-12-17-mfa-per-user-admin-design.md`

## Global Constraints

- Jangan menambah dependensi npm/Python baru. QR tetap memakai `core.qr_svg_data_uri` (segno) dengan fallback kunci manual.
- `mfa_enabled`/`mfa_secret` adalah status pendaftaran; jangan pakai `mfa_enabled` sebagai saklar kebijakan. Override per-user ada di `mfa_override`; kill switch global `mfa_policy='off'` selalu menang.
- Rahasia TOTP, QR, dan kode 6 digit **tidak boleh** masuk `activity_logs`, log server, `localStorage`, `sessionStorage`, atau state yang bertahan setelah modal ditutup.
- Admin Cabang hanya boleh menyentuh user `role != 'admin'` di cabangnya (`admin_branches()`); akun admin dan cabang lain → 403 tanpa bocor detail. `PUT /api/security/mfa/settings` dan `POST .../reset` tetap HO-only.
- Aksi admin (`disable`, `enable`, `reveal`, `reset`) wajib `@stepup_required`; reaktivasi mandiri wajib `stepup.require(...)` di frontend.
- Admin tidak dapat menonaktifkan MFA akunnya sendiri (cek `session.user_name` di endpoint disable).
- Label UI yang dipakai tes dipertahankan: `Aktif`, `Belum aktif`, `Wajib (Admin)`, `Dinonaktifkan Admin`, `Dinonaktifkan Admin — belum terdaftar`, tombol `Nonaktifkan MFA`, `Aktifkan MFA`, `Lihat QR`, `Reset`, `Aktifkan kembali MFA`, `Daftarkan MFA`, `Tutup`.
- Tanpa emoji sebagai ikon; tombol ikon wajib `aria-label`; modal memakai `Modal.vue`/`ConfirmDialog.vue`.
- Tidak menyentuh DB produksi. Tes backend memakai fake DB; verifikasi manual hanya di staging.

---

## File Structure

| Berkas | Tanggung jawab |
|---|---|
| `modules/mfa.py` | Konstanta override, `override_for_user`, `mfa_admin_flags`, aturan efektif `requirement_for_user`. |
| `modules/mfa_schema.py` | Migrasi idempoten kolom `mfa_override`, `mfa_override_at`, `mfa_override_by`. |
| `modules/routes_mfa.py` | Field user baru, endpoint admin scoped, GET settings scoped, aturan self-service + reenable, payload login. |
| `modules/routes_spa.py` | Flag MFA pada `/api/auth/me` dan login sukses langsung. |
| `frontend/src/components/MfaAdminPanel.vue` (baru) | Panel MFA bersama: kebijakan (HO), tabel ter-scope, aksi admin, modal QR. |
| `frontend/src/views/MfaAdminView.vue` (baru) | Halaman `/security/mfa` untuk Admin Pusat & Cabang. |
| `frontend/src/views/SettingsView.vue` | Pakai `MfaAdminPanel` untuk `/system?tab=mfa` (HO). |
| `frontend/src/views/ProfileView.vue` | Status `Dinonaktifkan Admin`, reaktivasi kode authenticator, pendaftaran baru. |
| `frontend/src/layouts/AppLayout.vue` | Banner persisten user target (dua varian). |
| `frontend/src/config/menu.js`, `frontend/src/router/index.js` | Menu + rute `/security/mfa`. |
| `tests/test_mfa.py` | Tes backend MFA (perluas). |
| `tests/test_mfa_spa_flags.py` (baru) | Tes flag banner di `/api/auth/me` dan login. |
| `frontend/src/components/MfaAdminPanel.test.js` (baru) | Tes panel admin HO/Cabang, aksi, QR modal. |
| `frontend/src/views/ProfileView.test.js`, `frontend/src/layouts/AppLayout.test.js`, `frontend/src/views/SettingsView.test.js`, `frontend/src/config/menu.test.js` | Tes UI disesuaikan/ditambah. |
| `docs/internal/PANDUAN_MFA_USER.md` | Panduan user: penanda admin, reaktivasi, perangkat kedua. |

---

### Task 1: Skema override + aturan requirement efektif

**Files:**
- Modify: `modules/mfa_schema.py`
- Modify: `modules/mfa.py`
- Test: `tests/test_mfa.py`

**Interfaces:**
- Produces di `modules/mfa.py`:
  - Konstanta `OVERRIDE_INHERIT='inherit'`, `OVERRIDE_REQUIRED='required'`, `OVERRIDE_DISABLED='disabled'`, `OVERRIDES=(...)`.
  - `override_for_user(user) -> str` — normalisasi nilai; nilai kosong/tidak dikenal → `'inherit'`.
  - `mfa_admin_flags(user, policy=None) -> dict` dengan key `mfa_disabled_by_admin` (bool: override `disabled` dan policy bukan `off`), `mfa_override` (nilai ternormalisasi), `mfa_enrolled` (bool `mfa_enabled` dan `mfa_secret` ada). Bila `policy=None`, baca `policy_from_db()`.
  - `requirement_for_user(user, policy=None)` tetap mengembalikan key lama dan menambah `override`.
- Skema: kolom `users.mfa_override VARCHAR(16) NOT NULL DEFAULT 'inherit'`, `mfa_override_at DATETIME NULL`, `mfa_override_by VARCHAR(100) NULL`.

- [ ] **Step 1: Tulis tes yang gagal**

Di `tests/test_mfa.py` tambah tes:
1. `test_skema_menambah_kolom_override_user` — `_USER_COLUMNS` memuat ketiga kolom dan `_ensure_on_conn` mengeksekusi tiga `ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_override...`.
2. `test_override_disabled_melepas_kewajiban_walau_terdaftar` — `_user('admin', enrolled=True)` + `mfa_override='disabled'` pada policy `required_roles` → `required is False`, `override == 'disabled'`.
3. `test_override_required_memaksa_verify_atau_enroll`:
   - belum terdaftar + policy `optional` → `required True`, `mode 'enroll'`;
   - sudah terdaftar + policy `optional` → `required True`, `mode 'verify'`;
   - belum terdaftar + policy `required_roles` dengan grace aktif → tetap `required True`, `mode 'enroll'` (override mengalahkan tenggang).
4. `test_override_tidak_mengalahkan_kill_switch` — policy `off` + override `required` (terdaftar/belum) → `required False`.
5. `test_override_inherit_mempertahankan_perilaku_lama` — policy `optional` belum terdaftar → `optional True`; policy `off` → false.
6. `test_fail_open_policy_membaca_override` — `ok=False`: override `disabled` terdaftar → false; override `required` terdaftar → `verify`; override `required` belum terdaftar → tidak dipaksa enroll (false).
7. `test_mfa_admin_flags` — disabled + policy optional → `mfa_disabled_by_admin True`, `mfa_enrolled` sesuai; disabled + policy off → false; required → false.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: FAIL pada tes baru (konstanta/fungsi/kolom belum ada).

- [ ] **Step 3: Implementasikan**

`modules/mfa_schema.py`: tambahkan ke `_USER_COLUMNS`:
```python
('mfa_override', "VARCHAR(16) NOT NULL DEFAULT 'inherit'"),
('mfa_override_at', 'DATETIME NULL'),
('mfa_override_by', 'VARCHAR(100) NULL'),
```

`modules/mfa.py`: tambah konstanta + `override_for_user` + `mfa_admin_flags`. Di `requirement_for_user`, setelah inisialisasi `result` (sertakan `'override': ov`):
1. `active == POLICY_OFF` → return tidak required.
2. `ov == OVERRIDE_DISABLED` → return tidak required.
3. `pol.get('ok') is False` → bila `enrolled` (atau `ov == OVERRIDE_REQUIRED and enrolled`) isi `required=True, mode='verify'`; return (jangan paksa enroll baru saat kebijakan tak terbaca).
4. `ov == OVERRIDE_REQUIRED` → `enrolled` ? `verify` : `enroll`, `required=True`, abaikan `optional`/grace.
5. `enrolled` → `required=True, mode='verify'`.
6. `active == POLICY_OPTIONAL` → `optional=True`.
7. role wajib → perilaku tenggang lama, lalu `enroll`.
`mfa_admin_flags` memakai `override_for_user`, `mfa_enrolled`, dan `policy['policy'] != POLICY_OFF`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/mfa.py modules/mfa_schema.py tests/test_mfa.py
git commit -m "feat(mfa): override per-user dan aturan requirement efektif"
```

---

### Task 2: Endpoint admin scoped + GET settings sesuai scope

**Files:**
- Modify: `modules/routes_mfa.py`
- Test: `tests/test_mfa.py`

**Interfaces:**
- `_USER_FIELDS` di `routes_mfa.py` menambah `mfa_override, mfa_override_at, mfa_override_by`.
- Import `admin_branches` dari `modules.admin_scope`. Helper lokal:
  - `_scope_allows_target(user)`: `is_ho_admin()` → True; user role `admin` → False; selain itu `branch_code` ternormalisasi uppercase harus ada di `admin_branches()[0]` (atau `all_branches`).
  - `_mfa_user_row(u)` untuk respons settings: sertakan `mfa_enabled`, `mfa_enrolled_at`, `mfa_override`, `mfa_override_at`, `mfa_override_by`.
- Endpoint baru (semua `@role_required(['admin'])` + `@stepup_required`):
  - `POST /api/security/mfa/users/<username>/disable` → `mfa_override='disabled'`, `at=NOW()`, `by=session user_name`; audit `mfa_user_disable` new_data `{by, role, branch_code, enrolled}`.
  - `POST /api/security/mfa/users/<username>/enable` → `mfa_override='required'`; audit `mfa_user_enable`.
  - `POST /api/security/mfa/users/<username>/reveal` → hanya user terdaftar; respons `{qr, secret, otpauth_uri, account, issuer}` + header `Cache-Control: no-store`; audit `mfa_secret_reveal` tanpa secret.
  - `POST .../reset` existing → tambah `mfa_override='inherit', mfa_override_at=NULL, mfa_override_by=NULL`.
- `GET /api/security/mfa/settings`:
  - HO: semua user + `last_change`; SQL user/per-role/total tanpa filter.
  - Admin Cabang: user `role <> 'admin'` dan `branch_code IN (kode cabangnya)`; query `roles`, `totals`, `users` memakai filter yang sama; `last_change = None`; kebijakan global tetap dikembalikan read-only.
  - Respons user menyertakan kolom override + `mfa_override_at` diformat `YYYY-MM-DD HH:MM:SS` atau null.
- `PUT /api/security/mfa/settings` tetap `is_ho_admin()` check.

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

Di `tests/test_mfa.py`:
1. Perbarui `test_admin_mfa_settings_ditolak_untuk_admin_cabang`: `GET` kini **200**; `PUT` tetap **403**. Patch `routes_mfa.admin_branches` → `(['SBY'], False)`, session `admin_sby`/`SBY`.
2. `test_admin_settings_admin_cabang_ter_scope`: FakeConn mengembalikan daftar user scoped; assert SQL `FROM users` yang dieksekusi memuat filter role non-admin + `branch_code IN`, params memuat `SBY`, `last_change is None`, `users` berisi field `mfa_override`.
3. `test_admin_settings_ho_semua_user`: assert tidak ada filter cabang dan `last_change` tetap muncul.
4. `test_admin_disable_user_scoped_dan_audit`: Admin Cabang SBY menarget `ga_sby` (branch SBY) → 200; SQL `UPDATE users SET mfa_override=%s` params memuat `'disabled'`, **tidak ada** SQL yang `mfa_secret=NULL`/`DELETE FROM mfa_recovery_codes`; audit action `mfa_user_disable`, data tanpa secret.
5. `test_admin_disable_menolak_admin_dan_cabang_lain`: target role admin → 403; target branch BDG → 403; akun sendiri → 403; tidak ada UPDATE.
6. `test_admin_disable_boleh_untuk_belum_terdaftar`: user `mfa_enabled=0, mfa_secret=None` → 200.
7. `test_admin_disable_enable_wajib_stepup`: tanpa `stepup_until` → 428 `STEPUP_REQUIRED`; dengan grant → enable 200, audit `mfa_user_enable`.
8. `test_admin_reveal_qr_dan_secret`: user terdaftar → 200, `qr` data-URI atau `''` bila segno absen, `secret` sama dengan plaintext asli, `otpauth_uri` diawali `otpauth://totp/`, header `Cache-Control` memuat `no-store`; audit `mfa_secret_reveal` tidak memuat plaintext secret.
9. `test_admin_reveal_belum_terdaftar_dan_di_luar_scope`: belum terdaftar → 400 `MFA_NOT_ENROLLED`; cabang lain/admin → 403.
10. `test_admin_reset_tetap_ho_only_dan_mereset_override`: Admin Cabang → 403; HO → 200, SQL update memuat `mfa_override='inherit'`, `mfa_override_at=NULL`, `mfa_override_by=NULL`.

Siapkan fake DB test agar `admin_branches`/`admin_can_operate` tidak menyentuh DB nyata (patch di `routes_mfa`) dan `log_activity_async` bisa menangkap audit.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: FAIL pada endpoint/field baru.

- [ ] **Step 3: Implementasikan `modules/routes_mfa.py`**

- Tambah field override ke `_USER_FIELDS`.
- Tambah helper scope dan audit. Untuk semua endpoint admin: fetch user → bila `not user` 404 → cek `_scope_allows_target(user)` → 403 `scope_denied_response()`. Untuk disable cek juga `username == session.get('user_name')` → 403 `{'status':'error','msg':'Tidak dapat menonaktifkan MFA akun sendiri.'}`.
- `disable` update:
```sql
UPDATE users SET mfa_override='disabled', mfa_override_at=NOW(), mfa_override_by=%s WHERE id=%s
```
- `enable` update:
```sql
UPDATE users SET mfa_override='required', mfa_override_at=NOW(), mfa_override_by=%s WHERE id=%s
```
- `reveal`: cek `mfa_enabled` + `mfa_secret`; `secret = core.decrypt_secret(...)`; bila kosong → 409 `MFA_SECRET_INVALID`; `uri = core.otpauth_uri(secret, user['username'])`; respons JSON + `resp.headers['Cache-Control'] = 'no-store'`.
- `GET settings`: tentukan `ho = bool(is_ho_admin())`; bila bukan HO ambil `codes, all_b = admin_branches()`, susun klausa filter untuk `roles`, `totals`, `users`; `last_change = _last_policy_change(conn) if ho else None`. Pastikan `users` select mencakup override.
- `reset` existing tambahkan tiga kolom override ke UPDATE dan audit data `{'by':..., 'role':...}`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_mfa.py tests/test_mfa.py
git commit -m "feat(mfa): endpoint admin per-user scoped dan reveal QR"
```

---

### Task 3: Self-service mengikuti override + reenable

**Files:**
- Modify: `modules/routes_mfa.py`
- Test: `tests/test_mfa.py`

**Interfaces:**
- `GET /api/auth/mfa/status` menambah `override`, `disabled_by_admin`, `disabled_by`, `disabled_at`; `required_for_me = bool(req.get('required'))`; `can_disable` false bila override `required`/`disabled` atau aturan global wajib-role lama.
- `POST /api/auth/mfa/setup/start`: bila override `disabled` dan user terdaftar (`mfa_enabled` + `mfa_secret`) → 409 `MFA_DISABLED_BY_ADMIN`; bila belum terdaftar tetap boleh mulai pendaftaran.
- `POST /api/auth/mfa/setup/confirm`: saat sukses, bila `mfa_override='disabled'` ikut set `mfa_override='inherit', mfa_override_at=NULL, mfa_override_by=NULL`; audit `mfa_enroll` dengan `after_admin_disable: true`.
- `POST /api/auth/mfa/disable`: override `required` → 403 `MFA_REQUIRED_BY_ADMIN`; override `disabled` → 409 `MFA_DISABLED_BY_ADMIN`; selain itu perilaku lama.
- `POST /api/auth/mfa/recovery/regenerate`: override `disabled` → 409 `MFA_DISABLED_BY_ADMIN`.
- Endpoint baru `POST /api/auth/mfa/reenable` (`@login_required`, `@stepup_required`): hanya override `disabled` + user terdaftar; wajib `code` 6 digit; rate limit; verifikasi `match_step(secret, code, last_step)` + update atomik `mfa_last_step`; update override ke `inherit` + kosongkan `at/by`; audit `mfa_reenable`. Error: belum disabled → 409 `MFA_NOT_DISABLED`; belum terdaftar → 400 `MFA_NOT_ENROLLED`; kode salah/replay → 401 `MFA_INVALID`.

- [ ] **Step 1: Tulis tes yang gagal**

Di `tests/test_mfa.py`:
1. `test_status_override_required_dan_disabled`:
   - required: `required_for_me True`, `can_disable False`, `override 'required'`;
   - disabled + policy optional: `disabled_by_admin True`, `disabled_by/at` sesuai, `required_for_me False`, `can_disable False`;
   - policy off + override disabled: `disabled_by_admin False`, `override 'disabled'`.
2. `test_setup_start_ditolak_saat_override_disabled_terdaftar` — 409 `MFA_DISABLED_BY_ADMIN`.
3. `test_setup_start_diizinkan_untuk_disabled_belum_terdaftar` — 200, mengembalikan QR/secret.
4. `test_setup_confirm_disabled_belum_terdaftar_mereset_override` — SQL update memuat `mfa_override='inherit'`/`mfa_override_at=NULL`/`mfa_override_by=NULL`, audit `mfa_enroll` dengan `after_admin_disable True`.
5. `test_disable_ditolak_untuk_override_required_dan_disabled` — required 403 `MFA_REQUIRED_BY_ADMIN`; disabled 409 `MFA_DISABLED_BY_ADMIN`; tidak ada UPDATE hapus secret.
6. `test_regenerate_ditolak_saat_override_disabled` — 409.
7. `test_reenable_wajib_stepup` — tanpa grant 428.
8. `test_reenable_sukses_mengembalikan_inherit` — kode valid; assert update `mfa_last_step`, update override+at+by NULL, commit, audit `mfa_reenable`.
9. `test_reenable_menolak_kode_salah_replay_dan_state_salah` — kode salah 401; update last_step rowcount 0 → 401; override inherit → 409 `MFA_NOT_DISABLED`; belum terdaftar → 400 `MFA_NOT_ENROLLED`.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: FAIL pada status/guard/reenable.

- [ ] **Step 3: Implementasikan**

- `api_mfa_status`: `pol = policy_from_db(conn)`, `req = requirement_for_user(user, pol)`, `ov = core.override_for_user(user)`, respons tambahkan field; `can_disable = ov not in ('required','disabled') and not (pol['policy']==POLICY_REQUIRED and req.get('role_required'))`.
- `api_mfa_setup_start`: setelah fetch user, cek `ov == 'disabled' and user.get('mfa_enabled') and user.get('mfa_secret')` → close conn, 409.
- `api_mfa_setup_confirm`: simpan `after_admin_disable = core.override_for_user(user) == 'disabled'`; bila true update dengan override reset; audit new_data `{'via':'profile', 'after_admin_disable': after_admin_disable}`.
- `api_mfa_disable`: tambah guard override sebelum cek policy lama.
- `api_mfa_recovery_regenerate`: tambah guard override disabled.
- Implementasi `api_mfa_reenable` mengikuti pola `api_mfa_verify` (rate limit, `match_step`, update last_step atomik), lalu update override pada transaksi yang sama dan commit; rollback + `mfa_fail` saat gagal; `mfa_success` + `_audit` saat sukses.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_mfa.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_mfa.py tests/test_mfa.py
git commit -m "feat(mfa): self-service menghormati override dan reaktivasi MFA"
```

---

### Task 4: Flag banner pada payload auth SPA

**Files:**
- Modify: `modules/routes_mfa.py`
- Modify: `modules/routes_spa.py`
- Test: `tests/test_mfa_spa_flags.py` (baru)

**Interfaces:**
- Semua payload user terautentikasi (`/api/auth/me`, respons sukses `/api/auth/login` tanpa pending, `_login_payload` setelah verify/enroll) menambahkan tiga field pada objek `user`:
  - `mfa_disabled_by_admin` (bool)
  - `mfa_override` (`inherit|required|disabled`)
  - `mfa_enrolled` (bool)
- Di `routes_spa.py` tambah helper `_current_mfa_flags()`: fetch `mfa_enabled, mfa_secret, mfa_override` user sesi dari master, panggil `core.mfa_admin_flags`; kegagalan DB → default `{False, 'inherit', False}` agar bootstrap tidak pecah.

- [ ] **Step 1: Tulis tes yang gagal**

Buat `tests/test_mfa_spa_flags.py` dengan app Flask + `register_spa_routes` + `register_mfa_routes` dan fake koneksi minimal:
1. `/api/auth/me` user override `disabled`, policy `optional` → `authenticated True`, `user.mfa_disabled_by_admin True`, `mfa_override 'disabled'`, `mfa_enrolled` sesuai.
2. Policy `off` → `mfa_disabled_by_admin False` walau override `disabled`.
3. Login langsung (user override `disabled`, tidak perlu MFA) → objek `user` memuat tiga field yang sama.
4. `_login_payload` (atau login verify) user override `required`/`disabled` menghasilkan flag benar; `mfa_enrolled` true bila secret ada.
5. DB gagal di `/api/auth/me` → field default false/inherit tanpa error 500.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_mfa_spa_flags.py -q`
Expected: FAIL (field belum ada).

- [ ] **Step 3: Implementasikan**

`routes_spa.py`:
- import `mfa_admin_flags`/`policy_from_db` secara lokal di helper untuk menghindari siklus.
- Di `api_auth_me` saat sesi penuh: sisipkan `**_current_mfa_flags()` ke dict `user`.
- Di `api_auth_login` setelah `_mfa` dihitung: untuk jalur sukses langsung, sisipkan flag dari `user` + policy ke objek `user` respons (pakai helper yang sama dengan policy result bila tersedia).
`routes_mfa.py`:
- `_login_payload`: sisipkan `core.mfa_admin_flags(user)` ke `payload['user']`; untuk enroll/verify yang mengubah data user, pastikan flag dihitung dari state terbaru (mis. reset override bila relevan).
- Jangan pernah menyertakan `mfa_secret`/plaintext di payload.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_mfa_spa_flags.py tests/test_mfa.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_spa.py modules/routes_mfa.py tests/test_mfa_spa_flags.py
git commit -m "feat(mfa): flag status admin-disabled di payload auth SPA"
```

---

### Task 5: Ekstrak panel MFA, halaman `/security/mfa`, menu, dan tabel ter-scope

**Files:**
- Create: `frontend/src/components/MfaAdminPanel.vue`
- Create: `frontend/src/views/MfaAdminView.vue`
- Modify: `frontend/src/views/SettingsView.vue`
- Modify: `frontend/src/config/menu.js`
- Modify: `frontend/src/router/index.js`
- Tests: `frontend/src/components/MfaAdminPanel.test.js` (baru), `frontend/src/config/menu.test.js`, `frontend/src/views/SettingsView.test.js`, `frontend/src/layouts/AppLayout.test.js`

**Interfaces:**
- `MfaAdminPanel.vue` (tanpa props): root `<SectionCard id="sec-mfa" icon="shield" title="Verifikasi Dua Langkah (MFA)" ...>`; memuat `GET /api/security/mfa/settings` saat mount; memakai `auth.isHoAdmin`.
  - HO menampilkan form kebijakan global (select policy, grace_days, checkbox role, tombol `Simpan kebijakan MFA`), `last_change`, statistik, tabel user.
  - Admin Cabang **tidak** merender form global/tombol simpan/`last_change`; tampilkan teks read-only `Kebijakan global dikelola Admin Pusat.`; tabel hanya berisi user dari respons backend.
  - Kolom tabel: Username, Nama, Role, Cabang, MFA, Terdaftar, Aksi. Status dihitung helper `mfaStatus(u)` dengan prioritas: `disabled && !mfa_enabled` → `Dinonaktifkan Admin — belum terdaftar`; `disabled` → `Dinonaktifkan Admin`; `required` → `Wajib (Admin)`; `mfa_enabled` → `Aktif`; else `Belum aktif`. Tone badge: disabled warning/danger, required info, aktif success, belum neutral.
  - Tabel tetap punya pencarian user dan state loading/error/empty via `DataTable`.
- `MfaAdminView.vue`: `PageHeader icon="shield" title="Keamanan MFA"` + `<MfaAdminPanel />`.
- `SettingsView.vue`: hapus state/fungsi/template MFA lama; import `MfaAdminPanel`; render `<MfaAdminPanel v-if="activeTab === 'mfa' && auth.isHoAdmin" />`; hapus `loadMfaSettings()` dari `loadScopeData` (komponen memuat sendiri); `MFA_COLUMNS` dipindah ke komponen.
- Menu: tambah item `{ label: 'MFA', path: '/security/mfa', icon: 'shield', roles: ['admin'] }` di grup `Administrasi`.
- Router: tambah child route `{ path: 'security/mfa', name: 'security-mfa', component: () => import('../views/MfaAdminView.vue'), meta: { roles: ['admin'], title: 'MFA' } }` (tanpa `hoAdminOnly`).

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

`MfaAdminPanel.test.js`:
- Mock `api`, `auth`, `stepup`. Fixture settings HO berisi user dengan kelima status (`override`/`mfa_enabled` variasi) dan `last_change`.
- Tes HO: menampilkan select kebijakan, tombol `Simpan kebijakan MFA`, `last_change`, dan kelima label status.
- Tes Admin Cabang: `auth.isHoAdmin=false`; tidak ada select kebijakan/tombol simpan/`last_change`; teks `Kebijakan global dikelola Admin Pusat.` tampil; `GET settings` tetap dipanggil; user dari fixture tampil; untuk sementara aksi `Reset` tidak dirender (akan ditambah Task 6).
- Tes pencarian memfilter baris.
`menu.test.js`: perbarui jumlah Administrasi menjadi 5 dan total 30; tambah assert item `/security/mfa` roles `['admin']`, ikon terdaftar.
`SettingsView.test.js`: sesuaikan fixture MFA dengan field override; tes panel MFA HO tetap lolos lewat komponen; tes admin cabang `/system` tetap tidak memuat panel.
`AppLayout.test.js`: tambah assert menu MFA terlihat untuk Admin Pusat & Admin Cabang (bukan non-admin).

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/MfaAdminPanel.test.js src/config/menu.test.js src/views/SettingsView.test.js src/layouts/AppLayout.test.js`
Expected: FAIL (komponen/menu belum ada).

- [ ] **Step 3: Implementasikan**

Pindahkan markup/seksi MFA dari `SettingsView.vue` ke `MfaAdminPanel.vue`, ganti aksi sementara hanya menampilkan tombol non-fungsional? Jangan tampilkan tombol aksi yang belum ada; biarkan kolom Aksi kosong kecuali `Lihat QR`/aksi akan diimplementasikan Task 6. Pastikan CSS yang dipakai (`.mfa-table`, `.mfa-last-change`, dll.) dipindah/dipertahankan scoped di komponen. Tambah route & menu. Hapus fungsi MFA yang tidak lagi dipakai dari `SettingsView.vue` (termasuk import `useStepupStore` bila tidak dipakai seksi lain — cek pemakaian sebelum menghapus).

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/MfaAdminPanel.test.js src/config/menu.test.js src/views/SettingsView.test.js src/layouts/AppLayout.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/MfaAdminPanel.vue frontend/src/views/MfaAdminView.vue \
  frontend/src/views/SettingsView.vue frontend/src/config/menu.js frontend/src/router/index.js \
  frontend/src/components/MfaAdminPanel.test.js frontend/src/config/menu.test.js \
  frontend/src/views/SettingsView.test.js frontend/src/layouts/AppLayout.test.js
git commit -m "feat(ui): halaman dan panel admin MFA ter-scope"
```

---

### Task 6: Aksi admin di panel + modal QR aman

**Files:**
- Modify: `frontend/src/components/MfaAdminPanel.vue`
- Test: `frontend/src/components/MfaAdminPanel.test.js`

**Interfaces:**
- Semua aksi memakai `stepup.require(() => api(...), '<label aksi>')` lalu reload settings.
- Tombol per baris (teks, berlabel):
  - `Nonaktifkan MFA` untuk `mfa_override !== 'disabled'` (kecuali akun sendiri: `:disabled="u.username === auth.user?.user_name"` dengan judul jelas); klik membuka `ConfirmDialog` yang menjelaskan rahasia TOTP/kode pemulihan tetap tersimpan dan aksi tercatat Audit Log; setelah konfirmasi `POST /api/security/mfa/users/<username>/disable`.
  - `Aktifkan MFA` untuk `mfa_override === 'disabled'` → `POST .../enable`.
  - `Lihat QR` hanya bila `mfa_enabled` → `POST .../reveal`; simpan hasil di `qrModal` (memori komponen saja).
  - `Reset` hanya bila `auth.isHoAdmin` (dan `mfa_enabled`), konfirmasi lama, `POST .../reset`.
- Modal QR (`Modal.vue`): judul `QR MFA — <username>`; teks peringatan bahwa kunci manual dapat dipakai menyambungkan perangkat authenticator kedua dan tidak boleh dibagikan; `<img v-if="qrModal.qr" :src="qrModal.qr" alt="QR MFA">`; fallback `QR tidak tersedia — gunakan kunci manual.`; kunci manual `<code>`; tombol `Tutup` memanggil `closeQr()` yang men-set `qrModal=null`. Tidak menulis secret ke storage/URL.
- Pesan sukses/gagal memakai alert terdekat/`mfaMsg`/`mfaErr`; tidak memakai `alert()`/`confirm()` native.

- [ ] **Step 1: Tulis tes yang gagal**

Di `MfaAdminPanel.test.js` (stepup mock `require: (fn) => fn()`):
1. `Nonaktifkan MFA`: klik tombol → dialog konfirmasi teks rahasia tetap tersimpan; sebelum konfirmasi API belum dipanggil; klik `Ya, lanjutkan`/confirm → `POST .../disable`; settings dimuat ulang.
2. `Aktifkan MFA` muncul untuk baris override disabled (bukan `Nonaktifkan MFA`) → `POST .../enable`.
3. `Lihat QR`: klik → `POST .../reveal`; modal memuat `<img>` data-URI dan teks secret; klik `Tutup` → modal & teks secret hilang, `localStorage`/`sessionStorage` tidak memuat secret.
4. `Lihat QR` fallback `qr:''` → teks `QR tidak tersedia — gunakan kunci manual.` dan secret tetap tampil.
5. `Reset` terlihat & berfungsi untuk HO; untuk Admin Cabang tombol `Reset` tidak ada dan `POST reset` tidak pernah dipanggil.
6. Akun sendiri: tombol `Nonaktifkan MFA` disabled.
7. Semua tombol aksi berlabel teks (tidak ada tombol ikon tanpa `aria-label`).

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/components/MfaAdminPanel.test.js`
Expected: FAIL pada aksi/modal.

- [ ] **Step 3: Implementasikan**

Tambahkan state `qrModal`, `confirmRef`, `ask`, handler `disableUser`, `enableUser`, `revealUser`, `resetUser`, `closeQr`; pasang `<ConfirmDialog ref="confirmRef" />` dan modal QR di root komponen; pasang tombol di slot `#cell-actions` `DataTable`. Pastikan `closeQr` dipanggil juga saat modal ditutup lewat `@close`. Gunakan `Icon name="shield|key|...` yang sudah ada dan `Icon name="download"` dsb. bila perlu; tidak ada emoji.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/components/MfaAdminPanel.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/MfaAdminPanel.vue frontend/src/components/MfaAdminPanel.test.js
git commit -m "feat(ui): aksi admin MFA dan modal QR perangkat kedua"
```

---

### Task 7: Banner user target + reaktivasi/daftar ulang di Profil Saya

**Files:**
- Modify: `frontend/src/layouts/AppLayout.vue`
- Modify: `frontend/src/views/ProfileView.vue`
- Test: `frontend/src/layouts/AppLayout.test.js`, `frontend/src/views/ProfileView.test.js`

**Interfaces:**
- `AppLayout.vue`: banner di dalam `<main class="content">` setelah elemen pembuka, sebelum banner konteks cabang:
```html
<div v-if="auth.user?.mfa_disabled_by_admin" class="alert alert-warning mfa-admin-banner" role="status">
  <Icon name="alert-triangle" :size="16" />
  <span v-if="auth.user?.mfa_enrolled">
    MFA dinonaktifkan oleh Admin. <router-link to="/profile">Aktifkan kembali di Profil Saya</router-link>.
  </span>
  <span v-else>
    Kewajiban MFA dinonaktifkan oleh Admin. <router-link to="/profile">Daftarkan MFA di Profil Saya</router-link> untuk mengaktifkannya.
  </span>
</div>
```
  Banner tidak punya tombol tutup; hilang hanya saat `auth.user.mfa_disabled_by_admin` false setelah refresh auth.
- `ProfileView.vue`:
  - Status badge: bila `mfa.override === 'disabled'` label `Dinonaktifkan Admin` (tone warning/danger); selain itu `Aktif`/`Nonaktif` lama.
  - Tampilkan info `Oleh Admin` (`disabled_by`) dan `Sejak` (`disabled_at`) bila ada.
  - Bila `override === 'disabled'`: sembunyikan `Ganti perangkat` dan `Nonaktifkan MFA`; sembunyikan pula tombol `Buat ulang kode` (tampilkan catatan MFA dikelola Admin).
    - `mfa.enabled` true → tombol `Aktifkan kembali MFA`; klik buka modal tipe `reenable` (input 6 digit + tombol `Aktifkan Kembali MFA`) → `stepup.require(() => api('/api/auth/mfa/reenable', { method:'POST', body:{ code } }), 'Aktifkan kembali MFA')`; sukses tutup modal, pesan, `loadMfa()`, `await auth.bootstrap?.()`.
    - `mfa.enabled` false → tombol `Daftarkan MFA` memakai alur `openEnableMfa()`/`confirmEnableMfa()` yang ada (QR + kode 6 digit, step-up PIN); setelah `setup/confirm` sukses panggil `await auth.bootstrap?.()`.
  - `loadMfa()` reset `mfaErr` sebelum fetch.
  - Tidak ada perubahan pada alur normal (rotate/disable/regenerate/recovery codes).

- [ ] **Step 1: Tulis/perbarui tes yang gagal**

`AppLayout.test.js`:
- Perluas helper `mountLayout` menerima `userExtra` untuk `auth.user`.
- Tes: `mfa_disabled_by_admin:true, mfa_enrolled:true` → teks `MFA dinonaktifkan oleh Admin.` dan link ke `/profile`; `mfa_enrolled:false` → `Kewajiban MFA dinonaktifkan oleh Admin.` + `Daftarkan MFA`; flag false → banner tidak ada; tidak ada tombol tutup.
`ProfileView.test.js`:
- Perbarui mock status default dengan `override:'inherit', disabled_by_admin:false, disabled_by:null, disabled_at:null`; tambah `authMock.bootstrap = vi.fn(() => Promise.resolve())`.
- Tes status disabled+enabled: label `Dinonaktifkan Admin`, tombol `Ganti perangkat`/`Nonaktifkan MFA` tidak ada, tombol `Aktifkan kembali MFA` ada; klik → modal, input 6 digit, klik tombol → `POST /api/auth/mfa/reenable` body `{code}`; `loadMfa` dipanggil ulang; `authMock.bootstrap` dipanggil.
- Tes disabled + belum terdaftar: tombol `Daftarkan MFA`; klik → `setup/start`; isi kode → `setup/confirm`; `bootstrap` dipanggil.
- Tes tidak menampilkan tombol `Buat ulang kode` saat override disabled.
- Pertahankan semua tes lama.

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `cd frontend && npx vitest run src/layouts/AppLayout.test.js src/views/ProfileView.test.js`
Expected: FAIL pada banner/status/tombol baru.

- [ ] **Step 3: Implementasikan**

Edit `AppLayout.vue` (template + CSS minor bila perlu, pakai `.alert`) dan `ProfileView.vue` (state modal `reenable`, handler `openReenableMfa`, `submitReenableMfa`, guard tampilan override, bootstrap refresh). Pastikan modal memakai `mfaErr` yang sama dan code input memakai `mfaCodeInput`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `cd frontend && npx vitest run src/layouts/AppLayout.test.js src/views/ProfileView.test.js`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/layouts/AppLayout.vue frontend/src/views/ProfileView.vue \
  frontend/src/layouts/AppLayout.test.js frontend/src/views/ProfileView.test.js
git commit -m "feat(ui): penanda MFA dinonaktifkan admin dan reaktivasi di Profil Saya"
```

---

### Task 8: Dokumentasi + gerbang verifikasi lengkap

**Files:**
- Modify: `docs/internal/PANDUAN_MFA_USER.md`
- Modify: `docs/superpowers/specs/2026-12-17-mfa-per-user-admin-design.md` (status → disetujui/diimplementasikan)

**Interfaces:** tidak ada API baru.

- [ ] **Step 1: Perbarui dokumentasi**

Di `docs/internal/PANDUAN_MFA_USER.md` tambah bagian singkat:
- Admin Pusat/Cabang dapat menonaktifkan kewajiban MFA per user; rahasia TOTP & kode pemulihan tetap tersimpan.
- User melihat banner dan status `Dinonaktifkan Admin` di Profil Saya.
- User terdaftar mengaktifkan kembali dengan PIN ulang + kode authenticator; user belum terdaftar mendaftar authenticator baru (QR + kode).
- Admin dapat menampilkan QR/kunci manual dari rahasia aktif untuk menambahkan perangkat kedua; jangan bagikan kunci ke pihak lain.
- Admin Cabang hanya untuk user non-admin di cabangnya; reset MFA tetap Admin Pusat.

- [ ] **Step 2: Jalankan seluruh tes backend relevan**

Run: `python3 -m pytest tests/test_mfa.py tests/test_mfa_spa_flags.py tests/test_admin_scope.py tests/test_admin_system_guards.py -q`
Expected: PASS.

Run: `python3 -m pytest -q`
Expected: PASS seluruh suite backend (tidak ada regresi di luar MFA).

- [ ] **Step 3: Jalankan seluruh tes frontend + lint + build**

Run: `cd frontend && npx vitest run`
Expected: PASS seluruh suite.

Run: `cd frontend && npm run lint`
Expected: PASS (atau tidak ada error baru; jika baseline lint sudah berisik, bandingkan hanya berkas yang diubah).

Run: `cd frontend && npm run build`
Expected: build sukses tanpa error.

- [ ] **Step 4: Uji manual staging (setelah deploy staging)**

Checklist:
1. Admin Pusat dan Admin Cabang menonaktifkan MFA satu user cabang terdaftar dan satu user belum terdaftar; DB menunjukkan `mfa_override='disabled'`, `mfa_secret` & recovery codes user terdaftar tidak berubah.
2. User terdaftar melihat banner varian terdaftar, status `Dinonaktifkan Admin`, dan berhasil reaktivasi dengan PIN ulang + kode authenticator; banner hilang setelah reload.
3. User belum terdaftar melihat banner varian belum terdaftar dan berhasil mendaftar MFA dari Profil; override kembali `inherit`.
4. Admin melihat QR/kunci manual user terdaftar; modal ditutup tidak menyisakan secret di storage.
5. Admin Cabang ditolak untuk user admin/cabang lain; tidak melihat kontrol kebijakan global/Reset; `PUT settings` dan Reset tetap 403.
6. Audit Log mencatat `mfa_user_disable`, `mfa_user_enable`, `mfa_secret_reveal`, `mfa_reenable`/`mfa_enroll` tanpa rahasia/kode.
7. Kill switch global `off` menyembunyikan banner tetapi override tetap tersimpan.
Catat hasil di ledger/catatan staging yang dipakai repo; jangan menyentuh DB produksi.

- [ ] **Step 5: Commit**

```bash
git add docs/internal/PANDUAN_MFA_USER.md docs/superpowers/specs/2026-12-17-mfa-per-user-admin-design.md
git commit -m "docs(mfa): panduan kontrol MFA per-user dan status desain"
```
