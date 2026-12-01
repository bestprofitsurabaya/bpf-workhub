import pytest

from modules.cctv import runtime


def test_run_blocking_calls_function_and_returns_value():
    assert runtime.run_blocking(lambda a, b=0: a + b, 2, b=3) == 5


def test_run_blocking_propagates_errors():
    def boom():
        raise ValueError('gagal')

    with pytest.raises(ValueError):
        runtime.run_blocking(boom)
