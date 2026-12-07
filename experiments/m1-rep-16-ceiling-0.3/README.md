# CEILING-0.3 复现与证据索引

先准备 0.2 归档所引用的 v0.114.0 本机原版、公开 Advisor 词表和 EMA、Rust 冻结权重、原始 24 根及动作带。0.3 通过 `ceiling03_launch` 写入单独的研究目录。复现须使用新的 `CEILING02_REPRO` 标识，并将配置与探针复制到同名 `m1-rep-16-ceiling-0.3-repro-<标识>` 目录。副本的 `clock.json` 需填写带时区的新绝对 `run` 和 `deadline`。旧归档继续保留。

```powershell
$ceilingPaths = @('engine/InfraFast1','engine/ExplorationLoop') + @(Get-ChildItem engine -Directory | Where-Object Name -ne RunReview | ForEach-Object FullName)
$env:PYTHONPATH = $ceilingPaths -join ';'
$env:CEILING02_REPRO = 'verify-03'
$ceilingInput = 'experiments/m1-rep-16-ceiling-0.3'
$ceilingRun = "$ceilingInput-repro-$env:CEILING02_REPRO"
New-Item -ItemType Directory -Path $ceilingRun
Copy-Item -Path "$ceilingInput/*.cs", "$ceilingInput/*.rs", "$ceilingInput/*-plan.json", "$ceilingInput/clock.json" -Destination $ceilingRun
# Fill in the copied absolute deadline before starting a Windows Job.
python -m ceiling03_launch ceiling02_build official
python -m ceiling03_launch ceiling02_build c-host
python -m ceiling03_launch ceiling02_build auditor
python -m ceiling03_launch ceiling03_run fixed
python -m ceiling03_launch ceiling02_rules --leak
python -m ceiling03_launch ceiling03_native
python -m ceiling03_launch ceiling03_barrier
python -m ceiling03_launch ceiling03_barrier --full-belt
python -m ceiling03_launch ceiling02_pair --branches
python -m ceiling03_launch ceiling02_pair --branches-extra
python -m ceiling03_launch ceiling02_build auditor-plating
python -m ceiling03_launch ceiling02_build collector-plating
$env:CEILING03_PLATING = '1'
python -m ceiling03_launch ceiling02_pair --branches
python -m ceiling03_launch ceiling02_pair --branches-extra
python -m ceiling03_launch ceiling03_fresh produce
python -m ceiling03_launch ceiling03_fresh evaluate
python -m ceiling03_launch ceiling03_fresh terminal
python -m ceiling03_launch ceiling03_fresh retimed-fixed
Remove-Item Env:CEILING03_PLATING
python -m ceiling03_launch ceiling03_bench
& '../rep3e-build/venv/Scripts/python.exe' -m ceiling03_launch ceiling03_bench --matched-cuda
$env:CEILING03_RUN = '1'
python -m ceiling03_archive
```

| 证据 | 索引 |
| --- | --- |
| 原始根、候选及各阶段顺序 | `pilot-plan.json`，`fresh-plan.json` |
| 逐根策略动作带、根哈希、冷重放和终局 | `pair-*.json`，`target-*.json` |
| O96 实际候选、原版 C、真实终局及盲态回放收据 | `branches*.json` |
| 合法随机揭晓、满栏药水、原版规则字节码 | `random-barriers.json`，`potion-swap.json`，`native-il.json` |
| 同菜单 CPU 及 GPU FP32 | `cost.json`，`cost-cuda.json` |
| 新来源、生产点、引擎指纹及回收 | `fresh-production.json`，`build-*.json`，`jobs/`，`archive.json` |

`.private` 资产保存在外置核验目录。SN 评分进程只接收合法公开 OBS 帧、前一公开动作和决策计数。设备微基准只读已归档公开帧。所有原始入口 ID 及权重通过 SHA-256 对账。
