# THROUGHPUT-1 复现与收据

[合同](../../docs/throughput-1-contract.md) · [结果](../../docs/throughput-1-results.md) · [架构](../../docs/throughput-1-architecture.md)

实验目录 `sts2-assets/experiment-logs/throughput-1` 保留冻结面板、原生派生构建、逐场证明、故障及 Windows Job 收据。`archive.json` 绑定 SHA-256 索引和保留文件。复验在已有资产上完成。

```powershell
python -B experiments/throughput-1/archive.py --verify
python -B experiments/throughput-1/organize.py recovery fixed-main
```

进度恢复先读原 Job 的 `launch.json`、`lane-*.jsonl`、日志及 `jobs/*.json`。若仍在运行，继续查看原 Job。恢复扫描只读识别最终 gzip、校验语义摘要、列出未提交片段。分析行按预先冻结的原生 case ID 配对；单次诊断和重复轮次都保留自己的运行身份。

`tp1_entry.py` 接收唯一运行名及带时区的未来截止时间。复现时使用已核验资产的原研究名称作为参照，并为运行指定新目录。下列 `DEADLINE` 用实际带时区时间替代。

```powershell
python -B experiments/throughput-1/tp1_entry.py my-p0 bench --deadline DEADLINE -- fixed --workers 6 --arms AFMMFA
python -B experiments/throughput-1/tp1_entry.py my-fixed bench --deadline DEADLINE -- fixed --workers 6 --arms ABPCLSTTSLCPBA --fresh-check --verifier verifier-bound
python -B experiments/throughput-1/tp1_entry.py my-faults faults --deadline DEADLINE
```

| 臂 | 输送与缓存 |
| --- | --- |
| A / F | 冻结文件、实际带与短带两次 RPC。F 启用已有 PERF-1 计时 |
| M / D | 计时派生版文件，两次 / 合并 RPC |
| B | 冻结文件、单场一个请求 |
| P / C | 单场一个长度前缀管道请求，分别使用完整 JSON / 共享字段 JSON |
| L | 在 C 上，只有发生入口失配才启动原生世界 |
| S / T | 在 L 上，跨战斗的只读原生祖先窗口最多 8 / 32 |
| O / U | 隔离 O96 诊断。O 分段计时，U 另查重复输入与物理状态 |

正常面板的请求参数和冻结 FULL 入口由文件索引约束。派生构建只在本轮研究目录中执行，归档保留每一版实际参与试验的源文件和二进制身份。临时构建产品清理之后，复用已封存可执行文件即可复验。
