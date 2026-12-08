# APP 2.0 — Operasional & Peta Rute (L1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menyambungkan rencana kunjungan marketing, penugasan kendaraan, realisasi driver, dan peta rute harian dalam satu alur WorkHub.

**Architecture:** Perluas modul `appointments` yang ada dengan master jalur, penugasan `driver + nopol`, tabel check-in per titik, dan endpoint peta. `trip_masters`/`trip_details` tetap menjadi sumber data km/BBM; peta hanya membaca dan menggabungkan. Tidak ada aplikasi atau modul transport terpisah.

**Tech Stack:** Flask + MariaDB (master & DB cabang), pytest, Vue 3 `<script setup>` + Vitest, Leaflet 1.9 + OpenStreetMap, `modules/geocode.py` (Nominatim).

**Spec:** `docs/superpowers/specs/2026-12-08-app-2-0-kunjungan-kendaraan-gis-design.md`

## Global Constraints

- Skema hanya **aditif**: tabel baru, kolom nullable, index baru. Tidak ada `DROP`, rename, atau perubahan enum.
- Tidak mengubah model role atau matriks akses. Endpoint baru memakai `role_required` yang sudah ada.
- Tidak ada deploy produksi/NAS; seluruh pekerjaan berhenti di branch + PR.
- TDD: setiap task dimulai dari tes merah, lalu implementasi minimal, lalu hijau.
- Migrasi skema harus **idempoten** dan aman dijalankan tiap startup untuk master maupun DB cabang.
- `appointments` tetap sumber kebenaran kunjungan; `trip_masters`/`trip_details` tetap sumber kebenaran km/BBM.
- `<script setup>`: jangan menghapus binding/import yang masih dipakai template.
- Sebelum rilis: `python3 -m pytest`, `bash scripts/check_version_stamps.py`, `npm run lint`, `npm test`, `npm run build` semuanya hijau.
- Versi rilis akhir: **v2.144.0**, di-stamp lewat `python3 scripts/bump_version.py v2.144.0` (7 titik).
- GPS hanya diambil saat aksi check-in/out; tidak ada pelacakan background.

## Rulings

1. **Impor legacy lewat CLI admin**, bukan endpoint UI. Ini migrasi sekali jalan; CLI lebih aman dan mudah di-dry-run. Endpoint/UI arsip menyusul bila dibutuhkan.
2. **Chief driver mendapat endpoint baru `/api/vehicles/assignable`** (hanya `nopol` + `vehicle_type`) daripada memperluas akses `/api/vehicles` yang sekarang khusus GA/finance/admin.
3. **Check-in `done` dicatat di alur `driver-complete` yang sudah ada**, bukan endpoint baru. Dengan begitu hanya ada satu jalur finalisasi appointment.
4. **Status `en_route`/`arrived` tidak menjadi enum baru**; diturunkan dari ada/tidaknya check-in dan `status` appointment. `TIDAK KETEMU` dipetakan ke `visit_result='gagal'`.
5. **Master jalur = 32 entri** (31 area + `LUAR KOTA`), sesuai isi `Jalur` di master legacy.

## Review Focus

- Alamat tanpa koordinat (geocode gagal/timeout): appointment tetap tersimpan, peta melewati marker tanpa error.
- `visit_time` tidak konsisten (`9:00`, `09:00`, kosong): normalisasi tidak crash dan tidak menggeser sesi.
- Check-in `arrive` dikirim ulang (retry/offline): hasilnya update, bukan baris ganda.
- Driver mencoba check-in appointment milik driver lain: ditolak 403, bukan 200.
- Baris legacy tanpa tanggal/jam/koridor dikenal: masuk karantina/laporan, bukan menggagalkan seluruh impor.
- Dua appointment dengan nopol sama pada jam yang beririsan: assign ditolak 409 dengan menyebut appointment bentrok.
- Peta menerima appointment tanpa `lat/lng` dan trip tanpa `trip_details`: payload tetap valid dan UI menampilkan daftar tanpa garis.

---

### Task 1: Master jalur — skema + helper murni

**Files:**
- Create: `modules/route_corridors.py`
- Modify: `modules/appointments_schema.py` (tambahkan tabel + seed di akhir `ensure_appointments_schema`)
- Test: `tests/test_route_corridors.py`

**Interfaces:**
- Produces: `DEFAULT_CORRIDORS: tuple[str, ...]` (32 nama), `normalize_corridor_name(value: str) -> str`, `resolve_corridor(value: str, corridors: list[dict]) -> dict | None`.
- `corridors` item: `{'id': int, 'name': str, 'aliases': list[str]}`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
# tests/test_route_corridors.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from modules.route_corridors import DEFAULT_CORRIDORS, normalize_corridor_name, resolve_corridor

def test_default_corridors_32_termasuk_luar_kota():
    assert len(DEFAULT_CORRIDORS) == 32
    assert 'Luar Kota' in DEFAULT_CORRIDORS
    assert 'Perak' in DEFAULT_CORRIDORS

def test_normalize_case_dan_spasi():
    assert normalize_corridor_name('  KENJERAN ') == 'kenjeran'
    assert normalize_corridor_name('Mayjen   S') == 'mayjen s'

def test_resolve_nama_dan_alias():
    rows = [{'id': 7, 'name': 'Perak', 'aliases': ['perak barat']}]
    assert resolve_corridor('PERAK', rows)['id'] == 7
    assert resolve_corridor('perak barat', rows)['id'] == 7
    assert resolve_corridor('tidak ada', rows) is None
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_route_corridors.py -v`
Expected: FAIL — `ModuleNotFoundError: modules.route_corridors`

- [ ] **Step 3: Implementasikan helper + skema**

`modules/route_corridors.py`:

```python
"""Master jalur (koridor) appointment — murni, tanpa DB/Flask."""
DEFAULT_CORRIDORS = (
    'Ketintang', 'Rungkut', 'Kenjeran', 'Mayjen S', 'Perak',
    'Gresik Kota', 'Gresik Cerme', 'Sidoarjo Kota', 'Malang Kota',
    'Sampang', 'Bangkalan', 'Pamekasan', 'Sumenep', 'Pasuruan',
    'Pandaan', 'Malang Khusus Batu', 'Lamongan', 'Tuban', 'Bojonegoro',
    'Mojokerto', 'Jombang', 'Kediri', 'Nganjuk', 'Jember', 'Probolinggo',
    'Tulungagung', 'Lumajang', 'Situbondo', 'Madiun', 'Bondowoso',
    'Blitar', 'Luar Kota',
)

def normalize_corridor_name(value):
    return ' '.join(str(value or '').strip().lower().split())

def resolve_corridor(value, corridors):
    key = normalize_corridor_name(value)
    if not key:
        return None
    for row in corridors:
        if normalize_corridor_name(row.get('name')) == key:
            return row
        for alias in row.get('aliases') or []:
            if normalize_corridor_name(alias) == key:
                return row
    return None
```

Di `modules/appointments_schema.py`, tambahkan sebelum penutupan fungsi:

```sql
CREATE TABLE IF NOT EXISTS route_corridors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    branch_code VARCHAR(20) NOT NULL DEFAULT 'SBY',
    name VARCHAR(100) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_corridor_branch_name (branch_code, name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS route_corridor_aliases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    corridor_id INT NOT NULL,
    alias VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_corridor_alias (corridor_id, alias),
    INDEX idx_alias (alias)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

Seed 32 nama dengan `INSERT IGNORE INTO route_corridors (branch_code, name) VALUES ('SBY', %s)` untuk setiap `DEFAULT_CORRIDORS`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_route_corridors.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add modules/route_corridors.py modules/appointments_schema.py tests/test_route_corridors.py
git commit -m "feat(app): master jalur koridor + seed 32 entri"
```

---

### Task 2: API master jalur

**Files:**
- Create: `modules/routes_corridors.py`
- Modify: `app.py` (import + register setelah `register_appointment_routes(app)`)
- Test: `tests/test_corridors_api.py`

**Interfaces:**
- Produces: `register_corridor_routes(app)`.
- Endpoints: `GET /api/corridors` → `{'data': [{'id','name','aliases'}]}`; `GET /api/corridors/resolve?q=` → `{'corridor': {...}|None}`; `POST /api/corridors` `{name}`; `PATCH /api/corridors/<id>` `{name?, is_active?}`.

- [ ] **Step 1: Tulis tes yang gagal** (pola `FakeConn` dari `tests/test_appointments_history.py`)

```python
# tests/test_corridors_api.py
def test_get_corridors_mengembalikan_daftar(monkeypatch):
    # fake cursor: SELECT route_corridors -> [{'id':1,'name':'Perak','is_active':1}]
    # fake cursor: SELECT aliases -> []
    # login sebagai marketing
    r = client.get('/api/corridors')
    assert r.status_code == 200
    assert r.get_json()['data'][0]['name'] == 'Perak'

def test_marketing_tidak_boleh_tambah_corridor(monkeypatch):
    r = client.post('/api/corridors', json={'name': 'Baru'})
    assert r.status_code == 403

def test_resolve_alias(monkeypatch):
    r = client.get('/api/corridors/resolve?q=KENJERAN')
    assert r.get_json()['corridor']['id'] == 3
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_corridors_api.py -v`
Expected: FAIL — 404 (route belum ada)

- [ ] **Step 3: Implementasikan route**

`register_corridor_routes(app)` mendaftarkan empat endpoint. Branch code: `session.get('branch_code') or 'SBY'`. `GET` membaca koridor + alias (dua query, gabungkan di Python). `POST`/`PATCH` memakai `@role_required(['ga', 'admin'])`; validasi nama tidak kosong dan unik. Semua tulis memanggil `log_activity_async`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_corridors_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/routes_corridors.py app.py tests/test_corridors_api.py
git commit -m "feat(app): API master jalur koridor"
```

---

### Task 3: Kolom appointment + terima `corridor_id`

**Files:**
- Modify: `modules/appointments_schema.py` (4 kolom + unique index)
- Modify: `modules/routes_appointments.py` (`api_create_appointments`, `api_update_appointment`)
- Test: `tests/test_appointments_corridor.py`

**Interfaces:**
- `appointments` bertambah: `corridor_id INT NULL`, `nopol VARCHAR(20) NULL`, `assigned_at DATETIME NULL`, `legacy_ref VARCHAR(40) NULL`.
- `POST /api/appointments` menerima `corridor_id` (int) atau `corridor` (nama/alias). `PATCH /api/appointments/<id>` (marketing) menerima `corridor_id`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
def test_create_menyimpan_corridor_id(monkeypatch):
    # fake DB + POST {'nasabah_name':'A','alamat':'Jl. Darmo','corridor_id':7,...}
    # assert INSERT appointments memuat corridor_id dan params memuat 7

def test_create_corridor_tidak_dikenal_ditolak(monkeypatch):
    # corridor_id=9999 -> 400, tidak ada INSERT
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_appointments_corridor.py -v`
Expected: FAIL — `corridor_id` tidak ada di SQL/params

- [ ] **Step 3: Implementasikan**

Schema (guarded `_run`, pola yang ada):

```sql
ALTER TABLE appointments ADD COLUMN corridor_id INT NULL
ALTER TABLE appointments ADD COLUMN nopol VARCHAR(20) NULL
ALTER TABLE appointments ADD COLUMN assigned_at DATETIME NULL
ALTER TABLE appointments ADD COLUMN legacy_ref VARCHAR(40) NULL
CREATE UNIQUE INDEX uq_appointments_legacy_ref ON appointments (legacy_ref)
```

Di create: resolve `corridor_id` eksplisit atau `corridor` lewat `resolve_corridor`; bila diberikan tapi tidak ketemu → `400 {'status':'error','msg':'Jalur tidak valid'}`. Tambahkan kolom ke `INSERT` setelah `area`.

Di PATCH marketing: izinkan `corridor_id` pada daftar field; validasi dengan query `SELECT id FROM route_corridors WHERE id=%s`; invalid → 400.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_appointments_corridor.py tests/test_appointments.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/appointments_schema.py modules/routes_appointments.py tests/test_appointments_corridor.py
git commit -m "feat(app): appointment menyimpan jalur dan kendaraan"
```

---

### Task 4: UI marketing — pilih jalur

**Files:**
- Modify: `frontend/src/views/dashboard/MarketingDashboard.vue`
- Test: `frontend/src/views/dashboard/MarketingDashboard.test.js`

**Interfaces:**
- Memakai `GET /api/corridors`; field form baru `corridor_id` (string di select, dikirim sebagai number).

- [ ] **Step 1: Tambahkan tes yang gagal**

```js
it('menampilkan pilihan jalur dan mengirim corridor_id', async () => {
  apiMock.mockImplementation((path) => {
    if (path === '/api/corridors') return Promise.resolve({ data: [{ id: 3, name: 'Perak' }] })
    if (path === '/api/appointments') return Promise.resolve(APPS)
    return Promise.resolve({ status: 'success', msg: 'Tersimpan' })
  })
  const w = mount(MarketingDashboard)
  await flushPromises()
  const sel = w.find('select[data-field="corridor_id"]')
  expect(sel.exists()).toBe(true)
  await sel.setValue('3')
  await w.find('input[placeholder="Nama nasabah"]').setValue('Nasabah Baru')
  await w.find('input[placeholder="Anggota tim yang memprospek"]').setValue('Yusie')
  await w.find('input[placeholder="Alamat calon nasabah"]').setValue('Jl. Darmo 10')
  await w.find('form').trigger('submit.prevent')
  await flushPromises()
  const body = apiMock.mock.calls.find((c) => c[0] === '/api/appointments' && c[1]?.method === 'POST')[1].body
  expect(body[0]).toEqual(expect.objectContaining({ corridor_id: 3 }))
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npx vitest run src/views/dashboard/MarketingDashboard.test.js`
Expected: FAIL — select tidak ditemukan

- [ ] **Step 3: Implementasikan**

Tambah `const corridors = ref([])`, `loadCorridors()` dari `/api/corridors` saat `onMounted`, dan `corridor_id: ''` pada `form` serta `editForm`. Render:

```html
<select class="select" data-field="corridor_id" v-model="form.corridor_id">
  <option value="">— Pilih jalur —</option>
  <option v-for="c in corridors" :key="c.id" :value="String(c.id)">{{ c.name }}</option>
</select>
```

Saat submit, kirim `corridor_id: form.value.corridor_id ? Number(form.value.corridor_id) : null`. Lakukan hal sama pada modal edit.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `npx vitest run src/views/dashboard/MarketingDashboard.test.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/dashboard/MarketingDashboard.vue frontend/src/views/dashboard/MarketingDashboard.test.js
git commit -m "feat(app): marketing memilih jalur dari master"
```

---

### Task 5: Deteksi bentrok driver/kendaraan

**Files:**
- Create: `modules/appointment_conflicts.py`
- Test: `tests/test_appointment_conflicts.py`

**Interfaces:**
- Produces: `time_to_minutes(value) -> int | None`, `find_assignment_conflict(candidate: dict, existing: list[dict], buffer_minutes: int = 15) -> dict | None`.
- `candidate`/`existing` keys: `id`, `display_id`, `appointment_date`, `sesi`, `visit_time`, `driver_name`, `nopol`, `status`.
- Return: `{'kind': 'driver'|'nopol', 'id': int, 'display_id': str}`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
from modules.appointment_conflicts import find_assignment_conflict, time_to_minutes

def test_jam_normal_dan_satu_digit():
    assert time_to_minutes('09:00') == 540
    assert time_to_minutes('9:00') == 540
    assert time_to_minutes(None) is None

def test_driver_bentrok_pada_jam_beririsan():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:30', 'driver_name': 'BUDI', 'nopol': None}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows)['kind'] == 'driver'

def test_nopol_bentrok_walau_driver_beda():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:30', 'driver_name': 'ANI', 'nopol': 'B 1 X'}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows)['kind'] == 'nopol'

def test_tanpa_visit_time_pakai_jam_sesi():
    cand = {'id': 2, 'appointment_date': '2026-12-08', 'sesi': '2', 'visit_time': None, 'driver_name': 'BUDI', 'nopol': None}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '2', 'visit_time': '14:45', 'driver_name': 'BUDI', 'nopol': None, 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows) is not None

def test_tanggal_beda_tidak_bentrok():
    cand = {'id': 2, 'appointment_date': '2026-12-09', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X'}
    rows = [{'id': 1, 'display_id': 'APP-1', 'appointment_date': '2026-12-08', 'sesi': '1', 'visit_time': '09:00', 'driver_name': 'BUDI', 'nopol': 'B 1 X', 'status': 'assigned'}]
    assert find_assignment_conflict(cand, rows) is None
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_appointment_conflicts.py -v`
Expected: FAIL — module tidak ada

- [ ] **Step 3: Implementasikan**

Aturan: durasi kunjungan 60 menit; jam default sesi `1='08:30'`, `2='14:30'`; bentrok bila `same_day and same_driver_or_nopol and start_a < end_b + buffer and start_b < end_a + buffer`. Abaikan baris `cancelled` dan baris dengan `id` sama. Return konflik pertama (driver diprioritaskan).

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_appointment_conflicts.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/appointment_conflicts.py tests/test_appointment_conflicts.py
git commit -m "feat(app): deteksi bentrok driver dan kendaraan"
```

---

### Task 6: Assign driver + nopol dengan validasi bentrok

**Files:**
- Modify: `modules/routes_appointments.py` (`api_assign_appointment`, `api_unassign_appointment`)
- Modify: `modules/routes_api_master.py` (endpoint `/api/vehicles/assignable`)
- Test: `tests/test_appointment_assign_conflict.py`

**Interfaces:**
- `POST /api/appointments/<id>/assign` body: `{driver_name, nopol?, driver_note?}`.
- `GET /api/vehicles/assignable` → `[{'nopol': str, 'vehicle_type': str}]`, roles `chief_driver`, `ga`, `admin`.
- Konflik → `409 {'status':'error','msg':'Bentrok dengan APP-1 (driver BUDI, nopol B 1 X)'}`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
def test_assign_bentrok_ditolak_tanpa_update(monkeypatch):
    # fake DB: appointment id=2 jam 09:30; existing id=1 jam 09:00 driver BUDI
    # POST {'driver_name':'BUDI'} -> 409; tidak ada UPDATE appointments

def test_assign_sukses_menyimpan_nopol_dan_assigned_at(monkeypatch):
    # POST {'driver_name':'ANI','nopol':'B 1 X'} -> 200; UPDATE memuat nopol, assigned_at=NOW()
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_appointment_assign_conflict.py -v`
Expected: FAIL — belum ada pengecekan bentrok

- [ ] **Step 3: Implementasikan**

Di assign: validasi `drivers`, lalu jika `nopol` diisi validasi `vehicles` aktif. Ambil baris satu tanggal:

```sql
SELECT id, display_id, appointment_date, sesi, visit_time, driver_name, nopol, status
FROM appointments
WHERE appointment_date=%s AND status IN ('scheduled','assigned') AND id<>%s
```

Panggil `find_assignment_conflict`; jika ada → 409 dan jangan UPDATE. UPDATE menjadi:

```sql
UPDATE appointments
SET driver_name=%s, nopol=%s, driver_note=%s, status='assigned', assigned_at=NOW(), updated_at=NOW()
WHERE id=%s
```

`unassign` juga mengosongkan `nopol` dan `assigned_at`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_appointment_assign_conflict.py tests/test_appointments.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/routes_appointments.py modules/routes_api_master.py tests/test_appointment_assign_conflict.py
git commit -m "feat(app): assign kendaraan dengan cek bentrok"
```

---

### Task 7: UI chief driver — pilih kendaraan

**Files:**
- Modify: `frontend/src/views/dashboard/ChiefDriverDashboard.vue`
- Test: `frontend/src/views/dashboard/ChiefDriverDashboard.test.js`

**Interfaces:**
- Memakai `GET /api/vehicles/assignable`; assign mengirim `nopol`.

- [ ] **Step 1: Tambahkan tes yang gagal**

```js
it('memuat kendaraan dan mengirim nopol saat assign', async () => {
  apiMock.mockImplementation((path) => {
    if (path === '/api/vehicles/assignable') return Promise.resolve([{ nopol: 'B 1 X', vehicle_type: 'AVANZA' }])
    if (path === '/api/appointments') return Promise.resolve({ data: APPS, suggestions: {} })
    return Promise.resolve({ status: 'success', msg: 'OK' })
  })
  const w = mountView()
  await flushPromises()
  expect(w.text()).toContain('B 1 X')
  // pilih driver + nopol lalu klik assign
  // assert body POST memuat { driver_name, nopol: 'B 1 X' }
})

it('menampilkan pesan bentrok 409', async () => {
  // assign menolak dengan Error('Bentrok dengan APP-1 ...') -> teks tampil
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npx vitest run src/views/dashboard/ChiefDriverDashboard.test.js`
Expected: FAIL — select nopol tidak ada

- [ ] **Step 3: Implementasikan**

Tambah `vehicles = ref([])`, muat dari `/api/vehicles/assignable`, select `nopol` di dialog assign, kirim `nopol` pada body. Tampilkan `e.message` dari kegagalan assign (409) apa adanya.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `npx vitest run src/views/dashboard/ChiefDriverDashboard.test.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/dashboard/ChiefDriverDashboard.vue frontend/src/views/dashboard/ChiefDriverDashboard.test.js
git commit -m "feat(app): chief driver memilih kendaraan"
```

---

### Task 8: Tabel check-in + endpoint `arrive` + `done` di driver-complete

**Files:**
- Modify: `modules/appointments_schema.py` (tabel `appointment_checkins`)
- Create: `modules/appointment_checkins.py`
- Modify: `modules/routes_appointments.py` (`_finalize_appointment_complete`, `api_driver_complete_appointment`, endpoint baru `arrive`)
- Test: `tests/test_appointment_checkins.py`

**Interfaces:**
- `record_checkin(cursor, appointment_id, driver_name, kind, lat=None, lng=None, accuracy=None, note='', photo_path=None) -> None` (idempotent `ON DUPLICATE KEY UPDATE`).
- `POST /api/appointments/<id>/checkin` body `{kind:'arrive', lat?, lng?, accuracy?, note?}` → `{'status':'success','checkin':{...}}`.
- `POST /api/appointments/driver-complete/<id>` menerima `gps_lat`, `gps_lon`, `gps_accuracy` dan mencatat check-in `done`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
def test_checkin_driver_lain_403(monkeypatch):
    # sesi driver BUDI; appointment driver ANI -> 403

def test_checkin_arrive_idempoten(monkeypatch):
    # dua POST arrive -> SQL kedua memakai ON DUPLICATE KEY UPDATE

def test_driver_complete_mencatat_checkin_done(monkeypatch):
    # POST result=ditemui + gps_lat -> INSERT appointment_checkins kind='done'
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_appointment_checkins.py -v`
Expected: FAIL — endpoint 404

- [ ] **Step 3: Implementasikan**

Skema:

```sql
CREATE TABLE IF NOT EXISTS appointment_checkins (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL,
    driver_name VARCHAR(100) NOT NULL,
    kind ENUM('arrive','done') NOT NULL,
    recorded_at DATETIME NOT NULL,
    lat DOUBLE NULL,
    lng DOUBLE NULL,
    accuracy INT NULL,
    note VARCHAR(255) DEFAULT '',
    photo_path VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_appt_kind (appointment_id, kind),
    INDEX idx_driver_time (driver_name, recorded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

Aturan endpoint `arrive`: driver dari `session_driver_name()` (401 bila tidak ada); appointment harus ada (404), milik driver (403), `status='assigned'` (409). `recorded_at` memakai `NOW()` server; lat/lng/accuracy dari body divalidasi float/int. Catat `log_activity_async(appt_id, 'appointment_checkin_arrive', 'driver', driver, ...)` lalu `emit_event('appointment_update', {'action':'checked_in',...}, room='appointments_board')`.

`_finalize_appointment_complete(..., checkin=None)`: bila `checkin` diisi, panggil `record_checkin` sebelum `conn.commit()`. `api_driver_complete_appointment` membaca tiga field GPS dan mengirim dict checkin.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_appointment_checkins.py tests/test_appointments.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/appointments_schema.py modules/appointment_checkins.py modules/routes_appointments.py tests/test_appointment_checkins.py
git commit -m "feat(app): check-in tiba dan selesai dengan GPS"
```

---

### Task 9: PWA driver — tombol Tiba + GPS saat selesai

**Files:**
- Modify: `frontend/src/views/driver/TripTab.vue`
- Test: `frontend/src/views/driver/TripTab.test.js`

**Interfaces:**
- `POST /api/appointments/<id>/checkin` untuk `arrive`; `driver-complete` menerima `gps_lat/gps_lon/gps_accuracy`.

- [ ] **Step 1: Tambahkan tes yang gagal**

```js
it('menekan Tiba mengirim checkin arrive dengan GPS', async () => {
  // mock api/fetch; klik tombol Tiba pada appointment
  // assert fetch ke /api/appointments/1/checkin dengan kind=arrive + gps_lat
})

it('menyelesaikan kunjungan mengirim gps pada driver-complete', async () => {
  // buka modal, pilih hasil, submit
  // assert FormData driver-complete memuat gps_lat
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npx vitest run src/views/driver/TripTab.test.js`
Expected: FAIL — tombol Tiba tidak ada

- [ ] **Step 3: Implementasikan**

Tambah tombol `<button v-if="a.status === 'assigned'" class="btn btn-sm" @click="checkinArrive(a)">📍 Tiba</button>` di item appointment. `checkinArrive` memakai `locateWithAddress()` dari `../../utils/gps` (fallback: kirim tanpa koordinat bila GPS gagal, tampilkan toast). `submitVisit` menambahkan `gps_lat/gps_lon/gps_accuracy` dari posisi terakhir ke `FormData` driver-complete.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `npx vitest run src/views/driver/TripTab.test.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/driver/TripTab.vue frontend/src/views/driver/TripTab.test.js
git commit -m "feat(app): driver check-in tiba dari PWA"
```

---

### Task 10: Library + API peta operasional

**Files:**
- Create: `modules/ops_map.py`
- Modify: `modules/routes_appointments.py` (endpoint `/api/ops/map`)
- Test: `tests/test_ops_map.py`

**Interfaces:**
- `build_map_payload(date, appointments, checkins, trips, trip_details) -> dict`
- Return: `{'date': str, 'routes': [{'driver_name','nopol','trip': {...}|None,'legs':[...],'stops':[{appointment...,'checkins':{...}}]}], 'unassigned':[...]}`.
- `GET /api/ops/map?date=&driver=&nopol=` roles `chief_driver`, `ga`, `admin`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
def test_build_map_mengelompokkan_per_driver_dan_nopol():
    payload = build_map_payload('2026-12-08', appointments, checkins, trips, legs)
    assert payload['routes'][0]['driver_name'] == 'BUDI'
    assert payload['routes'][0]['stops'][0]['checkins']['arrive']['lat'] == -7.25

def test_appointment_tanpa_koordinat_tetap_masuk_payload():
    assert payload['routes'][0]['stops'][0]['lat'] is None
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_ops_map.py -v`
Expected: FAIL — module tidak ada

- [ ] **Step 3: Implementasikan**

`build_map_payload` murni: kelompokkan appointment berdasarkan `(driver_name or '', nopol or '')`, urutkan `(sesi, visit_time, route_order)`, lampirkan check-in per `appointment_id`, dan tempelkan trip harian per `(driver_name, nopol)`. Endpoint melakukan empat query (appointments, checkins, trips, trip_details) lalu memanggil fungsi ini. Filter `driver`/`nopol` opsional. `unassigned` = appointment `status='scheduled'`.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_ops_map.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/ops_map.py modules/routes_appointments.py tests/test_ops_map.py
git commit -m "feat(app): API peta rute operasional"
```

---

### Task 11: Halaman peta + navigasi

**Files:**
- Modify: `frontend/package.json` + `frontend/package-lock.json` (`leaflet@1.9.4`)
- Create: `frontend/src/utils/opsMap.js`
- Create: `frontend/src/views/OpsMapView.vue`
- Create: `frontend/src/views/OpsMapView.test.js`
- Modify: `frontend/src/router/index.js` (route `/ops-map`, roles `chief_driver`,`ga`,`admin`)
- Modify: `frontend/src/layouts/AppLayout.vue` + `frontend/src/config/accessMatrix.js` (menu "Peta Rute")
- Test: `frontend/src/utils/opsMap.test.js`

**Interfaces:**
- `buildMapModel(payload) -> {markers:[{id,label,lat,lng,kind}], lines:[[{lat,lng}]], summary:{routes,stops,checked_in}}`.

- [ ] **Step 1: Tulis tes yang gagal**

```js
it('menyusun marker rencana dan aktual', () => {
  const model = buildMapModel(PAYLOAD)
  expect(model.markers.filter((m) => m.kind === 'planned')).toHaveLength(2)
  expect(model.markers.filter((m) => m.kind === 'actual')).toHaveLength(1)
  expect(model.summary.checked_in).toBe(1)
})

it('mengabaikan titik tanpa koordinat', () => {
  const model = buildMapModel(PAYLOAD_TANPA_KOORDINAT)
  expect(model.markers).toHaveLength(0)
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `npx vitest run src/utils/opsMap.test.js`
Expected: FAIL — module tidak ada

- [ ] **Step 3: Implementasikan**

`npm install leaflet@1.9.4`. `opsMap.js` murni (tanpa Leaflet). `OpsMapView.vue`: filter tanggal/driver/nopol, panggil `/api/ops/map`, render peta Leaflet (`L.map`, tile OSM, marker bernomor, `L.polyline`), dan daftar stop di sisi kanan. Bila `lat/lng` kosong, tampilkan daftar tanpa marker. Daftarkan route + menu.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `npx vitest run src/utils/opsMap.test.js src/views/OpsMapView.test.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/src/utils/opsMap.js frontend/src/views/OpsMapView.vue frontend/src/views/OpsMapView.test.js frontend/src/router/index.js frontend/src/layouts/AppLayout.vue frontend/src/config/accessMatrix.js frontend/src/utils/opsMap.test.js
git commit -m "feat(app): peta rute harian L1"
```

---

### Task 12: Riwayat rute per kendaraan

**Files:**
- Modify: `modules/ops_map.py` (`build_route_history`)
- Modify: `modules/routes_appointments.py` (`GET /api/ops/route-history`)
- Modify: `frontend/src/views/OpsMapView.vue` (tab Riwayat)
- Test: `tests/test_ops_map.py`, `frontend/src/views/OpsMapView.test.js`

**Interfaces:**
- `build_route_history(trips, details, checkins) -> [{'date','nopol','driver_name','km_total','stops','appointments','checked_in'}]`.
- `GET /api/ops/route-history?nopol=&from=&to=` roles `chief_driver`,`ga`,`admin`.

- [ ] **Step 1: Tambahkan tes yang gagal**

```python
def test_route_history_menghitung_km_dan_stop():
    rows = build_route_history(trips, details, checkins)
    assert rows[0]['km_total'] == 120
    assert rows[0]['stops'] == 3
    assert rows[0]['checked_in'] == 2
```

```js
it('menampilkan tab riwayat dengan total km', async () => {
  // mock /api/ops/route-history -> satu baris; klik tab Riwayat; teks memuat '120 km'
})
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_ops_map.py -v` dan `npx vitest run src/views/OpsMapView.test.js`
Expected: FAIL

- [ ] **Step 3: Implementasikan**

Fungsi murni menjumlahkan `km_akhir - km_awal` per trip, menghitung `trip_details` dan check-in per tanggal+nopol. Endpoint memvalidasi rentang tanggal (maks 31 hari) dan mengembalikan `{'data': rows}`. UI menambahkan tab "Riwayat" dengan filter nopol + rentang tanggal dan tabel.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_ops_map.py -v` dan `npx vitest run src/views/OpsMapView.test.js`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/ops_map.py modules/routes_appointments.py frontend/src/views/OpsMapView.vue frontend/src/views/OpsMapView.test.js tests/test_ops_map.py
git commit -m "feat(app): riwayat rute per kendaraan"
```

---

### Task 13: Arsip legacy + CLI impor bertahap

**Files:**
- Modify: `modules/appointments_schema.py` (tabel `legacy_app_visits`)
- Create: `modules/legacy_app.py`
- Create: `scripts/import_legacy_app.py`
- Test: `tests/test_legacy_app.py`

**Interfaces:**
- `parse_legacy_date(value) -> str | None` (`MM/DD/YY`).
- `parse_legacy_time(value) -> str | None` (`'12'`/`'1200'`/`'9'` → `HH:MM`).
- `normalize_legacy_result(value) -> str | None` (`TIDAK KETEMU` → `gagal`; nama driver/`JALAN SENDIRI` → `None`).
- `legacy_fingerprint(row: dict) -> str`.
- `plan_import(rows, corridors, marketing_map, existing) -> {'ready': [...], 'quarantine': [...]}`.
- CLI: `python3 scripts/import_legacy_app.py --csv tabel.csv --dry-run`, `--apply`, `--import-appointments`.

- [ ] **Step 1: Tulis tes yang gagal**

```python
def test_parse_tanggal_dan_jam_legacy():
    assert parse_legacy_date('09/14/22 00:00:00') == '2022-09-14'
    assert parse_legacy_time('12') == '12:00'
    assert parse_legacy_time('1200') == '12:00'
    assert parse_legacy_time('9') == '09:00'
    assert parse_legacy_time('') is None

def test_normalize_hasil():
    assert normalize_legacy_result('TIDAK KETEMU') == 'gagal'
    assert normalize_legacy_result('RIZKY') is None
    assert normalize_legacy_result('JALAN SENDIRI') is None

def test_plan_import_memisahkan_baris_rusak():
    plan = plan_import(rows, corridors, marketing_map, existing=set())
    assert len(plan['ready']) == 2
    assert len(plan['quarantine']) == 2
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_legacy_app.py -v`
Expected: FAIL — module tidak ada

- [ ] **Step 3: Implementasikan**

Skema arsip:

```sql
CREATE TABLE IF NOT EXISTS legacy_app_visits (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    raw_marketing VARCHAR(100), raw_jam VARCHAR(20), raw_tgl VARCHAR(40),
    raw_nama VARCHAR(150), raw_jalur VARCHAR(150), raw_alamat VARCHAR(500),
    raw_tujuan VARCHAR(50), raw_driver VARCHAR(100), raw_plat VARCHAR(30),
    raw_hasil VARCHAR(100), raw_catat VARCHAR(40),
    appointment_date DATE NULL, visit_time TIME NULL, sesi ENUM('1','2') NULL,
    corridor_id INT NULL, marketing_username VARCHAR(50) NULL,
    visit_result ENUM('ditemui','prospek','gagal') NULL,
    fingerprint CHAR(64) NOT NULL UNIQUE,
    source_file VARCHAR(255) DEFAULT '', import_batch VARCHAR(40) DEFAULT '',
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

CLI membaca CSV hasil `mdb-export`, mencetak ringkasan dry-run (siap/karantina/duplikat), dan hanya menulis bila `--apply`. Arsip selalu ditulis lebih dulu; `--import-appointments` menambahkan baris ke `appointments` dengan `legacy_ref = fingerprint`. Tidak ada penulisan ke `DRIVER`/`PLAT` sebagai relasi.

- [ ] **Step 4: Jalankan tes, pastikan lulus**

Run: `python3 -m pytest tests/test_legacy_app.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add modules/appointments_schema.py modules/legacy_app.py scripts/import_legacy_app.py tests/test_legacy_app.py
git commit -m "feat(app): arsip dan impor bertahap data APP legacy"
```

---

### Task 14: Rilis v2.144.0 + dokumentasi

**Files:**
- Modify: `CHANGELOG.md`
- Modify: `docs/DEVELOPER.md` (bagian fitur/uji)
- Modify: 7 titik versi via script
- Test: `tests/test_version_stamp_guard.py`, `tests/test_ci_workflow.py`

- [ ] **Step 1: Tulis entri CHANGELOG**

```markdown
## v2.144.0 — 8 Desember 2026 (APP 2.0: kunjungan, kendaraan, peta)

- Master jalur per cabang + alias untuk data lama.
- Penugasan driver + kendaraan dengan cek bentrok.
- Check-in tiba/selesai driver dengan bukti GPS.
- Peta rute harian (rencana vs aktual) dan riwayat per kendaraan.
- Arsip data APP legacy + impor bertahap lewat CLI.
```

- [ ] **Step 2: Bump versi 7 titik**

Run: `python3 scripts/bump_version.py v2.144.0 && python3 scripts/check_version_stamps.py`
Expected: semua titik konsisten

- [ ] **Step 3: Verifikasi penuh**

Run:
```bash
python3 -m pytest
bash scripts/check_version_stamps.py
npm run lint --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
```
Expected: semua PASS/0 masalah

- [ ] **Step 4: Commit**

```bash
git add CHANGELOG.md docs/DEVELOPER.md modules/company_identity.py modules/pdf_generator.py frontend/src/stores/identity.js frontend/public/sw.js docs/internal/USER_LIST.md guides/USER_GUIDE.md
git commit -m "chore(release): v2.144.0 — APP 2.0 operasional & peta"
```

---

## Self-Review Checklist

- [ ] Setiap task punya tes yang gagal lebih dulu dan perintah verifikasi eksplisit.
- [ ] Nama fungsi/tipe konsisten antar task (`resolve_corridor`, `find_assignment_conflict`, `record_checkin`, `build_map_payload`, `build_route_history`, `buildMapModel`).
- [ ] Tidak ada task yang mengubah enum, role, atau matriks akses.
- [ ] Review Focus punya tes di task pemilik kode.
- [ ] Rilis hanya setelah seluruh suite hijau; belum ada deploy.
