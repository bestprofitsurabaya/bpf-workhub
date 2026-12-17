/**
 * Data menu sidebar — satu sumber untuk AppLayout dan tes.
 *
 * `icon` adalah nama registri `config/icons.js`, bukan emoji. Pisahkan data
 * dari komponen agar perubahan label/ikon tidak menyentuh logika navigasi.
 */
import { AGENDA_ROLES, IT_ROLES_WITH_ADMIN } from './roles'

const IT_ROLES = IT_ROLES_WITH_ADMIN

export const MENU_GROUPS = [
  {
    label: 'Ringkasan',
    items: [
      { label: 'Dashboard', path: '/dashboard', icon: 'dashboard', roles: ['admin'] },
      { label: 'Dashboard GA', path: '/ga', icon: 'receipt', roles: ['ga', 'admin'], badge: 'ga_pending' },
      { label: 'Dashboard Finance', path: '/finance', icon: 'wallet', roles: ['finance', 'admin'] },
      { label: 'Marketing Hub', path: '/marketing', icon: 'megaphone', roles: ['marketing'] },
      { label: 'Chief Driver', path: '/chief-driver', icon: 'truck', roles: ['chief_driver', 'ga', 'admin'] },
    ],
  },
  {
    label: 'SDM & Armada',
    items: [
      // v2.78.0: akun user, profil driver, penugasan, dan kendaraan
      // dikelompokkan dalam satu tempat agar tidak tersebar di 3 menu.
      { label: 'User & Driver', path: '/users', icon: 'users', roles: ['admin'] },
      { label: 'Penugasan Driver', path: '/assignments', icon: 'car', roles: ['ga', 'admin'], badge: 'assignments_pending' },
      { label: 'Pengaturan', path: '/settings', icon: 'settings', roles: ['admin'] },
      { label: 'In-Out Karyawan', path: '/inout', icon: 'door', roles: ['receptionist', 'admin'] },
    ],
  },
  {
    label: 'Operasional',
    items: [
      { label: 'Agenda', path: '/agenda', icon: 'calendar', roles: AGENDA_ROLES, keywords: 'agenda kalender kegiatan rapat libur event pengumuman' },
      { label: 'Log Perjalanan', path: '/trips', icon: 'map', roles: ['ga', 'admin'] },
      { label: 'Peta Rute', path: '/ops-map', icon: 'pin', roles: ['chief_driver', 'ga', 'admin'], keywords: 'peta rute maps gps kunjungan driver kendaraan' },
      { label: 'BBM, Kasbon & SPBU', path: '/cash', icon: 'fuel', roles: ['ga', 'finance', 'admin'], badge: 'cash_pending', keywords: 'kasbon klaim bbm spbu otp subsiditepat' },
      { label: 'Air Minum', path: '/water', icon: 'droplet', roles: ['ob', 'finance', 'admin'], badge: 'water_pending' },
      { label: 'Aset & Pemeliharaan', path: '/assets', icon: 'wrench', roles: ['ga', 'admin'] },
      { label: 'Overtime Saya', path: '/overtime-me', icon: 'clock', roles: ['ob', 'security'] },
      { label: 'Overtime', path: '/ga-hr', icon: 'clock', roles: ['ga_hr', 'admin'] },
    ],
  },
  {
    label: 'Persetujuan',
    items: [
      // wave-18A: finance tidak melihat ACC Atasan (tidak berguna untuk pengelolaan klaim BBM) — OB/Security/GA/HR saja
      { label: 'ACC Atasan', path: '/approvals', icon: 'check-circle', roles: ['chief_driver', 'ga', 'ga_hr'], badge: 'approvals_pending' },
    ],
  },
  {
    // Satu menu Rekrutmen; pelamar, kasus, CV Online, FirstWork, TKD, dan
    // tautan form kini menjadi tab di dalam hub (badge antrean ikut ke tab).
    label: 'Rekrutmen & Trainee',
    items: [
      { label: 'Rekrutmen', path: '/recruitment', icon: 'id-card',
        roles: ['receptionist', 'traineer', 'finance', 'ga_hr', 'admin'],
        keywords: 'rekrutmen pelamar cv firstwork tkd trainee recruitment' },
    ],
  },
  // v2.113.1: grup "Laporan & Analisis" dihapus. Sejak v2.100.0 ketiga laporan
  // hidup sebagai tab Laporan di /cash; v2.105.0 baru merampingkan sidebar
  // finance, sehingga GA & Admin masih melihat menu ganda. Rute lama
  // /rekap, /expenses, /analytics tetap hidup sebagai redirect (bookmark aman).
  {
    label: 'Administrasi',
    items: [
      { label: 'Review Akses', path: '/access-review', icon: 'id-card', roles: ['admin'], hoAdminOnly: true },
      { label: 'Audit Log', path: '/logs', icon: 'log', roles: ['admin'], hoAdminOnly: true },
      { label: 'Matriks Akses', path: '/access-matrix', icon: 'shield', roles: ['admin'], hoAdminOnly: true },
      { label: 'MFA', path: '/security/mfa', icon: 'shield', roles: ['admin'] },
      { label: 'Sistem & Tata Kelola', path: '/system', icon: 'shield',
        roles: IT_ROLES_WITH_ADMIN, hoAdminOnly: true },
    ],
  },
  {
    label: 'Perkakas IT',
    items: [
      { label: 'Inventaris IT', path: '/it/inventory', icon: 'box', roles: IT_ROLES },
      { label: 'Scan Aset', path: '/it/scan', icon: 'camera', roles: IT_ROLES },
      { label: 'News Scraper', path: '/it', icon: 'newspaper', roles: IT_ROLES },
      { label: 'Transcoder', path: '/transcoder', icon: 'film', roles: [...IT_ROLES, 'content_creator'] },
      { label: 'PDF Kit', path: '/pdfkit', icon: 'file', roles: IT_ROLES },
      { label: 'CCTV Surabaya', path: '/cctv', icon: 'video',
        roles: ['it_sby', 'admin'], hoAdminOnly: true },
    ],
  },
]
