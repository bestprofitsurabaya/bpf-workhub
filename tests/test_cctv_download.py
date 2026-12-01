import json
import struct
import threading

import pytest

from modules.cctv import dvrip, download


def _pkt(msg_id, payload):
    return struct.pack(dvrip.HEADER_FMT, 0xFF, 0, 1, 0, msg_id, len(payload)) + payload


def _json(ret=100):
    body = json.dumps({'Ret': ret, 'SessionID': '0x1'}).encode() + b'\x0a\x00'
    return _pkt(1000, body)


class FakeClient:
    def __init__(self, packets):
        self.packets = list(packets)
        self.sent = []
        self.session_id = 1

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def login(self, u, p):
        pass

    def session_ref(self):
        return '0x00000001'

    def recv_json(self):
        return {'Ret': 100}

    def send(self, msg_id, payload):
        self.sent.append(msg_id)

    def recv_packet(self, idle_timeout=None):
        if not self.packets:
            raise TimeoutError
        return self.packets.pop(0)

    def keepalive(self):
        self.sent.append(dvrip.MSG_KEEPALIVE)


def test_writes_packets_and_stops(tmp_path):
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    fake = FakeClient([dvrip.Packet(1426, b''),
                       dvrip.Packet(1426, b'A' * 100),
                       dvrip.Packet(1426, b'B' * 50)])
    out = tmp_path / 'x.h264'
    stats = download.download_file(
        rec, af, str(out), client_factory=lambda r: fake, idle_timeout=0.01)
    assert out.read_bytes() == b'A' * 100 + b'B' * 50
    assert stats.bytes == 150 and stats.reason == 'idle'
    assert 1424 in fake.sent and 1420 in fake.sent


def test_empty_marker_packets_still_idle_out(tmp_path):
    """Penanda kosong tanpa EOF tidak boleh membuat unduhan menggantung."""
    import time
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    fake = FakeClient([])
    fake.recv_packet = lambda idle_timeout=None: dvrip.Packet(1426, b'')
    started = time.monotonic()
    stats = download.download_file(
        rec, af, str(tmp_path / 'x'), client_factory=lambda r: fake,
        idle_timeout=0.05, max_seconds=5.0)
    assert stats.reason == 'idle'
    assert stats.bytes == 0
    assert time.monotonic() - started < 1.0


def test_stops_when_expected_frames_reached(tmp_path):
    """DVR terus mengirim data setelah file selesai — berhenti di max_frames."""
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    frame = b'\x00\x00\x01\x61' + b'x' * 8
    fake = FakeClient([dvrip.Packet(1426, frame) for _ in range(5)])
    stats = download.download_file(
        rec, af, str(tmp_path / 'x'), client_factory=lambda r: fake,
        idle_timeout=5.0, max_frames=2)
    assert stats.frames == 2 and stats.reason == 'frames'
    assert stats.bytes == len(frame) * 2


def test_frame_counter_handles_split_start_code(tmp_path):
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    fake = FakeClient([dvrip.Packet(1426, b'\x00\x00'),
                       dvrip.Packet(1426, b'\x01\x65' + b'y' * 8)])
    stats = download.download_file(
        rec, af, str(tmp_path / 'x'), client_factory=lambda r: fake,
        idle_timeout=5.0, max_frames=1)
    assert stats.frames == 1 and stats.reason == 'frames'


def test_cancel_raises_and_sends_stop(tmp_path):
    from datetime import datetime
    from modules.cctv.archive import ArchiveFile
    rec = type('R', (), {'host': 'h', 'port': 34567})()
    af = ArchiveFile('/x', datetime(2026, 11, 27, 19, 0),
                     datetime(2026, 11, 27, 19, 10))
    ev = threading.Event()
    ev.set()
    fake = FakeClient([])
    with pytest.raises(download.JobCancelled):
        download.download_file(
            rec, af, str(tmp_path / 'x'), stop_event=ev,
            client_factory=lambda r: fake)
