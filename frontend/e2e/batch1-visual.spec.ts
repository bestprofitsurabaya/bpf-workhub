import { mkdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from '@playwright/test'
import { installAdminStubs } from './fixtures/admin'

const HERE = dirname(fileURLToPath(import.meta.url))
const OUT = resolve(HERE, '../../docs/internal/ui/batch1')
const PREFIX = process.env.BATCH1_SHOT_PREFIX || 'after'

// Input tanggal mengikuti locale browser; pakai Indonesia agar artefak sama
// dengan yang dilihat pengguna.
test.use({ locale: 'id-ID' })

/**
 * Tangkapan layar Batch 1 dengan API di-stub: tanpa backend, tanpa login
 * produksi, tanpa data asli. Jalankan vite dev di 127.0.0.1:5173 lalu:
 *   BATCH1_SHOT_PREFIX=after npx playwright test e2e/batch1-visual.spec.ts
 */
async function setup(page, opts: { dark?: boolean; authenticated?: boolean; empty?: boolean; fail?: 'users' | 'logs' | null } = {}) {
  await page.addInitScript((dark) => {
    localStorage.setItem('bpf_onboarded:admin_ho', '1')
    localStorage.setItem('bpf_onboarded:it_sby', '1')
    localStorage.setItem('bpf_dark', dark ? '1' : '0')
  }, !!opts.dark)
  await installAdminStubs(page, {
    authenticated: opts.authenticated,
    empty: opts.empty,
    fail: opts.fail,
  })
}

async function shot(page, name, fullPage = true) {
  // Mulai dari atas dan lepas fokus agar topbar sticky dan ring fokus tidak
  // tertangkap di posisi acak.
  await page.evaluate(() => {
    window.scrollTo(0, 0)
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
  })
  await page.waitForTimeout(250)
  mkdirSync(OUT, { recursive: true })
  return page.screenshot({ path: resolve(OUT, `${PREFIX}-batch1-${name}.png`), fullPage })
}

async function expectNoOverflow(page) {
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(1)
}

test('login', async ({ page }) => {
  await setup(page, { authenticated: false })
  for (const [width, height] of [[1440, 1000], [768, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/login')
    await expect(page.locator('input[placeholder="Masukkan username"]')).toBeVisible()
    await page.waitForTimeout(400)
    if (width === 390) await expectNoOverflow(page)
    await shot(page, `login-${width}`)
  }
})

test('shell dan manajemen user', async ({ page }) => {
  await setup(page)
  for (const [width, height] of [[1440, 1000], [768, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/users')
    await expect(page.getByText('Manajemen User').first()).toBeVisible()
    await page.waitForTimeout(800)
    if (width === 390) await expectNoOverflow(page)
    await shot(page, `shell-users-${width}`)
  }
})

test('shell gelap', async ({ page }) => {
  await setup(page, { dark: true })
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.goto('/workhub/app/users')
  await expect(page.getByText('Manajemen User').first()).toBeVisible()
  await page.waitForTimeout(800)
  await shot(page, 'shell-users-dark-1440')
})

test('pencarian menu', async ({ page }) => {
  await setup(page)
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.goto('/workhub/app/users')
  await expect(page.getByText('Manajemen User').first()).toBeVisible()
  await page.getByRole('button', { name: 'Cari menu' }).click()
  const dialog = page.getByRole('dialog', { name: 'Cari menu' })
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('combobox')).toBeFocused()
  await dialog.getByRole('combobox').fill('kasbon')
  await expect(dialog.getByRole('option')).toHaveCount(1)
  await shot(page, 'cari-menu-1440', false)
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
})

test('drawer ponsel', async ({ page }) => {
  await setup(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/workhub/app/users')
  await expect(page.getByText('Manajemen User').first()).toBeVisible()
  const burger = page.getByRole('button', { name: 'Buka menu' })
  await burger.click()
  await expect(page.locator('#app-sidebar')).toHaveClass(/open/)
  await shot(page, 'drawer-390', false)
  await page.keyboard.press('Escape')
  await expect(page.locator('#app-sidebar')).not.toHaveClass(/open/)
  await expect(burger).toBeFocused()
})

test('profil', async ({ page }) => {
  await setup(page)
  for (const [width, height] of [[1440, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/profile')
    await expect(page.getByText('Profil Saya').first()).toBeVisible()
    await page.waitForTimeout(700)
    if (width === 390) await expectNoOverflow(page)
    await shot(page, `profile-${width}`)
  }
})

test('pengaturan', async ({ page }) => {
  await setup(page)
  for (const [width, height] of [[1440, 1000], [768, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/settings')
    await expect(page.getByText('Pengaturan').first()).toBeVisible()
    await page.waitForTimeout(800)
    if (width !== 1440) await expectNoOverflow(page)
    // Navigasi tab tidak sticky: setelah menggulir, tab ikut hilang dan tidak
    // menutupi kartu di bawahnya.
    const position = await page.evaluate(() =>
      getComputedStyle(document.querySelector('.settings-nav')!).position)
    expect(position).not.toBe('sticky')
    await shot(page, `settings-${width}`)
    if (width === 1440) {
      // Viewport pendek agar gulir benar-benar menggeser tab keluar layar.
      await page.setViewportSize({ width: 1440, height: 640 })
      await page.evaluate(() => window.scrollTo(0, 420))
      await page.waitForTimeout(350)
      await page.screenshot({
        path: resolve(OUT, `${PREFIX}-batch1-settings-1440-scrolled.png`),
        fullPage: false,
      })
      await page.setViewportSize({ width, height })
    }
  }
})

test('matriks akses', async ({ page }) => {
  await setup(page)
  for (const [width, height] of [[1440, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/access-matrix')
    await expect(page.getByText('Matriks Akses').first()).toBeVisible()
    await page.waitForTimeout(500)
    if (width === 390) await expectNoOverflow(page)
    await shot(page, `access-matrix-${width}`)
  }
})

test('audit log', async ({ page }) => {
  await setup(page)
  for (const [width, height] of [[1440, 1000], [390, 844]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/workhub/app/logs')
    await expect(page.getByText('Audit Log').first()).toBeVisible()
    await page.waitForTimeout(800)
    if (width === 390) await expectNoOverflow(page)
    await shot(page, `logs-${width}`)
  }

  // Detail snapshot di dalam modal pada layar sempit.
  await page.locator('[aria-label^="Lihat detail log"]').first().click()
  await expect(page.getByText('Data lama').first()).toBeVisible()
  await page.waitForTimeout(400)
  await shot(page, 'logs-detail-390', false)
})

test('keadaan kosong dan gagal', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await setup(page, { empty: true })
  await page.goto('/workhub/app/logs')
  await expect(page.getByText('Tidak ada data dengan filter ini').first()).toBeVisible()
  await shot(page, 'logs-empty-1440')

  await page.unroute('**/api/**')
  await setup(page, { fail: 'users' })
  await page.goto('/workhub/app/users')
  await expect(page.getByRole('button', { name: /Coba lagi/ })).toBeVisible()
  await shot(page, 'users-error-1440')
})
