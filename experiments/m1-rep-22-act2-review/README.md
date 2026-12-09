# 跨幕构筑与战斗人工复盘

**从 case-01 的两道决策题开始。** 第一题是自然开局的早期卡奖，第二题是第二幕 Boss 开局。答完再打开选择、行动和报价结果。 [先读决策题](case-01/00-decisions.md) · [首例完整 Markdown](case-01-complete.md) · [12 局结果索引](case-index.md)

## 读法

- `00-decisions.md` 只展示选定时点的公开状态、实际出现的卡牌及合法菜单。
- `01-build.md` 从开局奖励追踪到真实终止。逐层对账后可按原生步骤翻查完整卡奖、营火、商店、事件、路线和关键快照。
- `02-combat.md` 按玩家回合阅读实际终战。独立原生重放记录每步前后的公开板面。归档的 C 边界在下一回合手牌揭晓前展示。
- `03-search.md` 对照每个实际动作、Actor logits、O96 工作量、确定性候选和 B/C 假想条件短带。完整候选和各条件终点保存在机器证据。
- `evidence.json` 包含 ACT2-0 原始分片 SHA-256、FULL 身份和机器内容引用。相邻 `sts2-assets` 保存压缩的完整证据，路径以 `sts2-assets` 为根。

## 样本与覆盖

12 局来自 ACT2-0 正式确认中互不相同的 Legacy-A2 自然开局。三个 Boss 各取一胜、高进度败和低进度败，再取一局第二幕精英死亡、一局第二幕普通死亡和一局第一幕死亡。以经过原生复放核验的终局必杀单位 HP 计算 `Z = 1 − 剩余必杀单位 HP / 开局总最大 HP`。真实击杀为 1。各 Boss 的败局按 `(Z, seed)` 排序取首尾各四分之一，向上取整。每层取 `SHA-256(salt|层|seed)` 最小的来源。330 场 Boss 败局重放中，312 场通过该进度口径。其余 18 场快照包含规则尚未归类的 PaelsLegion 或 Osty，终局证据仍在账本中。分层名单适用于复盘。 [样本账本](selection.json)

逐层材料包含 171 次真实卡奖和 94 种奖励牌。163 次卡奖恢复了原 B-XL 读出并核对实际选择。其余 8 次留有原生卡面、合法菜单、REP-5 回退 logits 与实际结算。所有 263 个终战动作恢复了 U5313 logits，127 个实际 O96 根保留 1,402 个完整候选、52 个无完整候选的根和 1 个有候选但未打分的根。289 条展示用确定性路径经过独立原生证明，再识别出各动作对应的当时手牌或药水。未展示的候选继续保留原生索引和原始终点。

双方公开信息边界保持时点一致。假想条件短带只在结果资料中出现。卡牌中文名用于检索，实际卡面和卡效来自冻结 v0.113.0 原生数据与代码。找不到同版原游戏本地化包的条目保留原生名称或附仓库旧中文别名。 [卡牌机制索引](cards.md) · [覆盖机器索引](materials.json)

## 恢复单个决策根

在 `sts2-rep` 根目录运行，步号是文档里实际的零基原生步。下列命令各自从种子重放到该步之前，并比对归档的公开输入与菜单。默认输出只含决策题面。显式 `--view result` 可读取已经归档的实际选择、对应日志和条件报价。

```powershell
python experiments/m1-rep-22-act2-review/review_root.py case-01 15
python experiments/m1-rep-22-act2-review/review_root.py case-01 411
python experiments/m1-rep-22-act2-review/review_root.py case-01 411 --view result
```

## 生成与核验

`review_job.py` 在 Windows Job 内运行一次性历史索引、原生观察器编译、12 局详细同身份复现及确定性候选的展示路径解析。观察器沿原动作带执行物理重放。策略详情用封存 U5313、B40、J-B、B-XL 及 REP-5 重新取得并与原动作、结算、O96 菜单、分数及 B/C 报价逐项比较。奖励卡面读取原生奖励槽，不选择、购买或运行添加到牌组后的虚拟事件。候选展示只重放已独立证实的短带。

```powershell
python experiments/m1-rep-22-act2-review/render_review.py --capture panel-v2 --displays candidate-display-v1
python experiments/m1-rep-22-act2-review/review_archive.py --verify
```

[运行与回收收据](archive.json) · [外置资产指纹](external-index.json) · [任务合同](contract.md)
