# 复核与复算

## 封存副本只读检查

在原研究仓库根目录运行，Python 3.10+。任务包 SHA256 为 8a8cd3e5db928b88b506ad4eb86f6bdc4f34a869414785d4bda82a5c7923b074。随包 532 行、28 根、19 种配置的只读核对通过。原包仅提供历史开发数据和对照源码。

~~~powershell
$h = 'experiments/combat-solve-1'
Push-Location '../CombatLab25/kit/COMBAT-SOLVE-1'
python -B -X utf8 verify_pilot.py
Pop-Location
python -B -X utf8 "$h/inspect_s.py"
python -B -X utf8 "$h/sealed_s.py"
python -B -X utf8 tools/research_assets.py "$h/manifest.json"
~~~

轻包包含代码、逐根数据、配置锁、证书及校验和。复核原始证据还需要同级 sts2-assets 下的 run01 和已授权历史依赖。每个受测策略只保存必要的汇总和见证。SHA256SUMS.txt 覆盖除自身之外的轻件，ZIP 旁的 .sha256 是整包摘要。

## 隔离复现

仅在新的本地研究副本复现。保持原工作区目录结构、父提交 76649075f865119d3c637351a4d1b5eab44bc3c5、分支 research/m1-rep-9d2a，复制本轮源码及文档说明，输出路径全新。复用父版已验证的 Windows Rust、Python 环境与获准 DEV 资产，禁止覆盖封存目录。OPEN 记录父链、目录与抽样身份，LOCK 在开发后固定源码、T1 参数及 12 个预留根的使用方式。独立目录中按以下顺序串行执行。fast 使用最后版本的源代码亦可复算严格数值，原 fast 中未被调用的动态选择函数是占位实现，算法结果相同，时间和二进制哈希会变。

~~~powershell
$h = 'experiments/combat-solve-1'
function Invoke-SolveStudy {
    python -B -X utf8 -u "$h/runs.py" @args
    if ($LASTEXITCODE -ne 0) { throw 'study stopped' }
}
Invoke-SolveStudy admit
Invoke-SolveStudy assemble fast
Invoke-SolveStudy measure fast bound 'full,strict' 976065 P08 954464 P09 P10 955071
Invoke-SolveStudy certificate
Invoke-SolveStudy assemble curve
Invoke-SolveStudy measure curve curve 'J,T0,T1,T2' P09 976065 P08 954464 N02 P03 955071 P00 967891
Invoke-SolveStudy measure curve curve 'full,J,T1,H8' all
Invoke-SolveStudy measure curve curve 'J3,H' all
Invoke-SolveStudy frozen lock
Invoke-SolveStudy frozen reveal
Invoke-SolveStudy frozen check
Invoke-SolveStudy frozen shift
Invoke-SolveStudy frozen repeat
Invoke-SolveStudy continue_s
Invoke-SolveStudy law
Invoke-SolveStudy physical_review
Invoke-SolveStudy ablation
Invoke-SolveStudy tables_s
Invoke-SolveStudy robust
Invoke-SolveStudy overlap
Invoke-SolveStudy inspect_s --save
python -B -X utf8 "$h/space_s.py"
~~~

构建只读父版生成入口，使用固定 rustc 参数，新建 roll.exe。若原地检查封存，只运行上方只读命令。close_s 在所有父控制器退出、文档齐备后单向封存，sealed_s 独立检查外置清单和 ZIP。

## 表与计时

- STATES、ROOTS 保存逐根公开状态和各报价。cfg 依次是模式、发牌份数、层内百分位、宽度或动态档位。mode 0 全部动作，1 严格，2 固定，3 保护每次抽后，4 动态。J、H 默认四份。T1、T25、T75 和 T8 使用同一动态宽度规则。full 为完整发牌。首段数值判同阈值 10⁻⁷ HP。PILOT 是相同配置与附件的逐根核对，TUNING 记录开发中未入选的两种宽度。
- SUMMARY 中 living 0 表示合计，1 或 2 为根上存活数。时钟列与首段用原名单，完整误差和 wins、losses 取同组共同闭合根，相对 J 判定。OVERLAP 按公开字段、HP、牌组查重。NOVEL 的 first 覆盖去重后的新状态，avg、worst、计时取去重且共同闭合子集。F 系列未参与求解、调参和新增证据。
- ROOTS 的 cold_ns 是服务内部整次首次规划的中位数，短根重复至约 65 ms，最多 128 次。cpu_ns 覆盖控制端和策略进程，engine_ns 仅策略进程，wall_ns 包括交互。offline_ns 为另外进行的完整概率复价，reprice_cpu_ns 包括暖缓存重取根。replan 计数含当前轮假想揭晓后的候选，actions 为概率加权实际选择数。val 规划表和 real 复价表分离，后者可查前者的同配置子问题。TIMING 用两次反序交错比较 J 和 T1，短报价每组最多 512 次。Windows CPU 时钟约 15.625 ms，单个极短测量可能为零。全部仅同机比较。
- 28 根首次测量的冷报价合计 full 38.211 秒，J 3.691 秒，T1 3.564 秒，固定三项 J3 12.234 秒，保护揭晓 H 12.983 秒，H8 18.022 秒。完整误差 J3 0.183、H 0.157 HP。J 和 T1 的完整离线复价分别另用 678 和 444 ms。P06 是两者最慢根，约 1.282 和 1.299 秒。交错计时下历史冷报价排序翻转，不据首次结果宣称普遍加速。
- PAIRS 从现有前缀之后计失血。8 组 J 与 T1 各 55、53 次真实决策，首次内部耗时合计 696.65、601.54 ms，暖重规划另用 3.35、3.46 ms。所有到达根冷重算约 1.134、0.905 秒，后者是不同时间的核验计时。实际 CPU 包含控制、宽规则校验和缓存清理，原生环境 CPU 另计。独立读者用原生回放、宽规则和紧凑支持核对 333 步、1,045 个后继支持项与 108 份冷报价。LAW 记录有理数复价，后加 T8 的 U01 未决值存于外置 law/U01-T8.gz，并在 ROOTS、REVIEW 中核对。

## 保护与异常

工作区使用新目录，父作业控制器一次一个重任务，单作业上限 3 GB，预扣 1.1 GB 磁盘。开工要求可用 75 GB、物理 6 GB、提交低于 80%，运行中磁盘 ≤72 GB、物理 ≤4 GB 或提交 ≥85% 即停，70 GB 硬底线。RESOURCES 记录 29 次调度，最低磁盘 80.736 GB、物理 19.304 GB，提交率最高 51.46%，峰值作业提交 314,413,056 字节，无资源越线。首次编译类型、路径解析和动作流插桩错误均已更正，旧日志保留。一次同名导入使 U00 未能执行首步，保留失败记录并用原名单重新绑定。初版复核的全状态唯一断言揭示 U05 重复，追加去重表，未改抽样、参数或原结果。

按 solve1/fresh/ 加十进制编号的 SHA256 排序，排除受保护清单以及 M2、M3、M5 已用身份。每个 master 排除 27 个别名。未访问独立验收内容。12 个新身份使用 MATH-4 的公开优先级前缀，不看未来筛选。无自然跑局、训练或外部提交。
