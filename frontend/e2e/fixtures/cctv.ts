import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'

const HERE = dirname(fileURLToPath(import.meta.url))
const SAMPLE_JPEG = readFileSync(resolve(HERE, '../../../docs/internal/ui/sample.jpg'))

const ok = (body: unknown) => ({
  status: 200,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

const SEGMENTS = [
  {
    begin: '2026-12-11 13:20:00',
    end: '2026-12-11 13:21:00',
    name: '13.20.00-13.21.00[R][@ca46a][0].h264',
    tag: 'R',
  },
  {
    begin: '2026-12-11 13:26:00',
    end: '2026-12-11 13:27:00',
    name: '13.26.00-13.27.00[R][@cac5b][0].h264',
    tag: 'R',
  },
]

const JOB_DONE = {
  id: '20261211-134003-fd08d8',
  user: 'it_sby',
  role: 'it_sby',
  created_at: '2026-12-11T13:40:03+07:00',
  updated_at: '2026-12-11T13:43:20+07:00',
  status: 'selesai',
  stage: 'selesai',
  progress: 100,
  message: 'MP4 siap.',
  recorder: 'dvr1',
  recorder_label: 'DVR1 — Surabaya',
  channel: 1,
  channel_title: 'SECRETARY',
  begin: '2026-12-11T13:20:00+07:00',
  end: '2026-12-11T13:27:00+07:00',
  mode: 'analyze',
  zones: [{ id: 'z1', name: 'Pintu masuk', box: [0.1, 0.2, 0.2, 0.3] }],
  filters: { person: true, vehicle: false, region_change: false },
  actual_start: '2026-12-11T13:20:00+07:00',
  coverage: 0.86,
  lead_seconds: 12,
  files: [],
  metrics: {},
  moments: [
    {
      start: 12, end: 20, label: 'Orang', score: 0.71,
      zone_name: 'Pintu masuk', thumb_before: 0, thumb_after: 1,
    },
    {
      start: 96, end: 104, label: 'Orang', score: 0.63,
      zone_name: '', thumb_before: 1, thumb_after: null,
    },
  ],
}

const JOB_RUNNING = {
  ...JOB_DONE,
  id: '20261211-140500-ab12cd',
  created_at: '2026-12-11T14:05:00+07:00',
  updated_at: '2026-12-11T14:06:10+07:00',
  status: 'jalan',
  stage: 'unduh',
  progress: 46,
  message: 'Mengunduh file 1/1...',
  mode: 'export',
  moments: [],
  coverage: null,
  lead_seconds: 0,
}

export const CCTV_FIXTURES = { SEGMENTS, JOB_DONE, JOB_RUNNING }

/**
 * Uji per-state boleh menimpa daftar job atau hasil pencarian tanpa memasang
 * rute kedua: stub membaca objek ini saat permintaan datang.
 */
export const CCTV_STUB_OPTIONS: {
  jobs?: unknown[]
  search?: unknown
} = {}

/** Job berjalan dengan waktu relatif terhadap sekarang agar ETA terhitung. */
function runningJob() {
  return {
    ...JOB_RUNNING,
    created_at: new Date(Date.now() - 120_000).toISOString(),
    updated_at: new Date(Date.now() - 5_000).toISOString(),
  }
}

const SEARCH_RESULT = {
  status: 'ok',
  segments: SEGMENTS,
  count: SEGMENTS.length,
  plan: { offset: 0, duration: 120, gaps: [300] },
}

/** Semua endpoint yang dipanggil SPA saat membuka /app/cctv. */
export async function installCctvStubs(page: Page): Promise<void> {
  await page.route('**/api/**', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname
    const method = route.request().method()

    if (path === '/api/auth/me') {
      return route.fulfill(ok({
        authenticated: true,
        csrf_token: 'fixture-csrf',
        user: { user_name: 'it_sby', full_name: 'IT Surabaya', role: 'it_sby', is_ho_admin: false },
      }))
    }
    if (path === '/api/branches/current') {
      return route.fulfill(ok({
        current: { code: 'SBY', name: 'Surabaya', db_name: 'bpf_sby', is_active: true },
        branches: [{ code: 'SBY', name: 'Surabaya', db_name: 'bpf_sby', is_active: true }],
        is_ho_admin: false,
      }))
    }
    if (path === '/api/nav/badges') return route.fulfill(ok({ badges: {} }))

    if (path === '/api/cctv/status') {
      return route.fulfill(ok({
        status: 'ok',
        enabled: true,
        recorders: [
          { key: 'dvr1', label: 'DVR1 — Surabaya' },
          { key: 'dvr2', label: 'DVR2 — Surabaya' },
        ],
        max_window_min: 60,
        max_zones: 3,
      }))
    }
    if (path === '/api/cctv/channels') {
      return route.fulfill(ok({
        channels: [
          { number: 1, title: 'SECRETARY' },
          { number: 2, title: 'LOBBY' },
          { number: 20, title: 'PARKIR' },
        ],
      }))
    }
    if (path === '/api/cctv/zones' && method === 'GET') {
      return route.fulfill(ok({
        zones: [{ id: 'z1', name: 'Pintu masuk', box: [0.1, 0.2, 0.2, 0.3] }],
      }))
    }
    if (path === '/api/cctv/zones' && method === 'POST') {
      return route.fulfill(ok({ status: 'ok', zone: { id: 'z2', name: 'Zona', box: [0.4, 0.4, 0.1, 0.1] } }))
    }
    if (path === '/api/cctv/search') {
      return route.fulfill(ok(CCTV_STUB_OPTIONS.search ?? SEARCH_RESULT))
    }
    if (path === '/api/cctv/jobs' && method === 'GET') {
      return route.fulfill(ok({ jobs: CCTV_STUB_OPTIONS.jobs ?? [runningJob(), JOB_DONE] }))
    }
    if (path === '/api/cctv/jobs' && method === 'POST') {
      return route.fulfill(ok({ status: 'ok', job: { ...JOB_RUNNING, status: 'antre', stage: 'antre', progress: 0 } }))
    }
    if (/\/api\/cctv\/jobs\/[^/]+\/thumb\/[^/]+\.jpg$/.test(path)) {
      return route.fulfill({ status: 200, contentType: 'image/jpeg', body: SAMPLE_JPEG })
    }
    if (path.startsWith('/api/cctv/jobs/')) {
      return route.fulfill(ok({ status: 'ok', removed: true }))
    }
    if (path === '/api/cctv/snapshot') {
      return route.fulfill({ status: 200, contentType: 'image/jpeg', body: SAMPLE_JPEG })
    }
    return route.fulfill(ok({ status: 'ok' }))
  })
}
