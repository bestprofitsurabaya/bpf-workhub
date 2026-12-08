from pathlib import Path

CI = Path('.github/workflows/ci.yml').read_text(encoding='utf-8')


def test_seed_memakai_skip_ssl_dan_root():
    seed = CI.split('Seed master DB from init.sql', 1)[1]
    assert '--skip-ssl' in seed
    assert '-u root -pci_root_pass_x9' in seed


def test_ci_berjalan_di_branch_feat():
    assert "'feat/**'" in CI


def test_permission_read_only():
    assert 'permissions:' in CI
    assert 'contents: read' in CI


def test_ada_concurrency_dan_timeout():
    assert 'concurrency:' in CI
    assert CI.count('timeout-minutes:') == 4


def test_pip_cache_aktif():
    assert 'cache: pip' in CI
    assert 'cache-dependency-path: requirements.txt' in CI
