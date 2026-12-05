"""固定截止压不干净慢漂移：截止要随低频能量自适应，还必须有上下界。构造参数 cutoff_min 与 cutoff_max 为 (0,0.5] 内有限数且 min 小于 max，否则抛 ValueError。push(block) 返回处理结果；offset() 返回直流估计；cutoff() 返回当前自适应截止；energy_in() 与 energy_out() 返回平方和。边界：cutoff 越界或反序、样本 NaN、空 block、重复 reset，都要给出确定行为；其中前两类抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法先整块求均值再减，必然超时。结构性要求：必须维护「上一输入/上一输出 + 当前截止」三个状态，每样本常数次乘加。领域约束：cutoff() 必须始终落在 [cutoff_min, cutoff_max]，且低频能量越大时取值越大"""


class DcAdaptive:
    """固定截止压不干净慢漂移：截止要随低频能量自适应，还必须有上下界。构造参数 cutoff_min 与 cutoff_max 为 (0,0.5] 内有限数且 min 小于 max，否则抛 ValueError。push(block) 返回处理结果；offset() 返回直流估计；cutoff() 返回当前自适应截止；energy_in() 与 energy_out() 返回平方和。边界：cutoff 越界或反序、样本 NaN、空 block、重复 reset，都要给出确定行为；其中前两类抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法先整块求均值再减，必然超时。结构性要求：必须维护「上一输入/上一输出 + 当前截止」三个状态，每样本常数次乘加。领域约束：cutoff() 必须始终落在 [cutoff_min, cutoff_max]，且低频能量越大时取值越大"""

    def __init__(self, cutoff_min, cutoff_max):
        """构造"""
        raise NotImplementedError

    def push(self, block):
        """处理"""
        raise NotImplementedError

    def offset(self):
        """直流估计"""
        raise NotImplementedError

    def cutoff(self):
        """当前截止"""
        raise NotImplementedError

    def energy_in(self):
        """输入能量"""
        raise NotImplementedError

    def energy_out(self):
        """输出能量"""
        raise NotImplementedError

