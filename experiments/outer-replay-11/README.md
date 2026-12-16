# OUTER-REPLAY-11 ｜ 搭配均值的双折验证

[合同](../../docs/outer-replay-11-contract.md) · [架构](../../docs/outer-replay-11-architecture.md) · [结果](../../docs/outer-replay-11-results.md) · [配对图](results/effects.png) · [牌数散点](results/size.png)

每个世界固定第一菜单前的真实起点、三组外生奖励和本地区一名精英与一名 Boss。主表每个敌人单独选牌。只比较第三次合成领取后的正常满血战损。世界是独立统计单位。每个条件键、路径和拉丁方都保留在相同世界内部。本轮已读出的世界转历史用途，未来若训练须重新划分未见世界。

## 只读复核

在仓库根目录运行。不要加 `-O`。用户附包的 [rp11_reference.py](rp11_reference.py) 原样保留，独立复算需要 Python 3.10+、NumPy。`--out` 只允许新文件，已有输出 [check.json](results/check.json) 供比对。复核命令不再启动原生战斗。

```powershell
$dir = 'experiments/outer-replay-11'
$py = '../rep3e-build/venv/Scripts/python.exe'
python -B "$dir/rp11_reference.py"
python -B "$dir/rp11_reference.py" --rp10 experiments/outer-replay-10/results
python -B "$dir/rp11_reference.py" --npz "$dir/results/panel.npz"
& $py -B "$dir/rp_verify11.py"
& $py -B "$dir/rp_verify11.py" --local
& $py -B "$dir/rp_verify11.py" --deep
python -B "$dir/rp_gaps11.py"
```

- 默认读取仓库内历轮依赖、数值权重、完整路径选择、收据摘要与结果。冷载 RP9 和 P2，复原锁、条件键、各设计的选择和同分概率，逐项重算 CSV。由原生命结算独立组装 NPZ，核对附包的 72 组比较。额外用幕虚拟变量最小二乘复算斜率，按原格子直接核对反转案例。
- `--setup` 限于锁定、测试与先导。`--refit` 在内存中从 RP10 旧数据重新拟合相同的 6 份读出权重并核对，不写回模型。`--local` 另需本地原生档案和历轮关闭收据，重读来源、任务、全量证明载荷及收据绑定。`--deep` 单独核对本轮关闭收据、代码、清单及全部本机内容哈希。
- [rp_gaps11.py](rp_gaps11.py) 是看完主表后加入的只读诊断。只需本目录结果与 NumPy。先剔除两折全死题描述 Boss 排序，再分别按跳过分歧、拿不同牌拆开 M8 相对模型 M 的加法差。前半每行按菜单均摊，末尾按三次合计逐世界核对，给出与主表相同的配对抽样区间。没有重选路径或改动主结果。
- 重资产位于 `../sts2-assets/experiment-logs/outer-replay-11/main`。生产入口封存后不得重启。表格中的路径、数组和引用按 JSON 解析。键、ID、摘要不用浮点存储。

## 最小数据接口

[panel.npz](results/panel.npz) 只含两名敌人两折全叶完整的世界，无 pickle。`loss` 为整数净损失，`dead` 为 0/1。轴依次为世界、精英或 Boss、A 或 B、发现键号、路径。`world` 是数值升序的十进制字符串，`history` 是整数路径号。每组三张牌按原展示索引 0、1、2，跳过为 3。路径号为 16a+4b+c。相同构筑的多条路径不合并。

```python
import numpy as np
from pathlib import Path
root = Path("experiments/outer-replay-11/results")
with np.load(root / "panel.npz", allow_pickle=False) as p:
    assert p["loss"].shape == (len(p["world"]), 2, 2, 8, 64)
    f = p["loss"][0, 0, 0].mean(axis=0).reshape(4, 4, 4)
    q = f.mean(axis=(1, 2)) - f.mean()
    assert q.sum() == 0
    print(p["world"][0], q, p["history"][0])
```

上例取第一个世界、精英、A 折、第一组的中心化标签。每个动作平均 16 种搭配、各 8 键。`q` 越低越好。模型每次只接收终点公开构筑与一个敌人，不把历史选择、真实种子、键、结果、其他未见奖励接入输入。将 q 用作额外监督时，64 格和 12 个 q 分别在题内平均，避免重复计权。

## 从一行追到完整证明

1. 由 [assignments.csv](results/assignments.csv) 找到 `seed, id, enemy` 与两种单次设计编号，在 [held.json.gz](results/held.json.gz) 查 `roots.db[id].start` 和 `menus`。每项保留展示、历史入库、真实副本的入库版本、升级、附魔和动作号。`lock.prediction.trees[id]` 按深度及字典序排列，索引 20 至 83 对应 64 条路径。
2. [labels.csv](results/labels.csv) 记录每个折、敌人、菜单和动作的 Q、中心化 q、跳过对照。`observations-A.json.gz` 和 `observations-B.json.gz` 逐战存储原始标签和证明引用。`blocks[].key` 为窗口、敌人和分组。3 表示全叶，2 表示另测的真实一二层前缀。`audit.ok` 为假时整组隔离。
3. 在每个分组的 `shards` 中用 `task.moves[row.a]` 还原路径，`row.k` 为本折键位，`row.key, actor, start, end, net, won, cache, proof` 可关联引擎、策略、终局与独立证明。`payload`、`receipt` 含相对资产路径、字节与哈希。跨折相同键位使用不同输入。
4. [choose-A.json.gz](results/choose-A.json.gz) 和 [choose-B.json.gz](results/choose-B.json.gz) 只绑定各自折。`decisions[].picks` 按设计逐个存 `index`、最优集合大小、均分路径分布，以及适用时的未覆盖标志。`labels` 保存 64 格 F、加法部分、残差和中心化标签。`top` 的正式案例只使用 A。`L8`、`R8` 默认遍历 576 个设计，`M2` 遍历 28 个键对，`_one` 为事前锁定的单次采样。`M2prefix` 是前两键诊断。

## 结果表

| 表 | 内容 |
| --- | --- |
| [config](results/config.json)、[sources](results/sources.csv)、[coverage](results/coverage.csv)、[未决](results/unresolved.json) | 预注册、预算、来源、窗口资格、真实前缀和双折覆盖。`coverage.json` 保存实际检验顺序与是否通过 |
| [nodes](results/nodes.csv)、[keys](results/keys.csv)、[weights](results/weights.csv)、[inference](results/inference.csv) | 全部节点、键域、旧模型文件与指纹、批推理计时。`selected.csv` 是复用旧推理模块的滚动决策记录，RP11 的 M/X 决策以 `held.lock.prediction.methods` 和 `extra.results` 为准 |
| [fits](results/fits.json.gz)、[ranking](results/ranking.csv)、[rank_summary](results/rank_summary.csv) | 已冻结的轻量训练配置、每步段损失和权重。逐菜单与汇总分别保留六对排序、对跳过方向、平手、首选和兑现。M999-N 的分数和 gap 仅在 H 协议中解释 |
| [paired](results/paired.csv)、[worlds](results/worlds.csv)、[methods](results/methods.csv) | 各方法配对区间、逐来源差和两方向读数、方法自身战损、死亡率、平手与跳过率。`@` 后为单次模型初始化 |
| [mechanisms](results/mechanisms.csv)、[scatter](results/scatter.csv)、[strata](results/strata.csv)、[slopes](results/slopes.csv) | 每题可复现变异和噪声、逐世界散点、幕内分层和斜率。`X_res` 正值表示 X 的独立残差优势 |
| [反转案例](results/reversals.csv)、[opening](results/opening.csv) | A 折入选与 B 折验证，菜单号与选项号从 0 开始。`open-A/B.json.gz` 是按键的牌名级开场观察，不能识别所有实例及后续抽取 |
| [blocks](results/blocks.csv)、[costs](results/costs.csv)、[jobs](results/jobs.csv)、[cost](results/cost.json)、[manifest](results/manifest.json) | 分片组、物理战斗与证明、受管工作器成本和完整性。`pilot.json.gz` 与 PN 全部为工程用途 |

`separate` 为逐敌分别选再按世界平均，`shared` 为两敌等权后共选。`shared_elite / shared_boss` 分别是同一选择面对两敌的验证。`available` 对所有单题完整的世界在其可用敌人内等权。`AtoB` 为 A 选 B 验，`BtoA` 相反。HP 差用对照减候选，`death_pp` 差用候选减对照。`add + res = delta`，`disc_add + disc_res = disc`。`split_gain` 是精确同分均分收益。`agreement_pct` 是两个方向在相同设计下同选路径的频率，固定模型、历史和解析随机没有换折重选，解释时只比较实测方法。`skip_pct` 是三次动作中跳过的平均比例。

## 模块

- `domain11`、`rp_prior11`、`rp_capacity11`、`rp_seal11` 负责身份、容量、电源和回收。
- `rp_roots11`、`rp_plan11`、`rp_locks11`、`rp_fit11` 负责世界预分配、原生菜单、模型及预先锁定。
- `rp_native11`、`rp_pack11`、`rp_entry11` 负责条件生产、独立证明和开场观察。
- `rules11`、`stats11` 和 `rp_discover11` 负责固定算法、统计规则和单折选择。`readout11`、`diagnostics11`、`rp_report11`、`rp_chart11` 负责交叉验收、机制和图表。
- `rp_tests11`、`rp_verify11` 与附包 `rp11_reference` 分别覆盖合成及旧开发测试、完整冷复核、独立主次指标。
