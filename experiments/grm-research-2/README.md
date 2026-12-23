# GRM-RESEARCH-2 复算与恢复

[一页结论](../../docs/grm-research-2/REPORT.md) · [研究日志](../../docs/grm-research-2/LOG.md) · [独立复核和资源](../../docs/grm-research-2/AUDIT.md) · [任务原文](../../docs/grm-research-2/handoff/START-HERE.md)

## 只读复核

从 `sts2-rep` 根目录运行，或将轻量包解到空目录后，从包含 `docs` 与 `experiments` 的目录运行。以下入口都只读。使用 Python 3.10 或更新版本，并保持断言开启。本机为 Python 3.10.11。不要使用 `-O`。脚本逐字节检查清单，大表为 UTF-8 BOM 的 CSV，超过 85,000 字节的表使用 gzip 无损压缩。独立脚本会自行选择读取方式。

```powershell
python -B -X utf8 experiments/grm-research-2/recount2.py
python -B -X utf8 experiments/grm-research-2/evidence2.py
python -B -X utf8 experiments/grm-research-2/reconcile2.py --test
python -B -X utf8 experiments/grm-research-2/proofread2.py
python -B -X utf8 experiments/grm-research-2/case928.py 0
```

- [recount2.py](recount2.py) 只用标准库。检查所有轻量文件、冻结内容、分配顺序与开局唯一性，按四个指标复算两臂、救回、丢胜和极端未决界，用整数计算准确二项尾概率。默认两幕已知 11,258 对，救回 583、丢胜 525、净 +58，双侧 p 约 0.0867773。
- [evidence2.py](evidence2.py) 从逐世界表重算战栗单点效果、两批匹配差值、三路归因、固定构筑首张与重复差、30 对的 Holm 校正和案例胜数。唯一通过双向校正的四键发现案例为 928。
- [reconcile2.py](reconcile2.py) 重核共轨规则、改选切面、抵达与过关的算术关系、物理账与条件账。`--test` 加入四个内存负例，不写入磁盘。可加 `--interval`，以本机 NumPy 2.2.6 重建 30,000 次冻结重采样。主区间按概率为 [−0.000710606, 0.011014390]。
- [proofread2.py](proofread2.py) 逐个验证 26 个带独立校验文件的登记、作业起止、冷载评分回执和外置关闭引用。轻量目录无需训练环境。
- [case928.py](case928.py) 显示两个世界、完整原始牌组、遗物、菜单和两组 128 键结果，重建图并逐字节比对。可不传索引，或将 `0` 换成 0 至 127 的任意整数，查战斗文件中以零开始的行号、条件身份、战后 HP 和胜负。只在同一世界同一批里按索引配对。`~` 表示跳过。

## 本机外置复核

项目上层目录为 `C:\Users\31830\Documents\ChatGPT\Slay the Spire 2 AI`。轻量文件在 `sts2-rep`，只读证据在并列的 `sts2-assets/experiment-logs/grm-research-2/run01`。移动后保留这两个目录的相对结构。无需复制历史资产即可使用上述轻量命令。若要读回原始轨迹与证明，还需完整的本轮外置目录。在仓库根运行以下两项。

```powershell
python -B -X utf8 experiments/grm-research-2/recount2.py --heavy
python -B -X utf8 experiments/grm-research-2/proofread2.py --heavy
```

第一项重新计算外置 52,593 个文件的 SHA-256。第二项把最终 11,264 个开局的两份原始回执、轨迹身份、所有已用条件键、战斗证明和轻量结果逐项对接。这两项均不运行游戏。先后执行，以覆盖完整字节链和统计语义。

| 复查目的 | 入口 |
|---|---|
| 任务、假设和登记 | [原文清单](../../docs/grm-research-2/handoff/SHA256SUMS)、[开工假设](../../docs/grm-research-2/FIRST.md)、[预留](../../docs/grm-research-2/streams.json)、[冻结](../../docs/grm-research-2/confirm.json) |
| 历史预测与修正 | [历史重算](menus2.py)、[入场提取](boss2.py)、[逻辑回归](slope2.py)、[独立数值检查](numeric2.py)、[候选参数](../../docs/grm-research-2/card.json) |
| 成对干预与后续归因 | [匹配](copy2.py)、[单点续跑](branch2.py)、[复查](replica2.py)、[分差调整](what2.py)、[三路分解](credit2.py)、[事件复读](witness2.py) |
| 条件任务 | [四键](random2.py)、[换键复查](reversal2.py)、[固定奖励](stack3.py)、[条件验证](rproof2.py)、[独立检查](sanity2.py)、[案例导出](casebook2.py) |
| 自然对局与差异 | [剂量](freeze2.py)、[选择](choice2.py)、[两个打分实现](extra2.py)、[原生运行](trial2.py)、[分块回执](shared2.py)、[独立统计](audit2.py)、[原生输入冷载](mirror2.py) |
| 退出与封存 | [物理账](cost2.py)、[封存代码](archive2.py)、[关闭记录](../../docs/grm-research-2/closed.json)、[轻量清单](../../docs/grm-research-2/MANIFEST.json)、[轻量封印](../../docs/grm-research-2/SEAL.json) |

### 从一局定位到证明

1. 在 `docs/grm-research-2/tables/worlds-confirm.csv.gz` 中按 `seed` 找行。左侧 L 为正式，表中的 C 为候选，轨迹文件中的候选臂名为 R。`?` 表示该里程碑不可判定。`changed` 是实际分歧次数，`first` 是首次偏离的动作步。正式与候选哈希相同表示共用已验证的轨迹。原生失败没有可比较的路径。
2. 以源行的零起位置整除 96，在外置 `accepted/confirm/NNNN.gz` 中找本批 `refs` 和 `reads` 的相邻两项。`refs` 下标 2 给出本轮相对路径，3 给出 SHA-256。终验不引用历史轨迹。历史开发引用的 `training/` 路径以 `sts2-assets/experiment-logs/outer-bv-8/main` 为根。`receipt/confirm/NNNN.gz` 固定另一份从原始结算记录重算的结果。原生异常定位到 `technical/race/confirm`，另见 [unresolved](../../docs/grm-research-2/tables/unresolved.csv)。
3. 条件侧 `tasks`、`pre`、`fights`、`proof` 下的 `random`、`retest` 和 `stack` 按同一批次号对接。`case928.json` 已给出四套精确引用。`fights` 保存实际动作带，`proof` 保存独立复演回执。原始自然结局与当场打 Boss 的结局保持分开。
4. 本轮输入包 SHA-256 为 `e88e879c5f8c94993776acf863c5c9244d0e25d92255eb377bfaeb8331530312`。包中四份材料及原校验文件按字节保存。外置 `closed.json` 摘要为 `d16b0be05755a74e9ea782cd9ed99d5b2ae606b1e71b986866c4bd8732f10c2c`。轻量清单覆盖两个项目子目录的有效载荷，不自引清单与封印。轻量压缩包及校验文件位于项目上层 `GRM-RESEARCH-2` 目录，仅在本机保留。

## 恢复边界

这是已关闭的研究批次，无待续跑任务。`base2.py` 写入保护、`closed.json` 和 `SEAL.json` 保持原样。缺失文件时从本地轻量包或对应的只读外置备份恢复到新的核对目录，先对照清单，未通过的块标记不可用。轻量结果不能反推出原始战斗或替代完整 FULL 证明。

其余生产程序保留本次实际运行的 Windows 工作布局和断点逻辑，依赖当时的工作目录、未压缩中间表、仓库基点、原生构建、已有训练区、PyTorch、orjson、NumPy 和本机工具链。原始 `jobs.jsonl` 保存参数和顺序，`progress.jsonl` 保存分块进度。生产程序不会作为仓库内的复算命令直接续跑。确需独立再研究时另建目录和身份，在新的授权下继承 `pool.gz` 的全部预留开局、条件键及低位别名排除链，包括未使用的尾段。不得把本次揭晓的世界、派生分支或条件键当作下次未见样本。正式策略未更新，BV9 保持停靠。
