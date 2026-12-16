import os
import pathlib
import subprocess

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'scripts/staging_sync.sh'


def test_tolak_bila_target_sama_dengan_produksi():
    env = dict(os.environ, PROD_DB_CONTAINER='bpf-workhub-db',
               STAGING_DB_CONTAINER='bpf-workhub-db')
    r = subprocess.run(['bash', str(SCRIPT)], env=env, capture_output=True, text=True)
    assert r.returncode != 0
    assert 'menolak' in (r.stdout + r.stderr).lower()


def test_dump_single_transaction_dan_trap_cleanup():
    s = SCRIPT.read_text()
    assert '--single-transaction' in s
    assert 'trap ' in s and 'rm -f' in s
    assert 'docker exec -i' in s
