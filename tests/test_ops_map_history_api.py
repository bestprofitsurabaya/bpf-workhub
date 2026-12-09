"""Tes endpoint peta — layer riwayat kunjungan (APP 2.0)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.log = []
        self.rowcount = 0

    def execute(self, sql, params=None):
        self.log.append((sql, params or ()))

    def fetchall(self):
        sql = self.log[-1][0] if self.log else ''
        if 'FROM appointments a' in sql:
            return self.db.get('history', [])
        if 'appointment_id IN (' in sql:
            return self.db.get('history_checkins', [])
        return []

    def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.cursors = []

    def cursor(self, dictionary=True):
        cur = FakeCursor(self.db)
        self.cursors.append(cur)
        return cur

    def close(self):
        pass


HISTORY_ROW = {
    'id': 275, 'display_id': 'APP-275',
    'appointment_date': '2026-12-08', 'visit_time': None, 'sesi': '1',
    'status': 'completed',
    'nasabah_name': 'Vivi', 'alamat': 'Pakuwon',
    'area': 'Surabaya Timur', 'marketing_name': 'YUSIE',
    'marketing_username': 'marketing_yusie_sby', 'marketing_member': '',
    'driver_name': None, 'nopol': None,
    'visit_result': 'gagal', 'visit_note': 'Tidak ketemu',
    'completed_at': '2026-12-08 09:00:00', 'lat': -7.27, 'lng': 112.81,
    'raw_hasil': 'TIDAK KETEMU', 'raw_catat': '-', 'raw_driver': '',
    'raw_plat': '', 'raw_jalur': 'Pakuwon', 'raw_tujuan': '',
}


def _client(monkeypatch, db):
    import modules.routes_appointments as ra
    import modules.config as mc

    conn = FakeConn(db)
    monkeypatch.setattr(ra, 'get_db_connection', lambda: conn)
    monkeypatch.setattr(mc, 'get_db_connection', lambda: conn)
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    ra.register_appointment_routes(app)
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_role'] = 'admin'
        session['user_name'] = 'admin'
        session['full_name'] = 'Admin'
    return client, conn


def _find_sql(conn, needle):
    for cursor in conn.cursors:
        for sql, params in cursor.log:
            if needle in sql:
                return sql, params
    raise AssertionError(f'SQL tidak ditemukan: {needle}')


def test_rentang_dan_filter_riwayat_dikirim_ke_query(monkeypatch):
    client, conn = _client(monkeypatch, {'history': [HISTORY_ROW]})

    r = client.get(
        '/api/ops/map?date=2026-12-08'
        '&history_from=2026-12-02&history_to=2026-12-08'
        '&history_marketing=Yusie&history_result=gagal&history_q=Pakuwon')

    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    assert body['history'][0]['legacy']['hasil'] == 'TIDAK KETEMU'
    assert body['history_meta'] == {
        'from': '2026-12-02', 'to': '2026-12-08',
        'count': 1, 'hidden': '',
    }

    sql, params = _find_sql(conn, 'FROM appointments a')
    assert 'a.appointment_date BETWEEN %s AND %s' in sql
    assert "a.status = 'completed'" in sql
    assert 'a.lat IS NOT NULL' in sql
    assert 'a.lng IS NOT NULL' in sql
    assert 'NOT (a.lat = 0 AND a.lng = 0)' in sql
    assert ("NOT (a.appointment_date = %s AND "
            "TRIM(COALESCE(a.driver_name, '')) <> '')") in sql
    assert 'LEFT JOIN legacy_app_visits' in sql
    assert 'LOCATE(LOWER(%s)' in sql
    assert params[:3] == ('2026-12-02', '2026-12-08', '2026-12-08')
    assert 'yusie' in params
    assert 'gagal' in params
    assert 'pakuwon' in params


def test_filter_kendaraan_menyembunyikan_riwayat(monkeypatch):
    client, conn = _client(monkeypatch, {'history': [HISTORY_ROW]})

    r = client.get('/api/ops/map?date=2026-12-08&driver=BUDI')

    assert r.status_code == 200
    body = r.get_json()
    assert body['history'] == []
    assert body['history_meta']['hidden'] == 'filter_kendaraan'
    assert not any('FROM appointments a' in sql
                   for cursor in conn.cursors
                   for sql, _ in cursor.log)


def test_rentang_lebih_31_hari_ditolak_400(monkeypatch):
    client, _ = _client(monkeypatch, {})

    r = client.get(
        '/api/ops/map?date=2026-12-08'
        '&history_from=2026-10-01&history_to=2026-12-08')

    assert r.status_code == 400
    assert 'maksimal 31 hari' in r.get_json()['msg']


def test_hasil_riwayat_tidak_valid_ditolak_400(monkeypatch):
    client, _ = _client(monkeypatch, {})

    r = client.get('/api/ops/map?date=2026-12-08&history_result=entah')

    assert r.status_code == 400
    assert 'Hasil riwayat tidak valid' in r.get_json()['msg']
