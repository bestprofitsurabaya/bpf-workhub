"""Mux Annex-B H.264 ke MP4, potong di keyframe, snapshot, dan pipe frame."""

import os
import shutil
import subprocess
import tempfile
from urllib.parse import quote

import numpy as np

from modules.transcoder._proc import (DEFAULT_PROC_TIMEOUT, cancel_timeout,
                                      drain_stderr, setup_timeout)

from . import runtime

SOURCE_FPS = 16.0


def _ffmpeg(*args, timeout=None, stop_event=None):
    """Jalankan ffmpeg dengan batas waktu dan pembatalan yang membunuh proses."""
    timeout = DEFAULT_PROC_TIMEOUT if timeout is None else timeout
    if stop_event is not None and stop_event.is_set():
        raise RuntimeError('Job dibatalkan.')
    cmd = ['ffmpeg', *args]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, text=True)
    stderr = drain_stderr(proc)
    state = setup_timeout(proc, timeout)
    cancelled = False
    try:
        while proc.poll() is None:
            if stop_event is not None:
                if stop_event.wait(0.2):
                    cancelled = True
                    proc.kill()
                    break
            else:
                try:
                    proc.wait(timeout=0.2)
                except subprocess.TimeoutExpired:
                    continue
    finally:
        cancel_timeout(state)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    if cancelled:
        raise RuntimeError('Job dibatalkan.')
    if state.get('timed_out'):
        raise subprocess.TimeoutExpired(cmd, timeout)
    if proc.returncode != 0:
        raise subprocess.CalledProcessError(
            proc.returncode, cmd, stderr=stderr.tail())


def _ffprobe(*args, timeout=60):
    return runtime.run_blocking(
        subprocess.run, ['ffprobe', *args], check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=timeout)


def probe_frames(path: str) -> int:
    out = _ffprobe('-v', 'error', '-select_streams', 'v:0',
                   '-count_frames', '-show_entries', 'stream=nb_read_frames',
                   '-of', 'csv=p=0', path).stdout.strip()
    try:
        return int(out.splitlines()[0])
    except (IndexError, ValueError):
        return 0


def probe_duration(path: str) -> float:
    out = _ffprobe('-v', 'error', '-show_entries', 'format=duration',
                   '-of', 'csv=p=0', path).stdout.strip()
    try:
        return float(out.splitlines()[0])
    except (IndexError, ValueError):
        return 0.0


def _concat_bytes(paths, dest):
    with open(dest, 'wb') as fh:
        for path in paths:
            with open(path, 'rb') as src:
                shutil.copyfileobj(src, fh, 1024 * 1024)


def _concat_bytes_off_hub(paths, dest):
    """Gabungan file besar (ratusan MB) tidak boleh menyandera hub gevent."""
    runtime.run_blocking(_concat_bytes, paths, dest)


def _fallback_concat(paths, out_mp4, fps, stop_event=None):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(out_mp4) or None) as td:
        list_path = os.path.join(td, 'list.txt')
        lines = []
        for i, path in enumerate(paths):
            part = os.path.join(td, f'part{i}.mp4')
            _ffmpeg('-y', '-v', 'error', '-framerate', str(fps), '-i', path,
                    '-c:v', 'copy', part, stop_event=stop_event)
            lines.append(f"file '{part}'")
        with open(list_path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
        _ffmpeg('-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i',
                list_path, '-c:v', 'copy', '-movflags', '+faststart', out_mp4,
                stop_event=stop_event)


def mux_annexb(paths: list[str], out_mp4: str, fps: float = SOURCE_FPS,
               stop_event=None) -> None:
    """Gabungkan segmen Annex-B jadi satu MP4 pada resolusi sumber."""
    out_dir = os.path.dirname(out_mp4) or '.'
    os.makedirs(out_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix='.h264', dir=out_dir)
    os.close(fd)
    try:
        _concat_bytes_off_hub(paths, tmp)
        try:
            _ffmpeg('-y', '-v', 'error', '-framerate', str(fps), '-i', tmp,
                    '-c:v', 'copy', '-movflags', '+faststart', out_mp4,
                    stop_event=stop_event)
            if os.path.getsize(out_mp4) > 0:
                return
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        _fallback_concat(paths, out_mp4, fps, stop_event=stop_event)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def keyframe_at_or_before(mp4: str, seconds: float) -> float:
    """Detik keyframe terbesar <= ``seconds`` (0 bila tidak ada)."""
    out = _ffprobe('-v', 'error', '-select_streams', 'v:0',
                   '-skip_frame', 'nokey',
                   '-show_entries', 'frame=pts_time',
                   '-of', 'csv=p=0', mp4).stdout
    times = []
    for line in out.splitlines():
        line = line.strip().rstrip(',')
        if not line:
            continue
        try:
            times.append(float(line))
        except ValueError:
            continue
    candidates = [t for t in times if t <= seconds + 1e-6]
    return max(candidates) if candidates else 0.0


def trim_copy(src: str, out: str, start: float, duration: float,
              stop_event=None) -> None:
    """Potong tanpa re-encode. ``start`` wajib tepat di keyframe."""
    _ffmpeg('-y', '-v', 'error', '-ss', f'{start:.6f}', '-i', src,
            '-t', f'{duration:.6f}', '-c', 'copy',
            '-movflags', '+faststart', out, stop_event=stop_event)


def trim_reencode(src: str, out: str, start: float, duration: float,
                  stop_event=None) -> None:
    _ffmpeg('-y', '-v', 'error', '-ss', f'{start:.6f}', '-i', src,
            '-t', f'{duration:.6f}', '-c:v', 'libx264', '-crf', '20',
            '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart', out, stop_event=stop_event)


def rtsp_url(recorder, channel_number: int) -> str:
    user = quote(str(recorder.user), safe='')
    password = quote(str(recorder.password), safe='')
    return (
        f'rtsp://{user}:{password}@{recorder.host}:554/user={user}'
        f'&password={password}&channel={int(channel_number)}'
        '&stream=0.sdp?real_stream'
    )


def snapshot_jpeg(recorder, channel_number: int, out: str, timeout=20) -> bool:
    """Ambil satu frame JPEG. Gagal = False, tidak pernah raise."""
    try:
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        runtime.run_blocking(
            subprocess.run,
            ['ffmpeg', '-y', '-v', 'error', '-rtsp_transport', 'tcp',
             '-i', rtsp_url(recorder, channel_number),
             '-frames:v', '1', '-q:v', '2', out],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout,
        )
        return os.path.getsize(out) > 0
    except (subprocess.SubprocessError, OSError, ValueError):
        return False


def _crop_expr(crop) -> str | None:
    if not crop:
        return None
    x, y, w, h = (int(round(v)) for v in crop)
    w, h = max(2, w), max(2, h)
    return f'crop={w}:{h}:{max(0, x)}:{max(0, y)}'


def iter_frames(mp4: str, fps: float, size: int, crop: tuple | None):
    """Yield frame RGB ``size×size`` (np.uint8) dari ``mp4``."""
    filters = [f'fps={fps}']
    crop_expr = _crop_expr(crop)
    if crop_expr:
        filters.append(crop_expr)
    filters.append(f'scale={int(size)}:{int(size)}')
    cmd = ['ffmpeg', '-v', 'error', '-i', mp4,
           '-vf', ','.join(filters), '-f', 'rawvideo',
           '-pix_fmt', 'rgb24', 'pipe:1']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    stderr = drain_stderr(proc)
    state = setup_timeout(proc, timeout=None)
    frame_bytes = int(size) * int(size) * 3
    try:
        while True:
            chunk = runtime.run_blocking(proc.stdout.read, frame_bytes)
            if not chunk:
                break
            if len(chunk) < frame_bytes:
                break
            yield np.frombuffer(chunk, dtype=np.uint8).reshape(
                int(size), int(size), 3)
    finally:
        cancel_timeout(state)
        try:
            proc.stdout.close()
        except Exception:
            pass
        if proc.poll() is None:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        try:
            stderr.tail(wait=False)
        except Exception:
            pass
