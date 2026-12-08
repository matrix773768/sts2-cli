# REP-20-OUTER-0 复现索引

正式部署身份和权重 SHA-256 在 [策略清单](../../configs/rep-battle-official.json)。原版 CHANCE-2.2 二进制继续用于完整第一幕。标准化构筑查询使用独立编译的采集器和证明器。 [正式晋级复验](promotion-replay.json) · [采集器](native-collector.json) · [证明器](native-proof.json)

| 环节 | 账本 |
| --- | --- |
| 同 HP 和 Hard 策略复验 | [原生入口一致性](label-acceptance.json) |
| 原生入口试验 | [冻结构筑、动作名单与键](build-plan-pilot.json.gz) · [逐场验收](build-results-pilot.json.gz) · [拒绝项](native-negatives.json) |
| 正式构筑面板 | [锁定](build-plan-formal.json.gz) · [逐场结果](build-results-formal.json.gz) · [汇总](build-analysis-formal.json) |
| 学习数据目录 | [公开特征和可复验标签](data-catalogue.json.gz) |
| 同世界局外诊断 | [公共菜单锁定](outer-plan.json.gz) · [有效动作带](outer-results-r2.json.gz) · [统计](outer-analysis.json) |
| 营火升级对象 | [两个合法目标](smith-lock.json.gz) · [共同键结果](smith.json) |
| 机制检查 | [冻结构筑](mechanism-lock.json.gz) · [开场、低血与复活](mechanism.json) · [历史安全见证](safety.json) |
| 扩大覆盖 | [独立来源](sources-coverage.json.gz) · [额外 Query 锁定](build-plan-extra.json.gz) · [逐场结果](build-results-extra.json.gz) · [汇总](build-analysis-extra.json) |
| 复验及回收 | [来源隔离](source-isolation.json) · [外置 SHA-256 索引](external-index.json.gz) · [最终归档](archive.json) |

在仓库根目录执行 `python engine/OuterBuild/official20.py 4022000000` 可以独立运行新正式策略的一个已打开工程开局。该入口按清单核验权重，原生独立重放实际和条件动作带。原始输入和运行产物由下方说明的两个目录提供。

- 原生构建位于 `sts2-assets/engine-builds/rep20-outer-0/`。原构建命令为 `python engine/OuterBuild/paths20.py build20 collector` 和 `python engine/OuterBuild/paths20.py build20 proof`。离线 Rust 工具链、Cargo 缓存及冻结原生源码是构建依赖。正式目录封存后，用归档二进制复放，或在隔离副本上执行构建。
- 原生证据位于 `sts2-assets/experiment-logs/rep20-outer-0/first/`。最终标签可从结果分片的 `file` 指纹恢复。每条构筑查询的身份包含外置构筑来源、合法原生前缀、遭遇、入口 HP 规则、条件键、策略及原生证据哈希。数据消费端只将公开构筑特征和显式 Query 作为模型输入。
- 分析命令为 `python engine/OuterBuild/analysis20.py formal`、`python engine/OuterBuild/analysis20.py outer` 和 `python engine/OuterBuild/analysis20.py extra`。输出列含技术未决计数。各原生 Job 的实际配置、截止和退出状态在 `jobs/`。
- 无效的首轮局外强制动作收据保留在 [初次结果](outer-results.json.gz)。参与统计的第二次实施只在冻结的非战斗根强制一个动作。自然前序的所有战斗按原策略运行。

[研究合同](../../docs/m1-rep-20-outer-0-contract.md) · [研究报告](../../docs/m1-rep-20-outer-0-results.md)
