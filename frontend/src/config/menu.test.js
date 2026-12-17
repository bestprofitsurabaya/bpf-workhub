import { describe, it, expect } from 'vitest'
import { MENU_GROUPS } from './menu'
import { ICON_PATHS } from './icons'
import { AGENDA_ROLES, IT_ROLES_WITH_ADMIN } from './roles'

const EMOJI = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u
const items = MENU_GROUPS.flatMap((g) => g.items.map((i) => ({ ...i, group: g.label })))

describe('menu sidebar', () => {
  it('setiap item memakai ikon dari registri', () => {
    for (const item of items) {
      expect(item.icon, item.label).toBeTruthy()
      expect(ICON_PATHS[item.icon], `${item.label} → ${item.icon}`).toBeTruthy()
    }
  })

  it('tidak ada emoji pada label, ikon, atau grup', () => {
    for (const g of MENU_GROUPS) {
      expect(g.label).not.toMatch(EMOJI)
      for (const item of g.items) {
        expect(item.label, item.path).not.toMatch(EMOJI)
        expect(item.icon, item.path).not.toMatch(EMOJI)
      }
    }
  })

  it('mempertahankan jumlah item per grup', () => {
    const counts = Object.fromEntries(MENU_GROUPS.map((g) => [g.label, g.items.length]))
    expect(counts).toEqual({
      Ringkasan: 5,
      'SDM & Armada': 4,
      Operasional: 8,
      Persetujuan: 1,
      'Rekrutmen & Trainee': 1,
      Administrasi: 5,
      'Perkakas IT': 6,
    })
    expect(items).toHaveLength(30)
  })

  it('menu MFA terlihat untuk Admin Pusat & Admin Cabang', () => {
    const mfa = items.find((i) => i.path === '/security/mfa')
    expect(mfa).toBeTruthy()
    expect(mfa.label).toBe('MFA')
    expect(mfa.icon).toBe('shield')
    expect(mfa.roles).toEqual(['admin'])
    expect(mfa.hoAdminOnly).toBeUndefined()
    expect(mfa.group).toBe('Administrasi')
  })

  it('setiap path unik dan setiap item punya roles', () => {
    const paths = items.map((i) => i.path)
    expect(new Set(paths).size).toBe(paths.length)
    for (const item of items) {
      expect(Array.isArray(item.roles), item.path).toBe(true)
      expect(item.roles.length, item.path).toBeGreaterThan(0)
    }
  })

  it('memakai konstanta peran bersama, bukan salinan baru', () => {
    const agenda = items.find((i) => i.path === '/agenda')
    expect(agenda.roles).toBe(AGENDA_ROLES)
    const inventory = items.find((i) => i.path === '/it/inventory')
    expect(inventory.roles).toBe(IT_ROLES_WITH_ADMIN)
    const system = items.find((i) => i.path === '/system')
    expect(system.roles).toBe(IT_ROLES_WITH_ADMIN)
  })
})
