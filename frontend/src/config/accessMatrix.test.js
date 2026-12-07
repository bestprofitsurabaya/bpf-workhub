import { describe, it, expect } from 'vitest'
import router from '../router'
import { ROLE_META } from '../stores/auth'
import { ACCESS_MATRIX, MATRIX_ROLE_ORDER } from './accessMatrix'

const roleKeys = Object.keys(ROLE_META)

// Fase 4 — matriks akses adalah bukti/dokumentasi. Konfigurasi eksplisit ini
// harus tetap sama dengan meta rute frontend; backend tetap penentu izin.
describe('konfigurasi matriks akses', () => {
  it('setiap menu punya path unik', () => {
    const paths = ACCESS_MATRIX.map((r) => r.path)
    expect(new Set(paths).size).toBe(paths.length)
  })

  it('hanya memakai role yang dikenal', () => {
    for (const row of ACCESS_MATRIX) {
      expect(row.roles.length, row.path).toBeGreaterThan(0)
      for (const role of row.roles) {
        expect(roleKeys, `${row.path} memakai role ${role}`).toContain(role)
      }
    }
  })

  it('role dan lingkup cocok dengan meta rute frontend', () => {
    for (const row of ACCESS_MATRIX) {
      const route = router.resolve(row.path)
      expect(route.matched.length, `rute ${row.path} belum terdaftar`).toBeGreaterThan(0)
      expect([...route.meta.roles || []].sort(), `role ${row.path}`).toEqual([...row.roles].sort())
      if (row.scope === 'HO') {
        expect(route.meta.hoAdminOnly, `HO-only ${row.path}`).toBe(true)
      } else {
        expect(route.meta.hoAdminOnly, `bukan HO ${row.path}`).toBeFalsy()
      }
    }
  })

  it('memuat seluruh role dan menu inti', () => {
    expect([...MATRIX_ROLE_ORDER].sort()).toEqual([...roleKeys].sort())
    expect(ACCESS_MATRIX.length).toBeGreaterThanOrEqual(25)
    const paths = ACCESS_MATRIX.map((r) => r.path)
    for (const path of ['/access-matrix', '/logs', '/system', '/users', '/settings']) {
      expect(paths).toContain(path)
    }
  })
})
