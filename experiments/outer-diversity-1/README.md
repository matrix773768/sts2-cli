# OUTER-DIVERSITY-1 构筑池使用说明

[长期设计](../../docs/sts2-experience-framework.md) · [任务原文](OUTER-DIVERSITY-1.md) · [交接要求](START-HERE.md) · [结果及限制](../../docs/outer-diversity-1-results.md)

本轮已关闭。使用本机同级 `../sts2-assets/experiment-logs/outer-diversity-1/main/`，只读使用以下命令。Git 内只有源码、说明、摘要、少量示例和证据索引。需要保留同级资产、已锁定的 Windows 原生读回程序和原实验 Python 环境（3.10.11，包含 NumPy、orjson 及仓库的采集依赖）。不要用 `-O`。仅有仓库时可直接查阅 [筛选示例](results/examples.csv) 和 [恢复样本](results/examples.json.gz)。

## 抽样和恢复

在仓库根目录用 PowerShell 运行。以下命令均不会推进战斗。

```powershell
$d = 'experiments/outer-diversity-1'
python -B $d/sample.py --act 2 --floor 30 --mechanism exhaust --pair BurningPact DarkEmbraceCard --native --limit 1
python -B $d/sample.py --act 1 --floor 7 --size 13 20 --up 0 4 --smith 0 1 --arm plain --pool all --limit 2
python -B $d/sample.py --act 1 --floor 7 --donor 1499ca584dfd5195 --trace
python -B $d/sample.py --act 2 --floor 30 --pool all --arm open --group 14644 --native --trace
python -B $d/sample.py --act 2 --floor 30 --pool all --arm persistent --card Anger --limit 0
```

- 每行一个 JSON。首行为命中数、抽取数及目录摘要。后续每行恢复一条，按输出的 `group`、`arm`、`floor` 和 `act` 加 `--pool all` 精确重取。默认 `--seed 26121853`、`--limit 1`，抽取不放回。`--limit 0` 只计数。第一例应有 286 条命中。
- 默认 `--pool main` 从每组事先选定的一条取样。`all` 保留四路相关记录，不会自动按牌组哈希去重。`--arm` 限定 plain、iid、persistent 或 open。`--donor` 搜索截至该楼层已使用的历史来源短标识。不同组可共享来源。
- 楼层指该层机会处理后，有操作才有记录。第一幕默认 16，第二幕默认 30。`--up` 是已升级牌数，`--smith` 只计营火升级，范围含端点。`--pair` 要求两个不同 ID。`--mechanism` 要求供给与利用名单各有一张且 ID 不同，可用 strength、exhaust、self_loss、draw_energy、block、vulnerable。多个筛选条件取交集。
- `--native` 仅适用于 15、30 层。返回的 `synthetic_fixture` 是合成房间前的静态装载验收。`actual_context` 和 `natural_reachability` 均为空。16 层含第一幕末的额外奖励，拒绝倒填到战前。`--include-uncertain` 只允许诊断价格有歧义的账本，不能绕过原生入口筛选。2950 组第 15 层可用，第 30 层隔离。
- `deck` 每行依次为实例号、目录编号、原生 ID、升级等级、附魔、当前费用、基础费用和 X 费标记。目录编号须与本版 `bank.json` 绑定。`--trace` 额外返回截至选定楼层的菜单和操作，`kind` 为 0 卡奖、1 商店、2 营火。营火选项按当时牌组重建。`transaction` 依次为零基选项（−1 放弃）、合法位掩码、补给前余额、扣款、结余、实例变动。`source_step` 和 `donor` 定位历史首屏，`part`、`row` 定位导出记录。

## 只读复核

```powershell
python -B $d/seal.py --verify
python -B $d/checked_counts.py
python -B $d/rp_review.py --all
```

第一条检查源码、表格、封存、上游固定身份及全资产字节清单。第二条由原商店来源坐标重新判定隔离起点并对可用构筑计数。第三条在新进程中逐步复算有效账本、抽样索引、去重和原生读回，对照 [独立复核](results/review.json)，只读且较慢。禁止重启生产。若入口程序缺失，应报告缺失，保留已验证账本。

## 数据依赖和版本

[清单](results/manifest.json) 的路径相对同级 `sts2-assets`。从 [封存](results/archive.json) 固定的 `closed.json` 和 `inventory.json.gz` 验证，再查 `ledger`。

| 文件或脚本 | 用途 |
|---|---|
| `reference.zip`、[交接校验](results/handoff.json) | 未改动的离线原型、交接文件、两份 SHA-256 清单。原型没有混入本机池 |
| `sources.json`、`source/`、`sourcecheck.json` | 125 份 fresh/train 公开记录导出及回查。原始引用回到 OUTER-EXPLORE-0 的 tapes |
| `bank.json`、`bank.ndjson`、`lists.json.gz` | 原生目录、经验先验、标签、按层按类型分组的菜单与字节偏移。使用时叠加 `pricing.json` 修订 |
| `main-lock.json`、`main.json`、`main-test.json` | 参数、初版分片与初验，仅限审计 |
| **`pool.json`**、`revised/`、`pricing.json` | 当前有效版。复用未变分片，修订和隔离的坐标见 [更正](results/amendment.csv) 与 [隔离](results/uncertain.csv) |
| `index.json`、`index.npz`、`balanced/` | 有效版引用、前缀列、主池映射和互不重用供体的子集。每组四行按 plain、iid、persistent、open 排列 |
| `build/ready.json`、`build/readback.json` | 原生 v0.113.0 实例映射及从 RunState 反读的程序定位。`rp_readback.py` 在隔离源码副本组合 `gate.rs` 和 `extract.rs` |
| `metrics.json`、`equal_size.json`、[卡对](results/pairs.json.gz) | 全量统计、同规模对照的组号和卡对支持数。`_separate` 列限 530 组，历史列为不同历史来源计数 |
| `tasks/`、[任务记录](results/jobs.csv) | Windows Job 的命令、版本摘要、资源样本、失败和重试。每 512 组原子落盘，封存阻止续写 |

所有合成记录仅供研究，不能合并进自然验证集。未来按来源切分时应先隔离供体、重新估计先验，再抽机会。只按构筑哈希或合成组号切分无法消除来源重用。
