import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ItInventoryView from './ItInventoryView.vue'

const { apiMock, routerMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  routerMock: { push: vi.fn(), replace: vi.fn(), route: { query: {} } },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('vue-router', () => ({
  useRoute: () => routerMock.route,
  useRouter: () => ({ push: routerMock.push, replace: routerMock.replace }),
}))

const META = {
  categories: [
    { code: 'pc', label: 'PC / Laptop', icon: '💻' },
    { code: 'printer', label: 'Printer', icon: '🖨️' },
  ],
  statuses: ['aktif', 'rusak', 'service'],
  conditions: ['baik', 'rusak_ringan', 'rusak_berat'],
  branch: 'SBY',
  server_scan: { allowed: true, server_branch: 'SBY' },
}

const ASSETS = [
  {
    asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080',
    serial_number: 'SN-001', status: 'aktif', cond: 'baik', location_room: 'Trading',
    assigned_to: 'Andi', hostname: 'PC-TRD01', label_printed_at: '2026-12-01 09:00:00',
  },
  {
    asset_tag: 'SBY-IT-PRN-0002', category: 'printer', brand: 'Epson', model: 'L3250',
    serial_number: '', status: 'service', cond: 'rusak_berat', location_room: 'Gudang',
    assigned_to: '', hostname: '', label_printed_at: null,
  },
]

const SUMMARY = {
  total: 2,
  by_status: { aktif: 1, service: 1 },
  broken: 1,
  unlabeled: 1,
  candidates: 1,
  warranty_soon: 1,
  recent: [
    { kind: 'created', asset_tag: 'SBY-IT-PC-0001', note: 'Dibuat', created_at: '2026-12-18 10:00:00', actor: 'it' },
  ],
}

const CANDIDATES = [
  {
    id: 9, ip: '192.168.2.55', mac: 'AA:BB:CC:DD:EE:01', hostname: 'PC-BARU',
    vendor: 'Dell', open_ports: '135,445', category_suggest: 'pc', confidence: 0.9,
    reasons: ['OUI Dell', 'hostname PC'], last_seen: '2026-12-18 09:00:00', state: 'new',
  },
]

const COVERAGE = {
  covered: 1, targets: 2, missing: 1, percent: 50,
  hosts_stale: 0, hosts_failed: 0, hosts_outdated: 0, discovered_windows: 1,
  missing_hosts: [{ host: 'PC-GUDANG', ip: '192.168.2.56', asset_tag: 'SBY-IT-PC-0004' }],
}

const AGENTS = [
  {
    id: 1, hostname: 'PC-TRD01', host_key: 'pc-trd01', ip: '192.168.2.10',
    mac: 'AA:BB:CC:DD:EE:02', asset_tag: 'SBY-IT-PC-0001', agent_version: '1.4.0',
    outdated: false, deploy_status: 'installed', is_stale: false,
    last_report_at: '2026-12-18 09:30:00', days_since_report: 0, install_method: 'winrm',
  },
]

const SESSIONS = [
  { id: 3, location_room: 'Trading', started_by: 'it', started_at: '2026-12-17 09:00:00', closed_at: null, total_found: 1, total_expected: 2 },
]
const SESSION_DETAIL = {
  session: { id: 3, location_room: 'Trading', started_at: '2026-12-17 09:00:00', closed_at: null },
  items: [
    { id: 1, asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080', location_room: 'Trading', result: 'found', scanned_at: '2026-12-17 09:05:00' },
    { id: 2, asset_tag: 'SBY-IT-PC-0002', category: 'pc', brand: 'HP', model: 'ProDesk', location_room: 'Trading', result: 'missing', scanned_at: null },
  ],
}

function apiRouter(overrides = {}) {
  return vi.fn(async (path, opts = {}) => {
    const url = path.split('?')[0]
    if (url in overrides) {
      const v = overrides[url]
      return typeof v === 'function' ? v(path, opts) : v
    }
    if (url === '/api/it/assets' && opts.method === 'POST') return { msg: 'Aset SBY-IT-PC-0009 dibuat' }
    if (url === '/api/it/discovery/candidates/9/adopt') return { msg: 'Kandidat menjadi aset' }
    if (url === '/api/it/stocktake' && opts.method === 'POST') return { data: { id: 4, expected: 2 } }
    if (url === '/api/it/stocktake' && !opts.method) return { data: SESSIONS }
    if (url === '/api/it/stocktake/3') return { data: SESSION_DETAIL }
    if (url === '/api/it/stocktake/4') return { data: { session: { id: 4, location_room: null, closed_at: null }, items: [] } }
    const table = {
      '/api/it/meta': META,
      '/api/it/summary': SUMMARY,
      '/api/it/reports/warranty': {
        data: [{ id: 1, asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080', warranty_until: '2026-12-25', location_room: 'Trading', assigned_to: 'Andi' }],
      },
      '/api/it/assets': (path2, o) => (o?.method === 'POST' ? { msg: 'ok' } : { data: ASSETS, total: 2 }),
      '/api/it/discovery/candidates': { data: CANDIDATES },
      '/api/it/discovery/runs': { data: [{ id: 7, status: 'ok', method: 'arp', subnet: '192.168.2.0/24', found: 4, new_count: 1, started_at: '2026-12-18 08:00:00' }] },
      '/api/it/agents/coverage': COVERAGE,
      '/api/it/agents': { data: AGENTS, total: 1 },
    }
    if (url in table) {
      const v = table[url]
      return typeof v === 'function' ? v(path, opts) : v
    }
    throw new Error(`unmocked api path: ${url}`)
  })
}

const stubs = { 'router-link': { props: ['to'], template: '<a :href="to"><slot /></a>' } }
const mountView = () => mount(ItInventoryView, { global: { stubs } })
const clickTab = async (w, key) => {
  const tab = w.find(`[role="tab"][id="tab-${key}"]`)
  expect(tab.exists()).toBe(true)
  await tab.trigger('click')
  await flushPromises()
}

beforeEach(() => {
  vi.clearAllMocks()
  routerMock.route.query = {}
  apiMock.mockImplementation(apiRouter())
})

describe('ItInventoryView — dashboard & struktur standar', () => {
  it('merender PageHeader, TabsNav, StatCard, dan tanpa emoji/ikon hilang', async () => {
    const w = mountView()
    await flushPromises()

    expect(w.find('.page-header').text()).toContain('Inventaris IT')
    expect(w.findAll('[role="tab"]').length).toBe(5)
    expect(w.find('#panel-dashboard').exists()).toBe(true)
    expect(w.findAll('.stat-card').length).toBeGreaterThanOrEqual(6)
    expect(w.text()).toContain('2')
    expect(w.text()).toContain('SBY-IT-PC-0001')
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/u)
    expect(w.findAll('[data-icon-missing]')).toHaveLength(0)
  })

  it('memiliki tombol aksi berlabel teks dan tombol ikon ber-aria-label + title', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'assets')

    const printBtn = w.find('button[aria-label="Cetak label SBY-IT-PC-0001"]')
    expect(printBtn.exists()).toBe(true)
    expect(printBtn.attributes('title')).toBe('Cetak label SBY-IT-PC-0001')
    expect(w.find('.page-header').text()).toContain('Tambah Aset')
  })
})

describe('ItInventoryView — tab Aset', () => {
  it('pindah tab memperbarui URL, memuat aset, dan memakai DataTable standar', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'assets')

    expect(routerMock.replace).toHaveBeenCalledWith(expect.objectContaining({ query: expect.objectContaining({ tab: 'assets' }) }))
    const table = w.find('#panel-assets table')
    expect(table.exists()).toBe(true)
    expect(table.find('caption').text()).toBe('Daftar aset IT')
    expect(table.findAll('th[scope="col"]').length).toBeGreaterThan(5)
    expect(table.text()).toContain('SBY-IT-PC-0001')
    expect(table.text()).toContain('PC / Desktop')
    expect(table.text()).toContain('Rusak Berat')
    // ikon kategori berasal dari registri, bukan emoji dari /api/it/meta
    expect(table.text()).not.toContain('💻')
    expect(table.find('svg[data-icon="box"]').exists()).toBe(true)
    // badge status & label
    expect(table.findAll('.status-badge').length).toBeGreaterThan(0)
    expect(table.text()).toContain('tercetak')
    expect(table.text()).toContain('belum')
  })

  it('filter pencarian mengirim parameter q dan reset mengembalikan filter', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'assets')

    const search = w.find('input[aria-label="Cari aset"]')
    await search.setValue('epson')
    await w.find('#panel-assets button.btn').trigger('click') // Terapkan
    await flushPromises()
    const lastAssets = apiMock.mock.calls.filter(([p, o]) => p === '/api/it/assets' && o?.params).at(-1)
    expect(lastAssets[1].params.q).toBe('epson')

    await w.findAll('#panel-assets button').find((b) => b.text().includes('Reset')).trigger('click')
    await flushPromises()
    const afterReset = apiMock.mock.calls.filter(([p, o]) => p === '/api/it/assets' && o?.params).at(-1)
    expect(afterReset[1].params.q).toBe('')
  })

  it('tambah aset lewat modal memanggil POST /api/it/assets', async () => {
    const w = mountView()
    await flushPromises()
    await w.findAll('button').find((b) => b.text().includes('Tambah Aset')).trigger('click')
    await flushPromises()

    expect(w.find('.modal-box').text()).toContain('Tambah Aset IT')
    await w.find('#add-brand').setValue('Lenovo')
    const save = w.findAll('.modal-box button').find((b) => b.text().includes('Simpan Aset'))
    await save.trigger('click')
    await flushPromises()

    const post = apiMock.mock.calls.find(([p, o]) => p === '/api/it/assets' && o?.method === 'POST')
    expect(post).toBeTruthy()
    expect(post[1].body.brand).toBe('Lenovo')
    expect(w.text()).toContain('Aset SBY-IT-PC-0009 dibuat')
  })
})

describe('ItInventoryView — tab Jaringan & stok opname', () => {
  it('menampilkan cakupan agen, kandidat, dan adopsi kandidat', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'discovery')

    expect(w.text()).toContain('1/2 PC tercakup')
    expect(w.text()).toContain('50%')
    expect(w.find('[role="progressbar"]').attributes('aria-valuenow')).toBe('50')
    expect(w.text()).toContain('PC-TRD01')
    expect(w.text()).toContain('192.168.2.55')
    expect(w.text()).toContain('Keyakinan')
    expect(w.text()).toContain('90%')
    expect(w.text()).toContain('Riwayat Sapuan')
    expect(w.find('#panel-discovery').text()).toContain('Pindai Jaringan Sekarang')
    expect(w.findAll('[data-icon-missing]')).toHaveLength(0)

    await w.findAll('button').find((b) => b.text() === 'Jadikan Aset').trigger('click')
    await flushPromises()
    expect(w.find('.modal-box').text()).toContain('Jadikan Aset — 192.168.2.55')
    await w.findAll('.modal-box button').find((b) => b.text() === 'Buat Aset').trigger('click')
    await flushPromises()
    const post = apiMock.mock.calls.find(([p, o]) => p.includes('/discovery/candidates/9/adopt') && o?.method === 'POST')
    expect(post).toBeTruthy()
  })

  it('cabang non-SBY tidak menampilkan tombol sapuan server dan menampilkan panduan agen', async () => {
    apiMock.mockImplementation(apiRouter({
      '/api/it/meta': {
        ...META,
        branch: 'BDG',
        server_scan: { allowed: false, server_branch: 'SBY' },
      },
    }))
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'discovery')

    const panel = w.find('#panel-discovery')
    expect(panel.text()).not.toContain('Pindai Jaringan Sekarang')
    expect(panel.text()).toContain('install_it_discovery_agent.sh')
    expect(panel.text()).toContain('install_it_discovery_agent.ps1')
    expect(panel.text()).toContain('Python 3')
    expect(panel.text()).toContain('--dry-run')
    expect(panel.text()).toContain('/workhub')
    expect(panel.text()).not.toContain(':5000')
    expect(w.findAll('[data-icon-missing]')).toHaveLength(0)
  })

  it('mengabaikan kandidat memakai ConfirmDialog (bukan confirm native)', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'discovery')

    const nativeConfirm = vi.fn(() => true)
    vi.stubGlobal('confirm', nativeConfirm)
    await w.findAll('button').find((b) => b.text() === 'Abaikan').trigger('click')
    await flushPromises()
    expect(nativeConfirm).not.toHaveBeenCalled()
    expect(w.find('.modal-box').text()).toContain('Abaikan kandidat')
    await w.findAll('.modal-box button').find((b) => b.text() === 'Batal').trigger('click')
    await flushPromises()
    vi.unstubAllGlobals()
  })

  it('stok opname menampilkan detail sesi dan tabel riwayat', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'stocktake')

    expect(w.text()).toContain('Mulai Sesi Stok Opname')
    expect(w.text()).toContain('Riwayat Sesi')
    expect(w.text()).toContain('1 / 2')
    await w.findAll('#panel-stocktake button').find((b) => b.text() === 'Lihat').trigger('click')
    await flushPromises()

    expect(w.find('#panel-stocktake').text()).toContain('Sesi #3 — Trading')
    expect(w.find('#panel-stocktake').text()).toContain('1 ditemukan')
    expect(w.find('#panel-stocktake').text()).toContain('1 belum')
    expect(w.find('#panel-stocktake table caption').text()).toBe('Aset dalam sesi stok opname')
  })

  it('tab Label & QR menampilkan prosedur tanpa emoji', async () => {
    const w = mountView()
    await flushPromises()
    await clickTab(w, 'labels')
    expect(w.text()).toContain('Cetak Label QR')
    expect(w.text()).toContain('Prosedur Baku Pelabelan')
    expect(w.find('#label-layout').exists()).toBe(true)
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/u)
  })
})
