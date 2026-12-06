# REP-15-PORTFOLIO-2B 复现与归档

- `clock.json` 和 `jobs/` 记录带时区的绝对截止、进程树计时与回收。
- `source-contract.json`、`source-index.json` 和 `root-options.json` 保存来源范围、独立回放、物理前缀与 120/96 候选入口。
- `policy-plan.json` 固定 2A 模型权重、历史路由、原生二进制与身份。 `historic-parity.json` 和 `public-gate.json` 保存评分及公开不变性核验。
- `capacity.json` 是正式结果前根据已打开 2A 根测速的取舍，`root-plan.json` 是锁定正式入口与条件键。
- `condition-index.json` 记录外置条件分片。外置 `sts2-assets/experiment-logs/rep15-portfolio-2b/first/conditions/` 保留逐条件实际终局、动作带、C 与独立原生证明。
- `replay-index.json` 记录全量证明复核、耗时、异常和终局延迟。 `analysis.json`、`root-estimates.json` 保存固定剂量、自适应复评、G/B/W、分遭遇和战术案例索引。 `dose-and-decomposition.png` 汇总主面板剂量及分解。
- `assets.json` 和 `archive.json` 封存可恢复分片、核验与计时收据。

需安装工作区沿用的 CPU PyTorch 及冻结 Windows 原生资产。将时钟模板另存到新的实验目录，填入新的带时区绝对时间，并设置 `PORTFOLIO_SCALE_RUN` 为目录的后缀。新运行使用独立外置路径。

```powershell
python engine/ExplorationLoop/scale_portfolio_launch.py scale_portfolio_source
python engine/ExplorationLoop/scale_portfolio_launch.py scale_portfolio_run
python engine/ExplorationLoop/scale_portfolio_launch.py scale_portfolio_analyze
python engine/ExplorationLoop/scale_portfolio_plot.py
python engine/ExplorationLoop/scale_portfolio_archive.py
```

本次按运行中的资源和吞吐另在主队列运行期间启动 `scale_portfolio_tail` 与 `scale_portfolio_tail reserve`，独立 Job 收据和队列计划记录分配。

已有归档的分析可在独立工作副本通过 `python engine/ExplorationLoop/scale_portfolio_analyze.py` 重读外置核验分片，按原散列重新核对全部证明并重算估计。

## 中期停机与恢复

`interim-control.json` 和 Job 收据记录本次暂停。`resume-index.json` 按根列出已验收、缺失和需要单独重试的分片。已完成的分片仍使用原条件键和原生证明。

以后获得继续生产的授权时，先给新运行目录准备带新绝对时间的 `clock.json`，再设置对应的 `PORTFOLIO_SCALE_RUN`。运行 `python engine/ExplorationLoop/scale_portfolio_resume.py` 可在新目录接入已核验分片，保留本次原档。随后执行 `scale_portfolio_launch.py scale_portfolio_run` 续跑缺失分片。恢复预备步骤沿用原 120 根名册及两批条件键。
