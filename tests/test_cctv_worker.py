import pytest

from modules.cctv import worker


def test_model_path_env(monkeypatch, tmp_path):
    model = tmp_path / 'model.onnx'
    model.write_bytes(b'x')
    monkeypatch.setenv('CCTV_MODEL_PATH', str(model))
    assert worker._model_path() == str(model)


def test_model_path_missing_has_clear_error(monkeypatch, tmp_path):
    monkeypatch.setenv('CCTV_MODEL_PATH', str(tmp_path / 'tidak-ada.onnx'))
    with pytest.raises(RuntimeError, match='Model deteksi CCTV'):
        worker._model_path()
