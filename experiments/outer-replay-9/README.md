# OUTER-REPLAY-9 ｜ 同根四选项训练

[任务书原文](../../docs/outer-replay-9-contract.md) · [架构](../../docs/outer-replay-9-architecture.md) · [结果](../../docs/outer-replay-9-results.md) · [RP8 语料](../outer-replay-8/README.md)

此目录保存研究版评价器、冻结输入索引、模型与比较结果。原生前缀和战斗证明留在本机资产根。生产作业只用于这一轮，关闭后勿重启。无需重新执行战斗或重训即可复算主结果。

## 只读复核

从仓库根目录使用本机原有 Python 3.10 环境，包含 PyTorch、NumPy、orjson。`domain9.py` 沿用项目的本地依赖定位。`-B` 避免写入字节码。

```powershell
$py = '../rep3e-build/venv/Scripts/python.exe'
$check = 'experiments/outer-replay-9/rp_verify9.py'
& $py -B $check
& $py -B $check --local
& $py -B $check --deep
```

- 默认入口加载本目录和 [RP8 的结果](../outer-replay-8/results/manifest.json)，重建四项成组索引、训练抽样与逐敌尺度，用 CPU 重载三个种子的独立模型，核对公开输入和选择，复算统计表。另按终局 HP 从头反算主差和 10,000 次世界区间。`--setup` 只做训练、锁定与历史诊断部分。
- `--local` 另核对原始来源清单、盲测派发顺序、历史键隔离、每个阶段的原始收据与完整载荷。`--deep` 按关闭收据重算每个文件 SHA-256。后两条使用本机 `../sts2-assets/experiment-logs/outer-replay-9/main` 和前序实验。原生独立 FULL 是采集中实时执行的，读证脚本只核对已完成的记录。
- 以上用固定软件栈内的 CPU 决策比对，未承诺跨 BLAS、PyTorch 或设备版本的逐位一致。归档的模型为无 pickle 的数值 NPZ，本地断点无需载入即可评测。所有留出在本次之后均已读出。

## 文件关系

以下文件位于 `results/`，`.json.gz` 为 gzip 压缩的 JSON，CSV 采用 UTF-8。动作、概率、来源、训练信息和收据共存于复核数据中，训练只从 `risk8.public8` 白名单取特征。

| 文件 | 主要内容 |
| --- | --- |
| `config.json`、`partition.json.gz`、`sources.csv` | 主假设、种子、分区、抽样规则、合格菜单、原始前缀和排除原因 |
| `tests.json.gz`、`keys.json.gz`、`keys.csv`、`overlap.csv` | 历史重算、数学与接口测试、键隔离、跨折相同的公开候选 |
| `groups.json.gz`、`groups.csv`、`scales.csv` | 训练行地址、分支与终点绑定、实际抽样次数、逐敌尺度及额外权重 |
| `training.json.gz`、`training.csv`、`curve.csv`、`exposure.csv` | 选点、模型哈希、更新窗口各项损失及梯度、指定窗口逐敌损失贡献 |
| `weights-*.npz`、`lock.json.gz`、`predictions.csv` | 每训练种子的七臂权重、四项原始预测和锁定选择。NPZ 键为 `arm/parameter` |
| `observations.json.gz`、`audit.json.gz`、`phases.csv`、`protocols.csv` | 新战斗、完整与技术缺失、证明摘要、采集与独立证明核秒、整批吞吐 |
| `choices.csv`、`deltas.csv`、`paired.csv`、`worlds.csv` | 选择与实测、问题差值、分层和逐种子对照、逐世界贡献 |
| `errors.csv`、`calibration.csv` | 同协议误差的组均与组内分解、方向和校准 |
| `replication.csv`、`repeat.csv` | 两批 N、两批 H 以及 H 到 N 的六对与四选一复现 |
| `signal_rows.csv`、`signal_summary.csv` | `signal9` 事后估算四动作中心化战损在独立条件折中的复现程度。旧训练仅用可配两键的单菜单，新增面板每折八键。`cross` 为两折均值向量内积除以 4，`single` 和 `fold` 为单键与折均值对应的组内均方。`frac_one`、`frac_fold` 分别为跨折内积的世界均值除以对应均方的世界均值。`unit=enemy` 先按既有训练 sₑ 缩放 H 战损 |
| `direct.csv`、`direct_summary.csv` | 逐敌直接 H8 与 N8 的交叉兑现。`metric=delta` 表示相对原选牌的节省 |
| `joint.csv`、`joint_summary.csv` | 同一菜单精英和 Boss 只能选一次。A 为 HP 等权，B 为极差归一化，`B_minus_A` 表示采用 B 后节省的 N 原始 HP |
| `joint_direct.csv`、`direct_contrasts.csv` | H8 与 N8、各模型在同一完整菜单的配对。仅使用两批 N 和首批 H 都完整的菜单 |
| `seed_agreement.csv`、`seed_summary.csv` | 三个初始化之间的选择一致率与同题兑现极差 |
| `transfer.csv`、`transfer_summary.csv` | 用两批 H 和两批 N 比较同一对模型的动作，四面板共同完整组合，辅助诊断 |
| `intact_menus.csv` | 额外敏感性分析。四面板任一敌人有技术缺项时删去整个菜单，重算逐敌模型及直接测量对照。主 N 比较不按 H 是否完整筛选 |
| `skip.csv`、`interactions.csv`、`combos.csv`、`combo_summary.csv` | 新面板跳过、RP8 旧域两步四格交互与完整 4×4 选择 |
| `prior_direct.csv` | 旧 RP8 直接测量的合并选牌复现，不能并入新面板 |
| `manifest.json`、`jobs.csv`、`cost.json` | 结果哈希、受管作业状态和核秒、实际磁盘与供电记录 |

有非零极差不超过 0.1 HP 且改选的行时，另存 `small_ranges.csv`。完全平分的敌人贡献统一为零，见 `joint.csv` 的 `tied_enemy`。直接测量的精确平局均分，`changed` 表示两集合不同，`switch_independent` 另列分别均匀抽样时两个动作不同的概率。

### 连接和符号

- `groups.csv` 的 `rows` 是四项在 RP8 `index.json.gz` 中的零基位置。`block` 对应 RP8 `corpus.json.gz → data.train` 的块。各键的行按动作排列，不能把连续四行默认视为同一个键。`groups.json.gz → branches[id].end` 保存实际分支序列、终点和两种公开输入的哈希。`uses_*` 均为该组参与更新次数。
- `seed` 是来源世界，`run` 是训练初始化，`panel` 是独立战斗键域。`primary` 与 `replica` 均为正常满血，`direct` 和 `hcheck` 为 H999。`id, enemy` 连接同一菜单与敌人。`k` 为当前域的条件序号，`a` 为完整动作序列索引。单菜单时 3 为跳过。`history` 来自原轨迹，仅作参照。
- 主行筛选 `paired.csv` 的 `panel=primary, arm=M999-P, control=V7, run=mean, scope=all`。正数表示实验臂省 HP。`death_diff` 乘 100 后为死亡率百分点差，负值较好。`scope=complete=1` 剔除有技术缺项的整菜单，`scope=novel=1` 剔除任何候选与训练公开输入完全重合的菜单。`run=mean` 先分别选牌兑现再平均，不能视为集成模型。
- `exposure.csv` 的 `share` 是敌人占当前窗口总损失的份额。`N_dead_share`、`H_dead_share` 各以窗口总损失为分母，筛选各协议死亡所在的行。两列会重叠。分组监督按中心化恒等式分摊，不表示死亡标签的因果梯度。

## 实现

`rp_prior9` 调用原版 RP8 的独立只读入口。`rp_plan9` 分配与恢复来源，`rp_groups9` 和 `rp_domains9` 负责条件组与随机域。`risk9` 提供独立构筑查询和分组目标，`rp_tests9`、`rp_metrics9`、`rp_cold9` 执行数学、合成样例和冷重载测试。`rp_train9` 完成成组训练，`rp_lock9` 选择和锁定。`rp_native9` 复用旧后端与流式读证器。`metrics9`、`joint9`、`secondary9`、`history9` 处理主比较、合并、辅助与历史诊断。`rp_export9` 导出紧凑结果，`rp_verify9` 冷重载，`rp_chart9` 从 `paired.csv` 和 `joint_summary.csv` 绘制 [effects.png](results/effects.png)，`rp_seal9` 归档。`domain9` 和 `rp_capacity9` 管理独立资产根、截止时间、Windows Job 与容量。

图表核验另用本机含 Pillow 和微软雅黑的原有系统 Python。文件存在时只比较内存渲染结果与原图字节。归档默认入口核对原图 SHA-256，无需安装绘图库。

```powershell
python -B experiments/outer-replay-9/rp_chart9.py
```
