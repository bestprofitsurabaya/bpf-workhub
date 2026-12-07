import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import StatusBadge from './StatusBadge.vue'

describe('StatusBadge', () => {
  it.each([
    ['success', 'badge-green'],
    ['warning', 'badge-amber'],
    ['danger', 'badge-red'],
    ['info', 'badge-blue'],
    ['accent', 'badge-purple'],
    ['neutral', 'badge-gray'],
  ])('tone %s memakai %s', (tone, cls) => {
    const w = mount(StatusBadge, { props: { tone, label: 'Aktif' } })
    expect(w.classes()).toContain(cls)
    expect(w.text()).toContain('Aktif')
  })

  it('tone tak dikenal jatuh ke netral, bukan tanpa warna', () => {
    const w = mount(StatusBadge, { props: { tone: 'tidak-ada', label: 'X' } })
    expect(w.classes()).toContain('badge-gray')
  })

  it('menampilkan ikon dekoratif dan dot', () => {
    const w = mount(StatusBadge, { props: { tone: 'success', label: 'OK', icon: '🟢', dot: true } })
    expect(w.text()).toContain('🟢')
    expect(w.find('.status-dot').exists()).toBe(true)
  })
})
