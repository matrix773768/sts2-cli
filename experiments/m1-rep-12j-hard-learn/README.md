# REP-12J-HARD-LEARN 复现入口

研究基点 4e7242d。从 sts2-rep 仓库根目录运行，使用相邻 sts2-assets 内的冻结权重、FAST-1 紧凑构建、12I 经验和原生核验器。首轮账本位于 first，权重（含优化器和采样器状态）位于相邻 sts2-assets/checkpoints/rep12j-hard-learn/first。原生输出位于相邻 sts2-assets/experiment-logs/rep12j-hard-learn/first。

首轮北京时间 14:20:25 启动，研究截止 15:35:25，整轮硬截止 15:50:25。以下使用带时区的绝对时间。复现时可改运行编号和本机时间，保持冻结来源区间以及模型和原生合同。Model、标签与样本呈现均通过 SHA-256 关联到对应续策。

```powershell
$env:LEARN_RUN = 'recheck-01'
$t = Get-Date
$env:LEARN_START = $t.ToString('o')
$env:LEARN_RESEARCH_END = $t.AddMinutes(75).ToString('o')
$env:LEARN_CONFIRM_END = $t.AddMinutes(86).ToString('o')
$env:LEARN_HARD_END = $t.AddMinutes(90).ToString('o')
$env:FAST1_DEADLINE = $env:LEARN_RESEARCH_END
$j = 'engine/HardLearn/launch.py'
python -X utf8 $j source train
python -X utf8 $j fit A
python -X utf8 $j produce O96 --per-room 16
python -X utf8 $j produce O96
python -X utf8 $j fit B
python -X utf8 $j gates A
python -X utf8 $j gates B
python -X utf8 $j assess screen A
python -X utf8 $j assess screen B
python -X utf8 $j decide extend A
python -X utf8 $j decide extend B
python -X utf8 $j assess full A
python -X utf8 $j assess full B
python -X utf8 $j assess full B --budget O96
python -X utf8 $j assess ordinary A
python -X utf8 $j assess ordinary B
python -X utf8 $j teacher_rank
python -X utf8 $j rank
python -X utf8 $j produce A32
python -X utf8 $j matched
python -X utf8 $j decide confirm
$env:FAST1_DEADLINE = $env:LEARN_CONFIRM_END
```

仅在开发准入非空时执行新的独立面板。延长训练以事前联合门槛为准，可用 `fit A --steps 12288` 或匹配 B，再用 `assess screen A --extension`，完成后才冻结各臂全量开发选点。训练从最后一个已发布的检查点恢复，包含模型、优化器、NumPy 采样器及去重状态。生产按固定入口分片，分片原生核验通过后落盘。

```powershell
python -X utf8 $j source confirm-hard
python -X utf8 $j source confirm-natural
python -X utf8 $j confirm
python -X utf8 $j pure_timing
```

最后生成报告、封存并只读复核。未准入时直接执行以下步骤。

```powershell
$env:FAST1_DEADLINE = $t.AddMinutes(90).ToString('o')
python -X utf8 $j report
python -X utf8 engine/HardLearn/archive_learn.py
python -X utf8 engine/HardLearn/archive_learn.py --verify
```

[正式结果](../../docs/m1-rep-12j-hard-learn-results.md) · [首轮合同](first/protocol.json) · [模型及工作器归档](first/archive.json)
