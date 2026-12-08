# REP-20-OUTER-1 研究索引

- [研究合同](../../docs/m1-rep-20-outer-1-contract.md) · [架构与设计差异](../../docs/m1-rep-20-outer-1-architecture.md) · [设计备忘原文](../../docs/m1-rep-20-outer-design-notes.md)
- [冻结规模](allocation.json) · [来源隔离](source-isolation.json) · [敌人原生机制表](enemy-native.json) · [CPU 工程验收](engineering-cpu.json) · [CUDA 工程验收](engineering-cuda.json)
- [训练名单](plan-train.json.gz) · [开发名单](plan-dev.json.gz) · [独立确认名单](plan-confirm.json.gz) · [边际专项名单](plan-marginal.json.gz)
- [训练冻结](training-freeze.json) · [训练曲线与恢复点](training-progress.json) · [Best 与 Latest 指纹](model-sealed.json)
- [独立结果](confirmation-analysis.json) · [逐 Query 预测及两折参考](confirmation-predictions.json.gz) · [最终研究报告](../../docs/m1-rep-20-outer-1-results.md)
- [对照模型配对差](absolute-paired.json) · [公开入口性能与典型案例](sealed-supplement.json) · [终局延迟见证](ending-witnesses.json) · [备忘链接核验](design-notes-audit.json)
- [完整外置指纹](external-index.json.gz) · [归档与 Job 复验](archive.json)

运行依赖为冻结的 v0.113.0 原生采集器、独立证明器、B2-NBC、REP-5 和 B-XL@32000，并使用新冻结的 A10 出生规则目录。大文件保存在相邻 `sts2-assets`，每个目录项及正式模型均可按 SHA-256 恢复。确认与边际标签在 Best 发布后进入计分器。工作器使用项目 Windows Job 和绝对硬截止。

研究推理入口为 `python engine/BuildValue/infer_bv.py <public-query.json>`。输入提供公开构筑及地区、幕、难度、公开地图 Boss、已完成普通战斗数与合法 Query 列表。结果含死亡概率、存活条件净战损和派生终局 HP。该入口用于研究，不负责选牌、升级和地图路线。
