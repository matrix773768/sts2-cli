# OUTER-REPLAY-8 ｜ 999 HP 的构筑监督

[研究问题与冻结边界](../../docs/outer-replay-8-contract.md) · [方法与适用范围](../../docs/outer-replay-8-architecture.md) · [结果与局限](../../docs/outer-replay-8-results.md) · [长期规划](../../docs/outer-replay-7-design.md)

这里的权重均为研究候选。输入是领取后的公开构筑及指定敌人，输出均值和战斗方差。没有真实路线概率或下一次实际遇敌信息。不得将 `V999` 的 HP 数值直接解释为满血预期实损。这里只检验它在正常生命下的选牌排序。请保留关闭收据、完整证明与历史来源，不要重启已关闭的生产作业。

## 只读复核

从仓库根目录运行。使用本机既有 Python 3.10、PyTorch、NumPy 和 orjson 环境。`domain8` 的既有依赖与之前实验相同。CPU 复算直接加载无 pickle 的数值权重，不依赖 GPU 训练进程。`-B` 防止生成字节码。

```powershell
$py = '../rep3e-build/venv/Scripts/python.exe'
$check = 'experiments/outer-replay-8/rp_verify8.py'
& $py -B $check
& $py -B $check --local
& $py -B $check --deep
```

第一条从紧凑数据核对训练输入行索引、掩码、抽样流、开发选点与全部锁定选择，复算条件键、主表及世界配对区间，另用胜后剩余 HP 反算主差。第二条还核验本机阶段收据、来源、先导与机制读出。第三条根据关闭收据逐文件重哈希重资产和代码。后两条需要本机 `../sts2-assets/experiment-logs/outer-replay-8/main`。未承诺跨 BLAS、设备或 PyTorch 版本的逐位一致。独立原生 FULL 重放在采集时完成，冷检查不重新打战斗。

## 复用数据

`results` 中以 `.json.gz` 结尾的文件均为 gzip 压缩 JSON。模型只读 `risk8.public8` 白名单，原始字典同时保留了复核字段。不得将全字典直接当特征。

| 文件 | 说明 |
| --- | --- |
| `manifest.json`、`cost.json`、`jobs.csv` | 仓库结果哈希、受管作业核秒、供电、退出状态和空间 |
| `partition.json.gz`、`sources.csv` | 全世界分配、候选清单、历史回归交叉索引、主确认预案及重复公开输入 |
| `problems.json.gz` | `id` 到问题，含真实前缀、审计来源、永久牌和合法菜单，`menus[].history` 仅作原轨迹参照 |
| `engineering.json.gz`、`engineering.csv` | 四地区验收、两端构建和测试、冷启动及写入探针 |
| `corpus.json.gz`、`index.json.gz`、`cohorts.csv` | 实际拟合对、开发正常标签、每条训练行的世界与内容哈希、收据、抽样次数和分层 |
| `training.json.gz`、`curve.csv`、`models.npz` | 学习曲线、各臂最佳检查点、长尾损失与数值权重，键为 `臂名/参数名` |
| `lock.json.gz`、`observations.json.gz` | 全部预测与锁定决策、训练以外的本轮测量和证明哈希。锁定项不代表必有完整实测 |
| `audit.json.gz`、`phases.csv`、`protocols.csv` | 按阶段二次读证、技术缺失、实付采样和分协议耗时 |
| `gate.json.gz`、`trend.csv`、`first.csv`、`mechanisms.csv`、`same_keys.csv`、`reversals.csv` | 放行依据、两批换键读出、同键策略分歧、机制分层、两臂都稳定却反向的动作对 |
| `choices.csv`、`deltas.csv`、`paired.csv` | 每问题决策、差值及 10,000 次世界重抽样结果。`panel=confirm, scope=all, arm=V999, control=V7` 为主行 |
| `calibration.csv`、`variance.csv` | 每动作均值与无偏样本方差、按预测方差分位的校准。均值误差按 HP，方差按 HP² |
| `preference.csv`、`seven.csv` | 跳过与方向诊断，原七个案例逐一列出。`peer` 指独立换键测量 |
| `joint.csv`、`pooled.csv` | 仅在相同菜单的两种遭遇均完整时，按两项预测等权选一次 |
| `curve10.json.gz`、`training_enemies.csv` | 嵌套前一万行开发曲线与完整训练的逐敌二阶矩贡献 |
| `precision.csv`、`dev_precision.csv`、`rounding.csv` | CPU 和 GPU 开发读出、唯一近似平分分歧、锁定后千分之一 HP 平分敏感性 |
| `retest.json.gz`、`recheck.csv` | 80 组新八键复测与 17 个首轮反向动作对 |
| `extension.json.gz`、`extended_variance.csv`、`dual.csv`、`dual_summary.csv` | 高生命校准补充，模型与直接选牌分别兑现。`H_on_N_vs_N` 用独立复测 N 选择，主 N 验收 |
| `pairs.csv`、`pairs32.json.gz`、`interactions.csv` | 完整两菜单表的九个双卡交互、事后补测计划、独立 24 键和合并 32 键。`same` 等于 1、0、0.5 分别表示同向、反向、至少一半平手 |

### 连接和符号

- 单战坐标由 `t.id, t.enemy, t.g, a, k, h` 给出。`a` 是 `t.moves` 的零基行号，单菜单中 0–2 为卡，3 为跳过。多菜单中 `moves[a]` 给出每一步真实领取或跳过。`k` 为该条件域内的样本序号，`h` 为 N 或 H。
- 训练折使用 `corpus.data.train[].N/H` 同位置相配。索引按组、动作、键铺平。`uses` 是同一条观测参与更新的次数，不可累加为独立场数。N 来源于 RP7 已核对收据，不另算新增单战。`end` 是结算生命，负净战损、开场变化、复活与合法死亡分别记录。死亡时 `end=0`。
- `choices` 的 `loss` 是所选项 N 实测均值，`direction` 为六对的方向一致率，平手占半。`delta` 是对照减实验臂，正值节省。`death_change` 是实验臂死亡概率减对照，乘 100 才是百分点。首次分歧序号 `first` 从 0 计。`samekey` 是同一菜单换到第二折后六对的平均方向一致率。
- 紧凑表保留审计与教学用途标签。后续项目须以世界和谱系重新隔离。此处的先导、主确认及补充世界均已读出，不再充当新的盲测集。

## 实现索引

`rp_plan8`、`rp_panel8`、`rp_blind8` 锁定世界、历史连接和评测。`rp_build8` 生成隔离后端。`rp_query8` 复用 RP7 的原生领取、开场绑定和条件证明，`rp_engineering8` 完成兼容性对照。`rp_batch8` 有界派发和发布，`rp_join8` 核对旧 N，`rp_audit8` 与 `rp_stream8` 在发布后再读证。`rp_pilot8`、`rp_trace8` 和 `rp_mechanisms8` 处理换键迁移与机制。`dataset8`、`risk8` 和 `rp_train8` 分别管理样本、网络与拟合锁定。`metrics8` 与 `rp_export8` 从锁定结果生成表。`rp_verify8` 只读复核，`rp_seal8` 关闭单次实验。`rp_capacity8` 只记录本轮资产。运行顺序和参数可由 `jobs.csv` 及本机每个作业的代码清单追溯。

`rp_curve8` 固定 10,000 行拟合曲线，`rp_enemies8` 追踪逐敌长尾，`rp_precision8` 复算设备分歧。`rp_retest8`、`rp_extend8` 与 `rp_pairs8` 分别记录反向复测、校准扩展与双卡增量。`results/direct_checks.csv` 是读过首批结果后增加的诊断。对共同完整的 171 个组合，H8 只选一次，分别用首批与复测 N8 兑现。同剂量 N 的对照在另一批选。`pooled` 将两个方向先在世界内合并，`death_*` 为概率差。它不替换 `paired.csv` 的主假设。

`phases.csv` 中 `scheduled` 和 `wall` 对应最后一次派发，`fights` 是累计复核通过的有效场数。训练从断点续跑，整批吞吐须用 `jobs.csv` 两段训练数据生产墙钟。`protocols.csv` 只计本轮通过的新增单战，复用的旧 N 在 `corpus.json.gz`。`audit.json.gz` 的 `unresolved` 指向三处缺失的部分载荷，未用复测值补洞。
