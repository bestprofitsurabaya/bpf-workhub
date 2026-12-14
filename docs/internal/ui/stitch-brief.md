# Brief desain Stitch — CCTV Surabaya

## Produk

BPF WorkHub, aplikasi internal PT Bestprofit Futures (pialang berjangka).
Pengguna halaman ini: staf IT cabang Surabaya dan admin HO. Mereka sedang
mengecek rekaman kamera untuk satu kejadian: mencari segmen, memastikan
rentangnya ada, lalu mengunduh MP4 atau mencari orang/kendaraan.

Tugas halaman: **memilih rekaman dan menjalankannya** — bukan menonton
santai. Kecepatan dan kepastian rentang lebih penting daripada dekorasi.

## Kerangka aplikasi (jangan didesain ulang)

- Sidebar kiri 244 px, latar putih, item aktif biru `#2563eb`.
- Topbar 60 px: judul halaman, pencarian, tanggal, status.
- Area konten berlatar `#f1f5f9`, kartu putih radius 12, border 1 px `#e2e8f0`.
- Font Inter, teks utama `#0f172a`, sekunder `#475569`.

## Data nyata (anonim)

- DVR: `DVR1 — Surabaya`, `DVR2 — Surabaya`
- Kanal: `1 — SECRETARY`, `2 — LOBBY`, `20 — PARKIR`
- Tanggal: `11 Des 2026`, jendela `13:20`–`13:27` (maks. 60 menit)
- Hasil arsip: 2 segmen — `13:20:00–13:21:00`, `13:26:00–13:27:00`;
  celah 300 detik di antaranya; total konten 120 detik.
- Zona tersimpan: `Pintu masuk` (1/3).
- Job selesai: `20261211-134003-fd08d8`, 2 momen "Orang", skor 71% dan 63%.
- Job berjalan: `20261211-140500-ab12cd`, tahap "Mengunduh rekaman", 46%.

## Wajib ada

1. **Monitor** — pratinjau kamera 16:9 dengan kotak zona; latar gelap.
2. **Timeline jendela rekaman** di bawah monitor: pita dengan segmen
   proporsional, celah terarsir, penanda "sekarang", dan rentang terpilih.
   Legenda kecil: rekaman, celah, sekarang.
3. **Kontrol** — DVR, kanal, tanggal, jam mulai/selesai, preset 5/15/30/60
   menit, mode `Unduh MP4` / `Cari objek`.
4. **Zona dan filter objek hanya muncul di mode "Cari objek"**.
5. **Ringkasan sebelum eksekusi**: "2 segmen · 120 dtk · 1 celah".
6. **Panel job aktif**: tahap, bar progres, ETA, ukuran, tombol "Batalkan job".
7. **Riwayat job**: 2 baris, status, aksi berlabel `Unduh` / `Hapus`.

## Larangan

- Tanpa emoji sebagai ikon; gunakan ikon garis SVG 1,5 px.
- Tanpa gradient dekoratif, tanpa label ALL-CAPS, tanpa font monospace.
- Tanpa kartu seragam untuk setiap blok; kartu hanya untuk area kerja.
- Jangan menampilkan kontrol yang tidak berlaku (mis. zona saat mode unduh).
- Jangan mengubah sidebar/topbar.

## Alternatif yang diminta

**A — Konsol.** Monitor besar di kiri (60%), kontrol di kanan (40%),
timeline langsung di bawah monitor. Riwayat job sebagai tabel ringkas.

**B — Terpandu.** Satu kolom dengan langkah `1 Pilih rekaman`,
`2 Periksa hasil`, `3 Jalankan`, monitor dan timeline di langkah 2,
ringkasan menempel di atas tombol utama.

Keduanya: desktop 1440×1000, light theme, Inter, radius 12, aksen `#2563eb`.
