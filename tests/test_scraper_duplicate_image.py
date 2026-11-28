"""Regresi: gambar sumber tidak boleh tampil dua kali di artikel.

Scraper lama menulis gambar yang sama sebagai featured image **dan** blok
gambar pertama di konten. Tema yang menampilkan featured image lalu
menampilkan gambar itu dua kali. Fungsi pembersih harus hanya membuang
blok pertama yang benar-benar sama dengan featured image.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.news_scraper.duplicate_image import (  # noqa: E402
    strip_duplicate_featured_image,
)

FEATURED = 'https://example.com/wp-content/uploads/2026/11/foto.jpg'


def _block(src=FEATURED):
    return (
        '<!-- wp:image -->\n'
        f'<figure class="wp-block-image size-large"><img src="{src}" '
        'alt="Judul" width="650" height="366" class="wp-post-image"/></figure>\n'
        '<!-- /wp:image -->\n\n'
    )


def test_menghapus_blok_gambar_pertama_yang_sama_dengan_featured():
    content = _block() + '<!-- wp:html -->\n<div>Isi artikel</div>\n<!-- /wp:html -->'

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is True
    assert 'wp-block-image' not in new
    assert '<!-- wp:image' not in new
    assert new.startswith('<!-- wp:html -->')
    assert 'Isi artikel' in new


def test_mempertahankan_gambar_pertama_yang_berbeda():
    content = _block('https://example.com/wp-content/uploads/lain.jpg') + '<p>Isi</p>'

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is False
    assert new == content


def test_tanpa_featured_image_tidak_mengubah_apa_pun():
    content = _block() + '<p>Isi</p>'

    new, removed = strip_duplicate_featured_image(content, '')

    assert removed is False
    assert new == content


def test_menghapus_figure_tanpa_komentar_blok():
    content = (
        '<figure class="wp-block-image size-large">'
        f'<img src="{FEATURED}" alt="Judul"/></figure>\n\n<p>Isi</p>'
    )

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is True
    assert new == '<p>Isi</p>'


def test_mencocokkan_url_dengan_akhiran_ukuran_wordpress():
    content = _block(
        'https://example.com/wp-content/uploads/2026/11/foto-650x366.jpg'
    ) + '<p>Isi</p>'

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is True
    assert 'Isi' in new


def test_tidak_menghapus_blok_dengan_lebih_dari_satu_gambar():
    content = (
        '<!-- wp:image -->\n'
        '<figure class="wp-block-image size-large">'
        f'<img src="{FEATURED}" alt="Judul"/>'
        '<img src="https://example.com/wp-content/uploads/kedua.jpg" alt="Kedua"/>'
        '</figure>\n'
        '<!-- /wp:image -->\n\n<p>Isi</p>'
    )

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is False
    assert new == content


def test_menghapus_tag_img_telanjang_di_awal_konten():
    content = (
        f'<img src="{FEATURED}" alt="Judul" '
        'style="display:block; margin:auto;" />\n'
        '<script type="application/ld+json">{"@type": "Article"}</script>'
        '<p>Isi</p>'
    )

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is True
    assert new.startswith('<script')
    assert 'Isi' in new


def test_tag_img_telanjang_yang_berbeda_dibiarkan():
    content = (
        '<img src="https://example.com/wp-content/uploads/lain.jpg" alt="Lain"/>'
        '<p>Isi</p>'
    )

    new, removed = strip_duplicate_featured_image(content, FEATURED)

    assert removed is False
    assert new == content


def test_pembersih_mengulang_gangguan_507_sesaat(monkeypatch):
    from scripts.cleanup_duplicate_featured_images import _with_retry

    class _Resp:
        def __init__(self, status_code):
            self.status_code = status_code
            self.ok = status_code < 400

    calls = []

    def _call():
        calls.append(1)
        return _Resp(507 if len(calls) < 3 else 200)

    monkeypatch.setattr(
        'scripts.cleanup_duplicate_featured_images.time.sleep',
        lambda *_: None,
    )
    resp = _with_retry(_call, 'uji', attempts=3, delay=0)

    assert resp.status_code == 200
    assert len(calls) == 3


def test_pembersih_tidak_mengulang_galat_permanen(monkeypatch):
    from scripts.cleanup_duplicate_featured_images import _with_retry

    class _Resp:
        status_code = 403
        ok = False

    calls = []

    def _call():
        calls.append(1)
        return _Resp()

    monkeypatch.setattr(
        'scripts.cleanup_duplicate_featured_images.time.sleep',
        lambda *_: None,
    )
    resp = _with_retry(_call, 'uji', attempts=3, delay=0)

    assert resp.status_code == 403
    assert len(calls) == 1


def test_pembersih_rentang_id():
    from scripts.cleanup_duplicate_featured_images import _in_range

    # Tanpa batas: semua artikel ikut.
    assert _in_range(100, None, None)
    # Batas atas: artikel baru (sudah diproses) dilewati.
    assert _in_range(99, None, 100)
    assert not _in_range(100, None, 100)
    # Batas bawah: artikel sangat lama dilewati.
    assert _in_range(100, 100, None)
    assert not _in_range(99, 100, None)
    # Rentang dua sisi.
    assert _in_range(150, 100, 200)
    assert not _in_range(99, 100, 200)
    assert not _in_range(200, 100, 200)


def test_pembersih_jeda_antar_halaman(monkeypatch):
    from scripts.cleanup_duplicate_featured_images import _iter_posts

    class _Resp:
        ok = True
        status_code = 200

        def __init__(self, data):
            self._data = data

        def json(self):
            return self._data

    class _Client:
        wp_url = 'https://contoh.test'

        def get_posts(self, nonce, params=None):
            return _Resp([{'id': 1}] if params['page'] == 1 else [])

    slept = []
    monkeypatch.setattr(
        'scripts.cleanup_duplicate_featured_images.time.sleep',
        lambda s: slept.append(s),
    )

    posts = list(_iter_posts(_Client(), 'n', None, delay=0.7))

    assert [p['id'] for p in posts] == [1]
    assert slept == [0.7]


def test_pembersih_meminta_embedded_tanpa_fields(monkeypatch):
    from scripts.cleanup_duplicate_featured_images import _iter_posts

    seen = {}

    class _Resp:
        ok = True
        status_code = 200

        def __init__(self, data):
            self._data = data

        def json(self):
            return self._data

    class _Client:
        wp_url = 'https://contoh.test'

        def get_posts(self, nonce, params=None):
            seen.update(params)
            return _Resp([{'id': 1}] if params['page'] == 1 else [])

    monkeypatch.setattr(
        'scripts.cleanup_duplicate_featured_images.time.sleep',
        lambda s: None,
    )
    list(_iter_posts(_Client(), 'n', None, delay=0))

    # _embed wajib ada agar featured media ikut, _fields tidak boleh dipakai
    # karena membuang _embedded dan memicu permintaan media per artikel.
    assert seen.get('_embed') == 'wp:featuredmedia'
    assert '_fields' not in seen


def test_idempoten():
    content = _block() + '<p>Isi</p>'
    new, removed = strip_duplicate_featured_image(content, FEATURED)
    assert removed is True

    new_again, removed_again = strip_duplicate_featured_image(new, FEATURED)

    assert removed_again is False
    assert new_again == new
