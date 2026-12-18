# COMBAT-DIVERSITY-1

本地研究封存。见[任务书原文](COMBAT-DIVERSITY-1.md)和[结果报告](../../docs/combat-diversity-1-results.md)。所有统计限于训练域。策略、权重、局外路线、确认库及正式训练库均保持原状。

## 只读恢复

在本提交的仓库根，用本机原 Python 3.10 环境、相邻的 `../sts2-assets` 和已核验父库。保留断言，使用 `-B` 禁止写字节码。没有外置资产时可直接读取 `results` 下各表，但无法完成原生验证。

```powershell
$d = 'experiments/combat-diversity-1'
python -B "$d/seal.py" --verify
$case = (Get-Content "$d/results/cases.json" -Raw -Encoding utf8 | ConvertFrom-Json | Where-Object { $_.label -eq 'block_hit' }).id
python -B "$d/review.py" $case --replay
python -B "$d/review.py" $case --C 0
```

`review.py` 只对已通过独立证明的入口工作。`--replay` 用事件观察器重放原动作带，校验完整事件哈希，对临时请求使用系统临时目录。省略该参数只读已存的结果。`--root N` 输出动作 N 对应的实际搜索菜单，N 必须是搜索根。`--C K` 读出第 K 个真实边界和永久牌组。动作、抽牌前边界和事件下标均从 0 起，开场记为动作 −1。可从 `cases.json` 选取样本。历史 P0 只用作供体或监听夹具，不能混作本轮 W 轨迹。

## 外置资产定位

运行根为 `../sts2-assets/experiment-logs/combat-diversity-1/main`。所有 `path/bytes/sha256` 引用相对 `../sts2-assets`，用 `cd.load` 先验哈希再解码，避免跳过有效版索引。`results/archive.json` 绑定 `closed.json`、源码、报告、轻表及外置 `inventory.json.gz`。`results/manifest.json` 记录父版本、任务和主要入口。原始程序、构建、失败收据和过程日志保留在本地。

- `start.json` 记录基线、引擎、父封存和模型。`stock.json` 索引 fresh/P0/train 第二幕 Boss 的原始入口、祖先、合法前缀及来源位置。`roster.json` 引用自然和四路合成名册，`maps.json.gz` 保存无放回顺序。`design.json` 与 `lock.json` 共同固定条件、预算和 `schedule.json.gz` 的全部分配。`results/members.csv` 给出筛选面板的匿名键、牌组哈希与双方 ID。
- `main/issued` 保存各批已发键。`main/worlds.json` 是首次暂停位置，`dispatch.json` 汇总首次发放的全部记录。`effective.json` 在不改原收据的情况下引用已核实的开场误拒修正。入口索引 i 对应 `main/verified.json` 的第 i 整除 24 片及片内 i 模 24 行。每行反向绑定不可变原始战斗与冷验收据。`rp_read.raw` 在验证哈希后采用新观察器确认的开场后缀。
- 单战 `assignment` 可经 `entrance.material` 复原条件。`answer.world` 包含根、动作带、完整菜单、结算和 C 链，`answer.info.b_receipts` 保存条件报价和证明。`trace` 只来自真实动作的独立重放。`evidence.json` 索引时序、单场归因、合法机会、供体与核秒。`features.json.gz` 为实际 W 输入探针，`checks.json.gz` 为独立读回统计，`tables.json` 为分母和损失归类索引。任何未决都不得改记为死亡或作为训练标签。
- `results/battles.json.gz` 和 `events.json.gz` 解压为含 `columns` 与 `rows` 的 JSON，用 `dict(zip(columns,row))` 读行，`unit` 连接表。`A` 与 `B` 为可重叠的面板成员，`key` 是机会组或匿名祖先，`h` 为规范牌组哈希。`packet` 指向实际凭据摘要。`post` 中的序号是本战 C 下标，两种事件并集按场及下标去重。`rates.csv` 的 `k,u,n` 是已证实、未决、已发，`known_rate` 是比例，其余倍率见列名。
- `counts.csv`、`controls.csv`、`flow.csv`、`diagnosis.csv` 按战斗计。`routes.csv` 分卡名等级和物理步，物理步多牌可同时进入多种诊断。`links.csv` 的来源集合不拆作独立收益，`receivers.csv` 按利用牌计场。`ending.csv` 按事件列出无后续 C 的实际战果。`exceptions.csv` 包含修复前收据。`pairs.csv` 为整组重抽，`overlap.json` 保存供体互斥子集。`jobs.csv` 是核时总账，不能把 A 与 B 各列核时相加。

## 本次生产命令备查

下列为本次运行记录。时钟、基点和封存互锁只适用于该次运行。已经封存后仅使用上面的只读命令。新研究需要独立运行根、自己的时钟和授权，不能重新打开本轮或父任务。原始编译与读取在独立 Job 中交错，清单按依赖列出。

```powershell
$d = 'experiments/combat-diversity-1'
python -B experiments/outer-diversity-1/seal.py --verify
python -B "$d/cd.py" rp_stock
python -B "$d/cd.py" rp_roster
python -B "$d/cd.py" rp_compile
python -B "$d/cd.py" rp_watch
python -B "$d/cd.py" rp_freeze
python -B "$d/cd.py" rp_preflight
python -B "$d/cd.py" rp_fight pilot
python -B "$d/cd.py" rp_watch v2
python -B "$d/cd.py" rp_fixtures
python -B "$d/cd.py" rp_lock
python -B "$d/cd.py" rp_fight main
python -B "$d/cd.py" rp_verify pilot
python -B "$d/cd.py" rp_diagnose
python -B "$d/cd.py" rp_clean
python -B "$d/cd.py" rp_tests
python -B "$d/cd.py" rp_gate
python -B "$d/cd.py" rp_finish
python -B "$d/cd.py" rp_cost
python -B "$d/cd.py" rp_repair
python -B "$d/cd.py" rp_verify main
python -B "$d/cd.py" rp_catalog
python -B "$d/cd.py" rp_read
python -B "$d/cd.py" rp_features
python -B "$d/cd.py" rp_tables
python -B "$d/cd.py" rp_depth
python -B "$d/cd.py" rp_check
python -B "$d/cd.py" rp_review
python -B "$d/cd.py" rp_exposure
python -B "$d/cd.py" rp_final
python -B "$d/seal.py" --prepare
# 报告及所有测试完成后
python -B "$d/seal.py" --seal
python -B "$d/seal.py" --verify
```

`rp_finish`、`rp_diagnose` 和 `rp_gate` 绑定本次运行的具体批次与技术问题。`rp_repair` 只接受未启动 W 且有原生开场解释的同键记录。`cd.py` 通过 Job 监督写入，检查电源、空间、运行时限、版本及封存状态，任何生产命令失败都必须先读原收据。
