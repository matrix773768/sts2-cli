# 证据索引与恢复方法

本轮从 `research/m1-rep-9d2a` 的 `c4828298c3bdba2039f554804c4eaf3911824897` 开始。北京时区的起止预算为 2026 年 12 月 25 日 00:01 至 10:01。编号沿用 24 日交接包。原始 [START-HERE](handoff/START-HERE.md) 与同目录的 [SHA256SUMS](handoff/SHA256SUMS) 对应 v2.0，保留交接包字节。封存的组别及其解释分别见 [协议](PROTOCOL.json)、[隔离拟合登记](FIT-ADDENDUM.json)、[事先判据](DECISION.md)、[最终锁定](FINAL-LOCK.json)。主实验采集前最后一次提名后不再改档。

## 先做只读检查

代码相对仓库位于 `experiments/combat-night-20261224`。本地重资料在与仓库同级的 `sts2-assets/experiment-logs/combat-night-20261224`，下文简称外置目录。除非另写，其下相对路径从 `run01` 算起。程序需要当前项目及其同级资产，离线 ZIP 足够阅读结论、表、实现和原任务，不能单独启动求解器。

在仓库根目录使用 PowerShell。以下命令核验已落地的结果，不建新战斗、不启动训练、不清理。正常跑过同目录的核验后可以关闭窗口。

~~~powershell
$py = 'C:/Users/31830/AppData/Local/Programs/Python/Python310/python.exe'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = ''
$env:MKL_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
Set-Location -LiteralPath ./experiments/combat-night-20261224
& $py -B -X utf8 -u nightverify.py light
& $py -B -X utf8 -u s3release.py
& $py -B -X utf8 -u future_panel.py view f6 --cases 4
& $py -B -X utf8 -u future_panel.py selftest f5
~~~

- `nightverify.py light` 对照外置回执、ZIP 成员、工作树字节与轻量清单。`nightverify.py full` 另独立遍历原始目录和哈希，检查 Jobs 已排空、正式权重与训练快照、研究身份和 NTFS 物理账。`sample` 会抽样，不能替代完整核验。本机完整复核需要读取数十 GB。若以后在 `extensions` 新建了授权实验，复核仍要求本次原文件逐一相符，新增扩展另计。改变分配单元、压缩方式或迁移文件系统可能使原物理账失配。缺失必须保留为缺口。
- `future_panel.py verify f6 --workers 5` 冷读本档新回执、查缓存键、重算矩阵和表，保持原账只读。要重验缓存源，分别对 f4、f5、f6 执行。f1 的历史计时读取器有专用摘要适配。使用新策略、切换档位、停发后续做和证明失效的手续见 [USAGE](USAGE.md)。
- 清盘封存独立，见 [STORAGE-3](../storage-3-results.md)。只读读者可以查已核销项目及留存摘要。**没有恢复被核销原件的命令**。不能再次运行处置脚本。旧封存若要求所有旧文件的完整字节，需要明确报告缺口。

## 从结论查回原始证据

|问题|轻量读物|外置记录和核验入口|
|---|---|---|
|源身份与基线|[METHOD](METHOD.md)、[HEALTH](HEALTH.json)|`start.json`、`roles.gz`、`trial/trial12`，各 n 版原生程序见 `build/<版本>/meta.json`、`overlay.patch`、`source` 和 `build.log`。源自 DEEP-1 d1，最终 n12 的程序哈希另见最终锁定|
|队列、原生差分与真实触发|[PLANNING](PLANNING.md)、[CASES](CASES.md)|`hunter/h2`、`echo/h2`、`roots/pre7`、`mechanisms`、`explain`。`ncp.py` 读逐击日志，`treeproof.py` 核已遍历的树，`proposal_check.py` 对提案逐字段复算|
|随机揭晓与配对|[PLAN-REPLAYS](PLAN-REPLAYS.json)、[SURVEY](SURVEY.csv)|`chance/<名称>/spec.gz` 固定干预，`raw/<组>-<位置>/<条件>.gz` 存各执行臂及 FULL 验证，`chancecheck.py` 逐键核实。smoke、roads1、reveal1、side1、survey 的问题和条件量不同|
|提案学习|[LEARNING](LEARNING.md)、[独立读回](LEARNING-RECHECK.json)|`student/fit.gz`、`student/t0`、`student/t1`、`student/models/M0`、`student/models/M1` 与 `student/stopping` 留教师、拟合曲线、导出参数和冷读证明|
|同根严格线与实用线|[ROOT-FINDINGS](ROOT-FINDINGS.md)、[CRITERIA](CRITERIA.csv)、[独立判定](INDEPENDENT-DECISION.json)|`roots/late/roster.gz`、`items/<序号整除128，四位补零>/<序号>.gz`、`main/second.gz`、`curves/late`。再演见 `latelink`、`latecases` 和 `late/cold.json`。ID 从 0 开始|
|八格、来源和恢复|[面板规模](PANEL-SIZES.csv)、[分格](PANEL-CELLS.csv)、[遭遇](PANEL-ENCOUNTERS.csv)|`pool/b2/eligible.csv`、`map.gz` 和 `bound-v12`。`restore/snap12/passed.gz` 验证热恢复和冷起点。rank 从 1 开始。旧名单中的 i 不能充当真实开局标识|
|固定实战|[主表](FIXED-DELTA.csv)、[分组](FIXED-SLICES.csv)、[时钟](FIXED-STATUS.csv)、[同预算直接配对](DIRECT.csv)|`fixed/f1` 至 `fixed/f6`。`spec.json` 记录全部运行合同。`verified.json` 绑定真实矩阵。按供体看 `receipts`，缓存按 `origin_run` 回查。`paired/independent.json` 另核区间、翻转、成本，`ordered-W-N2816m28.gz` 保存 f4 和 f5 严格顺序核对|
|并发与成本|[PERF](PERF.md)、[PERF.csv](PERF.csv)、[C 成本](C-COST.csv)|`perf/lock` 与各块原件。[JOBS](JOBS.csv) 记录实际命令与 Windows Job 首尾和资源。相对位置从外置目录算，含 `meter` 和 `extensions/meter`。电源记录见外置 `power`|
|再看一回合|[DEEP 结果](DEEP-RESULTS.md)、[老矩阵](DEEP-HISTORICAL.csv)|`deeper` 留候选、规划键、价格与封口，`chance` 留实战键与条件结果。分组和边界见专题报告|

[表格索引](TABLES.json) 把轻量派生表与源读者绑定。锁定表使用候选 ID，N 后为转移上限，m 后为方法号，b 为该方法的附加参数。研究版本之间可能有相同方法名，需同时看程序指纹。固定面板按 rank 与候选定位，决策根按组与零基序号定位。同一物理入口或同一支路的账目不能重复加总为独立样本。脚本用 gzip 保存规范 JSON，CSV 首行为字段名。

固定战后续读取中的生存分解、首次承诺、按 C 分差归组及全价调度均属诊断。与已锁定的结论分开读。跨回合各批的完整调用另见 [DEEP 结果](DEEP-RESULTS.md)。

- [C 加速旁路](C-RESULTS.md)的真实批次在 `cprobe/cmeas`。输入去重只在影子副本测算。每一批保留原始前向和每种复用的计时与变动。
- [学习曲线](LEARNING-CURVES.svg)来自 [M0](LEARNING-M0.csv)、[M1](LEARNING-M1.csv)、[按宽度找回](SUFFIX-SUMMARY.csv)。[成本曲线](COST-CURVES.svg)的判定与 [CRITERIA](CRITERIA.csv) 共同阅读。图中两档固定入口嵌套使用，不能加总。
- [后缀与首次分歧来源](SUFFIX.json)指向 `roots/late/funnel.gz`、二次读者核对和 `fixed/f5/switches.gz`。用 [末段匹配](SUFFIX-DETAIL.csv) 的 root 与 [实际路线](LATE-ROUTES.csv) 的 id 对齐。[按分差拆解](SCORE-DELTA.csv) 则用固定战 rank，不能直接拿来连接不同域的决策根。
- [三方对照](WIDTH-CHOICE.json)用 f5 的实际 FULL 回执读取 W 是否在相同的原生动作前缀后做了新的决策，不为 W 虚构缺少的选择。[末步样例](CHOICE-EXAMPLES.csv)可以据 origin、master 和 file 回到同一张原件。`choice_tail.py` 无参数对当前表格逐字节复核，带 `table` 是生成时使用的参数。
- [复用预检](USAGE.md)提供按原件核查的命令。先读 `panel_guard.py` 的检查，避免把中间账本的命中误认成完整磁盘文件。后来的新研究若有额外授权，从独立命名空间启动。

## 运行命令记录

以下是本轮实际调用中的关键部分，供审阅算法和剂量。每行由上方的 `& $py -B -X utf8 -u` 运行。原生、拟合和条件任务经 `nightjob.py` 启动，精确的子任务参数、顺序、非零退出和重试保存在 [JOBS](JOBS.csv) 的 `args` 等列。参数是 Windows 参数列表序列化结果。清理、分析读者与封存有独立计时范围。本节没有把旧实验改名重启的授权。原目录已封，训练和发布命令禁止在原目录重跑。完整重做需要新研究登记、新输出命名空间与已核验版本，避免混用各轮的历史构建脚本。

~~~text
nightjob.py exportpanel b2 3
nightjob.py perf r8p6 pair 8 6
nightjob.py perf p16d pair 16 0
nightjob.py perf q16d pair 16 0
nightjob.py perf q8p6 pair 8 6
nightjob.py hunter h2 n3 P W N T J
nightjob.py ncheck echo h2 h1 n3
ncp.py
proposal_check.py N192m4 pre7
treeproof.py pre7 P N192m4
nightjob.py nchance reveal1 n6 draw 256 12
nightjob.py nchance side1 n8 plans_side 48 11
nightjob.py nchance survey n8 plans_draw 32 12
nightjob.py diag teach t0 n7 0 224 12 11400
nightjob.py diag teach t1 n7 224 7168 10 13200
nightjob.py diag fit M0 t0,t1 14 20261225
nightjob.py diag pairfit M1 15 24122503
stopping_data.py 1
budget_fit.py D0 24122504
nightjob.py diag dosebuild n12
nightjob.py ntrial trial12 n12
nightjob.py cold snapshot snap12 n12 16 N1024m34b725
modelread.py
finalist.py N2816m28 N256m29 N384m10 N768m29 N2560m29 N2048m29,N2304m29,N256m36b96 N384m10
nightjob.py rootpanel late n12 late 7680 12 0 P,W,N2816m28,N256m29,N384m10,N768m29,N2560m29,N2048m29,N2304m29,N256m36b96 base 6
measures.py late
mirror.py late
earlycheck.py late
nightjob.py diag late_diag late prefix
measures.py latelink
mirror.py latelink
earlycheck.py latelink
nightjob.py diag late_diag late differences
measures.py latecases
mirror.py latecases
earlycheck.py latecases
late_diag.py late
rootstats.py late latelink
lost_paths.py
fixedexact.py f4 W N2816m28 5
fixedexact.py f4 W N2816m29 5
nightjob.py diag relay f5 n12 8192 11 0 P,W,N2816m28,N256m29,N384m10,N768m29,N2048m29,N2304m29,N2560m29,N256m36b96 f4 8700
compactread.py f5 7
panelstats.py f5 4096
pairedmirror.py f5
fixedexact.py f5 W N2816m28 7 f4
nightjob.py diag relay f6 n12 32768 11 0 P,N256m29,N384m10,N256m36b96 f5 6900
compactread.py f6 7
panelstats.py f6 4096
pairedmirror.py f6
ctable.py 1024
report_tables.py
accept_read.py
direct.py
risk_parts.py
switch_audit.py 5
figures.py
value_trace.py
plot_learning.py
future_panel.py view f6 --cases 4
future_panel.py selftest f5
nightseal.py offload
panel_guard.py
future_panel.py run probeA n12 512 P,N256m29 --cache f4 --plan-only
future_panel.py run probeB n12 128 P,P193 --cache f5 --plan-only
future_panel.py run probeC n12 32768 P,N256m29,N384m10,N256m36b96 --cache f5 --plan-only
future_panel.py run probeD n12 32768 P,N256m29,N384m10,N256m36b96 --cache f6 --plan-only
~~~

以下是运行关账后的只读复算与轻量交接命令。生成派生表的脚本在仓库封存后不能再次写原目录。`suffix_read.py`、`width_read.py` 和不加参数的 `choice_tail.py` 只读。前两者分别从原始同根记录、实战验证动作重建，不调用被检查的分析函数。

~~~text
future_panel.py verify f4 --workers 6
future_panel.py verify f5 --workers 6
future_panel.py verify f6 --workers 6
suffix_read.py
width_choice.py 4
width_read.py 5
choice_tail.py table
choice_tail.py
nightseal.py close
nightverify.py full
~~~

### 复算量与读者独立性

- 关账后继续冷核 f4、f5、f6，分别校验 26,624、81,920、131,072 条固定配对记录。以只读模式重做逐供体回执验证和配对统计，重新生成的字节与原文件一致，各批未决均为零。缓存来自嵌套小档，不能累计当作独立样本。
- 预登记判据由 `accept_read.py` 直接从同根主记录与 W 共同固定战读取，重算原始供体整簇区间、CPU、分母与是否达标。使用独立进程及不同计算路径，未邀请外部审稿人。两次运行读回同一份资料，不增加样本量。
- `suffix_read.py` 从已核对的全表锁定 316 个目标，逐个回到原始决策文件重建各档覆盖与现存最长公共前缀，复核 22 组统计。另从 7,077 条首次分歧和原始结算矩阵重算 53 个分数组。
- `width_read.py 5` 从独立验证的动作轨迹、下次决策步号和候选清单重建首个不同承诺。20,210 条记录，15,294 项实际比较，290 个分组、126 条抽取案例均通过。另以 `choice_tail.py` 从 18 条原件重建六例，复核 52 条末步选择变动，结果与首次制表的字节相同。
- 原始工作树与 ZIP 按字节核验。Git 在启用自动换行转换的 Windows 环境，重新检出仓库顶层 `docs/storage-3-results.md` 时可能转换为 CRLF。需要追溯原件时从离线包或 Git blob 读取 LF 字节，不能在核验器中忽略差异。

## 异常如何保留

1. n1 编译失败，保留编译日志。b1 的导出断言、h1 的逐击审计、pre3 的困难集定位和 snap4 首批房型覆盖未过检查，均没有冒充已通过的比较。修正后用新编号，分别复核生成清单、原件、已打过的前缀与两幕八格的冷恢复。h1 的物理带用新读者核对。
2. 性能先导出现长监控间隔。p8p6 长测在预热失败，原名单同参数重试，详见性能页。cap1 首次遇到 Windows 扩展路径拼写，第二次工作进程退出。修正路径比对，要求逻辑和解析路径完全相同。只接受整供体原子落盘，恢复时检查输入票据和整组键。
3. f3 一次受内存约束中断。改为逐臂流式压缩、同配置补差，保留有效组。损失的时间表不能用重新推算时刻替代。f5 和 f6 每约 17,000 个新增策略场次在供体间排空重建，内存吃紧时提前。排空日志在 `cohorts`，`drains.json` 核实际组数。无缓存的试验速度和缓存后的运行速度分开。
4. 跨回合 dcal 的第一轮独立冷读没有跑正常交换流程，未初始化 C 通道的时钟。读者报错退出。保留失败目录，补齐计数器后对同一份 832 个规划分支重验，重走 7,715 步，1,523 项 C 分数的最大差为零。规划程序、名单、配对键和选择规则没有更改。独立兑现放在核验通过之后。
5. 三方对照的第一版读者把整场执行动作相同推论成每段承诺也同步。第 6,240 号入口反驳了该假设。首次断言失败没有发布表格。改为按物理动作步定位，显式区分提前走岔和正在执行较早选择的两类位置。原始 FULL、策略和比较资格均未改动。
6. 外置 `failures` 与 Job 末帧保留原始失败。断点只认成功正式发布的清单，未发布或记录不全不计有效证据。禁止用删除失败目录、替补样本、改写旧清单消除告警。

## 外置交接

`assets.json.gz` 按路径、长度和 SHA-256 记录原始运行与日志。`run01/closed.json` 绑定重清单、核验摘要和本轮登记。仓库 `SEAL.json` 绑定代码、文档和封存。外置 `COMBAT-NIGHT-20261224-v2-handoff.zip` 按仓库相对路径打包轻量件，`HANDOFF-RECEIPT.json` 给出大小、摘要和写入回执本身之前的物理账。先按内容清单写闭账，再写回执，独立读者把回执的实际分配补入最终账。Git 内部数据库与无关目录不入本项目计费。
