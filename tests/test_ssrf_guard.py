"""BW-04 / D6: SSRF guard anti-rebinding & redirect (v2.151.0)."""
import ipaddress
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest  # noqa: E402

from modules import routes_overtime as ro  # noqa: E402

PUBLIC = ipaddress.ip_address('93.184.216.34')
PRIVATE = ipaddress.ip_address('127.0.0.1')


class FakeSock:
    def __init__(self, peer):
        self.peer = peer

    def getpeername(self):
        return (str(self.peer), 443)


class FakeConn:
    def __init__(self, peer):
        self.sock = FakeSock(peer)


class FakeRaw:
    def __init__(self, peer):
        self._connection = FakeConn(peer)


class FakeResp:
    def __init__(self, status=200, body=b'ok', peer=PUBLIC, headers=None,
                 url='https://example.com/'):
        self.status_code = status
        self._body = body
        self.raw = FakeRaw(peer)
        self.headers = headers or {}
        self.url = url
        self._content = None
        self._content_consumed = False
        self.closed = False

    def iter_content(self, chunk_size=65536):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i:i + chunk_size]

    @property
    def content(self):
        return self._content if self._content is not None else self._body

    def close(self):
        self.closed = True

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError('HTTP %s' % self.status_code)


@pytest.fixture(autouse=True)
def _public_dns(monkeypatch):
    monkeypatch.setattr(ro, '_resolve_host_ips', lambda host, port: [PUBLIC])


def test_peer_privat_setelah_validasi_publik_ditolak(monkeypatch):
    """DNS publik saat validasi, peer koneksi privat (rebinding) -> tolak."""
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        return FakeResp(peer=PRIVATE, url=url)

    monkeypatch.setattr(ro.requests, 'get', fake_get)
    with pytest.raises(ValueError, match='private/internal'):
        ro._public_http_get('https://example.com/data')
    assert len(calls) == 1


def test_redirect_ke_metadata_link_local_ditolak(monkeypatch):
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        return FakeResp(status=302,
                        headers={'Location': 'http://169.254.169.254/latest/meta-data'},
                        url=url)

    monkeypatch.setattr(ro.requests, 'get', fake_get)
    with pytest.raises(ValueError, match='private/internal'):
        ro._public_http_get('https://example.com/data')
    # Hanya hop publik pertama yang dihubungi; metadata internal tidak pernah.
    assert len(calls) == 1


def test_redirect_lebih_dari_tiga_ditolak(monkeypatch):
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        n = len(calls)
        return FakeResp(status=302,
                        headers={'Location': f'https://example.com/hop{n}'},
                        url=url)

    monkeypatch.setattr(ro.requests, 'get', fake_get)
    with pytest.raises(ValueError, match='Terlalu banyak redirect'):
        ro._public_http_get('https://example.com/start')
    assert len(calls) == 4  # awal + 3 redirect diikuti, redirect ke-4 ditolak


def test_redirect_sah_diikuti_dan_terbatas(monkeypatch):
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        if len(calls) == 1:
            return FakeResp(status=302,
                            headers={'Location': 'https://script.googleusercontent.com/x'},
                            url=url)
        return FakeResp(body=b'{"rows": []}',
                        url='https://script.googleusercontent.com/x')

    monkeypatch.setattr(ro.requests, 'get', fake_get)
    resp = ro._public_http_get('https://script.google.com/exec')
    assert resp.content == b'{"rows": []}'
    assert calls == ['https://script.google.com/exec',
                     'https://script.googleusercontent.com/x']


def test_batas_ukuran_ditegakkan(monkeypatch):
    monkeypatch.setattr(ro.requests, 'get',
                        lambda url, **kw: FakeResp(body=b'x' * 100, url=url))
    with pytest.raises(ValueError, match='terlalu besar'):
        ro._public_http_get('https://example.com/big', max_bytes=50)


def test_url_internal_langsung_ditolak(monkeypatch):
    def _boom(*a, **k):
        raise AssertionError('requests.get tidak boleh dipanggil')

    monkeypatch.setattr(ro.requests, 'get', _boom)
    for bad in ('http://127.0.0.1/', 'http://169.254.169.254/',
                'http://10.0.0.1/', 'file:///etc/passwd'):
        with pytest.raises(ValueError):
            ro._public_http_get(bad)
