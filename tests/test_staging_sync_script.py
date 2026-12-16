import os
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/staging_sync.sh'

# Docker palsu: mencatat setiap panggilan, meniru dump/schema list, dan bisa
# dibuat gagal saat restore untuk menguji pembersihan berkas sementara.
FAKE_DOCKER = r'''#!/usr/bin/env bash
dir="${FAKE_DOCKER_DIR:?}"
printf '%s\n' "$*" >> "$dir/calls.log"
stdin=""
case " $* " in
  *" -i "*) stdin=$(cat) ;;
esac
if [ -n "$stdin" ]; then
  n=$(find "$dir" -maxdepth 1 -name 'stdin-*' | wc -l)
  printf '%s' "$stdin" > "$dir/stdin-$n.txt"
fi
case "$*" in
  *information_schema*) printf 'bpf_asset_system\nbpf_branch_bdg\n' ;;
  *mysqldump*) printf -- '-- MySQL dump\n' ;;
  *"DROP DATABASE"*) : ;;
  *)
    if [ "${FAKE_FAIL_RESTORE:-0}" = "1" ] && printf '%s' "$stdin" | grep -q -- '-- MySQL dump'; then
      echo "restore palsu gagal" >&2
      exit 1
    fi
    ;;
esac
exit 0
'''


def _env(tmp_path, **extra):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir(exist_ok=True)
    fake = bin_dir / 'docker'
    fake.write_text(FAKE_DOCKER)
    fake.chmod(0o755)
    (tmp_path / 'tmp').mkdir(exist_ok=True)
    env = dict(
        os.environ,
        PATH=f'{bin_dir}:{os.environ["PATH"]}',
        FAKE_DOCKER_DIR=str(tmp_path),
        TMPDIR=str(tmp_path / 'tmp'),
        PROD_DB_CONTAINER='bpf-workhub-db',
        STAGING_DB_CONTAINER='bpf-workhub-staging-db',
    )
    env.update(extra)
    return env


def _run(tmp_path, **extra):
    return subprocess.run(['bash', str(SCRIPT)], env=_env(tmp_path, **extra),
                          capture_output=True, text=True)


def _stdin_texts(tmp_path):
    return [p.read_text() for p in sorted(tmp_path.glob('stdin-*.txt'))]


def test_tolak_bila_target_sama_dengan_produksi(tmp_path):
    r = _run(tmp_path, PROD_DB_CONTAINER='bpf-workhub-db',
             STAGING_DB_CONTAINER='bpf-workhub-db')
    assert r.returncode != 0
    assert 'menolak' in (r.stdout + r.stderr).lower()
    assert not (tmp_path / 'calls.log').exists(), 'docker tidak boleh dipanggil'


def test_tolak_bila_target_bukan_pola_staging(tmp_path):
    r = _run(tmp_path, STAGING_DB_CONTAINER='bpf-workhub-web')
    assert r.returncode != 0
    assert 'menolak' in (r.stdout + r.stderr).lower()
    assert not (tmp_path / 'calls.log').exists(), 'docker tidak boleh dipanggil'


def test_salinan_berhasil_dan_password_di_escape(tmp_path):
    r = _run(tmp_path, MYSQL_PASSWORD="abc'def\\ghi", DB_USER='bpf_user')
    assert r.returncode == 0, r.stdout + r.stderr
    grant = [s for s in _stdin_texts(tmp_path) if 'CREATE USER' in s]
    assert grant, 'perintah GRANT tidak terkirim'
    assert "IDENTIFIED BY 'abc\\'def\\\\ghi'" in grant[0]
    assert "abc'def" not in grant[0], 'kutip tidak di-escape'
    dump = [s for s in _stdin_texts(tmp_path) if '-- MySQL dump' in s]
    assert dump, 'dump tidak di-restore ke staging'


def test_gagal_restore_tidak_meninggalkan_berkas_sementara(tmp_path):
    r = _run(tmp_path, MYSQL_PASSWORD='rahasia', FAKE_FAIL_RESTORE='1')
    assert r.returncode != 0
    assert 'GAGAL' in (r.stdout + r.stderr)
    assert list((tmp_path / 'tmp').iterdir()) == [], 'dump sementara harus dihapus'


def test_dump_single_transaction_dan_trap_cleanup():
    s = SCRIPT.read_text()
    assert '--single-transaction' in s
    assert 'trap ' in s and 'rm -f' in s
    assert 'docker exec -i' in s
