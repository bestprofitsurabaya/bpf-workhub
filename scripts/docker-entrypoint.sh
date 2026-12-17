#!/bin/sh
# Entrypoint container BPF WorkHub (v2.150.0 — hardening non-root).
# - Sebagai root: siapkan kepemilikan folder tulis (termasuk bind mount),
#   nyalakan cron (hanya mode "server"), lalu turunkan hak ke appuser (uid 1000).
# - Staging meng-override command menjadi gunicorn langsung → berjalan sebagai
#   appuser tanpa cron.
set -e

run_as_app() {
    exec setpriv --reuid=appuser --regid=appuser --clear-groups "$@"
}

if [ "$(id -u)" = "0" ]; then
    # Folder tulis yang mungkin bind mount milik root (best-effort; mount :ro
    # akan gagal dan diabaikan). Isi folder juga di-chown karena file lama
    # dari container root (mis. JSON news_scraper, cache CCTV, berkas transcoder)
    # harus bisa ditimpa/dihapus appuser.
    [ -e /app/data ] && chown appuser:appuser /app/data 2>/dev/null || true
    for d in \
        /app/uploads \
        /app/data/cctv \
        /app/data/transcoder \
        /app/data/subsidy_attest \
        /app/data/apk \
        /app/data/news_scraper \
        /app/data/backups \
        /app/subsidy_gate; do
        if [ -d "$d" ]; then
            if [ -n "$(find "$d" \( ! -user appuser -o ! -group appuser \) -print -quit 2>/dev/null)" ]; then
                chown -R appuser:appuser "$d" 2>/dev/null || true
            fi
        fi
    done

    if [ "$1" = "server" ] || [ $# -eq 0 ]; then
        service cron start || true
        run_as_app gunicorn --worker-class gevent -w 1 \
            --bind 0.0.0.0:5000 --timeout 300 --graceful-timeout 60 \
            --access-logfile /dev/null --error-logfile - --capture-output \
            app:app
    fi
    run_as_app "$@"
fi
exec "$@"
