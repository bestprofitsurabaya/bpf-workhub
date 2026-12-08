"""Unit Tests — arsip & impor data APP legacy (APP 2.0).

Murni: parser normalisasi dan perencanaan impor tidak menyentuh DB.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.legacy_app import (  # noqa: E402
    archive_items,
    legacy_fingerprint,
    normalize_legacy_result,
    parse_legacy_date,
    parse_legacy_time,
    plan_import,
)


def test_parse_tanggal_dan_jam_legacy():
    assert parse_legacy_date('09/14/22 00:00:00') == '2022-09-14'
    assert parse_legacy_date(' 9/4/2023 ') == '2023-09-04'
    assert parse_legacy_date('bukan tanggal') is None
    assert parse_legacy_date('') is None

    assert parse_legacy_time('12') == '12:00'
    assert parse_legacy_time('1200') == '12:00'
    assert parse_legacy_time('9') == '09:00'
    assert parse_legacy_time('930') == '09:30'
    assert parse_legacy_time('') is None
    assert parse_legacy_time('2500') is None


def test_normalize_hasil():
    assert normalize_legacy_result('TIDAK KETEMU') == 'gagal'
    assert normalize_legacy_result('tidak ketemu') == 'gagal'
    assert normalize_legacy_result('DITEMUI') == 'ditemui'
    assert normalize_legacy_result('PROSPEK') == 'prospek'
    assert normalize_legacy_result('RIZKY') is None
    assert normalize_legacy_result('JALAN SENDIRI') is None
    assert normalize_legacy_result('') is None


CORRIDORS = [
    {'id': 1, 'name': 'Sidoarjo Kota', 'aliases': ['sidoarjo']},
    {'id': 2, 'name': 'Kenjeran', 'aliases': []},
]

MARKETING_MAP = {
    'BPF3 (YUSIE)': 'marketing_yusie_sby',
    'EDI': 'marketing_edi_sby',
}


def _row(**extra):
    row = {
        'MARKETING': 'BPF3 (YUSIE)',
        'JAM': '9',
        'TGL': '09/14/22 00:00:00',
        'NAMA': 'Nasabah A',
        'JALUR': 'SIDOARJO',
        'ALAMAT': 'Jl. Darmo 10',
        'TUJUAN': 'SESI 1',
        'DRIVER': 'BUDI',
        'PLAT MOBIL': 'B 1 X',
        'HASIL': 'TIDAK KETEMU',
        'CATAT': '',
    }
    row.update(extra)
    return row


ROWS = [
    _row(),
    _row(NAMA='Nasabah B', JAM='1200', TUJUAN='sesi 2',
         JALUR='kenjeran', HASIL='DITEMUI'),
    _row(NAMA='Nasabah C', TGL='bukan tanggal'),
    _row(NAMA='Nasabah D', JALUR='Jalur Tidak Dikenal'),
]


def test_plan_import_memisahkan_baris_rusak():
    plan = plan_import(ROWS, CORRIDORS, MARKETING_MAP, existing=set())
    assert len(plan['ready']) == 2
    assert len(plan['quarantine']) == 2
    assert plan['duplicates'] == []
    reasons = ' '.join(' '.join(q['reasons']) for q in plan['quarantine'])
    assert 'tanggal' in reasons.lower()
    assert 'jalur' in reasons.lower()


def test_plan_import_normalisasi_siap_impor():
    plan = plan_import(ROWS, CORRIDORS, MARKETING_MAP, existing=set())
    first = plan['ready'][0]
    assert first['appointment_date'] == '2022-09-14'
    assert first['visit_time'] == '09:00'
    assert first['sesi'] == '1'
    assert first['corridor_id'] == 1
    assert first['marketing_username'] == 'marketing_yusie_sby'
    assert first['visit_result'] == 'gagal'
    second = plan['ready'][1]
    assert second['visit_time'] == '12:00'
    assert second['sesi'] == '2'
    assert second['corridor_id'] == 2
    assert second['visit_result'] == 'ditemui'


def test_plan_import_menandai_duplikat_existing():
    first_fp = legacy_fingerprint(ROWS[0])
    plan = plan_import(ROWS, CORRIDORS, MARKETING_MAP, existing={first_fp})
    assert len(plan['ready']) == 1
    assert len(plan['duplicates']) == 1
    assert plan['duplicates'][0]['fingerprint'] == first_fp


def test_plan_import_menandai_duplikat_dalam_file_yang_sama():
    rows = [_row(), _row(), _row(NAMA='Nasabah Lain')]
    plan = plan_import(rows, CORRIDORS, MARKETING_MAP, existing=set())
    assert len(plan['ready']) == 2
    assert len(plan['duplicates']) == 1
    assert plan['duplicates'][0]['fingerprint'] == legacy_fingerprint(rows[0])


def test_plan_import_marketing_tak_dikenal_karantina():
    rows = [_row(MARKETING='ORANG BARU')]
    plan = plan_import(rows, CORRIDORS, MARKETING_MAP, existing=set())
    assert plan['ready'] == []
    assert 'marketing' in ' '.join(plan['quarantine'][0]['reasons']).lower()


def test_sesi_diturunkan_dari_jam_bila_tujuan_kosong():
    rows = [_row(TUJUAN='', JAM='14')]
    plan = plan_import(rows, CORRIDORS, MARKETING_MAP, existing=set())
    assert plan['ready'][0]['sesi'] == '2'


def test_arsip_mencakup_semua_baris_termasuk_karantina():
    plan = plan_import(ROWS, CORRIDORS, MARKETING_MAP, existing=set())
    assert len(archive_items(plan)) == len(ROWS)


def test_fingerprint_stabil_terhadap_spasi_dan_huruf():
    a = legacy_fingerprint(_row())
    b = legacy_fingerprint(_row(NAMA='  nasabah   a ', ALAMAT='JL.  darmo 10'))
    c = legacy_fingerprint(_row(NAMA='Nasabah Lain'))
    assert a == b
    assert a != c
    assert len(a) == 64


def test_fingerprint_membedakan_jam_dan_hasil():
    base = legacy_fingerprint(_row())
    assert base != legacy_fingerprint(_row(JAM='10'))
    assert base != legacy_fingerprint(_row(JAM='1200'))
    assert base != legacy_fingerprint(_row(HASIL='DITEMUI'))
    assert base != legacy_fingerprint(_row(DRIVER='ANI'))
