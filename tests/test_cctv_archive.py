from datetime import datetime

import pytest

from modules.cctv import archive


def f(name, b, e):
    return {'FileName': name, 'BeginTime': b, 'EndTime': e}


ITEMS = [
    f('/idea0/2026-11-27/020/19.00.00-19.10.00[R][@1][1].h264',
      '2026-11-27 19:00:00', '2026-11-27 19:10:00'),
    f('/idea0/2026-11-27/020/19.10.00-19.20.00[R][@2][2].h264',
      '2026-11-27 19:10:00', '2026-11-27 19:20:00'),
]


def test_channel_index_is_zero_based():
    assert archive.channel_index(20) == 19
    assert archive.channel_index(1) == 0
    with pytest.raises(ValueError):
        archive.channel_index(0)


def test_selects_overlapping_files():
    begin = datetime(2026, 11, 27, 19, 3)
    end = datetime(2026, 11, 27, 19, 15)
    now = datetime(2026, 11, 28, 12)
    plan = archive.plan_download(ITEMS, begin, end, now=now)
    assert len(plan.files) == 2
    assert plan.offset == 180
    assert plan.duration == 720


def test_half_open_boundary():
    begin = datetime(2026, 11, 27, 19, 10)
    end = datetime(2026, 11, 27, 19, 11)
    plan = archive.plan_download(ITEMS, begin, end,
                                 now=datetime(2026, 11, 28, 12))
    assert len(plan.files) == 1
    assert '19.10.00' in plan.files[0].name
    assert plan.offset == 0


def test_gap_is_reported():
    items = [ITEMS[0],
             f('/idea0/2026-11-27/020/19.12.00-19.20.00[R][3].h264',
               '2026-11-27 19:12:00', '2026-11-27 19:20:00')]
    plan = archive.plan_download(items, datetime(2026, 11, 27, 19, 0),
                                 datetime(2026, 11, 27, 19, 15),
                                 now=datetime(2026, 11, 28, 12))
    assert plan.gaps == (120.0,)
    # 0..10 + 12..15 = 13 menit konten, bukan 15 menit dinding.
    assert plan.duration == 780


def test_gap_is_excluded_from_duration_and_offset():
    items = [f('/idea0/2026-11-27/020/19.00.00-19.05.00[R][1].h264',
               '2026-11-27 19:00:00', '2026-11-27 19:05:00'),
             f('/idea0/2026-11-27/020/19.10.00-19.20.00[R][2].h264',
               '2026-11-27 19:10:00', '2026-11-27 19:20:00')]
    plan = archive.plan_download(items, datetime(2026, 11, 27, 19, 3),
                                 datetime(2026, 11, 27, 19, 15),
                                 now=datetime(2026, 11, 28, 12))
    # 19:03..19:05 (120 dtk) + 19:10..19:15 (300 dtk); celah 5 menit dibuang.
    assert plan.offset == 180
    assert plan.duration == 420
    assert plan.gaps == (300.0,)


def test_begin_inside_gap_starts_at_next_file():
    items = [f('/idea0/2026-11-27/020/19.00.00-19.05.00[R][1].h264',
               '2026-11-27 19:00:00', '2026-11-27 19:05:00'),
             f('/idea0/2026-11-27/020/19.10.00-19.20.00[R][2].h264',
               '2026-11-27 19:10:00', '2026-11-27 19:20:00')]
    plan = archive.plan_download(items, datetime(2026, 11, 27, 19, 6),
                                 datetime(2026, 11, 27, 19, 15),
                                 now=datetime(2026, 11, 28, 12))
    assert [f.name for f in plan.files] == [items[1]['FileName']]
    assert plan.offset == 0
    assert plan.duration == 300


def test_no_files():
    with pytest.raises(archive.NoArchive):
        archive.plan_download(ITEMS, datetime(2026, 11, 27, 20),
                              datetime(2026, 11, 27, 20, 5),
                              now=datetime(2026, 11, 28, 12))


def test_rejects_reversed_and_too_long():
    now = datetime(2026, 11, 27, 21)
    with pytest.raises(ValueError):
        archive.validate_window(datetime(2026, 11, 27, 20),
                                datetime(2026, 11, 27, 19), now=now)
    with pytest.raises(ValueError):
        archive.validate_window(datetime(2026, 11, 27, 18),
                                datetime(2026, 11, 27, 20), now=now)
