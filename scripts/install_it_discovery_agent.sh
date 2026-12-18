#!/usr/bin/env bash
# Pasang agen sapuan jaringan Inventaris IT di host Linux cabang.
# Dibuat untuk Debian/Ubuntu (systemd). Token tidak pernah dicetak.
set -euo pipefail

BRANCH="${IT_BRANCH:-}"
SUBNETS="${IT_DISCOVERY_SUBNETS:-}"
API_URL="${IT_API_URL:-}"
TOKEN="${IT_DISCOVERY_TOKEN:-}"
TOKEN_FILE=""
INSTALL_DIR="/opt/bpf-workhub-discovery"
RUN_AS="root"
SERVICE_NAME="bpf-workhub-it-discovery"

usage() {
  cat <<'EOF'
Pemakaian: sudo bash install_it_discovery_agent.sh \
  --branch BDG --subnets 192.168.10.0/24 --url https://bpf.example.id/workhub \
  (--token-file /path/token.txt | --token TOKEN | env IT_DISCOVERY_TOKEN)

Opsi:
  --branch KODE       kode cabang (wajib, mis. BDG)
  --subnets CIDR      daftar CIDR dipisah koma (wajib, maks 1024 IP)
  --url URL           basis URL aplikasi BPF WorkHub (wajib)
  --token-file FILE   berkas berisi token IT_DISCOVERY_TOKEN (disarankan)
  --token TOKEN       token langsung (kurang aman; terlihat di riwayat shell)
  --install-dir DIR   default /opt/bpf-workhub-discovery
  --run-as USER       user systemd (default root; config 600 milik user ini)
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --branch) BRANCH="${2:-}"; shift 2 ;;
    --subnets) SUBNETS="${2:-}"; shift 2 ;;
    --url) API_URL="${2:-}"; shift 2 ;;
    --token-file) TOKEN_FILE="${2:-}"; shift 2 ;;
    --token) TOKEN="${2:-}"; shift 2 ;;
    --install-dir) INSTALL_DIR="${2:-}"; shift 2 ;;
    --run-as) RUN_AS="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Argumen tidak dikenal: $1" >&2; usage >&2; exit 2 ;;
  esac
done

print_python_help() {
  cat >&2 <<'EOF'
Python 3 tidak terdeteksi (atau versi lebih lama dari 3.8).
Pasang Python 3 terlebih dahulu, lalu jalankan ulang installer ini:
  Debian/Ubuntu : sudo apt update && sudo apt install -y python3
  RHEL/Fedora   : sudo dnf install -y python3
Verifikasi: python3 --version
EOF
}

if ! command -v python3 >/dev/null 2>&1; then
  print_python_help
  exit 2
fi
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'; then
  print_python_help
  exit 2
fi
PYTHON_BIN="$(command -v python3)"

if [ "$(id -u)" -ne 0 ]; then
  echo "Installer harus dijalankan sebagai root (pakai sudo)." >&2
  exit 1
fi

BRANCH="$(printf '%s' "$BRANCH" | tr '[:lower:]' '[:upper:]' | tr -d '[:space:]')"
SUBNETS="$(printf '%s' "$SUBNETS" | tr -d '[:space:]')"
API_URL="$(printf '%s' "$API_URL" | sed 's:/*$::')"
if [ -z "$BRANCH" ] || [ -z "$SUBNETS" ] || [ -z "$API_URL" ]; then
  echo "Wajib: --branch, --subnets, dan --url." >&2
  usage >&2
  exit 2
fi
if [ -n "$TOKEN_FILE" ]; then
  if [ ! -r "$TOKEN_FILE" ]; then
    echo "Berkas token tidak dapat dibaca: $TOKEN_FILE" >&2
    exit 1
  fi
  TOKEN="$(tr -d '\r\n' < "$TOKEN_FILE")"
fi
if [ -z "$TOKEN" ]; then
  echo "Token kosong. Isi --token-file, --token, atau env IT_DISCOVERY_TOKEN." >&2
  exit 2
fi
if ! id "$RUN_AS" >/dev/null 2>&1; then
  echo "User untuk service tidak ditemukan: $RUN_AS" >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_AGENT="$SCRIPT_DIR/it_discovery_agent.py"
if [ ! -f "$SOURCE_AGENT" ]; then
  echo "Agen tidak ditemukan di sisi installer: $SOURCE_AGENT" >&2
  exit 1
fi

install -d -m 755 "$INSTALL_DIR"
install -m 644 "$SOURCE_AGENT" "$INSTALL_DIR/it_discovery_agent.py"
CONFIG_PATH="$INSTALL_DIR/config.json"

# Token ditulis lewat environment (bukan argumen proses) dan mode 600.
umask 077
BRANCH="$BRANCH" SUBNETS="$SUBNETS" API_URL="$API_URL" \
  AGENT_TOKEN="$TOKEN" CONFIG_PATH="$CONFIG_PATH" "$PYTHON_BIN" <<'PY'
import json
import os
import sys

path = os.environ['CONFIG_PATH']
cfg = {
    'branch': os.environ['BRANCH'],
    'subnets': [s.strip() for s in os.environ['SUBNETS'].split(',') if s.strip()],
    'url': os.environ['API_URL'].strip().rstrip('/'),
    'token': os.environ.get('AGENT_TOKEN', ''),
    'workers': 96,
    'timeout': 0.35,
}
with open(path, 'w', encoding='utf-8') as fh:
    json.dump(cfg, fh, indent=2)
    fh.write('\n')
PY
chown "$RUN_AS" "$CONFIG_PATH"
chmod 600 "$CONFIG_PATH"

cat > "/etc/systemd/system/${SERVICE_NAME}.service" <<EOF
[Unit]
Description=BPF WorkHub IT Discovery Agent (${BRANCH})
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=${RUN_AS}
ExecStart=${PYTHON_BIN} ${INSTALL_DIR}/it_discovery_agent.py --config ${CONFIG_PATH}
EOF

cat > "/etc/systemd/system/${SERVICE_NAME}.timer" <<EOF
[Unit]
Description=Jadwal agen sapuan jaringan IT (${BRANCH})

[Timer]
OnCalendar=*-*-* 12:05:00
OnCalendar=*-*-* 20:05:00
Persistent=true
RandomizedDelaySec=60

[Install]
WantedBy=timers.target
EOF

if ! command -v systemctl >/dev/null 2>&1; then
  echo "systemctl tidak ditemukan; unit sudah ditulis di /etc/systemd/system." >&2
  exit 1
fi
systemctl daemon-reload
systemctl enable --now "${SERVICE_NAME}.timer"

cat <<EOF
Agen sapuan jaringan IT terpasang.
  Cabang   : ${BRANCH}
  Subnet   : ${SUBNETS}
  API URL  : ${API_URL}
  Folder   : ${INSTALL_DIR}
  Config   : ${CONFIG_PATH} (mode 600, milik ${RUN_AS})
  Service  : ${SERVICE_NAME}.service
  Timer    : ${SERVICE_NAME}.timer (12:05 & 20:05)

Verifikasi:
  systemctl list-timers '${SERVICE_NAME}*'
  systemctl start ${SERVICE_NAME}.service
  journalctl -u ${SERVICE_NAME}.service -n 50 --no-pager
  ${PYTHON_BIN} ${INSTALL_DIR}/it_discovery_agent.py --config ${CONFIG_PATH} --dry-run
Hasil sapuan muncul di menu Inventaris IT > Jaringan > Riwayat Sapuan.
EOF
