# TREE-1 可复跑说明

[研究结论](../../docs/combat-tree-1/REPORT.md) · [实验口径](../../docs/combat-tree-1/METHOD.md) · [菜单实测](../../docs/combat-tree-1/MENUS.md)

## 轻包

保留 ZIP 目录结构，在解压根目录执行。Python 3.10 及以上，以下算术复核只需标准库。第一条为附带的小树，第二条重新聚合全部配对、分支和计时表。

~~~powershell
$p="experiments/combat-tree-1"
python -B -X utf8 "$p/tree_ref.py" --tree "$p/example.json" --depth 2
python -B -X utf8 "$p/light.py"
~~~

## 本机只读复核与复跑

在本机 sts2-rep 下运行，需要现有历史引擎、权重、授权 DEV、历史读者和 NumPy。Python 不开 -O。第一组仅校验。

~~~powershell
$p="experiments/combat-tree-1"
python -B -X utf8 "$p/tree_ref.py" --opt-csv docs/combat-solve-10/OPT.csv
python -B -X utf8 "$p/seal.py" verify
~~~

原 run01 已关闭。第二组在新批次重做主实验，沿用锁、菜单、预案、已隔离的 17 份旧记录和已核对的可执行文件。使用未占用的新目录名，先确保磁盘大于 100 GB。命令按顺序运行，检查每步返回码。所有新表写入新批次 tables 目录。时间、重跑触发次数及二进制时间戳可能变化。

~~~powershell
$p="experiments/combat-tree-1"
$env:TREE1_RUN="verify02"
function Invoke-TreeStudy {
    python -B -X utf8 "$p/job.py" @args
    if ($LASTEXITCODE -ne 0) { throw "TREE job failed" }
}
Invoke-TreeStudy rebuild
Invoke-TreeStudy replay admit
Invoke-TreeStudy main_tree solo
Invoke-TreeStudy spread
Invoke-TreeStudy physical native
Invoke-TreeStudy review_native
Invoke-TreeStudy score math_stats native_stats
Invoke-TreeStudy reprice eval legacy tables
Invoke-TreeStudy price_stats
Invoke-TreeStudy common_score
Invoke-TreeStudy replay math
Invoke-TreeStudy proof
Invoke-TreeStudy menus menus
Invoke-TreeStudy menu_stats
Invoke-TreeStudy bench_menu
Invoke-TreeStudy bench_menu reverse
Invoke-TreeStudy fast_native run compare_runs
Invoke-TreeStudy micro
$env:TREE1_RUN=$null
~~~

需要重建代码时，查看 compile_tree、full_build、narrow_build、inspect_build、proof_build、share_build、probe_build、micro_build。它们都通过 build1 在新目录离线编译，基于封存的 NNUE-3 或 NNUE-2 源码，使用相同规则库。核心调用在 src/tree.rs、src/full.rs、src/narrow.rs、src/share.rs。源代码生成器不直接改旧文件。重编的二进制不覆盖已锁定文件。

## 证据索引

原始作业在仓库外 sts2-assets/experiment-logs/combat-tree-1/run01。通过 RECEIPT.json 绑定 closed.json。每个 gz 文件均为单个 UTF-8 JSON。solo 和 many 文件按入口、条件编号，内含各臂全段步骤及计时。eval 和 legacy 的 D 为决策统计，F 为菜单，L 为策略到达质量，Y 为独立条件结果。proofs 的 P 为完整状态，O 为机会，S 为快照，U 与 J 为逐笔向上更新。独立观察文件含分数的分子和分母。menus 的 K 列名见 menus.py，逐请求统计见 menu_stats.py。speed 与 speedback 分开保存同条件顺序互换计时。native、sharedNative2 为主原生和共享版原生。旧试验预案、交接暂停与保护退出的记录均留在原批次。
