import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from scripts.bump_version import BumpError, bump, stamp_version, validate_version  # noqa: E402
from modules.version_stamp import check_all  # noqa: E402

FIXTURES = {
    'modules/company_identity.py':
        "IDENTITY_DEFAULTS = {\n    'system_version': 'v2.141.0',\n}\n",
    'modules/pdf_generator.py':
        "SYSTEM_VERSION = 'BPF WorkHub v2.141.0'\n",
    'frontend/src/stores/identity.js':
        "export const identity = {\n  system_version: 'v2.141.0',\n}\n",
    'frontend/public/sw.js':
        "const CACHE = 'bpf-spa-20261207-v2.141.0';\n",
    'CHANGELOG.md':
        "# Changelog\n\n## v2.142.0 — 7 Desember 2026\n\n- isi\n\n"
        "## v2.141.0 — 7 Desember 2026\n",
    'docs/internal/USER_LIST.md':
        "# Daftar User v2.141.0\n",
    'guides/USER_GUIDE.md':
        "# Panduan v2.141.0\n",
}


def _tree(root: Path, changelog: str | None = None, sw: str | None = None) -> None:
    for rel, content in FIXTURES.items():
        if rel == 'CHANGELOG.md' and changelog is not None:
            content = changelog
        if rel == 'frontend/public/sw.js' and sw is not None:
            content = sw
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')


@pytest.mark.parametrize('bad', ['2.142.0', 'v2.142', 'v2.142.0-rc1', ''])
def test_validate_version_rejects_bad_format(bad):
    with pytest.raises(BumpError):
        validate_version(bad)


def test_stamp_version_mengabaikan_versi_di_komentar():
    text = "# catatan lama v2.19.2\nIDENTITY_DEFAULTS = {\n    'system_version': 'v2.141.0',\n}\n"
    assert stamp_version('modules/company_identity.py', text) == 'v2.141.0'
    assert stamp_version('modules/company_identity.py', 'tidak ada stamp') is None


def test_bump_updates_six_points_and_passes_checker(tmp_path):
    _tree(tmp_path)
    changed = bump(tmp_path, 'v2.142.0', '20261208')
    assert set(changed) == {
        'modules/company_identity.py',
        'modules/pdf_generator.py',
        'frontend/src/stores/identity.js',
        'frontend/public/sw.js',
        'docs/internal/USER_LIST.md',
        'guides/USER_GUIDE.md',
    }
    assert 'v2.142.0' in (tmp_path / 'modules/company_identity.py').read_text()
    assert "'bpf-spa-20261208-v2.142.0'" in (tmp_path / 'frontend/public/sw.js').read_text()
    report = check_all(str(tmp_path))
    assert report['all_ok'], report


def test_bump_requires_changelog_entry_first_and_writes_nothing(tmp_path):
    _tree(tmp_path, changelog="# Changelog\n\n## v2.141.0 — 7 Desember 2026\n")
    before = (tmp_path / 'modules/company_identity.py').read_text()
    with pytest.raises(BumpError):
        bump(tmp_path, 'v2.142.0', '20261208')
    assert (tmp_path / 'modules/company_identity.py').read_text() == before


def test_bump_dry_run_writes_nothing(tmp_path):
    _tree(tmp_path)
    before = {p: (tmp_path / p).read_text() for p in FIXTURES}
    changed = bump(tmp_path, 'v2.142.0', '20261208', dry_run=True)
    assert changed
    assert {p: (tmp_path / p).read_text() for p in FIXTURES} == before


def test_bump_is_idempotent(tmp_path):
    _tree(tmp_path)
    bump(tmp_path, 'v2.142.0', '20261208')
    assert bump(tmp_path, 'v2.142.0', '20261208') == []


def test_bump_aborts_when_a_point_is_unparseable(tmp_path):
    _tree(tmp_path, sw="const CACHE = 'bukan-format-yang-benar';\n")
    before = (tmp_path / 'modules/company_identity.py').read_text()
    with pytest.raises(BumpError):
        bump(tmp_path, 'v2.142.0', '20261208')
    assert (tmp_path / 'modules/company_identity.py').read_text() == before
