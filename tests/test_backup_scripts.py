"""Kontrak skrip backup (v2.151.0 — backup terenkripsi GPG).

Tes ini tidak menjalankan mysqldump/mysql. Yang dikunci adalah kontrak yang
mudah rusak tanpa terlihat: sintaks POSIX sh, flag enkripsi, verifikasi paket
GPG tanpa kunci privat, pola retensi yang mencakup file .gpg, dan drill
restore yang tidak berbohong saat backup terenkripsi.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'


def _read(name):
    return (SCRIPTS / name).read_text(encoding='utf-8')


@pytest.mark.skipif(shutil.which('sh') is None, reason='sh tidak tersedia')
@pytest.mark.parametrize('name', [
    'backup-db.sh',
    'backup-freshness-check.sh',
    'restore-test.sh',
])
def test_scripts_are_posix_syntax_clean(name):
    result = subprocess.run(
        ['sh', '-n', str(SCRIPTS / name)],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_backup_encrypts_with_gpg_and_keeps_plaintext_on_failure():
    text = _read('backup-db.sh')
    assert '--encrypt' in text
    assert '--recipient "$GPG_RECIPIENT"' in text
    # Jangan pernah menghapus satu-satunya salinan bila enkripsi gagal.
    assert 'plaintext dipertahankan' in text
    assert 'chmod 600' in text


def test_gpg_packet_check_uses_list_only():
    """`--list-packets` saja mencoba dekripsi dan gagal tanpa kunci privat."""
    for name in ('backup-db.sh', 'backup-freshness-check.sh'):
        text = _read(name)
        for line in text.splitlines():
            if '--list-packets' in line:
                assert '--list-only' in line, f'{name}: {line.strip()}'


def test_retention_and_status_include_encrypted_files():
    text = _read('backup-db.sh')
    assert "bpf_*.sql.gz*" in text
    # Pola lama tanpa bintang tidak boleh tersisa: file .gpg akan lolos retensi.
    assert "-name 'bpf_*.sql.gz'" not in text


def test_freshness_check_verifies_gpg_structure():
    text = _read('backup-freshness-check.sh')
    assert '*.gpg)' in text
    assert '--list-packets --list-only' in text
    assert 'gzip -t' in text


def test_restore_drill_skips_encrypted_without_private_key():
    text = _read('restore-test.sh')
    assert '*.gpg)' in text
    assert 'SKIP' in text
    assert 'docs/internal/BACKUP.md' in text


def test_backup_image_has_gnupg():
    dockerfile = ROOT / 'Dockerfile.backup'
    assert dockerfile.exists()
    text = dockerfile.read_text(encoding='utf-8')
    assert 'FROM mariadb:10.11' in text
    assert 'gnupg' in text
