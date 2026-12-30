import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { installBatch3Stubs } from './fixtures/batch3'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../../docs/internal/ui/batch3')
const PREFIX = process.env.BATCH3_SHOT_PREFIX || 'after'

// Input tanggal mengikuti locale browser; artefak sama dengan pengguna.
test.use({ locale: 'id-ID' })

const WIDTHS = [
  [1440, 1000],
  [768, 1000],
  [390, 844],
] as const

/**
 * Tangkapan layar Batch 3 (News Scraper, Inventaris IT, Aset IT, Scan Aset,
 * Transcoder) dengan API di-stub: tanpa backend, tanpa login produksi, tanpa
 * data asli. Jalankan vite dev di 127.0.0.1:5173 lalu:
 *   BATCH3_SHOT_PREFIX=after npx playwright test e2e/batch3-visual.spec.ts
 *
 * `before-*` diambil dari worktree basis `c2c488e1` (dev server 5174) memakai
 * spec + fixture yang sama; hanya base URL yang berbeda.
 */
type PageSpec = {
  name: string
  path: string
  heading: string
  waitText?: string
}

const PAGES: PageSpec[] = [
  { name: 'news-scraper', path: '/workhub/app/it', heading: 'News Scraper' },
  { name: 'inventaris', path: '/workhub/app/it/inventory', heading: 'Inventaris IT', waitText: 'SBY-IT-PC-0001' },
  { name: 'inventaris-aset', path: '/workhub/app/it/inventory?tab=assets', heading: 'Inventaris IT', waitText: 'SBY-IT-PC-0001' },
  { name: 'aset-detail', path: '/workhub/app/it/assets/SBY-IT-PC-0001', heading: 'SBY-IT-PC-0001', waitText: 'Ubah Kondisi Cepat' },
  { name: 'scan', path: '/workhub/app/it/scan?tag=SBY-IT-PC-0001', heading: 'Scan Aset', waitText: 'Kondisi Sekarang' },
  { name: 'transcoder', path: '/workhub/app/transcoder', heading: 'Transcoder', waitText: 'tc-000001' },
]

async function setup(page, opts: { dark?: boolean }) {
  await page.addInitScript((dark) => {
    localStorage.setItem('bpf_onboarded:it_sby', '1')
    localStorage.setItem('bpf_dark', dark ? '1' : '0')
    localStorage.setItem('theme', dark ? 'dark' : 'light')
  }, !!opts.dark)
  await installBatch3Stubs(page)
}

async function shot(page, name: string, width: number, dark: boolean, fullPage = true) {
  // Mulai dari atas dan lepas fokus agar topbar sticky dan ring fokus tidak
  // tertangkap di posisi acak.
  await page.evaluate(() => {
    window.scrollTo(0, 0)
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
  })
  await page.waitForTimeout(300)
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
      await setup(page, { dark })
      for (const [width, height] of WIDTHS) {
        await page.setViewportSize({ width, height })
        await page.goto(spec.path)
        const main = page.locator('#konten')
        await expect(main.getByText(spec.heading, { exact: false }).first()).toBeVisible()
        if (spec.waitText) {
          await expect(main.getByText(spec.waitText, { exact: false }).first()).toBeVisible()
        }
        await expectNoOverflow(page)
        if (dark) {
          await expect(page.locator('html')).toHaveClass(/\bdark\b/)
        }
        await shot(page, spec.name, width, dark)
      }
    })
  }
}

test('aksi ikon punya nama aksesibel dan tanpa emoji di konten', async ({ page }) => {
  await setup(page, {})
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.goto('/workhub/app/it')
  await expect(page.locator('#konten').getByText('News Scraper').first()).toBeVisible()

  const logBtn = page.getByRole('button', { name: 'Log aktivitas' })
  await expect(logBtn).toHaveAttribute('title', 'Log aktivitas')
  const helpBtn = page.getByRole('button', { name: 'Panduan memulai' })
  await expect(helpBtn).toHaveAttribute('title', 'Panduan memulai')

  // Ikon kategori dari /api/it/meta berisi emoji; UI wajib memakai registri.
  await page.goto('/workhub/app/it/inventory?tab=assets')
  await expect(page.locator('#konten').getByText('Daftar aset IT')).toBeVisible()
  const content = await page.locator('#konten').innerText()
  expect(content).not.toMatch(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/u)
})
