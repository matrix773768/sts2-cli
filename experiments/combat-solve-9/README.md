# SOLVE-9 的复查入口

主结论见 [研究报告](../../docs/combat-solve-9/README.md)。此目录只包含离线研究程序。没有生产策略、训练、自动发布或大规模验收入口。运行环境为本地 Windows、PowerShell、Python 3.10 以上和本机冻结的 GNU Rust 工具链。工作树基点 a453018f0363a3207952f9312dc2ca1cbcb84784。使用原有 combat-math-engine，冻结比较服务为 3020494ef73272f0a92622a038e923388bf17331 的 end8。私有重件在仓库同级的 sts2-assets/experiment-logs/combat-solve-9/run01。

## 只读复查

从原仓库根执行下列命令。check 核对两个目录、外置索引、实际文件、运行资源、联表、曲线及轻量包。需要原机外置资产。离开原机只需按包内 SHA256SUMS 核验交付物，CSV 可独立读取。包内路径与仓库一致，链接到研究基础资料时需要原仓库。

~~~powershell
$f = 'experiments/combat-solve-9'
python -B -X utf8 "$f/seal9.py" check
~~~

封存目录不允许追加作业。复现实验使用已授权的隔离副本，在同一层级提供原只读依赖和新的空 run01，保留任务包中的 kit 五个文件。不要复用旧计时、战斗结果或锁文件。研究轻表输出目录也应独立，仅保留 Markdown 和 .gitattributes，先把交付版 SERIES.json 复制到独立副本供读取。脚本依赖的既有环境包括 STORAGE-7 封存、PANEL-ACCESS-1 授权索引、SOLVE-8 域表、原生重放与数学服务、P 的冻结运行包、Tail Lab 的 public.gz 和各自的依赖。无需下载或修改它们。

权限从 load_dev、require_dev 开始，先将原始字符串入口与供体逐一校验，再按 final_admit8 准入。setup9 执行 access.py、test_access.py -v、任务包 check_history.py，核对 11 个历史例并重新构造 240 个状态。程序未把历史成败信息传入策略。重作业统一走 guard9，一次一个，先加入 Windows Job 再启动子进程，3 GB 作业内存上限，每约 0.68 秒检查可用内存、提交比、分页和盘余。沿用 75 / 72 / 70 GB 保护，未继承旧计时与清理授权。

## 实验顺序

重做时每一步必须正常退出。以下只在上述空副本执行。除工具链和原生依赖之外没有联网步骤。首次失败的开发预热保留在 first，已修正，复现时不重造这次故障。Rust 在私有 target 内生成带检查点的旧实现，编译不写回旧源码。最初三批的二进制随开发迭代，原始输出和二进制摘要见 SERIES.json 与 TRIAL-LOCK.json。交付版可以重做这些实验的逻辑，早期构建未逐一保存可执行文件，不能用重编后的文件摘要替代历史锁。

~~~powershell
$f = 'experiments/combat-solve-9'
$tables = 'docs/combat-solve-9'
function Invoke-SolveNineJob {
    python -B -X utf8 "$f/guard9.py" @args
    if ($LASTEXITCODE -ne 0) { throw 'SOLVE-9 job failed' }
}
Invoke-SolveNineJob setup9
Invoke-SolveNineJob build9 test
$batches = Get-Content -Raw -Encoding utf8 "$tables/SERIES.json" | ConvertFrom-Json
foreach ($name in 'lead','more','matrix','expand') {
    $jobArgs = $batches.$name.args
    Invoke-SolveNineJob series9 @jobArgs
}
Invoke-SolveNineJob snapshot9
Invoke-SolveNineJob analyse9 matrix expand
Invoke-SolveNineJob probe9
python -B -X utf8 "$f/plot9.py"
Invoke-SolveNineJob battle9 trial dev PrTJABCDEFHU
Invoke-SolveNineJob report9 trial live
Invoke-SolveNineJob battle9 second cross PrBCDELMNOQ
Invoke-SolveNineJob audit9 second
Invoke-SolveNineJob report9 second
Invoke-SolveNineJob battle9 test transfer PrJABCDELMN
Invoke-SolveNineJob audit9 test
Invoke-SolveNineJob report9 test
Invoke-SolveNineJob independent9 second test
Invoke-SolveNineJob diagnose9 second test
python -B -X utf8 "$f/onlineplot9.py"
Invoke-SolveNineJob once9 lock stress
Invoke-SolveNineJob once9 lock extra
Invoke-SolveNineJob once9 play stress
Invoke-SolveNineJob once9 play extra
Invoke-SolveNineJob once9 audit stress
Invoke-SolveNineJob once9 audit extra
Invoke-SolveNineJob report9 stress
Invoke-SolveNineJob report9 extra
Invoke-SolveNineJob independent9 stress extra
Invoke-SolveNineJob diagnose9 stress extra
Invoke-SolveNineJob reprice9
python -B -X utf8 "$f/sensitivity9.py" test extra
~~~

时钟与逆序复测按原始观察重新判定。stress 仅用于复查原实测触发的三个入口，若复测名单变化，先比较新旧触发情况，不能把新名单当作旧实验的重复。旧批锁对实际运行时文件逐字节取摘要，交付和 Git 的文本采用 LF。common9.py、battle9.py、once9.py 和两份试验安排的 Windows 原始文件末行用 CRLF，其余为 LF。锁比较使用同一运行副本。移植时优先用交付清单核对源码，再核对动作、账单、价格及支持集。墙钟、机器状态和触发名单有自然波动。

## 读表

* FIXED 对应 106 个初始有价入口，CURVE 是从同一次修补记录中截出的 8 档。old_at 是旧停点，pass_at 是首次过线，空白即未达标。SMALL 的 batch 与 j 共同标识一次枚举。JOINT 的两个干预在同一路径上可同时触发。
* 每组 LOCK 的首条 sample 是预热。PAIRS 含首测，时钟单位为纳秒。SUMMARY 按版本和房型汇总，墙钟及 CPU 是毫秒。REPEATS 单列复测，只参与最坏值和超线判定。ACTIONS 按入口数和报价数分开统计。DIRECT 以 ref 实损减 arm 实损计算，ratio 是 arm 对 ref 的整战墙钟总和之比。
* SHARED 只在两算法仍有共同前缀时统计，到第一次不同选择为止。DIVERGENCE 的 step 和 stage 从零计。TRACES 为改轨迹的逐动作重放。DETAIL 的预测和重估均相对该次报价的初筛，saved 是整个入口相对 r 的终局差，同一入口多次改选时不得累加。REPRICE-SHIFTS 的 conditional 和 plain 记录同一对动作的样本总差，除以 n 才是均损差。
* 补充试验由一次性独立进程给测试驱动注入取样表和按报价次序选参的函数，基础搜索和原生代码保持原样。对应的 ONE 为额外锁。所有战斗成败都留在原批记录中。
