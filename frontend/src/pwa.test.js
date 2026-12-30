import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const manifest = JSON.parse(readFileSync(path.join(root, 'public/manifest.webmanifest'), 'utf8'))
const html = readFileSync(path.join(root, 'index.html'), 'utf8')
const sw = readFileSync(path.join(root, 'public/sw.js'), 'utf8')

describe('PWA BPF WorkHub', () => {
  it('manifest memakai scope dan start_url /workhub/app/', () => {
    expect(manifest.id).toBe('/workhub/app/')
    expect(manifest.start_url).toBe('/workhub/app/')
    expect(manifest.scope).toBe('/workhub/app/')
    expect(manifest.display).toBe('standalone')
    expect(manifest.icons.some((i) => i.sizes === '512x512' && i.purpose === 'maskable')).toBe(true)
  })

  it('index menyediakan meta PWA dan manifest', () => {
    expect(html).toContain('rel="manifest" href="/workhub/app/manifest.webmanifest"')
    expect(html).toContain('name="apple-mobile-web-app-capable" content="yes"')
    expect(html).toContain('name="theme-color" content="#1d4ed8"')
  })

  it('service worker menyimpan shell offline dan tidak meng-cache API', () => {
    expect(sw).toContain('/workhub/app/offline.html')
    expect(sw).toContain('/workhub/api/')
    expect(sw).toMatch(/const CACHE = 'bpf-spa-\d{8}-v\d+\.\d+\.\d+'/)
  })
})
