# Baseline Uji Kegunaan Admin (Fase 0)

Dokumen ini adalah baseline sebelum perubahan UI Fase 1. Tujuannya mengukur
apakah admin dapat menyelesaikan tugas inti tanpa bantuan, lalu mengulanginya
setelah Fase 1–2.

## Peserta & durasi

- 1 Admin Pusat (HO) dan 1 admin cabang.
- 30 menit per sesi, tanpa intervensi kecuali peserta benar-benar berhenti >2 menit.
- Catat: berhasil / berhasil dengan bantuan / gagal, dan waktu penyelesaian.

## Lima tugas uji

1. **Buat akun user baru** dengan role `ga` dan cabang Surabaya.
2. **Reset PIN** user yang lupa PIN (jangan ubah role/cabang).
3. **Temukan review akses** yang terlambat dan tandai selesai.
4. **Temukan satu event audit**: perubahan kebijakan MFA oleh Admin Pusat.
5. **Ubah satu pengaturan operasional**: harga BBM Pertalite atau tarif air.

Tugas 3 dan 4 khusus Admin Pusat. Untuk admin cabang, ganti dengan:
- 3b. Temukan akun cabang yang belum pernah login.
- 4b. Temukan aktivitas login terakhir di cabangnya (bila Fase 4 menyetujui
  Pusat Audit ter-scope cabang; sebelum itu, catat sebagai “tidak tersedia”
  dan jangan dihitung gagal).

## Kriteria keberhasilan

- ≥90% tugas berhasil tanpa bantuan.
- Waktu tugas inti turun ≥30% dibanding baseline (catat waktu per tugas).
- 0 rute admin yang berakhir 404/403 tak terduga saat peserta menavigasi.
- Tidak ada peserta yang membuka menu milik peran lain.

## Cara mencatat

| Tugas | Peran | Hasil | Waktu | Catatan |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  |  |  |  |
| 5 |  |  |  |  |

Simpan hasil di tiket/issue yang sama dengan rilis Fase 1. Jangan memakai data
produksi saat uji; gunakan akun uji dan cabang uji.
