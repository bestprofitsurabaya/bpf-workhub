import { describe, it, expect } from 'vitest'
import { canAccessMeta } from './access'

const CCTV = { roles: ['it_sby', 'admin'], hoAdminOnly: true }

describe('akses CCTV (it_sby + admin HO)', () => {
  it('it_sby boleh membuka CCTV', () => {
    expect(canAccessMeta(CCTV, { role: 'it_sby', isHoAdmin: false })).toBe(true)
  })

  it('admin pusat boleh membuka CCTV', () => {
    expect(canAccessMeta(CCTV, { role: 'admin', isHoAdmin: true })).toBe(true)
  })

  it('admin cabang ditolak', () => {
    expect(canAccessMeta(CCTV, { role: 'admin', isHoAdmin: false })).toBe(false)
  })

  it('IT cabang lain ditolak', () => {
    for (const role of ['it_hu', 'it_bdg', 'it_jkt2', 'it_smg']) {
      expect(canAccessMeta(CCTV, { role, isHoAdmin: false })).toBe(false)
    }
  })

  it('hoAdminOnly tidak memblokir peran non-admin yang sudah diizinkan roles', () => {
    const meta = { roles: ['it_sby', 'admin'], hoAdminOnly: true }
    expect(canAccessMeta(meta, { role: 'it_sby', isHoAdmin: false })).toBe(true)
  })

  it('aturan peran biasa tetap berlaku', () => {
    expect(canAccessMeta({ roles: ['admin'] }, { role: 'marketing' })).toBe(false)
    expect(canAccessMeta({ roles: ['marketing'] }, { role: 'marketing' })).toBe(true)
    expect(canAccessMeta({ roles: undefined }, { role: 'driver' })).toBe(true)
  })
})
