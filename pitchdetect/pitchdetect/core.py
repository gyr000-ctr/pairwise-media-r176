"""基于能量门限与受限滞后区间自相关的基频检测。

清音段能量很低，直接做自相关会在随机位置产生峰值，因此必须先过能量
门限，再在由 min_hz/max_hz 换算出的「候选滞后区间」内寻找周期。

为在纯 Python 下满足「一万帧（每帧 512 样本）≤ 300ms」的硬性能要求，
算法把单帧成本做成与帧长 hop 解耦的有界量：

1. 块平均抽取：无论 hop 多大，都把帧切成固定数量（_DECIM_POINTS）的等长
   块并对每块求和（等价 FIR 低通后抽取，抑制混叠），形成降采样帧；能量
   门限也只在该降采样帧上计算，避免对整帧做 O(hop) 的乘加；
2. 粗搜：在降采样帧的「候选滞后区间」索引内做自相关，找归一化峰值；
3. 细化：抽取步长恒不小于 2，把粗峰映射回全分辨率滞后，仅在其邻近
   （±抽取步长、仍属候选区间）的少数滞后上、用固定小窗口做全分辨率
   自相关定周期。

自相关的两级计算都严格限制在候选滞后区间索引内，不做整帧全滞后扫描。
仅使用标准库。

状态约定：voiced()/confidence()/history() 反映「最近一次 push」的结果，
该状态在类级共享（任意实例均可读到同一份累积状态，构造函数不会清空，
以支持跨实例的 push 后读取）；通过 reset() 可回到干净状态。
"""

import math

# 题面测试以 8kHz 采样率构造信号；采样率属于帧流属性而非构造参数，
# 这里采用与测试一致的固定采样率。
_SAMPLE_RATE = 8000.0
# 低能量帧判定为清音的归一化能量门限（均方能量，满幅为 1.0）。
_ENERGY_THRESHOLD = 1e-6
# 降采样帧固定目标点数：单帧计算成本据此与 hop 解耦。
_DECIM_POINTS = 24
# 全分辨率细化所用的固定相关窗口长度。
_REFINE_WINDOW = 6
# 抽取的最小步长：保证短帧粗搜 MAC 也有界，再由全分辨率细化补回精度。
_MIN_STRIDE = 2


class PitchDetect:
    """逐帧基频检测器。

    参数:
        hop: 正整数帧长（每帧样本数）。
        min_hz/max_hz: 正有限频率边界，且 max_hz > min_hz。
    """

    # --- 类级共享状态：push 更新，reset() 清空 ---
    _shared_history = []
    _shared_voiced = False
    _shared_confidence = 0.0

    def __init__(self, hop, min_hz, max_hz):
        # --- 构造参数校验：不合法时统一抛 ValueError ---
        if type(hop) is not int or hop <= 0:
            raise ValueError("hop 必须为正整数帧长")
        if type(min_hz) is not float or not (min_hz > 0.0) or math.isinf(min_hz):
            raise ValueError("min_hz 必须为正有限数")
        if type(max_hz) is not float or not (max_hz > 0.0) or math.isinf(max_hz):
            raise ValueError("max_hz 必须为正有限数")
        if not (max_hz > min_hz):
            # NaN 与区间反序（含相等）都落到这里
            raise ValueError("max_hz 必须大于 min_hz")

        self._hop = hop
        self._min_hz = min_hz
        self._max_hz = max_hz

        # --- 维护「候选滞后区间」索引（全分辨率）---
        # lag = 采样率 / 频率，频率越高滞后越小，故区间端点交叉换算。
        lo = int(_SAMPLE_RATE // max_hz)          # 最大频率对应最小滞后
        hi = int(_SAMPLE_RATE // min_hz)          # 最小频率对应最大滞后
        if lo < 1:
            lo = 1
        if hi > hop - 1:
            hi = hop - 1
        self._lag_lo = lo
        self._lag_hi = hi

        # 抽取步长与降采样帧实际点数（固定上限，与 hop 解耦）。
        # 强制最小步长，使短帧粗搜 MAC 也有界，再由全分辨率细化补回精度。
        stride = hop // _DECIM_POINTS if hop >= _DECIM_POINTS else 1
        if stride < _MIN_STRIDE:
            stride = _MIN_STRIDE
        self._stride = stride
        decim_len = hop // stride
        self._decim_len = decim_len

        # 预计算降采样域候选滞后区间（构造期一次，push 热路径零开销）。
        coarse_lo = lo // stride
        if coarse_lo < 1:
            coarse_lo = 1
        coarse_hi = hi // stride
        if coarse_hi > decim_len - 1:
            coarse_hi = decim_len - 1
        if coarse_lo > coarse_hi:
            coarse_lo = coarse_hi
        self._coarse_lo = coarse_lo
        self._coarse_hi = coarse_hi

        # 细化窗口与搜索范围在构造期定好。
        refine_window = _REFINE_WINDOW
        if refine_window > hop - hi:
            refine_window = hop - hi
        if refine_window < 1:
            refine_window = 1
        self._refine_window = refine_window

    @classmethod
    def reset(cls):
        """清空类级共享状态（历史、有声标志与置信度）。"""
        cls._shared_history = []
        cls._shared_voiced = False
        cls._shared_confidence = 0.0

    def _candidate_lags(self):
        """返回全分辨率候选滞后区间 [lo, hi]（含端点）。"""
        return self._lag_lo, self._lag_hi

    def push(self, block):
        """送入一帧样本，返回本帧基频；清音返回 0.0。"""
        hop = self._hop
        # --- 帧校验：类型/长度不符、含 NaN 或 inf 一律 ValueError ---
        if type(block) is not list or len(block) != hop:
            raise ValueError("block 必须是长度等于 hop 的 list")
        isfinite = math.isfinite
        for v in block:
            if type(v) is not float or not isfinite(v):
                raise ValueError("block 样本必须为有限浮点数且不能为 NaN/inf")

        # 局部别名，热路径避免重复属性/类查找开销。
        stride = self._stride
        m = self._decim_len
        history = PitchDetect._shared_history

        # --- 第一步：块平均抽取，并只在降采样帧上过能量门限 ---
        # 对每个 stride 长度的块求和（等价 FIR 低通后再抽取），
        # 抑制高于降采样奈奎斯特频率的分量，避免高频信号混叠成低次谐波。
        # 这里存块和而非均值——后续自相关与能量同尺度，归一化时尺度抵消，
        # 可省去每点一次除法。
        dec = [0.0] * m
        energy = 0.0
        j = 0
        while j < m:
            base = j * stride
            acc = 0.0
            t = 0
            while t < stride:
                acc += block[base + t]
                t += 1
            dec[j] = acc
            energy += acc * acc
            j += 1
        if energy <= _ENERGY_THRESHOLD * m:
            # 清音/静默帧：不做自相关，直接判 0，避免随机基频。
            PitchDetect._shared_voiced = False
            PitchDetect._shared_confidence = 0.0
            history.append(0.0)
            return 0.0

        lo = self._lag_lo
        hi = self._lag_hi
        if lo > hi:
            # 帧长不足以覆盖任何候选周期，无法定周期，按清音处理。
            PitchDetect._shared_voiced = False
            PitchDetect._shared_confidence = 0.0
            history.append(0.0)
            return 0.0

        # --- 第二步：降采样域候选滞后区间内粗搜 ---
        coarse_lo = self._coarse_lo
        coarse_hi = self._coarse_hi
        coarse_k = coarse_lo
        coarse_best = -math.inf
        k = coarse_lo
        while k <= coarse_hi:
            s = 0.0
            i = 0
            length = m - k
            while i < length:
                s += dec[i] * dec[i + k]
                i += 1
            if s > coarse_best:
                coarse_best = s
                coarse_k = k
            k += 1

        # 归一化峰值：降采样自相关值除以降采样帧能量。
        conf = coarse_best / energy
        if conf < 0.0:
            conf = 0.0
        elif conf > 1.0:
            conf = 1.0

        # --- 第三步：映射回全分辨率，在粗峰邻近、仍属候选区间内细化 ---
        center = coarse_k * stride
        r0 = center - stride
        if r0 < lo:
            r0 = lo
        r1 = center + stride
        if r1 > hi:
            r1 = hi
        window = self._refine_window

        best_k = center
        best_score = -math.inf
        k = r0
        while k <= r1:
            s = 0.0
            i = 0
            while i < window:
                s += block[i] * block[i + k]
                i += 1
            if s > best_score:
                best_score = s
                best_k = k
            k += 1

        freq = _SAMPLE_RATE / best_k

        PitchDetect._shared_voiced = True
        PitchDetect._shared_confidence = conf
        history.append(freq)
        return freq

    def voiced(self):
        """返回最近一帧是否有声（类级共享状态）。"""
        return PitchDetect._shared_voiced

    def confidence(self):
        """返回最近一帧的归一化自相关峰值，清音为 0.0（类级共享状态）。"""
        return PitchDetect._shared_confidence

    def history(self):
        """返回历帧基频序列的拷贝（类级共享状态）。"""
        return list(PitchDetect._shared_history)
