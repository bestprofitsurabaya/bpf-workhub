# Peta Riwayat Kunjungan — Layer, Filter, dan Detail Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menampilkan kunjungan selesai sebagai layer riwayat di Peta Operasional, dengan rentang tanggal, filter yang berguna, dan popup detail yang menjelaskan apa yang terjadi.

**Architecture:** Perluas endpoint peta yang ada (`GET /api/ops/map`) dengan array `history` + `history_meta`; rute aktif tetap per tanggal. Frontend memperluas model murni `opsMap.js` dan `OpsMapView.vue` dengan marker riwayat, kontrol filter, serta popup detail untuk semua marker. Tidak ada perubahan skema DB.

**Tech Stack:** Flask + MariaDB, pytest, Vue 3 `<script setup>` + Vitest, Leaflet 1.9 + OpenStreetMap.

**Spec:** `docs/superpowers/specs/2026-12-08-peta-layer-riwayat-kunjungan-design.md`

## Global Constraints

- Tidak ada perubahan skema DB. Semua data sudah tersedia di `appointments`, `appointment_checkins`, dan `legacy_app_visits`.
- Endpoint tetap memakai `role_required(['chief_driver', 'ga', 'admin'])`; tidak mengubah matriks akses.
- Rute aktif tetap per satu `date`; hanya layer riwayat yang memakai rentang.
- Riwayat hanya appointment `completed` dengan `lat`/`lng` valid; koordinat `0,0` dianggap tidak valid.
- Appointment `completed` yang punya driver pada tanggal peta tidak boleh muncul lagi sebagai riwayat (hindari titik ganda).
- Rentang riwayat maksimal **31 hari inklusif**.
- Pencarian teks maksimal **100 karakter** dan memakai `LOCATE(LOWER(%s), ...)`, bukan wildcard `LIKE`.
- Popup wajib dibangun lewat DOM + `textContent`; jangan menyisipkan data nasabah/alamat/catatan sebagai HTML.
- TDD: setiap task dimulai dari tes merah, implementasi minimal, lalu hijau.
- Versi rilis: **v2.145.0**, di-stamp lewat `python3 scripts/bump_version.py v2.145.0`.
- Deploy produksi hanya setelah verifikasi dan **persetujuan deploy eksplisit** dari user.

## Review Focus

- `history_from`/`history_to` tidak valid atau rentang > 31 hari: endpoint mengembalikan `400`, bukan `500`.
- Filter `driver`/`nopol` aktif: riwayat kosong dan UI memberi catatan, bukan menampilkan titik yang menyesatkan.
- Appointment `completed` dengan driver pada tanggal peta: tidak muncul ganda sebagai stop rute + marker riwayat.
- Baris tanpa `legacy`, tanpa check-in, atau `visit_result = NULL`: popup tetap tampil dan tidak error.
- Nama nasabah/alamat/catatan/data legacy berisi HTML: popup menampilkannya sebagai teks, bukan mengeksekusinya.
- Koordinat `0,0` atau salah satu `lat`/`lng` kosong: tidak menjadi marker.
- Rentang 31 hari dengan banyak titik: marker riwayat tetap bisa dimatikan; `fitBounds` tidak mengambil alih saat ada rute/rencana.

---

## Preparation

- [ ] **Step 1: Buat branch kerja dari `main`**

```bash
cd /root/w7/repo
git switch -c feat/peta-riwayat-kunjungan main
git status -sb
```

Expected: branch baru, working tree bersih (kecuali file desain/plan yang belum di-commit).

---

### Task 1: Helper backend — rentang riwayat dan item payload

**Files:**
- Modify: `modules/ops_map.py`
- Test: `tests/test_ops_map.py`

**Interfaces:**
- Produces: `HISTORY_RESULTS: tuple[str, ...]` = `('ditemui', 'prospek', 'gagal', 'none')`
- Produces: `MAX_HISTORY_DAYS: int` = `31`
- Produces: `resolve_history_range(date_text: str, from_text: str = '', to_text: str = '') -> tuple[date, date]`
- Produces: `build_history_items(rows: list[dict], checkins: list[dict] | None = None) -> list[dict]`
- Item riwayat memakai field: `id`, `display_id`, `appointment_date`, `visit_time`, `sesi`, `status`, `nasabah_name`, `alamat`, `area`, `marketing_name`, `marketing_username`, `marketing_member`, `driver_name`, `nopol`, `visit_result`, `visit_note`, `completed_at`, `lat`, `lng`, `checkins`, `legacy`.
- `legacy` = `{'hasil','catatan','driver','plat','jalur','tujuan'}` atau `None`.

- [ ] **Step 1: Tulis tes helper yang gagal**

Tambahkan ke `tests/test_ops_map.py`:

```python
from datetime import date

import pytest

from modules.ops_map import build_history_items, resolve_history_range


def test_resolve_history_range_default_tujuh_hari():
    start, end = resolve_history_range('2026-12-08')
    assert (start, end) == (date(2026, 12, 2), date(2026, 12, 8))


def test_resolve_history_range_hanya_dari_atau_hanya_sampai():
    assert resolve_history_range('2026-12-08', from_text='2026-12-01') == (
        date(2026, 12, 1), date(2026, 12, 8))
    assert resolve_history_range('2026-12-08', to_text='2026-12-05') == (
        date(2026, 11, 29), date(2026, 12, 5))


def test_resolve_history_range_tolak_urutan_terbalik():
    with pytest.raises(ValueError, match='setelah tanggal akhir'):
        resolve_history_range('2026-12-08', '2026-12-09', '2026-12-01')


def test_resolve_history_range_tolak_lebih_31_hari():
    with pytest.raises(ValueError, match='maksimal 31 hari'):
        resolve_history_range('2026-12-08', '2026-10-01', '2026-12-08')


def test_resolve_history_range_tolak_format_salah():
    with pytest.raises(ValueError, match='Format tanggal'):
        resolve_history_range('2026-12-08', '08-12-2026')


def test_build_history_items_menormalisasi_dan_menempelkan_legacy():
    rows = [{
        'id': 275, 'display_id': 'APP-275',
        'appointment_date': date(2026, 12, 8),
        'visit_time': timedelta(hours=9), 'sesi': '1',
        'status': 'completed',
        'nasabah_name': 'Vivi', 'alamat': 'Pakuwon',
        'area': 'Surabaya Timur',
        'marketing_name': 'YUSIE',
        'marketing_username': 'marketing_yusie_sby',
        'marketing_member': '', 'driver_name': None, 'nopol': None,
        'visit_result': 'gagal', 'visit_note': 'Tidak ketemu',
        'completed_at': '2026-12-08 09:00:00',
        'lat': '-7.27', 'lng': '112.81',
        'raw_hasil': 'TIDAK KETEMU', 'raw_catat': '-',
        'raw_driver': '', 'raw_plat': '',
        'raw_jalur': 'Pakuwon', 'raw_tujuan': '',
    }]
    checkins = [{
        'appointment_id': 275, 'kind': 'arrive',
        'lat': -7.27, 'lng': 112.81, 'accuracy': 12,
        'recorded_at': '2026-12-08 09:05:00', 'note': '',
    }]

    item = build_history_items(rows, checkins)[0]

    assert item['appointment_date'] == '2026-12-08'
    assert item['visit_time'] == '09:00'
    assert item['status'] == 'completed'
    assert item['lat'] == -7.27
    assert item['lng'] == 112.81
    assert item['legacy']['hasil'] == 'TIDAK KETEMU'
    assert item['legacy']['jalur'] == 'Pakuwon'
    assert item['checkins']['arrive']['accuracy'] == 12


def test_build_history_items_tanpa_legacy_dan_checkin():
    rows = [{
        'id': 1, 'display_id': 'APP-1',
        'appointment_date': '2026-12-08', 'visit_time': None,
        'sesi': '2', 'nasabah_name': 'Baru', 'alamat': 'Jl. A',
        'visit_result': 'ditemui', 'visit_note': '',
        'lat': -7.25, 'lng': 112.75,
    }]

    item = build_history_items(rows)[0]

    assert item['legacy'] is None
    assert item['checkins'] == {}
    assert item['visit_time'] is None
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_ops_map.py -q`

Expected: FAIL — `ImportError: cannot import name 'build_history_items'`.

- [ ] **Step 3: Implementasikan helper di `modules/ops_map.py`**

Tambahkan konstanta dan dua fungsi berikut. Gunakan `_as_text`, `_as_float`, `_time_text`, dan `_checkin_summary` yang sudah ada.

```python
HISTORY_RESULTS = ('ditemui', 'prospek', 'gagal', 'none')
MAX_HISTORY_DAYS = 31
```

Implementasikan `resolve_history_range(date_text, from_text='', to_text='') -> tuple[date, date]`:
parse ISO dengan `date.fromisoformat` (error → `ValueError('Format tanggal harus YYYY-MM-DD')`);
default `to = date_text`, `from = to - 6 hari`; bila hanya `from` diisi,
`to = date_text`; bila hanya `to` diisi, `from = to - 6 hari`. Tolak
`from > to` dengan `'Tanggal awal setelah tanggal akhir'`, dan selisih
> `MAX_HISTORY_DAYS - 1` dengan `'Rentang riwayat maksimal 31 hari'`.

Lalu implementasikan:

```python
def build_history_items(rows, checkins=None):
    """Ubah baris appointment + legacy + check-in menjadi item payload peta."""
    checkins_by_appt = {}
    for row in checkins or []:
        appt_id = row.get('appointment_id')
        if appt_id is None:
            continue
        kind = str(row.get('kind') or '').strip().lower()
        if not kind:
            continue
        checkins_by_appt.setdefault(appt_id, {})[kind] = _checkin_summary(row)

    items = []
    for row in rows or []:
        legacy = None
        if any(row.get(key) is not None for key in (
                'raw_hasil', 'raw_catat', 'raw_driver', 'raw_plat',
                'raw_jalur', 'raw_tujuan')):
            legacy = {
                'hasil': row.get('raw_hasil') or '',
                'catatan': row.get('raw_catat') or '',
                'driver': row.get('raw_driver') or '',
                'plat': row.get('raw_plat') or '',
                'jalur': row.get('raw_jalur') or '',
                'tujuan': row.get('raw_tujuan') or '',
            }
        items.append({
            'id': row.get('id'),
            'display_id': row.get('display_id') or '',
            'appointment_date': _as_text(row.get('appointment_date')) or '',
            'visit_time': _time_text(row.get('visit_time')),
            'sesi': row.get('sesi') or '',
            'status': row.get('status') or '',
            'nasabah_name': row.get('nasabah_name') or '',
            'alamat': row.get('alamat') or '',
            'area': row.get('area') or '',
            'marketing_name': row.get('marketing_name') or '',
            'marketing_username': row.get('marketing_username') or '',
            'marketing_member': row.get('marketing_member') or '',
            'driver_name': row.get('driver_name') or '',
            'nopol': row.get('nopol') or '',
            'visit_result': row.get('visit_result'),
            'visit_note': row.get('visit_note') or '',
            'completed_at': _as_text(row.get('completed_at')),
            'lat': _as_float(row.get('lat')),
            'lng': _as_float(row.get('lng')),
            'checkins': dict(checkins_by_appt.get(row.get('id'), {})),
            'legacy': legacy,
        })
    return items
```

- [ ] **Step 4: Jalankan tes helper, pastikan hijau**

Run: `python3 -m pytest tests/test_ops_map.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/ops_map.py tests/test_ops_map.py
git commit -m "feat(ops): helper rentang dan payload riwayat peta"
```

---

### Task 2: Endpoint `/api/ops/map` — query riwayat + filter

**Files:**
- Modify: `modules/routes_appointments.py` (impor di baris ~27; endpoint `api_ops_map` di baris ~992)
- Create: `tests/test_ops_map_history_api.py`

**Interfaces:**
- Consumes: `HISTORY_RESULTS`, `resolve_history_range`, `build_history_items` dari Task 1.
- Produces response tambahan:
  - `history: list[dict]` sesuai item Task 1.
  - `history_meta: {'from': str, 'to': str, 'count': int, 'hidden': str}`.
- Query params baru: `history_from`, `history_to`, `history_marketing`, `history_result`, `history_q`.
- `history_result` menerima `ditemui`, `prospek`, `gagal`, `none`; kosong = semua.
- Jika `driver` atau `nopol` aktif: `history = []`, `history_meta.hidden = 'filter_kendaraan'`.

- [ ] **Step 1: Tulis tes endpoint yang gagal**

Buat `tests/test_ops_map_history_api.py`:

```python
"""Tes endpoint peta — layer riwayat kunjungan (APP 2.0)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.log = []
        self.rowcount = 0

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))

    def fetchall(self):
        sql = self.log[-1][0] if self.log else ''
        if 'FROM appointments a' in sql:
            return self.db.get('history', [])
        if 'appointment_id IN (' in sql:
            return self.db.get('history_checkins', [])
        return []

    def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.cursors = []

    def cursor(self, dictionary=True):
        cur = FakeCursor(self.db)
        self.cursors.append(cur)
        return cur

    def close(self):
        pass


HISTORY_ROW = {
    'id': 275, 'display_id': 'APP-275',
    'appointment_date': '2026-12-08', 'visit_time': None, 'sesi': '1',
    'status': 'completed',
    'nasabah_name': 'Vivi', 'alamat': 'Pakuwon',
    'area': 'Surabaya Timur', 'marketing_name': 'YUSIE',
    'marketing_username': 'marketing_yusie_sby', 'marketing_member': '',
    'driver_name': None, 'nopol': None,
    'visit_result': 'gagal', 'visit_note': 'Tidak ketemu',
    'completed_at': '2026-12-08 09:00:00', 'lat': -7.27, 'lng': 112.81,
    'raw_hasil': 'TIDAK KETEMU', 'raw_catat': '-', 'raw_driver': '',
    'raw_plat': '', 'raw_jalur': 'Pakuwon', 'raw_tujuan': '',
}


def _client(monkeypatch, db):
    import modules.routes_appointments as ra
    import modules.config as mc

    conn = FakeConn(db)
    monkeypatch.setattr(ra, 'get_db_connection', lambda: conn)
    monkeypatch.setattr(mc, 'get_db_connection', lambda: conn)
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    ra.register_appointment_routes(app)
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_role'] = 'admin'
        session['user_name'] = 'admin'
        session['full_name'] = 'Admin'
    return client, conn


def _find_sql(conn, needle):
    for cursor in conn.cursors:
        for sql, params in cursor.log:
            if needle in sql:
                return sql, params
    raise AssertionError(f'SQL tidak ditemukan: {needle}')


def test_rentang_dan_filter_riwayat_dikirim_ke_query(monkeypatch):
    client, conn = _client(monkeypatch, {'history': [HISTORY_ROW]})

    r = client.get(
        '/api/ops/map?date=2026-12-08'
        '&history_from=2026-12-02&history_to=2026-12-08'
        '&history_marketing=Yusie&history_result=gagal&history_q=Pakuwon')

    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    assert body['history'][0]['legacy']['hasil'] == 'TIDAK KETEMU'
    assert body['history_meta'] == {
        'from': '2026-12-02', 'to': '2026-12-08',
        'count': 1, 'hidden': '',
    }

    sql, params = _find_sql(conn, 'FROM appointments a')
    assert 'a.appointment_date BETWEEN %s AND %s' in sql
    assert "a.status = 'completed'" in sql
    assert 'a.lat IS NOT NULL' in sql
    assert 'a.lng IS NOT NULL' in sql
    assert 'NOT (a.lat = 0 AND a.lng = 0)' in sql
    assert "NOT (a.appointment_date = %s AND TRIM(COALESCE(a.driver_name, '')) <> '')" in sql
    assert 'LEFT JOIN legacy_app_visits' in sql
    assert 'LOCATE(LOWER(%s)' in sql
    assert params[:3] == ('2026-12-02', '2026-12-08', '2026-12-08')
    assert 'yusie' in params
    assert 'gagal' in params
    assert 'pakuwon' in params


def test_filter_kendaraan_menyembunyikan_riwayat(monkeypatch):
    client, conn = _client(monkeypatch, {'history': [HISTORY_ROW]})

    r = client.get('/api/ops/map?date=2026-12-08&driver=BUDI')

    assert r.status_code == 200
    body = r.get_json()
    assert body['history'] == []
    assert body['history_meta']['hidden'] == 'filter_kendaraan'
    assert not any('FROM appointments a' in sql
                   for cursor in conn.cursors
                   for sql, _ in cursor.log)


def test_rentang_lebih_31_hari_ditolak_400(monkeypatch):
    client, _ = _client(monkeypatch, {})

    r = client.get(
        '/api/ops/map?date=2026-12-08'
        '&history_from=2026-10-01&history_to=2026-12-08')

    assert r.status_code == 400
    assert 'maksimal 31 hari' in r.get_json()['msg']


def test_hasil_riwayat_tidak_valid_ditolak_400(monkeypatch):
    client, _ = _client(monkeypatch, {})

    r = client.get('/api/ops/map?date=2026-12-08&history_result=entah')

    assert r.status_code == 400
    assert 'Hasil riwayat tidak valid' in r.get_json()['msg']
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_ops_map_history_api.py -q`

Expected: FAIL — response belum memuat `history`/`history_meta`, SQL riwayat belum ada.

- [ ] **Step 3: Implementasikan query dan payload di endpoint**

Ubah impor di `modules/routes_appointments.py`:

```python
from modules.ops_map import (
    HISTORY_RESULTS, build_history_items, build_map_payload,
    build_route_history, resolve_history_range,
)
```

Di `api_ops_map`, setelah membaca `date`, `driver`, dan `nopol`, tambahkan parsing sebelum koneksi DB:

```python
history_marketing = str(request.args.get('history_marketing') or '').strip()[:100]
history_result = str(request.args.get('history_result') or '').strip().lower()
history_q = str(request.args.get('history_q') or '').strip()[:100]

if history_result and history_result not in HISTORY_RESULTS:
    return jsonify({'status': 'error',
                    'msg': 'Hasil riwayat tidak valid'}), 400
try:
    history_from, history_to = resolve_history_range(
        date,
        str(request.args.get('history_from') or '').strip(),
        str(request.args.get('history_to') or '').strip(),
    )
except ValueError as exc:
    return jsonify({'status': 'error', 'msg': str(exc)}), 400
```

Setelah query `trip_details` dan sebelum `cursor.close()`, tambahkan:

```python
history = []
history_hidden = ''
if not driver and not nopol:
    history_sql = """
        SELECT a.*,
               l.raw_hasil, l.raw_catat, l.raw_driver, l.raw_plat,
               l.raw_jalur, l.raw_tujuan
        FROM appointments a
        LEFT JOIN legacy_app_visits l ON l.fingerprint = a.legacy_ref
        WHERE a.appointment_date BETWEEN %s AND %s
          AND a.status = 'completed'
          AND a.lat IS NOT NULL AND a.lng IS NOT NULL
          AND NOT (a.lat = 0 AND a.lng = 0)
          AND NOT (a.appointment_date = %s AND TRIM(COALESCE(a.driver_name, '')) <> '')
    """
    history_params = [
        history_from.isoformat(), history_to.isoformat(), date,
    ]
    if history_marketing:
        history_sql += """
          AND LOCATE(LOWER(%s), LOWER(CONCAT_WS(' ',
              a.marketing_name, a.marketing_username,
              a.marketing_member))) > 0
        """
        history_params.append(history_marketing.lower())
    if history_result == 'none':
        history_sql += "\n          AND a.visit_result IS NULL"
    elif history_result:
        history_sql += "\n          AND a.visit_result = %s"
        history_params.append(history_result)
    if history_q:
        history_sql += """
          AND LOCATE(LOWER(%s), LOWER(CONCAT_WS(' ',
              a.display_id, a.nasabah_name, a.alamat))) > 0
        """
        history_params.append(history_q.lower())
    history_sql += "\n        ORDER BY a.appointment_date, a.visit_time, a.id"

    cursor.execute(history_sql, tuple(history_params))
    history_rows = cursor.fetchall()

    history_checkins = []
    history_ids = [row.get('id') for row in history_rows
                   if row.get('id') is not None]
    if history_ids:
        placeholders = ','.join(['%s'] * len(history_ids))
        cursor.execute(
            f"SELECT * FROM appointment_checkins "
            f"WHERE appointment_id IN ({placeholders})",
            tuple(history_ids))
        history_checkins = cursor.fetchall()

    history = build_history_items(history_rows, history_checkins)
else:
    history_hidden = 'filter_kendaraan'
```

Setelah `build_map_payload(...)`, tambahkan:

```python
payload['history'] = history
payload['history_meta'] = {
    'from': history_from.isoformat(),
    'to': history_to.isoformat(),
    'count': len(history),
    'hidden': history_hidden,
}
```

- [ ] **Step 4: Jalankan tes endpoint, pastikan hijau**

Run: `python3 -m pytest tests/test_ops_map_history_api.py tests/test_ops_map.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add modules/routes_appointments.py tests/test_ops_map_history_api.py
git commit -m "feat(ops): endpoint peta mengirim riwayat dengan rentang dan filter"
```

---

### Task 3: Model frontend — marker riwayat + detail

**Files:**
- Modify: `frontend/src/utils/opsMap.js`
- Test: `frontend/src/utils/opsMap.test.js`

**Interfaces:**
- Produces: `buildMapModel(payload, options = {})`; `options.includeHistory` default `true`.
- Produces: `resultLabel(value: str) -> str` (`Ditemui`, `Prospek`, `Gagal`, `Belum ada hasil`).
- Marker riwayat: `{id: 'history-<id>', label, lat, lng, kind: 'history', detail}`.
- Marker rencana/aktual juga mendapat `detail` dengan field:
  `display_id`, `nasabah_name`, `alamat`, `appointment_date`, `sesi`, `visit_time`, `status`, `marketing_name`, `marketing_username`, `marketing_member`, `driver_name`, `nopol`, `visit_result`, `visit_note`, `checkin_kind`, `checkin_recorded_at`, `checkin_accuracy`, `checkin_note`, `checkins`, `legacy`.
- `summary.history` = jumlah item riwayat dengan koordinat valid, terlepas dari toggle.

- [ ] **Step 1: Tulis tes model yang gagal**

Tambahkan ke `frontend/src/utils/opsMap.test.js`:

```js
const PAYLOAD_RIWAYAT = {
  date: '2026-12-08',
  routes: [],
  unassigned: [],
  history: [
    {
      id: 275, display_id: 'APP-275', nasabah_name: 'Vivi',
      alamat: 'Pakuwon', appointment_date: '2026-12-08',
      visit_time: '09:00', sesi: '1', status: 'completed',
      marketing_name: 'YUSIE', marketing_username: 'marketing_yusie_sby',
      driver_name: '', nopol: '', visit_result: 'gagal',
      visit_note: 'Tidak ketemu', lat: -7.27, lng: 112.81,
      checkins: {},
      legacy: { hasil: 'TIDAK KETEMU', catatan: '-', jalur: 'Pakuwon' },
    },
  ],
  history_meta: {
    from: '2026-12-02', to: '2026-12-08', count: 1, hidden: '',
  },
}

describe('riwayat kunjungan', () => {
  it('menyusun marker riwayat beserta detail legacy', () => {
    const model = buildMapModel(PAYLOAD_RIWAYAT)
    const marker = model.markers.find((m) => m.kind === 'history')
    expect(marker).toBeTruthy()
    expect(marker.detail.visit_result).toBe('gagal')
    expect(marker.detail.legacy.hasil).toBe('TIDAK KETEMU')
    expect(model.summary.history).toBe(1)
  })

  it('menyembunyikan marker riwayat tanpa mengubah hitungan', () => {
    const model = buildMapModel(PAYLOAD_RIWAYAT, { includeHistory: false })
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(1)
  })

  it('melewati riwayat tanpa koordinat valid', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].lat = null
    const model = buildMapModel(payload)
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(0)
  })

  it('menganggap koordinat 0,0 tidak valid', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].lat = 0
    payload.history[0].lng = 0
    const model = buildMapModel(payload)
    expect(model.markers.filter((m) => m.kind === 'history')).toHaveLength(0)
    expect(model.summary.history).toBe(0)
  })

  it('detail riwayat tanpa legacy tetap aman', () => {
    const payload = JSON.parse(JSON.stringify(PAYLOAD_RIWAYAT))
    payload.history[0].legacy = null
    payload.history[0].visit_result = null
    const marker = buildMapModel(payload).markers.find((m) => m.kind === 'history')
    expect(marker.detail.legacy).toBeNull()
    expect(resultLabel(marker.detail.visit_result)).toBe('Belum ada hasil')
  })

  it('memberi label hasil kunjungan', () => {
    expect(resultLabel('ditemui')).toBe('Ditemui')
    expect(resultLabel('gagal')).toBe('Gagal')
    expect(resultLabel(null)).toBe('Belum ada hasil')
  })
})
```

Ubah impor di atas file menjadi:

```js
import { buildMapModel, resultLabel } from './opsMap'
```

Tambahkan juga asersi detail pada tes rencana/aktual yang sudah ada:

```js
const planned = model.markers.find((m) => m.kind === 'planned')
expect(planned.detail.alamat).toBe('Jl. Darmo 10')

const actual = model.markers.find((m) => m.kind === 'actual')
expect(actual.detail.checkin_kind).toBe('arrive')
expect(actual.detail.checkin_accuracy).toBe(12)
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npm test --prefix frontend -- --run src/utils/opsMap.test.js`

Expected: FAIL — `resultLabel` belum diekspor; marker riwayat/detail belum ada.

- [ ] **Step 3: Implementasikan `resultLabel` dan perluasan `buildMapModel`**

Di `frontend/src/utils/opsMap.js`, ubah `hasCoord` agar koordinat `0,0` tidak valid:

```js
function hasCoord(lat, lng) {
  return lat !== null && lng !== null && !(lat === 0 && lng === 0)
}
```

Lalu tambahkan:

```js
export function resultLabel(value) {
  if (value === 'ditemui') return 'Ditemui'
  if (value === 'prospek') return 'Prospek'
  if (value === 'gagal') return 'Gagal'
  return 'Belum ada hasil'
}
```

Implementasikan `detailFromStop(stop, kind = '', checkin = null)` yang mengembalikan
**tepat** field di Interfaces: string memakai `stop.<field> || ''`; `checkin_kind`
= `kind`; `checkin_recorded_at`/`checkin_note` dari `checkin`; `checkin_accuracy`
= `checkin?.accuracy ?? null`; `checkins` = `stop.checkins || {}`; `legacy` =
`stop.legacy || null`.

Ubah signature menjadi `export function buildMapModel(payload, options = {})` dan set
`const includeHistory = options.includeHistory !== false`.

Pada marker `planned`, tambahkan `detail: detailFromStop(stop)`.
Pada marker `actual`, tambahkan `detail: detailFromStop(stop, kind, c)`.

Setelah loop rute selesai, tambahkan:

```js
const historyItems = payload?.history || []
let historyCount = 0
for (const item of historyItems) {
  const lat = num(item.lat)
  const lng = num(item.lng)
  if (!hasCoord(lat, lng)) continue
  historyCount += 1
  if (!includeHistory) continue
  markers.push({
    id: `history-${item.id}`,
    label: item.nasabah_name || item.display_id || '',
    lat,
    lng,
    kind: 'history',
    detail: detailFromStop(item),
  })
}
```

Tambahkan `history: historyCount` ke objek `summary`.

- [ ] **Step 4: Jalankan tes model, pastikan hijau**

Run: `npm test --prefix frontend -- --run src/utils/opsMap.test.js`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/utils/opsMap.js frontend/src/utils/opsMap.test.js
git commit -m "feat(peta): model marker riwayat dan detail kunjungan"
```

---

### Task 4: Tampilan peta — filter riwayat dan popup detail

**Files:**
- Modify: `frontend/src/views/OpsMapView.vue`
- Test: `frontend/src/views/OpsMapView.test.js`

**Interfaces:**
- Consumes: `buildMapModel(payload, { includeHistory })` dan `resultLabel()` dari Task 3.
- Mengirim params: `date`, `driver`, `nopol`, `history_from`, `history_to`, `history_marketing`, `history_result`, `history_q`.
- Checkbox `data-field="show-history"` default dicentang.
- Input filter: `data-field="hist-marketing"`, `data-field="hist-result"`, `data-field="hist-q"`; tanggal memakai input `type="date"`.

- [ ] **Step 1: Tulis/perbarui tes view yang gagal**

Di `frontend/src/views/OpsMapView.test.js`, tambahkan `history` dan `history_meta` ke `PAYLOAD`:

```js
history: [
  {
    id: 275, display_id: 'APP-275', nasabah_name: 'Vivi',
    alamat: 'Pakuwon', appointment_date: '2026-12-08',
    visit_time: '09:00', sesi: '1', status: 'completed',
    marketing_name: 'YUSIE', driver_name: '', nopol: '',
    visit_result: 'gagal', visit_note: 'Tidak ketemu',
    lat: -7.27, lng: 112.81, checkins: {},
    legacy: { hasil: 'TIDAK KETEMU', catatan: '-', jalur: 'Pakuwon' },
  },
],
history_meta: {
  from: '2026-12-02', to: '2026-12-08', count: 1, hidden: '',
},
```

Perbarui tes filter agar cocok dengan params baru:

```js
expect(last[1].params).toEqual({
  date: '2026-12-09', driver: 'ANI', nopol: 'B 2 Y',
  history_from: expect.any(String), history_to: expect.any(String),
  history_marketing: '', history_result: '', history_q: '',
})
```

Tambahkan tes baru:

```js
it('mengirim filter riwayat dan menampilkan jumlahnya', async () => {
  mockApi()
  const w = mount(OpsMapView)
  await flushPromises()

  await w.find('input[data-field="hist-marketing"]').setValue('Yusie')
  await w.find('select[data-field="hist-result"]').setValue('gagal')
  await w.find('input[data-field="hist-q"]').setValue('Pakuwon')
  const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
  await btn.trigger('click')
  await flushPromises()

  const last = apiMock.mock.calls.filter(([p]) => p === '/api/ops/map').pop()
  expect(last[1].params).toEqual(expect.objectContaining({
    history_marketing: 'Yusie',
    history_result: 'gagal',
    history_q: 'Pakuwon',
  }))
  expect(w.text()).toContain('1 riwayat')
  expect(w.find('input[data-field="show-history"]').element.checked).toBe(true)
  w.unmount()
})

it('popup riwayat menampilkan hasil, catatan, dan data legacy', async () => {
  mockApi()
  const w = mount(OpsMapView)
  await flushPromises()
  await flushPromises()

  const popup = leafletCalls.popups.find(
    (el) => el && el.textContent && el.textContent.includes('TIDAK KETEMU'))
  expect(popup).toBeTruthy()
  expect(popup.textContent).toContain('Selesai')
  expect(popup.textContent).toContain('Gagal')
  expect(popup.textContent).toContain('Tidak ketemu')
  expect(popup.textContent).toContain('Pakuwon')
  w.unmount()
})

it('memberi catatan saat riwayat disembunyikan oleh filter kendaraan', async () => {
  mockApi({
    ...PAYLOAD,
    routes: [],
    history: [],
    history_meta: {
      from: '2026-12-02', to: '2026-12-08', count: 0,
      hidden: 'filter_kendaraan',
    },
  })
  const w = mount(OpsMapView)
  await flushPromises()

  await w.find('input[data-field="driver"]').setValue('BUDI')
  const btn = w.findAll('button').find((b) => b.text().includes('Tampilkan'))
  await btn.trigger('click')
  await flushPromises()

  expect(w.text()).toContain('Riwayat disembunyikan')
  expect(w.find('input[data-field="show-history"]').element.disabled).toBe(true)
  w.unmount()
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npm test --prefix frontend -- --run src/views/OpsMapView.test.js`

Expected: FAIL — kontrol/filter/popup detail belum ada.

- [ ] **Step 3: Implementasikan kontrol, layer, dan popup detail**

Di `<script setup>`:

1. Impor `computed` dari `vue` dan `resultLabel` dari `../utils/opsMap`.
2. Tambahkan ref:

```js
function isoDaysAgo(days) {
  const d = new Date()
  d.setDate(d.getDate() - days)
  return d.toISOString().slice(0, 10)
}

const showHistory = ref(true)
const histFrom = ref(isoDaysAgo(6))
const histTo = ref(today)
const histMarketing = ref('')
const histResult = ref('')
const histQ = ref('')
const vehicleFilterActive = computed(
  () => !!(driver.value.trim() || nopol.value.trim()))
```

3. Perluas params `load()`:

```js
params: {
  date: date.value, driver: driver.value, nopol: nopol.value,
  history_from: histFrom.value, history_to: histTo.value,
  history_marketing: histMarketing.value,
  history_result: histResult.value,
  history_q: histQ.value,
},
```

4. Ubah `renderMap()`:

```js
const model = buildMapModel(payload.value, {
  includeHistory: showHistory.value,
})
```

Tambahkan `historyBounds` dan pakai sebagai fallback `fitBounds`:

```js
const historyBounds = []
// di dalam loop marker:
if (m.kind === 'history') historyBounds.push([m.lat, m.lng])
// setelah loop:
const focus = bounds.length ? bounds : historyBounds
if (focus.length) {
  const box = L.latLngBounds(focus)
  if (box.isValid()) map.fitBounds(box.pad(0.2))
}
```

5. Tambahkan helper popup. Wajib memakai DOM + `textContent`:

```js
function addRow(parent, label, value) {
  if (value === null || value === undefined || value === '') return
  const row = document.createElement('div')
  row.style.fontSize = '12px'
  const strong = document.createElement('strong')
  strong.textContent = `${label}: `
  const span = document.createElement('span')
  span.textContent = String(value)
  row.append(strong, span)
  parent.append(row)
}
```

- `fmtCheckins(checkins)`: untuk `arrive`/`done`, hasilkan `Tiba/Selesai HH:MM`,
  tambahkan ` (N m)` bila akurasi ada dan ` — note` bila ada; gabung ` · `.
  Ambil jam dari `slice(11, 16)` bila string ≥ 16 karakter, selain itu
  `slice(0, 5)`.
- `fmtLegacy(legacy)`: gabung `HASIL <hasil>`, `CATAT <catatan>`,
  `JALUR <jalur>` yang tidak kosong dengan ` · `; `null` → `''`.
- `statusLabel(value)`: `completed→Selesai`, `assigned→Ditugaskan`,
  `scheduled→Terjadwal`, `cancelled→Dibatalkan`; lainnya nilai asli.
- `buildPopup(m)`: `const d = m.detail || {}`; judul `Selesai/Tiba <display_id>`
  untuk marker `actual`, selain itu `nasabah_name || display_id || label`.
  Baris berurutan: `Riwayat: Kunjungan selesai` (hanya history), `ID`, `Jadwal`
  (`appointment_date · visit_time · Sesi <sesi>`), `Alamat`, `Marketing`
  (`marketing_name || marketing_username || marketing_member`), `Driver`
  (`driver_name · nopol`), `Status`, `Hasil` (`resultLabel`), `Catatan`
  (`visit_note`), `Aktual` (hanya actual: waktu · `Akurasi N m` · note),
  `Check-in` (`fmtCheckins`), `Data lama` (`fmtLegacy`), `Koordinat`.
  Semua nilai lewat `addRow`; kembalikan elemen `popup`.

6. Ganti pembuatan popup di `renderMap()` dari `title/coords` menjadi
   `.bindPopup(buildPopup(m))`. Marker `history` memakai HTML `✓`; CSS:

```css
.ops-pin-history { background: #6b7280; }
```

7. Di template, tambahkan card filter riwayat setelah card filter utama:

```html
<div class="card card-pad" style="margin-bottom:16px;">
  <div class="row" style="align-items:flex-end;">
    <label class="muted" style="display:flex;gap:6px;align-items:center;">
      <input type="checkbox" data-field="show-history"
        v-model="showHistory" :disabled="vehicleFilterActive"
        @change="renderMap" />
      Tampilkan riwayat kunjungan
    </label>
    <div class="field" style="margin:0;"><label>Dari</label>
      <input class="input" type="date" v-model="histFrom" />
    </div>
    <div class="field" style="margin:0;"><label>Sampai</label>
      <input class="input" type="date" v-model="histTo" />
    </div>
    <div class="field" style="margin:0;"><label>Marketing</label>
      <input class="input" data-field="hist-marketing" v-model="histMarketing"
        placeholder="Semua marketing" />
    </div>
    <div class="field" style="margin:0;"><label>Hasil</label>
      <select class="input" data-field="hist-result" v-model="histResult">
        <option value="">Semua hasil</option>
        <option value="ditemui">Ditemui</option>
        <option value="prospek">Prospek</option>
        <option value="gagal">Gagal</option>
        <option value="none">Belum ada hasil</option>
      </select>
    </div>
    <div class="field" style="margin:0;"><label>Cari</label>
      <input class="input" data-field="hist-q" v-model="histQ"
        placeholder="Nasabah / alamat / ID" />
    </div>
  </div>
  <div class="muted" style="font-size:11px;margin-top:8px;">
    Maks. 31 hari · hanya kunjungan selesai berkoordinat.
    <span v-if="vehicleFilterActive">
      Riwayat disembunyikan saat filter driver/nopol aktif.
    </span>
  </div>
</div>
```

8. Tambahkan jumlah riwayat ke ringkasan:

```html
<span>🕘 {{ (payload.history || []).length }} riwayat</span>
```

- [ ] **Step 4: Jalankan tes view, pastikan hijau**

Run: `npm test --prefix frontend -- --run src/views/OpsMapView.test.js src/utils/opsMap.test.js`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/OpsMapView.vue frontend/src/views/OpsMapView.test.js
git commit -m "feat(peta): layer riwayat dengan filter dan popup detail"
```

---

### Task 5: Rilis v2.145.0, verifikasi, dan PR

**Files:**
- Modify: `CHANGELOG.md`
- Modify: `docs/DEVELOPER.md`
- Modify (otomatis): 7 titik stamp lewat `scripts/bump_version.py`

**Interfaces:**
- Consumes: semua task sebelumnya.
- Produces: branch siap PR; deploy belum dijalankan tanpa persetujuan eksplisit.

- [ ] **Step 1: Tambahkan entri CHANGELOG di atas**

```markdown
## v2.145.0 — 8 Desember 2026 (Peta: layer riwayat kunjungan & filter)

- **Layer riwayat kunjungan** — peta menampilkan kunjungan selesai berkoordinat
  sebagai layer abu-abu yang bisa dinyalakan/dimatikan; rute aktif tetap per
  tanggal.
- **Rentang & filter riwayat** — rentang maks. 31 hari, filter marketing,
  hasil kunjungan, dan pencarian nasabah/alamat/ID; layer disembunyikan saat
  filter driver/nopol aktif.
- **Detail klik informatif** — popup marker menampilkan jadwal, marketing,
  status/hasil, catatan, driver/nopol, check-in tiba/selesai, dan data mentah
  legacy (HASIL/CATAT/JALUR).
```

- [ ] **Step 2: Perbarui dokumentasi API di `docs/DEVELOPER.md`**

Pada bullet **APP 2.0**, tambahkan setelah `GET /api/ops/map`:

```text
Peta juga menerima `history_from`, `history_to`, `history_marketing`,
`history_result`, dan `history_q`; response menambah `history` +
`history_meta` untuk layer kunjungan selesai (maks. 31 hari).
```

- [ ] **Step 3: Stamp versi**

```bash
python3 scripts/bump_version.py v2.145.0
python3 scripts/check_version_stamps.py
```

Expected: semua stamp `v2.145.0`, tidak ada mismatch.

- [ ] **Step 4: Jalankan verifikasi lengkap**

```bash
python3 -m pytest tests/test_ops_map.py tests/test_ops_map_history_api.py -q
npm test --prefix frontend -- --run src/utils/opsMap.test.js src/views/OpsMapView.test.js
npm run lint --prefix frontend
npm run build --prefix frontend
python3 scripts/check_version_stamps.py
```

Expected: semua PASS; build sukses.

- [ ] **Step 5: Commit rilis**

```bash
git add CHANGELOG.md docs/DEVELOPER.md modules/company_identity.py \
  modules/pdf_generator.py frontend/src/stores/identity.js \
  frontend/public/sw.js docs/internal/USER_LIST.md guides/USER_GUIDE.md
git commit -m "chore(release): v2.145.0 — layer riwayat dan filter peta"
```

- [ ] **Step 6: Push branch dan buka PR**

```bash
git push -u github feat/peta-riwayat-kunjungan
```

Buat PR ke `main` dengan judul:
`feat(peta): layer riwayat kunjungan + filter + detail`

Tunggu CI Backend, Frontend, E2E, dan Trivy hijau. Jangan merge atau deploy
tanpa persetujuan user.

---

## Deploy Gate (setelah persetujuan eksplisit)

Hanya jalankan setelah user menyetujui deploy:

1. Backup DB pra-deploy ke `/home/it-ef/backups/` dan verifikasi gzip.
2. Di server: `git fetch origin && git checkout main && git merge --ff-only origin/main`.
3. `docker compose build web && docker compose up -d --no-deps web`.
4. Cek `/api/health`: `repo_version` dan `running_version` = `v2.145.0`, `stale=false`.
5. Smoke test dengan sesi admin:
   - `GET /api/ops/map?date=<tanggal sampel>&history_from=<7 hari>&history_to=<tanggal>` → `history` terisi, `history_meta.count` sesuai.
   - `GET /api/ops/map?date=<tanggal>&driver=<nama>` → `history=[]`, `hidden='filter_kendaraan'`.
6. Cek `/app/ops-map` 200 dan marker riwayat bisa diklik.
