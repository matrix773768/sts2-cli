# PORTFOLIO-5B 复现与证据索引

- `source-contract.json`、`source-index.json` 记录新世界范围、历史隔离与逐批原生源重放。`entrance-plan.json` 指向 `entrances.json.gz`，其中保存按预定规则锁定的真实物理前缀与独立源回放索引。`natural-pool.json.gz` 保留未选入入口。
- `policy-lock.json` 固定 5A 模型、阈值、五教师权重、策略合同和 84 个公开见证。`engineering-probe.json` 索引旧开发病例上的二进制等价与独立重放。
- `battle-index.json` 指向全部外置 `routing` 与 `battles` 分片。先原子写入公开选择和分数，再调度战斗。每个战斗分片保留完整原生动作、终局、重验材料、终止性和实际开销。入口阶段异常及未验真路线单列。
- `analysis.json` 指向逐场五策略配对，并保存世界聚类区间、死亡、耗药、分遭遇、逐场配对分布和部署测速。外置 `benchmark` 保存逐臂单策略交错实跑、吻合的主面板指纹及单独计时。
- 在原时钟仍有效的运行中，按 `python engine/ExplorationLoop/verify_portfolio_launch.py verify_portfolio_source`、`python engine/ExplorationLoop/verify_portfolio_launch.py verify_portfolio_battle` 的顺序恢复。已通过指纹的分片复用，旧运行不重新抽样。进程回收后运行 `python engine/ExplorationLoop/verify_portfolio_report.py`。
- 外置目录为同级 `sts2-assets/experiment-logs/rep15-portfolio-5b/first`。`archive.json` 保存结算账本、指纹与回收收据，`assets.json` 保存外置完整索引。封存目录受启动器保护。
