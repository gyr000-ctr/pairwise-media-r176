"""固定截止压不干净慢漂移：截止要随低频能量自适应，还必须有上下界。构造参数 cutoff_min 与 cutoff_max 为 (0,0.5] 内有限数且 min 小于 max，否则抛 ValueError。push(block) 返回处理结果；offset() 返回直流估计；cutoff() 返回当前自适应截止；energy_in() 与 energy_out() 返回平方和。边界：cutoff 越界或反序、样本 NaN、空 block、重复 reset，都要给出确定行为；其中前两类抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法先整块求均值再减，必然超时。结构性要求：必须维护「上一输入/上一输出 + 当前截止」三个状态，每样本常数次乘加。领域约束：cutoff() 必须始终落在 [cutoff_min, cutoff_max]，且低频能量越大时取值越大（单调不降）。"""

import math


class DcAdaptive:
    """一阶直流阻断器（DC blocker），截止频率随低频能量自适应。

    核心递归（标准一阶 DC blocker，三个状态：上一输入 _xp、上一输出 _yp、
    当前截止 _c，每样本常数次乘加）::

        y[n] = (x[n] - x[n-1]) + (1 - c) * y[n-1]
        w[n] = x[n] - y[n]            # 直流（低频）估计，offset() 即 w

    自适应：低频能量用直流估计的平方和累计，与输入总能量之比 r=E_lf/E_in
    恒在 [0, 1] 内（可由递归恒等式逐样本证明，再做一次钳制兜底）。目标截止
    c_t = cutoff_min + (cutoff_max - cutoff_min) * r，低频能量占比越大 c 越大；
    采用只升不降的棘轮更新并钳制到 [cutoff_min, cutoff_max]，因此 cutoff()
    单调不降且始终在界内。能量 E_in/E_out 只是按查询需要累计的平方和标量，
    不属于滤波器递归状态。
    """

    def __init__(self, cutoff_min, cutoff_max):
        """校验截止上下界并初始化状态。

        cutoff_min、cutoff_max 必须均为 (0, 0.5] 内有限数，且严格
        cutoff_min < cutoff_max，否则抛 ValueError。
        """
        if isinstance(cutoff_min, bool) or not isinstance(cutoff_min, (int, float)):
            raise ValueError("cutoff_min 必须是有限数值")
        if isinstance(cutoff_max, bool) or not isinstance(cutoff_max, (int, float)):
            raise ValueError("cutoff_max 必须是有限数值")
        cmin = float(cutoff_min)
        cmax = float(cutoff_max)
        if not (math.isfinite(cmin) and math.isfinite(cmax)):
            raise ValueError("cutoff 必须为有限数")
        if not (0.0 < cmin <= 0.5) or not (0.0 < cmax <= 0.5):
            raise ValueError("cutoff 必须落在 (0, 0.5] 内")
        if not (cmin < cmax):
            raise ValueError("必须 cutoff_min < cutoff_max")
        self._cmin = cmin
        self._cmax = cmax
        self.reset()

    def reset(self):
        """清空全部状态与能量累计。重复调用行为确定、幂等。"""
        self._xp = 0.0          # 上一输入 x[n-1]
        self._yp = 0.0          # 上一输出 y[n-1]
        self._c = self._cmin    # 当前自适应截止
        self._ein = 0.0         # 输入平方和
        self._eout = 0.0        # 输出平方和
        self._elf = 0.0         # 低频（直流估计）平方和

    def push(self, block):
        """逐样本处理 block，返回与输入等长的输出列表。

        样本含 NaN 时抛 ValueError，且在任何状态更新之前拒绝（状态保持
        不变）；空 block 直接返回空列表，状态不变。
        """
        # 先做 NaN 预检：保证非法 block 不会造成半更新的状态。
        for x in block:
            if x != x:
                raise ValueError("样本不能为 NaN")

        cmin = self._cmin
        cmax = self._cmax
        span = cmax - cmin
        xp = self._xp
        yp = self._yp
        c = self._c
        rcoef = 1.0 - c
        ein = self._ein
        eout = self._eout
        elf = self._elf

        out = []
        append = out.append
        for x in block:
            # 一阶 DC blocker：常数次乘加，无块级预处理。
            y = x - xp + rcoef * yp
            w = x - y                 # 直流/低频估计
            xp = x
            yp = y

            xx = x * x
            ein += xx
            elf += w * w
            eout += y * y

            # 截止随低频能量占比自适应：r 越大 c 越大；棘轮只升不降，
            # 钳制保证始终落在 [cutoff_min, cutoff_max]。
            if ein != 0.0:
                r = elf / ein
                if r > 1.0:
                    r = 1.0
                target = cmin + span * r
                if target > c:
                    c = target if target < cmax else cmax
                    rcoef = 1.0 - c

            append(y)

        self._xp = xp
        self._yp = yp
        self._c = c
        self._ein = ein
        self._eout = eout
        self._elf = elf
        return out

    def offset(self):
        """返回当前直流（低频）估计 w = x[n-1] - y[n-1]。"""
        return float(self._xp - self._yp)

    def cutoff(self):
        """返回当前自适应截止，恒在 [cutoff_min, cutoff_max] 内且单调不降。"""
        return float(self._c)

    def energy_in(self):
        """返回累计输入平方和。"""
        return float(self._ein)

    def energy_out(self):
        """返回累计输出平方和。"""
        return float(self._eout)
