# onsetbacktrack

## 题面（可直接粘贴）

检出起音只是起点：还要回溯到能量谷底，否则切点会落在音头中间。构造参数 hop 为正整数帧长，ratio 为正有限数跃变比，lookback 为不小于 1 的整数，否则抛 ValueError。push(block) 返回是否起音；refine() 返回回溯到的谷底帧号；envelope() 返回当前包络；onsets() 返回起音数；last_index() 返回最后起音帧号。边界：hop 为 0、ratio 为 0、lookback 为 0、block 长度不符、样本 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万帧 push 加一次 refine 总耗时不超过 300 毫秒；朴素做法跨帧全量回扫，必然超时。结构性要求：必须维护「长度 lookback 的环形能量窗 + 上一帧包络」两张结构，回溯只在窗内找最小值。领域约束：refine 结果必须落在 [last_index-lookback, last_index] 内，且该帧能量是窗内最小。 工作目录为仓库内的 onsetbacktrack/。 验收：cd onsetbacktrack && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd onsetbacktrack && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
