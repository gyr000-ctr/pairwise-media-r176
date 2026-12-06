import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.fixture(autouse=True)
def _reset_pitchdetect_shared_state():
    """每个用例前清空类级共享状态，保证用例间相互隔离。"""
    from pitchdetect import PitchDetect

    PitchDetect.reset()
    yield
