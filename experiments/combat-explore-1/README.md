# COMBAT-EXPLORE-1

研究起点为 `01de57e1dfee1cce954b9a52958254a54cbf0bb0`。本次是一次性、关闭探索后检验的研究。所有模型只在隔离工作器生效。

- [长期设计](../../docs/combat-exploration-design.md)、[交接入口](START-HERE.md)、[执行合同](COMBAT-EXPLORE-1.md)、[原始校验单](SHA256SUMS)和[参考算例](ce1_reference.py)按原字节保存。校验单中的设计文档位于上方链接所指位置。
- [结果与限制](../../docs/combat-explore-1-results.md)给出完整解释。[档位和程序锁](results/lock.json)、[身份与重叠](results/domains.json)、[供体抽取](results/supply.json)、[模型冷验](results/cold.json)及[复核收据](results/review.json)可交叉查阅。
- [独立配对数据](results/solo.csv)中 origin 是按原始开局编号排序后的匿名序号，跨房保留同一编号。[整局表](results/journeys.csv)单独编号。种子尾号 81、82、83 分别对应 26121881、26121882、26121883。W 记作 26121803-W40-TD。单战 HP 为原生终局 HP，死亡为零。差值按左减右，胜率差采用比例。

## 只读复算

在仓库根目录运行。第一条只核对交接算例。第二条只需 Python 3.10+ 和 NumPy，可在没有重资产时使用。它从两张匿名表独立复算配对均值、重抽区间、救回、新增失败及留种敏感性，对照 [scores.json](results/scores.json)。第三条在有原机依赖和父库的环境中核验封存。

```powershell
python -B experiments/combat-explore-1/ce1_reference.py
python -B experiments/combat-explore-1/recompute.py
python -B experiments/combat-explore-1/seal.py --verify
```

[轻量归档](results/archive.json)固定文档、代码、结果及外置索引。重资产在 `../sts2-assets/experiment-logs/combat-explore-1/main/`。`closed.json` 固定 `inventory.json.gz`。文件索引使用相对路径、字节数和 SHA-256，包含工程失败、先导、复演、模型和原始凭据。所有带 path 的外置引用都相对 `../sts2-assets/`。封存以后不允许在原目录续跑。

## 数据流

1. `hub.py` 负责受控作业、父版、交流供电、空间和截止条件。`rp_worldkeys.py` 与 `rp_domains1.py` 分别登记和复查身份。`rp_prior1.py` 只读历史自然训练域。`rp_build1.py` 将 `ce_choice.rs` 插入隔离的训练程序副本。`rp_roster1.py` 分配入口，`rp_lock1.py` 在正式生产前锁定剂量和执行算法。
2. `entry1.py` 复原 Move 前请求。`policy1.py` 只接收当时公开的候选、可承诺路径、部署选择和原评分。`rp_roll1.py` 逐场保存原生证明及旁观轨迹。`rp_scan1.py` 用独立程序核对 FULL、内层报价、实际时钟和许可掩码。`rp_test1.py` 和 `rp_lineage1.py` 覆盖异常回归及不同实现的机会重建。运行路径的单独修正见 [runtime.json](results/runtime.json)，`scratch_ce1.py` 逆向核对变更前锁定的源码。
3. `train1.py` 生成无身份输入并训练。`main/inputs.npz` 的 meta 每行依次为战斗行、C 的零基下标、输入长、组数、当前 HP、结算 HP 和许可编号。0 为屏蔽，1 为独立自举，2 为终局后缀。`facts.json.gz` 保存物理链的动作时钟、阶段和有效边界。`trained.json` 指向全部分块收据，含有序抽样行、冻结估值、监督、梯度、状态及权重。`audit1.py` 和 `rp_audit1.py` 逐步重算并在半程冷恢复，不用中途误差选点。
4. `rp_trip1.py` 使用两个新域生产 P0 供体和 W/G/E 两幕检查。`rp_ring1.py` 在末步冷验后写入确认顺序并运行无探索的十版单战。`rp_supply1.py`、`rp_replica1.py`、`rp_review1.py`、`review1.py`、`rp_cascade1.py` 验证名册、倒序冷载、原生动作、条件证明与逐局资源。
5. `rp_tables1.py` 和 `evidence1.py` 对应训练侧统计。`rp_contrast1.py` 做离线固定等待敏感性。`inference1.py` 与 `rp_stats1.py` 仅在确认完成后汇总。`rp_final1.py` 再次逐条对照独立重算结果和外置证据。`jobs.csv` 记录每次受控作业，不同并发作业的墙钟不可直接相加。

## 表的解释

- [生产](results/production.csv)中的 shared 为 G 与 E 共用的全部轨迹，其中自然部分亦给 N。physical 按实际付款。Y 是用终局端点递推的监督，B 的端点是块起点权重的预测。shadow 一列是对该行全部记录施加各自 J 的固定等待模拟。仅对 G 独有轨迹施加相配 E 的 J 另见[敏感性表](results/sensitivity.json)。
- [机制](results/mechanisms.csv)中 offered 是标签进入可执行集合的根次数。fragments 是实际主动片段数。同次战斗可多次计入，post_C 和 licensed_C 在片段间可重叠。空白严格字段表示证据不支持判定。ID 行和家族行分别统计。分差为原正常部署估值减被选路线估值，屏障与未评分单列。[曝光](results/exposure.csv)中的 played 仅表示打出后有 C，post 为严格事件。
- [抽样](results/sampling.csv)按模型、房型和来源列出可用 C、不同实抽 C、重复次数和最高单祖先呈现占比。分位数对全部允许 C 计算，包括未抽到的零次。[同入口生产](results/paired-production.csv)的 E/G 指生产行为。独立确认时两组使用各自训练权重且均关闭探索。
- [确认行为](results/behavior.csv)的 HP、胜场、药水及候选均为合计。N/G/E 分别包含三份权重。first 差为实际首动作不同比例，非胜率。[路线](results/routes.csv)分别记录可生成、提交、原生打出。[分层](results/strata.csv)由 W 对同入口生成的候选定义，具有选择性，仅供解释。[完整区间](results/intervals.csv)中 common 为全十版共同样本敏感性。
