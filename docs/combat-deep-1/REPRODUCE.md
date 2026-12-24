# 复算和恢复

## 从仓库复算

在仓库根运行。前两条只用 Python 3.10 标准库，后两条另需 NumPy，不使用原生工作器、模型或游戏文件。原运行环境为 Windows x64、Python 3.10.11。

```powershell
python -B -X utf8 experiments/combat-deep-1/verify_light.py
python -B -X utf8 experiments/combat-deep-1/effect_chart.py
python -B -X utf8 experiments/combat-deep-1/recalc.py
python -B -X utf8 experiments/combat-deep-1/stratified.py
```

[recalc.py](../../experiments/combat-deep-1/recalc.py) 从 [配对数据](paired.gz) 独立重算主比较、同根对照、原抽与增抽、八类整战对照及风险项。程序直接抽取原始供体向量，重新排序分位数，核对 [估计表](estimates.json)。原统计器使用抽中次数矩阵相乘。两者不共享统计实现。实用算法少选与估计两项检查代数和。

[stratified.py](../../experiments/combat-deep-1/stratified.py) 用共同抽签对五臂的全部战斗同时重抽，逐局等权时先在供体内平均，逐场等权时每个重抽面板重新计算分母。同一供体在不同房型中的观测随该供体同时选入。两种口径的总体、每类原始频数、战损和成本分别见 [rooms.csv](rooms.csv) 与 [weighted.csv](weighted.csv)。该脚本的独立重抽使用与主表不同的固定统计种子，描述区间会有少量蒙特卡罗误差。预登记的区间取 [effects.csv](effects.csv)。仅双方有结果才进入相应对照，五臂表按五臂完整的共同子集统计。

`paired.gz` 是 gzip 压缩的 UTF-8 JSON。`value` 是同一次承诺试验，`fight` 是战斗入口，`risk` 是放弃即胜的复演。`ancestor` 是本面板自然开局编号，同号跨面板没有关联。`j` 是原局的战斗序号，`i` 在同根和整战中是面板行号，在有效风险复演中指向原整战行。`data` 的每项依次为条件号、共享这次执行的臂名、结果数组。数组含结算 HP、胜标记、药水数、敌方结算后边界数、动作数、入战 HP、动作带与计数摘要。整战数组再追加策略 CPU 秒、实测墙秒、深搜次数、改选次数、新付费分支数和计划重绑次数。短摘要只用于描述，原始凭证使用完整摘要。所有索引从零开始。`D1` 对应 D1*，`Sync` 对应全池 D2，`Width` 的固定转移上限为 2,816。

## 有本机封存时

```powershell
python -B -X utf8 experiments/combat-deep-1/test_clusters.py
python -B -X utf8 experiments/combat-deep-1/seal.py test
```

后两条命令还依赖仓库相邻的上游研究实现和本地资产。默认根为仓库同级 `sts2-assets`，可用 `STS2_ASSET_ROOT` 指向同一结构。主封存为 `experiment-logs/combat-deep-1/run01`。仓库只包含小文件，不能单独重建游戏或权重。[identity.json](identity.json) 和 [source.json](source.json) 标识依赖及原始构建。[closed.json](closed.json) 记录外置 `inventory.json.gz` 的长度、摘要、文件数及总字节。该清单每行分别为相对路径、字节数和 SHA-256，覆盖写封条前的实物。封存时逐件做过两遍独立读回。`seal.py test` 做轻量包、输入和清单摘要检查，不再次读取所有战斗文件。`MANIFEST.json` 覆盖两条仓库路径内除清单本身和 `SEAL.json` 外的发布文件。

## 定位原生证据

1. 同根编号小于 384 时查 `runs/root/index/{i}.gz`，其余查 `runs/more/index/{i-384}.gz` 和 [增抽表](root-extra.gz)。各条的 `arms.matrix.artifact` 指向 Brotli 压缩原始记录，含实际重演、候选、付费掩码、随机分域和逐步证明。对应评价查 `runs/value/index/{i}.gz`。同一条件、同一动作前缀与同一续策可由多个臂共享。
2. 整战按 [映射表](fight-map.gz) 取原开局及战斗下标，原局在 `runs/supplyfight`，五臂在 `runs/fight`。索引中各臂的 `artifact` 相对该阶段目录定位。放弃证书发生处按 `risk-list.gz` 查 `runs/risk`。可从 [案例索引](cases.json) 的单位号回到原记录。
3. 复核顺序为 `deepreview` 的七个阶段、`deepcold` 的原条件与替换条件两组、`deepstat`、`deepstat details`、`deepstat inspect`、`deepevidence`、`seal inventory`、`seal package` 和 `seal test`。分阶段耗时和异常见 [作业表](jobs.csv)，本地 `events.jsonl`、`meter` 和 `cold-plan.json` 保留调用与冷载位置。重放使用冻结构建、正式模型、独立验证器和原生资源。
4. `protocol.json` 是初始档，`amendment.json` 与 `effective.json` 是第一版限时修订，`battle-order.json` 是最终分层取样，`complete-fight.json` 记录闭合。原始保留位与未采用后缀均不可用于未来独立测试。后续需同时核对 [排除表](deep-exclude.gz) 和上游实际占用，不能只比对自然种子。完整 master 用整数读取。

历史运行由 `pojob.py` 包装。条件与策略参数、构建摘要、任务清单一致时，未封存的中断阶段可校验已完成单位后再处理缺失位置。此次修订从 `deepcase v2 plan` 起依次执行 `more`、`value`、`fight` 和 `risk`，不走早期的单入口或前缀调度。正常封存后，仓库快照禁写，原运行目录也拒绝生产写入。若本地重资产丢失，仍可复核轻量统计，无法仅凭汇总恢复原生轨迹。
