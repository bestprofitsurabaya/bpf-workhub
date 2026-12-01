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
    reason: str = 'idle'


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
                  client_factory=None) -> DownloadStats:
    """Unduh satu file arsip. Selalu koneksi baru per file."""
    client = _client_for(recorder, client_factory)
    stats = DownloadStats()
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

                # DVR mengirim paket penanda kosong tanpa EOF. Hitung idle dari
                # data terakhir yang benar-benar ditulis, bukan dari timeout
                # socket — penanda kosong tidak boleh memperpanjang unduhan.
                if time.monotonic() - last_data >= idle_timeout:
                    stats.reason = 'idle'
                    break

                try:
                    packet = client.recv_packet(idle_timeout=5.0)
                except (TimeoutError, OSError):
                    try:
                        client.keepalive()
                    except Exception:
                        stats.reason = 'eof'
                        break
                    continue

                if packet.payload:
                    fh.write(packet.payload)
                    fh.flush()
                    stats.bytes += len(packet.payload)
                    stats.packets += 1
                    last_data = time.monotonic()
                    if on_bytes is not None:
                        on_bytes(len(packet.payload))
                # payload kosong = penanda, bukan akhir; jangan reset idle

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
