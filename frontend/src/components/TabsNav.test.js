import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import TabsNav from './TabsNav.vue'

const ITEMS = [
  { key: 'ac', label: 'AC', icon: 'wrench', count: 3, testid: 'workspace-tab-ac' },
  { key: 'veh', label: 'Kendaraan', icon: 'car', count: 0, testid: 'workspace-tab-veh' },
  { key: 'rec', label: 'Rekomendasi', icon: 'chart', badge: 2 },
]

function mountNav(props = {}) {
  return mount(TabsNav, {
    props: { items: ITEMS, modelValue: 'ac', ariaLabel: 'Modul aset', ...props },
  })
}

describe('TabsNav', () => {
  it('merender tablist dengan aria-selected dan aria-controls', () => {
    const w = mountNav()
    expect(w.find('[role="tablist"]').attributes('aria-label')).toBe('Modul aset')
    const tabs = w.findAll('[role="tab"]')
    expect(tabs).toHaveLength(3)
    expect(tabs[0].attributes('aria-selected')).toBe('true')
    expect(tabs[1].attributes('aria-selected')).toBe('false')
    expect(tabs[0].attributes('aria-controls')).toBe('panel-ac')
    expect(tabs[2].attributes('data-testid')).toBeUndefined()
    expect(tabs[0].attributes('data-testid')).toBe('workspace-tab-ac')
    expect(tabs[0].find('svg').exists()).toBe(true)
  })

  it('menampilkan badge hanya bila nilainya lebih dari nol', () => {
    const w = mountNav()
    const tabs = w.findAll('[role="tab"]')
    expect(tabs[0].find('.tab-count').text()).toBe('3')
    expect(tabs[1].find('.tab-count').exists()).toBe(false)
    expect(tabs[2].find('.tab-count').text()).toBe('2')
  })

  it('memindahkan seleksi dengan panah, Home, dan End', async () => {
    const w = mountNav()
    let tabs = w.findAll('[role="tab"]')
    await tabs[0].trigger('keydown', { key: 'ArrowRight' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['veh'])
    await w.setProps({ modelValue: 'veh' })
    tabs = w.findAll('[role="tab"]')
    await tabs[1].trigger('keydown', { key: 'ArrowRight' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['rec'])
    await tabs[1].trigger('keydown', { key: 'ArrowLeft' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['ac'])
    await tabs[1].trigger('keydown', { key: 'Home' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['ac'])
    await tabs[1].trigger('keydown', { key: 'End' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['rec'])
  })

  it('membungkus panah dari ujung ke ujung', async () => {
    const w = mountNav()
    const tabs = w.findAll('[role="tab"]')
    await tabs[0].trigger('keydown', { key: 'ArrowLeft' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['rec'])
    await tabs[2].trigger('keydown', { key: 'ArrowRight' })
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['ac'])
  })

  it('hanya tab aktif yang masuk urutan tab (roving tabindex)', async () => {
    const w = mountNav()
    let tabs = w.findAll('[role="tab"]')
    expect(tabs.map((t) => t.attributes('tabindex'))).toEqual(['0', '-1', '-1'])
    await w.setProps({ modelValue: 'rec' })
    tabs = w.findAll('[role="tab"]')
    expect(tabs.map((t) => t.attributes('tabindex'))).toEqual(['-1', '-1', '0'])
  })

  it('klik memancarkan update:modelValue', async () => {
    const w = mountNav()
    await w.findAll('[role="tab"]')[1].trigger('click')
    expect(w.emitted('update:modelValue').at(-1)).toEqual(['veh'])
  })
})
