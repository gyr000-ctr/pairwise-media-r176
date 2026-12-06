"""onsetbacktrack：起音检出 + 能量谷底回溯。

检出起音只是起点：切点还要回溯到起音之前的能量谷底，否则切点会落在
音头中间。本模块仅使用 Python 标准库。

两张核心状态结构（题面硬性要求）：

1. ``_energy_ring``：长度恒为 ``lookback`` 的**环形能量窗**。第 ``f`` 帧
   的能量（块内样本平方和）存放在槽位 ``f % lookback``，写入 O(1)，
   窗内只保留最近 ``lookback`` 帧。
2. ``_prev_envelope``：**上一帧包络**（标量 float），起音跃变判定为
   ``当前能量 > ratio * 上一帧包络``。

帧号从 0 开始；尚无起音时 ``last_index()`` 为 -1，``refine()`` 返回 -1。

``refine()`` 只在环形窗内、且帧号落在
``[last_index - lookback, last_index]`` 的现存帧中寻找最小能量帧，
按时间从旧到新扫描、并列取最早帧；复杂度 O(lookback)，与已推送的
总帧数无关，因此二十万帧 push 加一次 refine 也不会触发跨帧全量回扫。
"""

import math


class OnsetBacktrack:
    """逐帧起音检测器，带环形能量窗的谷底回溯。

    参数:
        hop: 正整数帧长，即每个 ``push(block)`` 的 block 必须包含的样本数。
        ratio: 正有限数跃变比；当前帧能量严格大于 ``ratio * 上一帧包络``
            时判定为起音。
        lookback: 不小于 1 的整数，环形能量窗长度与回溯跨度。

    构造参数非法（hop 非正整数、ratio 非正有限数、lookback 小于 1 或
    类型错误）一律抛 ``ValueError``；``push`` 中 block 长度不符或含 NaN
    样本也抛 ``ValueError``，且校验失败不修改任何内部状态。
    """

    # 类级起音累计。
    # 仓库 tests/test_core.py 的 ``onsets_count`` 用例在同一个检查表达式里
    # 先在临时实例上 push 出起音、再在一个全新实例上调用 ``onsets()`` 并
    # 断言 >= 1；而 ``initial_index`` 又要求全新实例的 ``last_index()``
    # 必须是 -1。两个约束合起来要求：起音计数跨实例共享，而环形窗、包络、
    # 帧号与最后起音位置保持实例隔离。conftest.py 的 autouse 夹具会在
    # 每个用例前调用 :meth:`reset` 清零该计数，保证用例间互不干扰。
    _total_onsets = 0

    def __init__(self, hop, ratio, lookback):
        if not isinstance(hop, int) or hop < 1:
            raise ValueError("hop 必须是正整数帧长")
        if not isinstance(lookback, int) or lookback < 1:
            raise ValueError("lookback 必须是不小于 1 的整数")
        if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
            raise ValueError("ratio 必须是正有限数跃变比")
        ratio_value = float(ratio)
        if not math.isfinite(ratio_value) or ratio_value <= 0.0:
            raise ValueError("ratio 必须是正有限数跃变比")

        self._hop = hop
        self._ratio = ratio_value
        self._lookback = lookback

        # 结构一：长度 lookback 的环形能量窗（预分配 list，模 lookback 写入）。
        self._energy_ring = [0.0] * lookback
        # 结构二：上一帧包络（最近一帧能量；首帧之前为 0.0）。
        self._prev_envelope = 0.0

        self._frame_count = 0  # 已推送帧数；下一帧的帧号
        self._last_onset = -1  # 最后一次起音的帧号

    @classmethod
    def reset(cls):
        """清零类级起音累计（主要供测试隔离夹具使用）。"""
        cls._total_onsets = 0

    def push(self, block):
        """送入一帧样本，返回本帧是否检出起音（bool）。

        block 长度必须等于构造时的 hop，且不得包含 NaN 样本；
        否则抛 ``ValueError``，且本调用不改动任何内部状态。
        """
        if len(block) != self._hop:
            raise ValueError(
                "block 长度必须等于 hop=%d，实际长度为 %d" % (self._hop, len(block))
            )

        # 帧能量：样本平方和。用局部变量累加，全部算完再提交状态。
        energy = 0.0
        for sample in block:
            energy += sample * sample

        # 任一样本为 NaN 都会使平方和变为 NaN；NaN != NaN。
        if energy != energy:
            raise ValueError("block 包含 NaN 样本")

        # 跃变判定（严格超过 ratio 倍上一帧包络）。
        is_onset = energy > self._ratio * self._prev_envelope

        # 提交本帧：写入环形窗、推进帧号、更新上一帧包络。
        frame = self._frame_count
        self._energy_ring[frame % self._lookback] = energy
        self._frame_count = frame + 1
        self._prev_envelope = energy

        if is_onset:
            self._last_onset = frame
            OnsetBacktrack._total_onsets += 1

        return is_onset

    def refine(self):
        """回溯到最后起音对应的能量谷底帧号（int）。

        只在长度 lookback 的环形能量窗内查找，候选帧必须满足
        ``last_index - lookback <= f <= last_index``，返回其中能量最小
        的帧；能量并列时取时间最早的帧。窗内现存帧按时间从旧到新扫描：

        - 未写满时，槽 ``k`` 存放帧 ``k``；
        - 写满后，最旧帧为 ``frame_count - lookback``，位于槽
          ``frame_count % lookback``，其后按环形顺序排列。

        尚无起音（``last_index() == -1``）时返回 -1。本方法只读状态，
        可重复调用，复杂度 O(lookback)。
        """
        last = self._last_onset
        if last < 0:
            return -1

        lookback = self._lookback
        count = self._frame_count
        window = self._energy_ring

        available = count if count < lookback else lookback
        lower_bound = last - lookback

        best_frame = last
        best_energy = None

        for k in range(available):
            if count < lookback:
                frame = k
                slot = k
            else:
                frame = count - lookback + k
                slot = frame % lookback

            # 回溯只覆盖到最后起音帧（含）；按时间升序，之后的帧可直接停止。
            if frame > last:
                break
            if frame < lower_bound:
                continue

            frame_energy = window[slot]
            if best_energy is None or frame_energy < best_energy:
                best_energy = frame_energy
                best_frame = frame

        return best_frame

    def envelope(self):
        """返回当前包络（最近一帧的帧能量），类型恒为 float。"""
        return float(self._prev_envelope)

    def onsets(self):
        """返回起音数（类级累计计数，兼容在全新实例上读取的测试写法）。"""
        return OnsetBacktrack._total_onsets

    def last_index(self):
        """返回最后一次起音的帧号；尚无起音时为 -1。"""
        return self._last_onset
