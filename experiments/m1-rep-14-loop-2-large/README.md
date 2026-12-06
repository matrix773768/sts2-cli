# REP-14-LOOP-2-LARGE 归档与复现

[冻结合同](../../docs/m1-rep-14-loop-2-large-contract.md) · [结果](../../docs/m1-rep-14-loop-2-large-results.md)

`formal-design.json` 锁定名义配额、先导报价、生产标签和开发规则。`entrance-audit.json` 与 `fresh-source.json` 保存隔离和原生入口证据。`pilot-*.json` 和 `jobs/` 包括先导恢复及首次失败收据。每代生产回执索引预先写入的入口波次、原生动作带和独立证明，并标明选中根、评分候选、条件键和名义槽位。每代 `before` 与 `learning` 账本区分前瞻预测及当代拟合。`screen`、`final-selection` 及 `final.json` 保存实际 O96 开发结果。`assets.json` 中的外置路径相对于相邻 `sts2-assets`。

复现为 `LOOP_LARGE_RUN` 创建新运行名，在对应实验目录配置新的绝对 `clock.json`，保持同一原生资产及开发面板。阶段工作器使用 Windows Job。

```powershell
$env:LOOP_LARGE_RUN='reproduction'
$env:LOOP1_WORKER_PYTHON=(Get-Command python).Source
$env:TEMP2B_COMPAT_SITE=(python -c "import site;print(site.getsitepackages()[-1])")
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
$taskPython='../rep3e-build/venv/Scripts/python.exe'
python -X utf8 engine/ExplorationLoop/large_launch.py large_source 4096
& $taskPython -X utf8 engine/ExplorationLoop/large_launch.py large_pilot
& $taskPython -X utf8 engine/ExplorationLoop/large_launch.py large_cycle
& $taskPython -X utf8 engine/ExplorationLoop/large_launch.py large_analysis
python -X utf8 engine/ExplorationLoop/large_archive.py
```

完整权重含 AdamW、采样器及随机状态。失败诊断保留原始收据，完成的原生分片仅在同策略和同入口指纹时复用。若主任务留下完整末代评测待核验，可在同一运行目录用 `large_cycle final` 独立执行固定复核。

原生停止后可使用同一运行的 `large_launch.py large_failure` 回收并核对未完成代的分片，复现失败的原入口。追加 `control` 使用冻结 J-B 在相同物理入口复跑，追加 `witness` 读取已归档的公开候选和评分，汇总推迟终局的次数。
