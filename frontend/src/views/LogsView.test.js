import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import LogsView from './LogsView.vue'

const { apiMock, authMock } = vi.hoisted(() => ({
  apiMock: vi.fn(),
  authMock: { isHoAdmin: false },
}))
vi.mock('../api', () => ({ api: apiMock }))
vi.mock('../stores/auth', () => ({ useAuthStore: () => authMock }))

const now = new Date()
const LOGS = [
  { id: 1, action: 'approve_ga', user_type: 'ga', user_name: 'GA1', created_at: now.toISOString(), transaction_id: 1, ip_address: '1.1.1.1' },
  { id: 2, action: 'payout', user_type: 'finance', user_name: 'FIN1', created_at: new Date(now.getTime() - 864e5).toISOString(), transaction_id: 2, ip_address: '2.2.2.2' },
  { id: 3, action: 'approve_ga', user_type: 'ga', user_name: 'GA2', created_at: now.toISOString(), transaction_id: 3, ip_address: '3.3.3.3' },
]

const PK_REPORT = {
  status: 'ok',
  data: {
    per_user: [{
      user: 'it_sby', role: 'it_sby', jobs: 2, files: 3, done: 2, skipped: 1, failed: 0,
      size_before: 3000000, size_after: 1400000, saved_bytes: 1600000, ratio_pct: 53.3,
      last_at: '2026-10-16 09:01:00',
    }],
    totals: { jobs: 2, files: 3, done: 2, skipped: 1, failed: 0, users: 1,
              size_before: 3000000, size_after: 1400000, saved_bytes: 1600000, ratio_pct: 53.3 },
    recent: [],
    meta: { branch: 'current', date_from: '', date_to: '', rows: 4 },
  },
}

/** Laporan PDF Kit punya endpoint sendiri — mock harus membedakannya. */
const mockApi = (logs = LOGS, report = PK_REPORT) => (path) =>
  Promise.resolve(path === '/api/pdfkit/report' ? report : logs)

describe('LogsView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    authMock.isHoAdmin = false
    apiMock.mockImplementation(mockApi())
  })

  it('merender seluruh log + badge hari ini & total', async () => {
    const w = mount(LogsView)
    await flushPromises()
    expect(w.text()).toContain('GA1')
    expect(w.text()).toContain('FIN1')
    expect(w.text()).toContain('Approve Ga') // label aksi dibersihkan
    expect(w.text()).toContain('Hari ini: 2')
    expect(w.text()).toContain('Total: 3 / 3')
  })

  it('filter aksi menyaring baris dan memperbarui badge total', async () => {
    const w = mount(LogsView)
    await flushPromises()
    const select = w.findAll('select')[1] // [0]=Cabang, [1]=Aksi, [2]=Peran
    await select.setValue('approve_ga')
    // tabel audit log ditandai .tbl-logs — tabel laporan PDF Kit punya barisnya sendiri
    expect(w.findAll('.tbl-logs tbody tr').length).toBe(2)
    expect(w.text()).toContain('Total: 2 / 3')
  })

  it('filter peran menyaring baris', async () => {
    const w = mount(LogsView)
    await flushPromises()
    const selects = w.findAll('select')
    await selects[2].setValue('finance')
    expect(w.findAll('.tbl-logs tbody tr').length).toBe(1)
    expect(w.text()).toContain('FIN1')
  })

  it('memakai FilterBar, DataTable, dan StatusBadge standar', async () => {
    const w = mount(LogsView)
    await flushPromises()
    expect(w.find('.filter-bar').exists()).toBe(true)
    expect(w.find('.data-table').exists()).toBe(true)
    expect(w.find('.tbl-logs').exists()).toBe(true)
    expect(w.findAll('.status-badge').length).toBeGreaterThanOrEqual(3)
  })

  it('reset filter mengembalikan seluruh log', async () => {
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('select')[1].setValue('approve_ga')
    expect(w.text()).toContain('Total: 2 / 3')
    const reset = w.findAll('button').find((b) => b.text() === 'Reset')
    expect(reset).toBeTruthy()
    await reset.trigger('click')
    expect(w.text()).toContain('Total: 3 / 3')
  })

  it('menampilkan pesan kosong saat tidak ada log', async () => {
    apiMock.mockResolvedValue([])
    const w = mount(LogsView)
    await flushPromises()
    expect(w.text()).toContain('Tidak ada data dengan filter ini.')
  })
})
describe('LogsView — laporan pemakaian PDF Kit (v2.47.0)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    apiMock.mockImplementation(mockApi())
  })

  it('menampilkan total & rincian per user', async () => {
    const w = mount(LogsView)
    await flushPromises()
    expect(w.text()).toContain('Pemakaian PDF Kit')
    expect(w.text()).toContain('🗜️ 2 job')
    expect(w.text()).toContain('📄 3 berkas')
    expect(w.text()).toContain('✅ 2 berhasil dikompres')
    expect(w.text()).toContain('➖ 1 dilewati/dilindungi')
    expect(w.text()).toContain('Hemat 1.53 MB (53.3%)')
    const row = w.find('.tbl-pk tbody tr')
    expect(row.text()).toContain('it_sby')
    expect(row.text()).toContain('1.53 MB')
    expect(row.text()).toContain('2026-10-16 09:01:00')
  })

  it('filter tanggal meminta laporan ulang dengan parameter', async () => {
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('input[type="date"]')[0].setValue('2026-10-01')
    await w.findAll('button').find((b) => b.text().includes('Terapkan')).trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/pdfkit/report', expect.objectContaining({
      params: expect.objectContaining({ date_from: '2026-10-01' }),
    }))
  })

  it('gagal memuat laporan → pesan error panel, audit log tetap tampil', async () => {
    apiMock.mockImplementation((path) =>
      path === '/api/pdfkit/report'
        ? Promise.reject(new Error('DB error'))
        : Promise.resolve(LOGS))
    const w = mount(LogsView)
    await flushPromises()
    expect(w.text()).toContain('DB error')
    expect(w.text()).toContain('GA1')
  })
})

describe('LogsView — detail snapshot (v2.37.3)', () => {
  const DETAIL = {
    id: 1,
    action: 'water_purchase_delete',
    user_type: 'finance',
    user_name: 'FIN1',
    created_at: '2026-09-07T13:00:00',
    transaction_id: null,
    ip_address: '2.2.2.2',
    branch_code: 'SBY',
    old_data: { display_id: 'WTR-SBY-20260907-0016', status: 'verified', items: [{ brand: 'AQUA', quantity: 3 }] },
    new_data: null,
    user_agent: 'Mozilla/5.0 E2E',
  }

  beforeEach(() => {
    vi.clearAllMocks()
    // Setiap GET /api/audit-logs/<id> → detail dgn id yang sesuai.
    apiMock.mockImplementation((path) => {
      if (path.startsWith('/api/audit-logs/')) {
        return Promise.resolve({ ...DETAIL, id: Number(path.split('/').pop()) })
      }
      return Promise.resolve(LOGS)
    })
  })

  it('klik 🔍 memuat & menampilkan snapshot old_data + new_data', async () => {
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('button').find((b) => b.text() === '🔍').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/audit-logs/1')
    expect(w.text()).toContain('Data Lama')
    expect(w.text()).toContain('WTR-SBY-20260907-0016')
  })

  it('kunci detail mengikuti entri yang diklik (bukan selalu id pertama)', async () => {
    const w = mount(LogsView)
    await flushPromises()
    // entri kedua (id=2) → GET /api/audit-logs/2
    const btns = w.findAll('button').filter((b) => b.text() === '🔍')
    await btns[1].trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/audit-logs/2')
    expect(w.text()).toContain('Detail Log #2')
  })

  it('entri tanpa snapshot menampilkan pesan', async () => {
    apiMock.mockImplementation((path) => {
      if (path === '/api/audit-logs/1') return Promise.resolve({ ...LOGS[0], old_data: null, new_data: null })
      return Promise.resolve(LOGS)
    })
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('button').find((b) => b.text() === '🔍').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('tidak menyimpan snapshot')
  })

  it('gagal memuat detail → pesan error di modal, list tetap utuh', async () => {
    apiMock.mockImplementation((path) => {
      if (path === '/api/audit-logs/1') return Promise.reject(new Error('DB error'))
      return Promise.resolve(LOGS)
    })
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('button').find((b) => b.text() === '🔍').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('DB error')
    expect(w.text()).toContain('GA1') // list tetap tampil
  })

  it('tombol tutup menutup modal detail', async () => {
    const w = mount(LogsView)
    await flushPromises()
    await w.findAll('button').find((b) => b.text() === '🔍').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Data Lama')
    await w.findAll('button').find((b) => b.text() === 'Tutup').trigger('click')
    expect(w.text()).not.toContain('Data Lama')
  })
})


// v2.116.0 — audit lintas cabang untuk Admin Pusat.
describe('LogsView — audit lintas cabang (Pusat)', () => {
  const CROSS = {
    logs: [
      { id: 9, branch: 'MLG', branch_code: 'MLG', action: 'delete_tx',
        user_type: 'admin', user_name: 'admin_mlg', created_at: now.toISOString() },
      { id: 3, branch: 'SBY', branch_code: 'SBY', action: 'approve_ga',
        user_type: 'ga', user_name: 'ga_sby', created_at: now.toISOString() },
    ],
    summary: { branches: 2, returned: 2, days: 7, per_branch: 50,
               generated_at: '2026-11-18 12:00:00' },
    errors: [{ branch: 'BDG', error: 'DB tidak dapat dihubungi' }],
  }

  it('Admin cabang tidak melihat pilihan Semua cabang', async () => {
    authMock.isHoAdmin = false
    const w = mount(LogsView)
    await flushPromises()
    expect(w.findAll('select')[0].find('option[value="all"]').exists()).toBe(false)
  })

  it('Admin Pusat bisa menggabungkan log semua cabang', async () => {
    authMock.isHoAdmin = true
    apiMock.mockImplementation((path) => {
      if (path === '/api/admin/audit-logs/all') return Promise.resolve(CROSS)
      if (path === '/api/pdfkit/report') return Promise.resolve(PK_REPORT)
      return Promise.resolve(LOGS)
    })
    const w = mount(LogsView)
    await flushPromises()
    const select = w.find('select')
    expect(select.find('option[value="all"]').exists()).toBe(true)
    await select.setValue('all')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/admin/audit-logs/all',
      { params: { days: 7, per_branch: 50 } })
    expect(w.text()).toContain('admin_mlg')
    expect(w.text()).toContain('ga_sby')
    expect(w.text()).toContain('2 cabang')
    expect(w.text()).toContain('BDG')
  })

  it('detail baris gabungan memakai endpoint per cabang', async () => {
    authMock.isHoAdmin = true
    apiMock.mockImplementation((path) => {
      if (path === '/api/admin/audit-logs/all') return Promise.resolve(CROSS)
      if (path === '/api/admin/audit-logs/all/MLG/9') {
        return Promise.resolve({ ...CROSS.logs[0], old_data: null, new_data: null })
      }
      if (path === '/api/pdfkit/report') return Promise.resolve(PK_REPORT)
      return Promise.resolve(LOGS)
    })
    const w = mount(LogsView)
    await flushPromises()
    await w.find('select').setValue('all')
    await flushPromises()
    await w.find('.tbl-logs tbody tr button').trigger('click')
    await flushPromises()
    expect(apiMock).toHaveBeenCalledWith('/api/admin/audit-logs/all/MLG/9')
  })
})
