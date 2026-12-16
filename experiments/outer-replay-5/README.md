# OUTER-REPLAY-5 本机研究与只读复核

[主结论](../../docs/outer-replay-5-results.md) · [任务书](../../docs/outer-replay-5-contract.md) · [实验架构](../../docs/outer-replay-5-architecture.md) · [测量与机制](measurements.md) · [空间盘点](../../docs/outer-replay-5-storage.md) · [可勾选清单](results/storage/choices.md)

[五种方法选优](selection.md) · [成长分支与直接续跑](growth.md) · [新世界结果](fresh.md) · [成本与封存](accounting.md)

本次是固定世界内的研究，基点 `53ad1f277be9f3bb9d84a9e120ccf79d49c107b3`。未改变正式策略。实验目录只保留代码、统计表和本机资产的内容指纹。`results/manifest.json` 给出每个结果文件的 SHA-256。模型与完整原生证明留在同级资产库。相对路径以 `sts2-assets` 为根，实验根为 `experiment-logs/outer-replay-5/night`。旧代模型与基础原生后端沿原路径引用。

## 怎么复核

以下命令从仓库根运行。第一个只用 Python 标准库，适用于没有本机资产的检出。第二个同时核对本机索引、各折权重、后端、任务收据、日志和封存指纹。第三个再逐层计算每份物理样本和证明载荷的 SHA-256，会读取约 9 GB 文件。第四个按稳定 ID 只读列出一个存储候选的具体文件。复核时保留默认的断言检查。

```powershell
python -B experiments/outer-replay-5/verify5.py
python -B experiments/outer-replay-5/verify5.py --local
python -B experiments/outer-replay-5/verify5.py --deep
python -B experiments/outer-replay-5/rp_locate5.py A-ed147b0a1be6 --limit 1
```

复核器重新计算表内的门槛、连胜、条件资源、世界排除、预算和容量恒等式。本机模式比对本轮汇总证明及其下一级根收据。原生独立 FULL 已在生产时逐场完成，另有 `rp_proof5.py` 与 `rp_recheck5.py` 逐层下钻读取原始载荷、动作与状态标识、条件拒收和完整链结算。上述命令不重跑战斗，不创建新任务，也不提供清理操作。封存文件 `night/closed.json` 关闭生产入口。

## 证据定位

| 研究问题 | 仓库读出 | `night` 内的证据 |
|---|---|---|
| 供体、抽样、排除 | [档案](results/population.csv) · [抽样](results/population_sampling.csv) | `population/index.json`、`design/training.json.gz`、`design/learning.json` |
| 入口与控制 | [构筑和时点](measurements.md) · [历史勘误](results/history/correction.json) | `stage2`、`stage5a`、`stage5b`、`stage5q` 的 `backend.json`，`pilot/pilotA/accept.json.gz`、`pilot/compat/complete.json.gz`、`reserve/control.json.gz` |
| 标准化与真实链 | [标准化](results/standard/measurements.csv) · [分敌标签](results/model/labels.csv) · [模型比较](results/model/rank_summary.csv) | `batches/*-complete.json.gz`、`learn/complete.json.gz`、`learn/tasks.json.gz` |
| 固定档案 | [确认](results/selection/confirm.csv) · [改选](results/selection/contrast-full.csv) · [漏选](results/selection/misses.csv) · [门槛](results/selection/gate.json) | `fixed/slates.json.gz`、各阶段 `plan.json.gz` 与 `complete.json.gz` |
| 首战及末战诊断 | [首战药水](results/reserve/overall.csv) · [固定末战](results/tactical/frozen.csv) · [Queen](results/target/exchange.csv) | `history`、`reserve`、`tactical`、`face`，独立计划在 `design/diagnostic.json.gz`、`design/queen.json.gz` |
| 锁定动作与成长 | [各角色](results/growth/roles.csv) · [成长分解](results/growth/routes.csv) · [P/Q](results/growth/shadow.csv) | `design/points.json.gz`、`design/public-actions.json.gz`、`study/node-*`、`growth/readout.json.gz` |
| 新世界 | [探索账本](results/fresh/search.csv) · [确认](results/fresh/confirm.csv) | `design/new-worlds.json.gz`、`forecast`、`future/assigned.json.gz`、`future/endpoint.json.gz`、`witness` |
| 证明、成本及模型 | [本机指纹](results/evidence/index.json) · [模型](results/evidence/models.csv) · [物理计数](results/evidence/physical.csv) · [任务](results/cost/jobs.csv) | `evidence/*.json.gz`、`tasks/*/jobs/*.json`、`meters`、`learn/models` |
| 可选处理和保护 | [候选](results/storage/candidates.csv) · [保护](results/storage/protected.csv) | `inventory/complete.json`、`storage/catalog.json.gz`、`storage/final.jsonl.gz`、`storage/local.csv` |

## 代码边界

- `domain5.py` 继承原 Job 监督器并切换到独立根。`rp_watch5`、`rp_meter5` 记录供电与空间。`rp_pool5.put5` 和 `rp_tables5` 发布不可覆盖的结果。`rp_spend5` 只汇总已结束的 Job。`rp_index5` 为内容建索引，`rp_seal5` 检查后封存。
- `rp_native5`、`rp_single5`、`rp_gate5`、`rp_accept5` 执行三敌单战与入口验证。`rp_batch5` 调用既有原生链并额外回放资源。`rp_design5`、`rp_labels5`、`rp_net5`、`rp_fit5` 负责划分、目标和模型。`rp_pick5`、`rp_scores5` 先锁六席，逐级用不重叠的新条件，最后计算门槛。`rp_misses5` 只在门槛落盘后比较已确认代表。
- `rp_policy5`、`rp_reserve5.rs`、`rp_hold5` 只改变首战动作约束。`rp_duel5` 固定末战开局，`rp_face5` 仅做目标诊断。`rp_forward5`、`rp_harvest5` 负责双向探索与选择。`rp_context5` 只拟合影子分数。`rp_paths5` 只复盘后续成长。`rp_expand5` 在核对门槛与注册表后按固定顺序截取完整面板。`rp_folds5` 在新档案上执行同剂量确认。
- `rp_scan5`、`rp_gaps5`、`rp_water5` 核实文件数量、硬链接和占用。`rp_links5`、`rp_sparse5`、`rp_tree5` 核对依赖与工作区。`rp_copies5`、`rp_morecopies5`、`rp_cache5` 核实可复算项和副本。`rp_classify5`、`rp_catalog5`、`rp_store5` 仅分级、汇总和写清单。

同一物理样本可被多个提名方法共用。按臂独立计价、实付 Job 成本和逐样本分解不可相加。`physical.csv` 的 `n` 是完成的物理单战、条件链或原局轨迹数，`fights` 是这些记录覆盖的战斗数。档案行含付费但越线的尝试，越线项不参与提名。原局冷复演是额外证明。`stored` 统计该层收据和直接载荷，固定末战的共同收据单列在本机索引，未含父索引、临时构建和系统开销。全域占用以空间计量器为准。
