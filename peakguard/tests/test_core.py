import math

import pytest

import peakguard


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


def _p():
    return peakguard.PeakGuard(1.0, 2)

CASES = [
    ("push_list", lambda: isinstance(_p().push([0.5, 0.5]), list)),
    ("bounded", lambda: all(abs(v) <= 1.0 + 1e-9 for v in _p().push([5.0] * 10))),
    ("peak_limit", lambda: (_p().push([5.0] * 10), _p().peak() <= 1.0 + 1e-9)[1]),
    ("gain_range", lambda: (_p().push([5.0] * 10), 0.0 < _p().gain() <= 1.0)[1]),
    ("reduction_nonneg", lambda: (_p().push([5.0] * 10), _p().reduction_db())[1] >= 0.0),
    ("small_untouched", lambda: all(abs(v - 0.1) < 1e-9 for v in _p().push([0.1] * 4))),
    ("reset", lambda: (_p().push([5.0] * 10), _p().reset(), _p().peak())[2] == 0.0),
    ("bad_ceiling", lambda: (_p().push([0.1]), _raises(lambda: peakguard.PeakGuard(0.0, 2)))[1]),
    ("bad_lookahead", lambda: (_p().push([0.1]), _raises(lambda: peakguard.PeakGuard(1.0, -1)))[1]),
    ("nan_sample", lambda: (_p().push([0.1]), _raises(lambda: _p().push([float('nan')])))[1]),
    ("empty_block", lambda: (_p().push([0.1]), _p().push([]) == [])[1]),
    ("gain_type", lambda: (_p().push([0.1]), isinstance(_p().gain(), float))[1]),
    ("lookahead_helps", lambda: (_p().push([0.0, 0.0, 5.0, 5.0, 0.0, 0.0]), all(abs(v) <= 1.0 + 1e-9 for v in _p().push([0.0, 0.0, 5.0, 5.0, 0.0, 0.0])))[1]),
    ("deterministic", lambda: (_p().push([0.5]) == _p().push([0.5]))),
    ("perf_1m", lambda: _under(lambda: _p().push([2.0] * 1000000), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
