"""Unduhan file arsip DVRIP utuh dengan keepalive dan pembatalan."""

import time
from dataclasses import dataclass

from . import dvrip

TIME_FMT = '%Y-%m-%d %H:%M:%S'


class JobCancelled(RuntimeError):
    pass


@dataclass
class DownloadStats:
    bytes: int = 0
    packets: int = 0
    frames: int = 0
    reason: str = 'idle'


class FrameCounter:
    """Hitung NAL VCL (tipe 1/5) pada aliran Annex-B lintas paket."""

    def __init__(self):
        self._tail = b''
        self.frames = 0

    def feed(self, data: bytes) -> int:
        buf = self._tail + data
        pos = 0
        while True:
            start = buf.find(b'\x00\x00\x01', pos)
            if start < 0 or start + 3 >= len(buf):
                break
            if (buf[start + 3] & 0x1F) in (1, 5):
                self.frames += 1
            pos = start + 3
        self._tail = buf[-3:]
        return self.frames


def _client_for(recorder, client_factory):
    if client_factory is not None:
        return client_factory(recorder)
    return dvrip.DvrClient(recorder.host, recorder.port)


def _playback_payload(client, action, archive_file, *, stop=False):
    parameter = {
        'PlayMode': 'ByName',
        'FileName': archive_file.name,
        'StreamType': 0,
        'Value': 0,
        'TransMode': 'TCP',
    }
    if stop:
        parameter['Channel'] = 0
    return {
        'Name': 'OPPlayBack',
        'SessionID': client.session_ref(),
        'OPPlayBack': {
            'Action': action,
            'Parameter': parameter,
            'StartTime': archive_file.begin.strftime(TIME_FMT),
            'EndTime': archive_file.end.strftime(TIME_FMT),
        },
    }


def download_file(recorder, archive_file, out_path, *, stop_event=None,
                  on_bytes=None, idle_timeout=15.0, max_seconds=900.0,
                  max_frames=None, client_factory=None) -> DownloadStats:
    """Unduh satu file arsip. Selalu koneksi baru per file.

    ``max_frames`` menghentikan unduhan tepat setelah jumlah frame yang
    diharapkan tercapai: DVR kerap terus mengirim tetesan data/penanda setelah
    file selesai, sehingga idle timeout saja bisa menggantung lama.
    """
    client = _client_for(recorder, client_factory)
    stats = DownloadStats()
    counter = FrameCounter()
    started = time.monotonic()
    last_data = started
    try:
        client.login(getattr(recorder, 'user', ''), getattr(recorder, 'password', ''))
        client.send(1424, _playback_payload(client, 'Claim', archive_file))
        claim = client.recv_json()
        try:
            ret = int(claim.get('Ret', 0))
        except (TypeError, ValueError):
            ret = 0
        if ret != 100:
            raise dvrip.DvrError('DVR menolak klaim file arsip')

        client.send(1420, _playback_payload(client, 'DownloadStart', archive_file))
        last_data = time.monotonic()

        with open(out_path, 'ab') as fh:
            while True:
                if stop_event is not None and stop_event.is_set():
                    stats.reason = 'cancelled'
                    raise JobCancelled('unduhan dibatalkan')

                if time.monotonic() - started > max_seconds:
                    stats.reason = 'max_seconds'
                    break

                if max_frames is not None and stats.frames >= max_frames:
                    stats.reason = 'frames'
                    break

                try:
                    packet = client.recv_packet(idle_timeout=5.0)
                except (TimeoutError, OSError):
                    try:
                        client.keepalive()
                    except Exception:
                        stats.reason = 'eof'
                        break
                    # DVR mengirim penanda kosong tanpa EOF. Hitung idle dari
                    # data terakhir yang benar-benar ditulis, bukan dari
                    # timeout socket.
                    if time.monotonic() - last_data >= idle_timeout:
                        stats.reason = 'idle'
                        break
                    continue

                if packet.payload:
                    fh.write(packet.payload)
                    fh.flush()
                    stats.bytes += len(packet.payload)
                    stats.packets += 1
                    last_data = time.monotonic()
                    stats.frames = counter.feed(packet.payload)
                    if on_bytes is not None:
                        on_bytes(len(packet.payload))
                    if max_frames is not None and stats.frames >= max_frames:
                        stats.reason = 'frames'
                        break
                elif time.monotonic() - last_data >= idle_timeout:
                    # payload kosong = penanda, bukan akhir; jangan reset idle
                    stats.reason = 'idle'
                    break

        if stats.reason == 'idle' and stop_event is not None and stop_event.is_set():
            stats.reason = 'cancelled'
            raise JobCancelled('unduhan dibatalkan')
        return stats
    finally:
        try:
            client.send(1420, _playback_payload(client, 'DownloadStop',
                                                archive_file, stop=True))
        except Exception:
            pass
        close = getattr(client, 'close', None)
        if close:
            try:
                close()
            except Exception:
                pass
