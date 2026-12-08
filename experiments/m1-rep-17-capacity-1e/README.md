# CAPACITY-1E 复现

从包含完整 CAPACITY-1 独立归档的工作树运行。保留同级的历史资产和现有 PyTorch CUDA venv。 [研究合同](../../docs/m1-rep-17-capacity-1e-contract.md)

```powershell
python -X utf8 -u engine/CapacityExtension/e_schedule.py
```

调度器让生产、精简 C 缓存、训练、开发、确认和路由分别以独立 Windows Job 运行。主实验使用 `first`，可行的续扩容使用 `large`，只生产后续经验时使用 `reserve`。所有步骤共用 CAPACITY-1 的原 12 小时时钟。每个工作阶段也可使用 `e_job.py` 独立恢复。\
`e_produce` 接收原料与分支证明并恢复按波次落盘的生产收据。\
`e_cache` 核对 N4 和新 Hard 的输入，抽取公开 C 薄缓存。\
`e_train` 恢复各臂原子训练状态。\
`e_evaluate` 与 `e_confirm` 分别使用历史开发和新独立面板。\
`e_route` 使用预先冻结的 Hard 开发代表。\
`e_large_confirm` 比较三种数据规模下的共同剂量检查点。

最终报告、预算决策、共同剂量、源世界新经验和实际原生证明在各自运行目录。老 C 主参考续策保留原资产身份；组内标签由原生实际结算兑现。
