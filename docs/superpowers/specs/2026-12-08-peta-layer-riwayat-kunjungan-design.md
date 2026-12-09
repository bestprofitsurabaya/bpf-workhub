# Design — Layer Riwayat Kunjungan di Peta Operasional

Tanggal: 2026-12-08
Status: disetujui; revisi menambahkan rentang tanggal, filter, dan detail klik
Lingkup: perubahan kecil–sedang (APP 2.0)

## Intent

Sampel kunjungan lama yang sudah di-geocode (425 baris, 1 bulan terakhir) belum
terlihat di Peta Operasional karena kunjungan `completed` tanpa driver sengaja
tidak ditampilkan sebagai tugas terbuka. Kebutuhan: tampilkan kunjungan selesai
sebagai **layer riwayat terpisah** agar sampel nyata terlihat tanpa mengganggu
rute aktif dan daftar "belum ditugaskan".

Titik saja tidak cukup informatif. Pengguna harus bisa **mengklik titik** dan
melihat apa yang terjadi: kapan, siapa marketingnya, hasil kunjungan, catatan,
check-in aktual, serta data mentah legacy bila baris berasal dari APP lama.

## Goals

- Peta harian punya layer riwayat kunjungan yang bisa dinyalakan/dimatikan.
- Riwayat memakai **rentang tanggal sendiri** (maks. 31 hari); rute aktif tetap
  per satu tanggal.
- Ada filter riwayat yang berguna: marketing, hasil kunjungan, dan pencarian
  nasabah/alamat/ID.
- Titik riwayat tidak duplikat dengan stop rute yang sudah ada.
- Klik setiap marker menampilkan detail kunjungan yang bisa dibaca.
- Ringkasan menampilkan jumlah riwayat yang bisa dipetakan.
- Payload tetap satu endpoint (`GET /api/ops/map`), tanpa perubahan skema DB.

## Non-goals

- Peta rute aktif lintas hari. Rute tetap per tanggal; rentang hanya untuk
  layer riwayat.
- Geocode data lama di luar 1 bulan terakhir.
- Mengubah aturan rute, penugasan, atau status appointment.
- Menampilkan kunjungan tanpa koordinat valid sebagai marker.

## Approach terpilih (A)

Backend menambah array `history` + `history_meta` pada payload peta harian;
frontend menambah satu layer Leaflet, kontrol rentang/filter, dan popup detail.

Alternatif yang ditolak: tab terpisah (menambah navigasi tanpa kemampuan baru)
dan mini-map di tab Riwayat (paling kompleks, tidak menjawab peta harian).

## Keputusan desain

### Cakupan riwayat

- `history` = appointment `completed` yang punya `lat`+`lng` valid pada rentang
  tanggal riwayat.
- Appointment `completed` yang punya driver **pada tanggal peta** tidak
  dimasukkan ke `history` karena sudah tampil sebagai stop rute → tidak ada
  titik ganda.
- Appointment `completed` dengan driver pada **tanggal lain** dalam rentang
  tetap masuk `history`, lengkap dengan nama driver/nopol.
- Appointment `cancelled`, `scheduled`, `assigned`, atau tanpa koordinat tidak
  masuk `history`.
- Koordinat `0,0` dianggap tidak valid.

### Rentang tanggal

- Parameter: `history_from`, `history_to` (ISO `YYYY-MM-DD`).
- Default: 7 hari terakhir yang berakhir pada `date` peta.
- Bila hanya `from` diisi: `to = date`. Bila hanya `to` diisi:
  `from = to - 6 hari`.
- `from > to` → `400 "Tanggal awal setelah tanggal akhir"`.
- Rentang > 31 hari inklusif → `400 "Rentang riwayat maksimal 31 hari"`.
- Format tanggal salah → `400 "Format tanggal harus YYYY-MM-DD"`.
- Rute aktif tetap memakai `date` saja.

### Filter riwayat yang disediakan

- `history_marketing` — pencarian case-insensitive pada
  `marketing_name`, `marketing_username`, dan `marketing_member`.
- `history_result` — `ditemui`, `prospek`, `gagal`, atau `none`
  (belum ada hasil). Nilai lain → `400`.
- `history_q` — pencarian case-insensitive pada `display_id`,
  `nasabah_name`, dan `alamat`.
- Input teks dibatasi 100 karakter; pencarian memakai `LOCATE` agar karakter
  `%`/`_` tidak diperlakukan sebagai wildcard.

### Filter kendaraan

- Bila `driver` atau `nopol` aktif, `history` dikosongkan dan
  `history_meta.hidden = "filter_kendaraan"` agar layer tidak menyesatkan.
- Frontend menampilkan catatan dan menonaktifkan centang riwayat selama filter
  kendaraan aktif.

### Isi item riwayat

Setiap item membawa:

`id`, `display_id`, `appointment_date`, `visit_time`, `sesi`, `status`,
`nasabah_name`, `alamat`, `area`, `marketing_name`, `marketing_username`,
`marketing_member`, `driver_name`, `nopol`, `visit_result`, `visit_note`,
`completed_at`, `lat`, `lng`, `checkins`, dan `legacy`.

`legacy` berisi data mentah dari `legacy_app_visits` (join
`fingerprint = appointments.legacy_ref`): `hasil`, `catatan`, `driver`, `plat`,
`jalur`, `tujuan` — atau `null` bila bukan baris legacy.

`checkins` berisi ringkasan `arrive`/`done` yang sudah ada (waktu, GPS,
akurasi, catatan), walau biasanya kosong untuk baris hasil impor.

`history_meta` berisi `from`, `to`, `count`, dan `hidden`.

### Tampilan peta

- Centang **"Tampilkan riwayat kunjungan"** default ON; mematikan centang
  hanya menyembunyikan marker, tanpa request ulang.
- Marker riwayat abu-abu kecil (kelas `ops-pin-history`, isi `✓`).
- Popup semua marker dibangun lewat DOM + `textContent` (pola XSS-safe yang
  sudah dipakai). Detail yang ditampilkan:
  - nama nasabah, `display_id`, tanggal/jam, sesi, alamat;
  - marketing, status, hasil kunjungan, dan catatan;
  - driver/nopol bila ada;
  - ringkasan check-in tiba/selesai (waktu, akurasi, catatan);
  - data legacy mentah (`HASIL`, `CATAT`, `JALUR`) bila ada;
  - koordinat.
- Marker rencana dan aktual juga mendapat popup detail yang sama, bukan hanya
  judul + koordinat.
- `fitBounds`: prioritas marker rute/rencana; hanya jika tidak ada marker
  rencana, peta memakai bounds riwayat supaya sampel tetap terlihat.
- Layer riwayat tidak memengaruhi hitungan rute/stop/check-in/unassigned.

## Kontrak API

`GET /api/ops/map?date=&driver=&nopol=&history_from=&history_to=&history_marketing=&history_result=&history_q=`

Response tetap memuat `date`, `routes`, `unassigned`, ditambah:

```json
{
  "history": [
    {
      "id": 275,
      "display_id": "APP-SBY-20261208-0200",
      "appointment_date": "2026-12-08",
      "visit_time": "09:00",
      "sesi": "1",
      "status": "completed",
      "nasabah_name": "vivi / pak james",
      "alamat": "pakuwon city",
      "area": "Surabaya Timur",
      "marketing_name": "YUSIE",
      "marketing_username": "marketing_yusie_sby",
      "marketing_member": "",
      "driver_name": null,
      "nopol": null,
      "visit_result": null,
      "visit_note": "",
      "completed_at": "2026-12-08 09:00:00",
      "lat": -7.2746,
      "lng": 112.81044,
      "checkins": {},
      "legacy": {
        "hasil": "TIDAK KETEMU",
        "catatan": "-",
        "driver": "",
        "plat": "",
        "jalur": "Pakuwon",
        "tujuan": ""
      }
    }
  ],
  "history_meta": {
    "from": "2026-12-02",
    "to": "2026-12-08",
    "count": 1,
    "hidden": ""
  }
}
```

## Yang diserahkan ke builder

- Penamaan field/kelas CSS dan struktur fungsi render.
- Tes backend: rentang, filter, item riwayat, join legacy, check-in, dan
  endpoint (termasuk kasus 400 serta layer tersembunyi).
- Tes frontend: model marker riwayat/detail dan tampilan filter/popup.
- Rilis minor `v2.145.0` + deploy dengan prosedur backup yang sama, **setelah
  verifikasi dan persetujuan deploy eksplisit**.

## Risiko

- Peta bisa lebih ramai pada rentang 31 hari; layer bisa dimatikan dan filter
  marketing/hasil/pencarian membantu menyempitkan.
- Koordinat sampel "seadanya" bisa meleset; ini sudah diterima dan tidak
  mengubah data.
- Join legacy menambah satu `LEFT JOIN`; `legacy_ref` sudah unik dan
  terindeks, dan rentang dibatasi 31 hari.
