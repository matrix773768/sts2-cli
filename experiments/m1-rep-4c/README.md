# REP-4C 冻结实验数据

[研究报告](../../docs/m1-rep-4c-policy-counterfactual.md) · [数值明细](tables.md) · [冻结身份](lock.json) · [计算量和 SHA-256 清单](manifest.json)

## 读取一局

各阶段的两位数字文件是 gzip 压缩的 UTF-8 JSON Lines。每行对应一个独立任务。目录内的 `budget.json` 给出任务数、进程数和阶段墙钟秒数。可以从本目录运行以下只读示例。

```powershell
python -B -c "from run import rows; r=next(rows('greedy')); print(r['seed'],r['arm'],r['status'],r['floor'],len(r['trace']))"
```

| 文件或目录 | 内容 |
|---|---|
| `homogeneous/`、`homogeneous.json` | 冻结部署逐动作验收、两个人工种子的原始轨迹与摘要 |
| `greedy/`、`stochastic/` | 四臂完整新开局；贪心组另含 CC 金币纠正 |
| `supplement/`、`supplement-check/` | DD 金币与满血零治疗纠正；独立二进制的 BB、CC 一致性检查 |
| `resources/`、`supplement-resources/` | 新开局实际动作的逐步公开资源流水 |
| `roots.json` | 根 ID、自然种子、原始物理动作前缀、来源、类别、候选、B2 分布、critic；战斗根另含遭遇和分层母数 |
| `common-combat/`、`combat.json` | 同根战斗的完整动作和分层统计 |
| `mechanism-transitions/`、`prepared-inputs/`、`mechanisms.json` | 两分支动作前后状态、实际 B2 实体与角色、数值及绑定核对 |
| `continuations/`、`continuations-more/` | 强制首动作后随机续局，第一批每组 16 次，扩展批在三类主根为 BB、FF 各增加 48 次 |
| `unforced/`、`unforced-more/` | 首动作也按策略采样的独立任务，用于估计 V；同一个根和重复号共用约定的策略随机种子 |
| `replication/`、`replication.json` | 四个探索性排序翻转的保留随机流复验，每个首动作和续策 128 次 |
| `factorial.json`、`counterfactual.json`、`onpolicy.json` | 全部配对效应、逐根候选绝对值与差值、随机部署自然状态校准 |

每个新开局或续局行保留种子、策略 RNG、实验臂、停止原因、经过的 Boss 阶段、最终楼层与资源。每步 `trace` 顺序为原生物理索引、FW4A 合法菜单内索引、整个合法菜单的模型概率、B2 整局 critic、当步 F 策略的 critic（若调用）、此次转移奖励、是否战斗。贪心与强制动作的实际行为概率在所执行动作处为 1。普通随机行为使用该步模型分布。随机 CC 的实际分布按 `correction-maps/` 中匹配的 `group,job` 重建，每条 `[t,from,to]` 把原索引质量全数加给目标，强制首动作优先。DD 只作贪心评估。`diag` 中的 `chosen/intended` 都是物理索引。`changes` 为简表，资源分析采用独立原生复放的 `events`。

资源账本行以 `group,arm,seed` 关联，每个事件顺序为从零起的步号、动作、金币净变、HP 净变、牌种及前后等级变动、药水种类数量变动。战斗起点的 `fights` 项依次记录步号、幕、遭遇、级别、Boss 阶段、起始 HP、结算 HP、通过标记、动作数。未决引擎菜单保留最后成功转移后的观察和停止原因。终局奖励对照只纳入 Death、Victory，有效配对数逐项可查。单世界区间描述的是策略采样误差。

`prepared-inputs` 的实体行依次是实体索引、种类、区域、槽号、父索引、公开身份、原始字段、B2 身份 ID、72 个实际数值通道。角色行为源实体、目标实体、原生物理索引。`counterfactual.json` 各候选的 `q` 是根起剩余奖励，`total` 含公共前缀，`interval1/5` 是训练决策间隔自举，`one/five` 是物理步自举，`gae` 是 B2 的 λ 目标。常规统计三元组顺序为点估计、95% 下界、95% 上界；单一独立世界的战斗分层区间用 null。

## 本机复现

只核验现有归档时运行 `pwsh -NoProfile -File ./reproduce.ps1 -VerifyArchive`。

在保留原冻结构建树、工具链、B ready-best 及 F latest 的研究工作区，以新的 PowerShell 进程从本目录运行。脚本在工作区创建带时间戳的独立目录，使用 CPU 原生引擎和冻结部署，最后输出证据路径。

```powershell
pwsh -NoProfile -File ./reproduce.ps1
```

核对现有归档的压缩文件可直接使用清单里的 SHA-256，跨次复现比较解压后的轨迹、种子及统计量。gzip 时间戳、构建路径和耗时可能变化。[各阶段执行顺序](reproduce.ps1)
