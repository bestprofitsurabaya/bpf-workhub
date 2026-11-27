"""Bersihkan gambar yang tampil dua kali di artikel.

Scraper lama menulis gambar sumber **dua kali**: sebagai *featured image*
dan sebagai blok gambar di awal konten. Tema yang menampilkan featured
image (Newsup dan turunannya) lalu menampilkan gambar yang sama dua kali.

Modul ini hanya menghapus blok gambar **pertama** bila gambarnya sama
dengan featured image. Gambar lain, artikel tanpa featured image, dan
blok dengan lebih dari satu gambar dibiarkan apa adanya.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import urlsplit

_IMG_SRC_RE = re.compile(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', re.I)
_LEADING_FIGURE_RE = re.compile(
    r'^<figure\b[^>]*class=["\'][^"\']*\bwp-block-image\b', re.I
)
_LEADING_IMG_RE = re.compile(r'^<img\b[^>]*>', re.I)
_IMAGE_BLOCK_OPEN = '<!-- wp:image'
_IMAGE_BLOCK_CLOSE = '<!-- /wp:image -->'


def _clean_url(url: str) -> str:
    """URL tanpa spasi, query, dan fragment."""
    value = unescape((url or '').strip())
    if not value:
        return ''
    parts = urlsplit(value)
    if parts.scheme and parts.netloc:
        return f'{parts.scheme}://{parts.netloc}{parts.path}'
    return parts.path


def _file_name(url: str) -> str:
    """Nama berkas tanpa akhiran ukuran WordPress (mis. ``-650x366``)."""
    path = urlsplit(_clean_url(url)).path
    name = path.rsplit('/', 1)[-1]
    return re.sub(r'-\d+x\d+(?=\.[A-Za-z0-9]+$)', '', name).lower()


def _same_image(left: str, right: str) -> bool:
    if not left or not right:
        return False
    if _clean_url(left) == _clean_url(right):
        return True
    return _file_name(left) == _file_name(right)


def _matching_single_image(block: str, featured_url: str) -> bool:
    """True bila blok berisi tepat satu gambar dan gambarnya = featured."""
    sources = _IMG_SRC_RE.findall(block)
    return len(sources) == 1 and _same_image(sources[0], featured_url)


def strip_duplicate_featured_image(content: str, featured_url: str) -> tuple[str, bool]:
    """Hapus blok gambar pertama bila sama dengan ``featured_url``.

    Mengembalikan ``(konten_baru, dihapus)``. Fungsi ini idempoten: konten
    yang sudah bersih dikembalikan tanpa perubahan.
    """
    if not content or not featured_url:
        return content, False

    body = content.lstrip()

    # Bentuk yang ditulis scraper: komentar blok Gutenberg + <figure>.
    if body.startswith(_IMAGE_BLOCK_OPEN):
        open_end = body.find('-->')
        if open_end == -1:
            return content, False
        close_at = body.find(_IMAGE_BLOCK_CLOSE, open_end)
        if close_at == -1:
            return content, False
        block = body[:close_at + len(_IMAGE_BLOCK_CLOSE)]
        if not _matching_single_image(block, featured_url):
            return content, False
        rest = body[close_at + len(_IMAGE_BLOCK_CLOSE):]
        return rest.lstrip('\r\n\t '), True

    # Bentuk lama tanpa komentar blok: <figure class="wp-block-image ...">.
    if _LEADING_FIGURE_RE.match(body):
        close_at = body.find('</figure>')
        if close_at == -1:
            return content, False
        block = body[:close_at + len('</figure>')]
        if not _matching_single_image(block, featured_url):
            return content, False
        rest = body[close_at + len('</figure>'):]
        return rest.lstrip('\r\n\t '), True

    # Bentuk paling lama: tag <img> telanjang di awal konten (tanpa figure
    # atau komentar blok). Hanya dihapus bila gambarnya sama dengan featured.
    match = _LEADING_IMG_RE.match(body)
    if match and _matching_single_image(match.group(0), featured_url):
        rest = body[match.end():]
        return rest.lstrip('\r\n\t '), True

    return content, False
