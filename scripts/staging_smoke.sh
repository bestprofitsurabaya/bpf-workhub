#!/usr/bin/env bash
# ============================================================
# Smoke test staging — BPF WorkHub
# ------------------------------------------------------------
# Memeriksa satu hal yang menentukan kelayakan uji: aplikasi hidup, DB
# staging terhubung, kode di container tidak "stale" terhadap repo, dan
# halaman SPA benar-benar tersaji.
#
#   bash scripts/staging_smoke.sh
#   BASE_URL=http://127.0.0.1:5002 bash scripts/staging_smoke.sh
#
# Exit 0 hanya bila semua syarat lolos; cetak running_version untuk
# dicocokkan dengan kandidat rilis.
# ============================================================
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:5002}"

fail() {
  echo "SMOKE GAGAL: $*" >&2
  exit 1
}

health=$(curl -fsS --max-time 10 "$BASE_URL/api/health") \
  || fail "health tidak bisa diakses ($BASE_URL/api/health)"

has_checks=$(printf '%s' "$health" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("1" if isinstance(d.get("checks"), dict) else "0")
' 2>/dev/null) || fail "respons health bukan JSON yang dikenal"

if [ "$has_checks" = "1" ]; then
  parsed=$(printf '%s' "$health" | python3 -c '
import json, sys
d = json.load(sys.stdin)
checks = d.get("checks") or {}
deploy = checks.get("deploy") or {}
print(
    d.get("status", "?"),
    checks.get("database", "?"),
    str(deploy.get("stale", "?")).lower(),
    deploy.get("running_version") or "?",
)' 2>/dev/null) || fail "respons health bukan JSON yang dikenal"
  read -r status database stale version <<< "$parsed"
else
  # v2.150.0 (audit BW-11): /api/health publik hanya {"status": ...}.
  # status "ok" berarti DB sehat, deploy tidak stale, dan tidak ada
  # kegagalan integritas kritis. Versi berjalan diambil dari endpoint
  # identitas publik.
  status=$(printf '%s' "$health" | python3 -c '
import json, sys
print(json.load(sys.stdin).get("status", "?"))
' 2>/dev/null) || fail "respons health bukan JSON yang dikenal"
  database="ok"
  stale="false"
  ident=$(curl -fsS --max-time 10 "$BASE_URL/api/system-config/identity") \
    || fail "identitas tidak bisa diakses ($BASE_URL/api/system-config/identity)"
  version=$(printf '%s' "$ident" | python3 -c '
import json, sys
print(json.load(sys.stdin).get("system_version") or "?")
' 2>/dev/null) || fail "respons identitas bukan JSON yang dikenal"
fi

# Kumpulkan semua kegagalan sekaligus agar operator tahu penyebab sebenarnya,
# bukan hanya nilai `status` turunannya.
failures=""
add_fail() { failures="${failures}${failures:+; }$1"; }

[ "$status" = "ok" ] || add_fail "status=$status (harus ok)"
[ "$database" = "ok" ] || add_fail "database=$database (harus ok)"
[ "$stale" = "false" ] || add_fail "deploy.stale=$stale (harus false)"
if ! [[ "$version" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  add_fail "running_version tidak valid ('$version')"
elif [ -n "${EXPECTED_VERSION:-}" ] && [ "$version" != "$EXPECTED_VERSION" ]; then
  add_fail "versi $version beda dengan EXPECTED_VERSION $EXPECTED_VERSION"
fi
[ -z "$failures" ] || fail "$failures"

for path in /app/ /app/app/; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$BASE_URL$path") \
    || fail "tidak bisa menghubungi $BASE_URL$path"
  [ "$code" = "200" ] || fail "$path -> HTTP $code (harus 200)"
done

echo "SMOKE OK — running_version $version ($BASE_URL)"
