# Desain: APP 2.0 — Kunjungan Marketing, Kendaraan Operasional, dan Peta Rute (L1)

Tanggal: 2026-12-08
Status: menunggu persetujuan
Pendekatan terpilih: **L1 (titik kunjungan) + arsip/impor bertahap**
Cakupan awal: cabang **SBY** (jalur Surabaya–Jawa Timur), driver PWA yang sudah ada

## 1. Intent dan alasan

Program lama **APP** (VB6 + Access, `Program App.exe`) masih dipakai untuk mencatat
kunjungan marketing. Selain itu, aktivitas kendaraan operasional dan antar-jemput
**dicatat manual oleh driver** di luar aplikasi. Akibatnya rencana kunjungan,
penugasan kendaraan, dan realisasi perjalanan tidak pernah bertemu dalam satu data.

Tujuan desain ini bukan memindahkan aplikasi lama apa adanya, melainkan:

1. **Tidak kehilangan** data dan kebiasaan kerja yang sudah terbukti dipakai.
2. **Menyambungkan** rencana kunjungan marketing dengan penugasan kendaraan dan
   realisasi driver di WorkHub.
3. **Menghadirkan peta** rute rencana vs aktual serta riwayat rute per kendaraan.
4. **Mengganti** transfer manual `app.mdb → master app.mdb` dengan satu database
   per cabang yang online.

## 2. Goals

- Marketing tetap bisa input cepat: nama, alamat, jalur, sesi, jam.
- Jalur memakai master kanonik per cabang (bukan teks bebas).
- Chief driver bisa menugaskan **driver + kendaraan** per sesi, dengan cek bentrok.
- Driver bisa check-in/check-out tiap titik kunjungan dari PWA, dengan GPS.
- GA/manajemen bisa melihat peta rute harian dan riwayat rute per kendaraan.
- Riwayat 2022–2025 tetap bisa dibuka dan diekspor.
- Laporan per marketing/jalur/kendaraan menggantikan report lama.

## 3. Non-goals

- Tidak membangun aplikasi kedua atau mempertahankan VB6/Access sebagai sistem hidup.
- Tidak melakukan live tracking terus-menerus (L2) atau integrasi GPS hardware (L3)
  pada rilis ini; skema disiapkan agar bisa menyusul.
- Tidak menggabungkan tabel `appointments` dengan `trip_masters`/`trip_details`.
- Tidak mengubah model role atau matriks akses yang ada.
- Tidak mengimpor modul kartu nama ke WorkHub pada rilis ini (lihat §10).
- Tidak menyentuh produksi/NAS tanpa izin dan rencana rilis tersendiri.

## 4. Temuan dari source lama (bukti)

Share Nextcloud `Program APP` berisi:

| File | Fakta |
|---|---|
| `Program App.exe` | VB6, 807 KB (2018); layar: input marketing, input driver/plat, report, kartu nama |
| `app.mdb` | 528 KB, **0 baris** — template input lokal |
| `master app.mdb` | **0 byte** — rusak |
| `_SYNCAPP/Versioning/2025-08-13 08-17/master app.mdb` | 3,1 MB, 16.431 baris, sehat |
| `setingan database.txt` | ODBC DSN `app` + `master`, transfer manual |

Skema tunggal `Tabel`:

```
MARKETING, JAM, TGL, NAMA, JALUR, ALAMAT, TUJUAN, DRIVER, PLAT MOBIL, HASIL, CATAT
```

Temuan data (16.299 baris bertanggal valid, 2022–2025):

| Temuan | Angka | Implikasi desain |
|---|---|---|
| `TUJUAN` hanya `SESI 1`/`SESI 2` | 15.137 / 1.050 | Ini sesi, bukan tujuan geografis |
| `HASIL = TIDAK KETEMU` | 11.719 (71%) | Butuh alasan gagal + reschedule, bukan hanya peta |
| `DRIVER` terisi | 139 (0,85%) | Penugasan tidak pernah hidup di APP |
| `PLAT MOBIL` terisi | 135 (0,82%) | Kendaraan dicatat manual di luar APP |
| `JALUR` varian | 168 untuk 31 area + `LUAR KOTA` | Wajib master + alias |
| `MARKETING` varian | 22 untuk ~10 orang | Wajib map ke user WorkHub |
| `JAM` campur format | `12`, `1200`, `13` | Wajib normalisasi ke `TIME` |
| Alamat unik | 11.819 | Geocoding bertahap + cache |

Kesimpulan: yang dipertahankan adalah **input cepat + daftar jalur + sesi + rekap +
riwayat**. Yang harus dibangun adalah **penugasan kendaraan, realisasi berbukti, dan peta**.

## 5. Konsep: satu alur, tiga lapis, satu peta

```
RENCANA (marketing)          TUGAS (chief driver)           REALISASI (driver PWA)
appointment + corridor   →   driver + nopol per sesi    →   check-in/out + GPS
+ sesi + jam + alamat        + cek bentrok                   + hasil + catatan
        │                           │                              │
        └───────────────────────────┴──────────────────────────────┘
                                    ▼
                     PETA & RIWAYAT (GA / manajemen)
            rute rencana vs aktual · replay harian · km vs BBM
```

Prinsip:

1. `appointments` tetap sumber kebenaran **kunjungan**.
2. `trip_masters`/`trip_details` tetap sumber kebenaran **perjalanan & km/BBM**.
3. Penghubungnya adalah **penugasan kendaraan** di appointment dan **check-in**
   per titik; bukan tabel baru yang menduplikasi keduanya.
4. Satu rute harian bisa berisi kunjungan (`visit`) dan titik operasional
   (`pickup`, `dropoff`, `depot`, `other`). Semua diurutkan dan dipetakan sama.
5. Data lama masuk sebagai **arsip**, lalu diimpor bertahap setelah normalisasi.

## 6. Model data

### 6.1 Baru: master jalur

`route_corridors`
- `id`, `branch_code`, `name`, `is_active`, `created_at`, `updated_at`
- `UNIQUE (branch_code, name)`

`route_corridor_aliases`
- `id`, `corridor_id`, `alias`, `created_at`
- `UNIQUE (corridor_id, alias)`, `INDEX (alias)`
- Dipakai untuk memetakan 168 varian lama (`PERAK`, `Perak`, `perak`) ke satu koridor.

### 6.2 Perluasan: `appointments` (tanpa mengubah arti kolom lama)

- `corridor_id INT NULL` — relasi ke master jalur.
- `nopol VARCHAR(20) NULL` — kendaraan yang ditugaskan.
- `assigned_at DATETIME NULL` — waktu penugasan driver/kendaraan.
- `legacy_ref VARCHAR(40) NULL UNIQUE` — idempotensi impor data lama.
- Kolom lama tetap: `driver_name`, `status`, `sesi`, `visit_time`, `visit_result`,
  `lat`, `lng`, `route_order`, `completed_at`.

**Tidak mengubah enum status pada rilis ini.** Status operasional diturunkan:

| Keadaan | Sumber |
|---|---|
| Belum ditugaskan | `status='scheduled'` |
| Sudah ditugaskan | `driver_name` + `nopol` terisi, `status='assigned'` |
| Sedang menuju | check-in `arrive` belum ada, trip aktif |
| Tiba | ada check-in `arrive` |
| Selesai | `status='completed'` + check-in `done` |
| Tidak ditemui | `visit_result='gagal'` (padanan `TIDAK KETEMU`) |

Pendekatan ini menghindari migrasi enum yang berisiko ke UI lama.

### 6.3 Baru: bukti per titik

`appointment_checkins`
- `id BIGINT PK`
- `appointment_id INT NOT NULL`
- `driver_name VARCHAR(100) NOT NULL`
- `kind ENUM('arrive','done') NOT NULL`
- `recorded_at DATETIME NOT NULL`
- `lat DOUBLE NULL`, `lng DOUBLE NULL`, `accuracy INT NULL`
- `note VARCHAR(255) DEFAULT ''`
- `photo_path VARCHAR(255) NULL`
- `created_at TIMESTAMP`
- `UNIQUE (appointment_id, kind)` — satu tiba + satu selesai; kiriman ulang = update
- `INDEX (driver_name, recorded_at)`

Check-in `done` menyimpan hasil kunjungan ke `appointments.visit_result` dan catatan
ke `visit_note`, sehingga laporan lama tetap terbaca.

### 6.4 Baru: arsip legacy

`legacy_app_visits`
- `id BIGINT PK`
- kolom mentah: `raw_marketing`, `raw_jam`, `raw_tgl`, `raw_nama`, `raw_jalur`,
  `raw_alamat`, `raw_tujuan`, `raw_driver`, `raw_plat`, `raw_hasil`, `raw_catat`
- hasil normalisasi: `appointment_date`, `visit_time`, `sesi`, `corridor_id`,
  `marketing_username`, `visit_result`
- `fingerprint CHAR(64) UNIQUE` — dedup saat impor
- `source_file VARCHAR(255)`, `import_batch VARCHAR(40)`, `imported_at`

Arsip bersifat **read-only** dan menjadi sumber impor bertahap.

### 6.5 Disiapkan, belum dibuat: posisi kendaraan

`vehicle_positions` (fase L2/L3)
- `id`, `trip_master_id NULL`, `nopol`, `recorded_at`, `lat`, `lng`, `accuracy`,
  `speed`, `source ENUM('pwa','tracker')`, `seq`

Tidak dibuat pada rilis L1; desain ini hanya memastikan nama dan bentuknya tidak
bentrok dengan `appointment_checkins`.

## 7. API (mengikuti gaya `routes_appointments.py`)

| Endpoint | Akses | Fungsi |
|---|---|---|
| `GET /api/corridors` | marketing, chief_driver, ga, admin | daftar koridor + alias |
| `POST/PATCH /api/corridors` | ga, admin | kelola master jalur |
| `GET /api/corridors/resolve?q=` | internal | resolve alias → koridor |
| `POST /api/appointments` | marketing | terima `corridor_id`, normalisasi jam/sesi |
| `POST /api/appointments/<id>/checkin` | driver (milik sendiri) | `arrive`/`done` + GPS |
| `GET /api/appointments/driver-route?date=` | driver | titik hari ini, urut `route_order` |
| `GET /api/ops/map?date=&nopol=&driver=` | chief_driver, ga, admin, management | appointment + check-in + leg trip |
| `GET /api/ops/route-history?nopol=&from=&to=` | ga, admin, management | ringkasan rute per hari |
| `POST /api/legacy/import?dry_run=1` | admin | impor bertahap, laporan dry-run |
| `GET /api/legacy/summary` | admin | jumlah arsip, siap impor, konflik |

Aturan keamanan:
- Driver hanya boleh check-in appointment miliknya (pola `resolve_driver_scope` yang ada).
- Marketing hanya melihat appointment miliknya/timnya (pola yang ada).
- Peta bersifat baca-saja untuk management; tidak ada endpoint publik baru.
- Semua aksi tulis masuk `activity_logs`.

## 8. UI

| Permukaan | Perubahan |
|---|---|
| `MarketingDashboard.vue` | dropdown jalur kanonik + autocomplete alias, pemilih jam, peringatan klien/alamat duplikat |
| `ChiefDriverDashboard.vue` | penugasan driver + nopol per sesi, badge bentrok, pratinjau rute |
| `driver/DriverView.vue` + `TripTab.vue` | daftar "Rute Hari Ini", tombol **Tiba** / **Selesai**, GPS otomatis, catatan/foto, antrean offline yang sudah ada |
| **Baru** `OpsMapView.vue` | filter tanggal/driver/kendaraan, marker bernomor, garis rencana vs aktual, replay |
| `TripsView.vue` / GA | riwayat rute per kendaraan + selisih km vs BBM |
| **Baru** `LegacyArchiveView.vue` | cari/lihat/ekspor arsip 2022–2025 |

Prinsip UI: jumlah klik input marketing tidak boleh bertambah dari aplikasi lama.
Jalur dan jam harus bisa dipilih, bukan diketik bebas.

## 9. GIS L1

- Peta: **Leaflet + OpenStreetMap** (tanpa API key). Untuk produksi, siapkan
  penyedia tile atau self-host agar patuh kebijakan penggunaan OSM.
- Rencana: appointment diurutkan `route_order`/`visit_time`, koordinat dari
  `geocode_cache` (Nominatim) — modul `geocode.py` sudah ada.
- Aktual: `appointment_checkins` (`arrive`/`done`) + leg `trip_details` yang sudah
  ada; lokasi teks leg di-geocode bertahap.
- Fallback: GPS ditolak → check-in tetap boleh, ditandai `no_gps`, dan muncul
  sebagai titik tanpa koordinat di peta.
- Akurasi: simpan `accuracy`; nilai tidak wajar ditandai (batas sanity yang ada
  di `gps_schema.py`).
- Privasi: lokasi hanya diambil saat check-in/check-out, bukan background.
  Driver melihat indikator "lokasi diambil untuk bukti kunjungan".

## 10. Arsip & impor legacy

Tahapan:

1. **Rescue**: salin `master app.mdb` versi 2025-08-13, cari salinan terbaru di PC
   kantor/recycle bin/cabang lain. File 0 byte tidak ditimpa.
2. **Arsip**: seluruh 16.431 baris masuk `legacy_app_visits` apa adanya.
3. **Normalisasi**: 168 jalur → 32 entri (31 area + `LUAR KOTA`), 22 marketing → user, jam →
   `TIME`, `TUJUAN` → `sesi`, `HASIL` dibersihkan (nama driver di `HASIL` tidak
   dijadikan relasi).
4. **Dedup**: fingerprint `(tanggal, marketing, nama+alamat ternormalisasi)`.
5. **Dry-run**: laporan jumlah siap impor, konflik, dan baris dilewati.
6. **Impor bertahap** per bulan, dengan `legacy_ref` agar idempoten.

Kartu nama: salinan master berisi **0 baris** `TKartuNama`, jadi tidak ada data
yang perlu diselamatkan. Modul ini ditunda; jika nanti dibutuhkan, dibuat terpisah
dan tidak dicampur ke appointment.

## 11. Fase rilis

| Fase | Isi | Bukti selesai |
|---|---|---|
| 0 | Rescue + arsip legacy | Salinan sehat tersimpan, arsip terisi, laporan dry-run |
| 1 | Master jalur + field appointment | Input marketing memakai koridor kanonik |
| 2 | Penugasan driver + kendaraan + cek bentrok | Tidak ada double-booking |
| 3 | Check-in/out driver + GPS | Riwayat kunjungan nyata |
| 4 | Peta rute + riwayat per kendaraan | GIS L1 hidup |
| 5 | Impor legacy + laporan | Arsip bisa dicari/diekspor |
| 6 | L2/L3, kartu nama (opsional) | Sesuai kebutuhan lanjutan |

Setiap fase: TDD, tes kontrak, CI hijau, tidak deploy produksi tanpa izin.

## 12. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| `master app.mdb` 0 byte | data terbaru hilang | rescue sebelum apa pun; jangan timpa |
| 71% `TIDAK KETEMU` | peta tidak menyelesaikan masalah | tambah alasan gagal + reschedule, ukur tren |
| Data lama kotor | impor salah | arsip mentah + alias + dry-run + impor per bulan |
| GPS ditolak/di luar area | bukti lemah | fallback `no_gps`, akurasi disimpan, verifikasi manual |
| Privasi driver | resistensi | hanya saat check-in, indikator jelas, kebijakan tertulis |
| Tile OSM produksi | layanan diblokir | penyedia tile/self-host |
| Scope melebar ke L2/L3 | rilis tertunda | L1 dikunci dulu; skema disiapkan |

## 13. Pengujian

- **pytest**: normalisasi jam/jalur/hasil, alias resolution, dedup fingerprint,
  cek bentrok driver/kendaraan, otorisasi check-in (IDOR), idempotensi impor.
- **Vitest**: form input marketing, tombol check-in, transformasi data peta,
  antrean offline.
- **E2E**: marketing membuat → chief menugaskan → driver check-in → GA melihat peta.
- **Kontrak**: versi 7 titik, CI, dan dokumentasi tetap konsisten.

## 14. Metrik keberhasilan

- Persentase appointment dengan driver + kendaraan terisi.
- Persentase kunjungan dengan check-in GPS valid.
- Waktu input appointment marketing (tidak lebih lambat dari APP lama).
- Penurunan duplikat klien/alamat.
- Selisih km rute vs klaim BBM.
- Tren `TIDAK KETEMU` per koridor.

## 15. Keputusan yang masih terbuka

1. Apakah penugasan kendaraan wajib untuk semua kunjungan, atau boleh `JALAN SENDIRI`?
2. Apakah driver memakai HP sendiri (PWA) atau perangkat kantor?
3. Cabang mana saja ikut pada rilis pertama (usulan: SBY).
4. Apakah foto bukti kunjungan wajib atau opsional?
5. Siapa yang boleh melihat lokasi driver: chief driver saja, atau GA/management juga?

## 16. Riwayat dokumen

- 2026-12-08 — desain awal berdasarkan bedah share `Program APP` dan codebase WorkHub.
