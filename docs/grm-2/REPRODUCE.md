# GRM-2 复算、校验与故障恢复

## 仓库内复核

本目录收录[研究报告](REPORT.md)、[方法](METHOD.md)、学习曲线及统计表。用 [seed_pair.csv](tables/seed_pair.csv) 复核主指标时，筛选 Z 面板、D 与 P 两臂及每对 4、16、64、256 根四档。以同剂量、种子和搭配为一组，将 D 的 error 减去 P 的 error。在四族各五对、每对 256 根的平衡设计中，两臂的 1,120 行读数形成 560 个配对差。等权平均得到 G = 0.956384054。各档另见[曲线数据](tables/curve.csv)，原始逐根复核结果见 [recount.json](recount.json)。

[清单](MANIFEST.json)和[摘要](SEAL.json)对应本机原始封存。下文的脚本、逐根答卷与运行路径均以原工作站同级目录 GRM-2 或解压后的 GRM-2-light.zip 为准。仓库仅收录报告所需的轻量材料。卡戎之灰的替换诊断请使用[更正表](tables/interface_corrected.csv)，旧版只在本地归档中保留。

## 轻量包只读复算

解开轻量包后在 GRM-2 目录运行。只需要 Python 3.10 以上与 NumPy，不依赖 GPU、模型或游戏。`offline.py` 用完整原始精度的预测重新配对，复算 H/Z 曲线、G 和两套 5,000 次区间。`paired.npz` 的主数组按 D/P、七种子、五剂量、根和关闭/开启排列，真值为两个整数。根顺序见 `lists/H.json.gz` 与 `lists/Z.json.gz`。完全无关的合成自检由附件提供。

```powershell
python -B -X utf8 offline.py
python -B original/check_grm2.py
```

如需另用附件逐行核对，可在包外指定一个尚不存在的文件。原脚本的运行回执已保存在 `recount.json`。

```powershell
python -B -X utf8 offline.py --z-csv ../grm2-recheck.csv
python -B original/check_grm2.py ../grm2-recheck.csv
```

`MANIFEST.json` 记录轻量目录和外置正式资产的相对路径、字节数与 SHA-256。`SEAL.json` 固定清单摘要。`verify_seal.py` 默认只读校验包内文件，加 `--external` 可同时核验本机外置资产。ZIP 本身的 SHA-256 在包外单列。切勿在封存目录安装依赖或覆盖归档。

## 原工作站

工作目录与 `sts2-rep` 同级，名称为 `GRM-2`。原始日志、生产块、检查点和完整答卷位于 `../sts2-assets/experiment-logs/grm-2/main`。`parent.json` 保存只读父文件摘要，`engine.json` 保存两个原生构建，`trace.rs` 是本轮独立入口。训练与推理使用 `../rep3e-build/venv/Scripts/python.exe`。原生和统计使用系统 Python、NumPy、orjson。所有程序使用 `-B -X utf8`，保留断言。运行时缓存隔离在外置目录 tmp 下，缓存不属于交付证据。`start.json` 的本地时钟和单调截止包含提前 120 秒的保护量。原实验封存或过期后不再发起新生产。

从原生验证到统计的依赖顺序如下。轻量复算无需执行这些重作业。

|环节|入口和可核验证据|
|---|---|
|父版本和原生|adapter.py 固定依赖并独立编译，probe.py 对工程样例做整数与双引擎核验|
|工程先导|dataset.py 生成工程数据，learn.py 在 CUDA 和 CPU 上分别测试，pilot 只保留回执与小样本，程序默认 CUDA|
|锁定与生产|design.py 的 prelock.json 固定代码、分区、种子、统计量及预算。produce.py 以 1,024 根为一个原子块，文件齐全且 SHA-256 相同才接受 done.json|
|独立证据|forensic.py 逆序调用独立原生构建，重新读事件行、实例掩码、血量格挡与开关。coverage_tables.py 展开前缀曝光|
|训练|fit.py 先封存全部 P0 和 D0，随后两臂共用 K 的前缀。main-lock.json 固定主实验，fit-lock.json 另含补充等时对照|
|揭晓|freeze.py 固定计分与读出程序，blind.py 先落地全部公共输入预测及摘要，再另读核实的结构事件，生成隔离替换结果|
|独立统计|effects.py 写主表，single.py 写单端与掌握表，cost.py 写成本，chart.py 写 SVG。recount.py 以独立进程和不同汇总算法重算，另调用原包脚本。cold.py 从磁盘冷载，验证扰动及续训。compact.py 只抽取主读出的原始数值|

## 附加复核

`interface_fix.py` 按 `correction-plan.json` 重放 P0 与 P256 的公开预测，独立核对其逐位不变后，只更正 A 族诊断中的真实消耗传递。它保留旧 oracle 文件，以独立公式复核其余族并输出 `tables/interface_corrected.csv`。`cases.py` 根据固定后的主表选择最大四点改善、最小末点改善和最大单卡退化的搭配，按对内中位对比值选例，另报匿名响应逐事件错判率。它们是揭晓后的诊断脚本，不参与选择模型、主表或区间。

## 恢复边界

本节用于审计或在授权期内安全断点恢复。完成封存即停止，不安排自动重启。

- 先读 `runs.jsonl` 的开始、结束和异常回执。检查供电、显存、剩余时间、BV9 停靠状态、磁盘底线与父摘要。确认同名作业已退出后再运行对应入口。作业有独占锁。发现已有不同内容、截断块、未知文件或不一致摘要须保留并停在该处，不能删除旧结果。
- `lists` 提供完整输入顺序，`tables/prefix.csv` 提供 K 前缀，`tables/steps.csv` 提供逐轮批次摘要。`learn.plan` 仅需种子、剂量、轮次及固定批量即可重建每次取样。P 和 D 在进入 K 时重置优化器与随机流，之后从同臂上一剂量衔接。每份权重含参数、优化器、随机状态和硬件计时。`fit.py` 可从完整剂量继续，未写出的半个剂量从上一完整点重放。补充复习另外记录最后一个完整计时快照、批次偏移与累计步数。
- 冷载和断点实测见 `cold.json`。不将任意中断时刻都描述为可精确续训。历史日志与正式配置只读，BV9 状态不属于本实验的恢复范围。

## 阅读数据

- `curve.csv`、`intervals.csv` 在 tables 目录。G 和所有 D 减 P 的差值均为正值有利于预训练。X 表示用更多重复练习匹配核心时间的 D，不参与主比较。先检查 `time_control.csv` 的 matched。
- `pair_G.csv`、`seed_G.csv` 和 `seed_pair.csv` 分别按搭配、种子和交叉单元公开。`strata_seed_mean.csv` 含两侧绝对误差和触发次数误差。`block_seed_mean.csv` 的 fp、fn 为每种子平均根数，fpr 和 fnr 分母分别为真实阴性和阳性。
- 以 `interface_corrected.csv` 的 corrected_true 列为准，只传递已核实的结构请求。原 `interface_seed_mean.csv` 与 `interface_seed.csv` 中 A 族及包含 A 的 true 汇总作废，保留供追溯。`action_test_mean.csv` 和 `response_test_mean.csv` 分别覆盖原生单端与受控流。`mastery_comparison.csv` 在 P0 对两端掌握程度分层，未筛除任何主表样本。
