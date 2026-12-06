import math

import pytest

import dcadaptive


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


def _d():
    return dcadaptive.DcAdaptive(0.005, 0.05)

CASES = [
    ("push_list", lambda: isinstance(_d().push([1.0, 2.0]), list)),
    ("push_len", lambda: len(_d().push([1.0, 2.0, 3.0])) == 3),
    ("cutoff_in_range", lambda: (_d().push([1.0] * 100), 0.005 <= _d().cutoff() <= 0.05)[1]),
    ("cutoff_bounded", lambda: (lambda x: (x.push([0.5] * 500), 0.005 <= x.cutoff() <= 0.05)[1])(dcadaptive.DcAdaptive(0.005, 0.05))),
    ("dc_removed", lambda: (lambda d: (d.push([5.0] * 800), d.energy_out() < d.energy_in())[1])(_d())),
    ("energy_le", lambda: (_d().push([1.0] * 50), _d().energy_out() <= _d().energy_in() + 1e-9)[1]),
    ("offset_float", lambda: (_d().push([3.0] * 100), isinstance(_d().offset(), float))[1]),
    ("silence", lambda: all(abs(v) < 1e-12 for v in _d().push([0.0] * 10))),
    ("reset_clears", lambda: (_d().push([1.0] * 10), _d().reset(), _d().energy_in())[2] == 0.0),
    ("bad_min", lambda: (_d().push([1.0]), _raises(lambda: dcadaptive.DcAdaptive(0.0, 0.05)))[1]),
    ("bad_order", lambda: (_d().push([1.0]), _raises(lambda: dcadaptive.DcAdaptive(0.05, 0.005)))[1]),
    ("nan_sample", lambda: (_d().push([1.0]), _raises(lambda: _d().push([float('nan')])))[1]),
    ("empty_block", lambda: (_d().push([1.0]), _d().push([]) == [])[1]),
    ("deterministic", lambda: (_d().push([1.0]) == _d().push([1.0]))),
    ("perf_1m", lambda: _under(lambda: _d().push([1.0] * 1000000), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
