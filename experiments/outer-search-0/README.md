# OUTER-SEARCH-0 复核与归档

[研究结果](../../docs/outer-search-0-results.md) · [合同](../../docs/outer-search-0-contract.md) · [设计备忘](../../docs/outer-search-design-notes.md) · [原生入口和验收](../../docs/outer-search-0-architecture.md)

研究基点 `6f3361ca9a188fe18dd8bf17892def19073cac2b`。仅复用历史 Legacy 前缀。所有新条件结果均为研究身份。保持正式策略、封存任务和旧资产不变。

## 只读复核

在仓库根目录运行以下命令。第一条仅需 Python 3 标准库。第二条还要读取外置文件及所有已发表的压缩证明。第三条需 NumPy 和 orjson，使用人工构造的局面检查分析方法。这些命令不启动模拟、训练或旧实验。

```powershell
python -B -X utf8 experiments/outer-search-0/os0_recheck.py
python -B -X utf8 experiments/outer-search-0/os0_recheck.py --assets
python -B -X utf8 experiments/outer-search-0/os0_test.py
```

[复算脚本](os0_recheck.py)独立计算每个方向的决定、另一折收益、改选次数、同折高剂量一致率、全菜单增量及样本总数。[分析脚本](os0_analysis.py)给出完整区间、分组和成本。复算时保留断言，禁止使用 `python -O`。

## 结果文件

| 记录 | 内容 |
|---|---|
| [冻结时刻](frozen-time.json)、[冻结清单](freeze.json)、[键复核](key-audit.json) | 先导后锁定的名单、版本、主比较、剂量、区间、技术回退和跨根键冲突处理 |
| [资格与入口](entry-results.json)、[移动触发](triggers.json) | 祖先数、回退原因、键碰撞位置、先导真实重放、标准入口与实际移动差异 |
| [开发](dev-results.json)、[独立确认](confirm-results.json)、[全菜单](wide-results.json) | 各剂量读出、分组、资源、公开条件、具体升级、未进入分析的根 |
| [逐键战果](outcomes.json.gz) | Gzip JSON。角色 → 祖先 → `wins[折][候选]`。字符串从左至右为固定条件序号，1 为击破。候选 0 休息，1 为 REP-5 具体升级，之后为其他原生合法升级。用永久位置 `slot` 区分同名副本 |
| [开发逐折](dev-pairs.json.gz)、[确认逐折](confirm-pairs.json.gz)、[全菜单逐折](wide-pairs.json.gz) | `fold` 是选择折。`base` 是 Legacy，`choice` 是本剂量所选，`ref` 是同折最高剂量，`pair_choice` 是同条件二选一。`gain` 和 `extra` 在另一折计分。`selected_gain` 只反映选择折表观收益 |
| [剂量曲线](dose-response.svg)、[绘图脚本](os0_plot.py) | 一级击破率差及候选差的两折相关性 |
| [成本、回收和收据](archive.json)、[外置索引](external-index.json.gz)、[封存记录](closed.json) | 每个 Job 的退出状态、资源、CPU、工作器、证明计数、外部文件指纹及最后的关闭标志 |

分析结果用概率单位，报告的差值乘 100 为百分点。三元组依次为点估计、95% 下界和上界。配对区间按祖先整体重抽。相关系数只对两边均有方差的重采样计算。改选子集和方向一致率跳过分母为零的重采样。原样本也没有分母时记空。全菜单的 `fold_corr` 仍指固定的升级减休息，`same_other` 衡量整份菜单两折首选是否相同。

## 外置文件

资产根为同级 `../sts2-assets`。新目录为 `experiment-logs/outer-search-0/study01`。旧输入为 `experiment-logs/outer-rl-3/20261214-1657/panels/repeat-legacy`。新目录的 `inventory.json.gz` 保留源收据引用，`roots` 和各角色清单保存原生前缀、菜单和永久构筑，`accept.json.gz` 保存入口见证。真实战斗后缀只用于历史复核。`native1q` 与 `native1s` 分别保留两个独立进程的工程副本、父指纹和构建。未改写原后端。

`plans` 为冻结请求，`dispatch` 为启动绑定，`battles/<批次>/lane-*.jsonl` 给出每场原子证据的路径、大小和 SHA-256。逐场正文为同目录的 `p00-*.json.gz`。`audits` 是逐件复读后的计分表。`jobs` 及各批次的 `jobs` 保存 Windows Job 取样和异常。外置索引以资产根为相对路径，包含通道账本。单场证明通过通道账本二级索引。可重建编译缓存、临时目录、互斥锁和最后的关闭标记不参与索引。

## 生产顺序记录

下表说明本次使用的入口。旧目录封存后不应重启。另立实验时需要新的合同、研究基点、资产标识和条件名单。原始生产依赖本项目的 Windows Job、Rust 工程、原生权重及历史资产。

| 阶段 | 入口及依赖 |
|---|---|
| 守护 | [os0_env](os0_env.py) 校验基点、策略和后端，采样供电和空间。短任务经 Job 监督，模拟批次沿用 TP8 守护 |
| 构建与恢复 | [os0_build](os0_build.py) 插入 [os0_move](os0_move.rs)，[os0_roots](os0_roots.py) 按公开条件筛选、恢复前缀并执行具体选择 |
| 先导 | [os0_check](os0_check.py) 做正负例和历史见证，再跑 16 根的两折 K4。通过 FULL 后评估容量 |
| 锁定与搜索 | [os0_freeze](os0_freeze.py) 冻结名单和规则，先准备开发，复核键后准备确认和全菜单。[触发对照](os0_triggers.py) 单列额外移动结算。[os0_batch](os0_batch.py) 逐批调用 [os0_run](os0_run.py) |
| 复核与统计 | [os0_audit](os0_audit.py) 对每个发布物核验独立收据、原生入口、O96、短带和实际终局。[os0_evidence](os0_evidence.py) 核对菜单和键，提取二值胜负。分析与绘图只读已核验结果。[os0_archive](os0_archive.py) 汇总资源、进程树和文件指纹 |
