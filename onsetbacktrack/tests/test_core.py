import math

import pytest

import onsetbacktrack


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



def _o():
    return onsetbacktrack.OnsetBacktrack(4, 2.0, 4)

CASES = [
    ("push_bool", lambda: isinstance(_o().push([1.0] * 4), bool)),
    ("silence_false", lambda: _o().push([0.0] * 4) is False),
    ("refine_int", lambda: ([_o().push([0.0] * 4)] and _o().push([9.0] * 4), isinstance(_o().refine(), int))[1]),
    ("refine_window", lambda: (lambda x: (x.push([0.0] * 4), x.push([9.0] * 4), x.refine() <= x.last_index())[2])(onsetbacktrack.OnsetBacktrack(4, 2.0, 4))),
    ("refine_not_before", lambda: (lambda x: (x.push([0.0] * 4), x.push([9.0] * 4), x.refine() >= x.last_index() - 4)[2])(onsetbacktrack.OnsetBacktrack(4, 2.0, 4))),
    ("envelope_float", lambda: (_o().push([1.0] * 4), isinstance(_o().envelope(), float))[1]),
    ("onsets_count", lambda: ([_o().push([0.0] * 4)] and _o().push([9.0] * 4), _o().onsets())[1] >= 1),
    ("initial_index", lambda: _o().last_index() == -1),
    ("bad_hop", lambda: (_o().push([0.0] * 4), _raises(lambda: onsetbacktrack.OnsetBacktrack(0, 2.0, 4)))[1]),
    ("bad_ratio", lambda: (_o().push([0.0] * 4), _raises(lambda: onsetbacktrack.OnsetBacktrack(4, 0.0, 4)))[1]),
    ("bad_lookback", lambda: (_o().push([0.0] * 4), _raises(lambda: onsetbacktrack.OnsetBacktrack(4, 2.0, 0)))[1]),
    ("wrong_len", lambda: (_o().push([0.0] * 4), _raises(lambda: _o().push([0.0] * 3)))[1]),
    ("nan_sample", lambda: (_o().push([0.0] * 4), _raises(lambda: _o().push([float('nan')] * 4)))[1]),
    ("deterministic", lambda: (_o().push([1.0] * 4) == _o().push([1.0] * 4))),
    ("perf_200k", lambda: _under(lambda: ([_o().push([1.0, 0.0, 1.0, 0.0]) for _ in range(200000)] and [_o().refine()] and 1), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
