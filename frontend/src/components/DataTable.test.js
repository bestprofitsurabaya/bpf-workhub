import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import DataTable from './DataTable.vue'

const COLUMNS = [
  { key: 'name', label: 'Nama' },
  { key: 'status', label: 'Status' },
]
const ROWS = [
  { id: 1, name: 'Satu', status: 'ok' },
  { id: 2, name: 'Dua', status: 'stale' },
]

describe('DataTable', () => {
  it('merender kolom, baris, dan slot sel', () => {
    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: ROWS },
      slots: {
        'cell-status': '<span class="status-uji">{{ value }}</span>',
      },
    })
    expect(w.findAll('thead th').map((th) => th.text())).toEqual(['Nama', 'Status'])
    expect(w.findAll('tbody tr')).toHaveLength(2)
    expect(w.findAll('.status-uji').map((s) => s.text())).toEqual(['ok', 'stale'])
  })

  it('menampilkan empty state saat tidak ada baris', () => {
    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: [], emptyText: 'Tidak ada akun.' },
    })
    expect(w.find('td.empty').text()).toBe('Tidak ada akun.')
    expect(w.find('td.empty').attributes('colspan')).toBe('2')
  })

  it('menampilkan loading lalu error dengan tombol coba lagi', async () => {
    const loading = mount(DataTable, {
      props: { columns: COLUMNS, rows: [], loading: true },
    })
    expect(loading.find('.skeleton').exists()).toBe(true)
    loading.unmount()

    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: [], error: 'Gagal memuat' },
    })
    expect(w.text()).toContain('Gagal memuat')
    await w.find('button').trigger('click')
    expect(w.emitted('retry')).toHaveLength(1)
  })

  it('meneruskan paginasi ke Pager', async () => {
    const w = mount(DataTable, {
      props: {
        columns: COLUMNS, rows: ROWS, page: 1, pageCount: 2,
        total: 21, unit: 'user',
      },
    })
    expect(w.find('.pager').text()).toContain('21 user')
    const next = w.findAll('.pager button')[1]
    await next.trigger('click')
    expect(w.emitted('update:page')[0]).toEqual([2])
  })

  it('halaman basi tidak mengklaim tidak ada data bila total masih ada', async () => {
    const w = mount(DataTable, {
      props: {
        columns: COLUMNS, rows: [], page: 2, pageCount: 1, total: 20, unit: 'akun',
        emptyText: 'Tidak ada akun.',
      },
    })
    expect(w.text()).not.toContain('Tidak ada akun.')
    expect(w.text()).toContain('Halaman ini kosong')
    const back = w.findAll('button').find((b) => b.text().includes('halaman 1'))
    expect(back).toBeTruthy()
    await back.trigger('click')
    expect(w.emitted('update:page')[0]).toEqual([1])
  })

  it('meneruskan kelas tabel khusus (mis. tbl-logs, tbl-stick)', () => {
    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: ROWS, tableClass: 'tbl tbl-logs tbl-stick' },
    })
    expect(w.find('table').classes()).toEqual(['tbl', 'tbl-logs', 'tbl-stick'])
  })

  it('merender slot header-<key> di dalam th ber-scope col', () => {
    const w = mount(DataTable, {
      props: {
        columns: [{ key: 'select', label: 'Pilih' }, ...COLUMNS],
        rows: ROWS,
      },
      slots: {
        'header-select': '<input type="checkbox" aria-label="Pilih semua" />',
      },
    })
    const first = w.findAll('thead th')[0]
    expect(first.attributes('scope')).toBe('col')
    expect(first.find('input[aria-label="Pilih semua"]').exists()).toBe(true)
    expect(first.text()).toBe('')
    // kolom tanpa slot tetap memakai label kolom
    expect(w.findAll('thead th')[1].text()).toBe('Nama')
  })

  it('merender slot table-footer di dalam tfoot', () => {
    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: ROWS },
      slots: { 'table-footer': '<tr><td colspan="2" class="foot-uji">Total 2</td></tr>' },
    })
    expect(w.find('tfoot .foot-uji').text()).toBe('Total 2')
  })

  it('memakai indeks sebagai key bila baris tidak punya id', () => {
    const w = mount(DataTable, {
      props: { columns: COLUMNS, rows: [{ name: 'Tanpa ID', status: 'ok' }] },
    })
    expect(w.findAll('tbody tr')).toHaveLength(1)
    expect(w.text()).toContain('Tanpa ID')
  })
})
