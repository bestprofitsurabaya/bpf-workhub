"""CCTV tidak boleh menyandera satu-satunya worker gevent."""

from modules.cctv import media


def test_ffprobe_dijalankan_di_luar_hub(monkeypatch):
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


def test_baca_frame_dijalankan_di_luar_hub(monkeypatch):
    calls = []
    frame_bytes = 2 * 2 * 3
    chunks = [b'\0' * frame_bytes, b'']

    def fake_blocking(fn, *args, **kwargs):
        calls.append(getattr(fn, '__name__', 'fn'))
        return fn(*args, **kwargs)

    class Stdout:
        def read(self, size):
            return chunks.pop(0)

        def close(self):
            pass

    class Proc:
        stdout = Stdout()

        def poll(self):
            return 0

        def wait(self, timeout=None):
            return 0

        def kill(self):
            pass

    monkeypatch.setattr(media.runtime, 'run_blocking', fake_blocking)
    monkeypatch.setattr(media.subprocess, 'Popen', lambda *a, **k: Proc())
    monkeypatch.setattr(media, 'drain_stderr', lambda proc: type(
        'Tail', (), {'tail': lambda self, wait=True: ''})())
    monkeypatch.setattr(media, 'setup_timeout', lambda proc, timeout: {})
    monkeypatch.setattr(media, 'cancel_timeout', lambda state: None)

    frames = list(media.iter_frames('apa-saja.mp4', fps=2, size=2, crop=None))
    assert len(frames) == 1
    assert calls == ['read', 'read']
