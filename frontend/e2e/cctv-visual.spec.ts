import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { CCTV_STUB_OPTIONS, installCctvStubs } from './fixtures/cctv'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../../docs/internal/ui')
const PREFIX = process.env.CCTV_SHOT_PREFIX || 'after'

// Input tanggal/jam asli mengikuti locale browser; pakai locale Indonesia agar
// artefak menampilkan format yang sama dengan pengguna (24 jam).
test.use({ locale: 'id-ID' })

/**
 * Screenshot CCTV dengan API di-stub: tidak perlu backend, tidak perlu login,
 * tidak menyentuh data produksi. Jalankan vite dev di 127.0.0.1:5173 lalu:
 *   E2E_BASE_URL=http://127.0.0.1:5173 npx playwright test e2e/cctv-visual.spec.ts
 */
test.beforeEach(async ({ page }) => {
  CCTV_STUB_OPTIONS.jobs = undefined
  CCTV_STUB_OPTIONS.search = undefined
  await page.addInitScript(() => {
    localStorage.setItem('bpf_onboarded:it_sby', '1')
  })
  await installCctvStubs(page)
})

async function shot(page, name) {
  // Tangkapan penuh halaman: mulai dari atas dan lepas fokus agar topbar sticky
  // dan ring fokus tidak tertangkap di posisi acak.
  await page.evaluate(() => {
    window.scrollTo(0, 0)
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
  })
  await page.waitForTimeout(250)
  mkdirSync(OUT, { recursive: true })
  return page.screenshot({ path: resolve(OUT, `${PREFIX}-${name}.png`), fullPage: true })
}

async function openCctv(page) {
  await page.goto('/workhub/app/cctv')
  await expect(page.getByText('CCTV Surabaya').first()).toBeVisible()
  await expect(page.locator('#cctv-dvr')).toBeVisible()
  // Jendela fixture sama dengan brief desain: 11 Des 2026, 13:20–13:27.
  await page.fill('#cctv-date', '2026-12-11')
  await page.fill('#cctv-start', '13:20')
  await page.fill('#cctv-end', '13:27')
  // Biarkan snapshot + daftar job selesai dimuat.
  await page.waitForTimeout(900)
}

/** Jalankan Cek arsip dan tunggu timeline menggambar segmen. */
async function cekArsip(page) {
  await page.getByRole('button', { name: 'Cek arsip' }).click()
  await expect(page.locator('[data-testid=cctv-timeline] [data-seg="0"]')).toBeVisible()
}

test('tangkapan layar CCTV terang', async ({ page }) => {
  for (const [width, height] of [[1440, 1000], [768, 1100], [390, 900]]) {
    await page.setViewportSize({ width, height })
    await openCctv(page)
    await shot(page, `cctv-${width}`)
  }
})

test('tangkapan layar CCTV gelap', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  await page.evaluate(() => document.documentElement.classList.add('dark'))
  await page.waitForTimeout(300)
  await shot(page, 'cctv-dark-1440')
})

test('timeline jendela dengan segmen dan celah', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  await cekArsip(page)
  await expect(page.locator('[data-testid=cctv-timeline] [data-seg]')).toHaveCount(2)
  await expect(page.locator('.tl-gap')).toHaveCount(1)
  await expect(page.locator('[data-testid=cctv-summary]')).toContainText('2 segmen · 120 dtk · 1 celah 5 mnt')
  await shot(page, 'cctv-search-1440')

  await page.setViewportSize({ width: 390, height: 900 })
  await page.waitForTimeout(300)
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
  await shot(page, 'cctv-search-390')

  // Klik segmen mengisi rentang tepat segmen itu tanpa galat.
  await page.locator('[data-testid=cctv-timeline] [data-seg="0"]').click()
  await expect(page.locator('#cctv-start')).toHaveValue('13:20')
  await expect(page.locator('#cctv-end')).toHaveValue('13:21')
  await expect(page.locator('.alert-error')).toHaveCount(0)
})

test('mode cari objek menampilkan zona dan filter', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  await page.getByRole('button', { name: 'Cari objek' }).click()
  await expect(page.getByText('Zona tersimpan (1/3)')).toBeVisible()
  await expect(page.locator('.snap-wrap .zone')).toHaveCount(1)
  await shot(page, 'cctv-analyze-1440')
})

test('job selesai menampilkan momen', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  const row = page.locator('tr', { hasText: 'fd08d8' })
  await row.getByRole('button', { name: 'Lihat' }).click()
  await expect(page.getByText('Momen ditemukan (2)')).toBeVisible()
  // Kembali ke atas agar topbar sticky tidak tertangkap di tengah halaman.
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.waitForTimeout(400)
  await shot(page, 'cctv-finished-1440')
})

test('fokus keyboard terlihat pada tombol preset', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await openCctv(page)
  let onPreset = false
  for (let i = 0; i < 40 && !onPreset; i += 1) {
    await page.keyboard.press('Tab')
    onPreset = await page.evaluate(() =>
      (document.activeElement?.className || '').includes('preset'))
  }
  expect(onPreset).toBe(true)
  const shadow = await page.evaluate(() => getComputedStyle(document.activeElement).boxShadow)
  expect(shadow).not.toBe('none')
})

test('riwayat kosong di layar sempit', async ({ page }) => {
  CCTV_STUB_OPTIONS.jobs = []
  await page.setViewportSize({ width: 390, height: 900 })
  await openCctv(page)
  await expect(page.getByText('Belum ada job. Pilih rentang lalu unduh atau analisis.')).toBeVisible()
  await shot(page, 'cctv-empty-390')
})
