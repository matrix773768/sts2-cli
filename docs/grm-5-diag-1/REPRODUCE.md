# 复核与恢复

## 随仓库核验

在 `sts2-rep/docs/grm-5-diag-1` 执行以下命令。第一项只验原包，第二项从公开表做跨表对账，第三项核对封存清单。仅需 Python 3.10 及以上的标准库。

```powershell
python -B -X utf8 verify.py
python -B -X utf8 check_tables.py
python -B -X utf8 offline.py
```

## 本机完整回读

工作区根目录与 sts2-rep 同级，实验目录 `GRM-5-DIAG-1`，父脚本位于 `sts2-rep/docs/grm-5`，重资产依次位于 `sts2-assets/experiment-logs/grm-5/main` 与 `sts2-assets/experiment-logs/grm-5-diag-1/run01`。保留输入索引、轻量压缩包、清单、外置目录及原父封存。仅从本次实验目录运行下列命令。完整路径索引为 inputs.json、MANIFEST.json。`offline.py --external` 只核对本轮重资产，`--inputs` 核对本轮所用父文件，绝不遍历其他题库。

```powershell
Set-Location GRM-5-DIAG-1
$py = (Resolve-Path ../rep3e-build/venv/Scripts/python.exe).Path
$src = (Resolve-Path ../sts2-rep/docs/grm-5).Path
& $py -B -X utf8 offline.py --external --inputs --zip
& $py -B -X utf8 check_tables.py
& $py -B -X utf8 examples.py DV 1 old 4 0
& $py -B -X utf8 examples.py DV 5 old 5 0
```

参数依次为臂、快照下标、面板、行号、种子下标，皆从 0 起。快照与种子顺序见 plan.json。旧组与新组的行号是 4 × 组号加 0 至 3，对应应变左、应变右、稳定左、稳定右。交叉面板行号为 30 × 根号 + 6 × 属性下标 + 2 × 归约下标 + 阈值下标。属性顺序为 5、6、7、8、18，归约为 max、min、sum，阈值顺序为原值、0。`grid`、`pre`、`rev` 和 `submit` 共用上述索引。`examples.py` 只执行保存的操作记录，不再次前向模型。

## 生产顺序和故障恢复

以下是运行配方，只能在原未封存工作区恢复，或在相同布局的隔离新工作区、原基点和原父资产下复刻。当前封存拒绝生产命令。时间、目录指纹和设备状态是本次回执的一部分。全新复刻以新身份单独锁定，不能声称复现了原运行时钟。每个命令均需成功后才继续。工作期实际采用四臂并行，以下给出等价串行顺序。使用记录在 inputs.json 中的 CPU 环境，禁止更新参数。

```powershell
$env:TEMP = (Resolve-Path ./tmp).Path
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $py -B -X utf8 verify.py
& $py -B -X utf8 audit.py $src
& $py -B -X utf8 panels.py $src
& $py -B -X utf8 test_kit.py $src
& $py -B -X utf8 initial.py
& $py -B -X utf8 course.py
& $py -B -X utf8 lock.py
& $py -B -X utf8 analysis_lock.py
foreach ($a in 'DV','DH','CV','CH') {
  & $py -B -X utf8 run.py $a
  & $py -B -X utf8 paths.py $a
  & $py -B -X utf8 validate.py cold $a
  & $py -B -X utf8 validate.py record $a
}
& $py -B -X utf8 validate.py labels
& $py -B -X utf8 effects.py pairs
& $py -B -X utf8 effects.py grid
& $py -B -X utf8 effects.py kit
& $py -B -X utf8 context_report.py
& $py -B -X utf8 examples.py
& $py -B -X utf8 charts.py
& $py -B -X utf8 check_tables.py
```

从空目录复刻时先建 tmp，四项入口标准输出按 UTF-8、LF 存在 initial-脚本名.log，复跑确认逐字相同，再保存 retest.log。锁定前只放入原件、运行与分析脚本，保留父 HEAD 和干净的同一工作树指纹。本次主计算启动时先锁定判据和核心分析代码，补齐分析实现后、任何新成绩读出前再执行 analysis_lock.py。串行配方把两次锁定都放在主计算之前。

中断时保留所有已发布文件与回执，先核实没有同名工作进程，核验 plan.json 与 analysis-lock.json 的代码摘要，再单独重跑对应的 `run.py DV` 等命令。每个 `*.check` 包含计划身份、数组哈希、时刻和资源，已完成的原数组会逐项验证并跳过。没有回执的现有数组只允许同身份重新计算后逐项对比，通过后补回执，冲突立即停止。未完整的 .partial 不参与统计。路径证据保存为外部 paths 子目录的 24 个压缩数组，缺件可从冻结操作记录独立重放。附包 summarize.py 要求独立新输出，完整结果存在时由 effects.py 直接验收。封存以后只使用上述只读核验入口，不在父目录执行任何生产或重建命令。
