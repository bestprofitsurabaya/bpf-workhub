import { expect, test } from 'vitest'
import { mount } from '@vue/test-utils'
import ArchiveTimeline, { segmentsInWindow, windowLabel } from './ArchiveTimeline.vue'

const W = { start: '2026-12-11 13:20:00', end: '2026-12-11 13:27:00' }

test('segmen dipetakan proporsional dan celah dihitung', () => {
  const out = segmentsInWindow([
    { begin: '2026-12-11 13:20:00', end: '2026-12-11 13:21:00' },
    { begin: '2026-12-11 13:26:00', end: '2026-12-11 13:27:00' },
  ], W.start, W.end)
  expect(out.map((s) => [Math.round(s.left), Math.round(s.width), s.gapAfter]))
    .toEqual([[0, 14, 300], [86, 14, 0]])
})

test('segmen di luar jendela dipotong ke batas', () => {
  const out = segmentsInWindow([
    { begin: '2026-12-11 13:00:00', end: '2026-12-11 13:22:00' },
  ], W.start, W.end)
  expect(Math.round(out[0].left)).toBe(0)
  expect(Math.round(out[0].width)).toBe(29)
})

test('klik segmen mengisi rentang tepat segmen itu', async () => {
  const w = mount(ArchiveTimeline, {
    props: {
      windowStart: W.start,
      windowEnd: W.end,
      segments: [{ begin: '2026-12-11 13:20:00', end: '2026-12-11 13:21:00' }],
      modelValue: { start: '13:20', end: '13:27' },
      gaps: [],
      now: W.end,
    },
  })
  await w.find('[data-seg="0"]').trigger('click')
  expect(w.emitted('update:modelValue')[0][0]).toEqual({ start: '13:20', end: '13:21' })
})

test('render menyebut jumlah segmen dan celah untuk pembaca layar', () => {
  const w = mount(ArchiveTimeline, {
    props: {
      windowStart: W.start,
      windowEnd: W.end,
      segments: [],
      modelValue: { start: '13:20', end: '13:27' },
      gaps: [],
      now: W.end,
    },
  })
  expect(w.get('[role="img"]').attributes('aria-label')).toContain('Tidak ada rekaman')
})

test('label jendela memakai jam lokal', () => {
  expect(windowLabel(W.start, W.end)).toBe('13:20–13:27')
})

test('sumbu waktu menampilkan batas jendela', () => {
  const w = mount(ArchiveTimeline, {
    props: {
      windowStart: W.start,
      windowEnd: W.end,
      segments: [],
      modelValue: { start: '13:20', end: '13:27' },
      gaps: [],
      now: W.end,
    },
  })
  expect(w.get('.tl-axis').text()).toContain('13:20')
  expect(w.get('.tl-axis').text()).toContain('13:23')
  expect(w.get('.tl-axis').text()).toContain('13:27')
})
