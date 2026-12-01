import pytest

from modules.cctv import zones


def test_validate_accepts_and_rejects():
    assert zones.validate({'x': 0.1, 'y': 0.2, 'w': 0.3, 'h': 0.4}) == \
        (0.1, 0.2, 0.3, 0.4)
    with pytest.raises(ValueError):
        zones.validate({'x': -0.1, 'y': 0, 'w': 0.2, 'h': 0.2})
    with pytest.raises(ValueError):
        zones.validate({'x': 0.9, 'y': 0, 'w': 0.2, 'h': 0.2})


def test_crop_filter():
    assert zones.crop_filter((0.1, 0.2, 0.3, 0.4), 960, 1080) == \
        'crop=288:432:96:216'


def test_max_three(tmp_path):
    for i in range(3):
        zones.save(str(tmp_path), 'dvr2', 20, f'z{i}',
                   {'x': 0, 'y': 0, 'w': 1, 'h': 1})
    with pytest.raises(ValueError):
        zones.save(str(tmp_path), 'dvr2', 20, 'z4',
                   {'x': 0, 'y': 0, 'w': 1, 'h': 1})
