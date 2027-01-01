# 复核和重建

[总报告](REPORT.md) · [方法](METHOD.md) · [复核口径](REVIEW.md) · [脚本目录](../../experiments/combat-frontier-9/)

## 已封存环境只读检查

仓库根为 sts2-rep。其父目录下的 combat-frontier-9 为研究副本，sts2-assets/experiment-logs/combat-frontier-9/first 为宿主与计时记录。两处均有 evidence.sha256 和 closed.json。轻件在仓库两个同名目录，包位于父目录 CombatLab25 下，包外同名 .zip.sha256。使用现有 Windows Python 环境，需 NumPy、orjson、既有原生宿主依赖与已封存的 F8/F7/F5 和更早资产。

```powershell
Set-Location -LiteralPath experiments/combat-frontier-9
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B archive9.py check
python -B archive9.py light
python -B ../../../combat-frontier-9/brief/frontier8_window_check.py ../..
python -B ../../../combat-frontier-9/brief/f9_factor_check.py ../.. ../../docs/combat-frontier-9/ALIGNED.csv
```

check 重算历史输入指纹、技术冻结和两处外置清单。light 解包核对源码、报告、表和 ZIP 摘要。随包程序中的第二个只复算统计。独立冷重演与离线二次核价在新副本执行。封存后不允许在原目录重新产数。

## 从空输出重建

使用另一套独立父目录，保留相同路径结构、原始资产、固定供体和构建链。仓库 HEAD 取 ac44678d1d567076cf8c37b08c36a84c8dbb40e9，在其上放入本轮 experiments/combat-frontier-9 以及 docs/combat-frontier-9 的 .gitattributes。结果目录必须全新。原始 COMBAT-FRONTIER-9.zip 放在用户 Downloads。编译沿用 F8 已锁定 Rust 工具链、编译参数与外置快照路径，跨机器时先核对编译器、路径和依赖。任何非零退出都先检查原因。时间、机器路径、时钟记录与封存摘要会变。

在上述工作目录和环境中依次运行。这是最终源码的可重建顺序。历史 q1 编译失败和 q2 中间版留在本地清单，重建采用带最终阈值支持的 q3 完成关闭开关的两次控制检查。warm2 使用当时的单次额外续战对照。

```powershell
python -B lab9.py
python -B host9.py FIRST
python -B pilot9.py collect
python -B build9.py q3
python -B host9.py REVERSE q3.exe
python -B supply9.py SAMPLE
python -B host9.py CONTROL q3.exe
python -B pre9.py
python -B arena_f9.py timing lab 0
python -B lock_f9.py
python -B cold_f9.py preproof warm2 -
python -B families9.py
python -B equiv9.py
python -B resume9.py
python -B menu_f9.py run
python -B menu_f9.py price
python -B windows_f9.py run
python -B windows_f9.py price
python -B final_f9.py
python -B arena_f9.py forward confirm 0
python -B arena_f9.py backward confirm 1
```

下面几步只读取已冻结的结果或旧资料。实际运行时部分离线诊断与整战计时重叠，不以它们的结果改变整战参数。复核的两条分片命令可以并行。若干脚本复用 F8 库的动态装载和源片段，均需保留库及上游哈希，不要开启 Python 的 -O。

```powershell
python -B read_local9.py
python -B weather9.py
python -B explain9.py build
python -B explain9.py trace
python -B explain9.py actual
python -B law_f9.py
python -B stress9.py
python -B regress9.py
python -B swapcheck9.py lock
python -B swapcheck9.py run
python -B permute9.py
python -B cross_f9.py
python -B detail9.py
python -B cold_f9.py single forward - 0 154
python -B cold_f9.py review forward backward 0 2
python -B cold_f9.py review forward backward 1 2
python -B finish9.py
python -B check_battle9.py
python -B tamper9.py
python -B health9.py
python -B fork9.py
```

结果对照 [INDEPENDENT](INDEPENDENT.json)、[BATTLECHECK](BATTLECHECK.json)、[REGRESS](REGRESS.json)、[HIDDEN](HIDDEN.csv) 和各主表。无需改动正式策略、网络或原生程序。在重建副本中完成报告后才能另行打包。

```powershell
python -B archive9.py lint
python -B archive9.py freeze
python -B archive9.py seal
python -B archive9.py check
python -B archive9.py pack
python -B archive9.py light
```

## 已记录的工程更正

- q1 遗漏新增的唤醒状态初始化，编译检查发现后补齐。TREE-9 也有同名 lab9，F9 通过 f9.py 显式绑定本轮源文件。
- 初次预热发现上游执行器继承旧输出根，写入保护拒绝。将宿主、调度器、对局记录全部指向本轮，重新启动为 warm2。旧封存前后均核对。
- 固定根比较中 F8 截距字符串为 0.0，本轮为 0。equiv9.py 对该字段逐请求核对两种字节表示，保留原价格与原始请求。第 53 根出现玩家手次 4 与战斗轮次 3 分离。resume9.py 按玩家手次计算支付位置，保留已完成记录。两项修正不改提名或核价。
- 全部脚本按不覆盖既有产物编写。窗口 distinctFlip 包含旧前手标识，真正去掉该标识的统计由 cross_f9.py 生成，见 UNIQUE.csv。
