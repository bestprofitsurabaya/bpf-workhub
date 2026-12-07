#!/usr/bin/env python3
"""Auto-scrape newsmaker.id + upload ke semua site WordPress aktif.

Dipanggil oleh cron container tiap jam 06,10,14,18 WIB (lihat Dockerfile).
Log: /app/data/news_scraper/auto_scrape.log.

v2.45.1: pre-filter duplikat kini memakai _fetch_all_posts (paginasi PINUH,
sinkron dengan perbaikan routes.py) — dulu hanya 1.000 post terbaru sehingga
artikel lama di-upload ulang sebagai duplikat. Ditambah dedup intra-batch.

v2.45.2: FILTER USIA ARTIKEL — hanya artikel maksimal AUTO_SCRAPE_MAX_AGE_DAYS
hari (default 1) yang di-upload, agar auto-scrape yang lama mati tidak
mengejar backlog dan menumpuk artikel backdate di site (insiden 28 Sep:
278 artikel lama ter-upload sekaligus). Mode --dry-run menampilkan apa yang
AKAN di-upload tanpa menulis apa pun ke WordPress.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from html import escape as html_escape, unescape as html_unescape

sys.path.insert(0, '/app')

from modules.news_scraper.scraper_engine import scrape_newsmaker, fetch_article_content
from modules.news_scraper.wp_client import WpClient
from modules.news_scraper.seo_optimizer import (
    rewrite_content, build_article_html, seo_analyze,
    apply_backlinks, auto_internal_links, normalize_title, wp_block,
    sanitize_meta_text,
)
from modules.news_scraper.routes import (
    _fetch_all_posts, _build_excerpt, _focus_keyword_from_title,
    _apply_rank_math_meta,
)
from modules.news_scraper import WP_SITES_FILE, BACKLINKS_FILE, DEFAULT_AUTHORITY_SITES, DEFAULT_KEYWORD_MAPPING
from modules.news_scraper.scraper_logger import get_logger

_sl = get_logger()


def load_json(p, d):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return d


def build_rank_math_meta(title, content):
    """Meta Rank Math untuk artikel baru: fokus keyword + description.

    Fokus keyword diturunkan dari judul; description dari ringkasan artikel
    dan dipotong <= 155 karakter agar tidak terpotong di tengah kalimat
    pada hasil pencarian. Bila Rank Math tidak aktif, pemanggil menghapus
    ``meta`` dari payload (fallback 400 ``rest_invalid_param``).
    """
    meta = {}
    focus = _focus_keyword_from_title(title)
    if focus:
        meta['rank_math_focus_keyword'] = focus
    desc = _build_excerpt(sanitize_meta_text(content), 155)
    if desc:
        meta['rank_math_description'] = desc
    return meta


def internal_link_candidates(posts):
    """Ubah post WordPress menjadi kandidat tautan internal.

    Input dari REST API memakai ``title.rendered`` (bisa mengandung entitas
    HTML); output memakai ``title`` polos + ``link`` sesuai kontrak
    :func:`auto_internal_links`.
    """
    candidates = []
    for post in posts or []:
        raw = (post.get('title') or {}).get('rendered') or ''
        title = html_unescape(re.sub(r'<[^>]+>', '', raw)).strip()
        link = (post.get('link') or '').strip()
        if title and link:
            candidates.append({'title': title, 'link': link})
    return candidates


def filter_recent(articles, max_age_days, now=None):
    """Buang artikel lebih tua dari max_age_days hari (anti-backdate backlog).

    Usia dihitung dari publish_date artikel (YYYY-MM-DD). Artikel tanpa
    tanggal yang bisa dibaca DIPERTAHANKAN (tidak mungkin dibuktikan lama).
    Return (kept, stats) dgn stats = {old, nodate, newest_skipped}.
    """
    now = now or datetime.now()
    cutoff = (now - timedelta(days=max_age_days)).date()
    kept, stats = [], {'old': 0, 'nodate': 0, 'newest_skipped': ''}
    for a in articles:
        raw = (a.get('publish_date') or '').strip()
        try:
            d = datetime.strptime(raw[:10], '%Y-%m-%d').date()
        except ValueError:
            stats['nodate'] += 1
            kept.append(a)
            continue
        if d >= cutoff:
            kept.append(a)
        else:
            stats['old'] += 1
            stats['newest_skipped'] = max(stats['newest_skipped'], raw)
    return kept, stats


def attach_source_image(client, nonce, article, title):
    """Unggah foto milik berita sumber sebagai featured image.

    Foto diambil dari ``article['image_url']`` (og:image halaman sumber),
    jadi yang tampil di kartu/artikel adalah gambar berita aslinya — bukan
    stok atau logo. Mengembalikan ``media_id``; ``0`` bila artikel tidak
    punya gambar atau unggahan gagal (alur tetap jalan).

    Gambar **tidak** disisipkan ke konten. Tema yang menampilkan featured
    image (Newsup dan turunannya) akan menampilkan gambar yang sama dua kali
    bila blok gambar juga ditulis di badan artikel.
    """
    url = (article.get('image_url') or '').strip()
    if not url:
        return 0

    media = client.upload_image(url, nonce)
    if not media:
        _sl.log('WARNING', 'AUTO', f'Gambar sumber gagal diunggah: {url[:100]}')
        return 0

    media_id = int(media.get('id') or 0)
    if not media_id:
        return 0

    # Alt text = judul artikel (SEO gambar + aksesibilitas pembaca layar).
    try:
        client.request('POST', f'{client.wp_url}/wp-json/wp/v2/media/{media_id}',
                       nonce, json={'alt_text': title})
    except Exception:
        _sl.log('WARNING', 'AUTO', f'Alt text gagal disetel untuk media {media_id}')

    return media_id


def source_backlink(article):
    """Paragraf "Sumber asli" ke halaman asal berita (E-E-A-T + atribusi)."""
    link = (article.get('link') or '').strip()
    if not link:
        return ''
    name = (article.get('source') or 'sumber asli').replace('_', ' ')
    return wp_block(
        '<p style="margin-top:20px;padding:12px;background:#f0f9ff;border:1px solid #bae6fd;'
        'border-radius:8px;font-size:13px;color:#0369a1;">📰 Sumber asli: '
        f'<a href="{html_escape(link, quote=True)}" target="_blank" rel="nofollow noopener" '
        f'style="color:#0284c7;font-weight:600;">{html_escape(name)}</a></p>'
    )


def site_summary(site_name, new, upd, err, img_skipped=0):
    """Ringkasan per-site; kegagalan gambar tidak boleh tampak seperti 0 error."""
    extra = f', {img_skipped} gambar dilewati' if img_skipped else ''
    return f'{site_name}: {new} new, {upd} update, {err} errors{extra}'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--max-age-days', type=float, default=None,
                    help='Usia maks artikel (hari); override AUTO_SCRAPE_MAX_AGE_DAYS')
    ap.add_argument('--dry-run', action='store_true',
                    help='Jangan menulis apa pun ke WordPress — laporan saja')
    args = ap.parse_args()

    max_age_days = args.max_age_days
    if max_age_days is None:
        try:
            max_age_days = float(os.environ.get('AUTO_SCRAPE_MAX_AGE_DAYS', '1'))
        except ValueError:
            max_age_days = 1.0
    dry_run = args.dry_run
    if dry_run:
        _sl.log('INFO', 'AUTO', 'DRY-RUN: tidak ada tulisan ke WordPress')
    # 1. Scrape
    _sl.log('INFO', 'AUTO', 'Auto-scrape started')
    articles = scrape_newsmaker(pages=1)
    _sl.log('INFO', 'AUTO', f'Found {len(articles)} articles')

    # 2. Fetch content
    for a in articles:
        fetch_article_content(a)
        time.sleep(0.3)

    ready = [a for a in articles if a.get('content') and a['content'] != 'Content not found']
    _sl.log('INFO', 'AUTO', f'{len(ready)} articles with content ready')

    # 2b. Dedup intra-batch: judul sama dalam satu batch hanya diproses 1x.
    seen_norm = set()
    deduped = []
    for a in ready:
        nt = normalize_title(a.get('title', ''))
        if nt and nt in seen_norm:
            continue
        if nt:
            seen_norm.add(nt)
        deduped.append(a)
    if len(deduped) != len(ready):
        _sl.log('INFO', 'AUTO', f'Dedup intra-batch: {len(ready)} -> {len(deduped)}')
    ready = deduped

    # 2c. Filter usia: buang backlog lama (anti tumpukan backdate).
    ready, age_stats = filter_recent(ready, max_age_days)
    _sl.log('INFO', 'AUTO',
            f"Filter usia (maks {max_age_days} hari): {age_stats['old']} artikel lama di-skip "
            f"(terlama {age_stats['newest_skipped'] or 'n/a'}), "
            f"{age_stats['nodate']} tanpa tanggal, sisa {len(ready)}")

    if not ready:
        _sl.log('WARNING', 'AUTO', 'No articles with content — aborting')
        print('No articles ready', flush=True)
        return

    # 3. Load sites
    sites = load_json(WP_SITES_FILE, {})
    bl = load_json(BACKLINKS_FILE, {})
    auth = bl.get('authority_sites', DEFAULT_AUTHORITY_SITES)
    km = bl.get('keyword_mapping', DEFAULT_KEYWORD_MAPPING)

    # Upload to each active site
    total_new = total_upd = total_err = total_img_skipped = 0

    for site_name, site_data in sites.items():
        if site_data.get('username') in ('PENDING', '', None):
            continue
        if site_data.get('app_password') in ('PENDING', '', None):
            continue

        print(f'Uploading to {site_name}...', flush=True)
        fallback = None
        bu = (site_data.get('basic_username') or '').strip()
        bp = (site_data.get('basic_password') or '').strip()
        if bu and bp:
            fallback = (bu, bp)

        client = WpClient(site_data['wp_url'], site_data['username'], site_data['app_password'],
                          fallback_auth=fallback)
        ok, msg = client.login()
        if not ok:
            _sl.log('ERROR', 'AUTO', f'{site_name} login failed: {msg}')
            continue

        # Fetch existing posts — paginasi PINUH (bukan cuma 1000 terbaru).
        # Kegagalan dicatat; tanpa daftar existing yang andal upload berhenti
        # (dulu: diam-diam lanjut dan membuat duplikat).
        try:
            existing_posts, complete = _fetch_all_posts(client, msg)
        except Exception as e:
            _sl.log('ERROR', 'AUTO', f'{site_name} gagal ambil existing posts: {str(e)[:200]} — skip site')
            continue
        existing = {}
        for p in existing_posts:
            nt = normalize_title(p.get('title', {}).get('rendered', ''))
            if nt:
                existing[nt] = p.get('id')
        link_candidates = internal_link_candidates(existing_posts)
        if not complete:
            _sl.log('WARNING', 'AUTO',
                    f'{site_name}: paginasi existing TIDAK lengkap '
                    f'({len(existing)} post terindeks) — lanjut dgn indeks parsial')

        # Pre-filter: only process articles NOT on WP
        new_arts = [a for a in ready if normalize_title(a.get('title', '')) not in existing]
        print(f'  {len(new_arts)} new articles (skipped {len(ready) - len(new_arts)} already on WP)', flush=True)

        if dry_run:
            print(f'  [DRY-RUN] {site_name}: {len(new_arts)} akan di-upload, 0 ditulis', flush=True)
            _sl.log('INFO', 'AUTO',
                    f'{site_name} (dry-run): {len(new_arts)} akan di-upload, '
                    f'{len(ready) - len(new_arts)} sudah ada')
            continue

        site_new = site_upd = site_err = site_img_skipped = 0
        for art in new_arts:
            title = art.get('title', '')
            content = rewrite_content(art.get('content', ''), title)
            pd = art.get('publish_date', time.strftime('%Y-%m-%d'))
            pt = art.get('publish_time', '') or '08:00'
            html = build_article_html(title, content, art, pd, pt)
            a = seo_analyze(html, title)
            html, _ = apply_backlinks(html, title, auth, km, 3)
            if link_candidates:
                html, _ = auto_internal_links(html, link_candidates, title, max_links=2)

            # Foto + atribusi sumber: kartu berita butuh gambar, dan Google
            # News/Discover hanya menampilkan artikel yang punya gambar.
            # Gambar hanya dipasang sebagai featured image — tidak ditulis
            # ulang di konten agar tema tidak menampilkannya dua kali.
            featured_media_id = attach_source_image(client, msg, art, title)
            if (art.get('image_url') or '').strip() and not featured_media_id:
                site_img_skipped += 1
            backlink_html = source_backlink(art)
            if backlink_html:
                html = html.rstrip() + '\n\n' + backlink_html

            tags = [t.strip().capitalize() for t in 'newsmaker.id,Market,Financial News'.split(',') if t.strip()]
            tw = [w.capitalize() for w in title.lower().split()
                  if w not in {'dan', 'di', 'ke', 'dari', 'yang', 'untuk', 'dengan', 'ini', 'itu'} and len(w) > 3]
            all_tags = list(set(tags + tw[:5]))
            tids = []
            for tn in all_tags:
                try:
                    tid = client.get_or_create_tag(tn, msg)
                    if tid:
                        tids.append(tid)
                except Exception:
                    pass

            nt = normalize_title(title)
            is_dup = nt in existing
            pid = existing.get(nt)
            rm_meta = build_rank_math_meta(title, content)

            try:
                post_data = {'title': title, 'content': html,
                             # Excerpt polos utk meta description Rank Math (sinkron routes.py).
                             'excerpt': _build_excerpt(content),
                             'status': 'publish',
                             'date': f'{pd}T{pt}:00', 'tags': tids,
                             'featured_media': featured_media_id}
                if rm_meta:
                    post_data['meta'] = rm_meta

                if len(html.encode('utf-8')) > 120 * 1024:
                    se = html.rfind('<!-- BPF CTA Widget -->')
                    if se > 0:
                        html = html[:se]
                    html = html[:120 * 1024].rsplit(chr(10), 1)[0] + chr(10) + '</article>'
                    post_data['content'] = html

                if is_dup and pid:
                    update_data = {'content': html, 'tags': tids}
                    if rm_meta:
                        update_data['meta'] = rm_meta
                    r = client.update_post(pid, update_data, msg)
                    if r.status_code == 400 and rm_meta \
                            and 'rest_invalid_param' in (getattr(r, 'text', '') or ''):
                        # Rank Math nonaktif/versi lama → ulangi tanpa meta.
                        update_data.pop('meta', None)
                        r = client.update_post(pid, update_data, msg)
                    if r.status_code == 200:
                        site_upd += 1
                        if rm_meta:
                            _apply_rank_math_meta(client, msg, pid, rm_meta)
                    else:
                        site_err += 1
                elif not is_dup:
                    r = client.create_post(post_data, msg)
                    if r.status_code == 400 and post_data.get('meta') \
                            and 'rest_invalid_param' in (getattr(r, 'text', '') or ''):
                        post_data_wo = {k: v for k, v in post_data.items() if k != 'meta'}
                        r = client.create_post(post_data_wo, msg)
                    if r.status_code == 201:
                        site_new += 1
                        # Registrasi post baru → judul sama berikutnya tidak di-create lagi.
                        new_id = r.json().get('id')
                        existing[nt] = new_id
                        if rm_meta:
                            _apply_rank_math_meta(client, msg, new_id, rm_meta)
                    else:
                        site_err += 1
                time.sleep(0.3)
            except Exception:
                site_err += 1

        total_new += site_new
        total_upd += site_upd
        total_err += site_err
        total_img_skipped += site_img_skipped
        line = site_summary(site_name, site_new, site_upd, site_err, site_img_skipped)
        _sl.log('INFO', 'AUTO', line)
        print(f'  {line}', flush=True)

    done_msg = f'Auto-scrape done: {total_new} new, {total_upd} update, {total_err} errors'
    if total_img_skipped:
        done_msg += f', {total_img_skipped} gambar dilewati'
    if dry_run:
        done_msg += ' (DRY-RUN — tidak ada yang ditulis)'
    _sl.log('INFO', 'AUTO', done_msg)
    print('DONE: ' + done_msg.split(': ', 1)[-1] +
          (' (DRY-RUN)' if dry_run else ''), flush=True)


if __name__ == '__main__':
    main()
