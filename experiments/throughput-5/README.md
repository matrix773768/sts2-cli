# THROUGHPUT-5 复现、核验与归档

基点 `816b8e80714a3c710f334726bfb8017d52b57edb`。外置根为 `../sts2-assets/experiment-logs/throughput-5/`。仓库保存来源与外置目录 SHA-256 索引，外置目录保存逐场 FULL、本机资源、请求时间线、失败测试与真实退出收据。

| 命令 | 用途 |
| --- | --- |
| `python -B experiments/throughput-5/run.py JOB pool fixed` | P 冻结面板 |
| `python -B experiments/throughput-5/run.py JOB unified fixed --slots 24` | U24，12 个宿主与共享 12 个 Rust 执行线程 |
| `run.py JOB unified fixed --slots 24 --trace` | 有界的真实 J-B/B40 前向就绪记录 |
| `run.py JOB unified fixed --slots 24 --actor-check --actor-profile --migrate` | 逐位 Actor、O96 与强制跨线程验证 |
| `supervise.py JOB tp5_faults` | 同管道多任务、队列压力、退出、写入中断 |
| `production.py run holdout sustained capacity` | 使用封存 `frozen-plan.json` 的主对照 |
| `diagnose.py slot-pressure actor-cost` | 12 槽实际生产诊断和按房型原生计时 |
| `tp5_metrics.py --figure` | 暖态、整 Job、阶段、房型与 P/E 曲线 |
| `tp5_metrics.py --replay trace-u12 trace-u24 trace-u32` | 对真实模型到达时刻的离线重放 |
| `supervise.py JOB tp5_audit -- OUTPUT` | 旧读验逐场复算摘要并核对完整非计时证据 |
| `seal.py verify` | 验证外置索引及退出收据 |

断流后沿用已有外置根，先检查当前 Job 的唯一启动与退出收据。已结束且逐场 SHA-256 通过的块可重复调用阶段入口复用。仍在执行或异常结束的 Job 提交保持原编号和输出目录，备份后才能用新的编号执行需要补齐的范围。未写完证据及仅有终局的数据由原 FULL 读取器区分，有效库存以通过核验的原子发布收据为准。

[合同](../../docs/throughput-5-contract.md) · [架构](../../docs/throughput-5-architecture.md) · [实测](../../docs/throughput-5-results.md)
