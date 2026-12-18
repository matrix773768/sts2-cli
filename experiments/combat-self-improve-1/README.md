# COMBAT-SELF-IMPROVE-1

这份目录只记录一次战斗价值网络的闭环实验。正式策略及既有父资产维持冻结。本轮以 [原始任务书](COMBAT-SELF-IMPROVE-1.md)、[实测锁档](results/lock.json) 和 [结果报告](../../docs/combat-self-improve-1-results.md) 为准。交接包中的 START-HERE.md、主文、预算脚本、模板及 SHA256SUMS 均按原始字节保存。

## 复算与审计

从仓库根目录运行以下命令。第一条仅需 Python 和 NumPy，后两条需要本机只读研究资产和项目环境。

```powershell
python -B experiments/combat-self-improve-1/recompute_si.py
python -B experiments/combat-self-improve-1/seal_si.py --verify
python -B experiments/combat-explore-1/seal.py --verify
```

`recompute_si.py` 根据匿名入口表、两幕开局表和锁档重算全部房间、各训练种子、均衡差、配对区间、逐代曲线及整局翻转。匿名编号在各面板中按原始祖先数值升序独立编码。`anon.json.gz` 和 `dev-anon.json.gz` 各自保留同一开局跨房、跨模型的关联，不含原始种子。`whole.csv` 是独立的两幕面板。`paired.csv` 和 `scores.json` 中差值均为前者减后者。`S-F-Sm-Fm` 表示末代差减中点差。`common` 只保留全版本。U 为首代共享版，m 指第 5 代，W 是 26121803-W40-TD。`win` 以比例计，`cost` 为新增死亡带来的带符号 HP，`gain` 为救回的 HP，`both` 为同胜贡献。`low` 表示行动前观察到当前 HP 至多为战前最大 HP 的四分之一。`strata.csv` 的血量层从低到高，边界归入左侧。`first` 比较首次执行动作索引，`tape` 比较完整原生动作序列。

## 数据路径与恢复

重资产根为同级 `../sts2-assets/experiment-logs/combat-self-improve-1/main/`。`archive.json` 连接轻表、代码、文档与重资产终封。`manifest.json` 指向 `inventory.json.gz`，按相对路径记录文件大小和摘要。任务的原子收据、控制日志、错误尝试和 Job 记录一并保留。在重资产根下可以按以下顺序审查。

1. `ids.json.gz` 及 `frame.json.gz` 分别给出独立域保留号与战前盲排。`main/gNN/roots.json` 绑定当代入口，`before.json` 绑定生产版本，`raw/` 保存实际轨迹。`certified.json` 中的证明表绑定逐场原件，包括未决。只从 FULL 行生成有监督的 C。未决行的可训练 C 计为零，终局和胜负保持缺失。训练祖先在每代内唯一，所以均匀选有 C 的祖先后，该祖先只有一场可选战斗。
2. `learning.json` 绑定本代编码、来源与学习剂量。`learn.json` 按执行顺序引用各块的 `block.json`、`a.npz` 和 `v.pt`。后者包含参数、优化器、步数、CPU/CUDA RNG 及 PCG64 采样器。`learn_si.hydrate` 严格恢复并检查摘要。`gradient.json` 在独立进程重建输入，逐块核对索引、TD、更新及 CPU 原生前向。第 2 代还从 W 不间断重算首代并核对跨代断点。批次以每房 40/20/20 抽取 natural、persistent、open。第 1 代共享训练快照，F/S 之后只读自己的上一代训练状态。
3. `dev/gNN/` 保存每代的开发确认。`freeze.json` 在最后一代之后、确认开局之前冻结 11 版。`confirm/` 内的 `verified.json.gz`、`test.json`、`audit.json.gz`、`reverse.json` 分别对应供体复核、名册、逐战复核与倒序重放。`whole/verified.json.gz` 记录接管前配对、真实战斗与整局复核。
4. `si.py` 为 Windows Job 守护入口。`night_si.py` 只供未封存、原基点、原截止内的中断恢复。按已有收据跳过完成阶段，新进程重启未完成的原身份任务，不改锁档。第 8 代入口 19476 另用 `rp_boundary_si.py` 在原批次上复核真实死亡时未执行的队尾，随后按原控制器继续。关闭后只可校验，本轮不会重新开工。

## 轻表口径

- `production.csv` 按真实生产者记录，`generations.csv` 按代列实付与逻辑用量。`jobs.csv` 含失败和重试，核时包含相应受控进程树。作业时长不等于含工程、等待和封存的总墙钟。
- `blocks.csv` 每行一个实付 256 步块，`dev_p0` 是块所在代末对历史 P0 真实行为分布的均衡 RMSE。`samples.csv` 和 `strict.csv` 按链、代次、房间和来源列示，all 表示小计，不能再次累加。逻辑用量包含首代分叉和固定 W 的跨种子共享。`rate` 是抽样量除可用 C，重复次数分位数含未抽到的 C，`largest` 为该层单祖先最大抽样占比。
- `strict.csv` 仅消耗和格挡按 CE1 严格证据归类。offered、played、strict 记录符合条件的入口及其全部 C，post 只计严格生效后有后续 C 的入口和后续 C，按战斗内位置去重。核时率分母是同层通过证明的生产及冷证进程所计 CPU。其他机制仅留卡牌尝试，效果未知。与实付成本对照请使用 `cost.json`，避免重复计算共享生产。
- `exceptions.json` 按原始分配列未决，错误细节保留在对应代的 `faults/`。`review.json` 给出各面板的实际内外层调用、原生证明、权重、隔离与恢复核对。所有权重仅具研究身份。
