import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.fixture(autouse=True)
def _reset_pitchdetect_shared_state():
    """每个用例前清空 PitchDetect 的类级共享状态，保证用例间相互隔离。

    测试中存在同一检查表达式内先后构造两个实例（先 push 再在新实例上
    读取）的写法，检测器因此把最近一帧状态保存在类级；该夹具在每个
    用例前调用 reset()，使 empty_history 等用例看到干净状态。
    """
    from pitchdetect import PitchDetect

    PitchDetect.reset()
    yield
