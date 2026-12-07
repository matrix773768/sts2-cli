# CEILING-0.2 复现与凭证

在 Windows 研究分支仓库根目录运行。使用已冻结的 CEILING-0/0.1 外置依赖、5C 局外模型、Rust 本地离线工具链和本机合法 v0.114.0 安装。检查每个索引的 `path`、`sha256`、`bytes`。资产路径相对于工作区内的 `sts2-assets`，不需要访问历史封存入口。

研究启动器读取 `clock.json` 的 `run` 绝对截止。使用 `CEILING02_REPRO` 将新收据和外置日志写入独立目录。先复制下列配置与探针源码，在副本中设置新的 `run`、`deadline` 绝对时间。原始证据和收尾标记继续保留在原目录。

```powershell
$ceilingPaths = @('engine/InfraFast1','engine/ExplorationLoop') + @(Get-ChildItem engine -Directory | Where-Object Name -ne RunReview | ForEach-Object FullName)
$env:PYTHONPATH = $ceilingPaths -join ';'
$env:CEILING02_REPRO = 'verify-01'
$ceilingInput = 'experiments/m1-rep-16-ceiling-0.2'
$ceilingRun = "$ceilingInput-repro-$env:CEILING02_REPRO"
New-Item -ItemType Directory -Path $ceilingRun
Copy-Item -Path "$ceilingInput/*.cs", "$ceilingInput/*.rs", "$ceilingInput/world-plan.json", "$ceilingInput/clock.json" -Destination $ceilingRun
# Set the absolute deadline in the copied clock.json before launching.
python -m ceiling02_launch ceiling02_build collector
python -m ceiling02_launch ceiling02_build auditor
python -m ceiling02_launch ceiling02_build official
python -m ceiling02_launch ceiling02_build rules
python -m ceiling02_launch ceiling02_build rule-host
python -m ceiling02_launch ceiling02_build c-host
python -m ceiling02_launch ceiling02_produce
python -m ceiling02_launch ceiling02_rules
python -m ceiling02_launch ceiling02_rules --leak
python -m ceiling02_launch ceiling02_pair 24
python -m ceiling02_launch ceiling02_pair --branches
python -m ceiling02_archive
```

| 索引 | 含义 |
| --- | --- |
| `clock.json`、`world-plan.json` | 原始截止、自然开局和入口选取规则 |
| `build-*.json` | 构建及官方程序集的固定指纹，紧凑后端副本设定 |
| `production.json` | 24 个来源、原始 JB-114 全幕轨迹及冻结根索引 |
| `pair-*.json` | 工程先导阶段收据，24 根以最终索引为准 |
| `branches.json`、`rules.json` | O96 选定分支，以及 8 项原版规则差分 |
| `leakage.json` | 使用实际研究宿主、协议标志和官方扰动套件的收据 |
| `jobs/`、`archive.json` | Windows Job 回收和外置原始证据索引 |

`first-rust.private.json.gz` 与对应 `official.private.jsonl` 是首次差分见证。`receipt.private.json.gz` 包含完整映射后的动作带、根哈希、公开帧哈希、原生结果及评分计时。`turn-boundary.private.jsonl` 来自单独原版验证构建，只用于回合间 C 点检查。带 `.private` 的数据含完整物理信息，全部保留于评测审计进程之外置资产，只通过脱敏索引引用。
