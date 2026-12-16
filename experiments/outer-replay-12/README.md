# OUTER-REPLAY-12 v3

[联合任务书原文](../../docs/outer-replay-12-contract-v3.md) · [研究设计](../../docs/outer-replay-12-architecture.md) · [实验结论](../../docs/outer-replay-12-results.md) · [精简记录](../../docs/storage-1a-results.md)

本目录对应一次已限定分区、剂量与决策规则的 L 档研究。正式策略没有引用此处的训练输出。`reference/` 保留交接包中的三份附件，旧表按原字节保存。两份外部脚本只用于历史谱系复算与预算、损失自检。

## 只读复核

在仓库根运行。默认复核和独立统计只需 Python 与 NumPy。默认复核按结果清单逐文件重算、核对锁定代码、选择步骤与全部主表世界。单独的 `reference12.py` 不导入采集、训练和报告模块。

```powershell
$e = 'experiments/outer-replay-12'
python -B "$e/reference12.py"
python -B "$e/rp_verify12.py"
```

下面的本机模式还需要原运行环境、旧权重和同级资产目录。`--local` 重新核对分区、供体归属、预抽样、条件键与动作、确认收据、训练次数和选点，冷载选中与恢复权重，以替换输入重算模型输出。`--deep` 核对封印、源码、本轮私有目录的完整文件集合、长度和逐文件 SHA-256。后一项不执行原生战斗。确认哈希应与报告另存的关闭摘要相符。不要给 Python 加 `-O`。

```powershell
$py = '../rep3e-build/venv/Scripts/python.exe'
& $py -B "$e/rp_verify12.py" --local
& $py -B "$e/rp_verify12.py" --deep
python -B tools/storage_1a_verify.py
```

## 轻量证据索引

以下均在 [results](results/) 内。CSV 为 UTF-8，结构化列表或对象为单元格内的 JSON。后缀 `.json.gz` 表示单个 gzip 压缩的 JSON 文档。世界编号是配对和重抽单位。

| 问题 | 文件 | 解读 |
|---|---|---|
| 规则和历史 | `frozen.json`、`history.csv`、`inventory_labels.csv` | 预锁参数、工程专用池、旧轨迹核验、旧阶段标签库存。历史命中与满足本轮全协议复用分开计数 |
| 可恢复性 | `historical_recovery.csv`、`historical_lines.json.gz`、`recovered_capacity.json`、`recovered_cards.csv`、`recovered_pairs.json.gz` | 整个入选历史 H 档案的独立补查。`previously` 是训练锁定与先导时已测的并集 |
| 来源 | `source_worlds.csv`、`source_details.json.gz`、`exploration.csv`、`exploration.json` | 自然、H、H-hot 的分母、真实前缀、进化与配对差 |
| 选样 | `membership.json.gz`、`composition.csv`、`coverage.json`、`lineages.csv` | 实际用于训练及开发的题目、频数和分层。Mix-Abs 完全复用 Mix-Card。`eligible-old` 是抽样时的候选集 |
| 支持度 | `cards.csv`、`pairs.json.gz`、`intersections.json`、`exposure.json.gz` | `offer` 指可拿到，`take` 指原轨迹拿到，`deck` 指领取前持有。组合不把同一菜单互斥选项当成同持有 |
| 训练 | `models.csv`、`curves.csv`、`learning.png`、`dev_noise.csv`、`noise.json` | 权重摘要、每个检查点、共同键和独立键的差值方差估计 |
| 主表 | `denominators.csv`、`questions.json.gz`、`panel.npz`、`primary.json`、`paired_worlds.csv`、`effects.csv`、`effects.png` | 未抵达与技术未决分列。正差表示候选省 HP，死亡差为候选减对照的百分点。只有第一项有确认判据 |
| 诊断 | `actions.csv`、`sensitivity.csv`、`boss.csv`、`boss_transitions.csv`、`boss_summary.json` | 时点、改选、极端世界、输入交集、同一 Boss 早晚迁移 |
| 来源对账 | `balance.csv`、`origin_ledger.csv`、`removed.csv`、`accounting.json`、`information.csv` | 共同支持、逐开局状态和故障、技术退出与配平裁剪、共享标签节省、保留的全死和三牌同分数 |
| 追加描述 | `ordering.csv`、`changes.csv`、`changed_cases.json.gz`、`attribution.csv`、`posthoc.csv` | 原始主表权重下的牌间排序、改选贡献、逐项案例及分幕分敌归因。没有据此修改任何选择 |
| 三菜单 | `transfer.csv`、`transfer_choices.json.gz`、`transfer_worlds.csv` | 路径编号为 `16a+4b+c`。M8、X8 由相反折选择 |
| 验证和成本 | `audit.json`、`technical.json`、`battles.csv`、`jobs.csv`、`cost.json`、`meters.csv`、`peaks.csv`、`manifest.json` | 拒绝分片仅计资源。峰值是采样时所见累计分配，短任务可能没有单独的磁盘样点 |

### 独立主表数据布局

`panel.npz` 可用 `numpy.load(..., allow_pickle=False)` 读出。`predicted` 的轴为菜单、方法、初始化、敌人、行动。`net` 和 `dead` 的轴为菜单、折、敌人、行动、键。折顺序 A/B，敌人顺序精英/Boss，行动顺序为展示的 0、1、2 和跳过 3。`assigned` 是交替分幕的全部预锁世界，`world` 和 `slot` 将菜单映射到世界和早晚时点。技术缺失用 NaN 表示。`selection` 保存跨敌人共同选择，方法顺序见 `models`。`#0/1/2` 分别对应 91061、92317、93871，`-separate` 表示两敌分别选，`-ensemble` 表示先平均三份初始化的预测。

### 追溯到原始战斗

本机证据根为 `../sts2-assets/experiment-logs/outer-replay-12/night-v3/`。`design/` 存放世界、历史域、规则、训练配额、未评分问题，以及分阶段问题、键、父摘要。`origins/`、`study/`、`nodes/`、`library/`、`archive-check/` 保存世界、档案、前缀与领取核验。`model/` 有标签成员、半程和末步模型及优化器、选中权重、预测封印。`batches/<阶段>.json.gz` 的 `refs` 与锁定任务按序对齐，指向 `samples/` 内的原子收据，再按 `payload` 读取原始采集与 FULL 证明。`.missing` 指向失败证据。`second/` 为第二读出，`tasks/` 和 `meters/` 保留工作器与卷采样。

`check12.py` 以独立实现读取原始收据并重建关键字段。`rp_second12.py` 在首次封存前把读出的标签与原审计对账。`rp_report12.py` 同时核对第二读出与正式明细。`rp_cross12.py` 复核来源及冷预测。生产脚本仅作实现记录，`closed.json` 覆盖关闭前的清单，禁止在此目录重启调度、重做旧清理或回写历史。
