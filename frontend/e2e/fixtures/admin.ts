import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'

/**
 * Stub API untuk tangkapan layar Batch 1 (shell, login, profil, pengaturan,
 * user, matriks akses, audit log). Bentuk respons mengikuti view nyata;
 * tidak ada backend, tidak ada data produksi.
 */

const HERE = dirname(fileURLToPath(import.meta.url))
const LOGO = readFileSync(resolve(HERE, '../../../static/icon-192.png'))

type StubOpts = {
  role?: 'admin' | 'it_sby'
  empty?: boolean
  fail?: 'users' | 'logs' | null
  /** Mulai dari sesi login atau tidak (untuk halaman /login). */
  authenticated?: boolean
}

export const ADMIN_USER = {
  id: 1,
  user_name: 'admin_ho',
  username: 'admin_ho',
  full_name: 'Admin Pusat',
  role: 'admin',
  is_ho_admin: true,
  branch_code: 'SBY',
  branch_name: 'Surabaya',
  team_name: 'HO',
  is_active: true,
  last_login: '2026-12-14 08:10:00',
  manager_username: '',
}

export const BRANCHES = [
  { code: 'SBY', name: 'Surabaya', is_active: true },
  { code: 'JKT', name: 'Jakarta', is_active: true },
  { code: 'SMG', name: 'Semarang', is_active: false },
]

export const USERS = [
  { ...ADMIN_USER },
  { id: 2, username: 'ga_sby', full_name: 'GA Surabaya', role: 'ga', branch_code: 'SBY', team_name: 'GA', is_active: true, last_login: '2026-12-14 07:55:00' },
  { id: 3, username: 'finance_sby', full_name: 'Finance Surabaya', role: 'finance', branch_code: 'SBY', team_name: 'Finance', is_active: true, last_login: '2026-12-13 16:20:00' },
  { id: 4, username: 'marketing_sby', full_name: 'Marketing Surabaya', role: 'marketing', branch_code: 'SBY', team_name: 'Marketing', is_active: true, last_login: '2026-12-12 11:02:00' },
  { id: 5, username: 'akhad', full_name: 'Akhad Driver', role: 'driver', branch_code: 'SBY', team_name: 'Driver', is_active: true, last_login: '2026-12-14 06:40:00', driver_profile: { nopol: 'L 1234 AB', vehicle_type: 'AVANZA' } },
  { id: 6, username: 'ob_faisol_sby', full_name: 'Faisol OB', role: 'ob', branch_code: 'SBY', team_name: 'Umum', is_active: true, last_login: '2026-12-11 09:15:00' },
  { id: 7, username: 'security_sby', full_name: 'Security Surabaya', role: 'security', branch_code: 'SBY', team_name: 'Security', is_active: false, last_login: '2026-11-30 20:10:00' },
  { id: 8, username: 'it_sby', full_name: 'IT Surabaya', role: 'it_sby', branch_code: 'SBY', team_name: 'IT', is_active: false, last_login: '2026-12-01 10:00:00' },
]

const LOG_ROWS = [
  { id: 101, created_at: '2026-12-14 08:12:00', user_name: 'admin_ho', user_type: 'admin', action: 'users_sync', transaction_id: 'USR-1', branch_code: 'SBY', ip_address: '10.0.0.5' },
  { id: 102, created_at: '2026-12-14 08:05:00', user_name: 'ga_sby', user_type: 'ga', action: 'claim_approve', transaction_id: 'BBM-8821', branch_code: 'SBY', ip_address: '10.0.0.21' },
  { id: 103, created_at: '2026-12-14 07:58:00', user_name: 'finance_sby', user_type: 'finance', action: 'claim_pay', transaction_id: 'BBM-8821', branch_code: 'SBY', ip_address: '10.0.0.31' },
  { id: 104, created_at: '2026-12-13 17:30:00', user_name: 'admin_ho', user_type: 'admin', action: 'branch_switch', transaction_id: '', branch_code: 'JKT', ip_address: '10.0.0.5' },
  { id: 105, created_at: '2026-12-13 16:22:00', user_name: 'marketing_sby', user_type: 'marketing', action: 'lead_create', transaction_id: 'LD-441', branch_code: 'SBY', ip_address: '10.0.0.44' },
  { id: 106, created_at: '2026-12-12 09:10:00', user_name: 'it_sby', user_type: 'it_sby', action: 'pdf_compress', transaction_id: '', branch_code: 'SBY', ip_address: '10.0.0.8' },
]

const ok = (body: unknown) => ({
  status: 200,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

const json = (body: unknown, status = 200) => ({
  status,
  contentType: 'application/json',
  body: JSON.stringify(body),
})

export async function installAdminStubs(page: Page, opts: StubOpts = {}) {
  const role = opts.role || 'admin'
  const authed = opts.authenticated !== false
  const user = role === 'admin' ? { ...ADMIN_USER } : { ...ADMIN_USER, role: 'it_sby', is_ho_admin: false }

  // Logo dilayani Flask di produksi; di vite dev tidak ada, jadi disuntik.
  await page.route('**/static/icon-192.png', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: LOGO }))

  await page.route('**/api/**', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname
    const method = route.request().method()

    if (path.endsWith('/api/auth/me')) {
      return route.fulfill(ok(authed
        ? { authenticated: true, user, csrf_token: 'e2e-csrf' }
        : { authenticated: false, user: null, csrf_token: 'e2e-csrf' }))
    }
    if (path.endsWith('/api/system-config/identity')) {
      return route.fulfill(ok({
        company_name: 'PT BESTPROFIT FUTURES',
        company_subtitle: 'Kantor Pusat | Jakarta',
        system_name: 'BPF WorkHub',
        system_version: 'v2.147.0',
        company_address: 'Equity Tower, SCBD Lot 9, Jakarta Selatan 12190',
        company_phone: '031-5349888',
        company_motto: 'Satu Platform, Semua Operasional',
      }))
    }
    if (path.endsWith('/api/nav/badges')) {
      return route.fulfill(ok({ badges: { ga_pending: 2, approvals_pending: 1, cash_pending: 3, water_pending: 1, assignments_pending: 2 } }))
    }
    if (path.endsWith('/api/branches/current')) {
      return route.fulfill(ok({ branches: BRANCHES, current: { code: 'SBY', name: 'Surabaya' } }))
    }
    if (path.endsWith('/api/branches')) {
      return route.fulfill(ok({ branches: BRANCHES }))
    }
    if (path.endsWith('/api/users/sync')) {
      return route.fulfill(ok({ msg: 'User berhasil disimpan' }))
    }
    if (path.endsWith('/api/users')) {
      if (opts.fail === 'users') return route.fulfill(json({ detail: 'Gagal memuat user.' }, 500))
      return route.fulfill(ok(opts.empty ? [] : USERS))
    }
    if (path.endsWith('/api/profile')) {
      return route.fulfill(ok({
        user: {
          ...user,
          mfa_enabled: false,
          recovery_codes_left: 8,
          last_login: '2026-12-14 08:10:00',
        },
      }))
    }
    if (path.endsWith('/api/auth/mfa/status')) {
      return route.fulfill(ok({
        enabled: false,
        policy_label: 'Opsional',
        recovery_left: 8,
        enrolled_at: '',
        required_for_me: false,
        can_disable: true,
        grace_days_left: 0,
      }))
    }
    if (path.endsWith('/api/admin/audit-logs/all')) {
      if (opts.fail === 'logs') return route.fulfill(json({ detail: 'Gagal memuat audit.' }, 500))
      return route.fulfill(ok({
        logs: opts.empty ? [] : LOG_ROWS.map((l) => ({ ...l, branch: l.branch_code })),
        summary: { branches: 3, returned: LOG_ROWS.length, days: 7, per_branch: 50, generated_at: '2026-12-14 08:15' },
        errors: [],
      }))
    }
    if (/\/api\/audit-logs\/\d+$/.test(path)) {
      return route.fulfill(ok({
        ...LOG_ROWS[0],
        user_agent: 'Mozilla/5.0 (X11; Linux x86_64) Chrome/131',
        old_data: { role: 'ga', is_active: true, team_name: 'GA' },
        new_data: { role: 'ga', is_active: false, team_name: 'GA' },
      }))
    }
    if (path.endsWith('/api/audit-logs')) {
      if (opts.fail === 'logs') return route.fulfill(json({ detail: 'Gagal memuat audit.' }, 500))
      return route.fulfill(ok(opts.empty ? [] : LOG_ROWS))
    }
    if (path.endsWith('/api/admin/deploy-status')) {
      return route.fulfill(ok({ running_version: 'v2.147.0', repo_version: 'v2.147.0', stale: false, state: 'ok' }))
    }
    if (path.endsWith('/api/admin/retention/overview')) {
      return route.fulfill(ok({ branches: [{ code: 'SBY', audit_rows: 12, oldest: '2026-08-01' }] }))
    }
    if (path.endsWith('/api/admin/doc-sequences')) {
      return route.fulfill(ok({ sequences: [
        { key: 'BBM', label: 'Klaim BBM', next: 8822, updated_at: '2026-12-14 08:00' },
        { key: 'KASBON', label: 'Kasbon', next: 441, updated_at: '2026-12-13 15:00' },
      ] }))
    }
    if (path.endsWith('/api/admin/documents')) {
      return route.fulfill(ok({ documents: [
        { id: 1, name: 'SOP BBM', uploaded_at: '2026-12-10 10:00', size: 204800 },
        { id: 2, name: 'SOP Kasbon', uploaded_at: '2026-12-09 09:00', size: 102400 },
      ] }))
    }
    if (path.endsWith('/api/security/mfa/settings')) {
      return route.fulfill(ok({
        policy: 'optional',
        users: [
          { user_name: 'admin_ho', full_name: 'Admin Pusat', enabled: false },
          { user_name: 'ga_sby', full_name: 'GA Surabaya', enabled: true },
        ],
      }))
    }
    if (path.endsWith('/api/security/mfa/users')) {
      return route.fulfill(ok({ users: [] }))
    }
    if (path.endsWith('/api/drivers')) {
      return route.fulfill(ok([
        { id: 1, name: 'Akhap', nopol: 'L 1234 AB', phone: '0812', is_active: true },
        { id: 2, name: 'Rivan', nopol: 'L 5678 CD', phone: '0813', is_active: true },
      ]))
    }
    if (path.endsWith('/api/vehicles')) {
      return route.fulfill(ok([
        { id: 1, nopol: 'L 1234 AB', brand: 'Toyota', vehicle_type: 'AVANZA', bbm_default: 'PERTALITE' },
        { id: 2, nopol: 'L 5678 CD', brand: 'Toyota', vehicle_type: 'CALYA', bbm_default: 'PERTALITE' },
      ]))
    }
    if (path.endsWith('/api/bbm_types')) {
      return route.fulfill(ok([{ id: 1, name: 'PERTALITE', price: 10000 }, { id: 2, name: 'PERTAMAX', price: 12500 }]))
    }
    if (path.endsWith('/api/demo/status')) {
      return route.fulfill(ok({ seeded: false }))
    }
    if (path.endsWith('/api/pdfkit/report')) {
      return route.fulfill(ok({ data: { per_user: [], totals: { jobs: 0, files: 0, bytes: 0 }, recent: [], meta: {} } }))
    }
    if (path.endsWith('/api/receptionist/webhook-config')) {
      return route.fulfill(ok({ url: '', secret_set: false, enabled: false }))
    }
    if (path.endsWith('/api/receptionist/sheet-urls')) {
      return route.fulfill(ok({ urls: [] }))
    }
    if (path.endsWith('/api/receptionist/inout-mode')) {
      return route.fulfill(ok({ mode: 'auto' }))
    }
    if (path.endsWith('/api/voucher/config')) {
      return route.fulfill(ok({ enabled: false, partners: [] }))
    }
    if (path.endsWith('/api/system-config/water_finance_name')) return route.fulfill(ok({ value: 'Finance' }))
    if (path.endsWith('/api/system-config/water_ga_name')) return route.fulfill(ok({ value: 'GA' }))
    if (path.endsWith('/api/system-config/water_head_name')) return route.fulfill(ok({ value: 'Head' }))
    if (path.endsWith('/api/water/edit-enabled')) return route.fulfill(ok({ enabled: true }))
    if (path.endsWith('/api/branches/save')) return route.fulfill(ok({ msg: 'Cabang disimpan' }))

    // Catch-all: daftar untuk path jamak, objek untuk sisanya.
    const looksLikeList = /\/(users|logs|drivers|vehicles|branches|documents|sequences)$/.test(path)
    return route.fulfill(ok(method === 'GET' && looksLikeList ? [] : {}))
  })
}
