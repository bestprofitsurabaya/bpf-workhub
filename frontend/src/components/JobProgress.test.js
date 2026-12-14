import { expect, test } from 'vitest'
import { mount } from '@vue/test-utils'
import JobProgress, { etaSeconds, stageLabel } from './JobProgress.vue'

test('label tahap berbahasa Indonesia', () => {
  expect(stageLabel('unduh')).toBe('Mengunduh rekaman')
  expect(stageLabel('susun')).toBe('Menyusun MP4')
  expect(stageLabel('analisis')).toBe('Menganalisis objek')
})

test('ETA null saat progress belum cukup', () => {
  expect(
    etaSeconds(
      { status: 'jalan', progress: 2, created_at: '2026-12-11T13:00:00+07:00' },
      0,
    ),
  ).toBe(null)
})

test('ETA dihitung dari laju progress', () => {
  const job = { status: 'jalan', progress: 50, created_at: '2026-12-11T13:00:00+07:00' }
  const now = Date.parse('2026-12-11T13:02:00+07:00')
  expect(etaSeconds(job, now)).toBe(120)
})

test('job selesai tidak menampilkan tombol batal', () => {
  const w = mount(JobProgress, { props: { job: { status: 'selesai', progress: 100 } } })
  expect(w.find('[data-testid=job-cancel]').exists()).toBe(false)
})

test('job berjalan menampilkan tahap, progres, dan ETA', () => {
  const w = mount(JobProgress, {
    props: {
      job: {
        id: '20261211-140500-ab12cd',
        status: 'jalan',
        stage: 'unduh',
        progress: 46,
        created_at: new Date(Date.now() - 120_000).toISOString(),
        message: 'Mengunduh file 1/1...',
      },
    },
  })
  expect(w.text()).toContain('Mengunduh rekaman')
  expect(w.text()).toContain('46%')
  expect(w.text()).toMatch(/ETA \d{2}:\d{2}/)
  expect(w.find('[data-testid=job-cancel]').exists()).toBe(true)
})

test('progressbar punya atribut aksesibilitas', () => {
  const w = mount(JobProgress, {
    props: { job: { status: 'jalan', stage: 'susun', progress: 46 } },
  })
  const bar = w.get('[role=progressbar]')
  expect(bar.attributes('aria-valuenow')).toBe('46')
  expect(bar.attributes('aria-valuemin')).toBe('0')
  expect(bar.attributes('aria-valuemax')).toBe('100')
})
