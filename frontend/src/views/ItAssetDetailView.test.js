import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ItAssetDetailView from './ItAssetDetailView.vue'

const { apiMock, routerMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  routerMock: { push: vi.fn(), route: { params: { tag: 'sby-it-pc-0001' }, query: {} } },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('vue-router', () => ({
  useRoute: () => routerMock.route,
  useRouter: () => ({ push: routerMock.push }),
}))

const META = {
  categories: [{ code: 'pc', label: 'PC / Laptop', icon: '💻' }],
  statuses: ['aktif', 'service', 'disposed'],
  conditions: ['baik', 'rusak_ringan', 'rusak_berat'],
}

const ASSET = {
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
  ],
}

function apiRouter(overrides = {}) {
  return vi.fn(async (path, opts = {}) => {
    const url = path.split('?')[0]
    if (url in overrides) {
      const v = overrides[url]
      return typeof v === 'function' ? v(path, opts) : v
    }
    if (url === '/api/it/meta') return META
    if (url === '/api/it/assets/SBY-IT-PC-0001') {
      if (opts.method === 'PATCH') return { msg: 'Aset diperbarui' }
      return { data: ASSET }
    }
    if (url === '/api/it/assets/SBY-IT-PC-0001/events') return { msg: 'Catatan ditambahkan' }
    throw new Error(`unmocked api path: ${url}`)
  })
}

const stubs = { 'router-link': { props: ['to'], template: '<a :href="to"><slot /></a>' } }
const mountView = () => mount(ItAssetDetailView, { global: { stubs } })

beforeEach(() => {
  vi.clearAllMocks()
  routerMock.route.params = { tag: 'sby-it-pc-0001' }
  apiMock.mockImplementation(apiRouter())
})
afterEach(() => {
  vi.restoreAllMocks()
})

describe('ItAssetDetailView — tampilan detail', () => {
  it('merender PageHeader, SectionCard, StatusBadge, dan riwayat tanpa emoji', async () => {
    const w = mountView()
    await flushPromises()

    expect(w.find('.page-header').text()).toContain('SBY-IT-PC-0001')
    expect(w.text()).toContain('Dell OptiPlex 7080')
    expect(w.findAll('.section-card').length).toBeGreaterThanOrEqual(5)
    expect(w.text()).toContain('Aktif')
    expect(w.find('.status-badge[data-tone="success"]').exists()).toBe(true)
    expect(w.text()).toContain('Ganti SSD 512 GB')
    expect(w.text()).toContain('cond: rusak_ringan → baik')
    expect(w.findAll('[data-icon-missing]')).toHaveLength(0)
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/u)
  })

  it('menampilkan loading lalu error dengan tombol coba lagi', async () => {
    let fail = true
    apiMock.mockImplementation(apiRouter({
      '/api/it/assets/SBY-IT-PC-0001': () => {
        if (fail) { fail = false; return Promise.reject(new Error('Aset tidak ditemukan')) }
        return { data: ASSET }
      },
    }))
    const w = mountView()
    await flushPromises()
    expect(w.text()).toContain('Aset tidak ditemukan')
    await w.findAll('button').find((b) => b.text().includes('Coba lagi') || b.text().includes('Retry')).trigger('click')
    await flushPromises()
    expect(w.text()).toContain('SBY-IT-PC-0001')
  })
})

describe('ItAssetDetailView — aksi', () => {
  it('ubah kondisi cepat memakai fetch FormData dengan status service untuk rusak berat', async () => {
    const fetchMock = vi.fn(async () => ({ ok: true, json: async () => ({ msg: 'Kondisi diperbarui' }) }))
    vi.stubGlobal('fetch', fetchMock)
    const w = mountView()
    await flushPromises()

    await w.findAll('.cond-btn').find((b) => b.text().includes('Rusak Berat')).trigger('click')
    await flushPromises()

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, opts] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/it/assets/SBY-IT-PC-0001/condition')
    expect(opts.method).toBe('POST')
    expect(opts.body).toBeInstanceOf(FormData)
    expect(opts.body.get('cond')).toBe('rusak_berat')
    expect(opts.body.get('status')).toBe('service')
    expect(w.text()).toContain('Kondisi diperbarui')
    vi.unstubAllGlobals()
  })

  it('tambah catatan lewat modal memvalidasi lalu POST events', async () => {
    const w = mountView()
    await flushPromises()
    await w.findAll('button').find((b) => b.text().includes('Tambah Catatan')).trigger('click')
    await flushPromises()
    expect(w.find('.modal-box').text()).toContain('Catatan Baru')

    await w.find('#note-body').setValue('Servis keyboard vendor XYZ')
    await w.findAll('.modal-box button').find((b) => b.text() === 'Simpan').trigger('click')
    await flushPromises()

    const post = apiMock.mock.calls.find(([p, o]) => p === '/api/it/assets/SBY-IT-PC-0001/events' && o?.method === 'POST')
    expect(post).toBeTruthy()
    expect(post[1].body.note).toBe('Servis keyboard vendor XYZ')
    expect(w.text()).toContain('Catatan ditambahkan')
  })

  it('edit data lewat modal mengirim PATCH dan menutup modal', async () => {
    const w = mountView()
    await flushPromises()
    await w.findAll('button').find((b) => b.text().includes('Edit Data')).trigger('click')
    await flushPromises()

    expect(w.find('.modal-box').text()).toContain('Edit — SBY-IT-PC-0001')
    await w.find('#edit-brand').setValue('Dell Indonesia')
    await w.findAll('.modal-box button').find((b) => b.text() === 'Simpan').trigger('click')
    await flushPromises()

    const patch = apiMock.mock.calls.find(([p, o]) => p === '/api/it/assets/SBY-IT-PC-0001' && o?.method === 'PATCH')
    expect(patch).toBeTruthy()
    expect(patch[1].body.brand).toBe('Dell Indonesia')
    expect(w.find('.modal-box').exists()).toBe(false)
    expect(w.text()).toContain('Aset diperbarui')
  })
})
