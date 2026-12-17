#!/bin/sh
# Healthcheck eksternal BPF WorkHub (v2.151.0).
#
# Meng-curl /api/health lalu mem-ping Healthchecks.io. Bila health bukan 200,
# kirim /fail supaya check eksternal langsung berbunyi "down".
#
# Dipasang di cron host user it-ef tiap 5 menit:
#   */5 * * * * /home/it-ef/bpf-workhub/scripts/external_healthcheck.sh
#
# Variabel (file 600 di luar repo):
#   HC_PING_URL  = URL ping Healthchecks.io (wajib)
#   HEALTH_URL   = default http://127.0.0.1:5001/api/health
set -eu

ENV_FILE="${HEALTHCHECK_ENV:-/home/it-ef/.config/bpf-workhub-monitor/healthcheck.env}"
# shellcheck disable=SC1090
. "$ENV_FILE"

PING_URL="${HC_PING_URL:?HC_PING_URL wajib di $ENV_FILE}"
HEALTH="${HEALTH_URL:-http://127.0.0.1:5001/api/health}"

code=$(curl -s -o /dev/null -w '%{http_code}' -m 10 "$HEALTH" 2>/dev/null || echo 000)
if [ "$code" != "200" ]; then
  curl -fsS -m 10 "${PING_URL%/}/fail" >/dev/null 2>&1 || true
  echo "[healthcheck] GAGAL: $HEALTH -> HTTP $code"
  exit 1
fi

curl -fsS -m 10 "$PING_URL" >/dev/null
