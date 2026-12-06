# LOOP-1.1 实验归档

[冻结合同](../../docs/m1-rep-14-loop-1.1-contract.md) · [结果](../../docs/m1-rep-14-loop-1.1-results.md) · [原 FIX](../m1-rep-14-loop-1/README.md)

`input-contract.json` 固定原 FIX 配额、标签、缓存、世界及检查点。每个 `fit-*` 账本绑定整代共用序列、学习权重、AdamW 状态和指定代内检查点。`forward-*` 记录见到该代训练前的原生真实标签预测。`E4-archived.json` 和 `screen-*` 分别保存原真实 O96 和两臂本轮真实 O96 战斗的独立原生证据。`battle-final.json` 锁定 latest 和 best。`analysis.json` 分开前瞻、固定 O32 以及 O96 迁移。外置路径相对于 `../sts2-assets`。

复现时为 `LOOP_DOSE_RUN` 取新的运行名，写入对应输出目录的 `clock.json`。保持原 FIX 已冻结目录。用两个终端分别运行有绝对截止的训练与评测，可在后台并行启动。

```powershell
$env:LOOP_DOSE_RUN='reproduction'
$env:TEMP2B_COMPAT_SITE=(python -c "import site;print(site.getsitepackages()[-1])")
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
& ../rep3e-build/venv/Scripts/python.exe -X utf8 engine/ExplorationLoop/dose_launch.py dose_fit
```

```powershell
$env:LOOP_DOSE_RUN='reproduction'
python -X utf8 engine/ExplorationLoop/dose_launch.py dose_eval
```

清点原生和训练 Job 后，沿用训练环境执行 `dose_launch.py dose_analysis`，用 CPU 环境执行 `dose_plot.py` 生成曲线。核实报告后运行 `dose_archive.py`。原权重、样本序列和证明索引可在历史存档与本次归档间交叉核对。
