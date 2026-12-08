# REP-20-OUTER-2 研究索引

- [任务合同](../../docs/m1-rep-20-outer-2-contract.md) · [架构、标签与探索口径](../../docs/m1-rep-20-outer-2-architecture.md) · [结果报告](../../docs/m1-rep-20-outer-2-results.md)
- [硬截止](clock.json) · [上游与数据隔离](lineage.json) · [工程先导](pilot.json) · [工程验收](engineering.json) · [事前冻结](production-freeze.json)
- [采集器](native-collector.json) · [独立证明器](native-proof.json) · [训练名单](plan-train.json) · [开发名单](plan-dev.json) · [确认名单](plan-confirm.json)
- [训练轨迹](production-train.json) · [开发轨迹](production-dev.json) · [确认轨迹](production-confirm.json) · [训练覆盖和入口兼容性](inventory-train.json) · [开发库存](inventory-dev.json) · [确认库存](inventory-confirm.json)
- [训练标签](labels-train.json) · [开发标签](labels-dev.json) · [确认标签](labels-confirm.json) · [优化冻结](training-freeze.json) · [训练与开发曲线](training-progress.json) · [Best 和 Latest](model-sealed.json)
- [独立确认、廉价参照及候选配对差](confirmation-analysis.json) · [封存后公开推理复验](sealed-inference-check.json) · [外置资产索引](external-index.json.gz) · [作业回收记录](archive.json)

研究产物使用仓库同级 `sts2-assets`。索引内的路径相对此资产根，按字节数及 SHA-256 核验。轨迹分片同时保留探索概率、公开原始状态、动作带、实际战斗和独立满血 Boss 测试。未决样本、合法候选和未访问候选的身份保留在各自账本。模型权重、优化器、采样器和 PyTorch 随机状态各自可恢复。

复现依赖 v0.113.0 原生采集与证明构建、B2-NBC、B-XL@32000、REP-5、冻结 BV64、仓库 CPU Python 与带 CUDA 的训练 Python。原生配方见 [ov_native.py](../../engine/OuterValue/ov_native.py)。持久分片管线支持在正式来源生产时预计算训练分区和开发分区的标签。

```powershell
python engine/OuterValue/ov_paths.py ov_native collector
python engine/OuterValue/ov_paths.py ov_native proof
python engine/OuterValue/ov_paths.py ov_collect pilot 128 8
python engine/OuterValue/ov_collect.py freeze
python engine/OuterValue/ov_paths.py ov_collect training_sources
```

在项目 CUDA Python 中通过 `ov_paths.py` 启动 `ov_labels train --watch`、`ov_labels dev --watch` 和 `ov_train`。工程先导运行 `ov_labels pilot` 与 `ov_check`。正式确认在 `model-sealed.json` 出具后，先以 CPU Python 运行 `ov_collect confirm 512 8`，随后以项目 CUDA Python 运行 `ov_labels confirm` 与 `ov_eval`。当前研究目录已经定稿。重现实验使用独立路径、绝对截止和分区计划，历史资产只读。

公开推理入口为 `python engine/OuterValue/ov_infer.py <public-menu.json>`。输入包括 `public` 公开构筑和场景、`nodes` 地图 DAG、`options` 原生候选合法绑定及确定性投影、`kind` 菜单类别、`behavior` 整数百分比、`floor` 已完成楼层数、`total` 公开终点。它返回全部公开候选的多步和长期研究预测。部署仍由正式策略入口负责。
