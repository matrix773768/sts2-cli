# THROUGHPUT-7.1 复现入口

主实验使用冻结 X、隔离 Q 调度以及同一 S 独立证明和 D 原子发布。文档见 [合同](../../docs/throughput-7.1-contract.md)、[架构](../../docs/throughput-7.1-architecture.md) 和 [结果](../../docs/throughput-7.1-results.md)。

`archive.json` 绑定本次使用的模型、旧读取器面板、构建源、Job 收据和外置清单。`external-index.json.gz` 内的路径均以并列的 `sts2-assets` 目录为根。`labels` 中的原有文件逐场保留。历史困难面板不复制进本轮目录，分类表保留旧索引指纹。

从仓库根目录用项目原 Python 环境运行。新的实跑需提供唯一 Job ID 和 `--deadline`，使用带时区的未来时间，在磁盘和时间合同内启动。保留已封存的 `native-v3` 与原 Job 目录。

```powershell
python -B experiments/throughput-7.1/tp71_seal.py verify
python -B experiments/throughput-7.1/tp71_audit.py archive history-replay
python -B experiments/throughput-7.1/tp71_audit.py diagnostic fixed-diagnostic --output search-process-replay
python -B experiments/throughput-7.1/tp71_build.py --build native-replay
```

`tp71_run.py JOB ARM PANEL --build native-replay --deadline TIME` 使用已验证的构建输入。`ARM` 可用 `x`、`q`、`diagnose`、`meter-q`，对应冻结对照、快路径、固定面板 O96 插桩和固定面板快路径计数。`PANEL` 可用 `fixed`、`holdout`、`extension`。生产配对增加 `--menus 24 --skip 20`。`tp71_validate.py REPORT JOB [...]` 用旧读取器重算原 FULL 语义指纹并核对结果。`tp71_summary.py` 汇总前缀里程碑和同名单祖先配对，`--pair X Q` 指定两臂。历史诊断输出、每场战斗证据和 Job 收据可独立读取。
