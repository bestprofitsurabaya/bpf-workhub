import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import SectionCard from './SectionCard.vue'

describe('SectionCard', () => {
  it('menampilkan judul dan deskripsi', () => {
    const w = mount(SectionCard, {
      props: { title: 'Data Master', description: 'Kendaraan dan tarif' },
    })
    expect(w.text()).toContain('Data Master')
    expect(w.text()).toContain('Kendaraan dan tarif')
    expect(w.find('.section-card-title').exists()).toBe(true)
  })

  it('merender slot aksi, isi, dan footer', () => {
    const w = mount(SectionCard, {
      props: { title: 'Judul' },
      slots: {
        actions: '<button>Ubah</button>',
        default: '<p>Isi panel</p>',
        footer: '<span>Catatan</span>',
      },
    })
    expect(w.find('.section-card-actions button').text()).toBe('Ubah')
    expect(w.text()).toContain('Isi panel')
    expect(w.find('.section-card-foot').text()).toBe('Catatan')
  })
})
