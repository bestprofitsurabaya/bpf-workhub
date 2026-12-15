# Keputusan desain Batch 1

Tanggal: 14 Desember 2026
Artefak: `stitch-shellA.png`, `stitch-shellB.png`, `stitch-loginA.png`,
`stitch-loginB.png` (1440 px, design system `assets/8241255816511172669`).

## Usulan: A — "Rak modul" + login dua panel

**Alasan**

1. Sidebar bergrup sudah menjadi keputusan produk (v2.78.0): admin cabang
   punya 21 menu; daftar datar B mengembalikan masalah yang dulu diperbaiki.
   Grup di A diberi label kecil sentence case, bukan ALL-CAPS.
2. A memakai kartu dan pil status yang sama dengan sistem `main.css`
   (radius 12, `--surface`, `--border`), jadi tidak perlu kosakata visual
   baru di seluruh aplikasi.
3. Login A memberi tempat untuk identitas perusahaan tanpa mengorbankan
   fokus form; di ≤900 px panel merek pindah ke atas kartu.
4. B lebih tenang, tetapi menghapus kartu dan grup menu berarti Batch 2–5
   harus memilih ulang pola untuk 44 halaman.

**Yang diambil dari B**

- Satu menu "⋯ / Lainnya" per baris tabel berisi aksi sekunder (teks),
  sehingga kolom aksi tidak dipenuhi ikon. Dipakai di User & Pengaturan.
- Deretan KPI tanpa bayangan berlebih (stat-card tetap, bayangan tipis).

**Revisi wajib saat porting**

- Hanya satu tombol primer per layar/kartu; "Export" menjadi sekunder.
- Tidak ada lima tombol ikon di kolom aksi; aksi utama berupa teks,
  sisanya di `RowMenu`.
- Ikon sidebar dan topbar dari `Icon.vue` (1,5 px), bukan emoji.
- Pencarian menu memakai `Modal` (focus trap), bukan overlay kustom.
- Login: tanpa gradient/orb; panel merek navy polos dengan grid halus.
- Label grup menu dan header tabel sentence case.

## Status

**Dipilih: A — "Rak modul"** (14 Desember 2026), dengan menu baris dari B.
Revisi wajib di atas berlaku saat porting.
