import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

const css = readFileSync(resolve(process.cwd(), 'src/styles/main.css'), 'utf8')

// Regresi Fase 3A: baris nonaktif dirender oleh DataTable (anak komponen),
// sehingga aturan scoped milik layar tidak pernah cocok. Gaya harus global.
describe('gaya baris nonaktif', () => {
  it('menyediakan aturan global yang mengenai tr di dalam DataTable', () => {
    expect(css).toMatch(/\.tbl\s+tr\.row-inactive\s*\{[^}]*opacity/)
  })
})
