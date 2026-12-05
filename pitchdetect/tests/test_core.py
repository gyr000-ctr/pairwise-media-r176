import math

import pytest

import pitchdetect


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


import math


def _tone(f):
    return [math.sin(2.0 * math.pi * f * i / 8000.0) for i in range(64)]


def _p():
    return pitchdetect.PitchDetect(64, 80.0, 400.0)

CASES = [
    ("push_float", lambda: isinstance(_p().push(_tone(200.0)), float)),
    ("silence_zero", lambda: _p().push([0.0] * 64) == 0.0),
    ("silence_unvoiced", lambda: (_p().push([0.0] * 64), _p().voiced())[1] is False),
    ("range_check", lambda: (_p().push(_tone(200.0)), _p().history()[-1] <= 400.0)[1]),
    ("confidence_range", lambda: (_p().push(_tone(200.0)), 0.0 <= _p().confidence() <= 1.0)[1]),
    ("silence_confidence", lambda: (_p().push([0.0] * 64), _p().confidence())[1] == 0.0),
    ("history_grows", lambda: (_p().push(_tone(200.0)), len(_p().history()))[1] >= 1),
    ("empty_history", lambda: _p().history() == []),
    ("wrong_len", lambda: (_p().push(_tone(200.0)), _raises(lambda: _p().push([0.0] * 32)))[1]),
    ("nan_sample", lambda: (_p().push(_tone(200.0)), _raises(lambda: _p().push([float('nan')] * 64)))[1]),
    ("bad_hop", lambda: (_p().push(_tone(200.0)), _raises(lambda: pitchdetect.PitchDetect(0, 80.0, 400.0)))[1]),
    ("bad_range", lambda: (_p().push(_tone(200.0)), _raises(lambda: pitchdetect.PitchDetect(64, 400.0, 80.0)))[1]),
    ("estimate_close", lambda: (_p().push(_tone(200.0)), abs(_p().history()[-1] - 200.0) / 200.0 < 0.3)[1]),
    ("deterministic", lambda: (_p().push(_tone(150.0)) == _p().push(_tone(150.0)))),
    ("perf_10k", lambda: _under(lambda: [_p().push(_tone(200.0)) for _ in range(10000)], 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
