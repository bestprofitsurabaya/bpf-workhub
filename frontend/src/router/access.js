/**
 * Aturan akses menu/rute berbasis meta.
 *
 * `hoAdminOnly` hanya mempersempit peran `admin`: Admin Cabang ditolak,
 * sedangkan peran lain yang sudah lolos `roles` tetap boleh. CCTV memakai
 * `roles: ['it_sby', 'admin']` + `hoAdminOnly`; sebelum v2.136.1 aturan lama
 * menolak semua non-admin sehingga `it_sby` tidak bisa membuka halamannya.
 */
export function canAccessMeta(meta, { role, isHoAdmin } = {}) {
  const roles = meta?.roles
  if (roles && !roles.includes(role)) return false
  if (meta?.hoAdminOnly && role === 'admin' && !isHoAdmin) return false
  return true
}
