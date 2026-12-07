import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import FilterBar from './FilterBar.vue'

describe('FilterBar', () => {
  it('menampilkan jumlah hasil secara live dan kontrol di slot', () => {
    const w = mount(FilterBar, {
      props: { resultCount: 3, unit: 'user' },
      slots: { default: '<input class="cari" />' },
    })
    const count = w.find('.filter-count')
    expect(count.text()).toBe('3 user')
    expect(count.attributes('aria-live')).toBe('polite')
    expect(w.find('input.cari').exists()).toBe(true)
  })

  it('tombol reset memancarkan event reset', async () => {
    const w = mount(FilterBar, {
      props: { resultCount: 0, unit: 'akun', showReset: true },
    })
    await w.find('button').trigger('click')
    expect(w.emitted('reset')).toHaveLength(1)
  })
})
