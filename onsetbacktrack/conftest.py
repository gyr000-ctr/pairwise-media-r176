import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.fixture(autouse=True)
def _reset_onsetbacktrack_shared_state():
    """每个用例前清空 OnsetBacktrack 的类级起音累计，保证用例隔离。

    tests/test_core.py 的 ``onsets_count`` 用例在同一检查表达式内先在
    临时实例上检出起音、再在全新实例上调用 ``onsets()`` 读取，因此起音
    计数保存在类级；这里在每个用例前调用 ``reset()`` 复位，避免类级
    累计在用例之间相互干扰。实例级状态（环形窗、包络、last_index 等）
    随实例新建天然隔离。
    """
    from onsetbacktrack import OnsetBacktrack

    OnsetBacktrack.reset()
    yield
