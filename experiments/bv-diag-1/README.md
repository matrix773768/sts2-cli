# BV-DIAG-1 联合诊断

[结果及限制](../../docs/bv-diag-1-results.md) · [长期研究纪要](../../docs/bv-long-term.md) · [原始任务书](handoff/BV-DIAG-1.md) · [原始包说明](handoff/START-HERE.md)

本目录对应基点 `3e03e69f7ac191f80061d060f911012f5536f9d0`。绑定 Ironclad A10、v0.113.0、NoSL、P2、Legacy 和三份 V8 末步 EMA。在条件战斗中沿用 B2-NBC 和原有分派、步数、搜索及药水规则，只有第二幕精英和 Boss 使用 ALL96-26121911。本次目标仅有 Boss。无新自然局，无训练或回流，正式策略冻结。所有路径相对仓库，命令使用本机 Python 3.10 与现有依赖。

## 只读复算

以下第一组仅需实验目录、V8 索引及 Python / NumPy。附件脚本给的是非分层等世界 Boss 校对，主表恢复三敌合格总体权重。

~~~powershell
$b='experiments/bv-diag-1'
python -B -X utf8 $b/handoff/check.py --test
python -B -X utf8 $b/handoff/check.py --index experiments/outer-bv-8/results/boss-index.json.gz
python -B -X utf8 $b/handoff/check.py --boss $b/results/boss-loss.csv
python -B -X utf8 $b/handoff/check.py --growth $b/results/growth-loss.csv
~~~

以下使用完整本机仓库、`orjson` 与原有运行环境。结果存在时复算后进行逐表比对，不重写旧表。`ledger.py` 需要同级 V8-BOSS-1 结果目录和外置库。`archive.py check` 包含外置文件逐件验真。无需加载战斗进程。

~~~powershell
python -B -X utf8 $b/test_diag.py -v
python -B -X utf8 $b/ledger.py
python -B -X utf8 $b/statistics_diag.py
python -B -X utf8 $b/recompute.py
python -B -X utf8 $b/supplement.py
python -B -X utf8 $b/contrast.py
python -B -X utf8 $b/archive.py check
~~~

## 账本与复盘

`W = ../sts2-assets/experiment-logs/bv-diag-1/main`，`U = ../sts2-assets/experiment-logs/outer-bv-8/main`。`results/closed.json` 对应 W 下同名回执，外置索引为 `W/inventory.json.gz`，路径映射到大小与 SHA-256。`handoff` 中的五件原文随包核对，`docs/bv-long-term.md` 另存原字节。

| 位置 | 用法 |
|---|---|
| `results/design.json`、`registration.json`、`keys.json.gz` | 分档算式、预锁抽样法、模型和四个原生程序、既有保留域、按用途分区的搜索种子、战斗键和种子低位别名。未用后缀也保留 |
| `results/population.csv`、`forecasts.gz`、`growth-allocation.gz`、`lock.json` | 排除及层内顺序，匿名号和真实来源对应，三模型及集成预测，首选与供体、两级锁摘要 |
| `W/refs`、`W/public`、`W/frame.gz` | 对应 U 中已复核区块、父回执、公开菜单、前缀及预定顺序。只针对本轮读入的子集建立副本 |
| `W/plans/principal` | `allocation.gz` 为全名单，`first.gz` 先锁首选，`supply.gz` 后抽供体。`B0000.gz` 这类文件含 L/P 各自的真实路径、Boss 前边界与预测。`G0000.gz` 这类文件含每条后缀、逐步分数、卡牌差、原生入口与指纹 |
| `W/work` | `B00`、`G00` 等为正式块。`lock.gz` 按零起序号给出 `[匿名号, 后缀号, 重复号, 格]` 和请求指纹，`0000.gz` 等保留初始状态、动作、战果、内部证明计数和重放指纹，`verified.gz` 绑定独立读者。`replay-*`、`pilot1-*` 分别为倒序和先导 |
| `results/observations.gz` | 封存的配对格，含实际 HP、首可操作 HP、净损、胜负、药耗、旧口径预测、历史结算或供体信息，分母和排除项另列。`*.gz` 为 gzip JSON |
| `results/*-loss.csv`、`*-units.csv`、`*-summary.json.gz` | 附件脚本输入、世界或根级轻表、含区间的分层表。Boss 胜率按百分数，成长表内比例按 0 到 1。区间数组为点估计、下限、上限。`fixed/整数` 按实际 h，`阶段/h整数` 进一步分层，小格只作描述 |
| `results/input-check.json`、`independent.json`、`resources.json` | 冷载与逐步独立读回，参考脚本、独立重算和计量。`W/telemetry` 记录守护样本，`W/native/v1` 为离线编译副本 |

人工追溯时，从 `results/boss-units.csv` 的 `id` 或 `growth-units.csv` 的 `root` 找到单根文件。B 的 `r.arms.L/P.rc.path` 相对 U，`tasks.N_L.q` 等给出指定地图动作及以前的 tape。G 的 `r.rc.path` 是原根，`r.suffix[m].path` 是供体，`pairs[m].A/B.q.rp6` 包含首选和分段动作。恢复请求只需在 q 加入 `seed,key`，取自 B 的 `r.keys[k]` 或 G 的 `r.keys[m][k]`。对照对应块 `lock.gz` 的请求摘要及验证表。不要在封存目录重新启动执行器。

## 已完成的执行顺序

`base.py` 新建单次时钟，`native.py live2 v1` 与 `native.py proof1 v1` 离线构建。`sources.py` 分 pilot、roster、donor 抽取，`registry.py register` 核重及保留，`sample.py` 分 pilot-frame、frame 固定次序。`smoke.py smoke` 后用 `schedule.py pilot1` 测速。`production.py forecast` 先锁档和名单、全部生成入口并锁预测，`production.py confirm` 交替执行和倒序。`physical.py` 将父单战入口绑定至独立副本，第二进程只读动作带。`input_audit.py verify` 在独立进程用冷载模型和附件外的 BV8 参考规则重建选择。

`ledger.py` 从任务锁逐一回连原始结果。`statistics_diag.py` 按根或世界重抽，`recompute.py` 另用成对平方差、分层多项计数及交接包脚本核对。`resources.py` 复计物理派发与成本，`archive.py parent` 逐件复核父封存。`archive.py inventory / seal / check` 对应外置清单、终结回执和只读验真。含计时门禁的生产命令只描述当时的执行，原时钟不会续期。
