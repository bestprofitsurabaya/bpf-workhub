# MFA per-user oleh Admin Cabang & Pusat, penanda nonaktif, dan tampilan QR (desain)

Tanggal: 17 Desember 2026
Status: disetujui & diimplementasikan
Cakupan: kontrol MFA per user, penanda/nonaktif, reaktivasi mandiri, tampilan QR aktif

## 1. Tujuan & konteks

Saat ini MFA hanya diatur global:

- `system_config` menyimpan `mfa_policy` (`off` / `optional` / `required_roles`),
  `mfa_required_roles`, `mfa_grace_days`, dan `mfa_enforced_at`.
- `users.mfa_enabled` + `users.mfa_secret` adalah status **pendaftaran** TOTP,
  bukan saklar kebijakan per user.
- Panel MFA (`/system?tab=mfa`) dan reset hanya untuk Admin Pusat
  (`is_ho_admin()`), sementara Admin Cabang tidak bisa membuka menu `/system`.

Yang dibutuhkan pengguna:

1. Admin Pusat dan Admin Cabang dapat **menonaktifkan kewajiban MFA per user
   target** tanpa menghapus pendaftaran TOTP.
2. User target melihat **penanda khusus** bahwa MFA-nya dinonaktifkan dan dapat
   **mengaktifkan kembali sendiri** dengan PIN ulang + kode 6 digit dari
   aplikasi authenticator.
3. Admin dapat **mengaktifkan MFA per user target** kembali.
4. Admin dapat **melihat QR/kunci manual TOTP yang aktif** untuk user target,
   agar dapat dibagikan lewat jalur lain (mis. user memakai dua perangkat).
5. Admin Cabang hanya berwenang atas **user non-admin di cabangnya sendiri**;
   Admin Pusat atas semua user.

## 2. Semantik yang disepakati

| Aksi | Efek data |
|---|---|
| Admin menonaktifkan MFA user | `users.mfa_override = 'disabled'`; dapat untuk user terdaftar maupun belum terdaftar. Rahasia TOTP, `mfa_enabled`, `mfa_enrolled_at`, kode pemulihan (bila sudah ada) tetap utuh. User tidak dimintai MFA saat login. |
| Admin mengaktifkan MFA user | `users.mfa_override = 'required'`; user wajib MFA. Bila belum punya rahasia TOTP, ia wajib mendaftar saat login berikutnya. |
| User terdaftar mengaktifkan kembali MFA yang dinonaktifkan Admin | Wajib step-up PIN + kode 6 digit dari authenticator yang sudah terdaftar. Bila valid: `mfa_override = 'inherit'` (ikut kebijakan global lagi; karena sudah terdaftar maka MFA kembali diminta). |
| User belum terdaftar mengaktifkan MFA yang dinonaktifkan Admin | Dari Profil Saya: step-up PIN + pendaftaran authenticator baru (QR + konfirmasi kode 6 digit). Bila valid: `mfa_override = 'inherit'`; karena sekarang terdaftar, MFA aktif. |
| Admin melihat QR/TOTP aktif | Hanya untuk user yang sudah terdaftar (`mfa_enabled` + `mfa_secret` ada). Menampilkan QR, `otpauth://`, dan kunci manual dari rahasia yang sama; **tidak** merotasi rahasia. |
| Admin reset MFA (HO-only, perilaku lama) | Tetap menghapus rahasia + kode pemulihan; sekaligus mengembalikan `mfa_override = 'inherit'`. |

Kill switch global `mfa_policy = off` tetap menang atas semua override:
tidak ada user yang dimintai MFA saat kebijakan global `off`.

## 3. Non-goal & anti-goal

Non-goal:

- Tidak menampilkan kode 6 digit yang sedang berjalan; yang ditampilkan hanya QR
  + kunci manual untuk mendaftarkan perangkat kedua.
- Tidak ada notifikasi eksternal (email/SMS/WhatsApp); penanda berupa banner
  dalam aplikasi + status di Profil Saya + badge di panel admin.
- Tidak mengubah parameter TOTP (SHA1/6 digit/30 detik), format enkripsi
  rahasia, atau format kode pemulihan.
- Tidak memberi Admin Cabang hak reset MFA destruktif atau mengubah kebijakan
  global.
- Tidak menambah dependensi npm/Python baru.

Anti-goal:

- Rahasia TOTP tidak boleh masuk `activity_logs`, log server, localStorage,
  sessionStorage, atau state yang bertahan setelah modal ditutup.
- Admin Cabang tidak boleh melihat/mengubah user cabang lain atau akun
  ber-role `admin`.
- Menonaktifkan MFA tidak boleh menghapus rahasia TOTP/kode pemulihan.
- Override per-user tidak boleh membypass kill switch global `off`.
- Admin tidak bisa menonaktifkan MFA akunnya sendiri lewat aksi admin.

## 4. Pendekatan yang dipertimbangkan

1. **Kolom override di `users` (dipilih).** Tambah `mfa_override`,
   `mfa_override_at`, `mfa_override_by`. `requirement_for_user()` membaca kolom
   ini dengan urutan prioritas yang jelas. Sederhana, bisa di-query per baris,
   mudah diaudit, dan tidak mengubah arti `mfa_enabled`.
2. **Daftar pengecualian di `system_config` (ditolak).** Menyimpan JSON user
   yang dikecualikan/diwajibkan tidak punya integritas relasional, sulit
   difilter per cabang, dan rawan bentrok saat update bersamaan.
3. **Tabel `mfa_enrollments` terpisah (ditolak).** Migrasi lebih besar untuk
   fitur yang tidak mengganti model pendaftaran yang sudah ada.
4. **QR reveal dari rahasia aktif (dipilih) vs QR pendaftaran ulang (ditolak).**
   Pendaftaran ulang akan merotasi rahasia dan mematikan perangkat lama;
   permintaan pengguna adalah menambah perangkat kedua dari rahasia yang sama.
   Alur "setujui perangkat baru dari perangkat lama" lebih aman tetapi tidak
   memenuhi kebutuhan admin membagikan QR.

## 5. Rancangan teknis

### 5.1 Skema data

Di `modules/mfa_schema.py` (idempoten, dijalankan startup):

```sql
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_override VARCHAR(16) NOT NULL DEFAULT 'inherit';
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_override_at DATETIME NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_override_by VARCHAR(100) NULL;
```

Nilai `mfa_override`: `inherit` | `required` | `disabled`.

- Baris lama otomatis `inherit`.
- `mfa_override_at` / `mfa_override_by` diisi saat aksi admin; dikosongkan saat
  override kembali `inherit` (reaktivasi mandiri/reset).

### 5.2 Aturan efektif `requirement_for_user(user, policy)`

Urutan evaluasi:

1. `policy == 'off'` → tidak required (kill switch menang).
2. `mfa_override == 'disabled'` → tidak required, walaupun sudah terdaftar
   atau role-nya wajib.
3. `mfa_override == 'required'`:
   - sudah terdaftar (`mfa_enabled` + `mfa_secret`) → `required=True`,
     `mode='verify'`;
   - belum terdaftar → `required=True`, `mode='enroll'` (tanpa masa tenggang).
4. `mfa_override == 'inherit'` → perilaku lama dipertahankan: sudah terdaftar
   selalu verify; `optional` boleh daftar sendiri; role wajib mengikuti
   tenggang lalu enroll.

Status pendaftaran (`mfa_enabled`) tetap terpisah dari kebijakan. Jika
pembacaan kebijakan gagal (`ok=False`), fallback lama tetap berlaku, dengan
`disabled` tetap mengecualikan dan `required` tetap mewajibkan verifikasi user
yang sudah terdaftar.

Aturan self-service mengikuti override:

- `mfa_override='required'` → `POST /api/auth/mfa/disable` ditolak 403; field
  status `required_for_me` mengikuti requirement efektif dan `can_disable`
  bernilai false.
- `mfa_override='disabled'` + sudah terdaftar → hanya jalur reaktivasi
  (`/api/auth/mfa/reenable` dengan kode authenticator). `disable` ditolak agar
  rahasia tidak terhapus saat dinonaktifkan Admin; rotasi
  (`/api/auth/mfa/setup/start`) ditolak 409 `MFA_DISABLED_BY_ADMIN`.
- `mfa_override='disabled'` + belum terdaftar → pendaftaran baru dari Profil
  (`/api/auth/mfa/setup/start` lalu `setup/confirm` dengan kode 6 digit dari
  authenticator baru) diizinkan; saat konfirmasi sukses, `mfa_override` menjadi
  `inherit` dan `override_at/by` dikosongkan.
- `mfa_override='inherit'` → perilaku self-service lama.

`GET /api/auth/mfa/status` mengembalikan `override` (nilai mentah), `enabled`,
`enrolled_at`, `required_for_me`, `can_disable`, `disabled_by_admin`,
`disabled_by`, `disabled_at`. `disabled_by_admin` bernilai true hanya bila
`mfa_override='disabled'` **dan** `mfa_policy != 'off'` (penanda efektif; saat
kill switch global `off`, banner tidak tampil).

### 5.3 Otorisasi & scope

- `is_ho_admin()` → target semua user (termasuk akun admin lain), kecuali
  aturan larangan menonaktifkan akun sendiri.
- Admin Cabang → target hanya user dengan `role != 'admin'` dan `branch_code`
  termasuk `admin_branches()` (memakai `admin_scope` yang sudah ada).
- Target di luar scope / akun admin bagi Admin Cabang → **403** dengan pesan
  yang tidak membocorkan detail user.
- Aksi admin yang sensitif wajib `@stepup_required`; semua aksi tercatat di
  `activity_logs`.
- `PUT /api/security/mfa/settings`, ubah kebijakan global, dan
  `POST /api/security/mfa/users/<username>/reset` tetap **HO-only**.
- Admin tidak dapat menonaktifkan MFA akun yang sedang dipakainya sendiri
  (`username == session.user_name` → 403).

### 5.4 Endpoint

| Metode & path | Akses | Perilaku |
|---|---|---|
| `GET /api/security/mfa/settings` | admin (HO & cabang) | HO: data lama + field override per user. Admin cabang: hanya user non-admin di cabangnya; `roles`, `stats` dihitung dari user dalam scope; `last_change=null`; kebijakan global dikembalikan read-only untuk ditampilkan. |
| `PUT /api/security/mfa/settings` | HO-only | Tetap seperti sekarang; mengubah kebijakan global. |
| `POST /api/security/mfa/users/<username>/disable` | admin sesuai scope, step-up | Untuk user terdaftar maupun belum terdaftar. Set `mfa_override='disabled'`, `mfa_override_at=NOW()`, `mfa_override_by=<admin>`; rahasia & kode pemulihan tidak disentuh. Audit `mfa_user_disable`. |
| `POST /api/security/mfa/users/<username>/enable` | admin sesuai scope, step-up | Set `mfa_override='required'`, isi `at/by`. Audit `mfa_user_enable`. |
| `POST /api/security/mfa/users/<username>/reveal` | admin sesuai scope, step-up | Hanya bila user terdaftar; dekripsi `mfa_secret`, bangun `otpauth_uri(username)`, kembalikan `{qr, secret, otpauth_uri, account, issuer}`. Respons `Cache-Control: no-store`. Audit `mfa_secret_reveal` tanpa secret. |
| `POST /api/security/mfa/users/<username>/reset` | HO-only, step-up | Perilaku lama + set `mfa_override='inherit'`, kosongkan `at/by`. |
| `POST /api/auth/mfa/reenable` | login + step-up | Hanya bila `mfa_override='disabled'` dan user terdaftar. Wajib `code` 6 digit; verifikasi dengan `match_step(..., last_step)` + update atomik `mfa_last_step` (anti-replay), rate limit MFA. Set `mfa_override='inherit'`, kosongkan `at/by`. Audit `mfa_reenable`. |
| `POST /api/auth/mfa/setup/confirm` (perilaku lama + cabang baru) | login + step-up | Bila `mfa_override='disabled'` dan user belum terdaftar, pendaftaran baru yang berhasil sekaligus mengembalikan override ke `inherit` dan mengosongkan `at/by`; audit `mfa_enroll`. |

Respons error memakai pola JSON `{status:'error', msg}` yang sudah ada; kode
error khusus: `MFA_NOT_ENROLLED`, `MFA_NOT_DISABLED`, `MFA_INVALID`,
`MFA_DISABLED_BY_ADMIN`, `MFA_REQUIRED_BY_ADMIN`.

`GET /api/auth/me`, payload login sukses, dan `_login_payload` menambahkan
`mfa_disabled_by_admin` pada objek `user` (dihitung dengan aturan yang sama
seperti status: override `disabled` dan kebijakan global bukan `off`) agar SPA
bisa menampilkan penanda tanpa panggilan tambahan. Sertakan juga `mfa_override`
bila diperlukan untuk membedakan user terdaftar/belum pada banner.

### 5.5 UI

- **Menu & halaman admin:** tambah menu **MFA** (`/security/mfa`, ikon
  `shield`, roles `['admin']`) di grup Administrasi, terlihat untuk Admin Pusat
  dan Admin Cabang. Ekstrak panel MFA dari `SettingsView.vue` menjadi komponen
  yang dipakai halaman baru (dan tetap tersedia dari `/system?tab=mfa` untuk
  HO). Halaman `/system` tetap `hoAdminOnly`.
- **Panel admin (HO):** kontrol kebijakan global, daftar user semua cabang,
  kolom status efektif dengan label: `Aktif`, `Belum aktif`,
  `Wajib (Admin)`, `Dinonaktifkan Admin`, dan `Dinonaktifkan Admin — belum
  terdaftar`, plus waktu/oleh admin.
- **Panel admin (Admin Cabang):** tanpa kontrol kebijakan global; hanya daftar
  user non-admin di cabangnya; aksi yang sama sesuai scope.
- **Aksi per baris (tombol teks, bukan ikon tanpa label):**
  - `Nonaktifkan MFA` → tersedia untuk user terdaftar maupun belum terdaftar;
    ConfirmDialog menjelaskan rahasia TOTP tetap tersimpan (bila ada) dan
    tanggung jawab admin tercatat di Audit Log; step-up PIN bila diperlukan.
  - `Aktifkan MFA` → untuk user ber-override `disabled`; set `required`.
  - `Lihat QR` → hanya bila sudah terdaftar; step-up PIN; modal menampilkan QR
    (`<img>` data-URI), kunci manual, peringatan bahwa kunci ini bisa dipakai
    menyambungkan perangkat kedua, tombol `Tutup`. Data rahasia hanya di memori
    komponen dan hilang saat modal ditutup.
  - `Reset` tetap hanya untuk HO.
- **Penanda user target:** banner persisten di `AppLayout` selama
  `mfa_disabled_by_admin` bernilai benar, dengan dua varian:
  - sudah terdaftar: “MFA dinonaktifkan oleh Admin. Aktifkan kembali di Profil
    Saya.”
  - belum terdaftar: “Kewajiban MFA dinonaktifkan oleh Admin. Daftarkan MFA di
    Profil Saya untuk mengaktifkannya.”
  Keduanya bertautan ke `/profile` dan tidak dapat ditutup selama override
  masih `disabled` (kecuali kebijakan global `off` → banner tidak tampil).
- **Profil Saya:** kartu MFA menampilkan status `Dinonaktifkan Admin`
  (termasuk waktu/oleh bila ada).
  - User terdaftar: tombol `Aktifkan kembali MFA` membuka modal kode 6 digit
    authenticator; pengiriman memakai `stepup.require(...)` + `/api/auth/mfa/reenable`.
  - User belum terdaftar: tombol `Daftarkan MFA` membuka alur pendaftaran
    authenticator (QR + kunci manual + kode 6 digit) yang sudah ada, memakai
    step-up PIN; konfirmasi sukses mengaktifkan MFA dan menghapus override.
  Sukses → status kembali aktif, banner hilang setelah muat ulang data auth.
  Saat override `disabled`, tombol nonaktifkan mandiri dan rotasi perangkat
  tidak ditampilkan/ditolak.
- Semua teks berlabel jelas, atribut `aria-label` pada tombol ikon, fokus
  modal terkelola oleh `Modal.vue`, tanpa emoji sebagai ikon, dan tetap rapi
  di 1440/768/390 px serta dark mode.

### 5.6 Audit log

Aksi baru: `mfa_user_disable`, `mfa_user_enable`, `mfa_secret_reveal`,
`mfa_reenable`. Data audit memuat target username, aktor, role, dan (bila
relevan) status; **tidak pernah** memuat rahasia TOTP, QR, atau kode. Pendaftaran
baru user yang sebelumnya dinonaktifkan Admin dicatat lewat `mfa_enroll` dengan
penanda `after_admin_disable: true`. Karena admin bertanggung jawab atas
pengecualian, aksi `mfa_user_disable` mencatat aktor admin dan target secara
lengkap.

### 5.7 Kriteria selesai & tes

Backend (perluas `tests/test_mfa.py`):

- `requirement_for_user`: `disabled` melepas kewajiban meski terdaftar/role
  wajib; `required` mewajibkan verify/enroll meski role tidak wajib atau
  kebijakan `optional`; `off` menang atas override; `inherit` tidak berubah.
- `disable`/`enable`: scope Admin Cabang (non-admin cabang sendiri), penolakan
  admin/cabang lain, larangan self-disable, step-up 428, data rahasia utuh,
  boleh untuk user belum terdaftar, audit benar.
- Self-service: override `required` memblokir `/api/auth/mfa/disable`; override
  `disabled` + terdaftar memblokir `disable` dan rotasi, mengizinkan
  `reenable`; override `disabled` + belum terdaftar mengizinkan
  `setup/start`/`setup/confirm` dan mengembalikan override ke `inherit`;
  `required_for_me`/`can_disable` konsisten.
- `reveal`: mengembalikan QR + secret untuk user terdaftar; 400 bila belum
  terdaftar; 403 di luar scope; step-up; secret tidak muncul di audit.
- `reenable`: hanya saat override `disabled`; PIN/step-up + kode valid; kode
  salah ditolak; anti-replay `mfa_last_step`; sukses mengembalikan override ke
  `inherit`; audit.
- `GET settings`: Admin Cabang hanya menerima user non-admin cabangnya;
  `roles`/`stats` ter-scope; `last_change` null; `PUT` tetap 403 untuk Admin
  Cabang (tes lama `GET 403` disesuaikan menjadi `GET 200 ter-scope`).
- `mfa_disabled_by_admin` false saat kebijakan global `off`; override tetap
  tersimpan di DB/panel admin.
- Skema menambah kolom secara idempoten.

Frontend (Vitest):

- Banner muncul/hilang sesuai status (dua varian terdaftar/belum; tersembunyi
  saat global `off`); Profil Saya menampilkan status dan alur reaktivasi
  (kode 6 digit + step-up) maupun pendaftaran baru untuk user belum terdaftar.
- Halaman admin: menu terlihat untuk kedua jenis admin; Admin Cabang tidak
  melihat kontrol kebijakan global/daftar lintas cabang; label status kelima
  keadaan tampil benar; tombol aksi berlabel dan `aria-label` benar; modal QR
  tidak menyimpan rahasia setelah ditutup.
- Tes menu/akses yang ada diperbarui bila perlu.

Manual staging setelah implementasi: admin HO dan admin cabang menonaktifkan
satu user cabang terdaftar dan satu user belum terdaftar; user terdaftar
melihat banner dan berhasil reaktivasi dengan PIN + kode; user belum terdaftar
mendaftar MFA dari Profil; admin melihat QR user terdaftar; user cabang
lain/admin lain ditolak; semua tercatat di DB/audit.

## 6. Yang diserahkan ke builder

- Penamaan komponen hasil ekstraksi panel MFA dan lokasi persis menu MFA.
- Susunan visual modal QR dan teks peringatan (tetap memakai token desain
  yang ada, tanpa komponen/dependensi baru).
- Detail pesan error yang ramah pengguna selama kode error dan status HTTP
  sesuai tabel.
- Penanganan QR gagal dibuat (`segno` tidak tersedia) → tampilkan pesan dan
  kunci manual tetap tersedia.
