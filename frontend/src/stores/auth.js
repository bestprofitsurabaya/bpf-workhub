import { defineStore } from 'pinia'
import { api } from '../api'

const BRANCH_NAMES = {
  sby: 'Surabaya', hu: 'Jakarta HO', jkt2: 'Jakarta 2', bdg: 'Bandung',
  smg: 'Semarang', mlg: 'Malang', mdn: 'Medan', bjm: 'Banjarmasin',
  plm: 'Palembang', lpg: 'Lampung',
}

const BASE_ROLE_LABELS = {
  admin: 'Admin', ga: 'GA', finance: 'Finance', marketing: 'Marketing',
  chief_driver: 'Chief Driver', driver: 'Driver', ob: 'OB', security: 'Security',
  receptionist: 'Receptionist', traineer: 'Traineer', ga_hr: 'GA HR',
  content: 'Content Creator', content_creator: 'Content Creator',
  it: 'IT',
}

function deriveLabel(username, role) {
  // e.g. finance_sby → Finance Surabaya, ga_bdg → GA Bandung, it_sby → IT Surabaya
  const parts = (username || '').split('_')
  if (parts.length >= 2) {
    const base = parts[0]
    const branch = parts.slice(1).join('_')
    const branchName = BRANCH_NAMES[branch]
    if (branchName) {
      const baseLabel = BASE_ROLE_LABELS[base] || base.toUpperCase()
      return `${baseLabel} ${branchName}`
    }
  }
  return ROLE_META[role]?.label || role
}

/** Metadata per role (ISO/IEC 27001: hak akses minimal per peran). */
export const ROLE_META = {
  admin:        { label: 'Admin',        home: '/dashboard',    color: '#2563eb', icon: '🛡️' },
  ga:           { label: 'GA Officer',   home: '/ga',           color: '#0891b2', icon: '🧾' },
  finance:      { label: 'Finance',      home: '/finance',      color: '#059669', icon: '💰' },
  marketing:    { label: 'Marketing',    home: '/marketing',    color: '#d97706', icon: '📣' },
  chief_driver: { label: 'Chief Driver', home: '/chief-driver', color: '#7c3aed', icon: '🚛' },
  driver:       { label: 'Driver',       home: '/driver',       color: '#16a34a', icon: '🚛' },
  ob:           { label: 'OB',           home: '/water',        color: '#0d9488', icon: '🚰' },
  security:     { label: 'Security',     home: '/overtime-me',  color: '#ea580c', icon: '🛡️' },
  receptionist: { label: 'Receptionist', home: '/receptionist', color: '#db2777', icon: '🪪' },
  traineer:     { label: 'Traineer',     home: '/first-work',   color: '#b45309', icon: '🎯' },
  ga_hr:        { label: 'GA HR',        home: '/ga-hr',        color: '#7e22ce', icon: '⏰' },
  content_creator: { label: 'Content Creator', home: '/agenda', color: '#c026d3', icon: '📝' },
  it_sby:       { label: 'IT Surabaya',  home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_hu:        { label: 'IT Jakarta HO', home: '/it/inventory',          color: '#0891b2', icon: '📦' },
  it_jkt2:      { label: 'IT Jakarta 2', home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_bdg:       { label: 'IT Bandung',   home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_smg:       { label: 'IT Semarang',  home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_mlg:       { label: 'IT Malang',    home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_mdn:       { label: 'IT Medan',     home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_bjm:       { label: 'IT Banjarmasin', home: '/it/inventory',         color: '#0891b2', icon: '📦' },
  it_plm:       { label: 'IT Palembang', home: '/it/inventory',           color: '#0891b2', icon: '📦' },
  it_lpg:       { label: 'IT Lampung',   home: '/it/inventory',           color: '#0891b2', icon: '📦' },
}

/** Beranda per peran — satu sumber untuk guard, login, dan fallback. */
export function homePath(role) {
  return ROLE_META[role]?.home || '/login'
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    ready: false,
    user: null,
    // v2.112.0 — sesi pending MFA: PIN sudah benar, menunggu kode authenticator
    // atau pendaftaran. `user` sengaja tetap null sampai langkah kedua selesai.
    mfaPending: false,
    mfaMode: null,        // 'verify' | 'enroll'
    mfaUsername: '',
  }),
  getters: {
    role: (s) => s.user?.role || null,
    isAuthenticated: (s) => !!s.user,
    // v2.37.0: admin per-cabang — akun `admin_<kode>` = Admin Cabang
    // (terkunci ke cabangnya); `admin` = Admin Pusat (semua cabang).
    isHoAdmin: (s) => {
      if (s.user?.role !== 'admin') return false
      if (typeof s.user?.is_ho_admin === 'boolean') return s.user.is_ho_admin
      return !(s.user?.user_name || '').includes('_')
    },
    meta: (s) => {
      if (!s.user) return null
      const base = ROLE_META[s.user.role] || {}
      return {
        ...base,
        label: deriveLabel(s.user.user_name, s.user.role),
      }
    },
  },
  actions: {
    /** Pulihkan sesi saat SPA dimuat. */
    async bootstrap() {
      try {
        const me = await api('/api/auth/me')
        if (me?.authenticated) {
          this.user = me.user
          this.mfaPending = false
          this.mfaMode = null
          this.mfaUsername = ''
        } else if (me?.mfa_pending) {
          // Sesi pending MFA (PIN benar, kode belum diverifikasi).
          this.user = null
          this.mfaPending = true
          this.mfaMode = me.mfa_mode || 'verify'
          this.mfaUsername = me.username || ''
        } else {
          this.user = null
          this.mfaPending = false
          this.mfaMode = null
          this.mfaUsername = ''
        }
        if (me?.csrf_token) localStorage.setItem('bpf_csrf', me.csrf_token)
      } catch {
        this.user = null
        this.mfaPending = false
        this.mfaMode = null
        this.mfaUsername = ''
      } finally {
        this.ready = true
      }
      return !!this.user
    },
    async login(username, pin) {
      const d = await api('/api/auth/login', { method: 'POST', body: { username, pin } })
      if (d?.status === 'mfa_required') {
        // Langkah kedua: jangan set user sebelum kode diverifikasi.
        this.user = null
        this.mfaPending = true
        this.mfaMode = d.mode || 'verify'
        this.mfaUsername = d.username || username
        if (d.csrf_token) localStorage.setItem('bpf_csrf', d.csrf_token)
        return d
      }
      this.mfaPending = false
      this.mfaMode = null
      this.mfaUsername = ''
      this.user = d.user
      if (d.csrf_token) localStorage.setItem('bpf_csrf', d.csrf_token)
      return d
    },
    /** Selesaikan MFA (verify/enroll) — sesi penuh dari server. */
    completeMfa(d) {
      this.mfaPending = false
      this.mfaMode = null
      this.mfaUsername = ''
      this.user = d?.user || null
      if (d?.csrf_token) localStorage.setItem('bpf_csrf', d.csrf_token)
      return d
    },
    async logout() {
      try { await api('/api/auth/logout', { method: 'POST' }) } catch { /* noop */ }
      this.user = null
      this.mfaPending = false
      this.mfaMode = null
      this.mfaUsername = ''
      localStorage.removeItem('bpf_csrf')
      window.location.href = '/app/login'
    },
  },
})
