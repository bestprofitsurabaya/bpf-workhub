# Keputusan desain — CCTV pilot

- **Tanggal:** 14 Desember 2026
- **Alternatif dibuat:** Stitch project `projects/15257528390691883594`
  dengan design system `assets/8241255816511172669` (WorkHub Operations).
- **Dipilih:** **A — Konsol** (`stitch-A.png`).

## Alasan

Halaman ini alat kerja berulang untuk staf IT; monitor dan kontrol berdampingan
mengurangi scroll dan menjaga konteks rentang waktu saat mengatur kontrol.

## Revisi wajib saat porting

1. Tombol "Unduh MP4" hanya satu. Pilihan mode menjadi tab netral
   (`Unduh MP4` / `Cari objek`), bukan tombol primer kedua.
2. Label zona ganda pada gambar mockup dihapus; satu label per zona.
3. Mockup memakai gambar kamera ilustratif; implementasi memakai snapshot
   kanal yang sebenarnya dengan state memuat/gagal.
4. Tidak ada overlay palsu ("RECORDING", tanggal) di aplikasi.
5. Riwayat job memakai komponen tabel global, aksi berlabel teks.
