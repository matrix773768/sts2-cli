# PORTFOLIO-5A 证据与复现

- `data-audit.json` 固定 3-NIGHT 父清单和五个冻结教师，并索引原生公开入口恢复、五教师共同条件结算、独立重放和排除账本。外置训练文件保留原始条件键、父分片引用及选入/排除关系。没有 G 的完整入口仍可训练。
- `learning.json` 指向模型、预处理、每折训练内选择、折分预测和 MLP 学习曲线。`frozen-predictions.json` 在读取 2B 结算前锁定 84 个入口上各路由的预测、选项及训练内优先路线。
- `evaluation.json` 保存各面板原始收益、K64 兑现率、死亡、耗药及世界聚类配对区间。外置 `frozen-panel-outcomes.json.gz` 保存两批实际结算与已冻结选项。
- 在原绝对时钟内，可按 `python engine/ExplorationLoop/route_portfolio_launch.py <stage>` 运行。阶段依次为 `route_portfolio_data`、`route_portfolio_fit`、`route_portfolio_eval`。安全停止后用 `python engine/ExplorationLoop/route_portfolio_report.py` 归档。已封存目录由启动器保护。
- 外置路径为同级 `sts2-assets/experiment-logs/rep15-portfolio-5a/first`。`assets.json` 和 `archive.json` 保存文件指纹与 Windows Job 回收收据。历史数据沿父资产路径引用。
