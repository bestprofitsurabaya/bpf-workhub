import { describe, it, expect } from 'vitest'
import { homePath } from './auth'

describe('homePath', () => {
  it('mengembalikan beranda sesuai peran', () => {
    expect(homePath('admin')).toBe('/dashboard')
    expect(homePath('finance')).toBe('/finance')
    expect(homePath('ob')).toBe('/water')
    expect(homePath('it_sby')).toBe('/it/inventory')
  })

  it('peran tak dikenal jatuh ke login, bukan kerangka kosong', () => {
    expect(homePath('tidak-ada')).toBe('/login')
    expect(homePath(null)).toBe('/login')
  })
})
