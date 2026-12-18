# COMBAT-DIVERSITY-2

[任务书原文](COMBAT-DIVERSITY-2.md) · [研究报告](../../docs/combat-diversity-2-results.md) · [封存入口](results/archive.json)

本目录是训练域的只读研究交付。P0 仅提供历史前缀与公开入口。新战斗由冻结 W40-TD 正常决策，真实终局 HP 是唯一标签，死亡为零，未决留空。A 为历史自然入口下的 W，B 至 F 和配对复验为移植条件。先导不进入正式统计。没有权重更新、选牌干预或策略晋级。

## 验真和复演

在本提交仓库根使用本机 Python 3.10 环境与相邻的 `../sts2-assets`。不要关闭 Python 断言。没有外置库时可以读轻表，无法恢复原生状态或全量验真。

```powershell
$d = 'experiments/combat-diversity-2'
python -B "$d/seal.py" --verify
$case = Get-Content "$d/results/examples.json" -Encoding utf8 -Raw | ConvertFrom-Json | Where-Object { $_.unit -and $_.category -ne 'end' } | Select-Object -First 1
python -B "$d/review.py" $case.unit --replay
python -B "$d/review.py" $case.unit --C 0
$slam = Import-Csv "$d/results/slams.csv" | Where-Object { $_.bound -eq 'True' -or $_.bound -eq '1' } | Select-Object -First 1
python -B "$d/review.py" $slam.unit --root $slam.t
```

`seal.py --verify` 比较外置封存、文件清单、源码、报告、轻表、父封存标识、Job 回执和关键引用。`review.py` 仅从独立证明通过的单战取证。`--replay` 用系统临时目录传入原生入口请求，只沿已有动作带重放并验证完整事件、候选路线、C 和结算。`--C K` 显示第 K 个真实边界及永久牌组，`--root N` 读取动作 N 对应的搜索菜单，N 必须是实际搜索根。动作、边界和事件均从 0 起，开场事件在动作 −1。省略选项可直接查看单战时序。恢复时请保留原始二进制和前缀，不必启动任何生产进程。

## 从统计定位证据

- 运行根为 `../sts2-assets/experiment-logs/combat-diversity-2/main`。引用的 `path` 相对 `../sts2-assets`。`cd.load` 对引用先验 SHA-256 再解码。`results/manifest.json` 汇集基点、程序、父库、Job、主要索引与外置 `inventory.json.gz`。后者覆盖原始重资产，清单自身及 `closed.json` 由上层摘要绑定。
- `stock.json`、`index.json.gz`、`offset.json` 与 `by-id` 保留历史祖先、原始动作前缀、来源位置和公开首根。`census.json`、`roots.json`、`base.json` 索引移动前资源、首根验收、共同支持、精英前缀和机制规则。`groups.json.gz` 保留 OD1 组、原序、规范牌组和菜单供体。`results/rejected.json.gz` 是审查初筛，`results/refusals.json` 是最终排除。`results/compatibility.json.gz` 按匿名祖先给战前分层。
- `results/lock.json` 绑定剂量、算法源码和未见复验结果的候选库。`results/weights.json` 绑定全量校准后唯一一次分配。`results/assignments.json.gz` 逐组保存相同候选计数、均匀数、概率和选定供体。`results/cells.csv` 同时列原总体概率、区组概率均值、实际入选和双键结算。
- `pilot`、`one`、`two`、`elite` 分别是工程先导、校准、双键复验和精英。各阶段的 `issued` 按 48 发放，`worlds.json` 索引实际付款。阶段计划中第 i 项对应 `verified.json` 的第 i 整除 24 片、片内第 i 模 24 行，`refs` 回指原始凭据，`analysis.json` 绑定对应机制读出。`entrance.expected` 从 `assignment` 恢复供体、永久牌组、随机键与真实 Move。`entry.rs` 是构建模板，`rp_active.py` 生成正式使用的副本，最终程序由 `build/active.json` 锁定。
- 单战 `pre.fields.trace` 给出战前资源、实际使用资源、随机流游标与实例边界。`answer.world` 含首根、动作带、已生成菜单、真实 C 和终局，`answer.info.b_receipts` 为内层证据。`trace` 来自真实动作的独立旁观重放。`features.json.gz` 为离线输入探针，`slams.json.gz` 含零甲案例的实际手牌、费用、候选、事件与下一 C。`checks.json.gz` 为新进程逐战审计。`results/review.json` 绑定复算，`results/details.json` 绑定补充拆分。
- `results/battles.json.gz`、`events.json.gz`、`compatibility.json.gz` 是 `columns` 和 `rows` 形式，按 `dict(zip(columns,row))` 解码。`unit` 为实付战斗键，`h` 为规范牌组哈希，`ordered` 保留原顺序的哈希，`bundle` 指原始包摘要。`pairs.json.gz` 保存 R/T 逻辑入口，`same` 为真时共用两条证据。`hard.json.gz` 收录两方案均双败的构筑，`difficulty.json.gz` 按物理入口保留双败、两局有无 C、可比较根和严格后续证据。二者都不判定客观必败。
- `outcomes.csv` 和 `mechanisms.csv` 中的分敌人与汇总行有重复，R、T 也可能共用战斗。`physical.csv` 的 physical 行给出实付合计。`mechanisms.csv` 的 choices 为根与卡名等级组合，steps 为不同实际根数，hit 为有严格后续 C 的场次，Cs 在单战内按 C 下标取并集。`terminal.csv`、`exposure.csv`、`effectors.csv` 给终局回合、机会和利用牌。`slam-examples.json.gz` 保留可复核样例，`slams.csv` 给逐次索引。`jobs.csv` 是受控任务总账，`cost.json` 区分物理付款与逻辑单方案成本。

## 生产记录

下面是本轮调用顺序的依赖关系。`cd.py` 每次接一个模块及可选阶段，建立受控 Job。编译、读出和独立面板可交错，准确时序、失败与版本见 [jobs.csv](results/jobs.csv)。封存后仅使用前面的只读命令。控制器有本次时钟、基点和封存互锁。

1. 已先复验 OD1、CD1 封存。`rp_stock`、`rp_catalog`、`rp_candidates` 准备历史前缀与合成池。`rp_compile 0`、`rp_compile 1`、`rp_watch` 生成隔离副本。`rp_census`、`rp_identity`、`rp_active`、`rp_prepare` 依次形成入口证据与最终名册。
2. `rp_pilot`、`rp_fight pilot`、`rp_verify pilot`、`rp_read pilot`、`rp_lock` 分别覆盖工程样例、决策、冷验、读出和预锁。`rp_paths` 与 `rp_test` 为日志内路线和证据回归。
3. `rp_fight one`、`rp_verify one` 之后运行 `rp_allocate`。`rp_fight two` 在锁定分配后执行。精英独立。三个正式面板都执行一次实际生产，随后各自运行 `rp_verify` 和 `rp_read`。
4. `rp_features`、`rp_tables`、`rp_slam` 读出，`rp_check` 独立从原包复验，`rp_review` 复算主表，`rp_more` 展开描述统计，`rp_cost` 复算效率与辅助区间。`seal.py` 的准备与封存步骤均为一次性，本次结束后禁止重开。
