import shutil
import subprocess

import pytest

from modules.cctv import media

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'),
                                reason='ffmpeg tidak ada')


@pytest.fixture()
def clip(tmp_path):
    raw = tmp_path / 'src.h264'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi',
                    '-i', 'testsrc=size=160x120:rate=16', '-t', '3',
                    '-c:v', 'libx264', '-g', '16', '-bf', '0',
                    '-x264-params', 'scenecut=0', '-f', 'h264', str(raw)],
                   check=True)
    return str(raw)


def test_mux_and_probe(clip, tmp_path):
    out = str(tmp_path / 'o.mp4')
    media.mux_annexb([clip], out)
    assert media.probe_frames(out) == 48
    assert abs(media.probe_duration(out) - 3.0) < 0.2


def test_keyframe_floor(clip, tmp_path):
    out = str(tmp_path / 'o.mp4')
    media.mux_annexb([clip], out)
    assert media.keyframe_at_or_before(out, 2.5) == 2.0


def test_trim_copy_is_exact_on_keyframe(clip, tmp_path):
    out = str(tmp_path / 'o.mp4')
    media.mux_annexb([clip], out)
    cut = str(tmp_path / 'cut.mp4')
    media.trim_copy(out, cut, 1.0, 1.0)
    assert abs(media.probe_duration(cut) - 1.0) < 0.1


def test_iter_frames(clip, tmp_path):
    out = str(tmp_path / 'o.mp4')
    media.mux_annexb([clip], out)
    frames = list(media.iter_frames(out, fps=2, size=64, crop=None))
    assert len(frames) == 6
    assert frames[0].shape == (64, 64, 3)


def test_cancel_event_stops_before_spawn(clip, tmp_path):
    import threading
    event = threading.Event()
    event.set()
    with pytest.raises(RuntimeError):
        media.trim_copy(clip, str(tmp_path / 'cut.mp4'), 0.0, 1.0,
                        stop_event=event)
    assert not (tmp_path / 'cut.mp4').exists()


def test_ffmpeg_timeout_kills_hung_process():
    with pytest.raises(subprocess.TimeoutExpired):
        media._ffmpeg('-v', 'error', '-f', 'lavfi', '-i',
                      'testsrc=size=64x64:rate=16', '-f', 'null', '-',
                      timeout=0.3)


def test_rtsp_url_encodes_password():
    rec = type('R', (), {'host': 'h', 'user': 'u', 'password': 'p@ss'})()
    url = media.rtsp_url(rec, 20)
    assert 'p%40ss' in url and 'channel=20' in url


def test_probe_runs_off_the_gevent_hub(monkeypatch):
    """ffprobe tidak boleh memblokir satu-satunya worker gevent."""
    calls = []

    def fake_blocking(fn, *args, **kwargs):
        calls.append(getattr(fn, '__name__', 'fn'))
        return fn(*args, **kwargs)

    class Done:
        stdout = '3.5\n'

    monkeypatch.setattr(media.runtime, 'run_blocking', fake_blocking)
    monkeypatch.setattr(media.subprocess, 'run', lambda *a, **k: Done())
    assert media.probe_duration('apa-saja.mp4') == 3.5
    assert len(calls) == 1
