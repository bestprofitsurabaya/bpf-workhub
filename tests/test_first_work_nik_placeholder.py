"""BW-15/v2.151.0 — NIK placeholder ditolak di FirstWork, rekrutmen, dan impor.

Test tanpa DB: memastikan validasi menolak sebelum sentuh database dan
pesan error tetap jelas. `nik_raw` tetap disimpan pada baris hasil impor?
Tidak — baris placeholder tidak dibuat sama sekali.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask  # noqa: E402

from modules import helpers as hp  # noqa: E402
from modules import routes_first_work as fw  # noqa: E402

DUMMY = ('1234567891234567', '1234567891235456', '0000000000000000',
         '1234567812345678')


def test_check_nik_placeholder_tanpa_db():
    hp._get_redis = lambda: None
    hp._counter_mem.clear()

    def _boom():
        raise AssertionError('DB tidak boleh disentuh untuk NIK placeholder')

    fw.get_master_connection = _boom
    app = Flask(__name__)
    app.secret_key = 'test'
    fw.register_first_work_routes(app)
    c = app.test_client()
    for nik in DUMMY:
        r = c.get('/api/first-work/check-nik',
                  query_string={'nik': nik},
                  headers={'X-Real-IP': '203.0.113.9'})
        assert r.status_code == 200
        assert r.get_json() == {'status': 'success', 'valid': False,
                                'exists': False}, nik


def test_normalize_row_impor_unitedw_menolak_dummy(tmp_path):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
    import import_unitedw_firstwork as imp

    row = {
        'NIK KTP': '1234567891234567',
        'Nama Lengkap': 'Contoh Uji',
        'ID FP': 'FP-1',
        'Cabang': 'SBY',
    }
    assert imp.normalize_row(row, {e: 0 for e in ('',)}, {'': 0}) is None


def test_pesan_error_cv_menyebut_nik():
    from modules import routes_cv_online as cv
    base = {
        'sumber_informasi': 'Instagram', 'diundang_oleh': 'EF 1',
        'user_ef': 'EF 1', 'kontak_serumah': 'Ibu, 0812, IRT, Jl 1',
        'kontak_tidak_serumah': 'Budi, 0812, Karyawan, Jl 2',
        'nama': 'Budi Santoso', 'tempat_lahir': 'Surabaya',
        'tanggal_lahir': '1995-01-19', 'jenis_kelamin': 'Pria',
        'domisili': 'JAWA TIMUR', 'alamat': 'Jl Contoh 1',
        'no_hp': '081211112222', 'pendidikan_terakhir': 'SMA',
    }
    data, err = cv.validate_payload({**base, 'nik': '1234567891234567'})
    assert data is None
    assert 'NIK' in err
