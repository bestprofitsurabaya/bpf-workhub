import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import FormField from './FormField.vue'

describe('FormField', () => {
  it('menghubungkan label ke input lewat slot id', () => {
    const w = mount(FormField, {
      props: { label: 'Nama Lengkap', required: true, fieldId: 'nama' },
      slots: { default: '<input id="nama" />' },
    })
    expect(w.find('label').attributes('for')).toBe('nama')
    expect(w.text()).toContain('Nama Lengkap')
    expect(w.text()).toContain('wajib')
  })

  it('menampilkan hint dan error dengan role alert', () => {
    const w = mount(FormField, {
      props: { label: 'PIN', hint: '6 digit', error: 'PIN terlalu pendek', fieldId: 'pin' },
    })
    expect(w.text()).toContain('6 digit')
    const err = w.find('.form-field-error')
    expect(err.text()).toBe('PIN terlalu pendek')
    expect(err.attributes('role')).toBe('alert')
  })
})
