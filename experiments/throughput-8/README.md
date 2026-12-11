# THROUGHPUT-8 复现与外置证据

[合同](../../docs/throughput-8-contract.md) · [架构](../../docs/throughput-8-architecture.md) · [结果](../../docs/throughput-8-results.md)

`archive.json` 和 `external-index.json.gz` 绑定冻结配置、独立收集器与证明器、行动带、原生条件收据、实验名单及资源。外置路径以与本仓库并列的 `sts2-assets` 为根。已封存文件只读复验。复跑使用新 Job 名和未来带时区的 `--deadline`，同一任务不要重启仍有活动工作器的 Job。

```powershell
python -B experiments/throughput-8/tp8_seal.py verify
python -B experiments/throughput-8/tp8_build.py collector native-q8-replay
python -B experiments/throughput-8/tp8_build.py proof verifier-s8-replay
python -B experiments/throughput-8/tp8_panel.py natural-replay --workers 8
```

- `tp8_run.py JOB ARM fixed --profile root` 运行同一标准化开发面板。`tp8_regression.py` 核对冻结的固定面板记录。
- `tp8_run.py JOB ARM natural --profile counts` 使用已冻真实 HP 面板。`--input` 可指向另一个经认证的名单文件夹，`--build`、`--proof` 指向隔离构建。
- `tp8_validate.py REPORT JOB ...` 用独立读取器重新核对 FULL 证据、候选及预算。`tp8_results.py REPORT O96 VARIANT ...` 汇总配对能力与分阶段 CPU。全新自然开局用 `tp8_natural_run.py`，其比较给 `tp8_results.py` 传 `--natural`。
- `tp8_mechanism.py` 冻结同根恢复和独立合法条件世界。`tp8_independent_audit.py` 复读能力面板触发根并定位需要精确恢复的分叉。
- `tp8_capacity.py` 读取原困难容量名单和 FULL 索引，建立独立于能力库的性能负载。所有性能变体使用原 Q/S/D。

主实验名称、起止时间、磁盘保护账本、异常和已发布 FULL 分片保留在外置目录。正式策略、模型和训练库存按原合同运行。
