import math

import pytest

import specgate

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


MAG = [1.0, 2.0, 3.0, 4.0]


def _s():
    return specgate.SpecGate(4, 2.0, 0.1)

CASES = [
    ('estimate_list', lambda: isinstance(_s().estimate(MAG), list)),
    ('estimate_len', lambda: (_s().estimate(MAG), len(_s().estimate(MAG)))[1] == 4),
    ('shrink_len', lambda: (_s().estimate(MAG), len(_s().shrink(MAG)))[1] == 4),
    ('non_negative', lambda: (_s().estimate(MAG), all(v >= 0.0 for v in _s().shrink(MAG)))[1]),
    ('not_above_input', lambda: (_s().estimate(MAG), all(s <= m for s, m in zip(_s().shrink(MAG), MAG)))[1]),
    ('floor_holds', lambda: (_s().estimate(MAG), all(v >= 0.1 * n - 1e-9 for v, n in zip(_s().shrink(MAG), _s().noise())))[1]),
    ('noise_smoothed', lambda: (_s().estimate([10.0, 10.0, 10.0, 10.0]), all(v > 0.0 for v in _s().noise()))[1]),
    ('noise_len', lambda: (_s().estimate(MAG), len(_s().noise()))[1] == 4),
    ('bad_bins', lambda: (_s().estimate(MAG), _raises(lambda: specgate.SpecGate(0, 2.0, 0.1)))[1]),
    ('bad_over', lambda: (_s().estimate(MAG), _raises(lambda: specgate.SpecGate(4, 0.5, 0.1)))[1]),
    ('bad_floor', lambda: (_s().estimate(MAG), _raises(lambda: specgate.SpecGate(4, 2.0, 1.5)))[1]),
    ('wrong_len', lambda: (_s().estimate(MAG), _raises(lambda: _s().shrink([1.0])))[1]),
    ('negative_mag', lambda: (_s().estimate(MAG), _raises(lambda: _s().estimate([-1.0, 1.0, 1.0, 1.0])))[1]),
    ('deterministic', lambda: (_s().estimate(MAG) == _s().estimate(MAG))),
    ('perf_200k', lambda: _under(lambda: ([_s().estimate(MAG * 16)] and [_s().shrink(MAG * 16) for _ in range(200000)] and 1), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
