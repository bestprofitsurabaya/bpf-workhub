import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import VoucherPanel from './VoucherPanel.vue'
import { useAuthStore } from '../stores/auth'
import { useStepupStore } from '../stores/stepup'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../api', () => ({ api: apiMock }))

const PENDING = {
  id: 1,
  display_id: 'BBM-SBY-20261113-0001',
  driver_name: 'BUDI',
  nopol: 'L 1234 AB',
  nominal: 130700,
  liter: 12.5,
  voucher_value: 130000,
  daily_code: 700,
  voucher_partner: 'SPBU 54.601.01',
  nota_no: 'INV-001',
  created_at: '2026-11-13T09:00:00',
  foto_odo_sebelum: 'odo.jpg',
  foto_nota_odo_sesudah: null,
  foto_struk: null,
  ml_anomaly_flag: 0,
}
const UNSETTLED = { ...PENDING, id: 2, display_id: 'BBM-SBY-20261113-0002' }
let anomalyPending = false
let settlementRows = []

function mockApi() {
  apiMock.mockImplementation((path, opts = {}) => {
    if (path === '/api/voucher/summary') {
      return Promise.resolve({
        pending: { count: 1, amount: 130700 },
        open: { count: 1, amount: 130700 },
        settled: { count: 0, amount: 0 },
        config: { value: 130000, partner: 'SPBU 54.601.01' },
      })
    }
    if (path === '/api/voucher/pending') return Promise.resolve({ data: [anomalyPending ? { ...PENDING, ml_anomaly_flag: 1 } : PENDING] })
    if (path === '/api/voucher/unsettled') return Promise.resolve({ data: [UNSETTLED] })
    if (path === '/api/voucher/settlements') {
      if (opts.method === 'POST') return Promise.resolve({ status: 'success', msg: 'Tagihan dibuat' })
      return Promise.resolve(settlementRows)
    }
    if (path === '/api/voucher/settlements/9') {
      return Promise.resolve({ settlement: settlementRows[0], items: [] })
    }
    if (path === '/api/voucher/settlements/9/pay') return Promise.resolve({ status: 'success', msg: 'Tagihan dibayar' })
    if (path === '/api/voucher/settlements/9/cancel') return Promise.resolve({ status: 'success', msg: 'Tagihan dibatalkan' })
    if (path === '/api/voucher/verify/1') return Promise.resolve({ status: 'success', msg: 'Voucher diverifikasi GA' })
    if (path === '/api/queue/anomaly-clear/1') return Promise.resolve({ status: 'success', msg: 'Anomali dikonfirmasi' })
    return Promise.resolve({})
  })
}

async function mountView(role = 'finance') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.user = { role, user_name: `${role}_sby`, full_name: `${role.toUpperCase()} SBY` }
  mockApi()
  const w = mount(VoucherPanel, { global: { plugins: [pinia] } })
  await flushPromises()
  await flushPromises()
  return w
}

describe('VoucherPanel — meja kerja voucher rekanan', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    anomalyPending = false
    settlementRows = []
  })

  it('menampilkan tiga angka: menunggu GA, belum ditagih, sudah ditagih', async () => {
    const w = await mountView()
    const txt = w.text()
    expect(txt).toContain('Menunggu verifikasi GA')
    expect(txt).toContain('Belum ditagih')
    expect(txt).toContain('Sudah masuk tagihan')
    expect(txt).toContain('Rp 130.700')
    expect(txt).toContain('Nilai cabang: Rp 130.000')
    w.unmount()
  })

  it('GA bisa memverifikasi voucher dari daftar pending', async () => {
    const w = await mountView('ga')
    const btn = w.findAll('button').find((b) => b.text().includes('Verifikasi'))
    expect(btn).toBeTruthy()
    await btn.trigger('click')
    await flushPromises()
    expect(apiMock).not.toHaveBeenCalledWith('/api/voucher/verify/1', { method: 'POST' })
    await w.findAll('button').find((b) => b.text() === 'Ya, verifikasi').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/voucher/verify/1', { method: 'POST' })
    w.unmount()
  })

  it('verifikasi voucher 428 STEPUP_REQUIRED: modal PIN lalu retry (v2.121.0)', async () => {
    const w = await mountView('ga')
    const base = apiMock.getMockImplementation()
    let calls = 0
    apiMock.mockImplementation((path, opts) => {
      if (path === '/api/voucher/verify/1') {
        calls += 1
        if (calls === 1) {
          const e = new Error('Verifikasi PIN ulang diperlukan untuk aksi ini.')
          e.status = 428
          e.data = { code: 'STEPUP_REQUIRED' }
          return Promise.reject(e)
        }
        return Promise.resolve({ status: 'success', msg: 'Voucher diverifikasi GA' })
      }
      if (path === '/api/step-up') return Promise.resolve({ status: 'success' })
      return base(path, opts)
    })
    const btn = w.findAll('button').find((b) => b.text().includes('Verifikasi'))
    await btn.trigger('click')
    await flushPromises()
    await w.findAll('button').find((b) => b.text() === 'Ya, verifikasi').trigger('click')
    await flushPromises()

    const stepup = useStepupStore()
    expect(stepup.open).toBe(true)
    await stepup.submit('123456')
    await flushPromises()
    expect(stepup.open).toBe(false)
    expect(calls).toBe(2)
    expect(w.text()).toContain('Voucher diverifikasi')
    w.unmount()
  })

  it('finance membuat tagihan periode dari voucher terpilih', async () => {
    const w = await mountView('finance')
    const checks = w.findAll('input[type="checkbox"]')
    expect(checks.length).toBeGreaterThanOrEqual(2)
    await checks[1].setValue(true)

    const btn = w.findAll('button').find((b) => b.text().includes('Buat tagihan'))
    expect(btn.attributes('disabled')).toBeUndefined()
    await btn.trigger('click')
    await flushPromises()

    const post = apiMock.mock.calls.find(([p, o]) => p === '/api/voucher/settlements' && o?.method === 'POST')
    expect(post).toBeTruthy()
    expect(post[1].body.tx_ids).toEqual([2])
    w.unmount()
  })

  it('voucher anomali memakai Verifikasi penuh: bersihkan lalu verifikasi', async () => {
    anomalyPending = true
    const w = await mountView('ga')
    const btn = w.find('[data-testid="voucher-verify-1"]')
    expect(btn.text()).toContain('Verifikasi penuh')
    await btn.trigger('click')
    await flushPromises()
    expect(apiMock).not.toHaveBeenCalledWith('/api/queue/anomaly-clear/1', { method: 'POST' })
    await w.findAll('button').find((b) => b.text() === 'Ya, verifikasi penuh').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/queue/anomaly-clear/1', { method: 'POST' })
    expect(apiMock).toHaveBeenCalledWith('/api/voucher/verify/1', { method: 'POST' })
    w.unmount()
  })


  it('empat tabel memakai DataTable di dalam .table-wrap', async () => {
    settlementRows = [{
      id: 9, display_id: 'STL-9', partner: 'SPBU 54.601.01', invoice_no: 'INV-9',
      voucher_count: 1, total_amount: 130700, status: 'draft',
      period_start: '2026-11-01', period_end: '2026-11-30',
    }]
    const w = await mountView()
    expect(w.findAll('.data-table')).toHaveLength(3)
    expect(w.findAll('.table-wrap table.tbl')).toHaveLength(3)

    await w.findAll('button').find((b) => b.text() === 'Detail').trigger('click')
    await flushPromises()
    const modal = w.findAll('.modal-box').pop()
    expect(modal.find('.data-table').exists()).toBe(true)
    expect(modal.find('.table-wrap table.tbl').exists()).toBe(true)
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u)
    w.unmount()
  })

  it('batalkan tagihan minta konfirmasi sebelum POST', async () => {
    settlementRows = [{
      id: 9, display_id: 'STL-9', partner: 'SPBU 54.601.01', voucher_count: 1,
      total_amount: 130700, status: 'draft',
      period_start: '2026-11-01', period_end: '2026-11-30',
    }]
    const w = await mountView()
    const cancel = w.findAll('button').find((b) => b.text() === 'Batalkan')
    expect(cancel).toBeTruthy()
    await cancel.trigger('click')
    await flushPromises()
    expect(apiMock).not.toHaveBeenCalledWith('/api/voucher/settlements/9/cancel', { method: 'POST' })

    await w.findAll('button').find((b) => b.text() === 'Ya, batalkan').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/voucher/settlements/9/cancel', { method: 'POST' })
    w.unmount()
  })

  it('GA tidak melihat tombol buat tagihan (hanya finance/admin)', async () => {
    const w = await mountView('ga')
    expect(w.findAll('button').some((b) => b.text().includes('Buat tagihan'))).toBe(false)
    w.unmount()
  })
})
