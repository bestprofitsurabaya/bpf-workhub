/**
 * Konstanta peran bersama (Fase 4 — bukti tata kelola).
 *
 * Sebelumnya daftar role IT disalin di router dan AppLayout; salinan yang
 * berbeda membuat matriks akses berpotensi tidak cocok dengan menu. Satu
 * sumber ini dipakai router, menu, dan matriks.
 */

export const IT_ROLES = [
  'it_sby', 'it_hu', 'it_jkt2', 'it_bdg', 'it_smg', 'it_mlg',
  'it_mdn', 'it_bjm', 'it_plm', 'it_lpg',
]

export const IT_ROLES_WITH_ADMIN = [...IT_ROLES, 'admin']

// Agenda dibaca semua role; tulis dibatasi admin/content_creator.
export const AGENDA_ROLES = [
  'admin', 'ga', 'finance', 'marketing', 'chief_driver', 'driver', 'ob',
  'receptionist', 'traineer', 'ga_hr', 'security', 'content_creator',
  ...IT_ROLES,
]
