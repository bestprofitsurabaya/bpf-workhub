import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import RekapView from './RekapView.vue'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('../stores/auth', () => ({ useAuthStore: () => ({ user: { branch_code: 'SBY' } }) }))

const ROWS = [
  {
    id: 1, display_id: 'BBM-001', driver_name: 'BUDI', nopol: 'L 1234 AB',
    bbm_type: 'Pertalite', transaction_type: 'CLAIM', nominal: 130700, liter: 12.5,
    km_per_liter: 9.8, created_at: '2026-11-13 09:00:00', status: 'archived',
  },
  {
    id: 2, display_id: 'CASH-002', driver_name: 'RIVAN', nopol: 'L 5678 CD',
    bbm_type: 'Solar', transaction_type: 'CASH_LPJ', nominal: 130000, liter: 12.5,
    km_per_liter: 10.4, created_at: '2026-11-14 10:00:00', status: 'verified_ga',
  },
]
const RESP = {
  data: ROWS,
  summary: { total_nominal: 260700, total_liter: 25, avg_kml: 10.1 },
  total: 2,
  total_pages: 1,
}

beforeEach(() => {
  vi.clearAllMocks()
  apiMock.mockResolvedValue(RESP)
})

async function mountView() {
  const w = mount(RekapView)
  await flushPromises()
  return w
}

describe('RekapView', () => {
  it('memakai DataTable untuk daftar klaim final + KPI periode', async () => {
    const w = await mountView()
    const table = w.find('.data-table')
    expect(table.exists()).toBe(true)
    expect(table.find('.table-wrap table.tbl').exists()).toBe(true)
    expect(table.text()).toContain('BBM-001')
    expect(table.text()).toContain('LPJ Kasbon')
    expect(table.text()).toContain('Rp 130.700')
    expect(table.text()).toContain('Terarsip')
    expect(table.find('.badge').exists()).toBe(true)

    const txt = w.text()
    expect(txt).toContain('Klaim Final')
    expect(txt).toContain('Total Nominal')
    expect(txt).toContain('Rp 260.700')
    expect(txt).toContain('Total Liter')
    expect(txt).toContain('Rata-rata km/L')
  })

  it('tombol ekspor berlabel teks tanpa emoji', async () => {
    const w = await mountView()
    const labels = w.findAll('button').map((b) => b.text())
    expect(labels).toContain('Ekspor CSV')
    expect(labels).toContain('Pratinjau PDF')
    expect(labels).toContain('Unduh PDF')
    expect(w.find('.page-header').text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u)
    expect(w.find('.data-table').text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u)
  })

  it('keadaan kosong memakai EmptyState standar', async () => {
    apiMock.mockResolvedValue({ data: [], summary: null, total: 0, total_pages: 1 })
    const w = await mountView()
    const empty = w.find('.data-table .empty')
    expect(empty.exists()).toBe(true)
    expect(empty.text()).toContain('Tidak ada data pada filter ini.')
  })

  it('pager DataTable memuat halaman berikutnya lewat API', async () => {
    apiMock.mockImplementation((path, opts = {}) => Promise.resolve({
      ...RESP,
      data: opts.params?.page === 2 ? [ROWS[0]] : ROWS,
      total: 120,
      total_pages: 3,
    }))
    const w = await mountView()
    expect(w.find('.pager').text()).toContain('Halaman 1 / 3 · 120 entri')
    await w.findAll('.pager button').find((b) => b.text().includes('Berikutnya')).trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenLastCalledWith('/api/transactions/archive',
      expect.objectContaining({ params: expect.objectContaining({ page: 2 }) }))
    expect(w.find('.pager').text()).toContain('Halaman 2 / 3')
  })
})
