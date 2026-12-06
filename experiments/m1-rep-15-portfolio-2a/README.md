# REP-15-PORTFOLIO-2A 复现与证据索引

- `clock.json` 固定原运行绝对时间。Windows Job 收据位于 `jobs/`。
- `source-contract.json`、`source-index.json` 记录全部新来源与原生回放，`root-plan.json` 固定 27 个入口、物理前缀和 A/B 条件键。
- `policy-plan.json` 固定五个策略、历史映射与引擎指纹。 `historic-parity.json`、`public-gate.json` 保存冷复现、公开入口和隐藏扰动对照。
- `condition-index.json` 记录生产分片。外置 `sts2-assets/experiment-logs/rep15-portfolio-2a/first/conditions/` 含逐条件终局、实际动作带与逐路线独立原生证明。
- `replay-index.json` 是分片复验、故障与可见终局延迟索引。 `root-estimates.json` 和 `analysis.json` 保存单根和分组估计、选择复评及计算成本。
- `assets.json`、`archive.json` 封存外部指纹和工作器回收收据。

在兼容 Windows 工作区可从仓库执行以下命令。分析阶段可直接重读原归档的分片；阶段生产需复制实验目录中的时钟模板到新实验路径，填入新的带时区绝对时间，并将 `PORTFOLIO_PILOT_RUN` 设为与目录后缀一致的新运行名。新运行的外置分片路径与原账本隔离。

```powershell
python engine/ExplorationLoop/pilot_portfolio_launch.py pilot_portfolio_source
python engine/ExplorationLoop/pilot_portfolio_launch.py pilot_portfolio_run
python engine/ExplorationLoop/pilot_portfolio_launch.py pilot_portfolio_analyze
python engine/ExplorationLoop/pilot_portfolio_archive.py
```

原归档复验可在独立副本直接执行 `python engine/ExplorationLoop/pilot_portfolio_analyze.py`，以现有指纹对每条完整条件结果重新核对原生证明及配对身份。
