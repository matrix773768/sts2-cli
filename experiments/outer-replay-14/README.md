# OUTER-REPLAY-14 · BV64 训练稳定性与世界覆盖

[任务书原文](reference/REPLAY14.md) · [结果与判断](../../docs/outer-replay-14-results.md) · [锁定方案](results/protocol.json) · [数据索引](results/manifest.json)

仅对原有战损标签做离线实验。研究基点为 `4c3b7fdc619804d4be8d2e9838ab2ae5a721d07c`。所有世界在立项前已有评估历史，训练与评分按世界隔离。独立读取验证的是复算和权重身份。未在新世界上检验泛化。

## 只读复算

在仓库根目录使用支持 NumPy 的 Python 3.11 或以上版本，保留断言。下列入口均不导入游戏后端。`verify14.py` 不依赖训练、制表或附件脚本。

```powershell
$e = 'experiments/outer-replay-14'
python -B "$e/reference/rp14_metrics.py" --rp13b experiments/outer-replay-13b/results
python -B "$e/reference/rp14_sampling.py"
python -B "$e/tests14.py"
python -B "$e/verify14.py"
```

前两项运行附件复算和抽样自检。原始输出见 [历史复算](historical-replay.txt)，等于 [附件预期](reference/historical-check.txt)。压缩包整体、解包内容校验和分别见 [archive.sha256](reference/archive.sha256)、[SHA256SUMS.txt](reference/SHA256SUMS.txt)。真实抽样使用 `rp14_sampling.py experiments/outer-replay-13b/results/membership.json.gz <新路径>`，其 [冻结输出](results/paired-indices.json) 按 1 起始。读取训练缓存前减 1。正文中的“半量”专指 RP13B 原有序前缀，P1 的四组也各有半量标签。

本机有原始私有库存时，`python -B "$e/verify14.py" --deep` 还核验本轮私有清单、检查点、正式策略、关闭与选择收据，并从旧 31,040 个战斗结果重新拼出全部验证标签。`--preseal` 仅用于生成最终清单前的核验。仅克隆公有仓库时省略这两个参数。

## 实验过程

`base14.py` 复用既有 Windows 进程树监管，绑定本轮独立目录、截止时刻、交流供电及磁盘检查。工作器入口形如 `python -B experiments/outer-replay-14/base14.py rp_train14`。这是当次调用记录，已封存的本机任务拒绝再次启动。PyTorch 使用项目 GPU 虚拟环境，版本见 [先导](results/pilot.json)。历史生产入口未运行。

|顺序|模块|输入与产物|
|---|---|---|
|1|`rp_meter14`、`rp_evidence14`|[批次与收据](results/receipts.csv)、[旧封存与原文身份](results/evidence.json)，逐题核对净战损、FULL 证明索引及训练标签|
|2|`codec14`、`rp_encode14`、`pools14`、`rp_balance14`|复用 RP12 公开特征。独立堆算法重建两套抽样并验证五项身份。[分配](results/pools.csv)、[交集](results/pairs.json)、[配额](results/quotas.csv)、[分布](results/distribution.csv)|
|3|`inference14`、`rp_baseline14`、`rp_pilot14`、`rp_lock14`|[原预测冷载](results/historic_identity.csv)，实测图捕获、更新和断点恢复，锁定方案 L|
|4|`trajectory14`、`rp_train14`|[运行清单](results/fits.csv)、[真实逐步监测](results/updates.npz)、[检查点监测](results/curve.csv)、[开发早停](results/stopping.csv)|
|5|`rp_lookback14`、`rp_score14`|[旧面板兼容](results/lookback.json)、[新权重索引](results/snapshots.csv)、[历史快照比对](results/old_weights.csv)。先冻结早停再生成所有新评价预测|
|6|`metrics14`、`rp_report14`、`rp_context14`、`rp_charts14`|[主差](results/summary.json)、[分组](results/metrics.csv)、[逐种子](results/seeds.csv)、[配对](results/comparisons.csv)、[交互](results/interactions.csv)、[逐世界](results/paired_worlds.csv)、[决策明细](results/choices.csv)、[跨根](results/cross_root.csv)|
|7|`rp_audit14`、`rp_read14`、`verify14`|[独立冷载](results/cold.csv)、[冷载摘要](results/cold.json)、[独立复算](results/recalculation.json)。二次实现直接计算中点平方误差减折间半差平方，以初始化两两差平方和除以九核对分歧|
|8|`rp_seal14`|停止计量后，核对无存活工作器。[监管账本](results/jobs.csv)、[资源](results/cost.json)、[磁盘采样](results/meters.csv)、[脚本身份](results/sources.json)|

为解释抽样与全枚举结果，`rp_post14` 按既有公开领取投影复核[领取后唯一构筑](results/post.csv)，`rp_inspect14` 只用已有预测重建[逐世界搜索差](results/search_worlds.csv)及[分折区间](results/search_margins.csv)。后两张表为观察结果后的解释，未用于选臂或筛选世界。

## 数据布局与单位

- `updates.npz` 的 `trace` 为轨迹 × 4,499 步 × 四项。末轴依次为总目标、逐敌归一化绝对项、前三张卡中心化项、裁剪前范数。`rates` 的末轴为编码器与其余可训练层的实际学习率。`curve.csv` 的训练和开发值是未归一化 MSE，偏差为预测减实测。检查点的梯度与裁剪数汇总自上个检查点以来的更新，步 0 没有梯度。
- [held](results/held.npz) 和 [transfer](results/transfer.npz) 的 `pred` 为轨迹 × 检查点 × 原权重或 EMA × 世界 × 敌人 × 候选，顺序见协议。敌人依次为精英和 Boss。四项菜单中跳过为 3。三菜单为 4、16、64 项按层拼接，终点编号为 `16a+4b+c`，编号从 0 开始。`action` 的末轴记录整树 X 和逐步贪心 G，单菜单只存 X。预测为 FP32，统计与预测集成为 FP64。
- 标签取 [RP13B](../outer-replay-13b/results) 同名文件的 `loss` 和 `dead`，轴为世界、折、敌人、候选、键。逐题元数据在该目录 `roots.json.gz`。仅将两个条件折的相应键求均值，所有标签与死亡都参与。
- [held_worlds](results/held_worlds.npz) 与 [transfer_worlds](results/transfer_worlds.npz) 保存末步逐世界逐敌的分解，`values` 依次按 `world, models, enemy, fields` 排列。`choice` 为世界、模型、三初始化与平均预测、敌人。`common` 是每个根敌组合的平均误差在两折上的乘积，`local` 先逐折逐根去均值。`spread_common` 和 `spread_local` 只度量三份预测的分歧。`rank` 是所有候选对相对于两折合并实测的方向正确率，任一平局记半分。`big_rank` 按一折绝对差超过 15 HP 筛对，另一折评分后交换，空子集留空。
- `comparisons.csv` 中 MSE、分歧、战损 X 和 G 取左减右，排序和 G 相对 X 所省血量的变化取右减左，正值表示对应指标改善。`x_over_g` 在水平表为 G 战损减 X 战损。`span`、`gap`、`seed_switch` 的差均按左减右描述。`switch` 是两个读数取不同终点的比例。`ensemble_` 先平均三份预测再选择。`early` 逐初始化逐读数使用最低非零开发 MSE 的时点。
- [RP12 单菜单预测](results/rp12_held.npz) 及 [三菜单预测](results/rp12_transfer.npz) 仅含全量和原半量前 12 条轨迹末步，省略检查点轴。历史顺序依照 RP12 的 `panel.npz` 和 RP13A 的 `observed12.npz`。结果见 [单列水平](results/lookback.csv) 和 [配对差](results/lookback_paired.csv)。
- 私有文件保留在仓库同级 `sts2-assets/experiment-logs/outer-replay-14/main`。`features` 缓存一次，`fits/<池>/<种子>-<A或B>/<步>.pt` 含两套权重。2,250 与 4,499 步另有优化器、CPU/CUDA RNG 及完整抽样索引。`selection.json` 记录开发选择，`scores.json` 记录预测封存时间，`closed.json` 锁定 `inventory.json.gz` 和公有清单。不在仓库重复存放权重及原始回执。
