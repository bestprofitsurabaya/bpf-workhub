import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import AccessMatrixView from './AccessMatrixView.vue'
import { useRealtimeStore } from '../stores/realtime'

const { downloadCsvMock } = vi.hoisted(() => ({ downloadCsvMock: vi.fn() }))

vi.mock('../utils/csv.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, downloadCsv: downloadCsvMock }
})
vi.mock('../stores/auth', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, useAuthStore: () => ({ role: 'admin', isHoAdmin: true }) }
})

function mountView() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return mount(AccessMatrixView, { global: { plugins: [pinia] } })
}

describe('AccessMatrixView', () => {
  beforeEach(() => { vi.clearAllMocks() })

  it('menampilkan komponen standar dan label bukti dokumentasi', () => {
    const w = mountView()
    expect(w.find('.section-card').exists()).toBe(true)
    expect(w.find('.filter-bar').exists()).toBe(true)
    expect(w.find('.data-table').exists()).toBe(true)
    expect(w.text()).toContain('Matriks Akses')
    expect(w.text().toLowerCase()).toContain('bukan mesin otorisasi')
  })

  it('memuat seluruh menu dan role', () => {
    const w = mountView()
    expect(w.findAll('.data-table tbody tr').length).toBeGreaterThanOrEqual(25)
    expect(w.text()).toContain('User & Driver')
    expect(w.text()).toContain('Audit Log')
    w.unmount()
  })

  it('filter peran hanya menyisakan menu yang mengizinkan role itu', () => {
    const w = mountView()
    const select = w.find('select[aria-label="Filter peran"]')
    expect(select.exists()).toBe(true)
    return select.setValue('ga').then(() => {
      expect(w.text()).toContain('Dashboard GA')
      expect(w.text()).not.toContain('User & Driver')
      w.unmount()
    })
  })

  it('filter lingkup HO hanya menampilkan menu HO', () => {
    const w = mountView()
    return w.find('select[aria-label="Filter lingkup"]').setValue('HO').then(() => {
      expect(w.text()).toContain('Audit Log')
      expect(w.text()).not.toContain('User & Driver')
      w.unmount()
    })
  })

  it('export CSV mengunduh matriks yang sedang tampil', () => {
    const w = mountView()
    const btn = w.findAll('button').find((b) => b.text().includes('Ekspor CSV'))
    expect(btn).toBeTruthy()
    btn.trigger('click')
    expect(downloadCsvMock).toHaveBeenCalledTimes(1)
    const [filename, lines] = downloadCsvMock.mock.calls[0]
    expect(filename).toMatch(/^matriks_akses_\d{8}_\d{4}\.csv$/)
    expect(lines.join('\n')).toContain('Matriks Akses')
    expect(lines.join('\n')).toContain('Audit Log')
    expect(useRealtimeStore().toasts.some((t) => t.text.includes('CSV'))).toBe(true)
    w.unmount()
  })

  it('setiap filter punya label terlihat yang terhubung', () => {
    const w = mountView()
    const labels = w.findAll('.filter-field')
    expect(labels.length).toBe(3)
    for (const label of labels) {
      const control = label.find('input, select')
      const id = control.attributes('id')
      expect(id, label.html()).toBeTruthy()
      expect(label.find(`label[for="${id}"]`).exists()).toBe(true)
    }
    w.unmount()
  })

  it('template tidak lagi memakai emoji sebagai ikon', () => {
    const w = mountView()
    expect(w.html()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u)
    w.unmount()
  })
})
