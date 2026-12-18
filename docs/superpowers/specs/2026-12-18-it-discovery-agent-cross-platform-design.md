# Agen Sapuan Jaringan IT Lintas OS (Linux/Windows) — Desain

Tanggal: 18 Desember 2026
Status: disetujui (pendekatan A: satu agen Python lintas OS)

## Tujuan

Sapuan jaringan Inventaris IT harus bisa dijalankan di LAN masing-masing cabang,
baik pada host Linux maupun PC Windows, tanpa mencampur data cabang lain dan
tanpa mengandalkan tombol sapuan dari server NAS yang hanya berada di jaringan
Surabaya.

## Keputusan

1. **Satu agen Python** `scripts/it_discovery_agent.py` dipakai di Linux dan
   Windows. Hanya memakai stdlib + `librouteros` opsional.
2. **Sumber MAC lintas OS**: Linux membaca `/proc/net/arp`; bila tidak tersedia
   (termasuk Windows) agen menjalankan `arp -a` (Windows) atau `arp -an`
   (POSIX) lalu mem-parsing keluaran. Entri nol/broadcast/multicast/invalid
   dilewati.
3. **Konfigurasi per cabang** lewat berkas JSON (`--config` atau
   `IT_DISCOVERY_CONFIG`) dengan kunci: `branch`, `subnets`, `url`, `token`,
   opsional `ports`, `timeout`, `workers`, `mikrotik_*`. Prioritas: argumen CLI
   > environment > berkas config > default.
4. **Batas keamanan**: satu kali sapuan maksimal 1024 target; subnet di luar
   batas menghentikan agen dengan pesan jelas. Server hanya mengizinkan tombol
   sapuan untuk cabang lokal `IT_DISCOVERY_SERVER_BRANCH` (default `SBY`) dan
   hanya subnet dari `IT_DISCOVERY_SUBNETS`. Cabang lain memakai agen.
5. **Installer per OS**:
   - Windows: `scripts/install_it_discovery_agent.ps1` (PowerShell 5.1+),
     menyalin agen, menulis config dengan ACL ketat, membuat Scheduled Task
     harian 12:05 & 20:05 sebagai SYSTEM. Jika Python 3 tidak terdeteksi,
     installer berhenti dan mencetak instruksi pemasangan (`winget`/python.org,
     centang PATH/all users) serta verifikasi `py -3 --version`.
   - Linux: `scripts/install_it_discovery_agent.sh` (bash), menyalin agen ke
     `/opt/bpf-workhub-discovery`, config mode 600, memasang systemd service +
     timer 12:05 & 20:05. Jika Python 3 tidak ada, installer mencetak instruksi
     (`apt install python3`).
6. **UI**: `GET /api/it/meta` mengembalikan `server_scan: {allowed,
   server_branch}`. Di tab Jaringan, tombol **Pindai Jaringan Sekarang** hanya
   tampil bila `allowed`; cabang lain melihat panduan singkat + perintah
   pemasangan Linux/Windows dan troubleshooting.
7. **Dokumentasi**: `docs/internal/IT_DISCOVERY_AGENT.md` berisi pemasangan,
   contoh per cabang, verifikasi `--dry-run`, Troubleshooting "Python tidak
   terdeteksi" dan "agen tidak muncul di Riwayat Sapuan".

## Non-tujuan

- Tidak ada perubahan model data aset/kandidat.
- Tidak ada penambahan dependensi npm/pip baru.
- Tidak menambahkan auto-install Python diam-diam; installer hanya memberi
  instruksi.
- Tidak mengubah izin role IT atau endpoint ingestion agen selain guard sapuan
  server.

## Alur

```
[PC Linux/Windows cabang]  python3/Windows Python
   scripts/it_discovery_agent.py --config config.json
   ├─ sapuan TCP paralel (socket.connect_ex)
   ├─ baca ARP: /proc/net/arp (Linux) atau arp -a (Windows)
   └─ POST /api/it/discovery/agent  (X-IT-TOKEN)
        ▼
   it_discovered_devices (branch_code dari config) → kandidat di UI
```

## Pengujian

- Unit Python: parser ARP Linux/Windows, normalisasi MAC, config/precedence,
  batas target, token kosong, dry-run.
- Flask route test: guard `POST /api/it/discovery/scan` per cabang + meta
  `server_scan`.
- Vitest: tombol sapuan server tampil untuk cabang lokal; cabang lain melihat
  panduan agen.
- Static test: installer punya instruksi Python tidak terdeteksi, ACL/token,
  scheduled task/service; `bash -n` installer Linux.
- Manual/verifikasi: `it_discovery_agent.py --dry-run` di Linux; checklist uji
  nyata di PC Windows cabang (belum bisa dijalankan dari perangkat ini).
