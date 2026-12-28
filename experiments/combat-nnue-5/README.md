# COMBAT-NNUE-5　行动片段终点评价器

阅读 [研究报告](../../docs/combat-nnue-5/REPORT.md)、[方法](../../docs/combat-nnue-5/METHOD.md)、[统计口径](../../docs/combat-nnue-5/TABLES.md) 和 [审计记录](../../docs/combat-nnue-5/AUDIT.md)。基线 5098a183a03b986e6a586935585d7192d6ca3ba7。代码在主工作区当前研究分支，模型及原始记录仅在相邻资产库与本地结果包。

## 只读复核

在 sts2-rep 根执行。使用 Python 的断言，不得用优化模式。无须联网、训练或启动正式策略。

```powershell
$n = 'experiments/combat-nnue-5'
$h = '../sts2-assets/experiment-logs/combat-nnue-5/run01'
$g = '../sts2-assets/experiment-logs/combat-nnue-2/run01/enhancedNet/PC.bin'
python -B -X utf8 "$n/seal_nnue5.py" verify
python -B -X utf8 "$h/kit/check_nnue5.py" --tree2 docs/combat-tree-2-night --weights $g
python -B -X utf8 "$h/kit/paired5.py" math "$h/audit/plan.csv" "$h/audit/seed-51.csv"
python -B -X utf8 "$h/kit/paired5.py" math "$h/audit/plan.csv" "$h/audit/seed-173.csv"
& "$h/cold/cpu1/cold.exe" "$h/weights/a51/model.bin" 0 "$h/data/native-review/x.bin" | Select-Object -Last 1
```

最后一行打印非终局行数和纯前向纳秒。把掩码从 0 换为 1 可关闭身份两组。二进制帧头为四个小端 u32，依次为项数、标记、缺口计数、静态定义命中数。每项为 u32 键、f32 值，网络只取键的低 16 位。终局头的项数为零，未评估，由上层恢复真实死亡标记。模型头、分区、参数顺序、缩放和版本拒载见 online5.rs。相邻结果包 COMBAT-NNUE-5-results.zip 含全部 6 个锁定模型、代码、报告、原始对照、独立面板、状态与分歧证据，files.json 给出逐文件摘要。完整训练分块和构建仅保存在本机运行目录。

## 复跑说明

下列为本次的等价流程，重算会产生新的时间和收据。封存目录禁写。若另行做复现，在独立的 NNUE5_RUN 名下生成，不得删除原目录的 closed.json 或对其重复执行生产步骤。原生构建使用本地的离线 Cargo 工具链、相邻已锁定 G3、POR-2 guarded 副本和 TREE-2 已封存的 Rust 源。PyTorch 使用相邻 rep3e-build 虚拟环境。先导旧原型及失败构建保留，不必重建。多次并行采集等价于对固定范围串行采集。

```powershell
$n = 'experiments/combat-nnue-5'
$env:NNUE5_RUN = 'reproduction01'
$gpu = '../rep3e-build/venv/Scripts/python.exe'
function Invoke-NnueFiveProcess {
    python -B -X utf8 "$n/job.py" @args
    if ($LASTEXITCODE -ne 0) { throw "NNUE5 job failed" }
}
function Invoke-NnueFiveTraining {
    & $gpu -B -X utf8 "$n/job.py" learn5 @args
    if ($LASTEXITCODE -ne 0) { throw "NNUE5 training failed" }
}
Invoke-NnueFiveProcess origin5
Invoke-NnueFiveProcess origins5 register
Invoke-NnueFiveProcess origins5 0 480 1
Invoke-NnueFiveProcess native5 live1
Invoke-NnueFiveProcess reproduction5 arrive 0 480
Invoke-NnueFiveProcess lessons5 live1 livefit 48 480 1 8 4
Invoke-NnueFiveProcess lessons5 live1 cleanTune 0 25 1 8 6 1
Invoke-NnueFiveProcess scan5 live1 livefit 48 480
Invoke-NnueFiveProcess build5 m1
Invoke-NnueFiveProcess build5 net3
Invoke-NnueFiveProcess make5 m1 g1all fit ordinary 11836 4 8 10 9 0
Invoke-NnueFiveProcess make5 m1 high fit ordinary 480 3 8 10 9 18000
Invoke-NnueFiveProcess make5 m1 val5 tune valfresh 104 3 16 12 5 0
Invoke-NnueFiveProcess samples5 m net3 maths g1all 0 1000 4
Invoke-NnueFiveProcess samples5 m net3 deep high 0 999 2
Invoke-NnueFiveProcess samples5 m net3 vm val5 0 99 1
Invoke-NnueFiveProcess samples5 n live1 nat2 livefit 48 480 3 livefit-48-480
Invoke-NnueFiveProcess samples5 n live1 sn2 livefit 48 84 1 livefit-48-480
Invoke-NnueFiveProcess samples5 n live1 vn2 cleanTune 0 25 1
Invoke-NnueFiveProcess twins5
foreach ($seed in 51,173) {
    Invoke-NnueFiveTraining "a$seed" full $seed 'maths,nat2' 'vm,vn2' 16 192 .0035
    Invoke-NnueFiveTraining "b$seed" base $seed 'maths,nat2' 'vm,vn2' 16 192 .0035
}
Invoke-NnueFiveTraining standard full 751 'twin,sn2' 'vm,vn2' 16 128 .004
Invoke-NnueFiveTraining expensive full 751 'deep,sn2' 'vm,vn2' 16 128 .004
Invoke-NnueFiveProcess cold5 cpu1 a51 b51 a173 b173 standard expensive
Invoke-NnueFiveProcess versions5 pilot 0 48
Invoke-NnueFiveProcess calibrate5 net3
Invoke-NnueFiveProcess n5_support5
Invoke-NnueFiveProcess reproduction5 lock
```

生产时数学编码首版名为 net1，原生采样为 tap2，编码 nf2。可直接用最后的 net3 和 live1 复算其适用域。tap2 阶段的已知错误由 scan5 记录，本例合并到已内置相同规则检查的 live1。各次作业的原始参数、返回码、时间与峰值留在 jobs。若调参实测越过预定等时范围，不能主张新硬件上也同时间。GPU 浮点归约不保证重训逐字节一致。

test5.py 的 LOCK 固定指向 run01。新运行的时间、文件摘要和构建路径会改变锁摘要。reproduction5 在恢复迁移入口前为独立运行登记新摘要，保留所有核验，不修改 run01 的源码或清单。核对角色和预算后才可重新采集。以下为原运行参数。

```powershell
Invoke-NnueFiveProcess origins5 1008 1280 1
Invoke-NnueFiveProcess reproduction5 arrive 1008 1168
Invoke-NnueFiveProcess reproduction5 arrive 1168 1280
Invoke-NnueFiveProcess versions5 transfer 1008 1168
Invoke-NnueFiveProcess versions5 review 1168 1280
foreach ($group in 'transfer','review') {
    Invoke-NnueFiveProcess reproduction5 evaluate 'select,math,native,static' $group
}
Invoke-NnueFiveProcess reproduction5 evaluate 'games,live' transfer
Invoke-NnueFiveProcess reproduction5 evaluate 'games,live' review
Invoke-NnueFiveProcess panel5 net3 field
Invoke-NnueFiveProcess matches5
Invoke-NnueFiveProcess ranking5
Invoke-NnueFiveProcess allocation5
Invoke-NnueFiveProcess n5_scope
Invoke-NnueFiveProcess n5_history5 diag1
Invoke-NnueFiveProcess pivot5 step1
Invoke-NnueFiveProcess boundary5
Invoke-NnueFiveProcess n5_replay5
Invoke-NnueFiveProcess backup5 read1
Invoke-NnueFiveProcess checks5 check2
Invoke-NnueFiveProcess witness5
```

independent5 另需在新运行目录保留原任务包已验哈希的 kit/paired5.py。finalread5 对应 run01 的原始冻结清单、先导准入重算及精确菜单对照。部分断言验证这次已记录的分母，适用于重读本版，不应移植为下一版选型规则。seal_nnue5.py 的 create 只在本次交付时运行一次。
