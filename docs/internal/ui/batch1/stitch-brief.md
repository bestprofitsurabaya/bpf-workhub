# Brief desain Stitch — Batch 1 (kerangka + login)

## Produk

BPF WorkHub, aplikasi internal PT Bestprofit Futures (pialang berjangka).
Batch 1 mencakup kerangka aplikasi (sidebar, topbar, pencarian menu), login,
dan tujuh halaman inti.

Pengguna: 22 peran, dari Admin Pusat di HO sampai OB/Security di cabang.
Admin cabang melihat 21 menu; Admin Pusat melihat semua. Tugas utama di
kerangka: **berpindah modul dengan cepat** tanpa tersesat di daftar panjang.
Tugas login: **masuk dengan username + PIN 6 digit** tanpa ragu.

## Kerangka yang sudah disepakati (jangan diubah)

- Sidebar 244 px, area konten `#f1f5f9`, kartu putih radius 12, border
  `#e2e8f0`, topbar 60 px.
- Font Inter; primary `#2563eb`; teks `#0f172a`; sekunder `#475569`.
- Komponen wajib: `PageHeader`, `SectionCard`, `StatusBadge`, `DataTable`,
  `EmptyState`, `LoadingState`, `ErrorState`, `FormField`, `FilterBar`,
  `ConfirmDialog`, `Modal`.
- Ikon: SVG garis 1,5 px. Tidak ada emoji sebagai ikon.

## Data anonim untuk desain

- Pengguna: `admin_ho` — Admin Pusat, cabang Surabaya, akses semua cabang.
- Grup menu: Ringkasan (5), SDM & Armada (4), Operasional (8),
  Persetujuan (1), Rekrutmen & Trainee (2), Administrasi (4), Perkakas IT (6).
- Lencana: Dashboard GA 2, Penugasan Driver 2, BBM 3, Air Minum 1, ACC Atasan 1.
- Tabel contoh: 8 user — Admin, GA Officer, Finance, Marketing, Driver, OB,
  Security (nonaktif), IT (nonaktif). Login terakhir 14/12/2026 08.10.

## Wajib ada

1. **Sidebar** dengan grup berlabel kecil (sentence case, bukan ALL-CAPS),
   item aktif jelas, lencana angka, dan kartu pengguna di bawah.
2. **Topbar**: judul halaman, tombol/pencarian menu (Ctrl K), pemilih cabang,
   status realtime, bantuan, notifikasi, tema, avatar.
3. **Pencarian menu** sebagai dialog dengan hasil berikon dan keadaan kosong.
4. **Login**: dua panel di desktop (merek + form), satu kartu di ponsel.
   Label terlihat, ikon di dalam input, tombol mata untuk PIN, peringatan
   Caps Lock, satu tombol primer "Masuk".
5. **Tabel**: header sentence case, status sebagai pil/dot, aksi baris jelas.

## Larangan

- Emoji sebagai ikon atau status; gradient dekoratif; orbit/blob.
- Label ALL-CAPS; monospace untuk teks antarmuka.
- Lebih dari satu tombol primer per layar (kecuali per kartu mandiri).
- Aksi destruktif tanpa teks; tombol ikon tanpa label.

## Dua arah

- **A — "Rak modul"**: sidebar bergrup dengan label kecil, item aktif berupa
  pil biru lembut, konten berkartu, login dua panel navy + putih.
- **B — "Meja kerja"**: sidebar satu daftar datar tanpa grup (favorit di
  atas), aksen batang biru di item aktif, konten tanpa kartu (garis rambut),
  deretan KPI tanpa bayangan, login kartu tunggal di tengah.

Revisi wajib untuk keduanya: baris tabel memakai satu menu "Lainnya"
(teks) berisi aksi sekunder; aksi utama tabel tetap teks; tidak ada ikon
tanpa label.
