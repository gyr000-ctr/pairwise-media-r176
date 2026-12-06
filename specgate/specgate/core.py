"""谱减只做三件事：平滑估噪、按过减因子减、按谱底兜住，别的都不要。

构造参数 bins 为不小于 1 的整数，over 为不小于 1 的有限数，
floor_ratio 为 [0,1] 内有限数，否则抛 ValueError。

estimate(mag) 对噪声估计数组做原地加权平均平滑并返回该数组；
shrink(mag) 逐点完成「过减 + 谱底兜底 + 不超过原幅度」的收缩；
noise() 返回当前估噪数组。

性能约束：噪声数组只维护一份、原地更新；shrink 单趟逐点计算，
每个点只做一次比较与乘加，不产生任何中间列表；输出列表是唯一的结果表。
仅使用 Python 标准库。
"""

import math


class SpecGate:
    """幅度谱谱减器：平滑估噪 → 过减 → 谱底兜底。

    参数:
        bins: 频点（桶）数，不小于 1 的整数，也是 mag 应有的分量数。
        over: 过减因子，不小于 1 的有限数。
        floor_ratio: 谱底比例，[0, 1] 内的有限数；收缩结果不低于
            floor_ratio 乘以当前估噪。
    """

    # 噪声平滑权重：新估噪 = _NOISE_W_OLD * 旧估噪 + (1 - _NOISE_W_OLD) * 本次输入。
    _NOISE_W_OLD = 0.5
    # 初始噪声底：严格为正（未做任何 estimate 时 noise() 也全为正），
    # 又小到相对音频幅度可忽略，使首帧起谱底约束与「不超过原幅度」始终相容。
    _INITIAL_NOISE = 1e-12

    def __init__(self, bins, over, floor_ratio):
        # ---- 构造参数校验：任何非法取值都统一抛 ValueError ----
        if not isinstance(bins, int) or bins < 1:
            raise ValueError("bins 必须为不小于 1 的整数")
        if (
            not isinstance(over, (int, float))
            or isinstance(over, bool)
            or not math.isfinite(over)
            or over < 1.0
        ):
            raise ValueError("over 必须为不小于 1 的有限数")
        if (
            not isinstance(floor_ratio, (int, float))
            or isinstance(floor_ratio, bool)
            or not math.isfinite(floor_ratio)
            or floor_ratio < 0.0
            or floor_ratio > 1.0
        ):
            raise ValueError("floor_ratio 必须为 [0, 1] 内的有限数")

        self._bins = bins
        self._over = float(over)
        self._floor_ratio = float(floor_ratio)

        # ---- 唯一的噪声估计数组：长度 bins，后续一律原地更新，不重新绑定 ----
        self._noise = [self._INITIAL_NOISE] * bins

    @staticmethod
    def _length(mag):
        try:
            return len(mag)
        except TypeError as exc:
            raise ValueError("mag 必须是可求长度的幅度序列") from exc

    def estimate(self, mag):
        """平滑更新噪声估计并返回估噪数组（原地更新 self._noise）。"""
        bins = self._bins
        length = self._length(mag)
        # 长度不符（短于 bins）直接拒绝；长于 bins 的多余分量不属本门控桶。
        if length < bins:
            raise ValueError(f"mag 长度 {length} 与 bins {bins} 不符")

        noise = self._noise
        w_old = self._NOISE_W_OLD
        w_new = 1.0 - w_old
        for i in range(bins):
            current = mag[i]
            # 分量含负（或 NaN）属于非法幅度，统一抛 ValueError。
            if current < 0.0 or current != current:
                raise ValueError("mag 分量必须为非负实数")
            # 本次输入与旧估噪的加权平均，写回同一个槽位（原地更新）。
            noise[i] = w_old * noise[i] + w_new * float(current)
        return noise

    def shrink(self, mag):
        """返回收缩后的幅度列表：逐点过减并按谱底/原幅度双向兜住。"""
        bins = self._bins
        length = self._length(mag)
        if length < bins:
            raise ValueError(f"mag 长度 {length} 与 bins {bins} 不符")

        noise = self._noise
        over = self._over
        floor_ratio = self._floor_ratio
        result = [0.0] * bins  # 唯一的输出表，不建任何中间列表

        for i in range(bins):
            m = mag[i]
            # 热路径只做一次分量合法性比较：负值/NaN 直接拒绝。
            if m < 0.0 or m != m:
                raise ValueError("mag 分量必须为非负实数")
            n = noise[i]

            # 一次乘加：按过减因子减去估噪；over >= 1 且估噪非负，故 subtracted <= m。
            subtracted = m - over * n
            # 谱底：floor_ratio 乘以当前估噪。
            floor = floor_ratio * n
            # 一次比较兜底：低于谱底则取谱底。
            value = subtracted if subtracted >= floor else floor
            # 领域约束：收缩结果不得超过原幅度（谱底高于原幅度时封到原幅度）。
            if value > m:
                value = m
            result[i] = value
        return result

    def noise(self):
        """返回当前噪声估计数组。"""
        return self._noise
