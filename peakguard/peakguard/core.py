"""硬削波会把波形切平，必须用前瞻窗口提前压增益。构造参数 ceiling 为正有限数上限，lookahead 为非负整数，否则抛 ValueError。push(block) 返回限幅结果；gain() 返回当前增益；peak() 返回输出绝对值最大；reduction_db() 返回累计衰减分贝。边界：ceiling 为 0、lookahead 为负、样本 NaN、空 block，都要给出确定行为；其中前三者抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法每样本重扫窗口，必然超时。结构性要求：必须维护「单调队列」维护窗口最大值，每样本均摊 O(1)，不得重扫。"""


class PeakGuard:
    """硬削波会把波形切平，必须用前瞻窗口提前压增益。构造参数 ceiling 为正有限数上限，lookahead 为非负整数，否则抛 ValueError。push(block) 返回限幅结果；gain() 返回当前增益；peak() 返回输出绝对值最大；reduction_db() 返回累计衰减分贝。边界：ceiling 为 0、lookahead 为负、样本 NaN、空 block，都要给出确定行为；其中前三者抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法每样本重扫窗口，必然超时。结构性要求：必须维护「单调队列」维护窗口最大值，每样本均摊 O(1)，不得重扫。"""

    def __init__(self, ceiling, lookahead):
        """构造"""
        raise NotImplementedError

    def push(self, block):
        """限幅"""
        raise NotImplementedError

    def gain(self):
        """当前增益"""
        raise NotImplementedError

    def peak(self):
        """输出峰值"""
        raise NotImplementedError

    def reduction_db(self):
        """衰减分贝"""
        raise NotImplementedError

