#!/usr/bin/env python3
"""Optimasi artikel yang sudah terbit: meta Rank Math + tautan internal.

Yang dilakukan (tanpa mengubah struktur blok Gutenberg):
- mengisi ``rank_math_focus_keyword`` dari judul;
- mengisi ``rank_math_description`` dari ringkasan artikel (<= 155 karakter);
- menambahkan 2 tautan kontekstual ke artikel lain di situs yang sama.

Default **dry-run** (hanya melaporkan). Mode ``--apply`` menyimpan cadangan
konten & meta lama ke berkas JSONL sebelum menulis. Idempoten: artikel yang
sudah rapi tidak diubah lagi.

Contoh:
    # lihat rencana untuk 100 artikel terbaru di Bandung
    python3 scripts/optimize_existing_posts.py --site "BPF Bandung"

    # uji satu artikel
    python3 scripts/optimize_existing_posts.py \\
        --site "BPF Bandung" --post-id 31457 --apply

    # semua artikel terbit di Surabaya
    python3 scripts/optimize_existing_posts.py --site "BPF Surabaya" --limit 0 --apply
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from html import unescape as html_unescape

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.news_scraper import DATA_DIR, WP_SITES_FILE  # noqa: E402
from modules.news_scraper.routes import (  # noqa: E402
    _apply_rank_math_meta,
    _build_excerpt,
    _fetch_all_posts,
    _focus_keyword_from_title,
)
from modules.news_scraper.seo_optimizer import (  # noqa: E402
    auto_internal_links,
    sanitize_meta_text,
)
from modules.news_scraper.wp_client import WpClient  # noqa: E402
from scripts.auto_scrape import internal_link_candidates  # noqa: E402

_PER_PAGE = 100


def _load_sites(path: str) -> dict:
    with open(path, encoding='utf-8') as handle:
        sites = json.load(handle)
    return sites if isinstance(sites, dict) else {}


def _plain_text(html: str) -> str:
    text = re.sub(r'<[^>]+>', ' ', html or '')
    return html_unescape(re.sub(r'\s+', ' ', text)).strip()


def _post_title(post: dict) -> str:
    raw = post.get('title') or {}
    if isinstance(raw, dict):
        raw = raw.get('raw') or raw.get('rendered') or ''
    return html_unescape(re.sub(r'<[^>]+>', '', str(raw or ''))).strip()


def _iter_targets(client: WpClient, nonce: str, args):
    """Post yang akan diperiksa: satu post, atau halaman demi halaman."""
    if args.post_id:
        resp = client.request(
            'GET', f'{client.wp_url}/wp-json/wp/v2/posts/{args.post_id}',
            nonce, params={'context': 'edit'},
        )
        if resp.ok:
            yield resp.json()
        else:
            print(f'  [GAGAL] post {args.post_id}: HTTP {resp.status_code}')
        return

    page = 1
    fetched = 0
    params = {
        'context': 'edit',
        'status': 'publish',
        'per_page': _PER_PAGE,
        'page': page,
        'orderby': 'date',
        'order': 'desc',
    }
    if args.days:
        params['after'] = (datetime.now() - timedelta(days=args.days)).isoformat()
    while True:
        params['page'] = page
        resp = client.get_posts(nonce, params=params)
        if not resp.ok:
            if resp.status_code == 400:
                break  # halaman melewati jumlah halaman
            print(f'  [GAGAL] daftar post halaman {page}: HTTP {resp.status_code}')
            break
        posts = resp.json() or []
        if not posts:
            break
        for post in posts:
            yield post
            fetched += 1
            if args.limit and fetched >= args.limit:
                return
        page += 1


def _body_text(raw_html: str) -> str:
    """Teks badan artikel saja — tanpa header, CTA, disclaimer, daftar isi."""
    paragraphs = re.findall(r'<p\b([^>]*)>(.*?)</p>', raw_html or '', re.I | re.S)
    marked = [inner for attrs, inner in paragraphs if 'bpf-body' in attrs.lower()]
    if marked:
        return _plain_text(' '.join(marked))

    skip = ('beranda', 'sumber asli', 'mulai trading', 'daftar isi',
            'disclaimer', 'artikel ini dikutip', '📅')
    kept = []
    for _attrs, inner in paragraphs:
        text = _plain_text(inner)
        if not text or any(marker in text.lower() for marker in skip):
            continue
        kept.append(text)
    return ' '.join(kept)


def _desired_meta(title: str, raw_content: str, excerpt: str = '') -> dict:
    meta = {}
    focus = _focus_keyword_from_title(title)
    if focus:
        meta['rank_math_focus_keyword'] = focus
    # Excerpt lama sudah berisi ringkasan badan artikel; pakai itu dulu agar
    # meta description tidak menyalin breadcrumb/judul/tanggal dari header.
    source = (excerpt or '').strip() or _body_text(raw_content)
    desc = _build_excerpt(sanitize_meta_text(source), 155)
    if desc:
        meta['rank_math_description'] = desc
    return meta


def _backup(handle, site: str, post: dict, payload: dict, old_meta: dict) -> None:
    handle.write(json.dumps({
        'timestamp': datetime.now().isoformat(timespec='seconds'),
        'site': site,
        'post_id': post.get('id'),
        'link': post.get('link'),
        'old_meta': old_meta,
        'payload': payload,
        'old_content': (post.get('content') or {}).get('raw') or '',
    }, ensure_ascii=False) + '\n')
    handle.flush()


def _process_site(name: str, cfg: dict, args, backup_handle) -> tuple[int, int, int]:
    client = WpClient(cfg.get('wp_url', ''), cfg.get('username', ''),
                      cfg.get('app_password', ''))
    ok, message = client.login()
    if not ok:
        print(f'{name}: login gagal — {message}')
        return 0, 0, 1

    # Kandidat tautan internal: seluruh judul + URL di situs yang sama.
    try:
        all_posts, complete = _fetch_all_posts(client, message, max_pages=200)
    except Exception as exc:
        print(f'{name}: gagal mengambil daftar artikel — {str(exc)[:120]}')
        return 0, 0, 1
    candidates = internal_link_candidates(all_posts)
    if not complete:
        print(f'{name}: peringatan — daftar artikel tidak lengkap '
              f'({len(candidates)} kandidat)')

    scanned = meta_changed = link_changed = failed = 0
    for post in _iter_targets(client, message, args):
        scanned += 1
        post_id = post.get('id')
        raw = (post.get('content') or {}).get('raw') or ''
        title = _post_title(post)
        if not (post_id and raw and title):
            continue

        old_meta = post.get('meta') or {}
        excerpt = ((post.get('excerpt') or {}).get('raw') or '')
        desired_meta = _desired_meta(title, raw, excerpt)
        # Hanya kirim field yang belum sama.
        new_meta = {
            key: value for key, value in desired_meta.items()
            if old_meta.get(key) != value
        }

        new_content, inserted = auto_internal_links(
            raw, candidates, title, max_links=2
        )
        if not inserted:
            new_content = raw

        if not new_meta and not inserted:
            continue

        label = []
        if new_meta:
            label.append('meta=' + ','.join(sorted(new_meta)))
        if inserted:
            label.append(f'tautan={len(inserted)}')
        if not args.apply:
            print(f'  [DRY] {name} | post={post_id} | {title[:60]} | {" ".join(label)}')
            meta_changed += bool(new_meta)
            link_changed += bool(inserted)
            continue

        payload = {}
        if new_meta:
            payload['meta'] = new_meta
        if inserted:
            payload['content'] = new_content
        _backup(backup_handle, name, post, payload, old_meta)

        # Meta Rank Math ditulis lewat endpoint plugin; REST post meta tidak
        # mengekspos rank_math_* sehingga payload 'meta' akan diabaikan.
        meta_ok = True
        if new_meta:
            meta_ok = _apply_rank_math_meta(client, message, post_id, new_meta)
            if not meta_ok:
                # Situs tanpa Rank Math (mis. Bandung): tema memakai excerpt
                # sebagai meta description. Simpan versi ringkasnya.
                excerpt_value = new_meta.get('rank_math_description', '')
                if excerpt_value:
                    resp_exc = client.update_post(
                        post_id, {'excerpt': excerpt_value}, message
                    )
                    meta_ok = resp_exc.ok
        content_ok = True
        if inserted:
            resp = client.update_post(post_id, {'content': new_content}, message)
            content_ok = resp.ok
        if meta_ok and content_ok:
            meta_changed += bool(new_meta)
            link_changed += bool(inserted)
            print(f'  [OK]  {name} | post={post_id} | {title[:60]} | {" ".join(label)}')
        else:
            failed += 1
            print(f'  [GAGAL] {name} | post={post_id} | '
                  f'meta={"ok" if meta_ok else "gagal"} '
                  f'konten={"ok" if content_ok else "gagal"}')
        time.sleep(0.25)

    print(f'{name}: dipindai={scanned} meta={meta_changed} '
          f'tautan={link_changed} gagal={failed}')
    return scanned, meta_changed + link_changed, failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--site', action='append', default=[],
                        help='nama situs di wp_sites.json (boleh diulang; default semua)')
    parser.add_argument('--post-id', type=int, default=None,
                        help='hanya satu post (untuk uji coba)')
    parser.add_argument('--limit', type=int, default=100,
                        help='maksimal post diperiksa per situs (0 = semua)')
    parser.add_argument('--days', type=int, default=0,
                        help='hanya post N hari terakhir (0 = tanpa batas)')
    parser.add_argument('--apply', action='store_true',
                        help='tulis perubahan (default hanya dry-run)')
    parser.add_argument('--data-file', default=WP_SITES_FILE,
                        help='path wp_sites.json')
    parser.add_argument('--backup-dir', default=os.path.join(DATA_DIR, 'backups'),
                        help='folder cadangan saat --apply')
    args = parser.parse_args()

    if args.post_id and not args.site:
        parser.error('--post-id memerlukan --site agar tidak mengubah situs lain')

    sites = _load_sites(args.data_file)
    selected = args.site or list(sites)
    missing = [name for name in selected if name not in sites]
    if missing:
        print(f'Situs tidak ditemukan: {", ".join(missing)}')
        return 2

    backup_handle = None
    if args.apply:
        os.makedirs(args.backup_dir, exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        backup_path = os.path.join(args.backup_dir, f'optimize-{stamp}.jsonl')
        backup_handle = open(backup_path, 'w', encoding='utf-8')
        print(f'Cadangan: {backup_path}')

    total_failed = 0
    try:
        for name in selected:
            _, _, failed = _process_site(name, sites[name], args, backup_handle)
            total_failed += failed
    finally:
        if backup_handle:
            backup_handle.close()

    if not args.apply:
        print('\nMode dry-run. Tambahkan --apply untuk menulis perubahan.')
    return 1 if total_failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
