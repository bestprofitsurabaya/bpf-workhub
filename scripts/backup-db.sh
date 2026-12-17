#!/bin/sh
# ============================================================
# Backup DB otomatis — BPF WorkHub (v2.21, enkripsi v2.151.0)
# ------------------------------------------------------------
# - Dump SEMUA database MySQL (master + tiap cabang) via mysqldump
# - Nama file: bpf_<db>_<tanggal>_<jam>.sql.gz (atau .sql.gz.gpg bila
#   BACKUP_GPG_RECIPIENT di-set)
# - Retensi: hapus backup lebih lama dari BACKUP_RETENTION_DAYS
# - Tulis status terakhir ke /backups/last-backup.txt (untuk monitoring)
#
# Enkripsi (v2.151.0):
#   BACKUP_GPG_RECIPIENT = fingerprint/UID kunci publik. Kosong = plaintext
#                          (perilaku lama, hanya untuk pemulihan darurat).
#   BACKUP_GPG_HOMEDIR   = keyring berisi kunci PUBLIK (mis. /gpg).
#   Kunci privat tidak boleh ada di NAS. Verifikasi memakai
#   `gpg --list-packets --list-only` yang tidak butuh kunci privat.
# ============================================================
set -e

HOST="${MYSQL_HOST:-db}"
ROOT_PW="${MYSQL_ROOT_PASSWORD:?MYSQL_ROOT_PASSWORD wajib}"
RETENTION="${BACKUP_RETENTION_DAYS:-30}"
OUT_DIR="/backups"
STAMP="$(date +%Y%m%d_%H%M%S)"
GPG_RECIPIENT="${BACKUP_GPG_RECIPIENT:-}"
GPG_HOMEDIR="${BACKUP_GPG_HOMEDIR:-}"

mkdir -p "$OUT_DIR"
chmod 700 "$OUT_DIR" 2>/dev/null || true

# Argumen --homedir hanya bila di-set (kalau kosong, pakai default gpg).
gpg_run() {
  if [ -n "$GPG_HOMEDIR" ]; then
    gpg --batch --no-tty --no-permission-warning --homedir "$GPG_HOMEDIR" "$@"
  else
    gpg --batch --no-tty --no-permission-warning "$@"
  fi
}

# 1. Dump semua database (kecuali sistem MySQL)
DUMPED=""
for DB in $(mysql -h "$HOST" -uroot -p"$ROOT_PW" -N -e "SHOW DATABASES" 2>/dev/null \
  | grep -vE '^(information_schema|performance_schema|mysql|sys)$'); do
  BASE="${OUT_DIR}/bpf_${DB}_${STAMP}.sql.gz"
  mysqldump -h "$HOST" -uroot -p"$ROOT_PW" \
    --single-transaction --routines --triggers --skip-lock-tables \
    "$DB" > "${OUT_DIR}/bpf_${DB}_${STAMP}.sql" 2>/dev/null
  gzip -f "${OUT_DIR}/bpf_${DB}_${STAMP}.sql"
  chmod 600 "$BASE" 2>/dev/null || true

  if [ -n "$GPG_RECIPIENT" ]; then
    # Enkripsi ke file .gpg baru. Bila gagal: plaintext DIPERTAHANKAN
    # (jangan pernah menghapus satu-satunya salinan) dan backup dianggap gagal.
    if ! gpg_run --yes --trust-model always --recipient "$GPG_RECIPIENT" \
         --output "${BASE}.gpg" --encrypt "$BASE"; then
      echo "[backup] GAGAL enkripsi ${BASE} — plaintext dipertahankan"
      exit 1
    fi
    if ! gpg_run --list-packets --list-only "${BASE}.gpg" >/dev/null 2>&1; then
      echo "[backup] GAGAL verifikasi paket GPG ${BASE}.gpg — plaintext dipertahankan"
      exit 1
    fi
    chmod 600 "${BASE}.gpg"
    rm -f "$BASE"
  fi

  DUMPED="${DUMPED}${DB} "
done

# 2. Retensi — hapus backup lebih lama dari N hari (plaintext maupun .gpg)
find "$OUT_DIR" -name 'bpf_*.sql.gz*' -mtime "+${RETENTION}" -delete 2>/dev/null || true

# 3. Status untuk monitoring
{
  echo "last_backup: $(date -Iseconds)"
  echo "databases: ${DUMPED:-<none>}"
  echo "encryption: ${GPG_RECIPIENT:-none}"
  echo "file_count: $(find "$OUT_DIR" -name 'bpf_*.sql.gz*' | wc -l)"
  echo "oldest: $(find "$OUT_DIR" -name 'bpf_*.sql.gz*' -printf '%T+ %f\n' 2>/dev/null | sort | head -1)"
} > "$OUT_DIR/last-backup.txt"

echo "[backup] OK $(date -Iseconds) — DB: ${DUMPED:-none} — encryption: ${GPG_RECIPIENT:-none}"

# 4. Verifikasi integritas + freshness (v2.49.2 audit fix)
#    - Uji gzip -t tiap file dump HARI INI (ketahuan korup di hari yang sama,
#      bukan saat restore butuh di t+30 hari)
#    - Heartbeat/alert Uptime Kuma bila BACKUP_KUMA_HEARTBEAT/KUMA_ALERT_URL di-set
if [ -x /usr/local/bin/backup-freshness-check.sh ]; then
  if ! /usr/local/bin/backup-freshness-check.sh; then
    echo "[backup] FRESHNESS CHECK GAGAL — lihat output di atas"
    exit 1
  fi
fi
