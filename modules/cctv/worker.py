"""Pipeline job CCTV: cari, unduh, susun MP4, dan analisis."""

import json
import os
import shutil
from datetime import datetime, timedelta, timezone

from . import analysis, archive, audit, config, download, dvrip, jobs, media

_TZ = timezone(timedelta(hours=7))


def _naive(value) -> datetime:
    parsed = datetime.fromisoformat(str(value))
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(_TZ).replace(tzinfo=None)
    return parsed


def _stop(job) -> None:
    if jobs.job_event(job['id']).is_set():
        raise download.JobCancelled('Job dibatalkan.')


def _save(base, job, **fields) -> None:
    jobs.update(base, job, **fields)


def _audit(base, job, action, **fields) -> None:
    audit.record(base, action, user=job.get('user'), role=job.get('role'),
                 ip='worker', job=job.get('id'), **fields)


def _recorder(cfg, key):
    for rec in cfg.recorders:
        if rec.key == key:
            return rec
    raise RuntimeError('Recorder CCTV tidak tersedia.')


def search_archive(recorder, channel, begin, end) -> list[dict]:
    """Ambil daftar file arsip (tanpa mengunduh)."""
    with dvrip.DvrClient(recorder.host, recorder.port) as client:
        client.login(recorder.user, recorder.password)
        return client.query_files(archive.channel_index(channel), begin, end)


def _tag(name: str) -> str:
    for tag in ('[R]', '[M]'):
        if tag in name:
            return tag.strip('[]')
    return ''


def _write_json(path: str, data) -> None:
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _trim(full: str, output: str, start: float, duration: float,
          stop_event=None) -> None:
    try:
        media.trim_copy(full, output, start, duration,
                        stop_event=stop_event)
        if media.probe_duration(output) >= max(0.5, duration * 0.5):
            return
    except Exception:
        if stop_event is not None and stop_event.is_set():
            raise
    media.trim_reencode(full, output, start, duration,
                        stop_event=stop_event)


def _model_path() -> str:
    """Lokasi model ONNX; pesan jelas bila hilang setelah rebuild image."""
    path = os.environ.get('CCTV_MODEL_PATH') or analysis.DEFAULT_MODEL
    if not os.path.isfile(path):
        raise RuntimeError(
            'Model deteksi CCTV tidak ditemukan. Salin '
            'tiny-yolov3-11.onnx ke data/cctv/models atau jalankan '
            'modules/cctv/models/fetch.sh.')
    return path


def run_job(base: str, job: dict) -> None:
    base = os.path.abspath(base)
    cfg = config.load_config()
    job_dir = os.path.join(base, 'jobs', job['id'])
    os.makedirs(job_dir, exist_ok=True)
    stop_event = jobs.job_event(job['id'])
    recorder = _recorder(cfg, job['recorder'])
    begin = _naive(job['begin'])
    end = _naive(job['end'])

    _stop(job)
    _save(base, job, stage='cari', progress=2, message='Mencari arsip...')
    items = search_archive(recorder, job['channel'], begin, end)
    plan = archive.plan_download(
        items, begin, end, max_window_min=cfg.max_window_min,
        retention_days=cfg.retention_days, now=datetime.now())
    job['files'] = [f.name for f in plan.files]
    _save(base, job, files=job['files'], progress=4,
          message=f'{len(plan.files)} file arsip ditemukan.')
    _audit(base, job, 'cctv.search', recorder=job['recorder'],
           channel=job['channel'], begin=job['begin'], end=job['end'])

    srcs = []
    total = max(1, len(plan.files))
    for index, item in enumerate(plan.files):
        _stop(job)
        _save(base, job, stage='unduh',
              progress=5 + int(40 * index / total),
              message=f'Mengunduh file {index + 1}/{len(plan.files)}...')
        target = os.path.join(job_dir, f'src_{index}.h264')
        expected_frames = max(1, int(round(item.seconds * media.SOURCE_FPS)))
        stats = download.download_file(
            recorder, item, target,
            stop_event=jobs.job_event(job['id']),
            idle_timeout=cfg.fetch_idle_seconds,
            max_seconds=cfg.fetch_max_seconds,
            max_frames=expected_frames)
        if stats.bytes <= 0:
            raise RuntimeError('DVR tidak mengirim data arsip.')
        srcs.append(target)
        _save(base, job, progress=5 + int(40 * (index + 1) / total))

    _stop(job)
    _save(base, job, stage='susun', progress=46, message='Menyusun MP4...')
    full = os.path.join(job_dir, 'full.mp4')
    output = os.path.join(job_dir, 'output.mp4')
    media.mux_annexb(srcs, full, stop_event=stop_event)

    actual_start = media.keyframe_at_or_before(full, plan.offset)
    duration_out = plan.offset + plan.duration - actual_start
    if duration_out <= 0.2:
        actual_start = max(0.0, plan.offset)
        duration_out = plan.duration
    _trim(full, output, actual_start, duration_out, stop_event=stop_event)

    duration = media.probe_duration(output)
    if duration < max(0.5, duration_out * 0.5) or duration > duration_out + 5:
        media.trim_reencode(full, output, actual_start, duration_out,
                            stop_event=stop_event)
        duration = media.probe_duration(output)
    frames = media.probe_frames(output)
    coverage = frames / (media.SOURCE_FPS * duration_out) if duration_out else 0
    lead = max(0.0, plan.offset - actual_start)
    message = 'MP4 siap.'
    if coverage < 0.98:
        message = 'cakupan rekaman rendah'
    _save(base, job, progress=60, actual_start=actual_start,
          lead_seconds=lead, coverage=round(coverage, 4), message=message)

    if job.get('mode') in ('analyze', 'both'):
        _stop(job)
        _save(base, job, stage='analisis', progress=60,
              message='Menganalisis objek...')
        detector = analysis.Detector(_model_path(), size=cfg.detect_size)
        metrics = {}
        moments = analysis.analyze_video(
            output, zones=job.get('zones') or [],
            filters=job.get('filters') or {}, detector=detector,
            motion_fps=cfg.motion_fps, detect_fps=cfg.detect_fps,
            progress_cb=lambda frac: _save(
                base, job, progress=60 + int(38 * frac)),
            stop_event=stop_event, metrics=metrics)
        metrics.update({'detect_fps': cfg.detect_fps,
                        'detect_size': cfg.detect_size})
        _write_json(os.path.join(job_dir, 'moments.json'), moments)
        note = ' (analisis dipersingkat: batas inferensi tercapai)' \
            if metrics.get('truncated') else ''
        _save(base, job, moments=moments, metrics=metrics, progress=98,
              message=f'{len(moments)} momen ditemukan.{note}')

    _stop(job)
    for path in srcs:
        try:
            os.remove(path)
        except OSError:
            pass
    try:
        os.remove(full)
    except OSError:
        pass
    shutil.rmtree(os.path.join(job_dir, 'frames'), ignore_errors=True)
    _save(base, job, stage='selesai', progress=100, message=message)
    _audit(base, job, 'cctv.done', recorder=job['recorder'],
           channel=job['channel'], file='output.mp4')
