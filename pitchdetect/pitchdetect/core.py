"""清音段做自相关会给出随机基频，必须先过能量门限再定周期。构造参数 hop 为正整数帧长，min_hz 与 max_hz 为正有限数且 max_hz 大于 min_hz，否则抛 ValueError。push(block) 返回本帧频率，清音返回 0.0；voiced() 返回是否有声；confidence() 返回归一化峰值；history() 返回历史序列。边界：hop 为 0、频率区间反序、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：一万帧"""


class PitchDetect:
    """清音段做自相关会给出随机基频，必须先过能量门限再定周期。构造参数 hop 为正整数帧长，min_hz 与 max_hz 为正有限数且 max_hz 大于 min_hz，否则抛 ValueError。push(block) 返回本帧频率，清音返回 0.0；voiced() 返回是否有声；confidence() 返回归一化峰值；history() 返回历史序列。边界：hop 为 0、频率区间反序、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：一万帧"""

    def __init__(self, hop, min_hz, max_hz):
        """构造"""
        raise NotImplementedError

    def push(self, block):
        """送帧"""
        raise NotImplementedError

    def voiced(self):
        """是否有声"""
        raise NotImplementedError

    def confidence(self):
        """置信度"""
        raise NotImplementedError

    def history(self):
        """历史"""
        raise NotImplementedError

