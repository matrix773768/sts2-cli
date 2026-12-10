# THROUGHPUT-1.2 复现与证据

[研究合同](../../docs/throughput-1.2-contract.md) · [结果](../../docs/throughput-1.2-results.md)

在带有本轮已验收上游资产的 Windows 环境运行。每次传入带时区的截止时间与新 Job 名。

```powershell
python -B experiments/throughput-1.2/affinity_run.py repeat-pe12 PE12 fixed --deadline DEADLINE
python -B experiments/throughput-1.2/affinity_run.py repeat-default Default-12 extension --menus 40 --deadline DEADLINE
python -B experiments/throughput-1.2/seal.py --verify
```

每个 `launch.json` 冻结布局和实际名单规模，`result.json` 保存每个工作器及两个原生子进程的读回证据。`resources.json` 保留增量追加字节和观察器开销，Windows Job 收据保存采样与进程退出。逐场证据沿用上游原子发布，按 `lane-*.jsonl` 及其文件指纹读取。`screen-summary.json`、`selection.json`、`sustained-summary.json` 和离线 `sustained.html` 记录选择、吞吐和窗口。全部文件引用相对于 `sts2-assets`，外置归档索引与 SHA-256 随仓库提交。
