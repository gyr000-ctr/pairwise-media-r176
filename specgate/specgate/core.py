"""谱减只做三件事：平滑估噪、按过减因子减、按谱底兜住，别的都不要。构造参数 bins 为不小于 1 的整数，over 为不小于 1 的有限数，floor_ratio 为 [0,1] 内有限数，否则抛 ValueError。estimate(mag) 平滑更新噪声估计并返回估噪数组；shrink(mag) 返回收缩后幅度；noise() 返回当前估噪。边界：bins 为 0、over 小于 1、floor_ratio 越界、长度不符、分量含负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 shrink（bins=64）总耗时不超过 300 毫秒；朴素做法每次新建中间列表，必然超时。结构性要求：必须维护「噪声估计数组」原地更新，收缩逐点一次比较一次乘加，不得建中间表。领域约束：收缩结果既不得超过原幅度，也不得低于 floor_ratio 乘以估噪；估噪必须是本次输入与旧估噪的加权平均。"""


class SpecGate:
    """谱减只做三件事：平滑估噪、按过减因子减、按谱底兜住，别的都不要。构造参数 bins 为不小于 1 的整数，over 为不小于 1 的有限数，floor_ratio 为 [0,1] 内有限数，否则抛 ValueError。estimate(mag) 平滑更新噪声估计并返回估噪数组；shrink(mag) 返回收缩后幅度；noise() 返回当前估噪。边界：bins 为 0、over 小于 1、floor_ratio 越界、长度不符、分量含负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 shrink（bins=64）总耗时不超过 300 毫秒；朴素做法每次新建中间列表，必然超时。结构性要求：必须维护「噪声估计数组」原地更新，收缩逐点一次比较一次乘加，不得建中间表。领域约束：收缩结果既不得超过原幅度，也不得低于 floor_ratio 乘以估噪；估噪必须是本次输入与旧估噪的加权平均。"""

    def __init__(self, bins, over, floor_ratio):
        """构造"""
        raise NotImplementedError

    def estimate(self, mag):
        """估噪"""
        raise NotImplementedError

    def shrink(self, mag):
        """收缩"""
        raise NotImplementedError

    def noise(self):
        """当前估噪"""
        raise NotImplementedError
