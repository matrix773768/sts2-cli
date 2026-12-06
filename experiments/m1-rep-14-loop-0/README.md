# LOOP-0 实验归档

[冻结合同](../../docs/m1-rep-14-loop-0-contract.md) · [结果](../../docs/m1-rep-14-loop-0-results.md) · [总计划](../../docs/m1-rep-14-loop-plan.md)

- `root-roster.json` 包含扫描口径、候选根和源战斗身份。`pilot-plan.json` 和 `formal-plan.json` 固定公开根与样本数。
- `pilot.json`、`formal.json` 指向事前候选菜单与条件续战原始分片，保存原生动作带、实际 C、条件世界键、终局结算、独立核验证明和耗时。
- `cost-plan.json`、`cost.json` 保存相同菜单的两次反序吞吐实验、O32 生成预算旁证及写盘成本。`legacy-witness.json` 对照旧 A32 与 O32 实际首动作。
- `analysis.json` 保存聚合结果。`analysis-rows.json.gz` 投影出成对候选误差、主批选路、独立复评和原生覆盖，保留来源世界。
- `jobs/` 保存绝对截止、退出、树回收和资源账本。`archive.json` 固定归档身份。`assets.json` 的外置路径相对于 `../sts2-assets`。

复现使用新的 `LOOP0_RUN`，在相应 `experiments/m1-rep-14-loop-0-<RUN>/clock.json` 写入具有时区的 `start`、`production`、`safe`、`deadline` 及 `base`。沿用同一已验收 CPU 环境和 `assets.json` 冻结资产。依次运行以下受 Windows Job 监督的入口。

```powershell
python -X utf8 engine/ExplorationLoop/loop_launch.py loop_scout
python -X utf8 engine/ExplorationLoop/loop_launch.py loop_labels pilot
python -X utf8 engine/ExplorationLoop/loop_launch.py loop_labels formal
python -X utf8 engine/ExplorationLoop/loop_launch.py loop_cost
python -X utf8 engine/ExplorationLoop/loop_launch.py loop_analyze
python -X utf8 engine/ExplorationLoop/loop_archive.py
```

`loop_labels` 重启时保持原根名单及条件键，原子完成的分片可复用。独立测速需要新输出目录以保留真实生产和写盘时间。
