# REP-13-SEARCH-1 复现与归档

各作业在 Windows Job 内按 `clock.json` 的绝对时间停止。原始分片位于相邻 `sts2-assets/experiment-logs/rep13-search-1/first`，工程二进制在 `sts2-assets/engine-builds/rep13-search-1`，R 检查点在 `sts2-assets/checkpoints/rep13-search-1`。指纹索引中的相对路径以 `sts2-assets` 为基点。

在独立研究副本使用新的绝对截止。以下命令从仓库根运行。正式源入口和先导之后的 `allocation.json` 绑定全部队列。可复用已原子落盘的路线、主批、开发复评和重放分片。

```powershell
python -X utf8 engine/SharedReveal/shared_launch.py shared_build
python -X utf8 engine/SharedReveal/shared_launch.py shared_source
python -X utf8 engine/SharedReveal/shared_launch.py shared_produce pilot
python -X utf8 engine/SharedReveal/shared_launch.py shared_build fixture
python -X utf8 engine/SharedReveal/shared_launch.py shared_gate
python -X utf8 engine/SharedReveal/shared_launch.py shared_produce main
python -X utf8 engine/SharedReveal/shared_launch.py shared_fit
python -X utf8 engine/SharedReveal/shared_launch.py shared_battle
python -X utf8 engine/SharedReveal/shared_launch.py shared_retro
python -X utf8 engine/SharedReveal/shared_diagnose.py
python -X utf8 engine/SharedReveal/shared_report.py
```

`production-main.json` 保留所有入口结果与选择标记。`feature-index.json` 给出训练和验证身份。`fit-primary.json` 保存两臂学习曲线、预测与主批阈值对照。`offline-selection.json` 保存主样本锁定的单一候选或零选择。`offline.json` 保存独立复评及下一批恢复核验。`battle.json` 和 `search0-diagnostic.json` 各自保存整场与历史开发诊断。详细配对轨迹与原生核验随外置分片保存。
