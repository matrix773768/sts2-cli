# OUTER-DEPLOY-1

[正式任务书](OUTER-DEPLOY-1.md)和[Boss 补充](OUTER-DEPLOY-1-BOSS.md)按原字节收录。[报告](../../docs/outer-deploy-1-results.md)给出研究判读和偏差。基点 `330b48b76b5c4023a3b73eb438160a190d96ec62`，STORAGE-2 已结案。用户在正式跑局前指定取原盲序前 512 个共同开局，随后取消自动执行 OUTER-LEARN-1。`results/stop-after-deploy.json` 是最新本地交接决定。此前封存的规划记录保留原状。本目录无自动训练入口。

## 仅读取已发布结果

从仓库根运行，用 Python 3.10 和 NumPy，启用断言。第一条复算六组主次比较、两幕的同敌配对和资源、单边抵达与净增恒等式。后两条是交接包的独立数值工具。

```powershell
python -X utf8 -B experiments/outer-deploy-1/verify_results.py
python -X utf8 -B experiments/outer-deploy-1/deploy_check.py --test
python -X utf8 -B experiments/outer-deploy-1/deploy_check.py experiments/outer-deploy-1/results/roster.csv experiments/outer-deploy-1/results/results.csv
```

- `results/roster.csv` 为确认名单，`results/results.csv` 每世界一行。`exclude.csv` 是本轮全部分配和预留身份，涵盖未取用尾部。`lock.json` 在确认之前绑定先导、顺序、版本和抽查索引。`cold.json` 逐初始化记录旧菜单的冷载误差与物理选择。`receipt.json` 给出本地封存位置、哈希、资源和阶段结算。
- `rows-0.json.gz` 至 `rows-3.json.gz` 每片 128 个开局，按锁定顺序排列。每个策略各有两幕结局、实际入口、资源、战损、接管、成本和核验数。`split` 按比较对给出首个实际选牌分歧的原生零基步骤、幕、楼层。完全相同的动作带记 null。`summary.json` 汇总主次比较、共同六臂敏感性、分敌结果和旧矩阵复算。
- `arms.csv` 为总体，`by_act.csv` 为按幕统计，`coverage.csv` 为各类回退，`first.csv` 为首差。菜单分母是每次实际含选牌按钮的奖励待决点，丢药等操作导致重现的菜单按新待决点计。take 包括模型同意原动作。switch 只计实际改变。L 无拦截。post 标记本幕 Boss 已击破的卡奖。抽牌按 OE0 的四张牌计，防御按基础格挡为正的牌计。幕末牌组为本幕最后一个局外行动的结算状态，跨幕时取此前同幕状态。暴露分母只包含走到该幕局外操作的开局。
- `boss_arrival.csv` 逐对对齐全分配进度。`boss_pairs.csv` 给出共同同敌、之前已有选牌分歧的同敌子集、异敌三种分母。`boss_resources.csv` 使用完全相同的配对，另列双胜子集。a 为比较名左侧，b 为右侧，差均为左减右。资源按字段双侧有效才计，缺失为空。ratio 为比例，diff_pp 为百分点。finish 在死亡时记零。damage 为战前 HP 减未领取奖励的结算 HP，允许净治疗。spent 是原生记录的主动饮用次数。被动机会只核对 FairyInABottle 和仍可用的 LizardTail。
- 主比较与附包采用相同的配对差频数多项式抽样。Boss 对照按预锁世界顺序直接抽下标。均复位 PCG64(20261219)，重抽 20,000 次，取 2.5% 与 97.5% 分位。两种实现对应同一经验分布，有限抽样端点可能不同。

## 本机证据与恢复

本机资产根下 `experiment-logs/outer-deploy-1/main`，依赖 Windows 原生工作器、同级资产和 orjson、PyTorch 等原项目环境。私有核验额外核对全部外置文件、保护链及已完成分块，不启动跑局。下方例子只恢复已经观测的入口。

```powershell
python -X utf8 -B experiments/outer-deploy-1/verify_results.py --private
python -X utf8 -B experiments/outer-deploy-1/read_entry.py 2018202025 L 2 --restore
```

每个开局和策略只有一份主轨迹 `confirm/{world}-{arm}.gz`。入口由 `world.od_entries` 的 act 及入场动作 step 关联，原生动作前缀为 `world.tape[:step+1]`。索引中 prefix 绑定世界与前缀，fingerprint 覆盖实际记录。完整原生恢复使用相同版本、种子和物理前缀。卡牌按原永久牌组顺序、原 UID、升级附魔及全部 CardFact 读取。同一占位 UID 可重复，牌组下标保留同名实例。附带遗物与计数、激活状态、药水槽、蜡与熔化状态和随机游标。索引摘要不能单独恢复原生状态。

`read_entry.py` 默认只读，`--restore` 开独立临时进程，复演原有前缀，在最后一次实际地图移动进入战斗构建回调时截停，比较开战之前的原字段。不会执行新 Boss 战或替换随机键。原生程序只在实际步骤打开记录，入口证据及随机游标都不给策略。真实敌人按战前标记与战斗证明对齐，阵容取本版常规 A10 定义，非 Dread。生命随机幅度、进阶阶段与出招不用于拆分同敌。

## 执行记录

以下是已结束作业的来源，生产依赖独占根、供电、可用空间和封存检查。无需重启。`od_build.py` 对 CO1 副本施加两处记录与选牌接口并离线编译，增量源在 `entrance.rs` 和 `restore.rs`。`od_ids.py` 续接累积禁用表。`od_cold.py` 经旧面板验证 `od_models.py`。`od_run.py original parity` 比较原执行器和未接管副本，`od_run.py pilot` 跑工程样本，`od_pre.py` 预锁。主命令 `od_run.py confirm reverse` 和只读 `od_follow.py` 在各自独占锁下执行，`od_live.py` 调用原 FULL 和独立动作带重放。`od_extract.py` 独立检查每批，`od_identity.py` 复核在用文件、身份与隔离。最后由 `od_tables.py` 与 `od_seal.py` 发布。附包与协议的字节摘要在 `od_identity.py`、`results/lock.json` 和封存中。工作树仅含研究代码、轻表及说明，所有权重、原始证明及构建均留本地。
