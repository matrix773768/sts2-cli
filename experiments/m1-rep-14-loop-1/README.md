# LOOP-1 实验归档

[冻结合同](../../docs/m1-rep-14-loop-1-contract.md) · [结果](../../docs/m1-rep-14-loop-1-results.md) · [总计划](../../docs/m1-rep-14-loop-plan.md)

- `fresh-source.json`、`source-catalog.json` 与每代计划保存公开训练入口、来源世界与指纹。每个固定代际名单由所有研究臂共享。
- `engineering.json` 保存原生先导、优化器精确复放、CPU 数值对照及 FIX/LOOP 的下一代权重验收。`formal-design.json` 保存正式剂量和时间预算。
- `gen-*-{研究臂}-production.json` 与 `gen-*-{研究臂}-learning.json` 保存生产模型、续策、真实终局、各类原生核验、训练权重及采样序列。外置路径相对于 `../sts2-assets`。
- `generation-progress.json`、`screen-*.json`、`final-selection.json` 与 `final.json` 保存完整代际、实际 O96 搜索战斗、latest/best 及完整开发复核。固定历史预测与迁移诊断见 `analysis.json`、`historical-diagnostic.json` 和 `drift.json`。
- `jobs/`、`assets.json` 与 `archive.json` 保留进程树回收、阶段用量及文件指纹。
- `clock-extension.json`、`initial-budget.json` 与 `extension-result.json` 保留用户授权后的目标、原时间截点和延长实际终点。

复现使用新的 `LOOP1_RUN` 和其输出目录中有时区的 `clock.json`，字段可参考本次账本。启用既有 CPU Python 作为原生工作器，GPU 训练沿用已验收的 `rep3e-build` 环境。完成的物理分片按策略与入口指纹复用，未完成代从上一代已保存的学习器与优化器恢复。对照正式吞吐使用新的输出目录。

```powershell
$env:LOOP1_RUN='reproduction'
$env:LOOP1_WORKER_PYTHON=(Get-Command python).Source
$env:TEMP2B_COMPAT_SITE=(python -c "import site;print(site.getsitepackages()[-1])")
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
$taskPython='../rep3e-build/venv/Scripts/python.exe'
python -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_source
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_cycle pilot-prod
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_cycle pilot-fit
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_cycle run
$env:LOOP1_EXTEND='1'
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_cycle extend
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_drift
& $taskPython -X utf8 engine/ExplorationLoop/loop1_launch.py loop1_analysis
python -X utf8 engine/ExplorationLoop/loop1_archive.py
```

复现延长阶段时，将授权的目标和新截止写入该运行的 `clock-extension.json`。在原 Job 完全回收后开启 `LOOP1_EXTEND`。归档前将报告、学习曲线及所有截止线的正式收据放入对应目录。训练权重及生产身份指纹贯穿每代，latest 始终是连续学习链的下一代起点。
