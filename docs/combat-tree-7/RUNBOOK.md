# TREE-7 复算说明

## 边界与文件

从 `sts2-rep` 运行，基点为 `1dbb89affb20ece93b3ec3725881ace5b4188271`。正式运行槽是相邻资产根下的 `experiment-logs/combat-tree-7/run01`。只读依赖包括 TREE-6 c、TREE-4 v1、TREE-5 工具、TREE-3 原生宿主、v35p、SOLVE-8、NNUE-5 模型与数学库、固定面板、KERNEL-2、离线 Python 与 Rust 工具链。程序按相对项目目录和本机原有离线路径解析依赖。可执行文件、模型和完整历史环境均不随本次轻量提交复制。

原始回执和逐场文件保存在运行槽。仓库上一级的 `COMBAT-TREE-7-results.zip` 包含本轮代码、表格和证据，`files.json` 逐项给出 SHA-256。封存索引为运行槽的 `closed.json`，其中另有打包结果摘要。封存回执见 [RECEIPT.json](RECEIPT.json)。运行槽存在 `closed.json` 时，工作启动器拒绝写入。不要更改或移走已封存文件。

## 只读复核

在保留依赖的原机，进入仓库，PowerShell 中执行下列命令。最后一项会重读整个证据包。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$u='experiments/combat-tree-7'
Get-Content 'docs/combat-tree-7/REPORT.md' -Encoding utf8
Import-Csv 'docs/combat-tree-7/PAIR.csv' | Where-Object { $_.group -eq 'all' }
python -B "$u/seal7.py" verify
```

`index` 只供本次提交前核对 Git 对象。提交后验证使用 `verify`。注意保留 LF 换行，清单依据文件原始字节。热服务测试与独立复价分别记录时间，不把复价或编译摊入在线耗时。

## 重跑设计

需要再生产时指定新的空槽，例如 `$env:TREE7_RUN='repro01'`。所有实验用 [job7.py](../../experiments/combat-tree-7/job7.py) 运行，持续检查 Windows Job 峰值、活动进程、磁盘余量与暂停标志。上限 8,000,000,000 字节，磁盘下限 100,000,000,000 字节。设置 OMP、OpenBLAS、MKL 各 1 线程。使用原有 Python 环境，不联网。下列是历史顺序，封存哈希、基点断言与审批校验针对原运行，复现实验应在基点的隔离副本中对照相同的决策参数。不要把新槽写回正式槽。

1. [site7.py](../../experiments/combat-tree-7/site7.py) 校验祖先，登记入口与数据角色。执行 `scan7 scan 24 8 3`、`scan7 results 24 8`、`opportunity7 detail`、`opportunity7 run`、`opportunity7 summary`。最小先导与标记顺序见证据包 jobs 的 args 字段。
2. 原有构建依次为 a core、b online、c patch、d patch、e all、f child、g mix。各版包含编译当时的 `build/<标签>/serve.rs`、模块快照与 meta 中的命令。早期版有意保留药水标签修正前的行为，不能把最终源码编成早期版本后直接比较字节。重建历史版本请按快照和元数据在空目录编译。最终 g 的入口是 `python "$u/job7.py" build7 g mix`。
3. 定向诊断由 core7、run7、attest7、patch7 和 conditional7 产生。整战开发由 trial7、adapt7、inline7、child7、compare7 产生。后续开发条件为每世界第 8 至 23 号。旧选择下的确定性复价由 suffix7 和 extend7 给出。guard7 与 preview7 负责负例和接线检查。所有研究选择都在查看本轮迁移结局前锁定。补充归因单列。
4. [match7.py](../../experiments/combat-tree-7/match7.py) 的 `freeze fullrun` 固定条件、模型、预算、触发、标签与成本对照。复现决策应按原锁逐项取值。重新做成本分档时，墙钟会随机器变化。每份 `transfer/<序号>.gz` 含一个条件的所有版本，序号为条件编号乘 128 后加世界序号。`KEYS.csv` 只在证据包列出。首批 0 至 511，扩展批次为 512 至 2047 和 2048 至 4095。
5. 冻结后使用 real7 的 live 与 full 做原生重放，cold7 逐局冷重放，audit7 的 proofs 与 native 复算证明，score7 的 main 与 slow 汇总并复测慢例。attribution7 和 real_side7 是另行记录的旧程序归因。
6. [integral7.py](../../experiments/combat-tree-7/integral7.py) 先用 plan 和 initial 获取严格分歧及独立的小图。compile_flow 在 TREE-4 的归档源上增加只读图输出，test 回归已知值，batch 的参数为构建标记、节点额度和并发数。较大额度只补算上一批未定项。policy7 对图作正向概率核算，numeric7 从逐场原件独立复算比较及区间。最后的封存检查独立于工作启动器，以免把清单自身反复计入证据。

### 补充复价和归因顺序

下列命令是生产记录。每一行参数接在 `python "$u/job7.py"` 之后。运行时先按用途分开计时，同一计时批内轮转比较臂。封存后只读检查见前文。

```text
integral7 compile_flow oracle1
integral7 test oracle1
integral7 plan
integral7 initial
integral7 batch oracle1 4500 5
integral7 batch oracle1 36000 3
integral7 batch oracle1 180000 2
policy7
numeric7
native_case7
diagnose7
```

`attribution7 declare` 在主实验首批后已记录，对应从旧树取原样的六个配置。后续为 `real_side7` 与 `attribution7 execute analyze`。另一个追加实验按 `debit7 build ablate`、`debit7 smoke ablate`、`debit7 register ablate`、`debit7 run`、`debit7 cold summary` 执行。注册前两步只用开发条件，注册后不修改实现。两项数据由 `extras7` 独立核算。两组均不回填主实验。上述命令按依赖归类，实际顺序、资源峰值、退出码与时长见证据目录 jobs。主实验与补充研究均未用行动耗时控制选招。

复价图的第一个顶点是公开分歧点。每条 GF 记录给出顶点、状态校验码、低字节动作序列、长度、实付、概率分母和若干组后继编号及分子。0 表示胜利，负号或未生成的正编号表示未知。存在未定价质量时只保留累计实付下界，绝不按已解比例外推。侧表中空白的 gain 和 resolved 都不能作为零读取。比较两次相同接管时，只有同一控制器、条件、分歧点及新策略成本均相同才消去未定价项。

### 战损分布与短测

依次执行 `tails7`、`cap7 register`、`cap7 run`、`cap_read7` 和 `risk7`。[成本分布](MASS.csv) 已保留，可直接按概率加和，无需重新展开原树。原始历史命令合并运行 `cap7 run review`，旧上界等值断言的限制及替代核验见 [复核记录](AUDIT.md)。保留最初登记代码是为了锁定当时的选择逻辑，复算时使用 `cap_read7`。复查步骤不新增随机条件。

## 记录约定

`T` 记录步号、低字节在先的行动字和长度、片段实付、来源、菜单位置、大小、回合、跨回合、抽牌与分叉、节点、纳秒、末动作支付、前态及揭晓前后校验码。`J` 是旧菜单请求。`J7` 的第 10 至 12 列为初始、全合法及固定原树下界，第 16 至 19 列为根下界、策略上界、最坏实付和最坏物品消耗。`M7` 记录搜过的节点、试探边、分布、拒绝与重定。`K7` 按实际走到的分支逐步记录策略。`C7`、`Z7` 分别记录含抽牌和确定性菜单求解。`B` 记录整战累计实付、胜负、终态校验码及用药。

报价单位和来源号详见 [METHOD.md](METHOD.md)。校验码只作日志对照，在线策略查表使用完整状态相等。复价图与真实后缀均不在在线决策接口中。
