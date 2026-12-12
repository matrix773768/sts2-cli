# OUTER-RL-2 / PROFILE-0 复核入口

[研究合同](../../docs/outer-rl-2-contract.md) · [执行架构](../../docs/outer-rl-2-architecture.md) · [结论与局限](../../docs/outer-rl-2-results.md) · [统计附表](evidence.md)

本目录是一次研究的代码、冻结清单和统计快照。正式策略、原生入口与上一轮账本沿用基点 `6baeba2a276ab1891ab04c57867ea7c61344dc60`。新模型只用于实验。所有原生轨迹、证明、逐局收据、训练经验和模型留在仓库同级的 `sts2-assets/experiment-logs/outer-rl-2/20261213-0001`。外置索引中的路径相对于 `sts2-assets`，每条记录含字节数和 SHA-256。旧资产按原轮次索引引用。

## 本地复核

在仓库根目录使用原 Windows Python 环境。需要旧研究目录和相应外置资产，保持 Python 断言启用。以下三条命令只读。第二条在第一条基础上重算全部文件哈希，检查各域的实际游戏种子，核对逐局收据、状态、发布数量及每份标准化证明。第三条恢复行为模型并抽查合法菜单的精确动作与概率，逐一比较确定性确认的实际轨迹和短带。它们复核已有证据，不再生成新跑局。

```powershell
python -X utf8 -B -u experiments/outer-rl-2/rl2_verify.py --index
python -X utf8 -B -u experiments/outer-rl-2/rl2_verify.py --index --all
python -X utf8 -B -u experiments/outer-rl-2/rl2_verify.py
```

只读统计可直接浏览下表所列文件。运行 `python -X utf8 -B experiments/outer-rl-2/rl2_tables.py` 会用仓内 JSON 和压缩汇总重新生成本目录的 `evidence.md`。压缩文件均为 gzip 包裹的 JSON。配对键 `X~Y` 表示 X 减 Y。差值用比例保存，文中换算为百分点。单臂有效分母可能不同，配对以双方均实结的开局为准。先看技术未决界，再将其与配对抽样区间区分。

## 证据导航

| 要查的问题 | 文件 |
|---|---|
| 身份、先导、主要比较、模型冻结 | [start](start.json) · [witness](witness.json) · [dose](dose.json) · [seal](seal.json) |
| 历史奖励、优化、恢复 | [history](history.json) · [checkpoints](checkpoints.json) · [recovery](recovery.json) |
| 分组、例外、全部非计时面板汇总 | [panels](panels.json) · [exceptions](exceptions.json) · [capability](capability.json.gz) |
| 两种主确认与追加营火复验 | [主比较](audit-paired.json) · [追加计划](camp-extra-plan.json) · [营火结果](camp-extra-results.json) |
| 追加采样与候选均分诊断 | [计划](replication-schedule.json) · [逐策略](replication-summary.json) · [配对](replication-paired.json) · [专项行为](replication-focus.json) |
| 同阶段满血对照 | [先导](stage-pilot-results.json) · [采样](stage-sample-results.json) · [确定性](stage-det-results.json) |
| 画像源、分区、覆盖 | [清单](profile-inventory.json) · [补充审计](profile-inventory-detail.json) · [RANK 覆盖](profile-coverage.json) |
| 画像与边际收益 | [损失及词表](profile-design.json) · [曲线](profile-fit.json) · [误差、翻转、选牌](profile-metrics.json) · [候选差](profile-delta.json) |
| 新八敌交叉检验 | [计划](profile-cross-plan.json) · [兑现](profile-cross.json) |
| 长期价值和连续部署 | [来源](long-data.json) · [折外](long-results.json) · [重拟合](deploy-train.json) · [部署冻结](deploy-freeze.json) · [部署结果](deploy-live-result.json) |
| 性能与校验 | [小样本](smoke-speed.json) · [重复](speed.json) · [单独开关](speed-factors.json) · [千局采样](speed-long.json) · [旧负载](speed-history.json) · [分组 CPU 负载](speed-cpu.json) |
| 预算、监管器及封存 | [总账](archive.json) · [逐文件索引](external-index.json.gz) |

## 生产依赖

下列脚本保留当次固定时间、开局域、输出位置和恢复语义。新一轮复生产时另设目录与时间窗，保持旧账本只读。重放本轮采样动作需保留完整开局编号，原生游戏种子另取低 32 位。历史资产沿用各自的冻结指纹。未决收据也有索引，不可用下一局替换。

1. `rl2_env.py` 绑定旧后端并分配独立目录，`watch` 启动监测。先用 `cohort.py` 和 `rl2_query.py` 做原生先导，`rl2_tests.py` 检查正负例，`rl2_history.py` 回算历史。
2. `rl2_campaign.py` 固定全部训练和主确认，依赖 `rl2_rollout.py`、`rl2_reward.py`、`rl2_train.py`。由 `rl2_audit.py` 按面板重算统计。`rl2_stage.py` 在已验证的固定楼层前缀上发出标准化请求。
3. `profile_inventory.py`、`profile_pack.py` 盘点并打包。`profile_fit.py`、`profile_metrics.py`、`profile_delta.py` 完成训练、噪声及目标收益分析。`profile_long_data.py`、`profile_long.py` 从旧自然和续跑轨迹构造独立折。`profile_live.py` 与 `deployment/cohort.py` 负责独立部署。
4. `rl2_replication.py` 和 `replica/cohort.py` 运行追加比较。`rl2_focus.py` 汇总行为，`rl2_camp.py` 补同域营火。`profile_cross.py` 从追加 Legacy 中固定新祖先并先封存预测，再运行均衡交叉检验。
5. 性能实验使用独立的 `timing/cohort.py`。`rl2_perf.py`、`rl2_timing.py` 检验同局精确复用和调度，`rl2_same_load.py` 重放旧 2,048 局负载。计时副本不进入学习或能力汇总。
6. `rl2_verify.py --record` 在归档前写入恢复见证。`rl2_seal.py` 核对所有检查点、收据、面板域和监管器，结束监测，再发布摘要与索引。归档后按上面的只读命令复核。`rl2_cpu.py` 用两轮索引中的监管记录重新生成仓内的 `speed-cpu.json`。
