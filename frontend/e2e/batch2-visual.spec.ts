import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { installBatch2Stubs } from './fixtures/batch2'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../../docs/internal/ui/batch2')
const PREFIX = process.env.BATCH2_SHOT_PREFIX || 'after'

// Input tanggal mengikuti locale browser; pakai Indonesia agar artefak sama
// dengan yang dilihat pengguna.
test.use({ locale: 'id-ID' })

const WIDTHS = [
  [1440, 1000],
  [768, 1000],
  [390, 844],
] as const

/**
 * Tangkapan layar Batch 2 (aset, penugasan, perjalanan, peta, air minum,
 * ACC atasan, Cash) dengan API di-stub: tanpa backend, tanpa login produksi,
 * tanpa data asli. Jalankan vite dev di 127.0.0.1:5173 lalu:
 *   BATCH2_SHOT_PREFIX=after npx playwright test e2e/batch2-visual.spec.ts
 *
 * `before-*` diambil dari worktree basis `96c79a1` (dev server 5174) memakai
 * spec + fixture yang sama; hanya base URL yang berbeda.
 */
type PageSpec = {
  name: string
  path: string
  role: 'ga' | 'finance'
  heading: string
}

const PAGES: PageSpec[] = [
  { name: 'aset', path: '/workhub/app/assets', role: 'ga', heading: 'Aset & Pemeliharaan' },
  { name: 'penugasan', path: '/workhub/app/assignments', role: 'ga', heading: 'Penugasan Driver' },
  { name: 'perjalanan', path: '/workhub/app/trips', role: 'ga', heading: 'Log Perjalanan' },
  { name: 'peta', path: '/workhub/app/ops-map', role: 'ga', heading: 'Peta Rute' },
  { name: 'air-minum', path: '/workhub/app/water', role: 'finance', heading: 'Tanda Terima Air Minum' },
  { name: 'acc', path: '/workhub/app/approvals', role: 'ga', heading: 'Approval Berjenjang' },
  { name: 'cash', path: '/workhub/app/cash', role: 'finance', heading: 'BBM, Kasbon & SPBU' },
]

async function setup(page, opts: { dark?: boolean; role: 'ga' | 'finance' }) {
  await page.addInitScript((dark) => {
    localStorage.setItem('bpf_onboarded:ga_sby', '1')
    localStorage.setItem('bpf_onboarded:finance_sby', '1')
    localStorage.setItem('bpf_dark', dark ? '1' : '0')
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, !!opts.dark)
  await installBatch2Stubs(page, { role: opts.role })
  // Peta memakai tile OpenStreetMap; jangan bergantung pada jaringan.
  await page.route('https://tile.openstreetmap.org/**', (route) => route.abort())
}

async function shot(page, name: string, width: number, dark: boolean, fullPage = true) {
  // Mulai dari atas dan lepas fokus agar topbar sticky dan ring fokus tidak
  // tertangkap di posisi acak.
  await page.evaluate(() => {
    window.scrollTo(0, 0)
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
  })
  await page.waitForTimeout(250)
  mkdirSync(OUT, { recursive: true })
  const suffix = dark ? `-dark-${width}` : `-${width}`
  return page.screenshot({ path: resolve(OUT, `${PREFIX}-${name}${suffix}.png`), fullPage })
}

async function expectNoOverflow(page) {
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(overflow).toBeLessThanOrEqual(1)
}

for (const spec of PAGES) {
  for (const dark of [false, true]) {
    test(`${spec.name}${dark ? ' gelap' : ''}`, async ({ page }) => {
      await setup(page, { dark, role: spec.role })

      for (const [width, height] of WIDTHS) {
        await page.setViewportSize({ width, height })
        await page.goto(spec.path)
        await expect(page.locator('.page-header .ph-title')).toHaveText(spec.heading)
        await page.waitForTimeout(900)

        // Tema gelap benar-benar diterapkan lewat kelas root, bukan hanya
        // tersimpan di localStorage.
        expect(await page.evaluate(() => document.documentElement.classList.contains('dark')))
          .toBe(dark)

        await expectNoOverflow(page)
        await shot(page, spec.name, width, dark)
      }
    })
  }
}
