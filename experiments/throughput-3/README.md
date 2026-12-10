# THROUGHPUT-3 复现入口

研究基点 `0037dea1da5d7682eed4cdb7ab27b19043b1d472`。在仓库根用本机 Python 3.10 x64，复用已归档的 EK 收集器、S 证明器及冻结面板。大型证据在 `../sts2-assets/experiment-logs/throughput-3/`，见 `archive.json` 和 `external-index.json.gz`。原生扩展唯一输入是已解析的冻结 JSON 证据，运行时身份在 `projector-v3/artifact.json`。

| 入口 | 执行 |
| --- | --- |
| `build_host.py NEW_ID` | 用本机已有离线工具链构建到新目录，保留 Python ABI、源文件及二进制指纹 |
| `run_host.py NEW_JOB A fixed --deadline TIMESTAMP` | 原宿主、EK 与 S，带服务进程、原生探针、存储保护及退出收据 |
| `run_host.py NEW_JOB D holdout --queue 1 --deadline TIMESTAMP` | 冻结联合候选的独立 144 场留出，默认 12 工作者 |
| `run_host.py NEW_JOB D extension --queue 1 --menus 40 --deadline TIMESTAMP` | 同名单 3,200 场持续块 |
| `run_host.py NEW_JOB D extension --queue 1 --menus 72 --menu-skip 20 --deadline TIMESTAMP` | 另一祖先段的 5,760 场容量块 |
| `run_host.py NEW_JOB D extension --queue 1 --menus 20 --deadline TIMESTAMP` | 有界发布候选，排空纳入计时 |
| `metrics_host.py NEW_REPORT production- --figure` | 分阶段、角色和完整窗口的性能及监控结果 |
| `audit_host.py NEW_AUDIT fixed- holdout- production- capacity-` | 旧读取器逐场独立复验、比对完整非计时证明并输出核验标签 |
| `projection_probe.py NEW_REPORT` | 固定 FULL 证据的投影对象、临时内存和原摘要等值诊断 |
| `recovery.py NEW_JOB` | 独立进程故障、重复记录和实际队列背压 |
| `compact_inventory.py NEW_JOB fixed-a-first fixed-a-last fixed-c-first fixed-c-last` | 离线增量格式试验及逐字节还原 |
| `seal_host.py verify` | 复验仓库归档与外置文件索引 |

要求每次运行使用唯一名称，给出带时区且尚未到期的截止时间并依次执行各对照块。`A/P/B/C/Q/D/E/F` 各路径的证据身份和候选选择见 [合同](../../docs/throughput-3-contract.md)、[架构](../../docs/throughput-3-architecture.md) 及 [结果](../../docs/throughput-3-results.md)。
