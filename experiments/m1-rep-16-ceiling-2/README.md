# CEILING-2 复现与证据索引

保留 CEILING-1 和 0.3 的原版宿主、EMA、词表、隔离 Rust 二进制、冻结策略权重和原生见证。外置文件的路径、长度和 SHA-256 见各收据。原生私有证明与模型可读取的公开观察分开存放。

采用新的 `CEILING02_REPRO` 标识来复现。复制 `clock.json` 至独立的 `m1-rep-16-ceiling-2-repro-<标识>` 目录，并设置带时区的本次开始、工作器硬截止及绝对截止。已封存目录不可作为执行输出。

```powershell
$paths = @('engine/InfraFast1','engine/ExplorationLoop') + @(Get-ChildItem engine -Directory | Where-Object Name -ne RunReview | ForEach-Object FullName)
$env:PYTHONPATH = $paths -join ';'
$env:CEILING02_REPRO = 'recheck'
$run = "experiments/m1-rep-16-ceiling-2-repro-$env:CEILING02_REPRO"
New-Item -ItemType Directory -Path $run
Copy-Item 'experiments/m1-rep-16-ceiling-2/clock.json' -Destination $run
# Set new clock values in the copied JSON before using the worker launcher.
python -m ceiling2_launch ceiling2_source pilot
python -m ceiling2_launch ceiling2_study jb pilot
python -m ceiling2_launch ceiling2_study panel pilot
python -m ceiling2_launch ceiling2_inverse pilot
python -m ceiling2_launch ceiling2_pair pilot
python -m ceiling2_launch ceiling2_rules
python -m ceiling2_launch ceiling2_study scale
python -m ceiling2_launch ceiling2_source formal
python -m ceiling2_launch ceiling2_study jb formal
python -m ceiling2_launch ceiling2_controls task-c formal
python -m ceiling2_launch ceiling2_controls tracker
python -m ceiling2_launch ceiling2_study panel formal
python -m ceiling2_launch ceiling2_study pairing-lock
python -m ceiling2_launch ceiling2_pair formal
python -m ceiling2_launch ceiling2_resources SN formal
python -m ceiling2_launch ceiling2_resources JB formal
python -m ceiling2_launch ceiling2_solo
$env:CEILING2_RUN = '1'
$env:CEILING03_PLATING = '1'
python -m ceiling2_stats
python -m ceiling2_archive
```

| 证据 | 索引 |
| --- | --- |
| 同源世界、先导规模和自然分层 | `source-plan.json`、`scale.json`、`panel.json` |
| 全部来源及物理前缀 | `jb-formal.json`、`sn-formal.json`、`full-sn-status.json` |
| 冻结身份与验证合同 | `pairing-lock.json`、`control-task-c.json`、`control-boss-tracker.json` |
| 反向桥接、历史首差 | `inverse-*.json`、`historical-*.json` |
| 正式动作带、独立重放、探针 | `started-formal-*.json`、`pair-formal-*.json`、`review-index.json` |
| 构筑增长 | `construction-*-formal.json` |
| 配对统计、缺失幅度和交互 | `statistics.json`、`outcome-index.json`、`unverified.json` |
| 工作器、异常收据和外置指纹 | `jobs/`、`archive.json` |
