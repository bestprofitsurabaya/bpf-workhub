"""Gerbang gerakan, detektor ONNX, dan penggabungan momen."""

import os
import subprocess
import time
from dataclasses import dataclass

import numpy as np
from PIL import Image

from . import media, runtime

DEFAULT_MODEL = os.path.join(os.path.dirname(__file__), 'models',
                             'tiny-yolov3-11.onnx')
PERSON = 0
VEHICLES = frozenset({1, 2, 3, 5, 7})
SUPPORTED = frozenset({PERSON}) | VEHICLES
CLASS_NAMES = {0: 'orang', 1: 'sepeda', 2: 'mobil', 3: 'motor',
               5: 'bus', 7: 'truk'}
_OUT_BOXES = 'yolonms_layer_1'
_OUT_SCORES = 'yolonms_layer_1:1'
_OUT_CLASSES = 'yolonms_layer_1:2'


@dataclass(frozen=True)
class Detection:
    label: str
    cls: int
    score: float
    box: tuple[float, float, float, float]   # x1,y1,x2,y2 piksel frame


class Detector:
    def __init__(self, model_path, size=256, conf=0.35):
        import onnxruntime as ort

        self.size = int(size)
        self.conf = float(conf)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            model_path, sess_options=options,
            providers=['CPUExecutionProvider'])
        self._input = self.session.get_inputs()[0].name
        self._shape = 'image_shape'

    def detect(self, frame_rgb, crop=None) -> list[Detection]:
        image = Image.fromarray(np.asarray(frame_rgb, dtype=np.uint8))
        image = image.resize((self.size, self.size), Image.BILINEAR)
        array = np.asarray(image, dtype=np.float32) / 255.0
        tensor = np.transpose(array, (2, 0, 1))[None, ...]
        shape = np.array([[self.size, self.size]], dtype=np.float32)
        names = [o.name for o in self.session.get_outputs()]
        out = dict(zip(names, self.session.run(
            names, {self._input: tensor, self._shape: shape})))
        return _decode(out[_OUT_BOXES], out[_OUT_SCORES], out[_OUT_CLASSES],
                       self.size, crop, self.conf)


def _clamp(value, low, high):
    return max(low, min(high, value))


def _decode(boxes, scores, classes, size, crop, conf) -> list[Detection]:
    """Dekode output NMS bawaan Tiny YOLOv3 ke koordinat frame sumber."""
    found = []
    if boxes is None or scores is None or classes is None:
        return found
    if crop:
        cx, cy, cw, ch = (float(v) for v in crop)
    else:
        cx, cy, cw, ch = 0.0, 0.0, float(size), float(size)
    rows = int(classes.shape[1]) if classes.ndim >= 3 else 0
    for i in range(rows):
        try:
            _batch, cls, idx = (int(v) for v in classes[0, i][:3])
        except (TypeError, ValueError, IndexError):
            continue
        if cls not in SUPPORTED:
            continue
        if idx < 0 or idx >= boxes.shape[1] or cls >= scores.shape[1]:
            continue
        score = float(scores[0, cls, idx])
        if score < conf:
            continue
        y1, x1, y2, x2 = (float(v) for v in boxes[0, idx])
        x1 = _clamp(x1, 0.0, size) * cw / size + cx
        x2 = _clamp(x2, 0.0, size) * cw / size + cx
        y1 = _clamp(y1, 0.0, size) * ch / size + cy
        y2 = _clamp(y2, 0.0, size) * ch / size + cy
        x1, x2 = _clamp(x1, cx, cx + cw), _clamp(x2, cx, cx + cw)
        y1, y2 = _clamp(y1, cy, cy + ch), _clamp(y2, cy, cy + ch)
        if x2 <= x1 or y2 <= y1:
            continue
        found.append(Detection(CLASS_NAMES[cls], cls, score,
                               (x1, y1, x2, y2)))
    found.sort(key=lambda d: d.score, reverse=True)
    return found


def _gray160(frame) -> np.ndarray:
    image = Image.fromarray(np.asarray(frame, dtype=np.uint8)).convert('L')
    return np.asarray(image.resize((160, 120), Image.BILINEAR),
                      dtype=np.float32)


def motion_intervals(frames, fps, *, threshold=8.0, min_ratio=0.01,
                     pad=1.0, gap=1.0,
                     stop_event=None) -> list[tuple[float, float]]:
    """Interval detik yang punya gerakan; frame pertama jadi latar awal."""
    fps = float(fps) or 1.0
    active = []
    background = None
    index = 0
    for frame in frames:
        if stop_event is not None and stop_event.is_set():
            break
        gray = _gray160(frame)
        if background is None:
            background = gray
            index += 1
            continue
        diff = np.abs(gray - background)
        ratio = float(np.count_nonzero(diff > threshold)) / diff.size
        background = 0.95 * background + 0.05 * gray
        if ratio >= min_ratio:
            active.append(index / fps)
        index += 1
    if not active:
        return []
    spans = []
    start = prev = active[0]
    step = 1.0 / fps
    for moment in active[1:]:
        if moment - prev > gap + step:
            spans.append((start, prev + step))
            start = moment
        prev = moment
    spans.append((start, prev + step))
    return [(max(0.0, a - pad), b + pad) for a, b in spans]


def region_change(before, after, *, threshold=12.0, min_ratio=0.02) -> dict:
    before_arr = np.asarray(before, dtype=np.float32)
    after_arr = np.asarray(after, dtype=np.float32)
    if before_arr.shape != after_arr.shape:
        raise ValueError('frame perubahan area tidak seukuran')
    if before_arr.ndim == 3:
        diff = np.abs(after_arr - before_arr).mean(axis=2)
    else:
        diff = np.abs(after_arr - before_arr)
    ratio = float(np.count_nonzero(diff > threshold)) / diff.size
    return {
        'ratio': ratio,
        'changed': ratio >= min_ratio,
        'before': np.asarray(before, dtype=np.uint8),
        'after': np.asarray(after, dtype=np.uint8),
    }


def merge_moments(items, *, gap=5.0) -> list[dict]:
    grouped = {}
    for item in items or []:
        key = (item.get('label'), item.get('zone_id'))
        grouped.setdefault(key, []).append(dict(item))
    merged = []
    for group in grouped.values():
        group.sort(key=lambda m: float(m.get('start', 0)))
        current = None
        for item in group:
            if current is None:
                current = item
                continue
            if float(item['start']) - float(current['end']) <= gap:
                current['end'] = max(float(current['end']),
                                     float(item['end']))
                if float(item.get('score', 0)) > float(
                        current.get('score', 0)):
                    current['score'] = item.get('score', 0)
                    for key in ('thumb_index', 'thumb_before', 'thumb_after'):
                        if key in item:
                            current[key] = item[key]
            else:
                merged.append(current)
                current = item
        if current is not None:
            merged.append(current)
    merged.sort(key=lambda m: (float(m.get('start', 0)),
                               str(m.get('label', ''))))
    return merged


def _probe_size(path: str) -> tuple[int, int]:
    out = runtime.run_blocking(
        subprocess.run,
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
         '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', path],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=60).stdout.strip()
    try:
        width, height = out.splitlines()[0].split('x')[:2]
        return int(width), int(height)
    except (IndexError, ValueError):
        return 960, 1080


def _box_tuple(zone):
    box = zone.get('box') if isinstance(zone, dict) else zone
    if isinstance(box, dict):
        return tuple(float(box[k]) for k in ('x', 'y', 'w', 'h'))
    return tuple(float(v) for v in box)


def _crop_px(zone, width, height):
    x, y, w, h = _box_tuple(zone)
    cw, ch = max(2, int(round(w * width))), max(2, int(round(h * height)))
    cx = max(0, int(round(x * width)))
    cy = max(0, int(round(y * height)))
    cw = min(cw, max(2, width - cx))
    ch = min(ch, max(2, height - cy))
    return (cx, cy, cw, ch)


def _save_thumb(base, frame, index) -> int | None:
    try:
        path = os.path.join(base, f'thumb_{index}.jpg')
        Image.fromarray(np.asarray(frame, dtype=np.uint8)).save(
            path, 'JPEG', quality=80)
        return index
    except Exception:
        return None


def _prune_thumbs(base, moments) -> None:
    """Hapus JPEG yang tidak lagi dirujuk momen (mis. setelah penggabungan)."""
    keep = set()
    for item in moments or []:
        for key in ('thumb_index', 'thumb_before', 'thumb_after'):
            value = item.get(key)
            if isinstance(value, int):
                keep.add(f'thumb_{value}.jpg')
    try:
        names = os.listdir(base)
    except OSError:
        return
    for name in names:
        if (name.startswith('thumb_') and name.endswith('.jpg')
                and name not in keep):
            try:
                os.remove(os.path.join(base, name))
            except OSError:
                pass


def analyze_video(mp4, *, zones, filters, detector, motion_fps=4.0,
                  detect_fps=2.0, progress_cb=None, stop_event=None,
                  metrics=None) -> list[dict]:
    """Analisis satu MP4 per zona; thumbnail ditulis di folder MP4."""
    base = os.path.dirname(os.path.abspath(mp4))
    width, height = _probe_size(mp4)
    cfg = filters or {}
    want_person = bool(cfg.get('person'))
    want_vehicle = bool(cfg.get('vehicle'))
    want_region = bool(cfg.get('region_change'))
    allowed = set()
    if want_person:
        allowed.add(PERSON)
    if want_vehicle:
        allowed |= set(VEHICLES)
    stats = metrics if metrics is not None else {}
    stats.setdefault('inferences', 0)
    stats.setdefault('truncated', False)
    stats.setdefault('zones', 0)
    stats.setdefault('elapsed', 0.0)
    if not allowed and not want_region:
        return []

    from .config import load_config
    max_inferences = load_config().max_inferences
    zone_list = zones or [{'id': None, 'name': '', 'box': [0, 0, 1, 1]}]
    size = int(getattr(detector, 'size', 256) or 256)
    started = time.monotonic()
    moments = []
    thumb_index = 0
    stopped = False
    for z_index, zone in enumerate(zone_list):
        if stop_event is not None and stop_event.is_set():
            stopped = True
            break
        crop = _crop_px(zone, width, height) if zones else None
        intervals = motion_intervals(
            media.iter_frames(mp4, motion_fps, 160, crop), motion_fps,
            stop_event=stop_event)
        stats['zones'] += 1
        zone_id = zone.get('id') if isinstance(zone, dict) else None
        zone_name = zone.get('name') if isinstance(zone, dict) else ''
        before = None
        frame_index = 0
        step = 1.0 / float(detect_fps or 1.0)
        for frame in media.iter_frames(mp4, detect_fps, size, crop):
            if stop_event is not None and stop_event.is_set():
                stopped = True
                break
            moment_time = frame_index * step
            frame_index += 1
            candidate = any(a - step <= moment_time <= b + step
                            for a, b in intervals)
            if not candidate:
                # Bingkai terakhir saat adegan diam = baseline pembanding.
                before = frame.copy()
                continue
            if before is None:
                before = frame.copy()
            if want_region:
                change = region_change(before, frame)
                if change['changed']:
                    before_thumb = _save_thumb(
                        base, change['before'], thumb_index)
                    if before_thumb is not None:
                        thumb_index += 1
                    after_thumb = _save_thumb(
                        base, change['after'], thumb_index)
                    if after_thumb is not None:
                        thumb_index += 1
                    moments.append({
                        'start': moment_time,
                        'end': moment_time + step,
                        'label': 'perubahan',
                        'score': change['ratio'],
                        'zone_id': zone_id,
                        'zone_name': zone_name,
                        'thumb_before': before_thumb,
                        'thumb_after': after_thumb,
                        'thumb_index': after_thumb,
                    })
                    # Bandingkan bingkai berikutnya dengan kondisi BARU supaya
                    # satu perubahan tidak memicu momen di setiap bingkai.
                    before = frame.copy()
            if allowed:
                if stats['inferences'] >= max_inferences:
                    stats['truncated'] = True
                    stopped = True
                    break
                stats['inferences'] += 1
                detections = runtime.run_blocking(
                    detector.detect, frame, crop=crop)
                for det in detections:
                    if det.cls not in allowed:
                        continue
                    thumb = _save_thumb(base, frame, thumb_index)
                    if thumb is not None:
                        thumb_index += 1
                    moments.append({
                        'start': moment_time,
                        'end': moment_time + step,
                        'label': det.label,
                        'score': float(det.score),
                        'zone_id': zone_id,
                        'zone_name': zone_name,
                        'thumb_index': thumb,
                    })
        if progress_cb is not None:
            try:
                progress_cb((z_index + 1) / len(zone_list))
            except Exception:
                pass
        if stopped:
            break
    stats['elapsed'] = time.monotonic() - started
    merged = merge_moments(moments)
    _prune_thumbs(base, merged)
    return merged
