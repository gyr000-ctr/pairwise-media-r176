# pitchdetect

## 题面（可直接粘贴）

清音段做自相关会给出随机基频，必须先过能量门限再定周期。构造参数 hop 为正整数帧长，min_hz 与 max_hz 为正有限数且 max_hz 大于 min_hz，否则抛 ValueError。push(block) 返回本帧频率，清音返回 0.0；voiced() 返回是否有声；confidence() 返回归一化峰值；history() 返回历史序列。边界：hop 为 0、频率区间反序、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：一万帧（每帧 512 样本）总耗时不超过 300 毫秒；朴素做法全滞后自相关，必然超时。结构性要求：必须维护「候选滞后区间」索引，只在该区间内计算，不得整帧全滞后。 工作目录为仓库内的 pitchdetect/。 验收：cd pitchdetect && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd pitchdetect && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
