# REP-20-OUTER-3 研究索引

- [夜间任务合同](../../docs/m1-rep-20-outer-3-contract.md) · [实现与证据口径](../../docs/m1-rep-20-outer-3-architecture.md) · [结果报告](../../docs/m1-rep-20-outer-3-results.md)
- [实际启动与硬截止](clock.json) · [冻结上游和来源隔离](lineage.json) · [新采集器](native-collector.json) · [独立证明器](native-proof.json)
- [历史训练复用](reuse-bv1.json) · [OUTER-2 自然和 Boss 资产复用](reuse-ov2.json) · [独立来源名单](fresh-world-plan.json) · [自然来源证据](fresh-sources.json)
- [工程先导](battle-pilot.json) · [GPU 先导](training-probe.json) · [生产窗口和取样规则](production-freeze.json) · [新增标签逐批证据](production-progress.json)
- [覆盖补充规则](supplement-freeze.json) · [覆盖补充批次](supplement-progress.json)
- [独立训练世界扩展规则](training-world-freeze.json) · [新世界批次](training-world-progress.json) · [机制名称和确认支持复核](mechanism-alias-audit.json)
- [开发](battle-dev.json) · [新独立确认](battle-confirm.json) · [选牌与升级专项](battle-marginal.json) · [遗物专项](battle-relic.json)
- [训练冻结](training-freeze.json) · [开发曲线和恢复状态](training-progress.json) · [模型封存](model-sealed.json) · [独立结果](confirmation-analysis.json)
- [完整外置资产索引](external-index.json.gz) · [Windows Job 与回收证明](archive.json)

外置路径相对于同级 `sts2-assets`。单批分片保留请求、标签、原生证明、状态和计时。`production-progress.json` 记录每批事前计划及外置证据的 SHA-256。`model-sealed.json` 的 Best 用于独立推理，Latest 包含匹配优化器、采样器和 PyTorch 随机状态。正式部署入口继续采用原策略配置。

监督入口是 `engine/BuildValueScale/bs_paths.py`。复现时先建自己的运行时钟、隔离分区及资产目录，再运行 `bs_native collector`、`bs_native proof`、`bs_reuse` 和 `bs_collect fresh`。用 `bs_plans panels` 冻结独立查询，用 `bs_collect pilot` 提供严格原生吞吐和 Boss 进度证据。项目 CUDA Python 运行 `bs_train --probe`。`bs_collect train` 按绝对生产停止线追加批次。正式固定库存训练使用 `bs_train`，在模型签署后执行 `bs_analysis`。历史研究目录是只读恢复依据。
