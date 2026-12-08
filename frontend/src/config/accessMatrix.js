/**
 * Matriks akses eksplisit — BUKTI/DOKUMENTASI, bukan mesin otorisasi kedua.
 *
 * Backend tetap sumber kebenaran izin (`role_required`, `hoAdminOnly`,
 * scoping cabang). Baris di sini harus cocok dengan `meta.roles` rute
 * frontend; `accessMatrix.test.js` memeriksanya agar menu dan bukti tidak
 * menyimpang. Tindakan adalah ringkasan dokumentasi, bukan penentu izin.
 */
import { AGENDA_ROLES, IT_ROLES, IT_ROLES_WITH_ADMIN } from './roles'

export const MATRIX_ROLE_ORDER = [
  'admin', 'ga', 'finance', 'marketing', 'chief_driver', 'driver', 'ob',
  'security', 'receptionist', 'traineer', 'ga_hr', 'content_creator',
  ...IT_ROLES,
]

export const ACCESS_MATRIX = [
  // Ringkasan
  { group: 'Ringkasan', label: 'Dashboard', path: '/dashboard', icon: '📊',
    roles: ['admin'], scope: 'Cabang',
    actions: ['Lihat ringkasan operasional', 'Buka antrean tindakan', 'Ekspor laporan'] },
  { group: 'Ringkasan', label: 'Dashboard GA', path: '/ga', icon: '🧾',
    roles: ['ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat klaim BBM', 'Verifikasi/tolak klaim'] },
  { group: 'Ringkasan', label: 'Dashboard Finance', path: '/finance', icon: '💰',
    roles: ['finance', 'admin'], scope: 'Cabang',
    actions: ['Lihat klaim siap cair', 'Cairkan dana'] },
  { group: 'Ringkasan', label: 'Marketing Hub', path: '/marketing', icon: '📣',
    roles: ['marketing'], scope: 'Cabang',
    actions: ['Lihat aktivitas marketing'] },
  { group: 'Ringkasan', label: 'Chief Driver', path: '/chief-driver', icon: '🚛',
    roles: ['chief_driver', 'ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat penugasan driver', 'Setujui pengajuan'] },

  // SDM & Armada
  { group: 'SDM & Armada', label: 'User & Driver', path: '/users', icon: '👥',
    roles: ['admin'], scope: 'Cabang',
    actions: ['Lihat user', 'Tambah/edit user', 'Nonaktifkan user', 'Reset PIN'] },
  { group: 'SDM & Armada', label: 'Penugasan Driver', path: '/assignments', icon: '🚗',
    roles: ['ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat penugasan', 'Buat/ubah penugasan'] },
  { group: 'SDM & Armada', label: 'Pengaturan', path: '/settings', icon: '⚙️',
    roles: ['admin'], scope: 'Cabang',
    actions: ['Ubah tarif & integrasi', 'Kelola cabang (HO)', 'Ubah identitas'] },
  { group: 'SDM & Armada', label: 'In-Out Karyawan', path: '/inout', icon: '🚪',
    roles: ['receptionist', 'admin'], scope: 'Cabang',
    actions: ['Lihat catatan in-out', 'Sinkron sheet'] },

  // Operasional
  { group: 'Operasional', label: 'Agenda', path: '/agenda', icon: '📅',
    roles: AGENDA_ROLES, scope: 'Cabang',
    actions: ['Lihat agenda', 'Tulis agenda (admin/content creator)'] },
  { group: 'Operasional', label: 'Log Perjalanan', path: '/trips', icon: '🗺️',
    roles: ['ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat perjalanan', 'Ekspor logsheet'] },
  { group: 'Operasional', label: 'Peta Rute', path: '/ops-map', icon: '📍',
    roles: ['chief_driver', 'ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat peta rute harian'] },
  { group: 'Operasional', label: 'BBM, Kasbon & SPBU', path: '/cash', icon: '⛽',
    roles: ['ga', 'finance', 'admin'], scope: 'Cabang',
    actions: ['Lihat klaim', 'Verifikasi GA', 'Cairkan Finance', 'Arsipkan'] },
  { group: 'Operasional', label: 'Air Minum', path: '/water', icon: '🚰',
    roles: ['ob', 'finance', 'admin'], scope: 'Cabang',
    actions: ['Ajukan pembelian', 'Verifikasi Finance', 'Ekspor rekap'] },
  { group: 'Operasional', label: 'Aset & Pemeliharaan', path: '/assets', icon: '🔧',
    roles: ['ga', 'admin'], scope: 'Cabang',
    actions: ['Lihat aset', 'Catat pemeliharaan'] },
  { group: 'Operasional', label: 'Overtime Saya', path: '/overtime-me', icon: '⏰',
    roles: ['ob', 'security'], scope: 'Cabang',
    actions: ['Ajukan overtime', 'Lihat riwayat sendiri'] },
  { group: 'Operasional', label: 'Overtime', path: '/ga-hr', icon: '⏰',
    roles: ['ga_hr', 'admin'], scope: 'Cabang',
    actions: ['Lihat pengajuan', 'Setujui/tolak overtime'] },

  // Persetujuan
  { group: 'Persetujuan', label: 'ACC Atasan', path: '/approvals', icon: '✅',
    roles: ['chief_driver', 'ga', 'ga_hr'], scope: 'Cabang',
    actions: ['Lihat pengajuan', 'Setujui/tolak'] },

  // Rekrutmen & Trainee
  { group: 'Rekrutmen & Trainee', label: 'Rekrutmen', path: '/recruitment', icon: '🪪',
    roles: ['receptionist', 'traineer', 'finance', 'ga_hr', 'admin'], scope: 'Cabang',
    actions: ['Lihat pelamar/kasus', 'Verifikasi CV & FirstWork', 'Kelola TKD'] },

  // Administrasi
  { group: 'Administrasi', label: 'Review Akses', path: '/access-review', icon: '🛂',
    roles: ['admin'], scope: 'HO',
    actions: ['Lihat status akun', 'Nonaktifkan akun', 'Tandai review selesai', 'Ekspor bukti'] },
  { group: 'Administrasi', label: 'Audit Log', path: '/logs', icon: '📝',
    roles: ['admin'], scope: 'HO',
    actions: ['Lihat audit per cabang', 'Lihat audit semua cabang', 'Detail snapshot', 'Ekspor CSV'] },
  { group: 'Administrasi', label: 'Matriks Akses', path: '/access-matrix', icon: '🔐',
    roles: ['admin'], scope: 'HO',
    actions: ['Lihat matriks peran × menu', 'Ekspor CSV'] },
  { group: 'Administrasi', label: 'Sistem & Tata Kelola', path: '/system', icon: '🛡️',
    roles: IT_ROLES_WITH_ADMIN, scope: 'HO',
    actions: ['Lihat kebijakan MFA', 'Ubah kebijakan MFA (HO)', 'Lihat deploy & versi', 'Kelola retensi'] },

  // Perkakas IT
  { group: 'Perkakas IT', label: 'Inventaris IT', path: '/it/inventory', icon: '📦',
    roles: IT_ROLES_WITH_ADMIN, scope: 'Cabang',
    actions: ['Lihat aset', 'Tambah/edit aset', 'Cetak label QR'] },
  { group: 'Perkakas IT', label: 'Scan Aset', path: '/it/scan', icon: '📷',
    roles: IT_ROLES_WITH_ADMIN, scope: 'Cabang',
    actions: ['Scan QR aset', 'Catat kondisi'] },
  { group: 'Perkakas IT', label: 'News Scraper', path: '/it', icon: '📰',
    roles: IT_ROLES_WITH_ADMIN, scope: 'Cabang',
    actions: ['Lihat berita', 'Kelola sumber'] },
  { group: 'Perkakas IT', label: 'Transcoder', path: '/transcoder', icon: '🎬',
    roles: [...IT_ROLES_WITH_ADMIN, 'content_creator'], scope: 'Cabang',
    actions: ['Konversi media', 'Unduh hasil'] },
  { group: 'Perkakas IT', label: 'PDF Kit', path: '/pdfkit', icon: '📄',
    roles: IT_ROLES_WITH_ADMIN, scope: 'Cabang',
    actions: ['Kompres PDF', 'Lihat laporan pemakaian'] },
  { group: 'Perkakas IT', label: 'CCTV Surabaya', path: '/cctv', icon: '🎥',
    roles: ['it_sby', 'admin'], scope: 'HO',
    actions: ['Lihat kamera', 'Kelola rekaman'] },
]
