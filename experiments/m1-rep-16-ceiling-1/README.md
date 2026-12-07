# CEILING-1 复现与证据

在工作区保留 0.3 固定证据和隔离构建，以及 CEILING-0 的本机原版程序集、官方 Observer、词表与 EMA 固定资产。所有权重、原生程序集及动作带的外置索引均按字节 SHA-256 核验。原生私有账本与可交给评分进程的公开观察分别保存。封存目录不可继续写入。

使用新的 `CEILING02_REPRO` 标识创建 `m1-rep-16-ceiling-1-repro-<标识>`，复制 `clock.json` 并按实际时钟更新全部绝对时间。先导阶段有旧入口，正式产出另走冻结的来源和顺序。

```powershell
$ceilingPaths = @('engine/InfraFast1','engine/ExplorationLoop') + @(Get-ChildItem engine -Directory | Where-Object Name -ne RunReview | ForEach-Object FullName)
$env:PYTHONPATH = $ceilingPaths -join ';'
$env:CEILING02_REPRO = 'rep16-check'
$ceilingRun = "experiments/m1-rep-16-ceiling-1-repro-$env:CEILING02_REPRO"
New-Item -ItemType Directory -Path $ceilingRun
Copy-Item -Path 'experiments/m1-rep-16-ceiling-1/clock.json' -Destination $ceilingRun
# Set the timezone-aware start, run and deadline in the new clock.json before launch.
python -m ceiling1_launch ceiling1_panel produce
python -m ceiling1_launch ceiling1_eval repair
python -m ceiling1_launch ceiling1_eval preflight
python -m ceiling1_launch ceiling1_panel profile
python -m ceiling1_launch ceiling1_eval branches fixed
python -m ceiling1_launch ceiling03_barrier
python -m ceiling1_launch ceiling02_rules --leak
python -m ceiling1_launch ceiling1_eval throughput
python -m ceiling1_launch ceiling1_eval freeze
python -m ceiling1_launch ceiling1_eval evaluate
$env:CEILING1_RUN = '1'
$env:CEILING03_PLATING = '1'
python -m ceiling1_stats
python -m ceiling1_launch ceiling1_witnesses
python -m ceiling1_archive
```

| 入口 | 证据 |
| --- | --- |
| 全量来源、正式面板、独立备用 | `source-plan.json`、`production.json`、`panel.json` |
| 策略与执行冻结 | `execution-plan.json`、`clock.json`、`jobs/` |
| 既有阻断与回归 | `repair-*.json`、`preflight-*.json`、`branches-fixed.json`、`random-barriers.json`、`leakage.json` |
| 正式源顺序、逐根动作带、独立原版证明 | `launch-*.json`、`cohort-*.json`、`outcome-index.json` |
| 工作器与逐阶段秒数 | `throughput.json`、`jb-profile.json`、`statistics.json` |
| 配对结果、失败与复盘 | `statistics.json`、`unverified.json`、`review-index.json` |
| 外置资产校验与回收 | `archive.json` |
