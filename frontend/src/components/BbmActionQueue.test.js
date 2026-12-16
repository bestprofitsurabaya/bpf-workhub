import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import BbmActionQueue from './BbmActionQueue.vue'
import { useAuthStore } from '../stores/auth'

const { apiMock } = vi.hoisted(() => ({ apiMock: vi.fn() }))
vi.mock('../api', () => ({ api: apiMock }))

const ACTIONS = {
  thresholds: { claim_days: 2, driver_days: 14, lpj_days: 7 },
  items: [
    {
      key: 'claim_pending',
      label: 'Klaim menunggu verifikasi',
      count: 2,
      amount: 400000,
      oldest_days: 5,
      target: { tab: 'bbm', filters: { bbmTab: 'verify' }, label: 'Klaim menunggu verifikasi' },
      rows: [
        { id: 11, ref: 'BBM-011', driver_name: 'BUDI', nopol: 'L 1', amount: 200000, age_days: 5 },
        { id: 12, ref: 'BBM-012', driver_name: 'SARI', nopol: 'L 2', amount: 200000, age_days: 3 },
      ],
    },
    {
      key: 'lpj_pending',
      label: 'LPJ menunggu verifikasi',
      count: 1,
      amount: 150000,
      oldest_days: 9,
      target: { tab: 'kasbon', filters: { kasbon: 'lpj' }, label: 'LPJ menunggu verifikasi' },
      rows: [
        { id: 21, ref: 'KSB-021', driver_name: 'ANDI', nopol: 'L 3', amount: 150000, age_days: 9 },
      ],
    },
  ],
}

describe('BbmActionQueue — antrean yang bisa langsung ditindak', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    setActivePinia(createPinia())
    useAuthStore().user = { role: 'ga', user_name: 'ga_sby' }
    apiMock.mockResolvedValue(ACTIONS)
  })

  const mountView = () => mount(BbmActionQueue)

  it('merender antrean di dalam SectionCard dengan testid action-*', async () => {
    const w = mountView()
    await flushPromises()

    expect(w.find('[data-testid="action-queue"]').exists()).toBe(true)
    expect(w.find('.section-card').exists()).toBe(true)
    expect(w.find('[data-testid="action-claim_pending"]').text()).toContain('Klaim menunggu verifikasi')
    expect(w.find('[data-testid="action-lpj_pending"]').text()).toContain('LPJ menunggu verifikasi')
  })

  it('tombol buka antrean memancarkan target yang sama', async () => {
    const w = mountView()
    await flushPromises()

    await w.find('[data-testid="action-open-claim_pending"]').trigger('click')
    expect(w.emitted('open')).toHaveLength(1)
    expect(w.emitted('open')[0][0]).toMatchObject({
      tab: 'bbm',
      filters: { bbmTab: 'verify' },
    })
  })

  it('aksi baris berlabel teks tanpa emoji dan memancarkan act yang sama', async () => {
    const w = mountView()
    await flushPromises()
    await w.find('[data-testid="action-rows-claim_pending"]').trigger('click')

    const row = w.find('[data-testid="action-row-claim_pending-11"]')
    expect(row.exists()).toBe(true)
    const verify = row.findAll('button').find((b) => b.text() === 'Verifikasi GA')
    expect(verify).toBeTruthy()
    await verify.trigger('click')
    expect(w.emitted('act')[0][0]).toMatchObject({ kind: 'verify_claim', item: { id: 11 } })
  })

  it('menampilkan antrean kosong tanpa emoji', async () => {
    apiMock.mockResolvedValue({ thresholds: ACTIONS.thresholds, items: [] })
    const w = mountView()
    await flushPromises()

    const clear = w.find('[data-testid="action-clear"]')
    expect(clear.text()).toBe('Tidak ada antrean menua')
    expect(w.text()).not.toMatch(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u)
  })
})
