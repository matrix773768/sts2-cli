# COMBAT-EXPLORE-0 原生机会审计

[研究结论](../../docs/combat-explore-0-results.md) · [任务原文](COMBAT-EXPLORE-0.md) · [字段覆盖](results/fields.csv) · [异常账本](results/exceptions.csv) · [索引](results/manifest.json)

本目录只做离线诊断。控制器与封存绑定本轮基点、时钟和独占目录。正式模型、策略和数据发布文件均只读。重资产从仓库根按 `../sts2-assets/experiment-logs/combat-explore-0/main` 定位，索引内的路径相对于 `../sts2-assets`。运行环境沿用本机 COMBAT-TRAIN-1 的 Python、PyTorch、已认证原生程序与本地 Rust 工具链。

## 已封存结果的只读恢复

在仓库根使用本机原环境。以下命令只读本轮和父库文件，最后一条逐项重算主统计。无重资产时可直接查看 results 下的匿名表。

```powershell
$ce = 'experiments/combat-explore-0'
python -B "$ce/seal.py" --verify
python -B "$ce/review.py" 251b8ea6d16307aa confirm
python -B "$ce/review.py" 0bb91d3b9e710174 confirm
python -B "$ce/review.py" 18b293814cda57eb confirm
python -B "$ce/review.py" 12e5e88228f82a12 main
python -B "$ce/review.py" --all
```

`review.py` 冷读既有逐键原生动作、公开手牌、决策根和结算，输出动作窗口和每对差值，不生成新随机数。`rp_verify.py` 从训练分片、原始物理动作、候选绑定及独立证明重新计算关键统计，不导入生产分配、统计或打分实现。`rp_recheck.py` 在封存前用另一个进程冷读。归档完整性由 `seal.py` 依据源文件、轻表、重文件逐个哈希核对。

## 本轮执行记录

实际每个计算模块均由 `python -B "$ce/explore.py" 模块名 参数` 分配 Windows Job。先导、正式、补充、复评分别使用 pilot、main、extra、confirm。下表是依赖次序，绝对实时时序、失败与重试见 [jobs.csv](results/jobs.csv)。脚本已锁定到历史时钟，关闭后拒绝继续生产。

| 目的 | 模块及参数 |
|---|---|
| 固定入口与旧证据 | `rp_inventory`、`rp_compile`、`rp_historic` |
| P0 与 W 同入口实跑 | `rp_worlds pilot`、`rp_scale`、`rp_worlds main` |
| 只读事件和路径 | `rp_events`、`rp_bindings`、`rp_observe pilot`、`rp_observe main`、`rp_effects pilot main train` |
| 先导与主分配 | `rp_candidates pilot`、`rp_fork pilot`、`rp_candidates main`、`rp_extra` |
| 固定比较和复评 | `rp_fork main`、`rp_fork extra`、`rp_lock`、`rp_fork confirm` |
| 真实效果与离线盲评 | `rp_census train main`、`rp_blind`、`rp_events fork`、`rp_echo`、`rp_features` |
| 汇总与复算 | `rp_tables`、`rp_read`、`rp_summary`、`rp_verify`、`rp_cost`、`rp_recheck` |
| 本地封存 | `python -B "$ce/seal.py" --prepare` 后写完报告，再执行 `python -B "$ce/seal.py" --seal` |

单个原生根文件按不可变 ID 发布。运行中断时，只在原时限和未关闭的目录中重发失败的模块，已完成的分片或根由索引恢复。已关闭目录只用上面的冷读命令。首次路径观察使用 decisions，正式分析使用盲副本 routes。事件观察对比两者的全部物理字段，最终代码也支持直接从 routes 建立独立事件流。原生重放观察器均在新目录编译。评分与 FULL 证明只调用原已认证程序。

## 读表约定

- `coverage.csv` 按战斗计。`train` 为旧库，`P0` 与 `W` 为同入口主面板。`lv` 是升级级数，`room` 是房型，星号汇总行按战斗重新去重。`carry` 是永久构筑携带，`hand` 是出现于决策手牌，`draw` 是抽到，`legal` 是至少一次合法，`manual` 是至少一次手动出牌，全部按 ID 或同 ID 同级计。生成也可提供机会，因此这些列不能直接连乘。`from_deck_*` 表示与携带同名牌相交，不追溯副本。`first/delayed/abandoned` 互斥，分母为合法战斗。`*_anc` 是相应独立祖先数。
- `legal_steps` 和 `C_n` 为卡名及等级下的次数，星号行累计子项，不能当作去重战斗数。`check` 有后继决策，`rise` 是预设状态量较出牌前上升，`changed` 是能力牌对应量改变。默认状态名去掉 Card 后缀，特例见 `rp_census.target`。没有匹配到同名量不能据此认定未生效。`post_C` 有出牌后可用端点，`visible_C` 有相应正量。`hit_after_rise` 允许同动作，`hit_later_step` 要求严格后续步。`follow_attack` 只适用于直接加力量，延迟加力量应查专属触发列。`draw_action` 是主动抽牌 ID 物理动作内出现非正常抽取，不排除同时触发的遗物。
- `events.csv` 按全体已知卡名重新汇总原生事件，包含来不及进入手牌快照的生成。`physical` 与非自动 `CardPlayStarted` 一致。`fresh_status` 要求首次手动出牌前相应量不为正且随后上升。`fresh_hook`、`fresh_flash` 仅计严格后续动作，前者来自专属监听点，后者是原生提示，不保证最后产生伤害或抽到牌。`fresh_on_later_turn` 只证明下一回合仍存在。Rupture 看受伤分支，Hellraiser 看自动打出尝试，Stampede 看成功自动执行，Aggression 看弃牌回手。既有同名状态、自动重复与暂时升级不分实例。
- `opportunities.csv` 每一行的机会单位是搜索根 × 卡名 × 等级。`roots` 仅算当步合法。`later_only` 单列当前不可立即打出而路径中可见的牌，不能都解释为先获得费用。`bar_no_menu` 是仅在随机屏障路径里看见，`ineligible` 是候选出现但按正式规则无有效含牌选项。`one_sided` 含只有一边或没有评分，`dual_actor` 双侧有分但只执行 Actor 首动作。`decided` 双侧有分且真的部署完整路线，`choose + omit = decided`。`first_decided_*` 还要求恰为本场此 ID 和等级首次物理合法步。`distinct_steps.csv` 按决策步去重，同步有多个目标时取任一满足。`partners.csv` 按同战斗共同携带、分别合法、共同手动打出统计，旧库至少 25 场共同携带，主面板至少 3 场。无同一时点或因果保证。
- `search.csv` 包含所有实际搜索根。`receipts.json.gz` 为机制审计涉及的 8,695 条逐根 Actor、评分首选、报价、部署和实际动作。`top` 和 `deployed` 是菜单序号，`actor` 与 `actual` 是物理动作序号。空部署表示仅首动作。`roots.csv` 匿名 ID 关联 `keys.csv`、`endpoints.csv`、`blind.csv`、`revives.csv`。`current`、`c_` 为原方案，`alternative`、`a_` 为备选。`delta_hat` 和 `delta` 都是备选减当前。`trace` 为原生续战包摘要。`fork_index` 从 0 开始，`C0` 和 `resume` 从干预起算，`postC` 仅计窗口后新增 C。`signals` 统计目标状态为正的端点。`activity.csv` 单列窗口内抽取与窗口后再打。
- `contrasts.csv` 与 `boundaries.csv` 给出整根均值、10,000 次祖先重抽区间、翻转数、每键药水差与计费。`rms_within` 是根内配对差样本方差均值的平方根，`mc_se` 为固定根时的均值模拟标准误。只有一个祖先时留空区间。`recomputed.json` 另在固定根内重抽 5,000 次完整键对。`proof_counts.json` 的 `resume_missing` 仅表示多步且没有下一次搜索，结合 `recomputed.json` 中 `settled_at_window` 判断。实际全部已结算。可核验的强制动作、真实战斗带、完整 C、终局、药水、内层 B 和计算成本保留在重包。禁止把分叉前状态拼上干预终局作为贪心 TD。
- `features.csv` 为受控字段探针，`tokens.json` 为真实 C 词汇，`revives.csv` 是复活实际见证。空值和未覆盖机制见异常账本。`manifest.json` 的 workers 是受控作业次数，非并行数。`archive.json` 自身不递归入封存清单。
