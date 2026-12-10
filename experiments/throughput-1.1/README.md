# THROUGHPUT-1.1 复现与资源账

[合同](../../docs/throughput-1.1-contract.md) · [结果](../../docs/throughput-1.1-results.md) · [性能路线图](../../docs/throughput-roadmap.md)

现有可执行文件取自 THROUGHPUT-0/1 封存资产。新增的是测量、配对分析和只读 Windows 采样。新运行指定唯一 Job 目录名和带时区的截止时间。

```powershell
python -B experiments/throughput-1.1/archive.py --verify
python -B experiments/throughput-1.1/stability_entry.py repeat-fixed campaign --deadline DEADLINE -- fixed --workers 6 --arms ASSA
python -B experiments/throughput-1.1/stability_entry.py repeat-sustained campaign --deadline DEADLINE -- inventory --workers 6 --arms ASSA --probe
python -B experiments/throughput-1.1/stability_entry.py repeat-probes probes --deadline DEADLINE -- --samples 3
python -B experiments/throughput-1.1/stability_entry.py repeat-proofs historical_proofs --deadline DEADLINE -- --workers 4
```

证据在 `sts2-assets/experiment-logs/throughput-1.1`，含 `freeze-v2/panel.json.gz`、每工作器逐场收据、独立 FULL gzip、阶段及 Job 时间、系统采样、固定探针及分析文件。`analysis/sustained.html` 与 `analysis-extra/extension.html` 是离线交互图，包含每分钟的原生、FULL 检查、最终标签发布速率、CPU 账、工作器尾部、整机 P/E 核利用率。历史语义审计根据原生条件键和四候选索引回读 RANK-1 的独立 FULL 证据，再与当前收据摘要比较。外置索引及文件 SHA-256 随仓库归档。断流后以相同 Job 的 `launch.json`、日志及退出收据确认状态。已发布场次可从 `lane-*.jsonl` 和相同 case 的压缩对象核验。
