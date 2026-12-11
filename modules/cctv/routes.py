"""REST API CCTV Surabaya (semua route ber-peran)."""

import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

from flask import jsonify, request, send_file, session

from . import (analysis, archive, audit, config, jobs, media, worker, zones)
from . import cctv_bp

_TZ = timezone(timedelta(hours=7))


def _err(msg: str, code: int = 400):
    return jsonify({'status': 'error', 'msg': msg}), code


def _body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _parse_dt(value) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError('waktu tidak valid')
    text = value.strip().replace('T', ' ')
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError('format waktu tidak valid') from None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(_TZ).replace(tzinfo=None)
    return parsed


def _channel(value) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError('nomor kanal tidak valid') from None
    if number < 1 or number > 64:
        raise ValueError('nomor kanal harus 1..64')
    return number


def _recorder(key):
    cfg = config.load_config()
    for rec in cfg.recorders:
        if rec.key == key:
            return cfg, rec
    raise ValueError('recorder tidak dikenal')


def _user() -> str:
    return str(session.get('user_name') or session.get('user_role') or '')


def _role() -> str:
    return str(session.get('user_role') or '')


def _include_all() -> bool:
    return session.get('user_role') == 'admin'


def _enabled_or_error():
    cfg = config.load_config()
    if not cfg.enabled:
        return cfg, _err('Fitur CCTV belum dikonfigurasi.', 503)
    return cfg, None


def _audit(action, **fields):
    try:
        base = config.base_dir(_current_app())
        audit.record(base, action, user=_user(), role=_role(),
                     ip=request.remote_addr, **fields)
    except Exception:
        pass


def _current_app():
    from flask import current_app
    return current_app


def resolve_job_file(base: str, job_id: str, filename: str,
                     allowed: set[str]) -> str | None:
    """Basename di ``allowed`` dan benar-benar berada di folder job."""
    name = unquote(str(filename or ''))
    if not name or name != os.path.basename(name):
        return None
    if '/' in name or '\\' in name or '..' in name:
        return None
    if name not in allowed:
        return None
    if not job_id or '/' in str(job_id) or '\\' in str(job_id) or '..' in str(job_id):
        return None
    job_dir = os.path.realpath(os.path.join(os.path.abspath(base), 'jobs',
                                            str(job_id)))
    candidate = os.path.realpath(os.path.join(job_dir, name))
    if not candidate.startswith(job_dir + os.sep):
        return None
    if not os.path.isfile(candidate):
        return None
    return candidate


def _job_for(job_id):
    job = jobs.get_job(job_id)
    if not job:
        return None, _err('Job tidak ditemukan.', 404)
    if not _include_all() and job.get('user') != _user():
        return None, _err('Job bukan milik Anda.', 403)
    return job, None


@cctv_bp.get('/api/cctv/status')
@config.cctv_required
def cctv_status():
    cfg, error = _enabled_or_error()
    if error:
        return error
    return jsonify({
        'status': 'ok',
        'enabled': True,
        'recorders': [{'key': r.key, 'label': r.label}
                      for r in cfg.recorders],
        'max_window_min': cfg.max_window_min,
        'max_zones': cfg.max_zones,
    })


@cctv_bp.get('/api/cctv/recorders')
@config.cctv_required
def cctv_recorders():
    cfg, error = _enabled_or_error()
    if error:
        return error
    return jsonify({'status': 'ok',
                    'recorders': [{'key': r.key, 'label': r.label}
                                  for r in cfg.recorders]})


def _cache_path(base, name):
    return os.path.join(os.path.abspath(base), 'cache', name)


@cctv_bp.get('/api/cctv/channels')
@config.cctv_required
def cctv_channels():
    cfg, error = _enabled_or_error()
    if error:
        return error
    key = str(request.args.get('recorder') or '')
    try:
        _cfg, rec = _recorder(key)
    except ValueError as exc:
        return _err(str(exc), 400)
    base = config.base_dir(_current_app())
    cache = _cache_path(base, f'channels-{rec.key}.json')
    fresh = False
    cached = None
    try:
        import json
        with open(cache, encoding='utf-8') as fh:
            data = json.load(fh)
        cached = data.get('items')
        fresh = time.time() - float(data.get('ts', 0)) < 3600
    except (OSError, ValueError):
        pass
    if fresh and cached:
        return jsonify({'status': 'ok', 'channels': cached, 'cached': True})
    try:
        with worker.dvrip.DvrClient(rec.host, rec.port) as client:
            client.login(rec.user, rec.password)
            titles = client.channel_titles()
        items = [{'number': i + 1, 'title': (title or '').strip()
                  or f'Kanal {i + 1}'}
                 for i, title in enumerate(titles)]
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        tmp = cache + '.tmp'
        import json
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump({'ts': time.time(), 'items': items}, fh)
        os.replace(tmp, cache)
        return jsonify({'status': 'ok', 'channels': items})
    except Exception:
        if cached:
            return jsonify({'status': 'ok', 'channels': cached,
                            'cached': True, 'stale': True})
        return _err('DVR tidak dapat dihubungi.', 502)


@cctv_bp.get('/api/cctv/snapshot')
@config.cctv_required
def cctv_snapshot():
    cfg, error = _enabled_or_error()
    if error:
        return error
    key = str(request.args.get('recorder') or '')
    try:
        _cfg, rec = _recorder(key)
        channel = _channel(request.args.get('channel'))
    except ValueError as exc:
        return _err(str(exc), 400)
    base = config.base_dir(_current_app())
    path = _cache_path(base, f'snap-{rec.key}-{channel}.jpg')
    try:
        if os.path.isfile(path) and time.time() - os.path.getmtime(path) < 30:
            return send_file(path, mimetype='image/jpeg', max_age=0)
    except OSError:
        pass
    tmp = f'{path}.{uuid.uuid4().hex}.jpg'
    if not media.snapshot_jpeg(rec, channel, tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        return _err('Snapshot tidak tersedia.', 502)
    os.replace(tmp, path)
    _audit('cctv.snapshot', recorder=rec.key, channel=channel)
    return send_file(path, mimetype='image/jpeg', max_age=0)


@cctv_bp.post('/api/cctv/search')
@config.cctv_required
def cctv_search():
    cfg, error = _enabled_or_error()
    if error:
        return error
    data = _body()
    try:
        _cfg, rec = _recorder(str(data.get('recorder') or ''))
        channel = _channel(data.get('channel'))
        begin = _parse_dt(data.get('begin'))
        end = _parse_dt(data.get('end'))
        archive.validate_window(
            begin, end, max_window_min=cfg.max_window_min,
            retention_days=cfg.retention_days, now=datetime.now())
        items = worker.search_archive(rec, channel, begin, end)
        plan = archive.plan_download(
            items, begin, end, max_window_min=cfg.max_window_min,
            retention_days=cfg.retention_days, now=datetime.now())
    except ValueError as exc:
        return _err(str(exc), 400)
    except archive.NoArchive as exc:
        return _err(str(exc), 404)
    except Exception:
        return _err('Gagal membaca arsip DVR.', 502)
    segments = [{
        'begin': item.begin.strftime('%Y-%m-%d %H:%M:%S'),
        'end': item.end.strftime('%Y-%m-%d %H:%M:%S'),
        'name': os.path.basename(item.name),
        'tag': worker._tag(item.name),
    } for item in plan.files]
    _audit('cctv.search', recorder=rec.key, channel=channel,
           begin=begin.strftime('%Y-%m-%d %H:%M:%S'),
           end=end.strftime('%Y-%m-%d %H:%M:%S'))
    return jsonify({
        'status': 'ok',
        'segments': segments,
        'count': len(segments),
        'plan': {'offset': plan.offset, 'duration': plan.duration,
                 'gaps': list(plan.gaps)},
    })


@cctv_bp.get('/api/cctv/zones')
@config.cctv_required
def cctv_zones_list():
    cfg, error = _enabled_or_error()
    if error:
        return error
    try:
        _cfg, rec = _recorder(str(request.args.get('recorder') or ''))
        channel = _channel(request.args.get('channel'))
    except ValueError as exc:
        return _err(str(exc), 400)
    base = config.base_dir(_current_app())
    return jsonify({'status': 'ok', 'zones': zones.load(base, rec.key, channel)})


@cctv_bp.post('/api/cctv/zones')
@config.cctv_required
def cctv_zones_save():
    cfg, error = _enabled_or_error()
    if error:
        return error
    data = _body()
    try:
        _cfg, rec = _recorder(str(data.get('recorder') or ''))
        channel = _channel(data.get('channel'))
        zone = zones.save(config.base_dir(_current_app()), rec.key, channel,
                          data.get('name') or '', data.get('box') or {})
    except ValueError as exc:
        return _err(str(exc), 400)
    _audit('cctv.zone.save', recorder=rec.key, channel=channel)
    return jsonify({'status': 'ok', 'zone': zone})


@cctv_bp.delete('/api/cctv/zones')
@config.cctv_required
def cctv_zones_delete():
    cfg, error = _enabled_or_error()
    if error:
        return error
    data = _body()
    try:
        _cfg, rec = _recorder(str(data.get('recorder') or ''))
        channel = _channel(data.get('channel'))
        removed = zones.remove(config.base_dir(_current_app()), rec.key,
                               channel, str(data.get('id') or ''))
    except ValueError as exc:
        return _err(str(exc), 400)
    if not removed:
        return _err('Zona tidak ditemukan.', 404)
    _audit('cctv.zone.delete', recorder=rec.key, channel=channel)
    return jsonify({'status': 'ok'})


def _job_zones(raw, base, recorder, channel, limit):
    saved = {z['id']: z for z in zones.load(base, recorder, channel)}
    result = []
    for item in raw or []:
        if not isinstance(item, dict):
            raise ValueError('zona tidak valid')
        if 'box' in item:
            box = zones.validate(item['box'])
            result.append({'id': item.get('id'), 'name': item.get('name') or '',
                           'box': list(box)})
        elif str(item.get('id')) in saved:
            result.append(saved[str(item.get('id'))])
        else:
            raise ValueError('zona tidak ditemukan')
    if len(result) > limit:
        raise ValueError(f'maksimum {limit} zona per job')
    return result


@cctv_bp.post('/api/cctv/jobs')
@config.cctv_required
def cctv_job_create():
    cfg, error = _enabled_or_error()
    if error:
        return error
    data = _body()
    try:
        _cfg, rec = _recorder(str(data.get('recorder') or ''))
        channel = _channel(data.get('channel'))
        begin = _parse_dt(data.get('begin'))
        end = _parse_dt(data.get('end'))
        archive.validate_window(
            begin, end, max_window_min=cfg.max_window_min,
            retention_days=cfg.retention_days, now=datetime.now())
        mode = str(data.get('mode') or 'export')
        if mode not in ('export', 'analyze', 'both'):
            raise ValueError('mode tidak valid')
        base = config.base_dir(_current_app())
        picked = _job_zones(data.get('zones') or [], base, rec.key, channel,
                            cfg.max_zones)
        raw_filters = data.get('filters') or {}
        if not isinstance(raw_filters, dict):
            raise ValueError('filter tidak valid')
        filters = {key: bool(raw_filters.get(key))
                   for key in ('person', 'vehicle', 'region_change')}
        job = jobs.create_job(
            base, user=_user(), role=_role(), recorder=rec.key,
            channel=channel, channel_title=str(data.get('channel_title') or ''),
            begin=begin, end=end, mode=mode, zones=picked, filters=filters)
    except ValueError as exc:
        return _err(str(exc), 400)
    except jobs.JobRejected as exc:
        return _err(str(exc), 503)
    except Exception:
        return _err('Gagal membuat job CCTV.', 500)
    _audit('cctv.job.create', recorder=rec.key, channel=channel,
           begin=begin.strftime('%Y-%m-%d %H:%M:%S'),
           end=end.strftime('%Y-%m-%d %H:%M:%S'), job=job['id'])
    return jsonify({'status': 'ok', 'job': job})


@cctv_bp.get('/api/cctv/jobs')
@config.cctv_required
def cctv_jobs_list():
    _cfg, error = _enabled_or_error()
    if error:
        return error
    return jsonify({'status': 'ok',
                    'jobs': jobs.list_jobs(_user(), include_all=_include_all())})


@cctv_bp.get('/api/cctv/jobs/<job_id>')
@config.cctv_required
def cctv_job_get(job_id):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    return jsonify({'status': 'ok', 'job': job})


@cctv_bp.post('/api/cctv/jobs/<job_id>/cancel')
@config.cctv_required
def cctv_job_cancel(job_id):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    if not jobs.cancel_job(job_id, _user(), include_all=_include_all()):
        return _err('Job tidak dapat dibatalkan.', 404)
    _audit('cctv.job.cancel', job=job_id)
    return jsonify({'status': 'ok'})


@cctv_bp.delete('/api/cctv/jobs/<job_id>')
@config.cctv_required
def cctv_job_delete(job_id):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    if job.get('status') in ('antre', 'jalan'):
        return _err('Batalkan job sebelum menghapus.', 409)
    if not jobs.delete_job(job_id, _user(), include_all=_include_all()):
        return _err('Job tidak dapat dihapus.', 404)
    _audit('cctv.job.delete', job=job_id)
    return jsonify({'status': 'ok'})


@cctv_bp.get('/api/cctv/jobs/<job_id>/download/<path:filename>')
@config.cctv_required
def cctv_job_download(job_id, filename):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    base = config.base_dir(_current_app())
    allowed = set(job.get('files') or []) | {'output.mp4', 'moments.json'}
    path = resolve_job_file(base, job_id, filename, allowed)
    if not path:
        return _err('Berkas tidak ditemukan.', 404)
    _audit('cctv.download', job=job_id, file=os.path.basename(path))
    return send_file(path, as_attachment=True,
                     download_name=f"cctv-{job_id}-{os.path.basename(path)}")


@cctv_bp.get('/api/cctv/jobs/<job_id>/moment/<int:index>.mp4')
@config.cctv_required
def cctv_job_moment(job_id, index):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    moments = job.get('moments') or []
    if index < 0 or index >= len(moments):
        return _err('Momen tidak ditemukan.', 404)
    base = config.base_dir(_current_app())
    job_dir = os.path.join(base, 'jobs', job_id)
    output = os.path.join(job_dir, 'output.mp4')
    path = os.path.join(job_dir, f'moment_{index}.mp4')
    if not os.path.isfile(path):
        if not os.path.isfile(output):
            return _err('MP4 belum tersedia.', 404)
        moment = moments[index]
        start = max(0.0, float(moment.get('start', 0)) - 5.0)
        end = float(moment.get('end', start)) + 5.0
        keyframe = media.keyframe_at_or_before(output, start)
        duration = max(0.5, end - keyframe)
        tmp = os.path.join(job_dir, f'moment_{index}.{uuid.uuid4().hex}.mp4')
        try:
            try:
                media.trim_copy(output, tmp, keyframe, duration)
                if media.probe_duration(tmp) < 0.5:
                    raise RuntimeError('kosong')
            except Exception:
                media.trim_reencode(output, tmp, keyframe, duration)
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
    return send_file(path, as_attachment=False,
                     download_name=f'momen-{index + 1}.mp4',
                     mimetype='video/mp4')


@cctv_bp.get('/api/cctv/jobs/<job_id>/thumb/<int:index>.jpg')
@config.cctv_required
def cctv_job_thumb(job_id, index):
    _cfg, error = _enabled_or_error()
    if error:
        return error
    job, error = _job_for(job_id)
    if error:
        return error
    base = config.base_dir(_current_app())
    name = f'thumb_{int(index)}.jpg'
    path = resolve_job_file(base, job_id, name, {name})
    if not path:
        return _err('Thumbnail tidak ditemukan.', 404)
    return send_file(path, mimetype='image/jpeg')
