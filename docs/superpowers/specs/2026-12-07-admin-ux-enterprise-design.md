# Desain — Administrasi WorkHub yang Tidak Membingungkan & Layak Enterprise

**Status:** Draf untuk persetujuan  
**Tanggal:** 7 Desember 2026  
**Ruang lingkup:** UI/UX administrasi (HO & cabang), tata kelola akses, dan bukti audit  
**Bukan ruang lingkup:** penulisan ulang backend, perubahan model peran, migrasi database

---

## 1. Mengapa

WorkHub sudah punya banyak kemampuan administratif, tetapi belum tersusun sebagai
produk administrasi yang utuh. Admin Pusat dan admin cabang memakai shell yang sama,
sementara tugas harian, konfigurasi operasional, kebijakan keamanan, dan status teknis
bercampur dalam satu halaman. Akibatnya:

- admin baru harus menebak di mana sebuah pengaturan berada;
- admin cabang melihat/mencari hal yang bukan kewenangannya;
- bukti tata kelola (siapa boleh apa, kapan terakhir direview, di mana auditnya)
  tersebar dan sulit ditunjukkan saat review manajemen/audit.

Dua hasil yang sama pentingnya:

1. **Tidak salah menu** — admin cabang maupun HO dapat menyelesaikan tugas harian
   dengan jelas, cepat, dan tanpa bantuan.
2. **Bukti enterprise** — ada tampilan konsisten, matriks akses, pusat audit, dan
   jejak review yang bisa ditunjukkan ke manajemen/auditor.

Keduanya dikerjakan bertahap; alur kerja dulu, lalu tata kelola.

---

## 2. Kondisi Saat Ini (bukti)

| Area | Kondisi | Dampak |
|---|---|---|
| Sidebar | `MENU_GROUPS` sudah berkelompok, ada badge antrean, pencarian Ctrl+K, breadcrumb | Fondasi baik; label dan konteks peran belum konsisten |
| Dashboard admin | Sudah ada “Perlu Tindakan Hari Ini”, ringkasan cabang, antrean | Belum menjadi beranda tugas administrasi |
| Pengaturan | `SettingsView.vue` ±1.300 baris, 11 seksi: Data Master, Air Minum, Voucher, Sheet, Realtime, Cabang, ISO, MFA, Deploy, Branding, Demo | Pencampuran operasional vs sistem; sumber kebingungan utama |
| Manajemen User | Statistik, filter, paginasi, bulk action, modal | Sudah cukup kuat; perlu konsistensi visual/bahasa |
| Access Review | Ringkasan akun, status basi/belum login, export CSV, review triwulanan | Sudah ada bukti audit dasar; belum terhubung ke matriks izin |
| Audit Log | Halaman log tersedia | Belum menjadi “pusat audit” dengan filter/ekspor yang jelas |
| Konteks peran | `auth.isHoAdmin` dipakai untuk menyembunyikan sebagian menu | Perbedaan HO vs cabang tidak terlihat oleh pengguna |
| Label internal | Badge versi `v2.112.0`, emoji di judul, istilah teknis | Mengurangi kesan produk produksi |

---

## 3. Tujuan & Ukuran Keberhasilan

### Tujuan

- **G1 — Kejelasan tugas:** admin dapat menemukan dan menyelesaikan 5 tugas inti
  tanpa bertanya.
- **G2 — Konteks kewenangan:** HO vs cabang terlihat jelas di setiap layar admin.
- **G3 — Pemisahan informasi:** operasional, keamanan, dan teknis tidak lagi satu halaman.
- **G4 — Konsistensi:** header, tabel, filter, status, form, empty/error state seragam.
- **G5 — Bukti tata kelola:** matriks akses, audit center, dan review akses dapat
  ditunjukkan/diekspor.
- **G6 — Keamanan tidak turun:** isolasi cabang dan pembatasan HO tetap terjaga.

### Ukuran

- Uji kegunaan 5 tugas dengan 2–3 admin: **≥90% berhasil tanpa bantuan**.
- Waktu penyelesaian tugas inti turun **≥30%** dibanding baseline.
- **0** rute admin yang rusak/404 setelah pemisahan Pengaturan.
- **100%** menu admin tercakup tes visibilitas per peran (HO, cabang, IT).
- Audit event dapat ditemukan <30 detik dan diekspor 1 klik.
- Tidak ada regresi izin: seluruh tes `is_ho_admin`/branch scope tetap hijau.

---

## 4. Non-Goals

- Bukan rebranding visual menyeluruh atau penggantian Vue.
- Tidak mengubah definisi peran, model login, atau skema database.
- Tidak menambah mesin otorisasi kedua; backend tetap sumber kebenaran.
- Tidak menghapus rute lama; bookmark lama dipertahankan lewat redirect/alias.
- Tidak mendesain ulang alur role non-admin (driver, OB, finance, dll).
- Tidak memindahkan data produksi atau melakukan migrasi besar.

---

## 5. Batasan

- Isolasi cabang (`is_ho_admin`, `admin_all_branches`, `branch_code`) tidak boleh melemah.
- Tidak ada kredensial/rahasia di UI, log, atau dokumen.
- Setiap fase harus lulus tes backend/frontend sebelum deploy.
- Deploy mengikuti alur yang ada: bump versi 7 titik + DB, build image, recreate,
  health check, stamp check.
- Perubahan UI tidak boleh mengubah data user kecuali aksi eksplisit yang sudah ada
  (mis. nonaktifkan akun di Access Review, dengan konfirmasi).
- Jika suatu fase memerlukan perubahan backend, perubahan harus kecil, read-only bila
  memungkinkan, dan melalui TDD.

---

## 6. Pendekatan yang Dipertimbangkan

| Pendekatan | Isi | Trade-off | Keputusan |
|---|---|---|---|
| **A. Rapikan informasi & bahasa** | Banner konteks, beranda tugas, penamaan menu, pemisahan Pengaturan, standar header | Risiko rendah, cepat, tidak menambah backend | **Dipilih lebih dulu** |
| **B. Design system + admin console** | Komponen standar, migrasi layar utama, matriks akses, pusat audit | Dampak besar, butuh disiplin migrasi | **Dipilih setelah A** |
| **C. Portal admin terpisah** | Shell admin baru, saved views, alur bulk | Biaya/risiko regresi tinggi | Tidak dipilih sekarang |

Alasannya: masalah utama adalah kejelasan informasi dan bukti tata kelola, bukan
kekurangan shell. A memperbaiki akar kebingungan dengan biaya kecil; B membangun
fondasi jangka panjang tanpa big-bang.

---

## 7. Desain Bertahap

### Fase 0 — Baseline & jaring aman (1–2 hari)

**Tujuan:** mengetahui kondisi awal dan memasang tes yang mencegah regresi.

- Inventaris rute/menu/seksi Pengaturan per peran: HO, admin cabang, IT.
- Tambah tes visibilitas menu dan rute admin (HO vs cabang).
- Tetapkan 5 tugas uji:
  1. Membuat akun user baru.
  2. Mereset PIN user.
  3. Menemukan dan menyelesaikan review akses.
  4. Menemukan satu event audit tertentu.
  5. Mengubah satu pengaturan operasional (mis. harga BBM/air).
- Siapkan skrip uji kegunaan singkat (30 menit, 2–3 admin).
- Tidak ada perubahan yang terlihat pengguna.

**Gerbang:** baseline tercatat; tes visibilitas hijau.

---

### Fase 1 — “Tidak salah menu” (1 minggu)

**Tujuan:** memberi konteks dan jalur tugas tanpa mengubah rute besar.

- **Banner konteks peran** di shell admin (menggantikan/menyatukan banner yang ada):
  - Admin Pusat tanpa konteks cabang: “Admin Pusat — akses semua cabang”;
  - Admin Pusat yang sedang membuka cabang: pertahankan peringatan yang sudah ada
    (“sedang melihat Cabang X — aksi tercatat atas nama cabang tersebut”);
  - Admin Cabang: “Admin Cabang SBY — hanya data cabang ini”.
  - Satu komponen banner dengan prioritas di atas; jangan menampilkan dua banner
    yang saling bertentangan.
  - Tautan bantuan singkat “Apa bedanya?” ke Help Center.
- **Beranda tugas admin** di `/dashboard`:
  - kartu tindakan yang sudah ada dipertahankan;
  - tambah kartu administrasi: Kelola User, Reset PIN, Review Akses, Audit Log,
    Pengaturan;
  - kartu lintas cabang hanya muncul untuk HO.
- **Penamaan menu berbasis tugas:**
  - “Kendaraan & Pengaturan” → “Data Master & Kendaraan”;
  - “Access Review” → “Review Akses”;
  - “Audit Log” tetap, dengan subtitle “Jejak aktivitas & bukti audit”.
- **Hilangkan label internal** (`v2.x`) dari panel operasional; versi hanya di
  area Sistem/Tentang.
- **Standarkan header**: judul + satu kalimat tujuan + badge lingkup (HO/cabang)
  bila relevan.

**Tes:** AppLayout per peran, banner, kartu dashboard, tidak ada rute berubah.

**Rollback:** frontend-only; revert commit + rebuild.

---

### Fase 2 — Pisahkan Pengaturan (1–2 minggu)

**Tujuan:** memisahkan pekerjaan harian dari kebijakan/teknis.

- **`/settings` — Operasional**
  - Data Master (driver, kendaraan, tipe BBM)
  - Air Minum
  - Voucher Rekanan
  - Sumber Sheet & Realtime
  - Cabang & Nomor Dokumen
  - Identitas/Branding
- **`/system` — Sistem & Tata Kelola** (HO; IT read-only bila disetujui)
  - MFA & kebijakan keamanan
  - Status Deploy & versi
  - Retensi & Arsip Dokumen
  - Verifikasi & Registri Dokumen
  - Data Demo (dipindah dari “Lainnya”)
- **Navigasi dalam halaman:** tab/seksi dengan URL yang bisa di-bookmark
  (`/settings?tab=air`, `/system?tab=mfa`), bukan hash scroll saja.
- **Redirect/alias** untuk bookmark lama; tidak ada 404.
- **Gerbang akses:** rute `/system` memakai `hoAdminOnly`; audit semua endpoint
  yang dipanggil panel sistem — bila ada yang belum HO-only, tambahkan tes dan
  guard di fase ini.
- **Pesan jelas** untuk admin cabang yang membuka `/system`: 403 ramah + tautan
  kembali, bukan halaman kosong.

**Tes:** redirect, visibilitas menu, guard rute, endpoint sistem menolak admin
cabang, tidak ada regresi CRUD operasional.

**Rollback:** rute lama tetap ada; kembalikan menu ke satu halaman bila perlu.

---

### Fase 3 — Design system & migrasi layar utama (2–3 minggu)

**Tujuan:** konsistensi yang terasa “enterprise”, bukan sekadar tambal.

- **Token**: warna semantik (sukses/peringatan/bahaya/netral), tipografi, spasi,
  radius, shadow; gunakan variabel CSS yang sudah ada.
- **Komponen standar:**
  - `DataTable` — loading, empty, error, sort, filter, paginasi, aksi baris;
  - `FilterBar` — pencarian + filter + reset + jumlah hasil;
  - `StatusBadge` — satu sumber warna/label;
  - `FormField` — label, bantuan, error, required;
  - `Toolbar`/`SectionCard` — judul, deskripsi, aksi;
  - perluas `PageHeader`, `Modal`, `ConfirmDialog`, `EmptyState`, `ErrorState`.
- **Migrasi bertahap** (satu layar per rilis kecil):
  1. Manajemen User
  2. Review Akses
  3. Audit Log
  4. Pengaturan operasional
  5. Sistem & Tata Kelola
  6. Dashboard admin
- **Ikon navigasi** distandarkan (set ikon konsisten); emoji boleh tetap di konten
  non-navigasi sampai ada keputusan rebranding.
- **Aksesibilitas:** label form, fokus terlihat, `aria-live` untuk pesan,
  navigasi keyboard modal, kontras teks.

**Tes:** unit/component per komponen, tes layar yang dimigrasikan, build SPA.

**Rollback:** migrasi per layar; layar lama tetap ada sampai pengganti mencapai
paritas.

---

### Fase 4 — Bukti enterprise (2–3 minggu)

**Tujuan:** menyediakan bukti tata kelola yang bisa ditunjukkan, tanpa menduplikasi
logika otorisasi.

- **Matriks Akses** (halaman baru, HO):
  - tampilan peran × menu/tindakan × lingkup (HO/cabang);
  - sumber data: konfigurasi eksplisit yang diuji terhadap meta rute frontend;
  - label jelas: “bukti/dokumentasi”, bukan mesin otorisasi kedua;
  - ekspor CSV/PDF untuk audit.
- **Pusat Audit** (perluas Audit Log):
  - filter aktor, aksi, cabang, tanggal;
  - ekspor CSV;
  - tautan dari perubahan kebijakan (MFA, retensi, pengguna) ke daftar audit
    yang sudah terfilter (deep link `action=...`), **bukan** korelasi kausal —
    `activity_logs` belum punya correlation ID dan menambahkannya berarti
    perubahan jalur tulis/skema;
  - catatan retensi dan cakupan tanggal yang tersedia.
- **Panel MFA & Keamanan** di `/system`:
  - kebijakan, masa tenggang, cakupan pendaftaran per role, perubahan terakhir;
  - status “HO-only” terlihat.
- **Paket bukti review akses:** export yang menyertakan tanggal, reviewer, ringkasan
  akun basi/nonaktif.
- **Tes:** konsistensi matriks vs menu, filter/ekspor audit, 403 admin cabang,
  tidak ada data sensitif di ekspor.

**Rollback:** halaman baru read-only; dapat dinonaktifkan dari menu tanpa
menyentuh data.

---

### Fase 5 — Verifikasi & rilis (3–5 hari)

- Uji kegunaan ulang dengan skrip yang sama; perbaiki blocker.
- Full backend (`pytest`) + frontend (`vitest`) + build SPA.
- Bump versi dan 7 titik stamp + DB; deploy; health check; stamp check.
- Perbarui panduan admin/Help Center dan CHANGELOG.
- Pantau 48 jam; siapkan rollback image sebelumnya.

---

## 8. Model Keamanan & Rollback

- **Tidak ada migrasi DB** di Fase 1–3. Fase 4 hanya menambah endpoint read-only
  bila diperlukan.
- **Backend tetap sumber kebenaran.** Matriks akses adalah bukti, bukan penentu izin.
- **Perubahan guard** hanya untuk menutup celah yang ditemukan (mis. endpoint sistem
  belum HO-only), selalu didahului tes yang gagal.
- **Isolasi cabang** diuji di setiap fase: admin cabang tidak melihat menu/data HO.
- **Rilis per fase**, bukan satu rilis besar; setiap fase dapat di-revert sendiri.
- **Tidak menyentuh data produksi** saat refactor UI; aksi destruktif yang sudah ada
  tetap memakai konfirmasi dan audit log.
- **Kriteria berhenti:** bila sebuah fase menurunkan keberhasilan tugas atau
  memunculkan regresi izin, fase dihentikan dan di-rollback.

---

## 9. Keputusan yang Sudah Diambil

- Urutan **A → B**; portal admin terpisah (C) tidak dikerjakan sekarang.
- `/settings` = operasional; `/system` = sistem/tata kelola.
- Tidak ada rebranding visual menyeluruh; fokus konsistensi dan kejelasan.
- Matriks akses adalah alat bukti, bukan mesin otorisasi.
- Setiap fase harus lulus tes dan dapat di-rollback.

---

## 10. Yang Diserahkan ke Builder

- Struktur komponen dan nama file.
- Detail token visual (selama mengikuti variabel yang ada).
- Apakah ikon navigasi memakai set SVG baru atau tetap emoji pada Fase 3.
- Susunan akhir kartu di dashboard admin.
- Format ekspor matriks/audit (CSV dahulu, PDF bila diperlukan).

---

## 11. Pertanyaan untuk Pemilik Produk

1. Apakah uji kegunaan 30 menit dengan 1 admin HO + 1 admin cabang dapat dilakukan
   sebelum Fase 1? Bila tidak, baseline memakai heuristik + data badge/audit.
2. Cakupan bukti matriks akses: menu/route saja, atau sampai aksi sensitif?
3. Akses `/system`: HO-only, atau IT read-only pada tab tertentu?
4. Apakah admin cabang perlu Pusat Audit untuk cabangnya sendiri?
5. Berapa lama riwayat audit yang harus bisa dicari (90 hari vs arsip lebih lama)?
6. Apakah identitas/branding tetap operasional cabang, sementara versi menjadi
   data sistem HO-only?

---

## 12. Hasil Review Builder

Reviewer independen menemukan bahwa sumber izin saat ini tersebar di tiga tempat:
meta rute frontend, pengecualian `canSee` di `AppLayout.vue`, dan decorator backend
(`role_required`, `is_ho_admin`, branch scope). Karena itu:

- **Matriks akses tidak boleh diklaim sebagai sertifikasi penuh** bila hanya dibaca
  dari meta rute. Ada kasus nyata yang berbeda:
  - `/access-review` dapat dibuka admin cabang di level rute, tetapi API-nya 403;
  - `/logs` disembunyikan dari menu admin cabang, tetapi rute dan API mengizinkan
    pembacaan terbatas cabang;
  - CCTV memakai `hoAdminOnly` yang sengaja tetap mengizinkan `it_sby`.
- Bila bukti audit harus mencakup aksi (reset PIN, nonaktifkan akun, ekspor,
  perubahan kebijakan MFA), Fase 4 memerlukan **inventaris aksi** dan tes backend,
  bukan hanya konfigurasi menu.
- **Pusat Audit** yang ada membatasi `days` dan hanya membaca log aktif; arsip
  (`activity_logs_archive`) belum ikut. Cakupan tanggal harus diputuskan sebelum
  Fase 4.
- **Banner**: sudah diputuskan memakai satu banner tiga keadaan (lihat Fase 1).
- **Tautan kebijakan → audit**: hanya deep link terfilter; tidak ada correlation ID.
- **Fase 0**: tugas uji harus dipisah untuk HO dan admin cabang bila keputusan
  audit cabang belum ada; jangan mengukur keberhasilan dengan tugas yang memang
  tidak boleh dilakukan peran tersebut.

### Keputusan yang masih menunggu pemilik produk

| # | Keputusan | Pilihan | Rekomendasi |
|---|---|---|---|
| D1 | Cakupan matriks akses | Menu/route saja, atau menu + aksi sensitif dengan tes backend | **Menu + aksi sensitif**, bertahap: matriks menu dulu, inventaris aksi menyusul |
| D2 | Akses `/system` | HO-only semua; HO + IT read-only tab Deploy/Versi; HO + IT read-only semua | **HO semua + IT read-only Deploy/Versi** |
| D3 | Audit untuk admin cabang | Ya, menu Pusat Audit ter-scope cabang; atau tidak, HO-only + guard 403 | **Ya, ter-scope cabang** — API sudah mendukung, dan admin cabang butuh bukti operasionalnya |
| D4 | Riwayat audit | 90 hari aktif; 1 tahun termasuk arsip; seluruh retensi | **1 tahun termasuk arsip** untuk bukti triwulanan/tahunan |
| D5 | Identitas & versi | Branding cabang tetap operasional + versi read-only di `/system`; semua HO-only; semua tetap di `/settings` | **Branding cabang tetap, versi read-only di `/system`** |
| D6 | Data Demo & Status Deploy untuk admin cabang | Pindah ke `/system` (HO-only); atau tetap dapat diakses cabang | **Pindah ke `/system`**, kecuali ada kebutuhan operasional cabang yang jelas |

