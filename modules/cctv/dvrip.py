"""Klien DVRIP minimal untuk Xiongmai/JFTech HVR.

Protokol: header biner 16 byte + payload JSON yang diakhiri ``\\x0a\\x00``.
Kata sandi tidak pernah dikirim; hanya ``sofia_hash`` (MD5 + base62).
"""

import hashlib
import json
import socket
import struct
import time
from dataclasses import dataclass
from datetime import datetime

HEADER_FMT = '<BB2xII2xHI'
HEADER_LEN = struct.calcsize(HEADER_FMT)

MSG_LOGIN = 1000
MSG_KEEPALIVE = 1006
MSG_SYSTEM_INFO = 1020
MSG_CHANNEL_TITLE = 1048

_SOFIA_ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'


class DvrError(RuntimeError):
    pass


class AuthError(DvrError):
    pass


class ProtocolError(DvrError):
    pass


@dataclass(frozen=True)
class Packet:
    msg_id: int
    payload: bytes


def sofia_hash(password: str) -> str:
    digest = hashlib.md5(password.encode('utf-8')).digest()
    return ''.join(
        _SOFIA_ALPHABET[(a + b) % 62] for a, b in zip(digest[::2], digest[1::2])
    )


def read_exact(sock, n: int, idle_timeout: float = 15.0) -> bytes:
    """Baca tepat ``n`` byte, dengan budget idle yang direset tiap progres."""
    data = b''
    sock.settimeout(5.0)
    last_progress = time.monotonic()
    while len(data) < n:
        try:
            chunk = sock.recv(n - len(data))
        except (socket.timeout, TimeoutError):
            if time.monotonic() - last_progress > idle_timeout:
                raise
            continue
        if not chunk:
            raise ConnectionError('koneksi DVR ditutup')
        data += chunk
        last_progress = time.monotonic()
    return data


class DvrClient:
    def __init__(self, host, port=34567, timeout=10.0, connect=None):
        self.host = host
        self.port = int(port)
        self.timeout = float(timeout)
        self._connect = connect or socket.create_connection
        self.sock = self._connect((self.host, self.port), timeout=self.timeout)
        self.session_id = 0
        self.sequence = 0
        self.channel_num = 0

    def __enter__(self):
        if self.sock is None:
            self.sock = self._connect((self.host, self.port), timeout=self.timeout)
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            finally:
                self.sock = None

    def send(self, msg_id: int, payload: dict) -> None:
        body = json.dumps(payload).encode('utf-8') + b'\x0a\x00'
        header = struct.pack(
            HEADER_FMT, 0xFF, 0, self.session_id, self.sequence,
            int(msg_id), len(body),
        )
        self.sock.sendall(header + body)
        self.sequence += 1

    def recv_packet(self, idle_timeout: float | None = None) -> Packet:
        raw = read_exact(self.sock, HEADER_LEN, idle_timeout or self.timeout)
        _, _, _sid, _seq, msg_id, plen = struct.unpack(HEADER_FMT, raw)
        payload = (
            read_exact(self.sock, plen, idle_timeout or self.timeout)
            if plen else b''
        )
        return Packet(msg_id, payload)

    def recv_json(self, idle_timeout: float | None = None) -> dict:
        packet = self.recv_packet(idle_timeout=idle_timeout)
        raw = packet.payload.rstrip(b'\x00\x0a')
        if not raw:
            return {}
        try:
            return json.loads(raw.decode('utf-8', errors='replace'))
        except (TypeError, ValueError) as exc:
            raise ProtocolError('respons DVRIP bukan JSON') from exc

    def login(self, user: str, password: str) -> dict:
        self.send(MSG_LOGIN, {
            'EncryptType': 'MD5',
            'LoginType': 'DVRIP-Web',
            'PassWord': sofia_hash(password),
            'UserName': user,
        })
        data = self.recv_json()
        try:
            ret = int(data.get('Ret', 0))
        except (TypeError, ValueError):
            ret = 0
        if ret != 100:
            raise AuthError('login DVR ditolak')
        try:
            self.session_id = int(str(data.get('SessionID', '0')), 16)
        except (TypeError, ValueError):
            raise ProtocolError('SessionID DVR tidak valid')
        try:
            self.channel_num = int(data.get('ChannelNum', 0) or 0)
        except (TypeError, ValueError):
            self.channel_num = 0
        return data

    def session_ref(self) -> str:
        return f'0x{self.session_id:08X}'

    def keepalive(self) -> None:
        self.send(MSG_KEEPALIVE, {
            'Name': 'KeepAlive',
            'SessionID': self.session_ref(),
        })

    def system_info(self) -> dict:
        self.send(MSG_SYSTEM_INFO, {
            'Name': 'SystemInfo',
            'SessionID': self.session_ref(),
        })
        data = self.recv_json()
        return data.get('SystemInfo', data)

    def channel_titles(self) -> list[str]:
        self.send(MSG_CHANNEL_TITLE, {
            'Name': 'ChannelTitle',
            'SessionID': self.session_ref(),
        })
        data = self.recv_json()
        raw = data.get('ChannelTitle', [])
        titles = []
        for item in raw:
            if isinstance(item, str):
                titles.append(item)
            elif isinstance(item, dict):
                titles.append(item.get('Name') or item.get('Title') or '')
            else:
                titles.append('')
        return titles

    def query_files(self, channel_index: int, begin: datetime,
                    end: datetime) -> list[dict]:
        self.send(1440, {
            'Name': 'OPFileQuery',
            'SessionID': self.session_ref(),
            'OPFileQuery': {
                'BeginTime': begin.strftime('%Y-%m-%d %H:%M:%S'),
                'Channel': int(channel_index),
                'DriverTypeMask': '0x0000FFFF',
                'EndTime': end.strftime('%Y-%m-%d %H:%M:%S'),
                'Event': '*',
                'StreamType': '0x00000000',
                'Type': 'h264',
            },
        })
        data = self.recv_json()
        files = data.get('OPFileQuery', [])
        return files if isinstance(files, list) else []
