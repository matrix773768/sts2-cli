# REP-20-OUTER-4 研究索引

- [原始合同](../../docs/m1-rep-20-outer-4-contract.md) · [架构和信息边界](../../docs/m1-rep-20-outer-4-architecture.md) · [结果报告](../../docs/m1-rep-20-outer-4-results.md)
- [运行时钟](clock.json) · [模型与来源锁](source-lock.json) · [独立原生收集器](native.json) · [工程验收](engineering-acceptance.json) · [候选验收](candidate-acceptance.json)
- [原 OV64 先导计划](plan-pilot.json) · [先导证据](play-pilot.json) · [先导分析](analysis-pilot.json) · [选择规则](selection-rules.json) · [新版接管冻结](scope-lock.json)
- [先导简报](../../docs/m1-rep-20-outer-4-pilot.md) · [同批追加选牌诊断](analysis-pilot-card.json)
- [共享训练重标注](labels-train.json) · [开发重标注](labels-dev.json) · [历史确认重标注](labels-confirm.json) · [历史预测诊断](historical-analysis.json)
- [共同初始化和优化](training-freeze.json) · [完整学习曲线和恢复状态](training-progress.json) · [两臂封存](model-sealed.json)
- [新版筛选计划](plan-screen.json) · [筛选证据](play-screen.json) · [筛选分析](analysis-screen.json) · [最终读出及规模锁定](screen-selection.json)
- [原确认名单](plan-confirm.json) · [用户缩减记录](confirm-amendment.json) · [实际 1,024 局确认名单](plan-confirm-amended.json) · [原生确认](play-confirm.json) · [配对确认分析及分歧案例](analysis-confirm.json) · [Boss 入口能力](boss-entries.json)
- [外置资产索引](external-index.json.gz) · [归档和 Windows Job 回收](archive.json)

外置路径均相对于同级 `sts2-assets`。各 `play-*.json` 的外置分片保存完整真实动作带、原生结果、各局部菜单与独立证明。各 `analysis-*.json` 附完整世界级统计与分歧案例的证据指纹。训练恢复文件包含两臂、优化器和公共采样随机数。所有原生工作器通过 `engine/OuterPolicy/op_paths.py` 的绝对截止 Windows Job 入口运行。
