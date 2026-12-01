import json
import struct

import pytest

from modules.cctv import dvrip


def test_sofia_hash_known_values():
    assert dvrip.sofia_hash('test1234') == 'pinFRST7'
    assert dvrip.sofia_hash('') == 'tlJwpbo6'
    assert len(dvrip.sofia_hash('abc')) == 8


def test_header_roundtrip():
    body = json.dumps({'Name': 'X'}).encode() + b'\x0a\x00'
    raw = struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0x1A2B, 3, 1000, len(body))
    assert len(raw) == dvrip.HEADER_LEN
    _, _, sid, seq, mid, plen = struct.unpack(dvrip.HEADER_FMT, raw)
    assert (sid, seq, mid, plen) == (0x1A2B, 3, 1000, len(body))


class FakeSock:
    def __init__(self, chunks):
        self.buf = b''.join(chunks)
        self.sent = []
        self.timeout = None

    def settimeout(self, t):
        self.timeout = t

    def recv(self, n):
        if not self.buf:
            raise TimeoutError
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def sendall(self, data):
        self.sent.append(data)

    def close(self):
        pass


def test_read_exact_joins_chunks():
    s = FakeSock([b'ab', b'cd', b'ef'])
    assert dvrip.read_exact(s, 6, idle_timeout=1) == b'abcdef'


def _login_bytes(session='0x1A2B'):
    body = json.dumps({'Ret': 100, 'SessionID': session,
                       'DeviceType': 'HVR', 'ChannelNum': 32}).encode() + b'\x0a\x00'
    return struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0, 0, 1000, len(body)) + body


def test_login_sets_session():
    s = FakeSock([_login_bytes()])
    c = dvrip.DvrClient('h', connect=lambda *a, **k: s)
    c.login('u', 'p')
    assert c.session_id == 0x1A2B
    assert c.session_ref() == '0x00001A2B'


def test_login_rejected_raises():
    body = json.dumps({'Ret': 101}).encode() + b'\x0a\x00'
    raw = struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0, 0, 1000, len(body)) + body
    c = dvrip.DvrClient('h', connect=lambda *a, **k: FakeSock([raw]))
    with pytest.raises(dvrip.AuthError):
        c.login('u', 'bad')


def test_query_files_sends_1440():
    from datetime import datetime
    payload = json.dumps({
        'Ret': 100,
        'OPFileQuery': [{'FileName': '/x.h264',
                         'BeginTime': '2026-11-27 19:00:00',
                         'EndTime': '2026-11-27 19:10:00'}],
    }).encode() + b'\x0a\x00'
    raw = struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 0, 0, 1440, len(payload)) + payload
    s = FakeSock([raw])
    c = dvrip.DvrClient('h', connect=lambda *a, **k: s)
    files = c.query_files(19, datetime(2026, 11, 27, 19, 0),
                          datetime(2026, 11, 27, 19, 10))
    assert files[0]['FileName'] == '/x.h264'
    assert struct.unpack(dvrip.HEADER_FMT, s.sent[0][:dvrip.HEADER_LEN])[4] == 1440
