# REP-15-PORTFOLIO-3-NIGHT 复现与证据

- `clock.json` 记录最终 600 分钟授权的带时区绝对时钟，`jobs/` 保存各阶段的实际活动工作器、CPU、内存和回收收据。
- `teachers.json` 与 `teacher-parity.json` 固定五位教师及原生工具。 `scout-index.json`、`diagnosis-options.json`、`diagnosis-plan.json` 和 `diagnosis-engineering.json` 保存已打开来源、实际物理根、条件键、菜单和边界验证。
- `diagnosis.json`、`diagnosis-predictions.json` 和 `branch.json` 保存独立选择、复评、战术效果及 P/E/STOP 决策。外置 `sts2-assets/experiment-logs/rep15-portfolio-3-night/first/3a` 保存逐条件终局、原生动作带、逐 C 和独立证明。
- `training-source-*`、`training-roster-*` 和 `training-production.json` 保存分块来源隔离、未决分片、配对标签、票选和原生证明索引。外置 `3b/waves`、`3b/trials`、`3b/wave-labels` 使用同一来源序列和原子分片。
- `learning-plan.json`、`fit-index.json`、`fit-*` 和 `battle-*` 保存统一输入、学习轨迹、检查点、优化器、开发复核和配对动作。 `assets.json`、`archive.json` 封存外置资产。
- 本地入口为 `python engine/ExplorationLoop/night_portfolio_launch.py night_portfolio_scout`，再执行同一入口及 `night_portfolio_diagnosis`。`night_portfolio_campaign.py` 等待已启动的诊断，按冻结分支推进后续阶段并做本地提交。复现实验需在新 `PORTFOLIO_NIGHT_RUN` 对应目录中先设置绝对时钟，原产物保留在本次路径。
