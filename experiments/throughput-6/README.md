# THROUGHPUT-6 复现与证据

[研究合同](../../docs/throughput-6-contract.md) · [架构](../../docs/throughput-6-architecture.md) · [实测报告](../../docs/throughput-6-results.md) · [外置证据指纹](archive.json)

封存证据位于 `../sts2-assets/experiment-logs/throughput-6/`。保留固定面板、逐场 FULL 证据及收据、完整非计时摘要、计量、独立留出、构建源、二进制与清理账本。实验日志中的原生池吞吐为完整证据已发布的统计。所有复跑需在新的研究目录指定唯一 Job 名。

```powershell
python -B experiments/throughput-6/seal.py verify
$env:TP6_REPLAY = "my-reproduction"
$env:TP6_REPLAY_START = [DateTimeOffset]::Now.ToString("o")
python -B experiments/throughput-6/tp6_config.py initialize
python -B experiments/throughput-6/build.py
python -B experiments/throughput-6/tp6_config.py repeat-p p fixed --profile
python -B experiments/throughput-6/tp6_config.py repeat-x actor fixed --score-rows indexed --profile
python -B experiments/throughput-6/audit.py repeat-audit repeat-p repeat-x
```

计量基线使用 `p`，候选 X 使用 `actor --score-rows indexed`。 `audit` 仅计量重复而执行原前向，`shadow` 会比较缓存与原前向并核对同键世界，`condition` 单测初始化复用。 `build.py --name native-trace --trace` 和 `tp6_config.py JOB reference fixed --trace` 复现统一时间轴诊断。在封存目录只读查看 `metrics.json`、`comparisons.json`、`lifecycle-summary.json` 和  `witnesses.json`。硬件速度档、CPU 时间和吞吐按每个 Job 的实际收据呈现。
