# VERIFY-FAST-1 · 后续实验使用页

[结果和限制](REPORT.md) · [后续任务模板](TEMPLATE.md) · [验收矩阵](MATRIX.md) · [启动器](../../experiments/verify-fast-1/launch.py)

在仓库根目录、原工程 Windows Python 3.10 环境和同一套本地资产上运行。每条命令独占作业锁，使用新的唯一会话名。以下示例只重放工程身份，全部写到仓库外的 `sts2-assets/experiment-logs/verify-fast-1/sessions/<name>`。

```powershell
$vf = 'experiments/verify-fast-1'
python -B "$vf/launch.py" example-F fixed train --example
python -B "$vf/launch.py" dev-F fixed development --example
python -B "$vf/launch.py" confirm-F fixed confirmation --example
```

|用途|固定模式|允许的输出|
|---|---|---|
|development|DEV|开发筛选、可再生摘要，无训练标签|
|train|TRAIN|独立实走后逐战入场、结算、净战损、胜负、耗药及资源。条件报价一律不能作标签|
|confirmation|FULL|完整旧合同、原读者和独立证明。仅提供工程证据，任何正式发布仍须原流程另行授权|

**用自己的工程名单**。将 `--example` 换成 `--roster <绝对路径>`。名单是非空、种子不重复的 JSON 数组，按原始发放顺序绑定。固定战当前只接受已封存的 POR-3 Droot 或 Dfight 身份，使用 `host.order("fixed", False, n, start)` 取 Dfight 的精确源引用，自动纳入该局全部已结算战斗。工程示例默认用开发区 8 个祖先。禁止拿正在执行的盲测做示例。新规则、新模型、新入口、其他配对臂或新标签须在隔离版本重新资格验收，不能直接继承本表。当前启动器只允许 W-safe@192 固定战。自然整局已按用户要求取消。

**读取**。仅使用 `recover.consume(folder, purpose)`，在新的 Python 进程把模块目录加入 `sys.path`。它检查资格证书、版本停发标记、块发布索引、抽检和实际等级。从 `training` 读取 TRAIN 实走标签。不要扫描工作目录取样。`record.gz` 是工作器回执，待块门通过后以 `usable.json` 和消费视图为准。DEV、TRAIN 无原完整档案接口，旧 FULL 读者拒绝接受。ONLINE 是只供计时的下界，公共启动器不提供该用途。抽检完成不改变登记模式。

**资源与故障**。默认 8 工作器，必须接交流电，保留至少 70 GB 十进制并另留在途写入空间。低资源、机制异常、版本不符、错误放行或证据损坏时检查 `stop.json`、`halt/<version>`、`ISOLATED.json`、`failure.gz` 和任务表。立即冻结该版本及一切派生消费，保存原始失败记录，追溯至最近可信版本。使用冻结的 FROZEN 按发放表同一祖先复现，必要时扩大到全版本。原生未决不得转成死亡，也不得抽新种子替代。修复后重新全量资格验收，另建会话。不要移除停发标记。新版本缺少证书时明确拒绝启动。

**最低回归**。使用不同的新名字。第一条检查缓存物理命中、动作、条件、等级和读者。第二条实际把篡改过的样本送入块验收器，验证隔离和从可信回执恢复。测试无新策略推演。已有封存不会改写。

```powershell
python -B -X utf8 "$vf/regression.py" next-test pilotF4
python -B -X utf8 "$vf/quarantine_test.py" next-isolation
```

**性能预警**。每个新任务保留首块输出及 `first-block.json`，检查实际二进制、请求与实走、创建、前缀执行、覆盖和触发原因。冻结旧抽检的计数与快路径计数分栏。以 [逐块表](BLOCKS.csv) 和 [物理计数](PHYSICAL.csv) 为本机参考。非抽中 TRAIN 不应出现报价重验。出现吞吐或成本异动时，同一机器、同一供体、同样负载再做正反向两遍。优先排查额外创建、整批回切、读者、杀毒与磁盘等待。不同机器绝对速度只作预警。
