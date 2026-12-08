import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.route_corridors import (  # noqa: E402
    DEFAULT_CORRIDORS,
    normalize_corridor_name,
    resolve_corridor,
)


def test_default_corridors_32_termasuk_luar_kota():
    assert len(DEFAULT_CORRIDORS) == 32
    assert 'Luar Kota' in DEFAULT_CORRIDORS
    assert 'Perak' in DEFAULT_CORRIDORS


def test_normalize_case_dan_spasi():
    assert normalize_corridor_name('  KENJERAN ') == 'kenjeran'
    assert normalize_corridor_name('Mayjen   S') == 'mayjen s'


def test_resolve_nama_dan_alias():
    rows = [{'id': 7, 'name': 'Perak', 'aliases': ['perak barat']}]
    assert resolve_corridor('PERAK', rows)['id'] == 7
    assert resolve_corridor('perak barat', rows)['id'] == 7
    assert resolve_corridor('tidak ada', rows) is None
