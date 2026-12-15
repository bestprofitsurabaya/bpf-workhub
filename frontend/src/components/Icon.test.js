import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import Icon, { ICON_PATHS } from './Icon.vue'

describe('Icon', () => {
  it('merender svg garis dengan path untuk nama yang dikenal', () => {
    const w = mount(Icon, { props: { name: 'users' } })
    const svg = w.find('svg')
    expect(svg.exists()).toBe(true)
    expect(svg.attributes('viewBox')).toBe('0 0 24 24')
    expect(svg.attributes('fill')).toBe('none')
    expect(svg.attributes('stroke')).toBe('currentColor')
    expect(svg.attributes('aria-hidden')).toBe('true')
    expect(w.findAll('path').length).toBeGreaterThan(0)
  })

  it('memakai ukuran 18 dan stroke 1,5 secara bawaan', () => {
    const w = mount(Icon, { props: { name: 'search' } })
    const svg = w.find('svg')
    expect(svg.attributes('width')).toBe('18')
    expect(svg.attributes('height')).toBe('18')
    expect(svg.attributes('stroke-width')).toBe('1.5')
  })

  it('menghormati size dan strokeWidth', () => {
    const w = mount(Icon, { props: { name: 'search', size: 24, strokeWidth: 2 } })
    expect(w.find('svg').attributes('width')).toBe('24')
    expect(w.find('svg').attributes('stroke-width')).toBe('2')
  })

  it('menandai nama tak dikenal tanpa merender path', () => {
    const w = mount(Icon, { props: { name: 'tidak-ada' } })
    expect(w.find('svg').attributes('data-icon-missing')).toBe('true')
    expect(w.findAll('path')).toHaveLength(0)
  })

  it('setiap entri registri berisi path yang valid', () => {
    for (const [name, paths] of Object.entries(ICON_PATHS)) {
      expect(Array.isArray(paths), name).toBe(true)
      expect(paths.length, name).toBeGreaterThan(0)
      for (const d of paths) expect(typeof d, name).toBe('string')
    }
  })
})
