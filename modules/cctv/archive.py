"""Pencarian arsip DVRIP dan perencanaan unduhan file utuh."""

from dataclasses import dataclass
from datetime import datetime, timedelta

TIME_FMT = '%Y-%m-%d %H:%M:%S'


class NoArchive(LookupError):
    """Tidak ada file arsip yang beririsan dengan rentang yang diminta."""


@dataclass(frozen=True)
class ArchiveFile:
    name: str
    begin: datetime          # naive, waktu lokal DVR
    end: datetime

    @property
    def seconds(self) -> float:
        return (self.end - self.begin).total_seconds()


@dataclass(frozen=True)
class DownloadPlan:
    files: tuple[ArchiveFile, ...]
    offset: float
    duration: float
    gaps: tuple[float, ...] = ()


def channel_index(channel_number: int) -> int:
    """Nomor kanal API 1-based -> indeks DVRIP 0-based."""
    try:
        n = int(channel_number)
    except (TypeError, ValueError):
        raise ValueError('nomor kanal tidak valid') from None
    if n < 1 or n > 64:
        raise ValueError('nomor kanal harus 1..64')
    return n - 1


def parse_file(item: dict) -> ArchiveFile:
    try:
        name = str(item['FileName'])
        begin = datetime.strptime(str(item['BeginTime']), TIME_FMT)
        end = datetime.strptime(str(item['EndTime']), TIME_FMT)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError('entri arsip tidak valid') from exc
    if end <= begin:
        raise ValueError('rentang file arsip tidak valid')
    return ArchiveFile(name, begin, end)


def select_files(items, begin: datetime, end: datetime) -> tuple[ArchiveFile, ...]:
    selected = []
    for item in items or ():
        try:
            f = parse_file(item)
        except ValueError:
            continue
        if f.begin < end and f.end > begin:   # interval setengah terbuka
            selected.append(f)
    selected.sort(key=lambda f: f.begin)
    return tuple(selected)


def validate_window(begin: datetime, end: datetime, *,
                    max_window_min: int = 60, retention_days: int = 7,
                    now: datetime | None = None) -> None:
    if not isinstance(begin, datetime) or not isinstance(end, datetime):
        raise ValueError('waktu tidak valid')
    if begin >= end:
        raise ValueError('waktu mulai harus sebelum waktu selesai')
    if (end - begin).total_seconds() > max_window_min * 60:
        raise ValueError(f'rentang maksimum {max_window_min} menit')
    now = now or datetime.now()
    if end > now + timedelta(minutes=2):
        raise ValueError('waktu selesai berada di masa depan')
    if begin < now - timedelta(days=retention_days):
        raise ValueError('rentang melewati masa retensi rekaman')


def plan_download(items, begin: datetime, end: datetime, *,
                  max_window_min: int = 60, retention_days: int = 7,
                  now: datetime | None = None) -> DownloadPlan:
    now = now or datetime.now()
    validate_window(begin, end, max_window_min=max_window_min,
                    retention_days=retention_days, now=now)
    files = select_files(items, begin, end)
    if not files:
        raise NoArchive('tidak ada rekaman pada rentang tersebut')
    first = files[0]
    # Offset dihitung pada aliran hasil gabungan: celah antar file tidak ikut
    # menjadi durasi output, jadi potongan harus memakai durasi konten nyata.
    offset = max(0.0, (begin - first.begin).total_seconds())
    duration = 0.0
    gaps = []
    for index, item in enumerate(files):
        overlap_start = max(begin, item.begin)
        overlap_end = min(end, item.end)
        if overlap_end > overlap_start:
            duration += (overlap_end - overlap_start).total_seconds()
        if index + 1 < len(files):
            nxt = files[index + 1]
            if nxt.begin > item.end:
                gaps.append((nxt.begin - item.end).total_seconds())
    return DownloadPlan(
        files=files,
        offset=offset,
        duration=duration,
        gaps=tuple(gaps),
    )
