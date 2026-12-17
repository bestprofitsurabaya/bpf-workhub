# ============================================================
# Stage 1 — Build SPA Vue 3 (Vite)
# ============================================================
FROM node:24-alpine AS frontend-build
WORKDIR /build
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ============================================================
# Stage 2 — Python runtime (Flask + SocketIO)
# ============================================================
FROM python:3.11-slim
ENV TZ=Asia/Jakarta
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# v2.150.0 (audit BW-12): user non-root untuk proses aplikasi.
# Root hanya dipakai entrypoint sesaat untuk cron + chown mount lalu setpriv.
RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid 1000 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

# Install MySQL client (untuk mysqldump) + cron (untuk auto-cleanup foto OT).
# apt-get upgrade -y: tarik fix keamanan paket OS dari base image (gerbang Trivy
# HIGH/CRITICAL di CI — A.8.8; gagal build bila ada CVE yg sudah punya fix).
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
    default-mysql-client \
    cron \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-ind \
    curl \
    ffmpeg \
    ghostscript \
    qpdf \
    && rm -rf /var/lib/apt/lists/*
# v2.110.0: model tessdata_best (akurat) menggantikan versi fast bawaan
# paket. ind ~7,9 MB, eng ~15 MB; diambil dari tessdata_best GitHub.
RUN curl -fsSL -o /usr/share/tesseract-ocr/5/tessdata/ind.traineddata \
        https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/ind.traineddata \
 && curl -fsSL -o /usr/share/tesseract-ocr/5/tessdata/eng.traineddata \
        https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/eng.traineddata
# v2.47.0: ghostscript + qpdf = mesin kompres PDF (modul PDF Kit, role IT).
# Ghostscript = lossy bertingkat (pdfwrite); qpdf = lossless struktural.
# poppler-utils (pdfinfo/pdfsig/pdftotext) dipakai untuk memeriksa sifat PDF
# & mendeteksi dokumen bertanda tangan sebelum dikompres.

# Setup cron: cleanup foto overtime > 6 bulan + retensi KTP FirstWork (v2.85.0,
# UU PDP: foto KTP dihapus 90 hari setelah keputusan verifikasi, tercatat audit)
COPY scripts/overtime-cleanup.sh /app/scripts/overtime-cleanup.sh
COPY scripts/first_work_ktp_retention.py /app/scripts/first_work_ktp_retention.py
RUN chmod +x /app/scripts/overtime-cleanup.sh && \
    printf '%s\n' \
        'SHELL=/bin/sh' \
        'PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin' \
        '*/30 * * * * appuser /bin/sh /app/scripts/overtime-cleanup.sh >> /var/log/overtime-cleanup.log 2>&1' \
        '10 4 * * * appuser /usr/local/bin/python3 /app/scripts/first_work_ktp_retention.py >> /var/log/first-work-ktp-retention.log 2>&1' \
        > /etc/cron.d/overtime-cleanup && \
    chmod 0644 /etc/cron.d/overtime-cleanup && \
    touch /var/log/overtime-cleanup.log /var/log/first-work-ktp-retention.log && \
    chown appuser:appuser /var/log/overtime-cleanup.log /var/log/first-work-ktp-retention.log

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip setuptools wheel jaraco.context 2>/dev/null || true
COPY . .
# v2.136.0: model Tiny YOLOv3 diunduh saat build + checksum (tidak di-commit).
# v2.145.1: best-effort — bila jaringan build gagal, model dipakai dari
# volume data/cctv/models lewat CCTV_MODEL_PATH (tidak menggagalkan image).
RUN sh modules/cctv/models/fetch.sh || echo "[cctv] model tidak diunduh saat build; pakai CCTV_MODEL_PATH"
COPY static/ /app/static/

# Fonts untuk PDF generator (DejaVuSans)
COPY fonts/ /app/fonts/

# Data directory untuk news_scraper (wp_sites.json, logs, dll)
RUN mkdir -p /app/data/news_scraper

# Auto-scrape cron: scrape + upload tiap jam 6,10,14,18 WIB.
# v2.45.1: wrapper mengekspor PATH dgn /usr/local/bin — python3 image slim
# ada di sana, di luar PATH default cron (auto_scrape.log: 'python3: not found').
#
# v2.45.2: cron DIMATIKAN sementara (batch catch-up 278 artikel backdate
# di-rollback dari BPF Bandung). v2.45.3: DIAKTIFKAN KEMBALI dgn filter usia
# — auto_scrape.py hanya meng-upload artikel maksimal AUTO_SCRAPE_MAX_AGE_DAYS
# hari (default 1, bisa dioverride di baris cron) sehingga backlog lama tidak
# pernah diterjunkan ke site. Mode aman utk uji: --dry-run.
# Nonaktifkan lagi: komentari echo+crontab di bawah lalu rebuild.
RUN chmod +x /app/scripts/auto_scrape.sh /app/scripts/auto_scrape.py && \
    echo '0 6,10,14,18 * * * appuser /usr/bin/env AUTO_SCRAPE_MAX_AGE_DAYS=1 /bin/bash /app/scripts/auto_scrape.sh >> /app/data/news_scraper/auto_scrape.log 2>&1' >> /etc/cron.d/overtime-cleanup && \
    touch /app/data/news_scraper/auto_scrape.log && \
    chown appuser:appuser /app/data/news_scraper/auto_scrape.log

# SPA bundle hasil build Vue (harus paling akhir agar tidak tertimpa COPY static/)
COPY --from=frontend-build /build/dist/ /app/static/app/

# Entrypoint: cron (root) → setpriv appuser → gunicorn.
COPY scripts/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 755 /usr/local/bin/docker-entrypoint.sh
# Kode tetap milik root (read-only bagi appuser); folder tulis di-chown oleh
# entrypoint saat start. Hindari `chown -R /app` — lambat di overlayfs dan
# membuat proses bisa menulis kode aplikasi sendiri. Pastikan seluruh berkas
# & direktori kode dapat dibaca/ditelusuri appuser walau mode sumber 600.
RUN find /app -type d ! -perm -005 -exec chmod a+rx {} + \
    && find /app -type f ! -perm -004 -exec chmod a+r {} +

EXPOSE 5000

# Start cron + Flask app via Gunicorn (production WSGI server), sebagai appuser.
# - Worker gevent (v2.38.0): dibutuhkan flask-socketio async_mode=gevent;
#   eventlet deprecated & dihapus dari worker bawaan gunicorn 26.
# - -w 1: room SocketIO in-memory per-proses; gevent menangani konkurensi
#   via greenlet (bukan multi-proses), jadi 1 worker sudah benar.
# - --timeout 300: request berat (PDF/excel/upload/scraper) butuh waktu lama.
# - access log JSON sudah dicetak app (after_request) — gunicorn access log
#   dimatikan agar tidak dobel; error log tetap ke stdout (docker logs).
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["server"]
