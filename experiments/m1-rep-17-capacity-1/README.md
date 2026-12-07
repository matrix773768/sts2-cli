# CAPACITY-1 复现与账本

在包含 CAPACITY-0 冻结资产的研究工作树使用新的 `CAPACITY1_RUN`。同级保留 `sts2-assets` 与 `rep3e-build/venv`。复制时间结构并调整实际启动和带时区的停线。历史输入资产一律从原索引读取。 [合同](../../docs/m1-rep-17-capacity-1-contract.md)

```powershell
$env:CAPACITY1_RUN = 'recheck-01'
$env:TEMP2B_COMPAT_SITE = (python -c "import site; print(site.getsitepackages()[-1])")
$cap1Cuda = '../rep3e-build/venv/Scripts/python.exe'
$cap1Job = 'engine/CapacityStudy/job.py'
& $cap1Cuda -X utf8 $cap1Job training
python -X utf8 $cap1Job development --lanes 4
python -X utf8 $cap1Job source_worlds condition --waves 8 --lanes 4
python -X utf8 $cap1Job condition_panel plan --lanes 4
python -X utf8 $cap1Job condition_panel base --lanes 4
python -X utf8 $cap1Job condition_panel extension --lanes 4
& $cap1Cuda -X utf8 $cap1Job recovery_check
python -X utf8 $cap1Job confirmation native --lanes 4
python -X utf8 $cap1Job confirmation condition
python -X utf8 $cap1Job act_pilot
python -X utf8 engine/CapacityStudy/archive.py
python -X utf8 engine/CapacityStudy/archive.py --verify
```

训练、历史开发与盲标签生产可按实测资源分阶段并行。每种逻辑只有一个写入工作器。首轮由 [控制器](../../engine/CapacityStudy/control.py) 衔接已有 Windows Job 和剩余阶段。重新启动训练时原子检查点自动恢复，批次重新生成并和冻结块摘要比对。控制器读取本轮 150 分钟时刻，参照已经完成的账本保存中期数据。已冻结的独立模型和入口用于后续配对评测。所有正式外置文件通过 SHA-256 索引，Windows Job 在归档前回收。
