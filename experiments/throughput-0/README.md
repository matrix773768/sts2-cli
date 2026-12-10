# THROUGHPUT-0 复现入口

[合同](../../docs/throughput-0-contract.md) · [结果](../../docs/throughput-0-results.md) · [路线图](../../docs/throughput-roadmap.md)

运行环境与 RANK-1 相同。认证的引擎、对照模型、菜单、历史 FULL 证明保存在 `sts2-assets`。本目录只跟踪复现代码和外置索引。后续复查无需重新采集或编译。

```powershell
python -B experiments/throughput-0/archive.py --verify
```

`archive.json` 绑定本轮面板、分析、清理账本及压缩文件索引。索引按 `sts2-assets` 的相对路径列出每个保留文件的长度和 SHA-256。证明、真实输入及首差均可从索引定位。

| 外置目录 | 内容 |
| --- | --- |
| `panel` | 冻结 144 个条件、候选及历史来源，收集端和证明端指纹 |
| `prod1`, `prod6`, `prod6b`, `prod12`, `phased6` | 当前入口冷暖、并发与阶段切分。每场 `repN-XXX.json.gz` 为完整重放证据 |
| `cache-check`, `uncached`, `proof-pair` | 缓存差与实际带/短带两 RPC 和一 RPC 对照，保留 FULL |
| `capture2`, `focus` | 真实评价器请求和复算 B/C 所需的报价。仅对本地指纹已验收的采集文件使用 Python pickle |
| `actor-wire`, `actor-capture` | 单次附加采集构建及原生 Actor 输入、动作映射和 logits |
| `c-*-clean`, `actor-*-clean` | 隔离运行 FP32 曲线、逐宽度等价性和首差 |
| `analysis.json`, `cleanup.json` | 同场分解、存储、离线队列和保留资产账 |

`entry.py` 需要新的运行目录名和带时区的未来截止时间。回放直接读取已冻结的 `panel/panel.json`。底层进程放进 Windows Job，进程退出收据随该运行目录保存。以下命令用 `DEADLINE` 替代实际截止时间。

```powershell
python -B experiments/throughput-0/entry.py repeat-6 replay DEADLINE 6 plain 144 2
python -B experiments/throughput-0/entry.py repeat-phase replay DEADLINE 6 phased 144 2
python -B experiments/throughput-0/entry.py repeat-bundle replay DEADLINE 6 proof-toggle 144 4
python -B experiments/throughput-0/entry.py repeat-jb-b40 inference DEADLINE value cuda
python -B experiments/throughput-0/entry.py repeat-actor inference DEADLINE actor cpu
```

`value` 测 J-B/B40，`actor` 测对真实原生特征的 Actor 复现。`cpu` 走当前 Python 的 PyTorch。`cuda` 由现有 `rep3e-build/venv` 提供。`proof-toggle` 的四遍顺序为两 RPC、合批、合批、两 RPC，第一遍包含启动。汇总使用原本轮运行目录。当复验分析代码时，原归档已绑定的 `analysis.json` 可供结果对照。
