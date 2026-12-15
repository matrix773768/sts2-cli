# OUTER-REPLAY-0 固定世界工程先导

本目录对应 2026-12-15 的一次性批次 `experiment-logs/outer-replay-0/pilot01`，以 `a0ef953` 为基点。完整原生轨迹、条件报价与短带、恢复状态和训练入口保存在同级资产库 `sts2-assets`。这里保存实现、聚合表、路径摘要、权重和指向外置证据的 SHA-256。研究结果只衡量给定预算下可反复回退的固定世界求解。

[合同](../../docs/outer-replay-0-contract.md) · [执行补充](../../docs/outer-replay-0-execution.md) · [架构与边界](../../docs/outer-replay-0-architecture.md) · [完整结果](../../docs/outer-replay-0-results.md)

## 只读复核

从仓库根目录用 Python 3.10 或更高版本执行。第一条只用标准库，第二条还核对同级资产库中的原始文件。

```powershell
python -B experiments/outer-replay-0/verify_results.py
python -B experiments/outer-replay-0/verify_results.py ../sts2-assets
```

复核默认启用断言。对照发布清单，重建祖先分区、预算内标记、四阶段顺序、每个配对统计、世界表和见证索引，确认负例、监督隔离及进程回收。带资产根参数时沿引用逐项校验完整收据与载荷，包括早期面板复验后沿用的部分。这里不重新运行游戏。独立原生 FULL 和调度重建已在生产及封存期间执行。需要定位具体失败时按以下顺序查找。

1. `results/manifest.json` 列出其余轻量证据的哈希。`resources.json` 提供每个监督任务的代码指纹清单、日志、峰值与回收记录。
2. `results/engineering/` 包含预分配世界、后端身份、A–B–A 实测、剂量先导、拒绝与断点记录、同入口战斗诊断。`development4` 是最终开发面板，早期隔离批次不追加计分。`frontier` 和 `progress` 是事后选取的工程诊断。`holdout` 是冻结后的陌生世界测试。
3. 每张面板的 `worlds.csv` 一行对应一个原始世界与一种方法。`baseline_*` 是各方法自行付费的首条无干预路径。`best_hit` 是依序击败的必打 Boss 数。`at_*` 按累计核秒标记完整首胜、存在可能改变结果的未决分支或预算内未解。`hits_*` 为相应检查点的最深击破阶段。`unexpanded` 是停下时仍保留的未试合法边数，含越过上限才完成的工作。
4. `report.json` 给出配对、曲线、房型和遭遇分解。`records.json.gz` 含实际配置、分组、每条尝试的核秒、展开、改选、来源、逐场战斗、监督特征及文件哈希。`groups[].summary.path` 相对资产根目录，所指结果文件中 `receipts[index]` 指向该条收据，再由 `file` 定位原始包。只通过 `origin` 回溯原始物理路径。不要把被选中的诊断轨迹号与实际父地址混淆。
5. `paths.json.gz` 记录独立从头重算的全部胜路及各组一条深层失败，包括祖先链、局外动作、资源变更、构筑和真实战斗。`sources.json` 关联原始回读和独立复演结果。`learning` 保留开发权重与独立误差。训练特征只取 `training.features`，不能将含种子、选择原因或特权信息的整条记录作为公开输入。

## 实现索引

| 文件 | 用途 |
|---|---|
| `rp_env.py`、`rp_worlds.py`、`rp_plan.py` | 一次性批次保护、原生种子折叠、资源边界及预分配 |
| `rp_build.py`、`rp_extension.rs`、`rp_lab.py` | 隔离构建、原生动作与预览、实际路径及内部样本证明 |
| `rp_smoke.py`、`rp_query.py`、`rp_dose.py` | 前缀分叉、逐敌人条件战斗与独立键方向检查 |
| `rp_archive.py`、`rp_run.py` | 物理父链与构筑分组、菜单选择、后缀、计费、原子发布与恢复 |
| `rp_refusal.py`、`rp_native_reject.py`、`rp_regression.py`、`rp_repro.py` | 复现技术拒绝、验证已执行前缀及隔离错误画像 |
| `rp_readback.py`、`rp_witness.py`、`rp_test.py`、`rp_cutoff_review.py` | 回读、选择重建、从头重算与回归 |
| `rp_frontier.py`、`rp_tactical.py`、`rp_progress.py`、`rp_late.py`、`rp_gate.py` | 独立工程诊断与同入口战斗对照 |
| `rp_model.py`、`rp_fit.py`、`rp_transfer.py`、`rp_prediction.py`、`rp_channels.py` | 公开表征、祖先加权拟合、冻结与未见世界配对测试 |
| `rp_report.py`、`rp_publish.py`、`verify_results.py` | 账本、轻量交付和只读复算 |

生产入口绑定当时的 Windows Job、时间、历史依赖和唯一批次目录。保留所有旧收据及其封存标记。新的授权需要另建批次、预算、独立祖先及代码指纹。历史研究脚本的绝对截止时间和资产路径不适合直接用于下一轮。

开发、独立留出和 F 的冻结脚本可以和本次提交逐文件核对。早期 `frontier` 工程诊断发生在原生拒绝处理定稿前，`rp_native_reject.py`、`rp_plan.py`、`rp_query.py` 和 `rp_run.py` 后续有修改。其原始版本指纹见清单，早期载荷、选择回读与独立见证仍在。该项复算仅检查已留存的证据和汇总，不声称最终版源码能逐字节重新生产这一早期版本。
