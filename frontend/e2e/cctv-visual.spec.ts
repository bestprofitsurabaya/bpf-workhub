import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { installCctvStubs } from './fixtures/cctv'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../../docs/internal/ui')
const PREFIX = process.env.CCTV_SHOT_PREFIX || 'after'

/**
 * Screenshot CCTV dengan API di-stub: tidak perlu backend, tidak perlu login,
 * tidak menyentuh data produksi. Jalankan vite dev di 127.0.0.1:5173 lalu:
 *   E2E_BASE_URL=http://127.0.0.1:5173 npx playwright test e2e/cctv-visual.spec.ts
 */
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem('bpf_onboarded:it_sby', '1')
  })
  await installCctvStubs(page)
})

async function openCctv(page) {
  await page.goto('/app/cctv')
  await expect(page.getByText('CCTV Surabaya').first()).toBeVisible()
  await expect(page.locator('select').first()).toContainText('DVR1')
  // Biarkan snapshot + daftar job selesai dimuat.
  await page.waitForTimeout(900)
}

test('tangkapan layar CCTV terang', async ({ page }) => {
  mkdirSync(OUT, { recursive: true })
  for (const [width, height] of [[1440, 1000], [768, 1100], [390, 900]]) {
    await page.setViewportSize({ width, height })
    await openCctv(page)
    await page.screenshot({
      path: resolve(OUT, `${PREFIX}-cctv-${width}.png`),
      fullPage: true,
    })
  }
})

test('tangkapan layar CCTV gelap', async ({ page }) => {
  mkdirSync(OUT, { recursive: true })
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await page.waitForTimeout(300)
  await page.screenshot({
    path: resolve(OUT, `${PREFIX}-cctv-dark-1440.png`),
    fullPage: true,
  })
})
