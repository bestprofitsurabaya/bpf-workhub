import { describe, it, expect, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import Modal from './Modal.vue'

describe('Modal', () => {
  afterEach(() => { document.body.innerHTML = '' })

  it('merender dialog berlabel dengan tombol tutup berikon', () => {
    const w = mount(Modal, { props: { title: 'Cari menu' }, slots: { default: '<p>Isi</p>' } })
    const dialog = w.find('[role="dialog"]')
    expect(dialog.attributes('aria-modal')).toBe('true')
    expect(dialog.attributes('aria-label')).toBe('Cari menu')
    const close = w.find('button[aria-label="Tutup"]')
    expect(close.exists()).toBe(true)
    expect(close.attributes('title')).toContain('Tutup')
    expect(close.find('svg').exists()).toBe(true)
    w.unmount()
  })

  it('memancarkan close saat Escape ditekan', async () => {
    const w = mount(Modal, { props: { title: 'Cari menu' } })
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await w.vm.$nextTick()
    expect(w.emitted('close')).toHaveLength(1)
    w.unmount()
  })

  it('memancarkan close saat tombol tutup diklik', async () => {
    const w = mount(Modal, { props: { title: 'Cari menu' } })
    await w.find('button[aria-label="Tutup"]').trigger('click')
    expect(w.emitted('close')).toHaveLength(1)
    w.unmount()
  })
})
