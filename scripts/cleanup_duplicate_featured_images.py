#!/usr/bin/env python3
"""Hapus gambar featured yang juga ditulis ulang di awal konten artikel.

Scraper lama menyimpan gambar sumber dua kali: sebagai *featured image*
dan sebagai blok gambar pertama di konten. Tema yang menampilkan featured
image (Newsup dan turunannya) menampilkan gambar yang sama dua kali.

Skrip ini:
- default **dry-run** (hanya melaporkan, tidak mengubah apa pun);
- hanya menghapus blok gambar pertama bila gambarnya sama dengan featured;
- menyimpan cadangan konten lama sebelum menulis (mode ``--apply``);
- idempoten, jadi aman dijalankan berulang.

Contoh:
    # lihat berapa yang akan dibersihkan (tanpa menulis)
    python3 scripts/cleanup_duplicate_featured_images.py --site "BPF Bandung"

    # uji satu artikel dulu
    python3 scripts/cleanup_duplicate_featured_images.py \\
        --site "BPF Bandung" --post-id 31457 --apply

    # bersihkan semua situs
    python3 scripts/cleanup_duplicate_featured_images.py --apply
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.news_scraper import DATA_DIR, WP_SITES_FILE  # noqa: E402
from modules.news_scraper.duplicate_image import (  # noqa: E402
    strip_duplicate_featured_image,
)
from modules.news_scraper.wp_client import WpClient  # noqa: E402

#: Halaman kecil supaya respons tidak terlalu berat (host pernah membalas 507).
_PER_PAGE = 50
#: Hanya field yang dipakai — memangkas ukuran respons daftar post.
_LIST_FIELDS = 'id,title,content,featured_media,link,_embedded'
#: Kode yang biasanya sementara: batas laju host atau penyimpanan sesaat.
_RETRY_STATUS = {429, 500, 502, 503, 504, 507}


def _load_sites(path: str) -> dict:
    with open(path, encoding='utf-8') as handle:
        sites = json.load(handle)
    return sites if isinstance(sites, dict) else {}


def _embedded_featured_url(post: dict) -> str:
    """URL featured image dari ``_embed=wp:featuredmedia`` (tanpa request tambahan)."""
    embedded = (post.get('_embedded') or {}).get('wp:featuredmedia') or []
    if embedded and isinstance(embedded[0], dict):
        return embedded[0].get('source_url', '') or ''
    return ''


def _media_url(client: WpClient, nonce: str, media_id: int) -> str:
    """Cadangan bila WordPress tidak mengirim featured media di ``_embedded``."""
    resp = _with_retry(
        lambda: client.request(
            'GET',
            f'{client.wp_url}/wp-json/wp/v2/media/{media_id}',
            nonce,
            params={'_fields': 'source_url'},
        ),
        f'media {media_id}',
    )
    if not resp.ok:
        return ''
    return (resp.json() or {}).get('source_url', '') or ''


def _with_retry(call, what: str, attempts: int = 4, delay: float = 3.0):
    """Jalankan ``call`` dan ulangi bila host membalas 5xx/429 sesaat.

    Hosting Surabaya pernah membalas HTTP 507 saat daftar post sedang berat;
    percobaan berikutnya berhasil. Tanpa retry, satu gangguan sesaat
    menghentikan seluruh pembersihan.
    """
    resp = None
    for attempt in range(1, attempts + 1):
        try:
            resp = call()
        except Exception as exc:  # timeout/koneksi putus
            if attempt == attempts:
                raise
            print(f'  [ULANG] {what}: {str(exc)[:100]} '
                  f'(percobaan {attempt}/{attempts})')
            time.sleep(delay * attempt)
            continue
        if resp.ok or resp.status_code not in _RETRY_STATUS:
            return resp
        if attempt == attempts:
            return resp
        print(f'  [ULANG] {what}: HTTP {resp.status_code} '
              f'(percobaan {attempt}/{attempts})')
        time.sleep(delay * attempt)
    return resp


def _iter_posts(client: WpClient, nonce: str, post_id: int | None,
                delay: float = 0.0):
    if post_id:
        resp = client.request(
            'GET',
            f'{client.wp_url}/wp-json/wp/v2/posts/{post_id}',
            nonce,
            params={'context': 'edit', '_embed': 'wp:featuredmedia'},
        )
        if resp.ok:
            yield resp.json()
        else:
            print(f'  [GAGAL] post {post_id}: HTTP {resp.status_code}')
        return

    page = 1
    while True:
        resp = _with_retry(
            lambda: client.get_posts(nonce, params={
                'context': 'edit',
                'status': 'publish',
                'per_page': _PER_PAGE,
                'page': page,
                '_embed': 'wp:featuredmedia',
                '_fields': _LIST_FIELDS,
            }),
            f'daftar post halaman {page}',
        )
        if not resp.ok:
            # Halaman melewati jumlah halaman = akhir daftar, bukan error.
            if resp.status_code == 400:
                break
            print(f'  [GAGAL] daftar post halaman {page}: HTTP {resp.status_code}')
            break
        posts = resp.json() or []
        if not posts:
            break
        yield from posts
        page += 1
        if delay:
            # Jeda antar halaman supaya host tidak membalas 429/5xx karena
            # terlalu banyak permintaan beruntun.
            time.sleep(delay)


def _in_range(post_id: int, min_id: int | None, max_id: int | None) -> bool:
    """True bila ``post_id`` termasuk rentang yang diminta.

    Dipakai untuk membagi pembersihan besar menjadi beberapa putaran tanpa
    memproses ulang artikel yang sama.
    """
    if max_id and post_id >= max_id:
        return False
    if min_id and post_id < min_id:
        return False
    return True


def _backup(handle, site: str, post: dict, featured_url: str, old: str, new: str) -> None:
    handle.write(json.dumps({
        'timestamp': datetime.now().isoformat(timespec='seconds'),
        'site': site,
        'post_id': post.get('id'),
        'link': post.get('link'),
        'featured_media': post.get('featured_media'),
        'featured_url': featured_url,
        'old_content': old,
        'new_content': new,
    }, ensure_ascii=False) + '\n')
    handle.flush()


def _process_site(name: str, cfg: dict, args, backup_handle) -> tuple[int, int, int]:
    client = WpClient(cfg.get('wp_url', ''), cfg.get('username', ''),
                      cfg.get('app_password', ''))
    ok, message = client.login()
    if not ok:
        print(f'{name}: login gagal — {message}')
        return 0, 0, 1

    scanned = candidates = changed = failed = 0
    for post in _iter_posts(client, message, args.post_id,
                            delay=args.delay):
        scanned += 1
        post_id = post.get('id')
        if post_id and not _in_range(post_id, args.min_id, args.max_id):
            # Sudah diproses pada putaran sebelumnya atau sengaja dilewati
            # (dikerjakan proses lain).
            continue
        media_id = int(post.get('featured_media') or 0)
        raw = (post.get('content') or {}).get('raw') or ''
        if not (post_id and media_id and raw):
            continue

        try:
            featured_url = (_embedded_featured_url(post)
                            or _media_url(client, message, media_id))
            if not featured_url:
                continue

            new_content, removed = strip_duplicate_featured_image(raw, featured_url)
            if not removed:
                continue

            candidates += 1
            title = ((post.get('title') or {}).get('raw') or '')[:70]
            if not args.apply:
                print(f'  [DRY] {name} | post={post_id} | {title}')
            else:
                _backup(backup_handle, name, post, featured_url, raw, new_content)
                resp = _with_retry(
                    lambda: client.update_post(
                        post_id, {'content': new_content}, message),
                    f'perbarui post {post_id}',
                )
                if resp.ok:
                    changed += 1
                    print(f'  [OK]  {name} | post={post_id} | {title}')
                else:
                    failed += 1
                    print(f'  [GAGAL] {name} | post={post_id} | HTTP {resp.status_code}')
                time.sleep(args.delay)
        except Exception as exc:
            # Satu artikel bermasalah (mis. DNS/timeout) tidak boleh
            # menghentikan pembersihan ribuan artikel lain.
            failed += 1
            print(f'  [LEWATI] {name} | post={post_id} | {str(exc)[:100]}')
            continue

        if args.limit and candidates >= args.limit:
            break

    print(f'{name}: dipindai={scanned} kandidat={candidates} '
          f'diubah={changed} gagal={failed}')
    return scanned, candidates, failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--site', action='append', default=[],
                        help='nama situs di wp_sites.json (boleh diulang; default semua)')
    parser.add_argument('--post-id', type=int, default=None,
                        help='hanya satu post (untuk uji coba)')
    parser.add_argument('--limit', type=int, default=0,
                        help='maksimal kandidat yang diubah per situs (0 = semua)')
    parser.add_argument('--max-id', type=int, default=None,
                        help='lanjutkan dari artikel lama: lewati post dengan id >= nilai ini')
    parser.add_argument('--min-id', type=int, default=None,
                        help='batasi ke artikel lama: lewati post dengan id < nilai ini')
    parser.add_argument('--delay', type=float, default=0.5,
                        help='jeda detik antar halaman dan antar tulis (default 0,5)')
    parser.add_argument('--apply', action='store_true',
                        help='tulis perubahan (default hanya dry-run)')
    parser.add_argument('--data-file', default=WP_SITES_FILE,
                        help='path wp_sites.json')
    parser.add_argument('--backup-dir', default=os.path.join(DATA_DIR, 'backups'),
                        help='folder cadangan konten lama saat --apply')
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
        backup_path = os.path.join(
            args.backup_dir, f'cleanup-{stamp}-{os.getpid()}.jsonl')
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
