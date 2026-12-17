"""Regression test — /uploads/<file> (v2.37.2).

Bug: commit 584ba88 (hardening Ox Alpha) menambah auth check yang memakai
`session`, tapi `session` tidak di-import di routes_driver.py → setiap
GET /uploads/ meledak NameError (500) dan SEMUA foto bukti (air minum,
trip, disp, overtime) tidak pernah tampil di UI.

Test ini mengunci perbaikannya:
- tanpa sesi        → 401 (bukan 500) — IDOR guard tetap terpasang;
- sesi back-office  → 200 + header hardening (nosniff + inline);
- sesi driver PWA   → 200 hanya untuk file trip miliknya sendiri;
  file WTR/back-office → 403 (audit BW-05).

Jalankan: python3 -m pytest tests/test_uploads_auth.py -v
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from flask import Flask

from modules.routes_driver import register_driver_routes  # noqa: E402

# JPEG 1x1 minimal (magic bytes valid — cukup untuk send_from_directory)
JPEG_1PX = bytes.fromhex(
    "ffd8ffe000104a46494600010100000100010000"
    "ffdb004300080606070605080707070909080a0c140d0c0b0b0c1912130f141d1a"
    "1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e"
    "333432ffd9"
)


@pytest.fixture()
def client(tmp_path):
    app = Flask(__name__)
    app.secret_key = "test-secret"
    up = tmp_path / "uploads"
    up.mkdir()
    (up / "WTR_TEST_1.jpeg").write_bytes(JPEG_1PX)
    (up / "agenda").mkdir()
    (up / "agenda" / "agenda_uji.png").write_bytes(JPEG_1PX)
    app.config["UPLOAD_FOLDER"] = str(up)
    app.config["TESTING"] = True
    register_driver_routes(app, None)  # socketio None — hanya dipakai di handler lain
    with app.test_client() as c:
        yield c


def _signed_url(path, ttl=600):
    from flask import Flask as _F
    from modules import signed_urls
    a = _F(__name__)
    a.secret_key = "test-secret"
    with a.app_context():
        return signed_urls.sign_upload_url(path, ttl=ttl)


def test_tanpa_sesi_401_bukan_500(client):
    """Tanpa login harus 401 — regression NameError (dulu 500)."""
    r = client.get("/uploads/WTR_TEST_1.jpeg")
    assert r.status_code == 401, (r.status_code, r.get_data(as_text=True)[:120])


def test_sesi_backoffice_200(client):
    """Finance/admin login → foto terkirim + header hardening utuh."""
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    r = client.get("/uploads/WTR_TEST_1.jpeg")
    assert r.status_code == 200
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert "inline" in r.headers.get("Content-Disposition", "")
    assert r.data.startswith(b"\xff\xd8")


def test_sesi_driver_pwa_403_untuk_file_wtr(client):
    """BW-05: driver tidak boleh membaca bukti WTR/back-office."""
    with client.session_transaction() as s:
        s["driver_name"] = "AKHAD"
        s["user_role"] = "driver"
        s["user_name"] = "AKHAD"
    r = client.get("/uploads/WTR_TEST_1.jpeg")
    assert r.status_code == 403


def _driver_client(tmp_path, monkeypatch, owns):
    import modules.routes_driver as rd

    app = Flask(__name__)
    app.secret_key = "test-secret"
    up = tmp_path / "uploads"
    up.mkdir(exist_ok=True)
    (up / "TRIP_OWN.jpeg").write_bytes(JPEG_1PX)
    app.config["UPLOAD_FOLDER"] = str(up)
    app.config["TESTING"] = True

    class FakeCursor:
        def execute(self, sql, params=None):
            assert "driver_name" in sql.lower()
        def fetchone(self):
            return (1,) if owns else None
        def close(self):
            pass

    class FakeConn:
        def cursor(self, *a, **k):
            return FakeCursor()
        def close(self):
            pass

    monkeypatch.setattr(rd, "get_db_connection", lambda *a, **k: FakeConn())
    register_driver_routes(app, None)
    c = app.test_client()
    with c.session_transaction() as s:
        s["driver_name"] = "AKHAD"
        s["user_role"] = "driver"
        s["user_name"] = "AKHAD"
    return c


def test_driver_boleh_file_miliknya(tmp_path, monkeypatch):
    c = _driver_client(tmp_path, monkeypatch, owns=True)
    r = c.get("/uploads/TRIP_OWN.jpeg")
    assert r.status_code == 200
    assert r.data.startswith(b"\xff\xd8")


def test_driver_tidak_boleh_file_driver_lain(tmp_path, monkeypatch):
    c = _driver_client(tmp_path, monkeypatch, owns=False)
    r = c.get("/uploads/TRIP_OWN.jpeg")
    assert r.status_code == 403


def _overtime_client(tmp_path, monkeypatch, owns):
    import modules.routes_driver as rd

    app = Flask(__name__)
    app.secret_key = "test-secret"
    up = tmp_path / "uploads"
    (up / "overtime").mkdir(parents=True, exist_ok=True)
    (up / "overtime" / "OTD-SBY-20261217-0001_mulai.jpg").write_bytes(JPEG_1PX)
    app.config["UPLOAD_FOLDER"] = str(up)
    app.config["TESTING"] = True

    class FakeCursor:
        def execute(self, sql, params=None):
            assert "overtime_ob_security" in sql.lower()
            assert params and params[0] == "BUDI"
        def fetchone(self):
            return (1,) if owns else None
        def close(self):
            pass

    class FakeConn:
        def cursor(self, *a, **k):
            return FakeCursor()
        def close(self):
            pass

    monkeypatch.setattr(rd, "get_db_connection", lambda *a, **k: FakeConn())
    register_driver_routes(app, None)
    c = app.test_client()
    with c.session_transaction() as s:
        s["user_name"] = "budi"
        s["full_name"] = "Budi"
        s["user_role"] = "ob"
    return c


def test_overtime_tanpa_token_403(tmp_path, monkeypatch):
    c = _overtime_client(tmp_path, monkeypatch, owns=True)
    r = c.get("/uploads/overtime/OTD-SBY-20261217-0001_mulai.jpg")
    assert r.status_code == 403


def test_overtime_token_kedaluwarsa_403(tmp_path, monkeypatch):
    c = _overtime_client(tmp_path, monkeypatch, owns=True)
    url = _signed_url("/uploads/overtime/OTD-SBY-20261217-0001_mulai.jpg", ttl=-10)
    r = c.get(url)
    assert r.status_code == 403


def test_overtime_token_untuk_path_lain_403(tmp_path, monkeypatch):
    c = _overtime_client(tmp_path, monkeypatch, owns=True)
    url = _signed_url("/uploads/overtime/LAIN.jpg")
    r = c.get("/uploads/overtime/OTD-SBY-20261217-0001_mulai.jpg" +
              url[url.index("?"):])
    assert r.status_code == 403


def test_ob_boleh_foto_overtime_miliknya(tmp_path, monkeypatch):
    c = _overtime_client(tmp_path, monkeypatch, owns=True)
    url = _signed_url("/uploads/overtime/OTD-SBY-20261217-0001_mulai.jpg")
    r = c.get(url)
    assert r.status_code == 200
    assert r.data.startswith(b"\xff\xd8")


def test_agenda_tanpa_token_403_dan_dengan_token_200(client):
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    r = client.get("/uploads/agenda/agenda_uji.png")
    assert r.status_code == 403
    url = _signed_url("/uploads/agenda/agenda_uji.png")
    r = client.get(url)
    assert r.status_code == 200
    assert r.data.startswith(b"\xff\xd8")


def test_agenda_token_kedaluwarsa_403(client):
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    url = _signed_url("/uploads/agenda/agenda_uji.png", ttl=-5)
    assert client.get(url).status_code == 403


def test_ob_tidak_boleh_foto_overtime_karyawan_lain(tmp_path, monkeypatch):
    c = _overtime_client(tmp_path, monkeypatch, owns=False)
    r = c.get("/uploads/overtime/OTD-SBY-20261217-0001_mulai.jpg")
    assert r.status_code == 403


def test_finance_tidak_boleh_foto_ktp_first_work(client):
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    # Walau file tidak ada, otorisasi dicek lebih dulu → 403 (bukan 404).
    r = client.get("/uploads/first_work/KTP_1.jpg")
    assert r.status_code == 403


def test_traversal_ditolak(client):
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    r = client.get("/uploads/..%2FWTR_TEST_1.jpeg")
    assert r.status_code in (400, 404)


def test_file_tidak_ada_404(client):
    """Nama file yang tidak ada → 404 (bukan 500/401 campur aduk)."""
    with client.session_transaction() as s:
        s["user_name"] = "finance_sby"
        s["user_role"] = "finance"
    r = client.get("/uploads/WTR_TIDAK_ADA.jpeg")
    assert r.status_code == 404
