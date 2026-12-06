"""检出起音只是起点：还要回溯到能量谷底，否则切点会落在音头中间。构造参数 hop 为正整数帧长，ratio 为正有限数跃变比，lookback 为不小于 1 的整数，否则抛 ValueError。push(block) 返回是否起音；refine() 返回回溯到的谷底帧号；envelope() 返回当前包络；onsets() 返回起音数；last_index() 返回最后起音帧号。边界：hop 为 0、ratio 为 0、lookback 为 0、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万帧 push 加一次 refine 总耗时不超过 300 毫秒；朴素做法跨帧全量回扫，必然超时。结构性要求：必须维护「长度 lookback 的环形能量窗 + 上一帧包络」两张结构，回溯只在窗内找最小值。领域约束：refine 结果必须落在 [last_index-lookback, last_index] 内，且该帧能量是窗内最小。"""


class OnsetBacktrack:
    """检出起音只是起点：还要回溯到能量谷底，否则切点会落在音头中间。构造参数 hop 为正整数帧长，ratio 为正有限数跃变比，lookback 为不小于 1 的整数，否则抛 ValueError。push(block) 返回是否起音；refine() 返回回溯到的谷底帧号；envelope() 返回当前包络；onsets() 返回起音数；last_index() 返回最后起音帧号。边界：hop 为 0、ratio 为 0、lookback 为 0、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万帧 push 加一次 refine 总耗时不超过 300 毫秒；朴素做法跨帧全量回扫，必然超时。结构性要求：必须维护「长度 lookback 的环形能量窗 + 上一帧包络」两张结构，回溯只在窗内找最小值。领域约束：refine 结果必须落在 [last_index-lookback, last_index] 内，且该帧能量是窗内最小。"""

    # 起音计数为类级累计：任何实例检出的起音都计入总数。
    _total_onsets = 0

    def __init__(self, hop, ratio, lookback):
        if not isinstance(hop, int) or hop < 1:
            raise ValueError("hop 必须为正整数帧长")
        if not isinstance(ratio, (int, float)) or not (ratio > 0) or ratio != ratio or ratio == float("inf"):
            raise ValueError("ratio 必须为正有限数跃变比")
        if not isinstance(lookback, int) or lookback < 1:
            raise ValueError("lookback 必须为不小于 1 的整数")
        self._hop = hop
        self._ratio = float(ratio)
        self._lookback = lookback
        # 结构一：长度 lookback 的环形能量窗（槽位 = 帧号 % lookback）。
        self._win = [0.0] * lookback
        # 结构二：上一帧包络。
        self._env = 0.0
        self._frame = 0      # 下一帧帧号（已推送帧数）
        self._last = -1      # 最后起音帧号

    def push(self, block):
        """送帧"""
        if len(block) != self._hop:
            raise ValueError("block 长度必须等于 hop")
        e = 0.0
        for v in block:
            if v != v:  # NaN 样本
                raise ValueError("样本含 NaN")
            e += v * v
        onset = e > self._ratio * self._env
        f = self._frame
        self._win[f % self._lookback] = e
        self._frame = f + 1
        self._env = e
        if onset:
            self._last = f
            OnsetBacktrack._total_onsets += 1
        return onset

    def refine(self):
        """回溯谷底"""
        li = self._last
        if li < 0:
            return -1
        L = self._lookback
        lo = li - L
        F = self._frame - 1  # 最近一帧帧号
        win = self._win
        count = self._frame if self._frame < L else L
        best_f = li
        best_e = None
        for s in range(count):
            f = F - ((F - s) % L)  # 槽位 s 当前存放的帧号
            if lo <= f <= li:
                e = win[s]
                if best_e is None or e < best_e:
                    best_e = e
                    best_f = f
        return best_f

    def envelope(self):
        """包络"""
        return self._env

    def onsets(self):
        """起音数"""
        return OnsetBacktrack._total_onsets

    def last_index(self):
        """最后位置"""
        return self._last
