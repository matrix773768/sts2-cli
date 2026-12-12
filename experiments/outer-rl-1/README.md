# OUTER-RL-1

[结果](../../docs/outer-rl-1-results.md) · [合同与选拔规则](../../docs/outer-rl-1-contract.md) · [执行架构](../../docs/outer-rl-1-architecture.md) · [能力、分叉和资源详表](evidence.md)

| 证据 | 文件 |
|---|---|
| 起点、正式策略及已验收的原生二进制 | [启动身份](start.json) · [正式入口等值性](parity.json) |
| 分叉、原生重放、逐家族审计 | [训练入口](first_wave.py) · [原生轨迹](continuations.py) · [证明复核](audit_run.py) · [全批次统计](panels.json) |
| 权重、交叉验证和两轮经验来源 | [全部模型及其指纹](models.json) · [第二轮采集父策略](second-parent.json) |
| 开发和主选择 | [第一轮及更新后的开发结果](development.json) · [最终封存](selection.json) |
| 主确认行为、配对差、死亡地点和典型牌组 | [能力分布](capability.json) · [主比较](final-paired.json) · [阶段迁移与首差](stages.json) |
| 匹配营火的辅助检验 | [预定规则](ablation-plan.json) · [实际剂量](ablation-dose.json) · [前半配对](ablation-paired.json) |
| 追加探索性复验 | [追加条件](replication-plan.json) · [后半及合并比较](replication.json) |
| 运行、资源与回收 | [归档](archive.json) · [外置文件 SHA-256 索引](external-index.json.gz) |

外置文件相对于工作区的 `sts2-assets`，根目录为 `experiment-logs/outer-rl-1/20261212-0733`。每个面板的 plan.json 给出起点、模型和干预设置。种子收据绑定同名压缩包，worlds[0] 保存基准，后续条目保存各自的单步干预。inputs 按原生步号索引共同公开题面。tape 是实际原生动作带，verified.tapes 是逐报价的条件键和短动作带，verified.rejected 保存显式拒绝的条件，verified.digest 绑定运行时完整搜索及报价记录。对照组均采用逐开局验证。技术异常详见 panels.json 和外置目录 failures、quarantine。

运行入口依次为 orl_job.py、telemetry.py、cohort.py --pilot 4、first_wave.py、logged_cards.py、iterate.py、finalists.py、ablate.py、replicate.py、stage_pairs.py、orl_seal.py、evidence.py。计时和 Job ID 绑定本次实验。复现实验须使用新的外置目录和时限。模型为可读参数表，岭回归由正规方程直接求解，无迭代优化器状态。加载对应 JSON 后，以 choice.decide 绑定当前原生菜单即可在研究回调中推理。
