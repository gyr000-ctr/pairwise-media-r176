"""自适应直流分量去除（随低频能量调整截止的一阶高通）。

结构：逐样本递推

    y[n] = x[n] - x[n-1] + a * y[n-1]        （a = exp(-2*pi*fc)）

它同时维护三个状态：上一输入、上一输出、当前截止。直流（z=1）处传函
分子为 0，因此稳态直流被完全挖掉；漂移的低频分量越强，块内被挖掉的
能量（自适应截止 L 的输入）越大，截止随之抬高，上限与下限都被夹紧在
[cutoff_min, cutoff_max] 内。

每样本只做常数次乘加，能量用 C 实现的 math.sumprod 汇总，一百万个样本
一次 push 的工作量仍在几十毫秒量级。
"""

import math

_E_STEP = 1.0  # 低频功率 -> 截止占比 e/(e+1) 的半饱和点，1.0 为满幅正弦量级


class DcAdaptive:
    """一阶自适应高通去直流。

    参数
    ----
    cutoff_min, cutoff_max : float
        归一化截止频率，均需为 (0, 0.5] 内的有限数，且 cutoff_min < cutoff_max。

    边界行为
    --------
    * 参数越界 / 反序 / 非有限：构造时抛 ValueError。
    * 样本含 NaN：push 抛 ValueError，且不改变任何状态。
    * 空 block：push 返回空列表，状态不变。
    * reset() 可重复调用，每次把所有状态（含能量计数）归零。
    """

    def __init__(self, cutoff_min, cutoff_max):
        """构造并校验截止上下界。"""
        try:
            lo = float(cutoff_min)
            hi = float(cutoff_max)
        except (TypeError, ValueError):
            raise ValueError("cutoff bounds must be finite numbers") from None
        if not (math.isfinite(lo) and math.isfinite(hi)):
            raise ValueError("cutoff bounds must be finite numbers")
        if not (0.0 < lo <= 0.5 and 0.0 < hi <= 0.5):
            raise ValueError("cutoff bounds must lie in (0, 0.5]")
        if not lo < hi:
            raise ValueError("cutoff_min must be smaller than cutoff_max")

        self._cutoff_min = lo
        self._cutoff_max = hi

        self._reset_state()

    def _reset_state(self):
        # 结构性要求的三个状态
        self._prev_in = 0.0
        self._prev_out = 0.0
        self._cutoff = self._cutoff_min  # 无低频能量时取下界，始终在界内

        # 统计量
        self._offset = 0.0
        self._energy_in = 0.0
        self._energy_out = 0.0

    # ------------------------------------------------------------------ API
    def push(self, block):
        """处理一块样本，返回逐样本输出列表。

        状态递推只依赖上一输入 / 上一输出与当前截止，每样本常数次乘加。
        """
        if block is None:
            block = ()
        elif not isinstance(block, (list, tuple)):
            block = list(block)
        n = len(block)
        if n == 0:
            return []

        # 先用 C 实现的 sumprod 求平方和：既统计输入能量，也作为 NaN 检测。
        # 必须放在改写状态之前，保证含 NaN 时不留下半更新状态。
        block_energy = math.sumprod(block, block)
        if math.isnan(block_energy):
            raise ValueError("block contains NaN samples")

        cutoff = self._cutoff
        a = math.exp(-2.0 * math.pi * cutoff)
        alpha = 1.0 - a

        prev_in = self._prev_in
        prev_out = self._prev_out
        offset = self._offset
        lf_energy = 0.0

        out = []
        append = out.append
        for x in block:
            y = x - prev_in + a * prev_out
            prev_in = x
            prev_out = y
            diff = x - y
            lf_energy += diff * diff
            offset += alpha * (x - offset)
            append(y)

        out_energy = math.sumprod(out, out)

        # 提交状态
        self._prev_in = prev_in
        self._prev_out = prev_out
        self._offset = offset
        self._energy_in += block_energy
        self._energy_out += out_energy

        # 截止随块内低频能量的平均值单调自适应：e/(e+1) 严格单调且有界。
        # 低频能量取「高通挖掉的分量」x - y 的平方和：慢漂移越强，被挖掉的
        # 能量越大，截止越高；稳态直流 x - y 为 0，截止回到下界，不会抬升。
        e = lf_energy / n
        if e <= 0.0:
            frac = 0.0
        elif e >= 1e300:
            frac = 1.0
        else:
            frac = e / (e + _E_STEP)
        cutoff_new = self._cutoff_min + (self._cutoff_max - self._cutoff_min) * frac
        # 双保险，浮点误差下也不越界
        if cutoff_new < self._cutoff_min:
            cutoff_new = self._cutoff_min
        elif cutoff_new > self._cutoff_max:
            cutoff_new = self._cutoff_max
        self._cutoff = cutoff_new

        return out

    def reset(self):
        """把所有状态与统计量归零；重复调用结果一致。"""
        self._reset_state()

    def offset(self):
        """返回当前直流估计（截止对应的低通 EMA）。"""
        return float(self._offset)

    def cutoff(self):
        """返回当前自适应截止，恒在 [cutoff_min, cutoff_max] 内。"""
        return float(self._cutoff)

    def energy_in(self):
        """返回已处理输入的平方和。"""
        return float(self._energy_in)

    def energy_out(self):
        """返回已处理输出的平方和。"""
        return float(self._energy_out)
