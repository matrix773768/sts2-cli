# COMBAT-REGRET-1　核对与复现

## 只读核对

从项目目录 sts2-rep 的 PowerShell 运行。使用本机项目 Python 与保留的祖先资产，保持 Python 断言开启。

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$u='experiments/combat-regret-1'
python -B -u "$u/seal.py" verify
```

代码和报告在同名 experiments 与 docs 子目录。未压缩实验原件位于项目父目录的 sts2-assets/experiment-logs/combat-regret-1/run01，证据包 COMBAT-REGRET-1-results.zip 与 sts2-rep 并列。ZIP 内 files.json 列出其余成员的 SHA-256。包内保留本轮源、生成的 Rust 服务源、命令、结果、输入及任务回执。可执行文件留在本地实验目录。祖先数学库、模型、历史世界及编译环境按摘要引用。未导入祖先依赖时仍能读取明细，不能单靠 ZIP 重编全项目。

[回执](RECEIPT.json)记录锁、代码摘要、资产清单摘要、主要计数和核对结果。closed.json 另含 ZIP 散列和逐文件清单，处于包外，避免自引用。verify 同时核对二者与所有本地文件。封存后 run01 不允许再写入。

## 原件及计算顺序

本次基点为 a04bfa8f3995cdd43107f0d637cb1bff48ad86a1。jobs 下按文件名时间顺序保留每条实际参数、耗时、进程和内存记录。实验脚本通过 python -B -u "$u/job.py" 后接模块名和参数运行，模块名不带 .py。复现实验须在独立工作区使用基点与本次程序、祖先依赖、一个全新的 REGRET_RUN 槽名，保持 TREE7_RUN 为默认值。复算不要覆盖已封存的目录，墙钟、构建字节和新锁摘要允许不同。seal.py 的原始封存入口只适用于本次 run01。

1. lab launch 固定输入序列。lab collect dev 0 2 4 取开发组，lab collect hist 0 32 5 重建历史，lab collect panel 0 4 5 收集新环境键。inputs 存放 H 根记录、A 候选、T 执行与 B 结算。
2. 原始 a 版在加入专项下界遍历前编译。其服务源与当时的比较器只以 evidence/build/a 中的版本为准，按 meta.json 中的命令在新目录重建。当前 forge b 生成主版。开发的 first、deeppilot、directed 的计划分别写在其 plan.json。panel test 检查零预算与小档。heavy b m 和 heavy b g 校准大档，giant build 生成只改变预分配和容量的 c 版。
3. study freeze 固定名单、程序、条件和档位。study main 做全量四档，study more 再做首键六档，study controls 产生三个预算的整战与同状态报价。aggregate 1 产生主表与 readout/points.gz，contrast 提取报价和分歧，slices 算同菜单和回合切分。看 [分档](TIERS.csv)、[分层](STAGES.csv)、[整战分解](BOUTS.csv)和包内 DETAIL.csv。
4. bridge declare 先固定 D 验证范围，bridge play verify 运行和复查 512 场。历史表可直接用 retry 模块，它给冻结模块提供缺失的格式函数再运行 historical。giant 0 6 summary 汇总两个开发入口的重计算。casework 在锁定已证错误集合后追加取证。reveal、inks、fog 分别恢复完整片段、抽牌贡献和另一个菜单遗漏。width 对两项未决错误和一项历史漏检做加宽试验。
5. deviate plan 锁定一次替换，deviate 0 4 1 先导后用 deviate 4 759 5 补齐。supplement one legacy 产生 [一次替换](ONCE.csv) 与 [历史整战](LEGACY.csv)，supplement share 计算接管上限。
6. external 用旧引擎复价。mutations build run 单独编译故意篡改证明的检查程序。reconcile、countercheck controls continued、audit_cases 分别复核主档、控制组和案例，检查记录在 qa。完整流程和失败纠正见 [复核说明](AUDIT.md)。

## 字段与方向

- ix = 128 × k + i，i 为世界编号，k 为环境键序号。h 从 0 开始，turn 从 1 开始。主组每个世界 4 个条件。第一次到达的编号用于任务缓存，不能用 unique 行代替全部出现次数。
- L、U 为全合法最优值区间。ML、MH 为同菜单最优值区间。B、H 为 E58 已提交片段的最优续战区间。reg、cap 是局部损失的下端和上端。gl、gu 是菜单遗漏，sl、su 是菜单内选择。空白表示未知或该项不适用。表中独立下界的和可能比总下界小。
- STAGES 的 closed 表示全局最优值闭合，cert 表示承诺最优，near 含 cert。unknown 表示遗憾无有限上界。finite_upper 只对有上界的子集求和。RANK 的 favored 是 E58 较优，CHOICES 的 win 是对照较优。PLAY、ONCE 和 LEGACY 的正值为相对 E58 省血。ONCE 的统计均以全部 512 个条件为分母，n 是发生指定分歧的次数。
- RC 每行记录档序、候选号、当前费用、分母、合并后支持数、候选上下界、原提交相对该项多付的正部上下界、概率交集百万分数。RS 前 6 列为档序、目标、跨回合额度、根上下界、上界动作。第 6、9、14、16 列分别是展开、后继行、不同状态和综合工作量，列号均从 0 算起。第 17 至 21 列为复核计数，22 至 23 为本档求解与复核纳秒数。固定点费用单位见 [方法](METHOD.md)。
