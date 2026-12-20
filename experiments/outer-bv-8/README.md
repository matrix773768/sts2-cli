# OUTER-BV-8 · 构筑多任务学习与选牌接管

本目录为一次性研究副本。正式基点 `ab20fa95925e09408fb2e009f3a1504af94d16c4`。结果与限制见[研究报告](../../docs/outer-bv-8-results.md)。[任务书](OUTER-BV-8-v2/OUTER-BV-8-v2.md)和[讨论纪要](OUTER-BV-8-v2/BV8-DISCUSSION.md)均按附件原始字节收录，另有两份参考脚本、启动说明和附件清单。

## 边界

- 只在研究采集器开放选牌回调。`adapter.py` 从已验真的 P2 源树加入卡奖通知，`world.py` 对路线及营火调用原 P2，对特殊卡奖保留原行为。普通战、精英和 Boss 的局内分派保持不变。只有第二幕精英及 Boss 使用 ALL96-26121911。
- `register.py`、`keys8.py` 管理来源和条件键。`results/exclude.csv` 是整份 21,248 世界预留，不以本轮实际用量缩减。`results/registration.json` 绑定历史名单、来源、权重与正式身份，`results/keys.json` 指向独立条件键表。工程局、开发局、训练、菜单面板、分支诊断及四臂确认分区。
- `results/protocol.json` 在首批训练生产前锁定。`amendment-1.json` 限制标准化入场后仍可能生成并饮用主动药的情况。`amendment-2.json` 对第一幕未结战斗追加两幕原生验真。两次均保留原脚本摘要。`admission-correction.json` 记载按回执更正尾批区块算术。训练边界由 `learning-lock.json` 固定，`trained.json` 绑定三份 EMA。确认规模由 `confirmation-lock.json` 固定。
- 生产入口有时间、供电、磁盘、进程树、父身份和互斥锁检查。原时钟及预留名单仅用于本轮。封存后只读复算，禁止把这些入口当作下一轮启动器。

## 证据索引

外置根 `U = ../sts2-assets/experiment-logs/outer-bv-8/main`，相对项目仓库。同行的 `results/closed.json` 指向封存清单和内容摘要。以下均相对 U。

| 路径 | 含义 |
|---|---|
| `reservation.json`、`prior.json`、`conditions.npy` | 名单、别名、来源、条件键对 |
| `build/`、`assay/live2/`、`assay/proof1/` | 研究采集器、原生单战、独立 FULL 与回放程序 |
| `blocks/阶段/序号.gz` | 已复读区块。refs 含原记录路径与摘要，receipts 含核算后的战斗、房型、Boss 恢复入口、验证计数 |
| `阶段/世界-臂.gz` | 实际轨迹、动作带、原生决策前后快照、投影、模型输出及回执。`world.od_entries` 与对应前缀用于 Boss 入口恢复 |
| `branch/`、`branch-verified/`、`branch-阶段/选项/` | 分支名单、四臂验证路径、干预后实际后缀。原选择从自然轨迹引用 |
| `plans/阶段/`、`catalog/阶段/` | 每组来源、行动、阶段、供体、实际编辑距离、资源和构筑指纹、条件、物理计数和回放摘要 |
| `singles/阶段/分片/组.gz`、`single-blocks/`、`recovery/` | 单战完整动作、FULL 摘要和第二读者回执。重试仅覆盖通信中断且尚无完成战斗的组，`rescue8.evidence` 同时核对旧件与新件 |
| `shards/`、`cache/` | 分块与合并后的张量。`meta.gz` 为索引，`cache.json` 含分母、哈希及掩码。`corpus.examples` 顺序重建每行来源，分支从干预点开始 |
| `models/main/种子/` | 2,048、4,096、6,144、8,192 步的原权重、EMA、优化器、采样流摘要、损失和梯度。`complete.json` 含迁移、断点和复训见证 |
| `predictions/`、`analysis/panel.gz`、`extract/confirm/` | 验证预测锁、分折结果、确认行为与未来头逐菜单明细 |
| `telemetry/`、`incidents/`、`first-act-cap/` | 守护采样、原始错误与额外截断证明。旧的临时工作目录未清理 |
| `reconciliation/` | 独立复算的索引。训练和开发的每行来源为文件、摘要、干预位置、实际资源战标签起点、未来标签起点、结束位置。三个位置为分块内从零开始的半开边界 |
| `regret-offline/`、`analysis/regret.gz` | 独立诊断窗口及所有前缀分值、贪心选择、重新枚举与逐步代价 |

模型只接收单副终点构筑和公开条件。普通战使用公开条件分布，精英按当地原生顺序，Boss 按公开身份。`model8.py` 沿用 RP14 全量 D 的兼容表示，旧词表及战斗先验来自 RP7–9。`labels8.py` 定义列次序、有效条件和尺度。前三张的 A 相对项与 C 四终点相对项按组计，B 无相对项。`train8.py` 的 metrics 顺序为 N、R、未来战斗、长期、N 绝对、R 绝对、NA、NC、RA、RC 及裁剪前梯度范数。diag 是四族各自的梯度范数。阶段损失为该段训练均值。

## 运行记录

以下为仓库根目录下的命令索引，保留原参数与可恢复入口。涉及编译、生产或训练的命令已经执行过，切勿对封存目录重放。普通解释器为本机 Python 3.10，GPU 训练使用既有 CUDA 环境。独立守护日志另记实际参数、时间和中止位置。

```powershell
$e='experiments/outer-bv-8'
$u='../sts2-assets/experiment-logs/outer-bv-8/main'
python -B -X utf8 $e/register.py
python -B -X utf8 $e/keys8.py
python -B -X utf8 $e/adapter.py build
python -B -X utf8 $e/world.py parity
python -B -X utf8 $e/world.py base
python -B -X utf8 $e/single_build.py proof 1
python -B -X utf8 $e/single_build.py live 1
python -B -X utf8 $e/single.py smoke1
python -B -X utf8 $e/single_build.py live 2
python -B -X utf8 $e/single.py smoke2
python -B -X utf8 $e/single.py smoke3
python -B -X utf8 $e/harvest.py probe
python -B -X utf8 $e/active.py probe
python -B -X utf8 $e/branch.py probe
python -B -X utf8 $e/corpus.py probe
& ../rep3e-build/venv/Scripts/python.exe -B -X utf8 $e/train8.py pilot
python -B -X utf8 $e/harvest.py takeover
python -B -X utf8 $e/pilot8.py
python -B -X utf8 $e/produce8.py training 0 4
python -B -X utf8 $e/night.py rolling 22900 5
python -B -X utf8 $e/follow8.py training 22600 watch
python -B -X utf8 $e/night.py rolling 24200 5
python -B -X utf8 $e/produce8.py training 90 1
python -B -X utf8 $e/produce8.py training 91 1
python -B -X utf8 $e/follow8.py training 25000
python -B -X utf8 $e/cache8.py join training
python -B -X utf8 $e/evaluate8.py lock
& ../rep3e-build/venv/Scripts/python.exe -B -X utf8 $e/train8.py main
python -B -X utf8 $e/produce8.py dev 0 1
python -B -X utf8 $e/follow8.py dev 26000
python -B -X utf8 $e/cache8.py join dev
python -B -X utf8 $e/produce8.py panel 384
python -B -X utf8 $e/panel8.py roots
python -B -X utf8 $e/witness8.py check dev
python -B -X utf8 $e/witness8.py check training
python -B -X utf8 $e/evaluate8.py main
python -B -X utf8 $e/panel8.py diagnostic
python -B -X utf8 $e/panel8.py panel 384 60 16
python -B -X utf8 $e/deploy8.py lock 9000
python -B -X utf8 $e/deploy8.py confirm
python -B -X utf8 $e/behavior8.py follow confirm
python -B -X utf8 $e/catalog8.py audit panel
python -B -X utf8 $e/panel8.py results
python -B -X utf8 $e/inventory8.py final
python -B -X utf8 $e/paired8.py confirm
python -B -X utf8 $e/behavior8.py final confirm
python -B -X utf8 $e/witness8.py cold confirm
python -B -X utf8 $e/extra8.py reserved
python -B -X utf8 $e/regret8.py enumerate
python -B -X utf8 $e/regret8.py check
python -B -X utf8 $e/transfer8.py audit
python -B -X utf8 $e/full8.py dev
python -B -X utf8 $e/full8.py training
python -B -X utf8 $e/full8.py confirm
python -B -X utf8 $e/resources8.py final
python -B -X utf8 $e/accept8.py
python -B -X utf8 $e/archive8.py index
python -B -X utf8 $e/archive8.py publish
python -B -X utf8 $e/archive8.py check
```

先导单战计划由 `draw.plan('probe',0,[0,32],10,0)` 写出，按已封存的计划文件核验。早期协调器名为 `produce.py`，与历史模块同名，已改为 `produce8.py`。滚动任务从连续 `complete/training` 末尾恢复。预编码只读已封齐的区块，GPU 训练与隔离的验证根生产有重叠。

训练中断时的恢复逻辑见 `train8.trajectory`。先核对数据摘要及种子生成的固定索引流，再读最近已发布的检查点和优化器状态。三种子冷载为 `scoring.Reader('main')`，读取 `U/models/main/frozen.json`，逐份核对文件和 EMA 的参数指纹。封存后不需要重新拟合。

## 只读复算

```powershell
$e='experiments/outer-bv-8'
python -B -X utf8 $e/OUTER-BV-8-v2/bv8_ref.py
python -B -X utf8 $e/OUTER-BV-8-v2/bv8_check.py --test
foreach ($field in 'clear1','reach1','clear2','reach2') {
  python -B -X utf8 $e/OUTER-BV-8-v2/bv8_check.py $e/results/roster.csv "$e/results/$field.csv"
}
python -B -X utf8 $e/paired8.py confirm
python -B -X utf8 $e/archive8.py check
```

参考脚本及 CSV 只需仓库和 NumPy。`paired8.py` 从原生结算重新计算四表，封存结果已存在时仅比对。`results/first.json.gz` 包含所有首次分歧，`boss-index.json.gz` 包含所有 Boss 入口，`receipts.json.gz` 以路径和哈希链接原生轨迹。辅助表的分层点估计不用于改动主比较。

附件原始压缩包摘要为 `674c72409009c2d9caa8668ac497e1b57146e50df8e90f8a503055529cd9b193`。`results/checks.json` 记录附件逐件比对、契约检查和同菜单复核。`history/` 保存两份修订前的研究实现，与首版冻结摘要对应。`results/resources.json` 记录原生工作时钟与故障，`results/*-production.json` 列出物理战斗和拒绝原因，`*-excluded.json.gz` 保存被排除组的索引。`results/regret.json` 分窗记录静态诊断，`results/transfer.json` 记录事后解释，均不改变主表。
