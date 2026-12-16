#!/usr/bin/env bash
# ============================================================
# Sinkronisasi DB produksi -> staging — BPF WorkHub
# ------------------------------------------------------------
# Menyalin SELURUH schema `bpf_*` (master + cabang) dari container DB
# produksi ke container DB staging. Ini salinan sekali jalan, bukan
# replikasi: jalankan ulang tepat sebelum uji rilis.
#
# Jalankan DI NAS, dari direktori repo, dengan env staging termuat:
#
#   set -a; . ./.env.staging; set +a
#   bash scripts/staging_sync.sh
#
# Pengaman:
# - Menolak bila container tujuan sama dengan produksi, atau namanya bukan
#   pola `bpf-workhub-staging-*`.
# - Dump sementara dihapus lewat trap, termasuk saat restore gagal.
# - Password tidak pernah dicetak.
# ============================================================
set -euo pipefail

PROD_DB_CONTAINER="${PROD_DB_CONTAINER:-bpf-workhub-db}"
STAGING_DB_CONTAINER="${STAGING_DB_CONTAINER:-bpf-workhub-staging-db}"
DB_USER="${DB_USER:-bpf_user}"

log() { echo "[sync] $*"; }
die() { echo "[sync] GAGAL: $*" >&2; exit 1; }

# --- Guard: tidak boleh menyentuh produksi -------------------------------
if [ "$STAGING_DB_CONTAINER" = "$PROD_DB_CONTAINER" ]; then
  echo "[sync] menolak: container tujuan sama dengan produksi ($STAGING_DB_CONTAINER)" >&2
  exit 2
fi
case "$STAGING_DB_CONTAINER" in
  bpf-workhub-staging-*) : ;;
  *)
    echo "[sync] menolak: container tujuan '$STAGING_DB_CONTAINER' bukan staging (harus bpf-workhub-staging-*)" >&2
    exit 2
    ;;
esac

: "${MYSQL_PASSWORD:?MYSQL_PASSWORD wajib di env (muat .env.staging dulu)}"

for c in "$PROD_DB_CONTAINER" "$STAGING_DB_CONTAINER"; do
  docker inspect "$c" >/dev/null 2>&1 || die "container '$c' tidak ada"
done

dump=$(mktemp)
grant_sql=$(mktemp)
trap 'rm -f "$dump" "$grant_sql"' EXIT

# --- 1. Daftar schema produksi ------------------------------------------
list_sql="SELECT schema_name FROM information_schema.schemata WHERE schema_name LIKE 'bpf%' ORDER BY schema_name"
schemas=$(docker exec "$PROD_DB_CONTAINER" \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -N -e "$1"' sh "$list_sql" \
  | grep -E '^bpf_[a-z0-9_]+$' || true)
[ -n "$schemas" ] || die "tidak ada schema bpf_* di $PROD_DB_CONTAINER"
schema_count=$(printf '%s\n' "$schemas" | wc -l | tr -d ' ')
log "sumber: $PROD_DB_CONTAINER — $schema_count schema"

# --- 2. Dump (konsisten, tanpa mengunci tabel produksi) -----------------
schema_args=""
for s in $schemas; do
  schema_args="$schema_args $s"
done
if ! docker exec "$PROD_DB_CONTAINER" \
  sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --routines --triggers --skip-lock-tables --databases $1' sh "$schema_args" \
  > "$dump"; then
  die "mysqldump gagal"
fi
[ -s "$dump" ] || die "dump kosong"
log "dump: $(du -h "$dump" | cut -f1)"

# --- 3. Kosongkan lalu restore ke staging -------------------------------
for s in $schemas; do
  docker exec "$STAGING_DB_CONTAINER" \
    sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "DROP DATABASE IF EXISTS $1"' sh "$s" \
    || die "gagal drop schema $s di staging"
done
docker exec -i "$STAGING_DB_CONTAINER" \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < "$dump" \
  || die "restore ke staging gagal"
log "restore selesai: $schema_count schema"

# --- 4. User aplikasi staging (meniru grant produksi) -------------------
cat > "$grant_sql" <<SQL
CREATE USER IF NOT EXISTS '$DB_USER'@'%' IDENTIFIED BY '$MYSQL_PASSWORD';
ALTER USER '$DB_USER'@'%' IDENTIFIED BY '$MYSQL_PASSWORD';
GRANT ALL PRIVILEGES ON \`bpf_asset_system\`.* TO '$DB_USER'@'%';
GRANT ALL PRIVILEGES ON \`bpf\_%\`.* TO '$DB_USER'@'%';
FLUSH PRIVILEGES;
SQL
docker exec -i "$STAGING_DB_CONTAINER" \
  sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < "$grant_sql" \
  || die "gagal menyiapkan user $DB_USER di staging"

log "user '$DB_USER' siap dengan grant pada bpf_asset_system.* dan bpf_%.*"
log "OK — staging berisi salinan $schema_count schema produksi"
