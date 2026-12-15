import { describe, it, expect, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'
import RowMenu from './RowMenu.vue'

function mountMenu() {
  return mount(RowMenu, {
    attachTo: document.body,
    props: { label: 'Aksi lain' },
    slots: {
      default: '<button class="row-menu-item">Reset PIN</button><button class="row-menu-item danger">Hapus</button>',
    },
  })
}

describe('RowMenu', () => {
  afterEach(() => { document.body.innerHTML = '' })

  it('tertutup pada awalnya dan punya label aksesibel', () => {
    const w = mountMenu()
    expect(w.find('details').element.open).toBe(false)
    expect(w.find('summary').attributes('aria-label')).toBe('Aksi lain')
    expect(w.find('summary').text()).toBe('Aksi lain')
    w.unmount()
  })

  it('menutup saat item dipilih', async () => {
    const w = mountMenu()
    w.find('details').element.open = true
    await w.find('.row-menu-item').trigger('click')
    expect(w.find('details').element.open).toBe(false)
    w.unmount()
  })

  it('menutup saat Escape ditekan dan mengembalikan fokus ke summary', async () => {
    const w = mountMenu()
    w.find('details').element.open = true
    w.find('summary').element.focus()
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await w.vm.$nextTick()
    expect(w.find('details').element.open).toBe(false)
    expect(document.activeElement).toBe(w.find('summary').element)
    w.unmount()
  })

  it('menutup saat klik di luar menu', async () => {
    const w = mountMenu()
    w.find('details').element.open = true
    document.body.click()
    await w.vm.$nextTick()
    expect(w.find('details').element.open).toBe(false)
    w.unmount()
  })
})
