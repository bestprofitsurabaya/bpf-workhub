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


def test_branch_db_disiapkan_untuk_schema_drift():
    # check_schema_drift.py memeriksa semua cabang aktif; CI hanya men-seed
    # master, jadi skema harus disalin ke DB cabang (JKT, JKT2).
    assert 'Seed branch DBs from master schema' in CI
    assert 'mariadb-dump' in CI or 'mysqldump' in CI


def test_user_ci_punya_izin_db_scratch():
    # tests/test_swap_db_v2132.py membuat/menghapus DB bpf_test_swap_<hex>
    # memakai koneksi master; user aplikasi butuh izin pada pola itu.
    assert 'bpf_test_swap_%' in CI
    assert 'GRANT ALL PRIVILEGES' in CI


def test_user_ci_bisa_baca_db_cabang():
    # check_schema_drift.py membaca information_schema tiap DB cabang dengan
    # koneksi bpf_user; MariaDB hanya menampilkan DB yang user punya izin.
    assert 'bpf_branch_%' in CI


def test_lint_terpasang_di_ci():
    assert 'Lint (ruff)' in CI
    assert 'ruff check' in CI
    assert 'Lint (ESLint)' in CI
    assert 'npm run lint' in CI
