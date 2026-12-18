# COMBAT-TRAIN-1

- [原始任务书](../../docs/combat-train-1-contract.md) 和 [执行设计](../../docs/combat-train-1-design.md)
- [结果与限制](../../docs/combat-train-1-results.md) 和 [封存索引](results/archive.json)
- [可移植逐入口表](results/paired.csv)、[配对统计](results/contrasts.csv) 和 [12 条开发曲线](results/curves.svg)

## 不带重资产的主结果复算

在仓库根运行。只需 Python 3 和 NumPy。该脚本从逐入口终局读数新算 HP、胜率差、两个区间并核对报告，既不启动游戏也不加载权重。

```powershell
$t = 'experiments/combat-train-1'
python -B "$t/recheck.py"
```

`paired.csv` 以匿名祖先序号和房型标识入口。具有相同序号的两行必须同时重抽。各列的前缀为 P0 或训练种子、宽度和目标。`Y` 是胜利后生命或死亡的零，`potions` 是主动饮用次数，`fairy`、`lizard` 为单列的复活消耗。仅本轮完整共同集适用 `Y > 0` 等价于获胜的读法。

## 本机证据核验

本轮使用 Git 根旁的 `../sts2-assets/experiment-logs/combat-train-1/main/`。槽位现已封存。需保留 DATA-1、TD-1、ACT2 原父链、原生程序、资产目录布局、原代码版本和 Python 依赖，保持断言开启。下列命令只读核验。

```powershell
$t = 'experiments/combat-train-1'
python -B "$t/reference/ct1_returns.py"
python -B "$t/reference/check_ct1.py" experiments/combat-td-1/targets.py
python -B "$t/seal.py" --deep
```

`archive.json` 钉住程序、原件、说明、轻量结果和 `closed.json`，后者钉住 `inventory.json.gz`。总报告、索引自身和 Git 元数据不参与循环引用。`--deep` 重扫文件集和字节，核对旧库身份、锁表、父引用、全部块和 Job。`--seal` 是一次性关闭入口。

| 本机相对路径 | 含义 |
|---|---|
| `start.json`、`domains.json.gz`、`locked.json` | 统一时钟、域登记、第一次冻结 |
| `maps.npz`、`sequence.npz`、`draw/`、`raw-proof.json` | 行号映射、LR 与三个抽样次序、原始核对 |
| `pilot/` | 两条 GPU 路径、扩宽起点、同权重复和先导 FULL |
| `train/<训练名>/<五位步数>/block.json` | 唯一块收据，指向该块的状态和重建证据 |
| `trained.json`、`cold.json`、`frozen.json.gz` | 1,536 个块、入选与末步权重、入口和执行顺序锁 |
| `confirmation/donors/`、`eligible.json.gz`、`examined/` | 原始供体、可恢复资格和独立核对 |
| `confirmation/battles/`、`played.json`、`repeat/` | 逐入口 13 版本原生战斗、动作、内外 FULL 和逆序重放 |
| `ledger.json.gz`、`proof.json.gz` | 两套独立逐场读数 |
| `managed/tasks/`、`meter-*.jsonl` | 每次 Job 的命令、代码指纹、退出、失败和资源记录 |

## 生产与断点命令记录

以下是本轮运行时的命令。供核对与还原流程，封存后入口拒绝重启。它们依赖本次在开工时记录的 `start.json`，以及持续运行的 `rp_monitor`，不能重置时钟或复用已关闭域。监控与任务分别在独立终端，首次登记、抽样与选档仅执行一次。正式阶段的 `rp_fit` 和 `rp_collect` 当时并发运行。

```powershell
$t = 'experiments/combat-train-1'
$gpu = '../rep3e-build/venv/Scripts/python.exe'
python -B "$t/session.py" rp_monitor
python -B "$t/session.py" rp_domains
python -B "$t/session.py" rp_pack
python -B "$t/session.py" rp_input
python -B "$t/session.py" rp_collect pilot 64 6
& $gpu -B "$t/session.py" rp_pilot
& $gpu -B "$t/session.py" rp_fast
& $gpu -B "$t/session.py" rp_draw
python -B "$t/session.py" rp_native 16 8
python -B "$t/session.py" rp_gate
& $gpu -B "$t/session.py" rp_lock
& $gpu -B "$t/session.py" rp_fit
python -B "$t/session.py" rp_collect confirmation 2048 6
python -B "$t/session.py" rp_eligibility
python -B "$t/session.py" rp_donors
& $gpu -B "$t/session.py" rp_cold
python -B "$t/session.py" rp_play
python -B "$t/session.py" rp_report
python -B "$t/session.py" rp_menu
python -B "$t/session.py" rp_charts
python -B "$t/session.py" rp_stats
python -B "$t/session.py" rp_prove
python -B "$t/session.py" rp_replay
python -B "$t/session.py" rp_validate
python -B "$t/session.py" rp_export
```

未封存且预算内若中断，只在对应 Job 归零、阶段总收据尚未发布时，以原参数重发 `rp_fit`、`rp_collect confirmation 2048 6` 或 `rp_play`。训练逐块核对链、权重和证据，载入最近完整状态的模型、AdamW、CPU/CUDA RNG，并按同一抽样表的下一行继续。没有最终块收据的中间文件不构成完成证据。采集和续战复用已完整发布的同身份文件，剩余项保持原始键、前缀、模型、顺序。校验冲突须停下调查。恢复不扩充样本。工程 `rp_pretest` 只在先导复读器上运行。

最终冷载按 `choices.json` 中的相对资产引用及 SHA 读取 `weights`，模型宽度由 `width` 指定。不得把 W160 塞入默认 W40。`arena.py` 保留 Lane 已捕获的模型实例，替换其子模块并严格加载。`rp_prove.py` 从证明重新读终局，`rp_validate.py` 通过祖先数组直接求和。封存前让独立监控收到本轮 `managed/finish-watch.json`，核验退出后才执行一次 `python -B "$t/seal.py" --seal`。
