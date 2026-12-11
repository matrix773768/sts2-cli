# THROUGHPUT-7 复现与外置证据

[合同](../../docs/throughput-7-contract.md) · [架构](../../docs/throughput-7-architecture.md) · [结果](../../docs/throughput-7-results.md) · [外置资产指纹](archive.json)

外置资产在 `../sts2-assets/experiment-logs/throughput-7/`。逐战计划记录包含实际搜索坐标、每根物理转移与墙钟、已选路径长度、实际终点核对和可追溯证书。固定面板保留 144 个新 FULL 发布，以及原生动作分类的公开见证。自然证据引用 THROUGHPUT-4 的六条已认证跑局。

```powershell
python -B experiments/throughput-7/seal.py verify
python -B experiments/throughput-7/plan_audit.py --job plan-audit-replay
python -B experiments/throughput-7/natural_history.py --job natural-history-replay
$deadline = [DateTimeOffset]::Now.AddMinutes(10).ToString("o")
python -B experiments/throughput-7/trace_fixed.py trace-replay --deadline $deadline
```

复跑需使用新 Job 名。主诊断使用原生分类器输出首拦截与实际帧公开字段，逐场以原 FULL 摘要验收。
