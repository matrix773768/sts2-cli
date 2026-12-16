# OUTER-REPLAY-6 · 固定菜单研究环境

[合同](../../docs/outer-replay-6-contract.md) · [研究架构](../../docs/outer-replay-6-architecture.md) · [实测结果与限制](../../docs/outer-replay-6-results.md)

## 不启动原生程序即可使用

在仓库根运行，保留 Python 断言。环境和小表检查只用标准库。最后一条另需 NumPy，实际重新拟合 Q 并逐项比对提交时的七个公开策略。运行不写入研究目录，不连接网络。建议 Python 3.10 及以上。

完整仓库已含所需编码器。若单独提取此目录，`draft6.py` 与 `verify6.py` 仍可独立运行。要运行 `refit6.py` 或下方使用模型的示例，还需保留同一版本的 `experiments/outer-replay-3/rp_features3.py` 和 `experiments/outer-replay-4/rp_vector4.py`，相对目录不变。加载已有 V0 权重与重拟合 Q 均无需 PyTorch 或本机战斗资产。

```powershell
python -B experiments/outer-replay-6/draft6.py
python -B experiments/outer-replay-6/verify6.py
python -B experiments/outer-replay-6/refit6.py
```

下面的例子放在本目录执行。`Archive` 由外层控制，策略函数只能获取 `observe()` 的返回值。不要把题目 ID、完整 Episode、结果表或后缀传给策略。返回分数的顺序和菜单展示顺序一致。动作 0、1、2 是三张具体牌，3 是跳过。下一菜单由固定记录给出，选择决定真实入库版本。每个观察都是副本。牌组视图沿用公开编码器对起点牌的排序，追加牌按领取顺序排列，原生战斗始终按原始实例顺序重建。

```python
from draft6 import Archive, archive
from public6 import Value, ranker

bank = Archive()
world = bank.worlds("train")[0]
env = bank.episode(world)
weights = archive("models.json.gz")
q = ranker(weights["frozen"]["Q"], Value(weights["warm"]["model"]))
sequence = env.play(q)
print(sequence, len(env.deck))
rows = bank.lookup(world, sequence, "paired")
print(None if rows is None else sum(r["won"] for r in rows) / len(rows))

# 从已测量的训练记录重建一条序列。控制器在终点才用战果。
source, actions, tag, measured = next(bank.training())
recorded = bank.episode(source, len(actions))
for action in actions:
    recorded.step(action)
assert recorded.done and bank.lookup(source, recorded.sequence, tag) == measured
print(tag, recorded.sequence, len(measured), sum(r["won"] for r in measured))
```

示例中 Q 在第一个训练世界选择 `(2, 2, 1, 1)`，该组合在 paired 中未测量，返回 `None`。第二段演示已有实测的情形。查询只支持完全相同的动作序列和命名域。`training()` 只遍历训练分区的 two、paired、repeat 三组，共 376 份测量、2,256 场战斗。开发、留出和追加诊断不进入训练。`episode(world, 2)` 仅打开前两道菜单，只有注册的四道题有穷举数据。归因依赖固定起点、固定奖励和指定续策。某一题上的最强序列没有公开策略真值的地位。

训练冻结后，双菜单另外做了全空间独立复测。指定 `two-fresh` 查询。模型训练迭代器不包含它。[四题结果](results/two_fresh.csv) · [逐键数据与首选锁](results/two_fresh.json.gz)。由 `rp_dual6` 生成。独立原生链的逐条复核和资源表由 `rp_chain_audit6` 生成，包含 [case16](results/native_case16.csv)、[case48](results/native_case48.csv)、[hold4](results/native_hold4.csv)、[hold16](results/native_hold16.csv) 和 [hold48](results/native_hold48.csv)。

## 资料索引

| 资料 | 含义 |
|---|---|
| [分区与排除](results/allocation.csv) · [菜单](results/menus.csv) · [原生起点与选项](results/problems.json.gz) · [冻结设计](results/design.json.gz) | 原生动作带用来源指纹定位。`display`、`stored`、`historical_add` 分别为展示、固定起点入库、当时真实领取。跳过不追加。实例定位使用世界、菜单和选项，保留原始 UID 与起点有序牌组 |
| [主测量](results/outcomes.json.gz) · [补充诊断](results/shadow_outcomes.json.gz) · [逐终点](results/endpoints.csv) · [补充终点](results/shadow_endpoints.csv) | 种子、序列、阶段、敌人、战斗键、策略键、逐键击破、进度、兑现 HP、状态与动作哈希。数据包不含构造未来菜单所需的完整原生历史 |
| [训练输入](results/pairs.json.gz) · [动作对](results/pairs.csv) · [交互](results/interactions.csv) · [独立复核](results/interaction_check.csv) | 前缀、随后四条完整选择、同敌同键差与标准误。`first` 和 `repeat` 对应独立批次。双菜单交互以双跳过为第四格 |
| [权重](results/models.json.gz) · [公开决定](results/public.json.gz) · [开发](results/development.csv) · [学习曲线](results/learning_curve.csv) · [留出排序](results/held_rank.csv) | 输入只取当时已公开的状态。开发比较的是单点动作加固定后续。留出排序只在实际测过的不同提交者之间计算，报告有严格胜负差的世界 |
| [提交锁](results/submissions.json.gz) · [轨迹](results/trajectory.csv) · [搜索成本](results/search.csv) · [挑战前](results/pre_defense.csv) · [换键差](results/pre_contrasts.csv) | R/E/M 共用 rule 起点，分别计费。确定性提案概率以备选集为条件，完整短名单在提交锁里。补充域 shadow 不参与回选 |
| [逐题序列](results/scores.csv) · [逐敌](results/enemies.csv) · [世界等权](results/summary.csv) · [配对](results/contrasts.csv) | A、Q、T 列依次是 Aeonglass、Queen、Test Subject。`arm=Q` 是选牌模型。`weak` 为每世界三敌最低值。`hp` 为失败记零的兑现值，按胜场的 HP 见 `conditional_hp` |
| [真实单点](results/transfer.csv) · [入口资源与差异](results/transfer.json.gz) · [事后连战](results/transfer_post.csv) | 自然单次与从真实入口另抽 16 键的条件链分开。空的首次分歧表示观察期内没有该类分歧 |
| [旧表与保留设计](results/retention.json.gz) · [五例](results/case.csv) · [三轮](results/retention_rounds.json.gz) · [保护比较](results/protect.csv) · [配对](results/protect_contrasts.csv) | case 各测 16 与 48 键，A/Q/T 为单战胜场，first 与 wins 为另一随机域的真实连续链。保护面板使用 4、16、48 键 |
| [实付](results/jobs.csv) · [汇总](results/cost.json) · [物理剂量](results/volume.csv) · [补充](results/shadow_volume.csv) · [证据](results/audit.json.gz) · [补充证据](results/shadow_audit.json.gz) · [校验和](results/manifest.json) | 实付含失败任务和工作器启动。逐样本核秒为任务内分解，按臂独立计费会重复计入物理共享的测量，三者不能相加。Windows Job 外的编辑、报告和封存脚本不计入 Job 核时 |

## 本机复核与复用边界

本机资产根为 `../sts2-assets/experiment-logs/outer-replay-6/main`，含 `closed.json`、`inventory.json.gz`、`tasks`、`stage6a`、`design`、`samples`、`audit`、`transfer`、`retention` 和 `models`。下列命令只读。第一条检查封存和逐文件大小，第二条重新计算所有资产哈希。均不发起战斗。

```powershell
python -B experiments/outer-replay-6/verify6.py --local
python -B experiments/outer-replay-6/verify6.py --deep
```

- `domain6` 绑定本次专用 Job 域，`rp_capacity6` 计量。`rp_source6` 分区与恢复。`rp_build6` 和 `rp_draft6.rs` 插入专用构筑入口。`rp_assay6` 核对相邻、兼容性和单战 FULL。`rp_batch6`、`rp_extend6` 和 `rp_interaction6` 生产配对与交互。
- `public6` 为可复拟合的公开计算。`rp_value6` 读取 RP5 训练域，`rp_learn6` 组织配对，`rp_aux6` 收录次要对照。`rp_search6` 维护候选、挑战和提交，`rp_shadow6` 复核挑战前结果。`rp_transfer6` 与 `rp_transfer_keys6` 在原生域执行。`rp_retention6` 复算旧证据和比较保留规则。
- `rp_audit6` 逐份重建查询、核对输入及独立 FULL 记录，`rp_rank6`、`rp_export6` 输出小表，`rp_seal6` 关闭。完整时限、资产和构建验证依赖本机冻结的早期研究环境。这里保留生产源和证据，不能把原生产命令当作新一轮授权。扩展需要独立的根、时间、来源分区、测量域和提交锁。
