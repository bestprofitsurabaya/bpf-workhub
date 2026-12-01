import os

import numpy as np
import pytest

from modules.cctv import analysis

MODEL = os.path.join(os.path.dirname(__file__), '..', 'modules', 'cctv',
                     'models', 'tiny-yolov3-11.onnx')


def test_decode_output_scales_box():
    boxes = np.array([[[10., 20., 30., 40.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    scores[0, 0, 0] = 0.9
    classes = np.array([[[0, 0, 0]]], dtype=np.int32)
    det = analysis._decode(boxes, scores, classes, 256, (0, 0, 256, 256), 0.35)
    assert det[0].label == 'orang'
    assert det[0].box == (20.0, 10.0, 40.0, 30.0)   # x1,y1,x2,y2


def test_decode_rejects_low_score():
    boxes = np.array([[[1., 1., 2., 2.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    classes = np.array([[[0, 0, 0]]], dtype=np.int32)
    assert analysis._decode(boxes, scores, classes, 256,
                            (0, 0, 256, 256), 0.35) == []


def test_decode_maps_crop():
    boxes = np.array([[[10., 20., 30., 40.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    scores[0, 0, 0] = 0.9
    classes = np.array([[[0, 0, 0]]], dtype=np.int32)
    det = analysis._decode(boxes, scores, classes, 256,
                           (100, 50, 512, 512), 0.35)
    assert det[0].box == (140.0, 70.0, 180.0, 110.0)


def test_decode_ignores_unwanted_class():
    boxes = np.array([[[10., 20., 30., 40.]]], dtype=np.float32)
    scores = np.zeros((1, 80, 1), dtype=np.float32)
    scores[0, 4, 0] = 0.9   # botol: bukan filter fase 1
    classes = np.array([[[0, 4, 0]]], dtype=np.int32)
    assert analysis._decode(boxes, scores, classes, 256,
                            (0, 0, 256, 256), 0.35) == []


def test_motion_intervals_merges():
    dark = [np.zeros((40, 40, 3), np.uint8) for _ in range(5)]
    bright = [np.full((40, 40, 3), 255, np.uint8) for _ in range(5)]
    spans = analysis.motion_intervals(dark + bright + dark, fps=1, pad=0)
    assert spans and spans[0][0] <= 5 <= spans[0][1]


def test_region_change_detects_new_object():
    before = np.zeros((100, 100, 3), np.uint8)
    after = before.copy()
    after[20:60, 20:60] = 255
    result = analysis.region_change(before, after)
    assert result['changed'] is True
    assert result['ratio'] >= 0.02


def test_merge_moments():
    items = [{'start': 10, 'end': 11, 'label': 'orang', 'score': .9},
             {'start': 13, 'end': 14, 'label': 'orang', 'score': .8}]
    merged = analysis.merge_moments(items, gap=5)
    assert len(merged) == 1 and merged[0]['start'] == 10
    assert merged[0]['end'] == 14


def test_merge_moments_keeps_best_thumb_pair():
    items = [{'start': 10, 'end': 11, 'label': 'perubahan', 'score': .2,
              'thumb_before': 0, 'thumb_after': 1},
             {'start': 12, 'end': 13, 'label': 'perubahan', 'score': .8,
              'thumb_before': 2, 'thumb_after': 3}]
    merged = analysis.merge_moments(items, gap=5)
    assert merged[0]['thumb_before'] == 2
    assert merged[0]['thumb_after'] == 3


def test_region_change_fires_once_and_keeps_before_after(tmp_path, monkeypatch):
    """Satu perubahan adegan tidak boleh memicu momen di setiap bingkai."""
    dark = np.zeros((60, 80, 3), np.uint8)
    bright = np.full((60, 80, 3), 255, np.uint8)
    motion = [dark] * 3 + [bright] * 12
    detect = [dark] * 4 + [bright] * 12

    def fake_frames(mp4, fps, size, crop):
        return iter(motion if float(fps) == 4.0 else detect)

    monkeypatch.setattr(analysis.media, 'iter_frames', fake_frames)
    monkeypatch.setattr(analysis, '_probe_size', lambda path: (80, 60))

    moments = analysis.analyze_video(
        str(tmp_path / 'x.mp4'), zones=[],
        filters={'region_change': True}, detector=object())

    changes = [m for m in moments if m['label'] == 'perubahan']
    assert len(changes) == 1
    item = changes[0]
    assert isinstance(item['thumb_before'], int)
    assert isinstance(item['thumb_after'], int)
    for key in ('thumb_before', 'thumb_after'):
        path = tmp_path / f"thumb_{item[key]}.jpg"
        assert path.is_file() and path.stat().st_size > 0


def test_analysis_truncates_at_inference_budget(tmp_path, monkeypatch):
    import modules.cctv.config as config

    dark = np.zeros((60, 80, 3), np.uint8)
    bright = np.full((60, 80, 3), 255, np.uint8)
    motion = [dark] * 3 + [bright] * 12
    detect = [dark] * 4 + [bright] * 12

    def fake_frames(mp4, fps, size, crop):
        return iter(motion if float(fps) == 4.0 else detect)

    monkeypatch.setattr(analysis.media, 'iter_frames', fake_frames)
    monkeypatch.setattr(analysis, '_probe_size', lambda path: (80, 60))
    monkeypatch.setattr(config, 'load_config',
                        lambda env=None: type('C', (), {'max_inferences': 1})())

    calls = []

    class FakeDetector:
        size = 256

        def detect(self, frame, crop=None):
            calls.append(1)
            return [analysis.Detection('orang', 0, 0.9, (1, 1, 2, 2))]

    metrics = {}
    moments = analysis.analyze_video(
        str(tmp_path / 'x.mp4'), zones=[],
        filters={'person': True}, detector=FakeDetector(), metrics=metrics)

    assert metrics['truncated'] is True
    assert metrics['inferences'] == 1
    assert len(calls) == 1
    assert len(moments) == 1


def test_prune_thumbs_removes_unreferenced(tmp_path):
    for i in range(3):
        (tmp_path / f'thumb_{i}.jpg').write_bytes(b'x')
    (tmp_path / 'keep.txt').write_text('bukan thumb')
    analysis._prune_thumbs(str(tmp_path), [
        {'thumb_before': 0, 'thumb_after': 2}])
    assert sorted(p.name for p in tmp_path.glob('thumb_*.jpg')) == [
        'thumb_0.jpg', 'thumb_2.jpg']
    assert (tmp_path / 'keep.txt').is_file()


@pytest.mark.skipif(not os.path.isfile(MODEL), reason='model belum diunduh')
def test_model_smoke():
    frame = np.zeros((256, 256, 3), np.uint8)
    det = analysis.Detector(MODEL).detect(frame)
    assert isinstance(det, list)
