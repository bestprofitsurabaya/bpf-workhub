import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Prefix URL root-absolute di dalam source agar SPA jalan di /workhub/app/.
function prefixUrls(prefix) {
  const re = /(['"`])\/(api|app|uploads|static|socket\.io)(?=\/|['"`?])/g
  return {
    name: 'prefix-urls',
    enforce: 'pre',
    transform(code, id) {
      if (id.includes('node_modules')) return null
      if (!/\.(js|vue|ts|jsx|mjs)$/.test(id)) return null
      if (!re.test(code)) return null
      re.lastIndex = 0
      return { code: code.replace(re, `$1${prefix}/$2`), map: null }
    }
  }
}


export default defineConfig({
  base: '/workhub/app/',
  plugins: [prefixUrls('/workhub'), vue()],
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 900,
  },
  server: {
    port: 5173,
    proxy: {
      '/workhub/api': {
        target: 'http://localhost:5001',
        rewrite: (p) => p.replace(/^\/workhub/, ''),
      },
      '/workhub/socket.io': {
        target: 'http://localhost:5001',
        ws: true,
        rewrite: (p) => p.replace(/^\/workhub/, ''),
      },
      '/api': 'http://localhost:5001',
      '/socket.io': { target: 'http://localhost:5001', ws: true },
    },
  },
})
