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


@pytest.mark.skipif(not os.path.isfile(MODEL), reason='model belum diunduh')
def test_model_smoke():
    frame = np.zeros((256, 256, 3), np.uint8)
    det = analysis.Detector(MODEL).detect(frame)
    assert isinstance(det, list)
