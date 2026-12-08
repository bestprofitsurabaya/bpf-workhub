#!/usr/bin/env python3
"""Bump 6 titik stamp mekanis + verifikasi CHANGELOG (v2.142.0).

Titik yang ditulis otomatis:
  1. modules/company_identity.py
  2. modules/pdf_generator.py
  3. frontend/src/stores/identity.js
  4. frontend/public/sw.js  (tanggal YYYYMMDD + versi)
  5. docs/internal/USER_LIST.md
  6. guides/USER_GUIDE.md

CHANGELOG.md sengaja TIDAK ditulis otomatis: isi rilis butuh manusia.
Script menuntut heading `## vX.Y.Z` teratas sudah ada, dan berhenti tanpa
menulis apa pun bila belum — supaya tidak ada stamp setengah jadi.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from modules.version_stamp import check_all  # noqa: E402

VERSION_RE = re.compile(r'^v\d+\.\d+\.\d+$')
CHANGELOG_VERSION_RE = re.compile(r'^##\s+(v\d+\.\d+\.\d+)', re.MULTILINE)
FIRST_VERSION_RE = re.compile(r'v\d+\.\d+\.\d+')


class BumpError(Exception):
    pass


def validate_version(version: str) -> None:
    if not VERSION_RE.match(version or ''):
        raise BumpError(f'versi tidak valid: {version!r} (contoh: v2.142.0)')


def _replace_single(text: str, pattern: str, repl: str, relpath: str) -> str:
    """Ganti tepat satu kemunculan; gagal bila tidak ada atau lebih dari satu."""
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        raise BumpError(
            f'{relpath}: pola harus tepat 1 kemunculan, ditemukan {len(matches)}'
        )
    return re.sub(pattern, repl, text, count=1)


def _replace_first(text: str, pattern: str, repl: str, relpath: str) -> str:
    """Ganti kemunculan pertama (dipakai untuk dokumen yang menyebut versi lama)."""
    new, count = re.subn(pattern, repl, text, count=1)
    if count != 1:
        raise BumpError(f'{relpath}: tidak menemukan versi untuk diganti')
    return new


def _write_company_identity(text: str, version: str, _date: str) -> str:
    return _replace_single(
        text,
        r"('system_version':\s*')(v\d+\.\d+\.\d+)(')",
        rf'\g<1>{version}\g<3>',
        'modules/company_identity.py',
    )


def _write_pdf_generator(text: str, version: str, _date: str) -> str:
    return _replace_single(
        text,
        r"(SYSTEM_VERSION\s*=\s*'BPF WorkHub )(v\d+\.\d+\.\d+)(')",
        rf'\g<1>{version}\g<3>',
        'modules/pdf_generator.py',
    )


def _write_identity_js(text: str, version: str, _date: str) -> str:
    return _replace_single(
        text,
        r"(\bsystem_version:\s*')(v\d+\.\d+\.\d+)(')",
        rf'\g<1>{version}\g<3>',
        'frontend/src/stores/identity.js',
    )


def _write_sw_js(text: str, version: str, date: str) -> str:
    return _replace_single(
        text,
        r"(const CACHE\s*=\s*'bpf-spa-)(\d{8})(-)(v\d+\.\d+\.\d+)(')",
        rf'\g<1>{date}\g<3>{version}\g<5>',
        'frontend/public/sw.js',
    )


def _write_doc(text: str, version: str, _date: str, relpath: str) -> str:
    return _replace_first(text, FIRST_VERSION_RE.pattern, version, relpath)


def _write_user_list(text: str, version: str, date: str) -> str:
    return _write_doc(text, version, date, 'docs/internal/USER_LIST.md')


def _write_user_guide(text: str, version: str, date: str) -> str:
    return _write_doc(text, version, date, 'guides/USER_GUIDE.md')


# path relatif -> writer(text, version, date) -> text
WRITERS = {
    'modules/company_identity.py': _write_company_identity,
    'modules/pdf_generator.py': _write_pdf_generator,
    'frontend/src/stores/identity.js': _write_identity_js,
    'frontend/public/sw.js': _write_sw_js,
    'docs/internal/USER_LIST.md': _write_user_list,
    'guides/USER_GUIDE.md': _write_user_guide,
}

# Pembaca stamp untuk laporan --dry-run. Sengaja memakai pola yang sama
# dengan writer agar tidak tertipu versi lama di komentar.
READERS = {
    'modules/company_identity.py': re.compile(r"'system_version':\s*'(v\d+\.\d+\.\d+)'"),
    'modules/pdf_generator.py': re.compile(r"SYSTEM_VERSION\s*=\s*'BPF WorkHub (v\d+\.\d+\.\d+)'"),
    'frontend/src/stores/identity.js': re.compile(r"\bsystem_version:\s*'(v\d+\.\d+\.\d+)'"),
    'frontend/public/sw.js': re.compile(r"const CACHE\s*=\s*'bpf-spa-\d{8}-(v\d+\.\d+\.\d+)'"),
    'docs/internal/USER_LIST.md': FIRST_VERSION_RE,
    'guides/USER_GUIDE.md': FIRST_VERSION_RE,
}

ALL_FILES = ('CHANGELOG.md', *WRITERS)


def stamp_version(relpath: str, text: str) -> str | None:
    """Versi stamp yang sebenarnya di sebuah file (bukan versi di komentar)."""
    match = READERS[relpath].search(text)
    if not match:
        return None
    return match.group(1) if match.groups() else match.group(0)


def _read_files(root: Path) -> dict[str, str]:
    texts = {}
    for rel in ALL_FILES:
        try:
            texts[rel] = (root / rel).read_text(encoding='utf-8')
        except OSError as exc:
            raise BumpError(f'{rel}: tidak bisa dibaca ({exc})') from exc
    return texts


def bump(root: Path, version: str, date: str, dry_run: bool = False) -> list[str]:
    """Tulis 6 titik stamp. Return path relatif yang berubah (kosong bila no-op)."""
    root = Path(root)
    validate_version(version)
    try:
        _dt.datetime.strptime(date, '%Y%m%d')
    except (TypeError, ValueError) as exc:
        raise BumpError(f'tanggal tidak valid: {date!r} (format YYYYMMDD)') from exc

    texts = _read_files(root)

    changelog = CHANGELOG_VERSION_RE.search(texts['CHANGELOG.md'])
    if not changelog or changelog.group(1) != version:
        found = changelog.group(1) if changelog else 'tidak ada'
        raise BumpError(
            f'CHANGELOG.md belum punya heading "## {version}" di atas '
            f'(ditemukan: {found}). Tulis entri CHANGELOG lebih dulu.'
        )

    new_texts = {}
    changed = []
    for rel, writer in WRITERS.items():
        new_text = writer(texts[rel], version, date)
        if new_text != texts[rel]:
            new_texts[rel] = new_text
            changed.append(rel)

    if not changed:
        return []

    if dry_run:
        return changed

    for rel, new_text in new_texts.items():
        (root / rel).write_text(new_text, encoding='utf-8')

    report = check_all(str(root))
    if not report['all_ok']:
        beda = '; '.join(
            f"{p['file']}={p['value']}" for p in report['points'] if not p['ok']
        )
        raise BumpError(f'stamp tidak konsisten setelah bump: {beda}')

    return changed


def _cmd_check(root: Path) -> int:
    report = check_all(str(root))
    print(f"Versi referensi: {report['version']}")
    for point in report['points']:
        mark = 'OK  ' if point['ok'] else 'BEDA'
        print(f"  [{mark}] {point['name']:<34} {point['file']:<42} {point['value']}")
    if report['all_ok']:
        print('\n✅ Semua titik stamp konsisten.')
        return 0
    print('\n❌ Ada titik stamp yang tidak konsisten.')
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Bump 6 titik stamp versi + cek konsistensi')
    parser.add_argument('version', nargs='?', help='versi baru, mis. v2.142.0')
    parser.add_argument('--date', help='tanggal cache service worker (YYYYMMDD), default hari ini')
    parser.add_argument('--dry-run', action='store_true', help='tampilkan perubahan tanpa menulis')
    parser.add_argument('--check', action='store_true', help='hanya verifikasi 7 titik stamp')
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent

    try:
        if args.check:
            return _cmd_check(root)
        if not args.version:
            raise BumpError('versi wajib diisi (contoh: v2.142.0) atau pakai --check')

        date = args.date or _dt.date.today().strftime('%Y%m%d')
        texts = _read_files(root)
        before = {rel: stamp_version(rel, texts[rel]) for rel in WRITERS}
        changed = bump(root, args.version, date, dry_run=args.dry_run)
        if not changed:
            print(f'Tidak ada perubahan — stamp sudah {args.version}.')
            return 0
        for rel in changed:
            old_version = before.get(rel) or '?'
            prefix = 'DRY-RUN' if args.dry_run else 'UBAH'
            print(f'{prefix} {rel}: {old_version} -> {args.version}')
        return 0
    except BumpError as exc:
        print(f'GAGAL: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
