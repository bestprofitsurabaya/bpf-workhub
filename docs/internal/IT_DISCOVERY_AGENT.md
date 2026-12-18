# Agen Sapuan Jaringan Inventaris IT — Linux & Windows per Cabang

Rilis: **v2.153.0** (18 Desember 2026).

Dokumen ini menjelaskan cara menjalankan sapuan jaringan Inventaris IT di LAN
masing-masing cabang memakai host Linux atau PC Windows. Sapuan menemukan
kandidat perangkat (IP, MAC, port terbuka, hostname) dan mengirimnya ke BPF
WorkHub; kandidat **tidak** pernah otomatis menjadi aset.

## Arsitektur singkat

- **Tombol Pindai Jaringan Sekarang** di UI hanya boleh dipakai untuk cabang
  tempat server NAS berada (`IT_DISCOVERY_SERVER_BRANCH`, default `SBY`).
  Server tidak bisa memindai LAN cabang lain.
- **Cabang lain** memasang agen discovery di PC Linux/Windows di LAN cabang.
  Agen memindai subnet cabang, membaca tabel ARP lokal, lalu mengirim hasil ke
  `POST /api/it/discovery/agent` dengan header `X-IT-TOKEN`.
- `branch_code` berasal dari konfigurasi agen (`branch`), sehingga hasil masuk
  ke kandidat dan Riwayat Sapuan cabang yang benar.
- Endpoint ingestion tetap menerima token global `IT_DISCOVERY_TOKEN` dari
  `.env` aplikasi. Jangan menempelkan token ke chat, email, atau tiket.

Alur:

```text
PC Linux/Windows cabang (LAN cabang)
  python3 / python  scripts/it_discovery_agent.py --config config.json
    ├─ sapuan TCP paralel (socket.connect_ex)
    ├─ baca ARP: /proc/net/arp (Linux) atau arp -a (Windows/POSIX)
    └─ POST /api/it/discovery/agent  (X-IT-TOKEN)
         ▼
  BPF WorkHub → it_discovered_devices (branch_code dari config)
```

## Kebutuhan

- Python 3.8 atau lebih baru di host/PC yang menjalankan agen.
- Host/PC berada di LAN cabang yang sama dengan perangkat yang dipindai dan
  dapat menjangkau BPF WorkHub di `https://nasbpfsby.duckdns.org/workhub`
  (HTTPS port 443, path `/workhub`).
- Token `IT_DISCOVERY_TOKEN` dari `.env` aplikasi, disimpan di berkas mode 600
  (Linux) atau ACL SYSTEM/Administrators (Windows).
- Satu kali sapuan dibatasi **1024 target IP** (`MAX_TARGETS`). Subnet lebih
  besar seperti `/16` ditolak sebelum pemindaian. Pecah menjadi subnet kecil.

## Pemasangan Linux (systemd)

Jalankan dari folder repo/agen sebagai root:

```bash
printf '%s' '<IT_DISCOVERY_TOKEN>' > /root/.it-discovery-token
chmod 600 /root/.it-discovery-token
sudo bash scripts/install_it_discovery_agent.sh \
  --branch BDG --subnets 192.168.10.0/24 \
  --url https://nasbpfsby.duckdns.org/workhub \
  --token-file /root/.it-discovery-token
```

Installer menyalin agen ke `/opt/bpf-workhub-discovery`, menulis
`config.json` mode 600, membuat `bpf-workhub-it-discovery.service` dan
`bpf-workhub-it-discovery.timer` (12:05 & 20:05 waktu lokal server), lalu
mengaktifkan timer.

Verifikasi:

```bash
systemctl list-timers 'bpf-workhub-it-discovery*'
systemctl start bpf-workhub-it-discovery.service
journalctl -u bpf-workhub-it-discovery.service -n 50 --no-pager
sudo python3 /opt/bpf-workhub-discovery/it_discovery_agent.py \
  --config /opt/bpf-workhub-discovery/config.json --dry-run
```

## Pemasangan Windows (Scheduled Task)

Jalankan PowerShell **sebagai Administrator** dari folder yang berisi
`install_it_discovery_agent.ps1` dan `it_discovery_agent.py`:

```powershell
printf '%s' '<IT_DISCOVERY_TOKEN>' | Set-Content -NoNewline .\token.txt
.\install_it_discovery_agent.ps1 -Branch BDG -Subnets 192.168.10.0/24 `
  -ApiUrl https://nasbpfsby.duckdns.org/workhub -TokenFile .\token.txt
Remove-Item .\token.txt
```

Installer mencari Python 3 (`-Python`, `py -3`, `python`, `python3`), menyalin
agen ke `C:\ProgramData\BPFWorkHub\Discovery`, menulis `config.json` dengan ACL
ketat (SYSTEM + Administrators), dan mendaftarkan Scheduled Task
`BPFWorkHub-IT-Discovery` harian pukul 12:05 & 20:05 sebagai SYSTEM.

Verifikasi:

```powershell
schtasks /Run /TN "BPFWorkHub-IT-Discovery"
Get-Content "C:\ProgramData\BPFWorkHub\Discovery\agent.log" -Tail 30
& "C:\Program Files\Python312\python.exe" `
  "C:\ProgramData\BPFWorkHub\Discovery\it_discovery_agent.py" `
  --config "C:\ProgramData\BPFWorkHub\Discovery\config.json" --dry-run
```

Jika `py -3` tidak ada di PATH tetapi Python terpasang di lokasi lain, jalankan
ulang installer dengan `-Python "C:\Path\To\python.exe"`.

## Konfigurasi agen

Berkas JSON (`--config` atau env `IT_DISCOVERY_CONFIG`):

```json
{
  "branch": "BDG",
  "subnets": ["192.168.10.0/24"],
  "url": "https://nasbpfsby.duckdns.org/workhub",
  "token": "<IT_DISCOVERY_TOKEN>",
  "workers": 96,
  "timeout": 0.35,
  "ports": [80, 443, 445, 3389, 5985, 9100, 22, 53, 554, 8000]
}
```

Kunci opsional MikroTik: `mikrotik_host`, `mikrotik_user`,
`mikrotik_password`, `mikrotik_port` (default 8728; butuh
`pip install librouteros` dan API RouterOS diaktifkan IT).

Prioritas nilai: **argumen CLI > environment > berkas config > default**.
Environment yang dikenali: `IT_BRANCH`, `IT_DISCOVERY_SUBNETS`,
`IT_DISCOVERY_PORTS`, `IT_DISCOVERY_TIMEOUT`, `IT_DISCOVERY_WORKERS`,
`IT_API_URL`, `IT_DISCOVERY_TOKEN`, `IT_DISCOVERY_CONFIG`, `MIKROTIK_HOST`,
`MIKROTIK_USER`, `MIKROTIK_PASSWORD`, `MIKROTIK_PORT`.

Contoh uji aman tanpa mengirim hasil:

```bash
python3 scripts/it_discovery_agent.py --dry-run \
  --branch BDG --subnets 192.168.10.0/24 --ports 1 --timeout 0.05
```

Sumber MAC:

- Linux: `/proc/net/arp`.
- Windows/POSIX tanpa `/proc/net/arp`: fallback `arp -a` (Windows) atau
  `arp -an` (POSIX); entri nol/broadcast/multicast dilewati.
- MikroTik (opsional) menambah DHCP lease/ARP dengan hostname lebih akurat.

## Troubleshooting

### Python 3 tidak terdeteksi

Gejala: installer berhenti dengan kode keluar `2` dan pesan
`Python 3 tidak terdeteksi` (Windows/PowerShell) atau pesan serupa di
Linux. Agen tidak dipasang dan tidak ada perubahan pada sistem.

Windows:

1. Pasang Python 3.8+ lewat winget:
   `winget install -e --id Python.Python.3.12 --scope machine`
   atau unduh dari `https://www.python.org/downloads/windows/` dan centang
   **Add python.exe to PATH** serta **Install for all users**.
2. Tutup dan buka lagi PowerShell, lalu cek `py -3 --version`.
3. Jalankan ulang installer. Bila `py` tidak ada tetapi Python terpasang,
   pakai `-Python "C:\Path\To\python.exe"`.

Linux (Debian/Ubuntu):

```bash
sudo apt update && sudo apt install -y python3
python3 --version
```

Lalu jalankan ulang `install_it_discovery_agent.sh`. RHEL/Fedora:
`sudo dnf install -y python3`.

### Agen tidak muncul di Riwayat Sapuan / kandidat tidak masuk

1. Cek agen benar-benar berjalan:
   - Linux: `systemctl status bpf-workhub-it-discovery.timer`,
     `systemctl start bpf-workhub-it-discovery.service`, lalu
     `journalctl -u bpf-workhub-it-discovery.service -n 100 --no-pager`.
   - Windows: `schtasks /Query /TN "BPFWorkHub-IT-Discovery" /V /FO LIST`,
     `schtasks /Run /TN "BPFWorkHub-IT-Discovery"`, lalu baca
     `C:\ProgramData\BPFWorkHub\Discovery\agent.log`.
2. Jalankan `--dry-run` dengan config yang sama; pastikan JSON payload berisi
   `branch_code` yang benar dan `devices`.
3. Pastikan `url` dapat dijangkau dari PC cabang (HTTPS port 443, path
   `/workhub`, DNS). `url` harus memuat path `/workhub`, bukan hanya domain.
   Uji dari PC cabang, bukan dari NAS.
4. Pastikan token di config sama dengan `IT_DISCOVERY_TOKEN` aplikasi. HTTP
   401 pada log berarti token salah/kosong.
5. Pastikan `branch` di config sesuai cabang; hasil salah `branch_code` akan
   tampil di Riwayat Sapuan cabang tersebut, bukan cabang Anda.
6. Perhatikan jadwal 12:05/20:05 dan jam/zona waktu PC. Untuk memicu manual,
   gunakan perintah `systemctl start` / `schtasks /Run` di atas.
7. Cek isolasi jaringan: PC agen dan perangkat harus satu LAN/VLAN yang bisa
   saling menjangkau. Bila router mengaktifkan client isolation atau
   berbeda VLAN, ARP dan sapuan TCP bisa kosong.

### Riwayat Sapuan bertambah tetapi kandidat kosong

- Kemungkinan tidak ada port yang terbuka pada daftar port probe atau ARP
  belum terisi. Coba tambahkan port yang relevan di config, atau hidupkan
  opsi MikroTik DHCP lease.
- Perangkat yang hanya terlihat di ARP tetap dikirim sebagai `arp-only`.
- Periksa filter state kandidat di UI (Kandidat baru/Diabaikan/Sudah jadi aset).

### Sapuan server ditolak untuk cabang lain

Tombol **Pindai Jaringan Sekarang** hanya untuk cabang lokal server
(`IT_DISCOVERY_SERVER_BRANCH`). Akun cabang lain akan mendapat HTTP 409 dan
harus memakai agen discovery di PC cabang. Ini disengaja agar subnet NAS
Surabaya tidak dipindai atas nama cabang lain.
