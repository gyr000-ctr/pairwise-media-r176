"""谱减三件事：平滑估噪、按过减因子减、按谱底兜住。"""

import math

_EPS = 1e-12


class SpecGate:
    """谱减门：维护一个原地更新的噪声估计数组，逐点收缩幅度谱。"""

    def __init__(self, bins, over, floor_ratio):
        if isinstance(bins, bool) or not isinstance(bins, int) or bins < 1:
            raise ValueError("bins 必须为不小于 1 的整数")
        if (
            isinstance(over, bool)
            or not isinstance(over, (int, float))
            or not math.isfinite(over)
            or over < 1
        ):
            raise ValueError("over 必须为不小于 1 的有限数")
        if (
            isinstance(floor_ratio, bool)
            or not isinstance(floor_ratio, (int, float))
            or not math.isfinite(floor_ratio)
            or not (0.0 <= floor_ratio <= 1.0)
        ):
            raise ValueError("floor_ratio 必须为 [0, 1] 内的有限数")
        self._bins = bins
        self._over = float(over)
        self._floor_ratio = float(floor_ratio)
        # 严格正的初值，保证静音频点上谱底与输入约束同时可行
        self._noise = [_EPS] * bins

    def _check(self, mag):
        bins = self._bins
        if len(mag) < bins:
            raise ValueError("mag 长度与 bins 不符")
        for i in range(bins):
            if mag[i] < 0.0:
                raise ValueError("mag 分量不得为负")

    def estimate(self, mag):
        """平滑更新噪声估计（本次输入与旧估计的 0.5/0.5 加权平均，原地）。"""
        self._check(mag)
        noise = self._noise
        for i in range(self._bins):
            noise[i] = (noise[i] + mag[i]) * 0.5
        return noise

    def shrink(self, mag):
        """逐点过减并以谱底兜底，只分配输出列表，不建中间表。"""
        self._check(mag)
        bins = self._bins
        over = self._over
        floor_ratio = self._floor_ratio
        noise = self._noise
        out = [0.0] * bins
        for i in range(bins):
            m = mag[i]
            n = noise[i]
            v = m - over * n
            floor = floor_ratio * n
            if v < floor:
                v = floor
            if v > m:
                v = m
            out[i] = v
        return out

    def noise(self):
        """返回当前噪声估计数组。"""
        return self._noise
