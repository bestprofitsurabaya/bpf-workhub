"""
modules/news_scraper/seo_optimizer.py

All SEO / backlink / schema / content-uniqueness / internal-linking /
analytics / caching logic for the BPFWorkHub news scraper pipeline.

Sections:
    1. Constants          - authority sites, keyword mapping, anchor variations
    2. Backlinks          - apply_backlinks(), get_anchor_text()
    3. Article HTML       - wp_block(), build_article_html(),
                            build_bpf_cta_widget()
    4. Schema             - build_advanced_schema()  (JSON-LD)
    5. Sitemap & Timing   - ping_sitemap(), get_optimal_publish_time(),
                            should_publish_today()
    6. Content Uniqueness - rewrite_content(), normalize_title()
    7. Internal Linking   - auto_internal_links()
    8. Analytics          - track_performance(), get_analytics()
    9. Caching            - JsonCache (file-based, TTL 30s)
   10. SEO Analysis       - seo_analyze()

All data-file paths are sourced from ``modules/news_scraper/__init__.py``
constants (with safe fallbacks for standalone execution).
"""

import hashlib
import json
import os
import random
import re
import threading
import time
from datetime import datetime, timedelta
from html import escape as _esc, unescape as _unescape
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote as _url_quote

import requests

# -------------------------------------------------------------------
# Data-file paths from package __init__.py (with standalone fallbacks)
# -------------------------------------------------------------------
try:
    from . import (  # type: ignore
        CACHE_DIR,
        CACHE_TTL_SECONDS,
        SEO_ANALYTICS_FILE,
    )
except ImportError:  # pragma: no cover - standalone execution fallback
    _MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
    _DATA_DIR = os.path.join(_MODULE_DIR, 'data')
    CACHE_DIR = os.path.join(_DATA_DIR, 'cache')
    CACHE_TTL_SECONDS = 30
    SEO_ANALYTICS_FILE = os.path.join(_DATA_DIR, 'seo_analytics.json')

__all__ = [
    'DEFAULT_AUTHORITY_SITES',
    'DEFAULT_KEYWORD_MAPPING',
    'ANCHOR_TEXT_VARIATIONS',
    'apply_backlinks',
    'get_anchor_text',
    'build_article_html',
    'build_bpf_cta_widget',
    'wp_block',
    'seo_analyze',
    'build_advanced_schema',
    'ping_sitemap',
    'get_optimal_publish_time',
    'should_publish_today',
    'rewrite_content',
    'normalize_title',
    'auto_internal_links',
    'sanitize_meta_text',
    'track_performance',
    'get_analytics',
    'JsonCache',
]

# ===================================================================
# 1. CONSTANTS
# ===================================================================

#: Authority sites available for backlinking (BPF internal + external trust sites).
DEFAULT_AUTHORITY_SITES: Dict[str, str] = {
    # --- BPF internal properties ---
    'PT BESTPROFIT FUTURES': 'https://bestprofit-futures.co.id/',
    'BESTPROFIT Trading': 'https://bestprofit-futures.co.id/trading',
    'BESTPROFIT E-Trade': 'https://etrade.bestprofit-futures.com/',
    'BESTPROFIT Demo': 'https://demo.bestprofit-futures.com/',
    'BESTPROFIT Platform': 'https://bestprofit-futures.co.id/platform',
    # --- External financial authority sites ---
    'Bank Indonesia': 'https://www.bi.go.id/',
    'Bappebti': 'https://bappebti.go.id/',
    'OJK': 'https://ojk.go.id/',
    'Reuters': 'https://www.reuters.com/',
    'Bloomberg': 'https://www.bloomberg.com/',
    'CNBC Indonesia': 'https://www.cnbcindonesia.com/',
    'Investing.com': 'https://www.investing.com/',
    'Trading Economics': 'https://tradingeconomics.com/',
}

#: Keyword -> authority-site-name mapping used to detect backlink opportunities.
DEFAULT_KEYWORD_MAPPING: Dict[str, str] = {
    # --- BPF internal ---
    'bestprofit futures': 'PT BESTPROFIT FUTURES',
    'pt bestprofit futures': 'PT BESTPROFIT FUTURES',
    'broker berjangka': 'BESTPROFIT Trading',
    'trading komoditas': 'BESTPROFIT Trading',
    'platform trading': 'BESTPROFIT Platform',
    'platform terpercaya': 'BESTPROFIT Platform',
    'akun demo': 'BESTPROFIT Demo',
    'demo gratis': 'BESTPROFIT Demo',
    'coba demo': 'BESTPROFIT Demo',
    'e-trade': 'BESTPROFIT E-Trade',
    'online trading': 'BESTPROFIT E-Trade',
    'trading online': 'BESTPROFIT E-Trade',
    # --- External authorities ---
    'bank indonesia': 'Bank Indonesia',
    'bi rate': 'Bank Indonesia',
    'bank sentral': 'Bank Indonesia',
    'bappebti': 'Bappebti',
    'badan pengawas perdagangan berjangka': 'Bappebti',
    'ojk': 'OJK',
    'otoritas jasa keuangan': 'OJK',
    'reuters': 'Reuters',
    'bloomberg': 'Bloomberg',
    'cnbc indonesia': 'CNBC Indonesia',
    'investing.com': 'Investing.com',
    'trading economics': 'Trading Economics',
}

#: Anchor-text variations to keep backlink profiles natural.
ANCHOR_TEXT_VARIATIONS: Dict[str, List[str]] = {
    'bestprofit futures': [
        'PT Bestprofit Futures',
        'Bestprofit Futures',
        'broker Bestprofit Futures',
        'Bestprofit Futures Bappebti',
    ],
    'broker berjangka': [
        'broker berjangka resmi',
        'broker futures terpercaya',
        'perusahaan berjangka',
    ],
    'platform trading': [
        'platform trading',
        'aplikasi trading',
        'platform transaksi',
    ],
    'akun demo': [
        'akun demo gratis',
        'akun latihan trading',
        'demo account',
    ],
    'e-trade': [
        'E-Trade',
        'trading online',
        'platform e-trading',
    ],
    'bank indonesia': [
        'Bank Indonesia',
        'BI',
        'bank sentral RI',
    ],
    'bappebti': [
        'Bappebti',
        'Badan Pengawas Perdagangan Berjangka Komoditi',
    ],
    'ojk': [
        'OJK',
        'Otoritas Jasa Keuangan',
    ],
    'reuters': [
        'Reuters',
        'kantor berita Reuters',
    ],
    'bloomberg': [
        'Bloomberg',
        'Bloomberg Finance',
    ],
    'cnbc indonesia': [
        'CNBC Indonesia',
        'CNBC',
    ],
    'investing.com': [
        'Investing.com',
        'Investing',
    ],
    'trading economics': [
        'Trading Economics',
        'data Trading Economics',
    ],
}

#: Publishing policy constants.
MAX_POSTS_PER_DAY = 3                 # daily publishing cap
MIN_PUBLISH_GAP_MINUTES = 90          # minimum gap between posts (minutes)
OPTIMAL_SLOTS_WIB = [(8, 30), (12, 30), (19, 0)]  # pre-open / lunch / evening

_LOCK = threading.Lock()


# ===================================================================
# SHARED JSON FILE HELPERS
# ===================================================================

def _ensure_parent_dir(path: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _load_json(path: str, default: Any) -> Any:
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError):
        return default


def _save_json(path: str, data: Any) -> bool:
    """Atomic JSON write (tmp file + os.replace)."""
    _ensure_parent_dir(path)
    tmp_path = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp_path, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
        return True
    except OSError:
        return False


# ===================================================================
# 2. BACKLINKS
# ===================================================================
def seo_analyze(html_content: str, title: str = '') -> Dict[str, Any]:
    """Analyse HTML content for basic SEO signals and return a score.

    Scoring breakdown (0–100):
        - Title presence & length          15 pts
        - Heading tags (h1, h2, h3)        15 pts
        - Paragraph count                  10 pts
        - Content length (word count)      20 pts
        - Image presence                    5 pts
        - Meta keywords (inline)            5 pts
        - Link presence (backlinks)         5 pts
        - Structured data (schema)         10 pts
        - Title-in-content keyword match   10 pts
        - Readability (avg sentence len)     5 pts

    Returns:
        dict with keys: seo_score (int 0-100), details (dict), suggestions (list)
    """
    details: Dict[str, Any] = {}
    suggestions: List[str] = []
    score = 0
    text_only = re.sub(r'<[^>]+>', ' ', html_content or '')
    text_only = re.sub(r'\s+', ' ', text_only).strip()
    words = text_only.split()

    # 1. Title presence & length (15 pts)
    title_len = len(title or '')
    if title_len > 0:
        score += 5
        if 30 <= title_len <= 70:
            score += 10
            details['title'] = 'optimal'
        elif title_len < 30:
            score += 3
            details['title'] = 'too_short'
            suggestions.append('Judul terlalu pendek (ideal: 30-70 karakter)')
        else:
            score += 5
            details['title'] = 'too_long'
            suggestions.append('Judul terlalu panjang (ideal: 30-70 karakter)')
    else:
        suggestions.append('Judul kosong — wajib diisi untuk SEO')

    # 2. Heading tags (15 pts)
    h1_count = len(re.findall(r'<h1[\s>]', html_content, re.I))
    h2_count = len(re.findall(r'<h2[\s>]', html_content, re.I))
    h3_count = len(re.findall(r'<h3[\s>]', html_content, re.I))
    details['headings'] = {'h1': h1_count, 'h2': h2_count, 'h3': h3_count}
    if h1_count >= 1:
        score += 5
    if h2_count >= 1:
        score += 5
    if h3_count >= 1:
        score += 5
    if h1_count == 0:
        suggestions.append('Tambahkan tag <h1> untuk judul utama')

    # 3. Paragraph count (10 pts)
    para_count = len(re.findall(r'<p[\s>]', html_content, re.I))
    details['paragraphs'] = para_count
    if para_count >= 5:
        score += 10
    elif para_count >= 3:
        score += 6
    elif para_count >= 1:
        score += 3
    else:
        suggestions.append('Tambahkan lebih banyak paragraf (minimal 5)')

    # 4. Content length (20 pts)
    word_count = len(words)
    details['word_count'] = word_count
    if word_count >= 600:
        score += 20
    elif word_count >= 300:
        score += 15
    elif word_count >= 150:
        score += 10
    elif word_count >= 50:
        score += 5
    else:
        suggestions.append('Konten terlalu pendek (ideal: 600+ kata)')

    # 5. Image presence (5 pts)
    img_count = len(re.findall(r'<img[\s>]', html_content, re.I))
    details['images'] = img_count
    if img_count >= 1:
        score += 5
    else:
        suggestions.append('Tambahkan minimal 1 gambar untuk engagement lebih baik')

    # 6. Inline meta keywords (5 pts)
    has_meta_kw = bool(re.search(r'keywords', html_content, re.I)) or bool(
        re.search(r'\b(seo|keyword|tag)\b', html_content, re.I)
    )
    if has_meta_kw:
        score += 5

    # 7. Link presence (5 pts)
    link_count = len(re.findall(r'<a[\s>]', html_content, re.I))
    details['links'] = link_count
    if link_count >= 1:
        score += 5

    # 8. Structured data / schema (10 pts)
    schema_count = html_content.count('application/ld+json')
    details['schemas'] = schema_count
    if schema_count >= 1:
        score += 10
    else:
        suggestions.append('Tambahkan JSON-LD structured data untuk rich snippets')

    # 9. Title keyword in content (10 pts)
    if title and words:
        title_words = set(w.lower() for w in re.findall(r'[a-z]{4,}', title.lower()))
        content_words_lower = ' '.join(words[:500]).lower()
        matched = sum(1 for tw in title_words if tw in content_words_lower)
        ratio = matched / max(len(title_words), 1)
        details['keyword_density'] = round(ratio, 2)
        if ratio >= 0.5:
            score += 10
        elif ratio >= 0.3:
            score += 6
        elif ratio >= 0.1:
            score += 3
        else:
            suggestions.append('Kata kunci judul kurang muncul di konten')

    # 10. Readability — avg sentence length (5 pts)
    sentences = re.split(r'[.!?]+', text_only)
    sentences = [s.strip() for s in sentences if s.strip()]
    if sentences:
        avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
        details['avg_sentence_words'] = round(avg_len, 1)
        if avg_len <= 25:
            score += 5
        elif avg_len <= 35:
            score += 3
        else:
            suggestions.append('Kalimat terlalu panjang — pecah untuk readability')

    score = min(score, 100)
    return {'seo_score': score, 'details': details, 'suggestions': suggestions}


def get_anchor_text(keyword: str) -> str:
    """Pick a natural-sounding anchor variation for a matched keyword."""
    kw = keyword.lower()
    for base, variations in ANCHOR_TEXT_VARIATIONS.items():
        if base in kw:
            return random.choice(variations)
    return keyword


def _replace_keyword_outside_links(content: str, keyword: str,
                                   anchor_html: str) -> Tuple[str, bool]:
    """Ganti satu kemunculan keyword yang bukan bagian dari tag/tautan.

    ``apply_backlinks`` dulu memakai regex yang bisa menyisipkan ``<a>`` di
    dalam ``<a>`` yang sudah ada (mis. teks "Newsmaker.id" di baris sumber),
    menghasilkan anchor bersarang yang tidak valid. Fungsi ini melewati
    posisi di dalam tag dan di dalam elemen ``<a>``.
    """
    pattern = re.compile(r'\b' + re.escape(keyword) + r'\b', re.I)
    for match in pattern.finditer(content):
        pos = match.start()
        if _inside_tag(content, pos) or _inside_element(content, pos, 'a'):
            continue
        return content[:pos] + anchor_html + content[match.end():], True
    return content, False


def apply_backlinks(
    content: str,
    title: str,
    authority_sites: Dict[str, str],
    keyword_mapping: Dict[str, str],
    max_backlinks: int = 3,
) -> Tuple[str, List[str]]:
    """Add financial authority backlinks + BPF CTA to content.

    Split budget: ~2/3 internal BPF links, remainder external authority
    links (default max_backlinks=3 -> 2 internal + 1 external).

    Returns:
        (updated_html_content, list_of_"anchor → site" descriptions)
    """
    used: List[str] = []
    combined = (title + " " + content).lower()

    # Split: BPF internal keywords vs external authority keywords
    bpf_sites = {'PT BESTPROFIT FUTURES', 'BESTPROFIT Trading', 'BESTPROFIT E-Trade',
                 'BESTPROFIT Demo', 'BESTPROFIT Platform'}
    matched_bpf: List[Tuple[str, str]] = []
    matched_ext: List[Tuple[str, str]] = []
    for kw, site_name in keyword_mapping.items():
        if kw.lower() in combined:
            if site_name in bpf_sites:
                matched_bpf.append((kw, site_name))
            else:
                matched_ext.append((kw, site_name))

    internal_budget = max(1, min(2, max_backlinks))
    external_budget = max(0, max_backlinks - internal_budget)

    # Insert internal BPF backlinks
    random.shuffle(matched_bpf)
    for kw, site_name in matched_bpf[:internal_budget]:
        if site_name in authority_sites:
            url = authority_sites[site_name]
            anchor = get_anchor_text(kw)
            link = (f'<a href="{url}" target="_blank" '
                    f'rel="nofollow sponsored">{anchor}</a>')
            content, replaced = _replace_keyword_outside_links(content, kw, link)
            if replaced:
                used.append(f"{anchor} → {site_name}")

    # Insert external authority backlinks
    random.shuffle(matched_ext)
    for kw, site_name in matched_ext[:external_budget]:
        if site_name in authority_sites:
            url = authority_sites[site_name]
            anchor = get_anchor_text(kw)
            link = f'<a href="{url}" target="_blank" rel="nofollow">{anchor}</a>'
            content, replaced = _replace_keyword_outside_links(content, kw, link)
            if replaced:
                used.append(f"{anchor} → {site_name}")

    # Add BPF CTA sidebar widget at bottom of article
    cta_html = build_bpf_cta_widget()
    content = content + cta_html

    # Inject internal links to linkable pages (kalkulator & glossarium)
    content = _inject_linkable_page_links(content)

    return content, used


def _inject_linkable_page_links(content: str) -> str:
    """Add contextual internal links to linkable pages at end of article.

    These pages are designed to attract backlinks (kalkulator emas, glossarium).
    Linking from every article boosts their authority and helps them rank.
    """
    wp_base = 'https://best-profit-futures-surabaya.com'
    links = []

    # Link to kalkulator emas if article mentions emas/gold
    if any(w in content.lower() for w in ['emas', 'gold', 'harga emas', 'antam', 'logam mulia']):
        links.append(
            f'<a href="{wp_base}/kalkulator-emas/" target="_blank">'
            f'Kalkulator Emas</a>'
        )

    # Link to glossarium if article mentions trading terms
    if any(w in content.lower() for w in ['trading', 'forex', 'saham', 'komoditas', 'investasi']):
        links.append(
            f'<a href="{wp_base}/glossarium-trading/" target="_blank">'
            f'Glossarium Trading</a>'
        )

    if links:
        links_html = ' &bull; '.join(links)
        content += (
            f'<div style="margin-top:20px;padding:12px;background:#f8fafc;'
            f'border:1px solid #e2e8f0;border-radius:8px;font-size:13px;'
            f'color:#475569;">'
            f'📖 Baca juga: {links_html}</div>\n'
        )
    return content


# ===================================================================
# 3. ARTICLE HTML
# ===================================================================

#: Pemetaan tag pembuka → nama blok inti WordPress (dipakai wp_block()).
_BLOCK_TAG_NAMES = {
    'ul': 'list',
    'ol': 'list',
    'blockquote': 'quote',
}


def wp_block(inner_html: str, attrs: Optional[Dict[str, Any]] = None) -> str:
    """Bungkus satu segmen HTML dalam komentar blok Gutenberg yang sesuai.

    WordPress menentukan apakah konten post adalah "blok" atau "classic"
    murni dari kehadiran komentar ``<!-- wp:... -->``. Konten tanpa komentar
    dianggap SATU blok Classic — editor menampilkannya mentah (tata letak
    "rusak") sampai redaksi menekan "Convert to blocks" manual.

    Pemetaan (blok inti WordPress):
        * ``<p>``                → ``core/paragraph``
        * ``<h1>..<h6>``         → ``core/heading`` (+ atribut ``level``)
        * ``<figure>`` ber-<img> → ``core/image``
        * ``<ul>`` / ``<ol>``    → ``core/list``
        * ``<blockquote>``       → ``core/quote``
        * lainnya (div, script…) → ``core/html`` (blok Custom HTML — HTML
          bebas dirender apa adanya di front-end, termasuk <script>).

    Returns:
        String blok lengkap (komentar pembuka, HTML, komentar penutup),
        atau '' bila ``inner_html`` kosong.
    """
    html_src = (inner_html or '').strip()
    if not html_src:
        return ''

    name = 'html'
    block_attrs = dict(attrs) if attrs else {}
    m = re.match(r'<(p|h[1-6]|figure|ul|ol|blockquote)\b', html_src, re.I)
    if m:
        tag = m.group(1).lower()
        if tag == 'p':
            name = 'paragraph'
        elif tag.startswith('h'):
            name = 'heading'
            block_attrs.setdefault('level', int(tag[1]))
        elif tag == 'figure':
            if '<img' in html_src.lower():
                name = 'image'
        else:
            name = _BLOCK_TAG_NAMES.get(tag, 'html')

    if block_attrs:
        open_tag = (
            f'<!-- wp:{name} '
            f'{json.dumps(block_attrs, ensure_ascii=False, separators=(",", ":"))} -->'
        )
    else:
        open_tag = f'<!-- wp:{name} -->'
    return f'{open_tag}\n{html_src}\n<!-- /wp:{name} -->'


def _subheading_candidate(para: str) -> str:
    """Kandidat subheading H2 dari sebuah paragraf (v2.39.5).

    Mengembalikan kalimat PERTAMA paragraf bila layak jadi H2 — utuh,
    tidak berupa fragmen ucapan (tanda kutip), dan panjang wajar.
    Return '' bila tidak ada kandidat layak: paragraf tetap terbit
    tanpa H2 — lebih baik daripada H2 aneh/terpotong.
    """
    if not para:
        return ''
    sentences = re.split(r'(?<=[.!?])\s+', para.strip(), maxsplit=1)
    candidates = [sentences[0].strip()]
    if len(candidates[0]) > 80 and ',' in candidates[0]:
        # Kalimat berita panjang → coba klausa pertama sebelum koma.
        candidates.append(candidates[0].split(',')[0].strip())
    for first in candidates:
        if len(first) < 15 or len(first) > 80:
            continue
        if first[0] in '"\u201c\u2018\u2019\'':
            continue  # fragmen ucapan narasumber — jangan jadikan heading
        if first.count('"') % 2 or first.count('\u201c') > first.count('\u201d'):
            continue  # kutipan belum tertutup di dalam kandidat
        return first.rstrip('.!?').strip()
    return ''


def build_article_html(title: str, content: str, article: Dict[str, Any],
                       publish_date: str, publish_time: str) -> str:
    """Build professional article HTML with proper structure.

    Escapes user-controlled content to prevent HTML injection / stored XSS.
    """
    # Normalize and clean content
    if not content:
        content = ''
    
    # Normalize line endings (\r\n -> \n, then \r -> \n)
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    
    # Split into lines and merge short lines into paragraphs
    lines = content.split('\n')
    lines = [line.strip() for line in lines]
    
    # Merge lines that belong to the same paragraph
    # A new paragraph starts when:
    # - The line ends with certain punctuation (period, question mark, exclamation)
    # - The next line starts with a capital letter
    # - Or the line is empty (blank line = paragraph break)
    paragraphs = []
    current_para = []
    
    for i, line in enumerate(lines):
        if not line:
            # Empty line = paragraph break
            if current_para:
                paragraphs.append(' '.join(current_para))
                current_para = []
            continue
        
        # Check if this line starts a new paragraph
        starts_new_para = False
        if i > 0 and lines[i-1]:
            prev_line = lines[i-1]
            # Previous line ends with sentence-ending punctuation
            if prev_line.endswith(('.', '!', '?', '...', '…')):
                # Current line starts with capital or specific patterns
                if line[0].isupper() or line.startswith(('Harga', 'Emas', 'Minyak', 'Perak', 'Dolar')):
                    starts_new_para = True
        
        if starts_new_para and current_para:
            paragraphs.append(' '.join(current_para))
            current_para = []
        
        current_para.append(line)
    
    # Don't forget the last paragraph
    if current_para:
        paragraphs.append(' '.join(current_para))
    
    # Filter out very short paragraphs (less than 10 chars)
    paragraphs = [p.strip() for p in paragraphs if p.strip() and len(p.strip()) > 10]
    
    if not paragraphs:
        paragraphs = [content] if content else []

    # v2.46.4: badan artikel dibangun sebagai daftar segmen (bukan satu
    # string) agar tiap segmen bisa dibungkus komentar blok Gutenberg
    # masing-masing — lihat wp_block().
    para_style = 'font-size:16px;line-height:1.85;color:#374151;'
    body_segments: List[str] = []
    toc_items: List[Tuple[str, str]] = []

    for i, para in enumerate(paragraphs):
        # Subheading tiap 3 paragraf — HANYA kalimat utuh pendek (v2.39.5).
        # Bug lama: H2 = 6 kata pertama paragraf → heading terpotong,
        # duplikat awal paragraf di bawahnya, dan TOC ikut menampilkan
        # fragmen ucapan narasumber (kasus artikel Bahlil 11 Sep 2026).
        if i > 0 and i % 3 == 0 and len(para) > 50:
            subheading = _subheading_candidate(para)
            if subheading:
                toc_id = re.sub(r'[^a-z0-9]+', '-', subheading.lower()).strip('-')
                toc_items.append((toc_id, subheading))
                body_segments.append(f'<h2 id="{toc_id}">{_esc(subheading)}</h2>')
        body_segments.append(f'<p class="bpf-body" style="{para_style}">{_esc(para)}</p>')

    # Pastikan artikel yang cukup panjang punya minimal satu H2. Tanpa ini
    # artikel pendek (atau yang kalimatnya tidak layak jadi subjudul) terbit
    # tanpa struktur dan kehilangan sinyal heading untuk mesin pencari.
    if not toc_items and len(paragraphs) >= 3:
        body_segments.insert(2, '<h2 id="detail-perkembangan">Detail Perkembangan</h2>')

    # Category badge
    category = article.get('category', '')
    category_badge = ''
    if category:
        category_badge = (
            f'<span style="display:inline-block;padding:4px 12px;background:#e0e7ff;'
            f'color:#3730a3;border-radius:20px;font-size:12px;font-weight:600;'
            f'margin-bottom:12px;">{_esc(category)}</span>'
        )

    # Date & source info
    raw_source = article.get('source', 'newsmaker')
    source_map = {
        'newsmaker': 'Newsmaker.id',
        'detik': 'Detik Finance',
        'detik_finance': 'Detik Finance',
        'detik_tag': 'Detik Finance',
    }
    source_name = source_map.get(raw_source, raw_source.title())
    source_url = article.get('link', '')
    # Escape URL for href attribute safety
    safe_url = _esc(source_url, quote=True) if source_url else ''
    source_link = (
        f'<a href="{safe_url}" target="_blank" rel="nofollow noopener" '
        f'style="color:#6b7280;">{_esc(source_name)}</a>'
        if source_url else _esc(source_name)
    )

    # Calculate reading time
    word_count = len(content.split())
    reading_time = max(1, round(word_count / 200))  # 200 wpm avg

    # Daftar isi dari H2 yang terkumpul saat membangun segmen badan.
    toc_html = ''
    if len(toc_items) > 2:
        toc_li = '\n'.join(
            f'<li style="margin:4px 0;"><a href="#{{}}" style="color:#475569;text-decoration:none;font-size:13px;">{{}}</a></li>'.format(tid, ttext)
            for tid, ttext in toc_items
        )
        toc_html = '<div style="margin-bottom:24px;padding:16px 20px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;font-family:Inter,sans-serif;"><div onclick="var u=this.nextElementSibling;u.style.display=u.style.display===\'none\'?\'block\':\'none\'" style="cursor:pointer;display:flex;align-items:center;justify-content:space-between;"><strong style="font-size:14px;color:#1e3a5f;">📑 Daftar Isi</strong> <span style="font-size:12px;color:#94a3b8;">▼</span></div><ul style="margin:12px 0 0;padding-left:20px;list-style:disc;">' + toc_li + '</ul></div>'

    # Social share URL encoding
    import urllib.parse as _url
    page_url = article.get('link', '')
    encoded_url = _url.quote(page_url) if page_url else ''
    encoded_title = _url.quote(title) if title else ''

    share_wa = 'https://api.whatsapp.com/send?text=' + encoded_title + '%20' + encoded_url
    share_fb = 'https://www.facebook.com/sharer/sharer.php?u=' + encoded_url
    share_x = 'https://twitter.com/intent/tweet?text=' + encoded_title + '&url=' + encoded_url
    title_short = _esc(title[:40]) + ('…' if len(title) > 40 else '')
    share_btns = (
        '<a href="' + share_wa + '" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:4px;padding:5px 12px;background:#25d366;color:#fff;border-radius:6px;font-size:12px;text-decoration:none;">💬 WA</a>'
        '<a href="' + share_fb + '" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:4px;padding:5px 12px;background:#1877f2;color:#fff;border-radius:6px;font-size:12px;text-decoration:none;">📘 FB</a>'
        '<a href="' + share_x + '" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:4px;padding:5px 12px;background:#1da1f2;color:#fff;border-radius:6px;font-size:12px;text-decoration:none;">🐦 X</a>'
        '<button onclick="navigator.clipboard.writeText(window.location.href);this.innerHTML=&#39;Copied!&#39;;setTimeout(function(){this.innerHTML=&#39;🔗 Copy&#39;}.bind(this),1500)" style="display:inline-flex;align-items:center;gap:4px;padding:5px 12px;background:#6b7280;color:#fff;border-radius:6px;font-size:12px;border:none;cursor:pointer;">🔗 Copy</button>'
    )
    # ── v2.46.4: perakitan sebagai BLOK GUTENBERG ─────────────────────
    # Artikel lama berupa HTML polos tanpa komentar <!-- wp:... --> → WP
    # menganggapnya SATU blok Classic → tata letak "rusak" di editor sampai
    # redaksi menekan "Convert to blocks" manual. Kini tiap segmen dibungkus
    # blok inti yang sesuai (wp:paragraph, wp:heading, wp:html, ...).
    blocks: List[str] = []

    # Header meta (breadcrumb + tanggal/sumber/tombol share) — HTML bebas.
    # <script> progress-bar dipindah ke blok html penutup bersama back-to-top.
    header_inner = (
        '<div style="font-family:Inter,sans-serif;">'
        '<p style="margin-bottom:16px;font-size:13px;color:#94a3b8;"><a href="/" style="color:#1e3a5f;text-decoration:none;">🏠 Beranda</a> <span style="margin:0 6px;">›</span> <span style="color:#1e3a5f;">Berita</span> <span style="margin:0 6px;">›</span> <span>' + title_short + '</span></p>'
        '<p style="margin-bottom:12px;">' + category_badge + '</p>'
        '<h1 style="font-size:28px;font-weight:700;line-height:1.3;margin:0 0 12px;color:#111827;">' + _esc(title) + '</h1>'
        '<div style="display:flex;align-items:center;gap:16px;padding:12px 0;border-top:1px solid #e5e7eb;border-bottom:1px solid #e5e7eb;margin-bottom:24px;font-size:13px;color:#6b7280;flex-wrap:wrap;">'
        '<span>📅 ' + _esc(publish_date) + ' &nbsp; 🕐 ' + _esc(publish_time) + ' &nbsp; ⏱️ ' + str(reading_time) + ' menit baca &nbsp; 📰 Sumber: ' + source_link + '</span>'
        '<span style="display:flex;gap:6px;margin-left:auto;">' + share_btns + '</span>'
        '</div>'
        '</div>'
    )
    blocks.append(wp_block(header_inner))

    if toc_html:
        blocks.append(wp_block(toc_html))

    # Badan artikel: tiap <p> / <h2> jadi bloknya sendiri. Konten dibungkus
    # div wrapper-style lama? TIDAK lagi — gaya paragraf dipindah ke masing-
    # masing <p> agar blok tetap valid (wp:paragraph = satu <p> polos).
    for seg in body_segments:
        blocks.append(wp_block(seg))

    disclaimer_inner = (
        '<div style="margin-top:24px;padding:16px;background:#f9fafb;border-left:4px solid #d1d5db;'
        'font-size:13px;color:#6b7280;font-style:italic;"><strong>Disclaimer:</strong> '
        'Artikel ini dikutip dari sumber berita untuk tujuan informasi. Segala keputusan '
        'investasi harus berdasarkan pertimbangan matang dan berkonsultasi dengan penasihat '
        'keuangan yang kompeten.</div>'
    )
    blocks.append(wp_block(disclaimer_inner))

    # Progress bar + tombol back-to-top + event listener — HTML bebas.
    scripts_inner = (
        '<span id="bpf-progress" style="position:fixed;top:0;left:0;height:3px;background:linear-gradient(90deg,#1e3a5f,#c8a951);z-index:9999;width:0%;transition:width .1s;display:block;"></span>'
        '<button id="bpf-backtotop" onclick="window.scrollTo({top:0,behavior:&quot;smooth&quot;})" style="position:fixed;bottom:24px;right:24px;width:44px;height:44px;border-radius:50%;background:#1e3a5f;color:#fff;border:none;font-size:20px;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.2);display:none;z-index:9998;">↑</button>'
        '<script>var bar=document.getElementById("bpf-progress"),btn=document.getElementById("bpf-backtotop");if(bar){window.addEventListener("scroll",function(){var h=document.documentElement.scrollHeight-window.innerHeight;p=(window.scrollY/h)*100;bar.style.width=p+"%";if(btn)btn.style.display=window.scrollY>400?"block":"none";});}document.querySelectorAll(".bpf-toc a").forEach(function(a){a.addEventListener("click",function(e){var t=document.getElementById(this.getAttribute("href").slice(1));if(t){e.preventDefault();t.scrollIntoView({behavior:"smooth",block:"start"});}});});</script>'
    )
    blocks.append(wp_block(scripts_inner))

    return '\n\n'.join(b for b in blocks if b)


def build_bpf_cta_widget() -> str:
    """Build a CTA widget with links to BPF sites + source attribution."""
    return '''
<!-- BPF CTA Widget -->
<div style="margin:30px 0;padding:24px;background:linear-gradient(135deg,#1a365d 0%,#2563eb 100%);border-radius:12px;color:#fff;font-family:sans-serif;">
  <h3 style="margin:0 0 12px;color:#fff;font-size:18px;">📈 Mulai Trading Sekarang</h3>
  <p style="margin:0 0 16px;font-size:14px;opacity:0.9;">Bergabung dengan PT Bestprofit Futures — broker resmi Bappebti untuk perdagangan berjangka komoditi.</p>
  <div style="display:flex;gap:10px;flex-wrap:wrap;">
    <a href="https://bestprofit-futures.co.id/" target="_blank" rel="nofollow sponsored" style="display:inline-block;padding:10px 20px;background:#fff;color:#1a365d;border-radius:8px;text-decoration:none;font-weight:bold;font-size:14px;">Buka Akun Trading</a>
    <a href="https://etrade.bestprofit-futures.com/" target="_blank" rel="nofollow sponsored" style="display:inline-block;padding:10px 20px;background:rgba(255,255,255,0.2);color:#fff;border-radius:8px;text-decoration:none;font-size:14px;">E-Trade Online</a>
    <a href="https://demo.bestprofit-futures.com/" target="_blank" rel="nofollow sponsored" style="display:inline-block;padding:10px 20px;background:rgba(255,255,255,0.2);color:#fff;border-radius:8px;text-decoration:none;font-size:14px;">Coba Demo Gratis</a>
  </div>
</div>
<div style="margin-top:16px;padding:12px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;font-size:12px;color:#166534;text-align:center;">
  📰 Artikel bersumber dari sumber berita terpercaya • Diterbitkan oleh <a href="https://bestprofit-futures.co.id/" target="_blank" rel="nofollow sponsored" style="color:#16a34a;font-weight:600;">PT Bestprofit Futures</a>
</div>'''


# ===================================================================
# 4. STRUCTURED DATA (JSON-LD SCHEMA)
# ===================================================================

def build_advanced_schema(title: str, content: str, publish_date: str,
                          publish_time: str, image_url: str = '') -> List[Dict[str, Any]]:
    """Build advanced JSON-LD structured data.

    Produces a list of schema.org graphs ready to be serialized into
    ``<script type="application/ld+json">`` blocks:
        1. NewsArticle  (headline, dates, author, publisher, image)
        2. BreadcrumbList
        3. WebSite (+ SearchAction)

    Args:
        title:        Article headline.
        content:      Article body (HTML or plain text).
        publish_date: 'YYYY-MM-DD'.
        publish_time: 'HH:MM' (WIB assumed, +07:00 offset).
        image_url:    Optional featured-image URL.

    Returns:
        List of dicts (one per schema graph).
    """
    plain_text = re.sub(r'<[^>]+>', ' ', content or '')
    plain_text = re.sub(r'\s+', ' ', plain_text).strip()
    words = plain_text.split()
    description = ' '.join(words[:45]) + ('…' if len(words) > 45 else '')

    now_iso = datetime.now().astimezone().isoformat(timespec='seconds')

    # Compose ISO-8601 datePublished (WIB / +07:00)
    date_published = now_iso
    if publish_date:
        try:
            t_parts = (publish_time or '08:00').strip().split(':')
            hh, mm = t_parts[0], t_parts[1]
            date_published = f"{str(publish_date).strip()}T{hh}:{mm}:00+07:00"
        except (IndexError, AttributeError, ValueError):
            pass

    bpf_home = DEFAULT_AUTHORITY_SITES['PT BESTPROFIT FUTURES']
    schemas: List[Dict[str, Any]] = []

    # --- 1. NewsArticle ---
    news_article: Dict[str, Any] = {
        '@context': 'https://schema.org',
        '@type': 'NewsArticle',
        '@id': f"newsarticle-{int(time.time())}",
        'headline': (title or '')[:110],  # Google recommends ≤ 110 chars
        'description': description,
        'inLanguage': 'id-ID',
        'datePublished': date_published,
        'dateModified': now_iso,
        'author': {
            '@type': 'Organization',
            'name': 'PT Bestprofit Futures',
            'url': bpf_home,
        },
        'publisher': {
            '@type': 'Organization',
            'name': 'PT Bestprofit Futures',
            'logo': {
                '@type': 'ImageObject',
                'url': bpf_home.rstrip('/') + '/logo.png',
            },
        },
    }
    if image_url:
        news_article['image'] = [image_url]
    schemas.append(news_article)

    # --- 2. BreadcrumbList ---
    schemas.append({
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Beranda', 'item': bpf_home},
            {'@type': 'ListItem', 'position': 2, 'name': 'Berita',
             'item': bpf_home.rstrip('/') + '/berita'},
            {'@type': 'ListItem', 'position': 3, 'name': (title or '')[:80]},
        ],
    })

    # --- 3. WebSite + SearchAction ---
    schemas.append({
        '@context': 'https://schema.org',
        '@type': 'WebSite',
        'name': 'BPFWorkHub News',
        'url': bpf_home,
        'potentialAction': {
            '@type': 'SearchAction',
            'target': bpf_home.rstrip('/') + '/?s={search_term_string}',
            'query-input': 'required name=search_term_string',
        },
    })

    return schemas


# ===================================================================
# 5. SITEMAP PINGING & PUBLISH TIMING
# ===================================================================

def ping_sitemap(site_url: str) -> List[str]:
    """Notify search engines that the sitemap has been updated.

    Args:
        site_url: Base site URL (sitemap assumed at ``/sitemap.xml``).

    Returns:
        Human-readable status string per search engine, e.g.
        ``["Google: OK", "Bing: HTTP 400"]``.
    """
    results: List[str] = []
    if not site_url:
        return ['ERROR: site_url kosong']

    sitemap_url = site_url.rstrip('/') + '/sitemap.xml'
    encoded = _url_quote(sitemap_url, safe='')
    endpoints = [
        ('Google', f'https://www.google.com/ping?sitemap={encoded}'),
        ('Bing', f'https://www.bing.com/ping?sitemap={encoded}'),
    ]

    for name, url in endpoints:
        try:
            resp = requests.get(
                url,
                timeout=10,
                headers={'User-Agent': 'BPFWorkHub-Scraper/2.0'},
            )
            status = 'OK' if resp.status_code == 200 else f'HTTP {resp.status_code}'
            results.append(f'{name}: {status}')
        except Exception as exc:
            results.append(f'{name}: GAGAL ({exc})')
    return results


def get_optimal_publish_time() -> datetime:
    """Return the next optimal publish datetime.

    Slots tuned for Indonesian finance readership (WIB):
        08:30  pre-market open
        12:30  lunch-break browsing peak
        19:00  evening leisure browsing peak

    A small random jitter (±10 min) keeps the schedule human-like.
    Always returns a future datetime (rolls over to tomorrow 08:30).
    """
    now = datetime.now()
    for hour, minute in OPTIMAL_SLOTS_WIB:
        candidate = now.replace(
            hour=hour, minute=minute,
            second=random.randint(0, 59), microsecond=0,
        ) + timedelta(minutes=random.randint(-10, 10))
        if candidate > now:
            return candidate

    # All slots passed today -> tomorrow's first slot
    tomorrow = now + timedelta(days=1)
    hour, minute = OPTIMAL_SLOTS_WIB[0]
    return tomorrow.replace(hour=hour, minute=minute, second=0, microsecond=0)


def should_publish_today(published_today: Any) -> bool:
    """Decide whether another article may be published today.

    Args:
        published_today: Either
            * ``int``  — number of articles already published today, or
            * iterable — timestamps (datetime objects or ISO strings)
              of today's publications.

    Returns:
        True if under the daily cap AND the minimum inter-post gap is met.
    """
    if isinstance(published_today, (list, tuple, set)):
        entries = list(published_today)
        count = len(entries)
        now = datetime.now()
        for entry in entries:
            ts: Optional[datetime] = entry if isinstance(entry, datetime) else None
            if ts is None:
                try:
                    ts = datetime.fromisoformat(str(entry))
                except (ValueError, TypeError):
                    continue
            if (now - ts).total_seconds() < MIN_PUBLISH_GAP_MINUTES * 60:
                return False  # too soon after last post
    else:
        try:
            count = int(published_today or 0)
        except (TypeError, ValueError):
            count = 0

    return count < MAX_POSTS_PER_DAY


# ===================================================================
# 6. CONTENT UNIQUENESS — Parafrase untuk hindari duplicate
# ===================================================================

#: Synonym mappings untuk content spinning.
_SYNONYMS: Dict[str, List[str]] = {
    'menurut': ['menurut', 'berdasarkan', 'ujar', 'kata'],
    'mengatakan': ['mengatakan', 'menyatakan', 'menuturkan', 'mengungkapkan'],
    'menambahkan': ['menambahkan', 'lalu', 'selanjutnya', 'kemudian'],
    'saat ini': ['saat ini', 'kini', 'sekarang', 'di tengah'],
    'menunjukkan': ['menunjukkan', 'menjelaskan', 'memaparkan', 'menyiratkan'],
    'diperkirakan': ['diperkirakan', 'ditaksir', 'diestimasi', 'kemungkinan'],
    'sebelumnya': ['sebelumnya', 'sejak awal', 'di awal', 'sejak lama'],
    'menjadi': ['menjadi', 'merupakan'],
    'tercatat': ['tercatat', 'terekam', 'menempuh', 'mencapai'],
    'menguat': ['menguat', 'naik', 'melonjak', 'mengalami kenaikan'],
    'melemah': ['melemah', 'turun', 'merosot', 'mengalami penurunan'],
    'fluktuatif': ['fluktuatif', 'bergerak volatil', 'tidak stabil', 'bergerak naik-turun'],
    'optimistis': ['optimistis', 'yakin', 'positif', 'antusias'],
    'pesimistis': ['pesimistis', 'ragu', 'was-was', 'khawatir'],
    'global': ['global', 'internasional', 'dunia', 'mancanegara'],
    'aset': ['aset', 'instrumen', 'komoditas', 'komoditi'],
    'pasar': ['pasar', 'bursa', 'market', 'peringkat'],
    'analisis': ['analisis', 'analisa', 'ulasan', 'tinjauan'],
    'pergerakan': ['pergerakan', 'koreksi', 'gerakan', 'ayunan'],
    'seiring': ['seiring', 'sejalan', 'bersamaan', 'iring-iringan'],
    'terhadap': ['terhadap', 'kepada'],
    'sentimen': ['sentimen', 'suasana pasar', 'psikologi pasar', 'kondisi pasar'],
}


def normalize_title(title: str) -> str:
    """Normalize title for fuzzy duplicate matching."""
    t = (title or '').lower().strip()
    t = re.sub(r'[^a-z0-9\s]', '', t)   # Remove punctuation
    t = re.sub(r'\s+', ' ', t)          # Normalize whitespace
    return t.strip()


def rewrite_content(content: str, title: str = '') -> str:
    """Parafrase konten untuk hindari duplicate content.

    Strategy:
        * Replace one occurrence of each synonym-base per paragraph with a
          random variant (preserving capitalization).
        * Words appearing in the title are PROTECTED (never replaced) so the
          headline/body keyword alignment stays intact for SEO.
        * Short lines (< 30 chars) and short bodies (< 100 chars) untouched.

    Note:
        Operates on plain text — run BEFORE build_article_html().
    """
    if not content or len(content) < 100:
        return content

    # Protect title keywords from being spun away
    protected = set()
    if title:
        for w in re.findall(r'[A-Za-z0-9.$%]+', title):
            if len(w) >= 3:
                protected.add(w.lower())

    paragraphs = content.split('\n')
    rewritten: List[str] = []
    for para in paragraphs:
        para = para.strip()
        if not para or len(para) < 30:
            rewritten.append(para)
            continue

        new_para = para
        for base, variants in _SYNONYMS.items():
            if base in protected:
                continue  # keep title-aligned wording consistent

            pattern = r'\b' + re.escape(base) + r'\b'
            if not re.search(pattern, new_para, flags=re.IGNORECASE):
                continue

            options = [v for v in variants if v.lower() != base.lower()]
            if not options:
                continue
            replacement = random.choice(options)

            def _smart_sub(match: "re.Match[str]", rep: str = replacement) -> str:
                original = match.group(0)
                if original.isupper() and len(original) > 2:
                    return rep.upper()
                if original[0].isupper():
                    return rep[0].upper() + rep[1:]
                return rep

            new_para = re.sub(pattern, _smart_sub, new_para,
                              count=1, flags=re.IGNORECASE)

        rewritten.append(new_para)

    return '\n\n'.join(rewritten)


# ===================================================================
# 7. INTERNAL LINKING
# ===================================================================

#: Indonesian stopwords excluded from internal-link keyword scoring.
_INTERNAL_LINK_STOPWORDS = {
    'dengan', 'adalah', 'untuk', 'dari', 'yang', 'pada', 'akan', 'tidak',
    'dalam', 'juga', 'oleh', 'sebagai', 'tersebut', 'karena', 'agar',
    'masih', 'telah', 'bahkan', 'namun', 'hingga', 'sampai', 'antara',
}


_PARA_BLOCK_RE = re.compile(r'<p\b(?P<attrs>[^>]*)>(?P<inner>.*?)</p>', re.I | re.S)

#: Paragraf non-badan yang tidak boleh diberi tautan internal (header, CTA,
#: disclaimer, daftar isi) — dipakai saat artikel lama belum punya
#: penanda ``bpf-body``.
_SKIP_PARA_MARKERS = (
    'beranda', 'sumber asli', 'mulai trading', 'daftar isi',
    'disclaimer', 'artikel ini dikutip', '📅',
)


def _inside_tag(text: str, pos: int) -> bool:
    """True bila ``pos`` berada di dalam tag HTML (bukan teks)."""
    return text.rfind('<', 0, pos) > text.rfind('>', 0, pos)


def _inside_element(text: str, pos: int, tag: str) -> bool:
    """True bila ``pos`` berada di antara ``<tag>`` dan ``</tag>``."""
    open_re = re.compile(rf'<{tag}\b', re.I)
    close_re = re.compile(rf'</{tag}\s*>', re.I)
    last_open = max((m.start() for m in open_re.finditer(text, 0, pos)), default=-1)
    last_close = max((m.start() for m in close_re.finditer(text, 0, pos)), default=-1)
    return last_open > last_close


def _linkable_paragraphs(html_content: str) -> List[Tuple[int, int, str]]:
    """Paragraf yang aman diberi tautan internal: ``(start, end, inner)``.

    Utamakan paragraf badan artikel (``class="bpf-body"`` dari
    :func:`build_article_html`). Untuk artikel lama tanpa penanda itu,
    pakai paragraf yang belum berisi tautan. Paragraf header/CTA, heading,
    dan isi ``<script>`` tidak pernah dipilih.
    """
    marked: List[Tuple[int, int, str]] = []
    fallback: List[Tuple[int, int, str]] = []
    for m in _PARA_BLOCK_RE.finditer(html_content):
        attrs = (m.group('attrs') or '').lower()
        inner = m.group('inner') or ''
        span = (m.start('inner'), m.end('inner'), inner)
        if 'bpf-body' in attrs:
            marked.append(span)
        elif '<a ' not in inner.lower() and '</a>' not in inner.lower():
            text = re.sub(r'<[^>]+>', ' ', inner).lower()
            if not any(marker in text for marker in _SKIP_PARA_MARKERS):
                fallback.append(span)
    return marked or fallback


def _link_phrase_in_paragraph(html_content: str, start: int, end: int,
                              phrase: str, link: str) -> Tuple[str, bool]:
    """Sisipkan satu tautan pada kemunculan ``phrase`` di dalam paragraf.

    Hanya teks biasa yang ditautkan: bukan di dalam tag, bukan di dalam
    tautan yang sudah ada. Mengembalikan ``(html_baru, berhasil)``.
    """
    inner = html_content[start:end]
    for match in re.finditer(r'\b' + re.escape(phrase) + r'\b', inner, re.I):
        pos = match.start()
        if _inside_tag(inner, pos) or _inside_element(inner, pos, 'a'):
            continue
        anchor = f'<a href="{_esc(link, quote=True)}">{_esc(match.group(0))}</a>'
        new_inner = inner[:pos] + anchor + inner[match.end():]
        return html_content[:start] + new_inner + html_content[end:], True
    return html_content, False


def sanitize_meta_text(text: str) -> str:
    """Rapikan teks untuk meta description Rank Math.

    Rank Math memproses nilai meta lewat ``preg_replace``; tanda ``$``
    diikuti angka (mis. ``US$3.641``) diperlakukan sebagai backreference
    dan hilang. Ganti ke bentuk ``USD 3.641`` yang aman sekaligus lebih
    jelas dibaca.
    """
    value = str(text or '')
    value = re.sub(r'US\$\s*', 'USD ', value, flags=re.IGNORECASE)
    value = re.sub(r'\$(?=\d)', 'USD ', value)
    return value


def auto_internal_links(html_content: str,
                        all_articles: List[Dict[str, Any]],
                        current_title: str = '',
                        max_links: int = 3) -> Tuple[str, List[Dict[str, str]]]:
    """Automatically insert contextual internal links to related articles.

    Scoring: word-overlap (≥5-char, non-stopword) between each candidate
    article title and the visible text of the article body. Anchors are
    matched as contiguous phrases from the candidate title found inside
    body paragraphs — never inside a tag, an existing link, or a script.

    Args:
        html_content:  Rendered article HTML.
        all_articles:  List of dicts with at least ``title`` and ``link``/``url``.
        current_title: Title of the current article (skipped as candidate).
        max_links:     Maximum number of internal links to insert.

    Returns:
        (updated_html, list_of_inserted_link_dicts)
    """
    inserted: List[Dict[str, str]] = []
    if not html_content or not all_articles:
        return html_content, inserted

    current_norm = normalize_title(current_title) if current_title else ''
    paragraphs = _linkable_paragraphs(html_content)
    if not paragraphs:
        return html_content, inserted

    text_only = ' '.join(re.sub(r'<[^>]+>', ' ', inner) for _s, _e, inner in paragraphs)
    text_only = re.sub(r'\s+', ' ', text_only).lower()

    # --- Score candidate articles by keyword overlap -----------------
    scored: List[Tuple[int, str, str]] = []  # (overlap, title, link)
    candidate_links: set = set()
    for art in all_articles:
        raw_title = art.get('title')
        if isinstance(raw_title, dict):
            raw_title = raw_title.get('rendered') or raw_title.get('raw') or ''
        art_title = re.sub(r'<[^>]+>', '', _unescape(str(raw_title or ''))).strip()
        if not art_title:
            continue
        if current_norm and normalize_title(art_title) == current_norm:
            continue  # never self-link
        link = (art.get('link') or art.get('url') or '').strip()
        if not link:
            continue
        candidate_links.add(link)
        # Jangan menautkan ke artikel yang sudah ditautkan di konten ini.
        if f'href="{_esc(link, quote=True)}"' in html_content:
            continue

        title_words = set(
            w for w in re.findall(r'[a-z]{5,}', normalize_title(art_title))
            if w not in _INTERNAL_LINK_STOPWORDS
        )
        overlap = sum(1 for w in title_words if w in text_only)
        if overlap >= 1:
            scored.append((overlap, art_title, link))

    scored.sort(key=lambda x: (-x[0], x[1]))

    # Idempoten: hitung tautan artikel yang sudah ada, sisakan kuota.
    existing_internal = sum(
        1 for href in re.findall(r'href="([^"]+)"', html_content)
        if href in candidate_links
    )
    remaining = max(0, max_links - existing_internal)
    if not remaining:
        return html_content, inserted

    # --- Insert links ------------------------------------------------
    used_anchors: set = set()
    links_added = 0
    for _overlap, art_title, link in scored:
        if links_added >= remaining:
            break

        words = [w for w in art_title.split() if len(w) >= 4]
        target_phrase = ''
        # Prefer longer (more specific) phrases; fall back to shorter ones.
        for n in range(min(len(words), 6), 2, -1):
            for i in range(len(words) - n + 1):
                phrase = ' '.join(words[i:i + n])
                key = phrase.lower()
                if key in used_anchors:
                    continue
                if key in text_only:
                    target_phrase = phrase
                    break
            if target_phrase:
                break

        if not target_phrase:
            continue

        # Ulangi pencarian paragraf: offset berubah setelah tiap penyisipan.
        for start, end, _inner in _linkable_paragraphs(html_content):
            new_html, ok = _link_phrase_in_paragraph(
                html_content, start, end, target_phrase, link
            )
            if ok:
                html_content = new_html
                used_anchors.add(target_phrase.lower())
                inserted.append({
                    'anchor': target_phrase,
                    'url': link,
                    'title': art_title,
                })
                links_added += 1
                break

    return html_content, inserted


# ===================================================================
# 8. PERFORMANCE ANALYTICS
# ===================================================================

_MAX_ANALYTICS_RECORDS = 5000


def track_performance(post_id: Any, site_name: str, title: str,
                      **extra_metrics: Any) -> None:
    """Record a published post for performance analytics.

    Appends a timestamped record to ``SEO_ANALYTICS_FILE`` (path from
    package ``__init__.py``). Thread-safe; file capped at
    ``_MAX_ANALYTICS_RECORDS`` entries.

    Args:
        post_id:       WordPress post ID (or local ID).
        site_name:     Target site identifier.
        title:         Published article title.
        **extra_metrics: Optional extras (seo_score, word_count, ...).
    """
    record: Dict[str, Any] = {
        'post_id': post_id,
        'site_name': site_name,
        'title': title,
        'timestamp': datetime.now().isoformat(timespec='seconds'),
    }
    record.update(extra_metrics)

    with _LOCK:
        records = _load_json(SEO_ANALYTICS_FILE, [])
        if not isinstance(records, list):
            records = []
        records.append(record)
        if len(records) > _MAX_ANALYTICS_RECORDS:
            records = records[-_MAX_ANALYTICS_RECORDS:]
        _save_json(SEO_ANALYTICS_FILE, records)


def get_analytics(date_from: Any = None, date_to: Any = None) -> Dict[str, Any]:
    """Aggregate publishing analytics, optionally filtered by date range.

    Args:
        date_from: ``datetime`` or ISO string (inclusive lower bound).
        date_to:   ``datetime`` or ISO string (inclusive upper bound).

    Returns:
        Dict with totals, per-site breakdown, per-day breakdown, period,
        and the latest raw records.
    """

    def _parse(value: Any) -> Optional[datetime]:
        if isinstance(value, datetime):
            return value
        if value is None:
            return None
        try:
            return datetime.fromisoformat(str(value))
        except (ValueError, TypeError):
            return None

    df = _parse(date_from)
    dt_to = _parse(date_to)

    records = _load_json(SEO_ANALYTICS_FILE, [])
    if not isinstance(records, list):
        records = []

    filtered: List[Dict[str, Any]] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        ts = _parse(rec.get('timestamp'))
        if ts is None:
            continue
        if df and ts < df:
            continue
        if dt_to and ts > dt_to:
            continue
        filtered.append(rec)

    total = len(filtered)
    by_site: Dict[str, int] = {}
    by_day: Dict[str, int] = {}
    for rec in filtered:
        site = rec.get('site_name') or 'unknown'
        by_site[site] = by_site.get(site, 0) + 1
        day = str(rec.get('timestamp', ''))[:10]
        by_day[day] = by_day.get(day, 0) + 1

    return {
        'total_posts': total,
        'total_articles': total,
        'posts_by_site': by_site,
        'by_site': by_site,
        'posts_by_day': dict(sorted(by_day.items())),
        'by_date': dict(sorted(by_day.items())),
        'period': {
            'from': df.isoformat() if df else None,
            'to': dt_to.isoformat() if dt_to else None,
        },
        'latest': filtered[-20:],
    }


# ===================================================================
# 9. JSON CACHE (file-based, TTL 30s)
# ===================================================================

class JsonCache:
    """Simple file-based JSON cache with TTL (default 30 seconds).

    Each key maps to one JSON file inside ``cache_dir`` (filename is an
    MD5 digest of the key). Writes are atomic (tmp + ``os.replace``);
    expired entries are removed lazily on read or via :meth:`prune_expired`.

    Usage::

        cache = JsonCache()                     # CACHE_DIR, 30s TTL
        rates = cache.get('fx-rates')
        if rates is None:
            rates = fetch_rates()
            cache.set('fx-rates', rates)

        # Or one-liner:
        rates = cache.get_or_set('fx-rates', fetch_rates)
    """

    def __init__(self, cache_dir: Optional[str] = None,
                 ttl_seconds: Optional[int] = None) -> None:
        self.cache_dir = cache_dir or CACHE_DIR
        ttl = ttl_seconds if ttl_seconds is not None else CACHE_TTL_SECONDS
        self.ttl_seconds = max(int(ttl), 1)
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
        except OSError:
            pass

    # -- internals ----------------------------------------------------

    def _path_for(self, key: str) -> str:
        digest = hashlib.md5(str(key).encode('utf-8')).hexdigest()
        return os.path.join(self.cache_dir, f"{digest}.json")

    @staticmethod
    def _now() -> float:
        return time.time()

    # -- public API ---------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """Return cached value if fresh, else ``default`` (lazy-expire)."""
        path = self._path_for(key)
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                payload = json.load(fh)
            stored_at = float(payload.get('_ts', 0))
            if self._now() - stored_at <= self.ttl_seconds:
                return payload.get('value', default)
            # Expired -> remove lazily
            try:
                os.remove(path)
            except OSError:
                pass
        except (FileNotFoundError, json.JSONDecodeError, ValueError, OSError):
            pass
        return default

    def set(self, key: str, value: Any) -> bool:
        """Store ``value`` under ``key`` with a fresh timestamp."""
        path = self._path_for(key)
        payload = {'_ts': self._now(), 'key': str(key), 'value': value}
        tmp_path = f"{path}.tmp"
        try:
            with open(tmp_path, 'w', encoding='utf-8') as fh:
                json.dump(payload, fh, ensure_ascii=False)
            os.replace(tmp_path, path)
            return True
        except (OSError, TypeError, ValueError):
            return False

    def get_or_set(self, key: str, factory: Callable[[], Any],
                   default: Any = None) -> Any:
        """Return cached value, or compute via ``factory()`` and cache it."""
        cached = self.get(key)
        if cached is not None:
            return cached
        try:
            value = factory()
        except Exception:
            return default
        self.set(key, value)
        return value

    def delete(self, key: str) -> bool:
        """Remove a single cache entry."""
        try:
            os.remove(self._path_for(key))
            return True
        except OSError:
            return False

    def clear(self) -> int:
        """Remove ALL cache files. Returns number removed."""
        removed = 0
        try:
            names = os.listdir(self.cache_dir)
        except OSError:
            return 0
        for name in names:
            if name.endswith('.json'):
                try:
                    os.remove(os.path.join(self.cache_dir, name))
                    removed += 1
                except OSError:
                    pass
        return removed

    def prune_expired(self) -> int:
        """Delete only expired entries. Returns number pruned."""
        pruned = 0
        try:
            names = os.listdir(self.cache_dir)
        except OSError:
            return 0
        for name in names:
            if not name.endswith('.json'):
                continue
            path = os.path.join(self.cache_dir, name)
            try:
                with open(path, 'r', encoding='utf-8') as fh:
                    stored_at = float(json.load(fh).get('_ts', 0))
                if self._now() - stored_at > self.ttl_seconds:
                    os.remove(path)
                    pruned += 1
            except (OSError, ValueError, json.JSONDecodeError):
                pass
        return pruned


#: Shared default cache instance (30s TTL, CACHE_DIR from __init__.py).
default_cache = JsonCache()
