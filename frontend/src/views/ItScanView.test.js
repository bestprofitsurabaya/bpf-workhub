import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ItScanView from './ItScanView.vue'

const { apiMock, routerMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  routerMock: { push: vi.fn(), route: { params: {}, query: {} } },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('vue-router', () => ({
  useRoute: () => routerMock.route,
  useRouter: () => ({ push: routerMock.push }),
}))

const ASSET = {
  asset_tag: 'SBY-IT-PC-0001', category: 'pc', brand: 'Dell', model: 'OptiPlex 7080',
  status: 'aktif', cond: 'baik', location_room: 'Trading', location_detail: 'Meja TRD02',
  assigned_to: 'Andi', updated_at: '2026-12-18 10:00:00',
}

function apiRouter(overrides = {}) {
  return vi.fn(async (path, opts = {}) => {
    const url = path.split('?')[0]
    if (url in overrides) {
      const v = overrides[url]
      return typeof v === 'function' ? v(path, opts) : v
    }
    if (url === '/api/it/assets/lookup') {
      const tag = opts?.params?.tag
      if (tag === 'SBY-IT-PC-0001') return { data: ASSET }
      throw new Error('Aset tidak ditemukan')
    }
    if (url === '/api/it/stocktake/5/scan') return { msg: 'Ditandai ditemukan' }
    if (url === '/api/it/assets/SBY-IT-PC-0001/condition') {
      return { msg: 'Kondisi disimpan', data: { ...ASSET, cond: 'rusak_berat', status: 'service' } }
    }
    throw new Error(`unmocked api path: ${url}`)
  })
}

const stubs = { 'router-link': { props: ['to'], template: '<a :href="to"><slot /></a>' } }
const mountView = () => mount(ItScanView, { global: { stubs } })

beforeEach(() => {
  vi.clearAllMocks()
  routerMock.route.query = {}
  apiMock.mockImplementation(apiRouter())
})

describe('ItScanView — pencarian tag', () => {
  it('merender PageHeader, kamera, input manual, tanpa emoji/ikon hilang', async () => {
    const w = mountView()
    expect(w.find('.page-header').text()).toContain('Scan Aset')
    expect(w.find('button.btn-primary').text()).toContain('Buka Kamera')
    expect(w.find('#scan-manual-tag').exists()).toBe(true)
    expect(w.findAll('[data-icon-missing]')).toHaveLength(0)
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\uFE0F]/u)
  })

  it('mencari aset dari tag manual (huruf kecil dinormalisasi) dan menampilkan kondisi', async () => {
    const w = mountView()
    await w.find('#scan-manual-tag').setValue('sby-it-pc-0001')
    await w.findAll('button').find((b) => b.text().includes('Cari Aset')).trigger('click')
    await flushPromises()

    const lookup = apiMock.mock.calls.find(([p]) => p === '/api/it/assets/lookup')
    expect(lookup[1].params.tag).toBe('SBY-IT-PC-0001')
    expect(w.text()).toContain('SBY-IT-PC-0001')
    expect(w.text()).toContain('Dell OptiPlex 7080')
    expect(w.text()).toContain('Trading · Meja TRD02')
    expect(w.findAll('.cond-btn').length).toBe(3)
    expect(w.find('.status-badge[data-tone="success"]').exists()).toBe(true)
  })

  it('menerima QR berupa URL detail aset dan mengambil segmen tag', async () => {
    const w = mountView()
    await w.find('#scan-manual-tag').setValue('https://nasbpfsby.duckdns.org:5000/it/assets/SBY-IT-PC-0001')
    await w.findAll('button').find((b) => b.text().includes('Cari Aset')).trigger('click')
    await flushPromises()
    const lookup = apiMock.mock.calls.find(([p]) => p === '/api/it/assets/lookup')
    expect(lookup[1].params.tag).toBe('SBY-IT-PC-0001')
  })

  it('menampilkan pesan error saat tag tidak ditemukan', async () => {
    const w = mountView()
    await w.find('#scan-manual-tag').setValue('SBY-IT-PC-9999')
    await w.findAll('button').find((b) => b.text().includes('Cari Aset')).trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Aset tidak ditemukan')
    expect(w.find('.alert-error').exists()).toBe(true)
  })

  it('mode stok opname menandai aset ditemukan saat lookup', async () => {
    routerMock.route.query = { session: '5' }
    const w = mountView()
    expect(w.text()).toContain('Mode stok opname sesi #5')
    await w.find('#scan-manual-tag').setValue('SBY-IT-PC-0001')
    await w.findAll('button').find((b) => b.text().includes('Cari Aset')).trigger('click')
    await flushPromises()
    const scan = apiMock.mock.calls.find(([p, o]) => p === '/api/it/stocktake/5/scan' && o?.method === 'POST')
    expect(scan).toBeTruthy()
    expect(scan[1].body).toEqual({ tag: 'SBY-IT-PC-0001' })
    expect(w.text()).toContain('Ditandai ditemukan')
  })
})

describe('ItScanView — ubah kondisi & kamera', () => {
  it('menekan kondisi Rusak Berat mengirim status service dan memperbarui tampilan', async () => {
    const w = mountView()
    await w.find('#scan-manual-tag').setValue('SBY-IT-PC-0001')
    await w.findAll('button').find((b) => b.text().includes('Cari Aset')).trigger('click')
    await flushPromises()

    await w.find('#scan-note').setValue('Layar mati')
    await w.findAll('.cond-btn').find((b) => b.text().includes('Rusak Berat')).trigger('click')
    await flushPromises()

    const post = apiMock.mock.calls.find(([p, o]) => p === '/api/it/assets/SBY-IT-PC-0001/condition' && o?.method === 'POST')
    expect(post).toBeTruthy()
    expect(post[1].body).toEqual({ cond: 'rusak_berat', note: 'Layar mati', status: 'service' })
    expect(w.text()).toContain('Kondisi disimpan')
    expect(w.find('.status-badge[data-tone="danger"]').exists()).toBe(true)
    expect(w.find('.status-badge[data-tone="warning"]').exists()).toBe(true)
  })

  it('kamera yang tidak didukung menampilkan pesan ramah, bukan crash', async () => {
    const w = mountView()
    await w.findAll('button').find((b) => b.text().includes('Buka Kamera')).trigger('click')
    await flushPromises()
    expect(w.find('.alert-warning').text()).toContain('belum mendukung pemindai QR')
  })
})
