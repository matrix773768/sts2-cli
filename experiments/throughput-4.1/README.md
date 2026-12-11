# THROUGHPUT-4.1 复现与归档

基点 `16d53f6788b77603cf948b6289a9abbda9cc5dff`。外置根目录为 `../sts2-assets/experiment-logs/throughput-4.1/`，保留固定探针、供电与核心监控、逐场 FULL、Windows Job 收据、角色工时、对照指标和清理记录。仓库归档记录这些文件的 SHA-256。

- `python -B experiments/throughput-4.1/run.py probe-a baseline fixed` 调用冻结的 A 后端核对 144 场固定面板。
- `python -B experiments/throughput-4.1/run.py capacity-a baseline extension --menus 72 --skip 20` 采用原困难面板。P 使用新的 Job ID 和 `pool` 后端。
- `python -B experiments/throughput-4.1/measure.py` 重算阶段、滚动窗口和同名单比较。
- `python -B experiments/throughput-4.1/audit.py` 在本轮绝对截止时间内调用独立旧读取器，逐场核对完整非计时证据和冻结合约。
- `python -B experiments/throughput-4.1/seal.py verify` 校验完整归档、上游指纹及真实退出收据。

[合同](../../docs/throughput-4.1-contract.md) · [结果](../../docs/throughput-4.1-results.md) · [SHA-256 归档](archive.json)
