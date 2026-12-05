# dcadaptive

## 题面（可直接粘贴）

固定截止压不干净慢漂移：截止要随低频能量自适应，还必须有上下界。构造参数 cutoff_min 与 cutoff_max 为 (0,0.5] 内有限数且 min 小于 max，否则抛 ValueError。push(block) 返回处理结果；offset() 返回直流估计；cutoff() 返回当前自适应截止；energy_in() 与 energy_out() 返回平方和。边界：cutoff 越界或反序、样本 NaN、空 block、重复 reset，都要给出确定行为；其中前两类抛 ValueError，空 block 返回空列表。硬性能：一百万个样本一次 push 总耗时不超过 300 毫秒；朴素做法先整块求均值再减，必然超时。结构性要求：必须维护「上一输入/上一输出 + 当前截止」三个状态，每样本常数次乘加。领域约束：cutoff() 必须始终落在 [cutoff_min, cutoff_max]，且低频能量越大时取值越大（单调不降）。 工作目录为仓库内的 dcadaptive/。 验收：cd dcadaptive && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd dcadaptive && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
