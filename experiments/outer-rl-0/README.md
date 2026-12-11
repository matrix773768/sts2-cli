# OUTER-RL-0

研究对象为前两幕自然开局上的局外 Actor-Critic。[结果与研究判断](../../docs/outer-rl-0-results.md) · [研究合同](../../docs/outer-rl-0-contract.md) · [架构与验证](../../docs/outer-rl-0-architecture.md) · [行为详表](behavior.md) · [离线训练曲线](../../../sts2-assets/experiment-logs/outer-rl-0/20261211-2328/analysis/training-curves.html)

| 证据 | 入口 |
| --- | --- |
| 自然世界、冻结剂量、共同种子和 FULL 计数 | [生产冻结](production-freeze.json) · [逐面板索引](panels.json) |
| 两幕菜单、初始概率、关闭接管等值性 | [原生先导](acceptance.json) |
| 同一原生步实际改选、优化器断点继续 | [动作带首差](action-witness.json) · [恢复见证](resume-witness.json) |
| 第一幕终止构筑正例和第二幕终止 Query 拒绝 | [Boss 测试见证](boss-witness.json) |
| 冷启动原生重放与分数运算独立重算的逐步双臂奖励 | [64 局账本](reward-witness.json.gz) · [独立计算](reward_witness.py) |
| 全代权重、父模型、优化器状态、经验指纹与分层漂移 | [检查点索引](checkpoints.json) · [训练曲线数据](training-curves.csv) |
| 各臂资源、战损、遭遇、卡牌暴露、选择及构筑实例 | [能力表](capability.json) · [各代训练行为](training-behavior.json) |
| 共同种子区间、未决范围、分层战损和首差 | [配对比较](paired.json) |
| 资产指纹、资源采样与回收 | [归档](archive.json) · [逐文件 SHA-256](external-index.json.gz) |

所有外置路径相对于工作区的 `sts2-assets`。打开逐面板目录，每个 `SEED.receipt.json` 绑定一个压缩世界文件。世界内 `rows` 包含原生前后公开状态、菜单及掩码，`model_requests` 绑定实际行为概率与冻结模型，`reward` 包含前缀、时间差分、回报及触顶位置，`proof` 包含独立原生带与 B/C 条件证明。旧 `ov.p` 来自禁用原生 ε 的候选生成步骤，实际 Actor 行为概率读 `model_requests[].behavior_p`。

Legacy 面板的 `mode=legacy` 选择封存原收集器并关闭全部局外回调，共用宿主虽加载初始化参数，实际请求计数为零。训练共享仅发生在首代。后续两臂的原生首差见[生产轨迹分歧](production-divergence.json)，分区及 Adam 更新步数见[血缘复核](lineage.json)。

`rl_backend.py` 从封存源码生成研究收集器。`block.py` 按自然世界收据恢复，`rl_ppo.py` 从父检查点恢复优化器与采样状态。`campaign.py` 按冻结批次依次运行。`analyze.py` 读取完整封存面板，单参数输出分布，两个面板参数输出后者相对前者的配对区间。具体恢复前应核对 Job 身份、封存状态和绝对截止时间。正式生产二进制和模型索引见[后端身份](backend.json)。
