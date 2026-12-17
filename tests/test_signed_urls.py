"""Unit test helper signed_urls (v2.151.0 / D5)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask  # noqa: E402

from modules import signed_urls  # noqa: E402


def _app():
    app = Flask(__name__)
    app.secret_key = 'rahasia-uji'
    return app


def test_sign_dan_verify_token_valid():
    app = _app()
    with app.app_context():
        token = signed_urls.sign_path('/uploads/overtime/a.jpg')
        assert signed_urls.verify_path('overtime/a.jpg', token)
        assert signed_urls.verify_path('/uploads/overtime/a.jpg', token)
        assert not signed_urls.verify_path('overtime/b.jpg', token)
        assert not signed_urls.verify_path('overtime/a.jpg', token + 'x')


def test_token_kedaluwarsa_ditolak():
    app = _app()
    with app.app_context():
        token = signed_urls.sign_path('overtime/a.jpg', ttl=-1)
        assert not signed_urls.verify_path('overtime/a.jpg', token)


def test_token_sampah_ditolak():
    app = _app()
    with app.app_context():
        for bad in ('', 'abc', '123', 'x.y', '9999999999.deadbeef'):
            assert not signed_urls.verify_path('overtime/a.jpg', bad)


def test_secret_berbeda_tidak_kompatibel():
    a = _app()
    with a.app_context():
        token = signed_urls.sign_path('overtime/a.jpg')
    app2 = Flask(__name__)
    app2.secret_key = 'secret-lain'
    with app2.app_context():
        assert not signed_urls.verify_path('overtime/a.jpg', token)


def test_sign_upload_url_format():
    app = _app()
    with app.app_context():
        url = signed_urls.sign_upload_url('/uploads/overtime/foto.jpg', ttl=600)
        assert url.startswith('/uploads/overtime/foto.jpg?t=')
        assert '&s=' in url
