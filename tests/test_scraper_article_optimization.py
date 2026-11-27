"""Regresi optimasi artikel: struktur H2, tautan internal, meta Rank Math.

Perubahan v2.135.14:
- paragraf badan ditandai ``bpf-body`` agar tautan internal tidak masuk ke
  header/CTA/tautan yang sudah ada;
- artikel tanpa subjudul tetap mendapat satu H2;
- jalur auto-scrape mengirim meta Rank Math (fokus keyword + description).
"""
import sys
import os
import re

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.news_scraper.seo_optimizer import (  # noqa: E402
    auto_internal_links,
    build_article_html,
)


BODY_P = '<p class="bpf-body" style="font-size:16px;line-height:1.85;color:#374151;">{}</p>'
HEADER_P = '<p style="margin-bottom:16px;font-size:13px;color:#94a3b8;">{}</p>'


def _article(paragraphs):
    return (
        '<h1>Judul Utama</h1>\n'
        + HEADER_P.format('Beranda › Berita')
        + '\n'
        + '\n'.join(BODY_P.format(p) for p in paragraphs)
    )


class TestBuildArticleHtml:
    def test_paragraf_badan_ditandai_bpf_body(self):
        html = build_article_html(
            'Harga Emas Naik',
            'Paragraf pertama yang cukup panjang untuk lolos filter.\n\n'
            'Paragraf kedua yang juga cukup panjang untuk lolos filter.',
            {'category': 'Emas', 'source': 'newsmaker', 'link': 'https://sumber.example/a'},
            '2026-11-27', '10:00',
        )

        assert 'class="bpf-body"' in html

    def test_artikel_tanpa_subjudul_tetap_punya_h2(self):
        # Tiga paragraf yang semuanya diawali tanda kutip → tidak ada
        # kandidat subjudul; fallback H2 harus muncul.
        content = (
            '"Kutipan pertama yang cukup panjang untuk menjadi paragraf."\n\n'
            '"Kutipan kedua yang juga cukup panjang untuk menjadi paragraf."\n\n'
            '"Kutipan ketiga yang juga cukup panjang untuk menjadi paragraf."'
        )

        html = build_article_html(
            'Judul Berita', content,
            {'category': 'Market', 'source': 'newsmaker', 'link': 'https://sumber.example/b'},
            '2026-11-27', '10:00',
        )

        assert '<h2 id="detail-perkembangan">Detail Perkembangan</h2>' in html
        assert html.count('<h2') >= 1


class TestAutoInternalLinks:
    def test_menyisipkan_tautan_di_paragraf_badan(self):
        html = _article([
            'Data Inflasi Amerika Serikat Mereda membuat harga emas naik.',
            'Pasar menunggu keputusan suku bunga berikutnya.',
        ])
        candidates = [{
            'title': 'Data Inflasi Amerika Serikat Mereda',
            'link': 'https://situs.example/artikel-inflasi',
        }]

        new_html, inserted = auto_internal_links(html, candidates, 'Judul Lain', max_links=2)

        assert len(inserted) == 1
        assert 'href="https://situs.example/artikel-inflasi"' in new_html
        assert '<a href="https://situs.example/artikel-inflasi">Data Inflasi Amerika Serikat Mereda</a>' in new_html

    def test_tidak_menautkan_di_dalam_tautan_yang_sudah_ada(self):
        html = _article([
            'Lihat <a href="/lama">Data Inflasi Amerika Serikat Mereda</a> untuk detail.',
        ])
        candidates = [{
            'title': 'Data Inflasi Amerika Serikat Mereda',
            'link': 'https://situs.example/artikel-inflasi',
        }]

        new_html, inserted = auto_internal_links(html, candidates, 'Judul Lain', max_links=2)

        assert inserted == []
        assert new_html == html

    def test_tidak_menautkan_di_header(self):
        html = (
            HEADER_P.format('Data Inflasi Amerika Serikat Mereda')
            + BODY_P.format('Isi artikel tanpa frasa yang dicari.')
        )
        candidates = [{
            'title': 'Data Inflasi Amerika Serikat Mereda',
            'link': 'https://situs.example/artikel-inflasi',
        }]

        new_html, inserted = auto_internal_links(html, candidates, 'Judul Lain', max_links=2)

        assert inserted == []
        assert new_html == html

    def test_tidak_menautkan_ke_artikel_sendiri(self):
        html = _article(['Data Inflasi Amerika Serikat Mereda membuat harga emas naik.'])
        candidates = [{
            'title': 'Data Inflasi Amerika Serikat Mereda',
            'link': 'https://situs.example/artikel-inflasi',
        }]

        new_html, inserted = auto_internal_links(
            html, candidates, 'Data Inflasi Amerika Serikat Mereda', max_links=2
        )

        assert inserted == []
        assert new_html == html

    def test_menghormati_batas_max_links(self):
        html = _article([
            'Data Inflasi Amerika Serikat Mereda membuat harga emas naik.',
            'Pasar Minyak Dunia Menguat karena ketegangan Timur Tengah.',
        ])
        candidates = [
            {'title': 'Data Inflasi Amerika Serikat Mereda', 'link': 'https://situs.example/1'},
            {'title': 'Pasar Minyak Dunia Menguat', 'link': 'https://situs.example/2'},
        ]

        new_html, inserted = auto_internal_links(html, candidates, 'Judul Lain', max_links=1)

        assert len(inserted) == 1
        assert new_html.count('<a href="https://situs.example/') == 1

    def test_idempoten_tidak_menambah_tautan_berulang(self):
        html = _article([
            'Data Inflasi Amerika Serikat Mereda membuat harga emas naik.',
        ])
        candidates = [{
            'title': 'Data Inflasi Amerika Serikat Mereda',
            'link': 'https://situs.example/artikel-inflasi',
        }]

        first_html, first_inserted = auto_internal_links(
            html, candidates, 'Judul Lain', max_links=2
        )
        second_html, second_inserted = auto_internal_links(
            first_html, candidates, 'Judul Lain', max_links=2
        )

        assert len(first_inserted) == 1
        assert second_inserted == []
        assert second_html == first_html


class TestApplyBacklinks:
    def test_tidak_menyisipkan_tautan_di_dalam_tautan_lain(self):
        from modules.news_scraper.seo_optimizer import apply_backlinks

        html = ('<p>Sumber: <a href="https://newsmaker.id/berita">'
                'Newsmaker.id</a></p>')
        authority = {'Newsmaker': 'https://www.newsmaker.id/'}

        new_html, used = apply_backlinks(
            html, 'Judul Lain', authority, {'Newsmaker': 'Newsmaker'}, 3
        )

        assert used == []
        assert 'newsmaker.id/berita' in new_html
        # Tidak boleh ada <a> di dalam <a> (HTML tidak valid).
        assert not re.search(
            r'<a\b[^>]*>(?:(?!</a>).)*<a\b', new_html, re.S
        )

    def test_tetap_menautkan_keyword_di_teks_biasa(self):
        from modules.news_scraper.seo_optimizer import apply_backlinks

        html = '<p>Berita ini membahas Newsmaker secara umum.</p>'
        authority = {'Newsmaker': 'https://www.newsmaker.id/'}

        new_html, used = apply_backlinks(
            html, 'Judul Lain', authority, {'Newsmaker': 'Newsmaker'}, 3
        )

        assert len(used) == 1
        assert '<a href="https://www.newsmaker.id/"' in new_html


class TestAutoScrapeMeta:
    def test_meta_rank_math_fokus_keyword_dan_description(self):
        from scripts.auto_scrape import build_rank_math_meta

        content = 'Harga emas US$3.641 per troy ounce hari ini. ' * 20
        meta = build_rank_math_meta('Harga Emas Naik Tipis', content)

        assert meta['rank_math_focus_keyword'] == 'Harga Emas Naik Tipis'
        assert 0 < len(meta['rank_math_description']) <= 156
        assert meta['rank_math_description'].endswith('…')
        # '$' + angka akan hilang bila dikirim apa adanya ke Rank Math.
        assert 'US$' not in meta['rank_math_description']
        assert 'USD 3.641' in meta['rank_math_description']

    def test_sanitize_meta_text_mengamankan_tanda_dollar(self):
        from modules.news_scraper.seo_optimizer import sanitize_meta_text

        assert sanitize_meta_text('Harga US$3.641 per ounce') == 'Harga USD 3.641 per ounce'
        assert sanitize_meta_text('Target $4.000') == 'Target USD 4.000'

    def test_kandidat_tautan_menerima_title_rendered(self):
        from scripts.auto_scrape import internal_link_candidates

        posts = [{
            'title': {'rendered': 'Harga Emas &amp; Minyak Naik'},
            'link': 'https://situs.example/a',
        }]

        assert internal_link_candidates(posts) == [{
            'title': 'Harga Emas & Minyak Naik',
            'link': 'https://situs.example/a',
        }]
