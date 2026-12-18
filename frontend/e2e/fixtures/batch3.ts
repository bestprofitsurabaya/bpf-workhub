import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'

/**
 * Stub API untuk tangkapan layar Batch 3 (News Scraper, Inventaris IT,
 * Detail Aset, Scan Aset, Transcoder). Bentuk respons mengikuti view nyata;
 * tidak ada backend, tidak ada data produksi.
 */

const HERE = dirname(fileURLToPath(import.meta.url))
const LOGO = readFileSync(resolve(HERE, '../../../static/icon-192.png'))

const USER = {
  id: 4, user_name: 'it_sby', username: 'it_sby', full_name: 'IT Surabaya',
  role: 'it_sby', is_ho_admin: false, branch_code: 'SBY', branch_name: 'Surabaya',
  team_name: 'IT', is_active: true, last_login: '2026-12-18 07:55:00', manager_username: '',
}

const BRANCHES = [
  { code: 'SBY', name: 'Surabaya', is_active: true },
  { code: 'JKT', name: 'Jakarta', is_active: true },
]

const ok = (body: unknown) => ({
  status: 200,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

// ---- News Scraper ----
const SCRAPER_SITES = [
  {
    name: 'Newsmaker', wp_url: 'https://newsmaker.id',
    wp_media_url: 'https://newsmaker.id/wp-content/uploads',
    username: 'admin_editor', app_password: 'app-password-demo', branch_code: 'HO',
  },
  {
    name: 'Detik Finance', wp_url: 'https://finance.detik.com', wp_media_url: '',
    username: 'PENDING', app_password: '', branch_code: 'HO',
  },
]

const SCRAPER_ANALYTICS = {
  total_articles: 128,
  by_site: { Newsmaker: 80, 'Detik Finance': 48 },
  by_date: { '2026-12-16': 12, '2026-12-17': 10, '2026-12-18': 8 },
}

const SCRAPER_SCHEDULE = {
  optimal_time: '09:00', published_today: 3, can_publish: true, daily_limit: 10,
}

const SCRAPER_HISTORY = {
  history: [
    { action: 'upload', new_posts: 2, updated_posts: 1, date: '2026-12-18', time: '09:10', user: 'it_sby' },
    { action: 'scrape', articles_found: 12, date: '2026-12-18', time: '08:45', user: 'it_sby' },
    { action: 'scrape', articles_found: 8, date: '2026-12-17', time: '16:20', user: 'it_sby' },
  ],
}

// ---- Inventaris IT ----
const IT_META = {
  categories: [
    { code: 'pc', label: 'PC / Desktop', icon: '💻' },
    { code: 'printer', label: 'Printer', icon: '🖨️' },
    { code: 'network', label: 'Jaringan', icon: '🌐' },
    { code: 'cctv', label: 'CCTV', icon: '📹' },
  ],
  statuses: ['stok', 'aktif', 'dipinjam', 'service', 'rusak', 'hilang', 'disposed'],
  conditions: ['baik', 'rusak_ringan', 'rusak_berat'],
  branch: 'SBY',
  server_scan: { allowed: true, server_branch: 'SBY' },
}

const IT_ASSETS = [
  {
    asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080',
    serial_number: 'SN-001', status: 'aktif', cond: 'baik', location_room: 'Trading',
    assigned_to: 'Andi', hostname: 'PC-TRD01', ip_address: '192.168.2.10',
    label_printed_at: '2026-12-01 09:00:00',
  },
  {
    asset_tag: 'SBY-IT-PC-0002', category: 'pc', brand: 'HP', model: 'ProDesk 600',
    serial_number: 'SN-002', status: 'aktif', cond: 'rusak_ringan', location_room: 'Gudang',
    assigned_to: 'Rudi', hostname: 'PC-GDG02', ip_address: '192.168.2.11',
    label_printed_at: null,
  },
  {
    asset_tag: 'SBY-IT-PRN-0003', category: 'printer', brand: 'Epson', model: 'L3250',
    serial_number: 'SN-003', status: 'service', cond: 'rusak_berat', location_room: 'Ruang Server',
    assigned_to: '', hostname: '', ip_address: '192.168.2.30',
    label_printed_at: '2026-12-05 10:15:00',
  },
  {
    asset_tag: 'SBY-IT-NET-0004', category: 'network', brand: 'Cisco', model: 'Catalyst 2960X',
    serial_number: 'SN-004', status: 'aktif', cond: 'baik', location_room: 'Rack Server',
    assigned_to: 'IT', hostname: 'SW-SBY-CORE', ip_address: '192.168.2.2',
    label_printed_at: '2026-11-20 14:00:00',
  },
  {
    asset_tag: 'SBY-IT-CCTV-0005', category: 'cctv', brand: 'Hikvision', model: 'DS-2CD2143',
    serial_number: 'SN-005', status: 'stok', cond: 'baik', location_room: 'Gudang',
    assigned_to: '', hostname: '', ip_address: '',
    label_printed_at: null,
  },
]

const IT_SUMMARY = {
  total: 5,
  by_status: { aktif: 3, service: 1, stok: 1 },
  broken: 1,
  unlabeled: 2,
  candidates: 1,
  warranty_soon: 1,
  recent: [
    { kind: 'created', asset_tag: 'SBY-IT-PC-0001', note: 'Dibuat', created_at: '2026-12-18 10:00:00', actor: 'it_sby' },
    { kind: 'condition', asset_tag: 'SBY-IT-PRN-0003', note: 'Layar panel mati', created_at: '2026-12-17 15:30:00', actor: 'it_sby' },
    { kind: 'update', asset_tag: 'SBY-IT-PC-0002', note: 'Pindah ruangan', created_at: '2026-12-17 11:10:00', actor: 'it_sby' },
  ],
}

const IT_WARRANTY = [
  {
    id: 1, asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080',
    warranty_until: '2026-12-25', location_room: 'Trading', assigned_to: 'Andi',
  },
]

const IT_ASSET_DETAIL = {
  asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080',
  serial_number: 'SN-001', status: 'aktif', cond: 'baik', source: 'manual',
  location_room: 'Trading', location_detail: 'Meja TRD02', assigned_to: 'Andi',
  vendor: 'Toko Komputer', purchase_date: '2026-01-02', purchase_price: 12000000,
  warranty_until: '2027-01-02', hostname: 'PC-TRD01', ip_address: '192.168.2.10',
  mac_address: 'AA:BB:CC:DD:EE:FF', os_name: 'Windows 11 Pro',
  last_seen_at: '2026-12-18 09:00:00', label_printed_at: '2026-12-01 09:00:00',
  updated_at: '2026-12-18 10:00:00',
  events: [
    { id: 1, kind: 'note', note: 'Ganti SSD 512 GB', created_at: '2026-12-18 10:00:00', actor: 'it_sby' },
    { id: 2, kind: 'condition', note: '', before_json: { cond: 'rusak_ringan' }, after_json: { cond: 'baik' }, created_at: '2026-12-17 10:00:00', actor: 'it_sby' },
    { id: 3, kind: 'created', note: 'Dibuat', created_at: '2026-01-02 09:00:00', actor: 'it_sby' },
  ],
}

const IT_CANDIDATES = [
  {
    id: 9, ip: '192.168.2.55', mac: 'AA:BB:CC:DD:EE:01', hostname: 'PC-BARU',
    vendor: 'Dell', open_ports: '135,445', category_suggest: 'pc', confidence: 0.9,
    reasons: ['OUI Dell', 'hostname PC'], last_seen: '2026-12-18 09:00:00', state: 'new',
  },
]

const IT_RUNS = [
  { id: 7, status: 'ok', method: 'arp', subnet: '192.168.2.0/24', found: 4, new_count: 1, started_at: '2026-12-18 08:00:00' },
]

const IT_COVERAGE = {
  covered: 1, targets: 2, missing: 1, percent: 50,
  hosts_stale: 0, hosts_failed: 0, hosts_outdated: 0, discovered_windows: 1,
  missing_hosts: [{ host: 'PC-GUDANG', ip: '192.168.2.56', asset_tag: 'SBY-IT-PC-0004' }],
}

const IT_AGENTS = [
  {
    id: 1, hostname: 'PC-TRD01', host_key: 'pc-trd01', ip: '192.168.2.10',
    mac: 'AA:BB:CC:DD:EE:02', asset_tag: 'SBY-IT-PC-0001', agent_version: '1.4.0',
    outdated: false, deploy_status: 'installed', is_stale: false,
    last_report_at: '2026-12-18 09:30:00', days_since_report: 0, install_method: 'winrm',
  },
]

const IT_SESSIONS = [
  { id: 3, location_room: 'Trading', started_by: 'it_sby', started_at: '2026-12-17 09:00:00', closed_at: null, total_found: 1, total_expected: 2 },
]

const IT_SESSION_DETAIL = {
  session: { id: 3, location_room: 'Trading', started_at: '2026-12-17 09:00:00', closed_at: null },
  items: [
    { id: 1, asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080', location_room: 'Trading', result: 'found', scanned_at: '2026-12-17 09:05:00' },
    { id: 2, asset_tag: 'SBY-IT-PC-0002', category: 'pc', brand: 'HP', model: 'ProDesk 600', location_room: 'Trading', result: 'missing', scanned_at: null },
  ],
}

// ---- Transcoder ----
const NOW = Math.floor(new Date('2026-12-18T09:30:00+07:00').getTime() / 1000)
const TRANSCODER_JOBS = [
  {
    id: 'tc-000001', status: 'done', urls: ['https://www.youtube.com/watch?v=demo1'],
    formats: ['mp3', 'mp4'], created_at: NOW - 2400, stage: 'Selesai', progress: 100,
    items: [{
      url: 'https://www.youtube.com/watch?v=demo1', title: 'Market Update — 18 Des 2026',
      status: 'done',
      outputs: [
        { file: 'tc-000001-audio.mp3', label: 'Audio MP3', size: 4200000, kind: 'audio' },
        { file: 'tc-000001-video.mp4', label: 'Video MP4', size: 24500000, kind: 'video' },
      ],
    }],
    nc: { urls: ['https://nasbpfsby.duckdns.org/index.php/s/demo-share'], failed: false },
  },
  {
    id: 'tc-000002', status: 'transcoding', urls: ['https://youtu.be/demo2'],
    formats: ['mp4'], created_at: NOW - 180, stage: 'Konversi', progress: 42,
    items: [{
      url: 'https://youtu.be/demo2', title: 'Geopolitik & Pasar — 18 Des 2026',
      status: 'processing', outputs: [],
    }],
    nc: null,
  },
  {
    id: 'tc-000003', status: 'error', urls: ['https://youtu.be/demo3'],
    formats: ['mp3'], created_at: NOW - 7200, stage: 'Gagal: video tidak tersedia', progress: 0,
    items: [{
      url: 'https://youtu.be/demo3', title: 'Video tidak tersedia',
      status: 'error', error: 'HTTP 404', outputs: [],
    }],
    nc: null,
  },
]

export async function installBatch3Stubs(page: Page) {
  await page.route('**/static/icon-192.png', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: LOGO }))

  await page.route('**/api/**', async (route) => {
    const req = route.request()
    const url = new URL(req.url())
    const path = url.pathname
    const method = req.method()

    // ---- Umum ----
    if (path.endsWith('/api/auth/me')) {
      return route.fulfill(ok({ authenticated: true, user: USER, csrf_token: 'e2e-csrf' }))
    }
    if (path.endsWith('/api/system-config/identity')) {
      return route.fulfill(ok({
        company_name: 'PT BESTPROFIT FUTURES',
        company_subtitle: 'Kantor Pusat | Jakarta',
        system_name: 'BPF WorkHub',
        system_version: 'v2.152.0',
        company_address: 'Equity Tower, SCBD Lot 9, Jakarta Selatan 12190',
        company_phone: '031-5349888',
        company_motto: 'Satu Platform, Semua Operasional',
      }))
    }
    if (path.endsWith('/api/nav/badges')) return route.fulfill(ok({ badges: {} }))
    if (path.endsWith('/api/branches/current')) {
      return route.fulfill(ok({ branches: BRANCHES, current: { code: 'SBY', name: 'Surabaya' } }))
    }
    if (path.endsWith('/api/branches')) return route.fulfill(ok({ branches: BRANCHES }))
    if (path.endsWith('/api/demo/status')) return route.fulfill(ok({ seeded: false }))

    // ---- News Scraper ----
    if (path.endsWith('/api/scraper/sites')) {
      return route.fulfill(ok(method === 'POST' ? { ok: true } : SCRAPER_SITES))
    }
    if (path.endsWith('/api/scraper/analytics')) return route.fulfill(ok(SCRAPER_ANALYTICS))
    if (path.endsWith('/api/scraper/schedule')) return route.fulfill(ok(SCRAPER_SCHEDULE))
    if (path.endsWith('/api/scraper/settings')) {
      return route.fulfill(ok({ daily_limit: 10, ok: true, settings: { daily_limit: 10 } }))
    }
    if (path.endsWith('/api/scraper/history')) return route.fulfill(ok(SCRAPER_HISTORY))
    if (path.endsWith('/api/scraper/log')) {
      if (method === 'DELETE') return route.fulfill(ok({ ok: true }))
      return route.fulfill(ok([
        { ts: '2026-12-18 09:10:00', level: 'INFO', category: 'upload', message: 'Upload 2 artikel ke Newsmaker' },
        { ts: '2026-12-18 08:45:00', level: 'WARNING', category: 'scrape', message: 'Detik Finance timeout, lanjut sumber lain' },
      ]))
    }
    if (path.endsWith('/api/scraper/backlinks')) {
      return route.fulfill(ok({
        authority_sites: { Newsmaker: 82, 'Detik Finance': 91 },
        keyword_mapping: { 'bbm subsidi': 'Newsmaker', 'kendaraan listrik': 'Detik Finance' },
      }))
    }
    if (path.startsWith('/api/scraper/progress/')) {
      return route.fulfill(ok({ ok: true, stage: 'done', progress: 100, message: 'Selesai', total: 1, current: 1 }))
    }

    // ---- Inventaris IT ----
    if (path.endsWith('/api/it/meta')) return route.fulfill(ok(IT_META))
    if (path.endsWith('/api/it/summary')) return route.fulfill(ok(IT_SUMMARY))
    if (path.endsWith('/api/it/reports/warranty')) return route.fulfill(ok({ data: IT_WARRANTY }))
    if (path.endsWith('/api/it/assets/lookup')) return route.fulfill(ok({ data: IT_ASSET_DETAIL }))
    if (path.endsWith('/api/it/assets')) {
      if (method === 'POST') return route.fulfill(ok({ msg: 'Aset dibuat' }))
      return route.fulfill(ok({ data: IT_ASSETS, total: IT_ASSETS.length }))
    }
    if (/\/api\/it\/assets\/[^/]+\/condition$/.test(path)) {
      return route.fulfill(ok({ msg: 'Kondisi diperbarui', data: IT_ASSET_DETAIL }))
    }
    if (/\/api\/it\/assets\/[^/]+\/events$/.test(path)) {
      return route.fulfill(ok({ msg: 'Catatan ditambahkan' }))
    }
    if (/\/api\/it\/assets\/[^/]+$/.test(path)) {
      if (method === 'PATCH') return route.fulfill(ok({ msg: 'Aset diperbarui' }))
      return route.fulfill(ok({ data: IT_ASSET_DETAIL }))
    }
    if (path.endsWith('/api/it/discovery/candidates')) return route.fulfill(ok({ data: IT_CANDIDATES }))
    if (path.endsWith('/api/it/discovery/runs')) return route.fulfill(ok({ data: IT_RUNS }))
    if (path.endsWith('/api/it/agents/coverage')) return route.fulfill(ok(IT_COVERAGE))
    if (path.endsWith('/api/it/agents')) return route.fulfill(ok({ data: IT_AGENTS, total: IT_AGENTS.length }))
    if (path.endsWith('/api/it/stocktake')) {
      if (method === 'POST') return route.fulfill(ok({ data: { id: 4, expected: 3 } }))
      return route.fulfill(ok({ data: IT_SESSIONS }))
    }
    if (/\/api\/it\/stocktake\/\d+$/.test(path)) return route.fulfill(ok({ data: IT_SESSION_DETAIL }))
    if (/\/api\/it\/stocktake\/\d+\/scan$/.test(path)) return route.fulfill(ok({ msg: 'Ditandai ditemukan' }))

    // ---- Transcoder ----
    if (path.endsWith('/api/transcoder/jobs')) {
      return route.fulfill(ok({ jobs: TRANSCODER_JOBS, nc_share: null }))
    }
    if (path.endsWith('/api/transcoder/ncshare')) {
      return route.fulfill(ok({ msg: 'Share publik tersimpan' }))
    }

    // Catch-all: daftar untuk path jamak, objek untuk sisanya.
    const looksLikeList = /\/(users|logs|drivers|vehicles|branches|documents|sequences|notifications)$/.test(path)
    return route.fulfill(ok(looksLikeList ? [] : {}))
  })
}
