# 复算、复演与断点说明

[主报告](REPORT.md) · [方法](METHOD.md) · [案例](CASES.md) · [原任务书](handoff/GRM-REUSE-1.md)

## 只拿到轻量包

在本目录或解压根目录执行。保持 Python 断言开启。第一条仅使用标准库。第二条还需 NumPy，第三条只复算案例。

```powershell
python -B -X utf8 offline.py --hash-only
python -B -X utf8 offline.py
python -B -X utf8 check_examples.py
```

[offline.py](offline.py) 逐文件验证 [封条](SEAL.json) 和 [清单](MANIFEST.json)，再从三份轻量矩阵重算总体、分层、误认、调用、配对区间和混合比例，共 388 行。案例另从 25 道教学和七道新题的数字重算，验证保留的 K32 实际调用及列出的终止候选。首个相容名次超过 32 的完整轨迹保留在外置目录。轻量包不含完整训练集、模型、二进制或全部私有题面。

- `standard.npz` 和 `weak.npz` 形状 64 × 144 × 19 × 5，`B.npz` 为 32 × 128 × 4 × 5。环境顺序见 [roster](roster.json) 中 test 与 deep。题在环境内按层降序稳定排序，层内保持原混排次序。最后五列为首个 24 行全对名次（0 表示前 512 无），128 行全对标记，层别，选中编号与出题编号相同，非法标记。
- A 方法顺序为 N、H、R、W，再按五个身份逐个 S、A、M。身份次序见 [冻结清单](freeze.json)。B 依次为 one、true、random、mask，层 1 保留三列式，层 0 局部改变。
- `tables/rates.csv` 的 miss 含未在该预算命中，false_match 为先相容后失败，alternate 为通过验证的其它写法。`tables/cost.csv` 的 hit_limit 包含恰在上限停止的题。`tables/initial.csv` 以题与训练身份对计，条件 N 的同题重复五次。`tables/splits.csv` 的 cpu_wall_s 字段是单模型墙秒。`tables/opportunity.csv` 中 ceiling 为事后任选一队可解次数，不能用来作答。
- 标准层各 48 题，先按同题同身份求差，环境内等权。统计单位是 64 个环境。B 按每环境 96 加 32 的原比例，单位 32 个环境。整环境配对重抽 10,000 次，随机源 NumPy default_rng(820242)，取 2.5% 和 97.5% 分位。原工具只核对单身份改对改错，不平均区间。

## 有外置资产的本机

`W` 指包含 `sts2-rep` 与 `sts2-assets` 的项目父目录。原隔离工作区为 `W/GRM-REUSE-1`。正式外置资产为 `W/sts2-assets/experiment-logs/grm-reuse-1/run01`，同级 release 保存轻量包与独立 SHA-256。将当前目录切到仓库里的 `docs/grm-reuse-1`，以下命令全程只读。readback 第二个参数取前几个整环境，0 表示全部。只在需要完整复现时使用。

```powershell
$workspace = (Resolve-Path ../../..).Path
$env:PYTHONPATH = Join-Path $workspace 'GRM-REUSE-1/tmp/reference_lib'
$env:PYTHONNOUSERSITE = '1'
$python = Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $python -B -X utf8 offline.py --assets (Join-Path $workspace 'sts2-assets/experiment-logs/grm-reuse-1/run01')
& $python -B -X utf8 readback.py standard 1
& $python -B -X utf8 readback.py weak 1
& $python -B -X utf8 readback.py B 1
```

本次使用 Windows x64，Python 3.12.14，NumPy 2.3.5，SciPy 1.16.3，scikit-learn 1.8.0，joblib 1.5.3，threadpoolctl 3.6.0。精确环境见 [基线](baseline.json)。小网络版本与先导一致。依赖只在隔离工作区。原生内核由 MinGW GCC 8.1 的 `gcc -std=c11 -O3 -Wall -shared -static-libgcc -o tmp/search.dll kernel.c` 构建，运行时须与 [plan](plan.json) 的 library 字段一致。PE 重新编译的时间信息可能改变文件摘要。在外置 `native/search.dll` 另存原二进制。如果原缓存丢失，在独立副本还原相同依赖与该二进制至上述 tmp 位置。readback 调用本机原保护检查，需交流供电、空闲超过 112 GB、BV9 仍停靠。单独统计复算不依赖这些环境。

## 实际做过的核验

|层级|覆盖和界限|凭据|
|---|---|---|
|原先导|工具十项和两套原记录重跑，CSV 与原件字节一致|[自测](replay-check.txt)、[配对](replay-paired.txt)、[第一套](first-order.txt)、[第二套](second-order.txt)|
|工程先导|28 项在线对账，10 项故障注入，限定五列 18,750 个展开式全查，B 子集全排序|[先导](pilot.json)、[首个异常与修复](METHOD.md)|
|防泄漏与手算|76 项独立在线核对，20 次首选核对。含题序交换、假私有数据、未来队尾污染、重复、超额、停止后追加、错队。手算五种末运算得到 29、180、9、0、11|[代码](guards.py)、[记录](guards.json)|
|教学归纳独立实现|重枚举 64 个标准、64 个弱支持、32 个 B 的全部教学。检查票数、歧义、反例、真实与随机库匹配、B 数值指纹|[实现](review.py)、[A 表](tables/audit-test-0.csv)、[B 表](tables/audit-deep-0.csv)|
|真值与实际调用独立实现|366,592 条提交，60,609,526 次完整检查。按题对重复的已付费编号取并集后独立算值，再逐次核对次序、停止、残差、排名、128 行、R 与 H。每题三队上界只作事后诊断|[实现](audit_answers.py)、[流水计数](tables/proof.csv)|
|独立排序与选队抽查|每面板每环境首两题，A 用字典序重排及 Python 在线实现，基础方法 512、学习臂至少 32，首题第一身份也查 512。B 全排序对照部分选择。合计 5,120 项|[实现](second_rank.py)、[逐环境结果](tables/rank-audit.csv)|
|全量轨迹冷载|主作答实现另进程重载，环境倒序，全部 160 份，逐数组核对候选、队列、首名次、残差和遮蔽选择，排除计时字段|[标准](cold-test-strong-0.json)、[弱支持](cold-test-weak-0.json)、[二级](cold-deep-strong-0.json)|
|独立统计|从另一套逐题证据重建四档及分层、逐身份与逐环境剔除范围。独立按重抽计数向量计算同步区间，另以随包工具检查五个单身份|[实现](second.py)、[结果](second.json)|
|实测重演|按锁定子集重新执行到 K32，计时题重新训练本地网络逐数组对比原权重|[计时口径](COST.md)、[计时脚本](bench.py)、[CPU 脚本](cpucheck.py)|

独立实现重算了全部实际调用、结局和主要统计。全量重新选队使用原冻结实现，独立选队核对为抽样。未声称换一套算法独立重训以上所有调度器。

## 重文件、入口与断点

[外置索引](EXTERNAL.json.gz) 为 gzip JSON，键是相对 run01 的路径，值为字节数和 SHA-256。外置 `private/seed.gz` 可核对全部随机流承诺，`public` 与 `private` 分存公私数字。`models` 有每环境相容候选的 offset、verified、fit、vote、库及权重，二级字段加 big_ 前缀。`exposure` 存训练域每队前缀、静态特征、实际残差和监督，`schedulers` 存树，`dev-run` 存开发决策。`submission` 的 ids、rank、feedback、lane、queue、shadow 与按题 id 对齐，队内名次等于本队已取次数。B 依统一提序直接读 ids。rank 为零时耗尽 512，否则在该次停止，余项 −1。`scores` 存原判分，`review` 存教学核查，`proof` 存独立复核六列与分队上界。proof 的列为名次、所选式、成功、层、与标准式同号、实际熟悉数或是否使用真实二级库。

生产使用独立工作区和 [阶段记录](events.jsonl)。下列是运行顺序说明，封存后原位写入被禁用。复验优先使用上方只读入口。不得把注册新名单当成恢复。

1. common.py 记录基线。generate.py register 一次锁定全部随机流。原先导在隔离输出目录用 experiment.py 分别跑默认和 --rotate。工程先导顺序为 generate.py pA pB、student.py pA pB、fit.py expose pA、pilot.py，随后 plan.py。
2. 生成和归纳 train、dev，运行 fit.py expose train、fit.py fit 0 2 与 fit.py fit 1 2 两个不交叠身份分片，guards.py、develop.py、select_dev.py，最后 freeze.py freeze。所有上层处方在正式环境前固定。
3. 生成和归纳 test、deep，freeze.py deliver。solve.py 参数依次为 test strong、test weak、deep strong，各加 `0 1 main`。标准组先以 `0 1 checkpoint` 写第一环境，返回后从相同条目接续成功。全部锁定才运行 contest.py lock、contest.py score、estimate.py。冷载将 main 换成 cold。
4. review.py 按 test 或 deep 后接 `0 1`，audit_answers.py 后接对应组，second.py、second_rank.py、bench.py、diagnose.py、cpucheck.py、cases.py、charts.py。交付前 audit_release.py 核对。代码中用于判定或写入的 assert 均要求禁用 Python 优化模式。
5. 运行时单文件先写临时件并刷盘，原子改名，NPZ 再写 .ok 摘要。以 [断点记录](progress.jsonl) 指向的同一命令及原分片为准。完成块校验后跳过，没有 .ok 的载荷需复算且逐数组一致才接纳，冲突则保留现场。中途设置 PAUSE 可在进度边界停止。封存后禁止就地继续，故障恢复只在独立副本进行，保留旧证据。原始作答、计分、分析结果均已完成。
