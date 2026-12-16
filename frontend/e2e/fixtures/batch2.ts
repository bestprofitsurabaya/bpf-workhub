import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'

/**
 * Stub API untuk tangkapan layar Batch 2 (aset, penugasan, perjalanan, peta,
 * air minum, ACC atasan, Cash). Bentuk respons mengikuti view nyata; tidak ada
 * backend, tidak ada data produksi.
 */

const HERE = dirname(fileURLToPath(import.meta.url))
const LOGO = readFileSync(resolve(HERE, '../../../static/icon-192.png'))

type Role = 'ga' | 'finance'
type StubOpts = { role?: Role }

const USERS: Record<Role, Record<string, unknown>> = {
  ga: {
    id: 2, user_name: 'ga_sby', username: 'ga_sby', full_name: 'GA Surabaya',
    role: 'ga', is_ho_admin: false, branch_code: 'SBY', branch_name: 'Surabaya',
    team_name: 'GA', is_active: true, last_login: '2026-12-15 07:55:00', manager_username: '',
  },
  finance: {
    id: 3, user_name: 'finance_sby', username: 'finance_sby', full_name: 'Finance Surabaya',
    role: 'finance', is_ho_admin: false, branch_code: 'SBY', branch_name: 'Surabaya',
    team_name: 'Finance', is_active: true, last_login: '2026-12-15 08:05:00', manager_username: '',
  },
}

const BRANCHES = [
  { code: 'SBY', name: 'Surabaya', is_active: true },
  { code: 'JKT', name: 'Jakarta', is_active: true },
  { code: 'SMG', name: 'Semarang', is_active: false },
]

const ok = (body: unknown) => ({
  status: 200,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

// ---- Aset & pemeliharaan ----
const ASSET_SUMMARY = {
  ac_total: 6, ac_aktif: 4, vehicle_total: 5, vehicle_aktif: 4, pending: 3, urgent: 1,
}
const AC_ROWS = [
  { asset_id: 'AC-01-LOBBY', merk: 'Daikin', tipe: 'Split Duct', kapasitas: '60.000 Btu/h', lokasi: 'Lobby Utama', last_maintenance: '2026-11-02', status: 'Aktif', last_log: { health_score: 82 } },
  { asset_id: 'AC-02-LOUNGE', merk: 'Panasonic', tipe: 'Cassette', kapasitas: '36.000 Btu/h', lokasi: 'Lounge Nasabah', last_maintenance: '2026-10-18', status: 'Aktif', last_log: { health_score: 68 } },
  { asset_id: 'AC-03-RAPAT', merk: 'Mitsubishi', tipe: 'Split Wall', kapasitas: '24.000 Btu/h', lokasi: 'Ruang Rapat', last_maintenance: '2026-08-21', status: 'Maintenance', last_log: { health_score: 45 } },
  { asset_id: 'AC-04-SERVER', merk: 'Daikin', tipe: 'Floor Standing', kapasitas: '48.000 Btu/h', lokasi: 'Ruang Server', last_maintenance: '2026-12-01', status: 'Aktif', last_log: { health_score: 91 } },
]
const VEHICLE_ROWS = [
  { id: 1, nopol: 'L 1234 AB', vehicle_type: 'AVANZA', brand: 'Toyota', model: 'Avanza G', year: 2023, last_odometer: 48210, status: 'Aktif', last_service: { service_date: '2026-11-20', component_name: 'Oli Mesin' } },
  { id: 2, nopol: 'L 5678 CD', vehicle_type: 'CALYA', brand: 'Toyota', model: 'Calya G', year: 2022, last_odometer: 61540, status: 'Aktif', last_service: { service_date: '2026-10-04', component_name: 'Kampas Rem' } },
  { id: 3, nopol: 'L 9012 EF', vehicle_type: 'L300', brand: 'Mitsubishi', model: 'L300 Pickup', year: 2021, last_odometer: 92300, status: 'Rusak', last_service: { service_date: '2026-09-12', component_name: 'Ban Depan' } },
]
const REC_ROWS = [
  { id: 1, priority: 'Kritis', asset_ref: 'AC-03-RAPAT', actions: 'Servis besar: cuci evaporator & cek freon', urgency_days: 3, status: 'Pending' },
  { id: 2, priority: 'Tinggi', asset_ref: 'L 9012 EF', actions: 'Ganti ban depan kiri', urgency_days: 7, status: 'Pending' },
  { id: 3, priority: 'Rutin', asset_ref: 'AC-02-LOUNGE', actions: 'Servis rutin 90 hari', urgency_days: 21, status: 'Selesai' },
]
const COMPONENT_ROWS = [
  { id: 1, component_name: 'Oli Mesin', category: 'Mesin', standard_life_km: 10000, standard_life_months: 6, estimated_cost: 450000, is_active: true },
  { id: 2, component_name: 'Kampas Rem', category: 'Kaki-kaki', standard_life_km: 40000, standard_life_months: 24, estimated_cost: 850000, is_active: true },
  { id: 3, component_name: 'Filter Udara', category: 'Mesin', standard_life_km: 20000, standard_life_months: 12, estimated_cost: 180000, is_active: true },
]

// ---- Penugasan driver ----
const ACTIVE_ASSIGNMENTS = [
  { id: 1, driver_name: 'BUDI', nopol: 'L 1234 AB', vehicle_type: 'AVANZA', bbm_type: 'PERTALITE', is_current: 1, confirmed_by_driver: 0, driver_notes: 'Kaca depan retak halus' },
  { id: 2, driver_name: 'RIVAN', nopol: 'L 5678 CD', vehicle_type: 'CALYA', bbm_type: 'PERTALITE', is_current: 1, confirmed_by_driver: 1, driver_notes: '' },
  { id: 3, driver_name: 'ANDI', nopol: 'L 9012 EF', vehicle_type: 'L300', bbm_type: 'SOLAR', is_current: 1, confirmed_by_driver: 1, driver_notes: 'Bak belakang penyok' },
]
const SWAP_HISTORY = [
  { id: 5, nopol: 'L 1 AB', old_driver: 'BUDI', new_driver: 'RIVAN', category: 'driver_request', reason: 'cuti panjang', ga_name: 'GA Surabaya', created_at: '2026-11-20 08:00:00' },
  { id: 4, nopol: 'L 5678 CD', old_driver: 'SARI', new_driver: 'ANDI', category: 'mutasi', reason: 'rotasi rute', ga_name: 'GA Surabaya', created_at: '2026-11-02 13:10:00' },
]

// ---- Log perjalanan ----
const TRIP_ROWS = [
  { id: 1, display_id: 'TRIP-20261215-001', driver_name: 'BUDI', nopol: 'L 1234 AB', trip_date: '2026-12-15', total_routes: 3, total_km: 42, status: 'pending' },
  { id: 2, display_id: 'TRIP-20261215-002', driver_name: 'RIVAN', nopol: 'L 5678 CD', trip_date: '2026-12-15', total_routes: 2, total_km: 28, status: 'verified_ga' },
  { id: 3, display_id: 'TRIP-20261214-003', driver_name: 'ANDI', nopol: 'L 9012 EF', trip_date: '2026-12-14', total_routes: 4, total_km: 65, status: 'pending' },
]

// ---- Peta rute ----
const OPS_MAP = {
  date: '2026-12-15',
  routes: [
    {
      driver_name: 'BUDI',
      nopol: 'L 1234 AB',
      trip: { display_id: 'TRIP-20261215-001', km_awal: 48210, km_akhir: 48252 },
      legs: [],
      stops: [
        { id: 1, display_id: 'APP-1', nasabah_name: 'Nasabah A', alamat: 'Jl. Darmo 10', sesi: '1', visit_time: '09:00', status: 'assigned', lat: -7.25, lng: 112.75, checkins: { arrive: { lat: -7.25, lng: 112.75, accuracy: 12 } } },
        { id: 2, display_id: 'APP-2', nasabah_name: 'Nasabah B', alamat: 'Jl. Raya 20', sesi: '1', visit_time: '10:30', status: 'assigned', lat: -7.27, lng: 112.79, checkins: {} },
        { id: 3, display_id: 'APP-3', nasabah_name: 'Nasabah C', alamat: 'Jl. Kenjeran 5', sesi: '2', visit_time: '13:00', status: 'assigned', lat: null, lng: null, checkins: {} },
      ],
    },
    {
      driver_name: 'RIVAN',
      nopol: 'L 5678 CD',
      trip: { display_id: 'TRIP-20261215-002', km_awal: 61540, km_akhir: 61568 },
      legs: [],
      stops: [
        { id: 4, display_id: 'APP-4', nasabah_name: 'Nasabah D', alamat: 'Jl. Basuki Rahmat 2', sesi: '1', visit_time: '08:30', status: 'completed', lat: -7.26, lng: 112.74, checkins: { arrive: { lat: -7.26, lng: 112.74, accuracy: 9 }, done: { lat: -7.26, lng: 112.74, accuracy: 9 } } },
      ],
    },
  ],
  unassigned: [{ id: 5, display_id: 'APP-5', status: 'scheduled' }],
  history: [
    { id: 275, display_id: 'APP-275', nasabah_name: 'Vivi', alamat: 'Pakuwon', appointment_date: '2026-12-15', visit_time: '09:00', sesi: '1', status: 'completed', marketing_name: 'YUSIE', driver_name: '', nopol: '', visit_result: 'gagal', visit_note: 'Tidak ketemu', lat: -7.27, lng: 112.81, checkins: {}, legacy: { hasil: 'TIDAK KETEMU', catatan: '-', jalur: 'Pakuwon' } },
  ],
  history_meta: { from: '2026-12-09', to: '2026-12-15', count: 1, hidden: '' },
}

// ---- Air minum ----
const WATER_TYPES = [
  { id: 1, name: 'Gelas', brands: [{ id: 1, type_id: 1, brand: 'VIT' }] },
  { id: 2, name: 'Botol', brands: [{ id: 2, type_id: 2, brand: 'Le Minerale' }] },
  { id: 3, name: 'Galon', brands: [{ id: 3, type_id: 3, brand: 'AQUA' }] },
]
const WATER_PURCHASES = [
  { id: 1, display_id: 'WTR-20261215-0001', ob_name: 'BUDI', purchase_date: '2026-12-15', status: 'pending', created_at: '2026-12-15T09:30:00', items: [{ drink_type: 'Galon', brand: 'AQUA', satuan: 'galon', quantity: 3 }] },
  { id: 2, display_id: 'WTR-20261214-0002', ob_name: 'SITI', purchase_date: '2026-12-14', status: 'verified', created_at: '2026-12-14T10:00:00', items: [{ drink_type: 'Botol', brand: 'Le Minerale', satuan: 'dus', quantity: 2 }], remark: 'Sudah dicek, sesuai nota', verified_by: 'RINA' },
  { id: 3, display_id: 'WTR-20261213-0003', ob_name: 'FAISOL', purchase_date: '2026-12-13', status: 'rejected', created_at: '2026-12-13T08:15:00', items: [{ drink_type: 'Gelas', brand: 'VIT', satuan: 'dus', quantity: 1 }], remark: 'Nota tidak terbaca' },
]

// ---- ACC atasan ----
const APPROVALS = [
  { doc_type: 'cash', doc_ref: 5, display_id: 'CASH-SBY-20261215-0001', requested_by: 'Budi Driver', requester_role: 'driver', branch_code: 'SBY', chain: [{ approver: 'chief_driver', role: 'chief_driver' }, { approver: 'ga', role: 'ga' }], step: 1, status: 'pending', pending_at: 'chief_driver', created_at: '2026-12-15 08:00:00' },
  { doc_type: 'overtime_driver', doc_ref: 9, display_id: 'OTL-SBY-20261215-0002', requested_by: 'Budi Driver', requester_role: 'driver', branch_code: 'SBY', chain: [{ approver: 'ga_hr', role: 'ga_hr' }, { approver: 'admin', role: 'admin' }], step: 2, status: 'pending', pending_at: 'admin', created_at: '2026-12-15 07:30:00' },
  { doc_type: 'bbm_claim', doc_ref: 12, display_id: 'BBM-SBY-20261215-0003', requested_by: 'Rivan Driver', requester_role: 'driver', branch_code: 'SBY', chain: [{ approver: 'chief_driver', role: 'chief_driver' }, { approver: 'ga', role: 'ga' }], step: 1, status: 'pending', pending_at: 'chief_driver', created_at: '2026-12-15 06:50:00' },
]

// ---- Cash (BBM & kasbon) ----
const CASH_ROWS = [
  { id: 1, display_id: 'KASBON-SBY-20261214-0001', driver_name: 'BUDI', nopol: 'L 1234 AB', base_amount: 500000, status: 'DRAFT', created_at: '2026-12-14 08:00:00', purpose: 'BBM rute Surabaya selatan' },
  { id: 2, display_id: 'KASBON-SBY-20261213-0002', driver_name: 'RIVAN', nopol: 'L 5678 CD', base_amount: 350000, status: 'GA_APPROVED', created_at: '2026-12-13 09:20:00', purpose: 'BBM rute Gresik' },
  { id: 3, display_id: 'KASBON-SBY-20261212-0003', driver_name: 'ANDI', nopol: 'L 9012 EF', base_amount: 600000, status: 'FUNDS_WITH_DRIVER', created_at: '2026-12-12 07:40:00', purpose: 'BBM antar barang' },
  { id: 4, display_id: 'KASBON-SBY-20261211-0004', driver_name: 'BUDI', nopol: 'L 1234 AB', base_amount: 450000, status: 'LPJ_SUBMITTED', created_at: '2026-12-11 08:10:00', purpose: 'BBM kunjungan nasabah' },
]
const KPI_SUMMARY = {
  period: { start: '2026-11-16', end: '2026-12-15' },
  claims: {
    masuk: { count: 9, amount: 1500000 },
    siap_cair: { count: 3, amount: 700000 },
    dibayar: { count: 4, amount: 1200000 },
    final: { count: 2, amount: 600000 },
    lpj_diajukan: { count: 1, amount: 100000 },
    lpj_sah: { count: 2, amount: 500000 },
    voucher_sah: { count: 1, amount: 260000 },
  },
  kasbon: {
    diajukan: { count: 7, amount: 1400000 },
    cair: { count: 3, amount: 900000 },
    selesai: { count: 2, amount: 600000 },
    outstanding: { count: 1, amount: 300000 },
  },
  realisasi: { lpj_sah: 500000, klaim_dibayar: 1200000, voucher_sah: 260000, total: 1960000 },
  meta: { basis_version: 'bbm-scope-3', branch: 'SBY' },
}
const ACTION_QUEUE = {
  thresholds: { claim_days: 2, driver_days: 14, lpj_days: 7 },
  items: [
    {
      key: 'claim_pending', label: 'Klaim menunggu verifikasi', count: 2, amount: 400000, oldest_days: 5,
      target: { tab: 'bbm', filters: { bbmTab: 'verify' }, label: 'Klaim menunggu verifikasi' },
      rows: [
        { id: 11, ref: 'BBM-011', driver_name: 'BUDI', nopol: 'L 1234 AB', amount: 200000, age_days: 5 },
        { id: 12, ref: 'BBM-012', driver_name: 'SARI', nopol: 'L 5678 CD', amount: 200000, age_days: 3 },
      ],
    },
    {
      key: 'lpj_pending', label: 'LPJ menunggu verifikasi', count: 1, amount: 150000, oldest_days: 9,
      target: { tab: 'kasbon', filters: { kasbon: 'lpj' }, label: 'LPJ menunggu verifikasi' },
      rows: [
        { id: 21, ref: 'KSB-021', driver_name: 'ANDI', nopol: 'L 9012 EF', amount: 150000, age_days: 9 },
      ],
    },
  ],
}
const BBM_ROWS = [
  { id: 7, display_id: 'BBM-007', driver_name: 'BUDI', nopol: 'L 1234 AB', bbm_type: 'PERTALITE', liter: 30, nominal: 300000, transaction_type: 'CLAIM', status: 'verified_ga', ml_anomaly_flag: 0, created_at: '2026-12-14 09:00:00' },
  { id: 8, display_id: 'BBM-008', driver_name: 'RIVAN', nopol: 'L 5678 CD', bbm_type: 'PERTALITE', liter: 25, nominal: 250000, transaction_type: 'CLAIM', status: 'verified_ga', ml_anomaly_flag: 0, created_at: '2026-12-14 10:15:00' },
  { id: 9, display_id: 'BBM-009', driver_name: 'ANDI', nopol: 'L 9012 EF', bbm_type: 'SOLAR', liter: 40, nominal: 420000, transaction_type: 'CASH_LPJ', status: 'verified_ga', ml_anomaly_flag: 0, created_at: '2026-12-13 16:40:00' },
]

export async function installBatch2Stubs(page: Page, opts: StubOpts = {}) {
  const role = opts.role || 'ga'
  const user = USERS[role]

  await page.route('**/static/icon-192.png', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: LOGO }))

  await page.route('**/api/**', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname

    // ---- Umum ----
    if (path.endsWith('/api/auth/me')) {
      return route.fulfill(ok({ authenticated: true, user, csrf_token: 'e2e-csrf' }))
    }
    if (path.endsWith('/api/system-config/identity')) {
      return route.fulfill(ok({
        company_name: 'PT BESTPROFIT FUTURES',
        company_subtitle: 'Kantor Pusat | Jakarta',
        system_name: 'BPF WorkHub',
        system_version: 'v2.148.0',
        company_address: 'Equity Tower, SCBD Lot 9, Jakarta Selatan 12190',
        company_phone: '031-5349888',
        company_motto: 'Satu Platform, Semua Operasional',
      }))
    }
    if (path.endsWith('/api/nav/badges')) {
      return route.fulfill(ok({ badges: { ga_pending: 2, approvals_pending: 3, cash_pending: 3, water_pending: 1, assignments_pending: 2 } }))
    }
    if (path.endsWith('/api/branches/current')) {
      return route.fulfill(ok({ branches: BRANCHES, current: { code: 'SBY', name: 'Surabaya' } }))
    }
    if (path.endsWith('/api/branches')) return route.fulfill(ok({ branches: BRANCHES }))
    if (path.endsWith('/api/demo/status')) return route.fulfill(ok({ seeded: false }))

    // ---- Aset & pemeliharaan ----
    if (path.endsWith('/api/assets/summary')) return route.fulfill(ok(ASSET_SUMMARY))
    if (path.endsWith('/api/assets/ac')) return route.fulfill(ok({ data: AC_ROWS }))
    if (path.endsWith('/api/assets/vehicles')) return route.fulfill(ok({ data: VEHICLE_ROWS }))
    if (path.endsWith('/api/assets/recommendations')) return route.fulfill(ok({ data: REC_ROWS }))
    if (path.endsWith('/api/assets/components')) return route.fulfill(ok({ data: COMPONENT_ROWS }))
    if (/\/api\/assets\/ac\/[^/]+\/logs$/.test(path)) return route.fulfill(ok({ data: [] }))

    // ---- Penugasan driver ----
    if (path.endsWith('/api/assignments/active')) return route.fulfill(ok(ACTIVE_ASSIGNMENTS))
    if (path.endsWith('/api/assignments/unassigned')) {
      return route.fulfill(ok([{ nopol: 'L 3456 GH', vehicle_type: 'AVANZA', bbm_type: 'PERTALITE' }]))
    }
    if (path.endsWith('/api/assignments/swap-history')) return route.fulfill(ok(SWAP_HISTORY))
    if (path.endsWith('/api/assignments/swap-requests')) return route.fulfill(ok([]))
    if (path.endsWith('/api/drivers')) {
      return route.fulfill(ok([
        { id: 1, name: 'BUDI', nopol: 'L 1234 AB', phone: '0812', is_active: 1 },
        { id: 2, name: 'RIVAN', nopol: 'L 5678 CD', phone: '0813', is_active: 1 },
        { id: 3, name: 'ANDI', nopol: 'L 9012 EF', phone: '0814', is_active: 1 },
      ]))
    }

    // ---- Log perjalanan ----
    if (path.endsWith('/api/trips')) return route.fulfill(ok({ data: TRIP_ROWS, total: TRIP_ROWS.length }))
    if (path.startsWith('/api/trip-detail/')) {
      return route.fulfill(ok({
        master: { id: 1, display_id: 'TRIP-20261215-001', driver_name: 'BUDI', trip_date: '2026-12-15', km_awal: 48210, km_akhir: 48252, status: 'pending' },
        details: [
          { lokasi_berangkat: 'Gudang', lokasi_tujuan: 'Cabang Darmo', pukul_berangkat: '08:00', pukul_tujuan: '09:00', km_berangkat: 48210, km_tujuan: 48225, appointment_display: 'APP-1', appointment_nasabah: 'Nasabah A' },
        ],
      }))
    }

    // ---- Peta rute ----
    if (path.endsWith('/api/ops/map')) return route.fulfill(ok(OPS_MAP))
    if (path.endsWith('/api/ops/route-history')) return route.fulfill(ok({ routes: [], legs: [] }))

    // ---- Air minum ----
    if (path.endsWith('/api/water/brands')) return route.fulfill(ok({ types: WATER_TYPES, brands: [] }))
    if (path.endsWith('/api/water/purchases')) {
      return route.fulfill(ok({ purchases: WATER_PURCHASES, range: {}, filters: {} }))
    }
    if (/\/api\/water\/purchases\/\d+$/.test(path)) {
      const id = Number(path.split('/').pop())
      return route.fulfill(ok(WATER_PURCHASES.find((p) => p.id === id) || WATER_PURCHASES[0]))
    }
    if (path.endsWith('/api/water/edit-enabled')) return route.fulfill(ok({ enabled: false }))
    if (path.endsWith('/api/system-config/water_finance_name')) return route.fulfill(ok({ value: 'Finance' }))
    if (path.endsWith('/api/system-config/water_ga_name')) return route.fulfill(ok({ value: 'GA' }))
    if (path.endsWith('/api/system-config/water_head_name')) return route.fulfill(ok({ value: 'Head' }))
    if (path.endsWith('/api/water/recap')) return route.fulfill(ok({}))

    // ---- ACC atasan ----
    if (path.endsWith('/api/approvals')) return route.fulfill(ok({ status: 'success', data: APPROVALS }))

    // ---- Cash ----
    if (path.endsWith('/api/cash/history')) return route.fulfill(ok(CASH_ROWS))
    if (path.endsWith('/api/cash/daily-code')) return route.fulfill(ok({ code: 750, manual_mode: true }))
    if (/\/api\/cash\/detail\/\d+$/.test(path)) {
      const id = Number(path.split('/').pop())
      return route.fulfill(ok(CASH_ROWS.find((c) => c.id === id) || CASH_ROWS[0]))
    }
    if (path.endsWith('/api/bbm/workspace/summary')) return route.fulfill(ok(KPI_SUMMARY))
    if (path.endsWith('/api/bbm/workspace/actions')) return route.fulfill(ok(ACTION_QUEUE))
    if (path.endsWith('/api/finance/bbm')) {
      const tab = url.searchParams.get('tab')
      const data = tab === 'history' ? BBM_ROWS.map((r) => ({ ...r, status: 'archived' })) : BBM_ROWS
      return route.fulfill(ok({ data, total: data.length, total_pages: 1 }))
    }
    if (path.endsWith('/api/queue')) return route.fulfill(ok([]))

    // ---- Voucher (tab lain di Cash) ----
    if (path.endsWith('/api/voucher/summary')) {
      return route.fulfill(ok({
        config: { value: 130000 },
        pending: { count: 1, amount: 130700 },
        open: { count: 2, amount: 261400 },
        settled: { count: 1, amount: 130700 },
      }))
    }
    if (path.endsWith('/api/voucher/pending')
      || path.endsWith('/api/voucher/unsettled')
      || path.endsWith('/api/voucher/settlements')) return route.fulfill(ok([]))

    // ---- Subsidi Tepat ----
    if (path.endsWith('/api/subsidy/status')) {
      return route.fulfill(ok({ count: 138, last_pull: '2026-12-15 06:15:00', oldest: '2026-11-15', newest: '2026-12-15', coverage: { match: 4, no_record: 1 } }))
    }
    if (path.endsWith('/api/subsidy/attest')) return route.fulfill(ok({ attestations: [] }))
    if (path.endsWith('/api/subsidy/otp/status')) return route.fulfill(ok({ state: 'idle' }))

    // ---- Laporan (tab Laporan di Cash) ----
    if (path.endsWith('/api/transactions/archive')) {
      return route.fulfill(ok({
        data: BBM_ROWS.map((r) => ({ ...r, status: 'archived', km_per_liter: 10.2 })),
        summary: { total_nominal: 970000, total_liter: 95, avg_kml: 10.2 },
        total: 3,
        total_pages: 1,
      }))
    }
    if (path.endsWith('/api/expenses/recap')) {
      return route.fulfill(ok({
        year: 2026, selected: 'SBY', branches: BRANCHES, errors: {},
        display: { name: 'Surabaya', kasbon: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 500000], lpj: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 420000], voucher: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 130000], klaim: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 950000], total: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1500000] },
        outstanding: { total: 300000, count: 1 },
      }))
    }
    if (path.endsWith('/api/analytics/data')) {
      return route.fulfill(ok({
        finance: {
          total_month: 8232900, total_tx: 12, avg_per_day: 274430, avg_per_tx: 686075, days: 30,
          monthly_labels: ['2026-10', '2026-11', '2026-12'], monthly_amounts: [2100000, 3200000, 2932900],
          top_drivers: [{ driver_name: 'BUDI', nopol: 'L 1234 AB', total: 3000000, tx_count: 4 }],
        },
        ga: { total_drivers: 8, total_claims: 12, total_appt: 5, top_driver: 'BUDI', freq_labels: ['BUDI'], freq_values: [4] },
        cash: { total: 1, amount: 500000 },
        fleet: { best_vehicle: 'L 1234 AB', worst_vehicle: 'L 9012 EF', avg_kml: 9.9, eff_labels: ['L 1234 AB'], eff_values: [11.2] },
      }))
    }
    if (path.endsWith('/api/vehicle-health')) {
      return route.fulfill(ok({
        units: [{ nopol: 'L 1234 AB', vehicle_type: 'AVANZA', current_driver: 'BUDI', avg_kml: 11.2, total_tx: 4, total_nominal: 900000, health_score: 82, status: 'good' }],
        total_units_with_data: 1, total_active_units: 5, avg_fleet_health: 82,
      }))
    }

    // Catch-all: daftar untuk path jamak, objek untuk sisanya.
    const looksLikeList = /\/(users|logs|drivers|vehicles|branches|documents|sequences|purchases|settlements)$/.test(path)
    return route.fulfill(ok(looksLikeList ? [] : {}))
  })
}
