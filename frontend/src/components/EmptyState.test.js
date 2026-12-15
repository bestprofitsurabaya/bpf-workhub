import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import EmptyState from './EmptyState.vue'

describe('EmptyState', () => {
  it('memakai ikon garis inbox secara bawaan', () => {
    const w = mount(EmptyState, { props: { message: 'Tidak ada data' } })
    expect(w.text()).toContain('Tidak ada data')
    expect(w.find('.icon').attributes('data-icon')).toBe('inbox')
    expect(w.find('.empty-icon').text()).toBe('')
  })

  it('menerima nama ikon dari registri lewat prop icon', () => {
    const w = mount(EmptyState, { props: { message: 'Kosong', icon: 'search' } })
    expect(w.find('.icon').attributes('data-icon')).toBe('search')
  })

  it('tetap merender emoji lama demi kompatibilitas', () => {
    const w = mount(EmptyState, { props: { message: 'Kosong', icon: '📭' } })
    expect(w.find('.icon').exists()).toBe(false)
    expect(w.find('.empty-icon').text()).toBe('📭')
  })

  it('menampilkan petunjuk tambahan', () => {
    const w = mount(EmptyState, { props: { message: 'Kosong', hint: 'Ubah filter.' } })
    expect(w.text()).toContain('Ubah filter.')
  })
})
