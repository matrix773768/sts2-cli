# OUTER-REPLAY-2

[完整报告](../../docs/outer-replay-2-results.md) · [协议](../../docs/outer-replay-2-architecture.md) · [合同](../../docs/outer-replay-2-contract.md)

本目录只收录研究实现、计划与轻量证据。正式局外策略、战斗身份和现有检查点没有晋级。复盘研究允许从真实失败历史继续搜索。自然基线只执行一次，研究路由不能当成公平 NoSL 胜率。

## 复核已封存结果

在仓库根目录用正常开启断言的 Python 3.10 运行。只使用标准库，无需游戏、模型或网络。

```powershell
python -B experiments/outer-replay-1/rp_marks.py
python -B experiments/outer-replay-2/verify_results.py
```

脚本核对 SHA-256、祖先集合、剂量与消费、逐世界覆盖、独立复演指针、连战分母、入口一致性、选择分数、全部末战覆盖、不同键、成长方向及同阶段排序、归档与作业回收。用原始的已验证收据重新计算统计。游戏执行和独立 FULL 验证已经在生产时完成，离线脚本不会重启工作器。压缩文件是 gzip JSON。表中 CPU 以核秒计，HP 单位为点，z 在 0 到 1 之间。

| 问题 | 入口 |
|---|---|
| 战斗停滞有无修复 | [回归表](results/engineering/regression.csv)、[两两对比](results/engineering/pairs.json.gz) |
| 同预算哪种方法解出了新世界 | [多剂量曲线](results/paired/curve.csv)、[按祖先展开](results/paired/worlds.csv)、[配对差](results/paired/paired.json) |
| 真实获胜后代经历了什么 | [冷复演](results/paired/cold.json)、[父链和事件](results/paired/turning.json.gz) |
| 失败路线是否都有机会 | [新面板清单](results/census/routes.csv)、[按臂和世界](results/census/worlds.csv)、[历史分配面板](results/shuffle/prior-worlds.csv) |
| 稳定性奖励选中了什么 | [选择清单](results/credit/selected.json)、[独立结果](results/credit/comparison.csv)、[局部组合](results/credit/family.csv) |
| 稳健性和首战资源 | [历史连战](results/chains/historical.csv)、[战术效果](results/chains/cost_effect.json) |
| 新世界成长学习 | [按目标汇总](results/growth/metrics.csv)、[按敌人](results/growth/enemies.csv)、[独立复测](results/growth/repeat.csv) |
| 如何追溯 | [资源和进程回收](results/resources.json)、[全包摘要哈希](results/manifest.json)、[源代码指纹](results/source/files.json) |

## 研究运行依赖和隔离

本轮固定基点为 `0e08b2b75e3da244fdb6ef9b039480c796e2672c`。资产根相对仓库为 `../sts2-assets`。以该目录为基准解析证据中的 `path` 并核对 `sha256`。本轮只写 `experiment-logs/outer-replay-2/main`。旧祖先来自 REPLAY-0 和 REPLAY-1 的已封存原生证据。重证据包括独立执行程序及源码差分、动作、搜索报价、物理边界、条件证明和拒绝、权重、子作业日志与成本。复核本包不需要这些大文件。完整物理复核要求同版本 Windows 原生资产。

下表是已经执行过的处理顺序。工作区使用一次性截止时间、独立证据目录和不可覆盖的封存标记。新实验需要新命名空间、时间授权和方案。不要以原批次路径重新启动。

1. `cradle.py` 初始化环境和 Windows 监管，`rp_forge.py` 与 `rp_shuffle_build.py` 生成两对版本化后端。前者支持在地图父状态更换完整运行流，后者仅替换洗牌流。两者都由收集端和证明端独立执行。
2. `rp_safety.py` 复现和回归，`rp_world_run.py` 做先导并冻结分配，`rp_evolve.py` 定义多父代调度，`rp_witness.py` 冷复演。每组独占一个祖先的精确档案。汇总以收据的累计 CPU 截尾，`inside` 是相对最大预算的标记。
3. `rp_chain.py` 与 `rp_chains.py` 跑连战。`rp_sample.py` 固定新面板抽样，`rp_follow.py`、`rp_tinker.py` 处理四种事件后继。`rp_credit.py`、`rp_shuffle.py` 将筛选和确认分开。`rp_family.py`、`rp_supplement.py` 保留失败后代并继续搜索。
4. `rp_all_last.py` 只读主面板的完整收据，跟随追加的路线，主面板完成后对齐全部所有者。任意给定原始祖先内采用配对的共同键。各键、路线、谱系不是独立世界。`rp_history.py` 单列历史分配面板。
5. `rp_segments.py` 锁定同敌人同条件成长片段，`rp_predict.py` 按祖先隔离拟合、开发和确认，`rp_retest.py` 另做选段复测。`rp_eval.py` 与 `rp_tables.py` 实现标准库指标。
6. `rp_reconcile.py` 和 `rp_reverse.py` 二次核对收据、原始文件哈希、动作带和证明计数。后者跳过已完成的块。`rp_counts.py` 对照请求、未报价拒绝和已证明样本。`rp_release2.py`、`rp_census_release.py` 输出统计、来源和最终清单。

历史档案追加的收益、辅助条件试验和主面板不得混加。使用同一入口的试验比较自己的条件收益。未到末战不产生末战失败标签。

`rp_extensions.py` 对历史失败父代的邻域补齐配对条件。参见[逐路线洗牌和真实连战](results/credit/family-paired.csv)。`shuffle` 为初筛 4 次中的胜数，`independent` 使用另 24 个洗牌键。`first16` 和 `chain16` 分别是 16 次连战中的首战胜数和完整胜数。`confirmed` 是额外确认次数，0 表示没有这项测量，不能把空的 `chain48` 计为零胜。

`rp_full_panel.py` 按新面板末战普查的同一批来源，从首战前另做每条 8 键的真实连续战斗。参见[按世界复算的两战继承](results/census/chains.csv)和[每条路线](results/chains/all-arrivals.csv)。

追加 `rp_balance.py` 后以[全部 24 条的同剂量对照](results/credit/family-full.csv)为准。`added` 表示在初版确认表之后补齐，`indices` 指示 48 个共同条件中胜利的索引。`rp_per_world.py` 为新面板各有末战失败的世界选取原局入口 HP 最高的一条，单列[更高剂量复验](results/chains/per-world.csv)。

**HP 口径**　早期汇总中的 `entry`、`median`、`last_hp` 来自局外投影。对照战斗第一帧时使用 `bouts[].mark.hp`，可直接读取[实战血量与投影差](results/chains/combat-hp.csv)及[按实战 HP 重算的普查表](results/census/combat.csv)。两种原始记录均保留，正文统一采用战斗首帧。
