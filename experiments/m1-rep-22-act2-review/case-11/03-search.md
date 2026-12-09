# case-11 · 搜索与实际执行

自然 seed `4022710796` · U5313 / O96 / B2-NBC。终战为 直飞产卵虫（`OVICOPTER_NORMAL`）。

候选评分是预期终局 HP。该值、实际兑现值及以下假想条件短带各有独立字段。完整搜索菜单、评分和 Actor 的原生 ID 与 logits 见机器证据。

[逐回合结果](02-combat.md) · [证据索引](evidence.json) · [指定原生步恢复命令](../README.md#恢复单个决策根)

<a id="s332"></a>
## 步 332 · 第 1 回合

**实际执行** · 使用 异鱼之油 · `DrinkPotion { potion_slot: 0, target: None }` · 原生 `5`。

**Actor 首选** · 使用 异鱼之油 · `DrinkPotion { potion_slot: 0, target: None }` · 原生 `5`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 使用 异鱼之油 · `DrinkPotion { potion_slot: 0, target: None }` | 5 | 28.19288 |
| 战栗〔费 1〕（手牌 3，目标 0号） | 3 | 26.71099 |
| 闪电霹雳+〔费 1，伤害字段 7〕（手牌 2） | 2 | 25.22854 |
| 火焰屏障+〔费 2，格挡字段 16〕（手牌 4） | 4 | 11.92878 |
| 打击+〔费 1，伤害字段 9〕（手牌 1，目标 0号） | 1 | 11.70558 |

O96 使用 96/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `5`，实际原生 `5`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":-0.30254173278808594,"3":0.1547999382019043,"2":-0.37592315673828125,"4":-2.6718649864196777}`，最优备选减 F 为 0.457342 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.299336 | 通过 |
| F | `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.305747 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: Some(0) }` → `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 100/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | 0.160380 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: Some(0) }` → `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 100/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | 0.149220 | 通过 |
| 2 | `PlayCard { hand_idx: 2, target: None }` → `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 107/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.373002 | 通过 |
| 2 | `PlayCard { hand_idx: 2, target: None }` → `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 107/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.378844 | 通过 |
| 4 | `PlayCard { hand_idx: 4, target: None }` → `PlayCard { hand_idx: 3, target: Some(0) }` → `DrinkPotion { potion_slot: 0, target: None }` → `EndTurn` | 我方 13 HP，格挡 32，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 125/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=2 | -2.675360 | 通过 |
| 4 | `PlayCard { hand_idx: 4, target: None }` → `PlayCard { hand_idx: 3, target: Some(0) }` → `DrinkPotion { potion_slot: 0, target: None }` → `EndTurn` | 我方 13 HP，格挡 32，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 125/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=2 | -2.668370 | 通过 |

<a id="s333"></a>
## 步 333 · 第 1 回合

**实际执行** · 闪电霹雳+〔费 1，伤害字段 7〕（手牌 2） · 原生 `2`。

**Actor 首选** · 闪电霹雳+〔费 1，伤害字段 7〕（手牌 2） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 闪电霹雳+〔费 1，伤害字段 7〕（手牌 2） | 2 | 27.26372 |
| 战栗〔费 1〕（手牌 3，目标 0号） | 3 | 26.88474 |
| 打击+〔费 1，伤害字段 9〕（手牌 1，目标 0号） | 1 | 12.24704 |
| 火焰屏障+〔费 2，格挡字段 16〕（手牌 4） | 4 | 12.17464 |
| 打击+〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 12.04043 |

O96 使用 96/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `2`，实际原生 `2`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":-0.2728757858276367,"3":0.2015972137451172,"5":-6.731264114379883,"1":-0.7893943786621094}`，最优备选减 F 为 0.474473 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.272876 | 通过 |
| F | `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.272876 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: Some(0) }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 100/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | 0.201597 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: Some(0) }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 100/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | 0.201597 | 通过 |
| 5 | `EndTurn` | 我方 13 HP，格挡 0，能量 3 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 131/131 HP，格挡 0，意图 Attack 17×1 | -6.731264 | 通过 |
| 5 | `EndTurn` | 我方 13 HP，格挡 0，能量 3 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 131/131 HP，格挡 0，意图 Attack 17×1 | -6.731264 | 通过 |
| 1 | `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 113/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.789394 | 通过 |
| 1 | `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 113/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.789394 | 通过 |

<a id="s334"></a>
## 步 334 · 第 1 回合

**实际执行** · 战栗〔费 1〕（手牌 2，目标 0号） · 原生 `2`。

**Actor 首选** · 战栗〔费 1〕（手牌 2，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 战栗〔费 1〕（手牌 2，目标 0号） | 2 | 24.74241 |
| 打击+〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 14.35145 |
| 打击+〔费 1，伤害字段 9〕（手牌 1，目标 0号） | 1 | 14.18863 |
| 火焰屏障+〔费 2，格挡字段 16〕（手牌 3） | 3 | 11.50861 |
| 结束回合 `EndTurn` | 4 | 0.44717 |

O96 使用 21/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `2`，实际原生 `2`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":-0.2872014045715332,"0":-0.2872014045715332,"4":-6.031266212463379,"3":-5.4539337158203125}`，最优备选减 F 为 0.000000 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.301527 | 通过 |
| F | `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.272876 | 通过 |
| 0 | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.301527 | 通过 |
| 0 | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.272876 | 通过 |
| 4 | `EndTurn` | 我方 13 HP，格挡 0，能量 2 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 123/131 HP，格挡 0，意图 Attack 17×1 | -5.997881 | 通过 |
| 4 | `EndTurn` | 我方 13 HP，格挡 0，能量 2 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 123/131 HP，格挡 0，意图 Attack 17×1 | -6.064651 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: None }` → `EndTurn` | 我方 13 HP，格挡 34，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 19/19 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 117/131 HP，格挡 0，意图 Attack 17×1 | -5.417259 | 通过 |
| 3 | `PlayCard { hand_idx: 3, target: None }` → `EndTurn` | 我方 13 HP，格挡 34，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 16/16 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 117/131 HP，格挡 0，意图 Attack 17×1 | -5.490608 | 通过 |

<a id="s335"></a>
## 步 335 · 第 1 回合

**实际执行** · 打击+〔费 1，伤害字段 9〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 打击+〔费 1，伤害字段 9〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击+〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 18.34734 |
| 打击+〔费 1，伤害字段 9〕（手牌 1，目标 0号） | 1 | 17.99413 |
| 结束回合 `EndTurn` | 2 | 3.35988 |

O96 使用 5/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `0`，实际原生 `0`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":-0.2819223403930664,"2":-1.7722530364990234,"1":-0.2819223403930664}`，最优备选减 F 为 0.000000 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.281922 | 通过 |
| F | `PlayCard { hand_idx: 0, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.281922 | 通过 |
| 2 | `EndTurn` | 我方 13 HP，格挡 0，能量 1 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 123/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -1.772253 | 通过 |
| 2 | `EndTurn` | 我方 13 HP，格挡 0，能量 1 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 123/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -1.772253 | 通过 |
| 1 | `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.281922 | 通过 |
| 1 | `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 13 HP，格挡 0，能量 0 · 0号 结实的卵（`ToughEgg`） 15/15 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、1号 结实的卵（`ToughEgg`） 17/17 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、2号 结实的卵（`ToughEgg`） 18/18 HP，格挡 0，意图 Summon，Hatch=1、Minion=1、3号 直飞产卵虫（`Ovicopter`） 106/131 HP，格挡 0，意图 Attack 17×1，Vulnerable=3 | -0.281922 | 通过 |

<a id="s336"></a>
## 步 336 · 第 1 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 4.71151 |

O96 使用 1/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

<a id="s337"></a>
## 步 337 · 第 2 回合

**实际执行** · 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 3号） · 原生 `16`。

**Actor 首选** · 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 3号） · 原生 `16`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 3号） | 16 | 19.47222 |
| 痛击〔费 2，伤害字段 8〕（手牌 2，目标 3号） | 11 | 17.20215 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 2号） | 15 | 15.54745 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 0号） | 13 | 15.16824 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 3号） | 7 | 14.59010 |

O96 使用 96/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `16`，实际原生 `16`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":0.0,"11":0.0,"17":0.0,"15":0.0}`，最优备选减 F 为 0.000000 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 4, target: Some(3) }` → `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| F | `PlayCard { hand_idx: 4, target: Some(3) }` → `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 11 | `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 3, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 11 | `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 3, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 17 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 17 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 15 | `PlayCard { hand_idx: 4, target: Some(2) }` → `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 15 | `PlayCard { hand_idx: 4, target: Some(2) }` → `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |

<a id="s338"></a>
## 步 338 · 第 2 回合

**实际执行** · 痛击〔费 2，伤害字段 8〕（手牌 2，目标 3号） · 原生 `11`。

**Actor 首选** · 痛击〔费 2，伤害字段 8〕（手牌 2，目标 3号） · 原生 `11`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 痛击〔费 2，伤害字段 8〕（手牌 2，目标 3号） | 11 | 17.53711 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 3号） | 7 | 16.50093 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 4 | 13.28257 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 2号） | 6 | 12.92328 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 5 | 12.71738 |

O96 使用 96/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `11`，实际原生 `11`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":0.0,"7":0.0,"13":0.0,"4":0.0}`，最优备选减 F 为 0.000000 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| F | `PlayCard { hand_idx: 2, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 7 | `PlayCard { hand_idx: 1, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 7 | `PlayCard { hand_idx: 1, target: Some(3) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 13 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 13 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 4 | `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 4 | `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |

<a id="s339"></a>
## 步 339 · 第 2 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 3号） · 原生 `3`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 3号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 3号） | 3 | 18.10885 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 0 | 14.35109 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 2号） | 2 | 13.16717 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 1 | 12.73650 |
| 结束回合 `EndTurn` | 4 | 1.65171 |

O96 使用 9/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

**C 类 · 假想条件世界**。原 Actor 原生 `3`，实际原生 `3`。机制 `mechanism_rng/end_turn`。候选 K2 均值 `{"F":0.0,"0":0.0,"4":0.0,"2":0.0}`，最优备选减 F 为 0.000000 HP。阈值严格大于 1 HP，实际沿用原路线。

| 候选 | 条件短带 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| F | `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| F | `PlayCard { hand_idx: 1, target: Some(3) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 0 | `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 0 | `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 4 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 4 | `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 2 | `PlayCard { hand_idx: 1, target: Some(2) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |
| 2 | `PlayCard { hand_idx: 1, target: Some(2) }` → `EndTurn` | 终局 0 HP | 0.000000 | 通过 |

<a id="s340"></a>
## 步 340 · 第 2 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 2.24513 |

O96 使用 1/96 次转移，返回 0 项。参考停止为 `mechanism_rng`。实际计划 · 沿 Actor 或条件准入执行。

本根没有完整 O96 候选；随机屏障和工作量保留在原始查询。

## 前序战斗随机报价索引

下表是较早的随机决策根。完整各条件短带及终点在 `b_quotes` / `c_quotes` 机器证据中。

| 原生步 | 类别 | 房型 | 均值 | 真实应用 |
| --- | --- | --- | --- | --- |
| 6 | C | Weak | {"F":60.62070119380951,"2":60.37968981266022,"9":53.80686140060425,"6":60.62040996551514} | 未改选 |
| 7 | C | Weak | {"F":60.62070119380951,"4":62.04571270942688,"6":58.470782458782196,"5":60.38639426231384} | 改选 |
| 9 | B | Weak | 59.953988552093506 | 未改选 |
| 10 | B | Weak | 59.953988552093506 | 未改选 |
| 11 | C | Weak | {"F":59.953988552093506,"3":59.93811655044556,"4":59.75524663925171,"2":59.953988552093506} | 未改选 |
| 13 | B | Weak | 60.05816674232483 | 未改选 |
| 14 | B | Weak | 60.05816674232483 | 未改选 |
| 15 | C | Weak | {"F":60.0521674156189,"0":60.06869983673096,"3":59.86553239822388,"1":60.06869983673096} | 未改选 |
| 17 | B | Weak | 61.0 | 未改选 |
| 75 | B | Normal | 85.78728884458542 | 未改选 |
| 76 | B | Normal | 82.29033547639847 | 未改选 |
| 77 | B | Normal | 87.01809501647949 | 未改选 |
| 78 | B | Normal | 81.7932802438736 | 改选 |
| 105 | B | Elite | 34.503286600112915 | 改选 |
| 116 | C | Normal | {"F":39.572930216789246,"4":34.695883214473724,"7":37.70430588722229,"0":37.436500549316406} | 未改选 |
| 117 | C | Normal | {"F":38.48908203840256,"6":36.31841444969177,"3":33.478532910346985,"1":37.54880714416504} | 未改选 |
| 118 | C | Normal | {"F":39.0310061275959,"2":37.01136016845703,"1":39.0310061275959,"4":30.98995530605316} | 未改选 |
| 119 | C | Normal | {"F":39.0310061275959,"2":35.110342770814896,"0":39.0311393737793} | 未改选 |
| 135 | B | Normal | 30.913151502609253 | 未改选 |
| 136 | B | Normal | 31.145641446113586 | 未改选 |
| 137 | B | Normal | 31.08816432952881 | 未改选 |
| 165 | B | Boss | 1.8420605659484863 | 未改选 |
| 180 | C | Weak | {"F":57.34367415308952,"5":60.14080239832401,"11":48.972930908203125,"6":63.030038952827454} | 改选 |
| 181 | C | Weak | {"F":63.27959728240967,"4":58.68963837623596,"8":51.94179010391235,"5":57.17195212841034} | 未改选 |
| 182 | C | Weak | {"F":63.030038952827454,"4":56.25068646669388,"5":53.568122029304504,"2":56.05121747404337} | 未改选 |
| 184 | B | Weak | 69.63976311683655 | 未改选 |
| 185 | C | Weak | {"F":69.74853205680847,"4":69.49296545982361,"6":67.37337756156921,"1":69.74801135063171} | 未改选 |
| 186 | C | Weak | {"F":69.82013320922852,"3":69.8212502002716,"4":68.80510103702545,"2":70.03528618812561} | 未改选 |
| 187 | C | Weak | {"F":69.94517683982849,"0":70.10578632354736,"2":69.58842539787292} | 未改选 |
| 189 | B | Weak | 70.5 | 未改选 |
| 190 | B | Weak | 70.0 | 未改选 |
| 203 | B | Weak | 52.48336982727051 | 未改选 |
| 204 | B | Weak | 52.37123382091522 | 未改选 |
| 216 | B | Weak | 61.0 | 未改选 |
| 231 | B | Normal | 78.879798412323 | 未改选 |
| 232 | B | Normal | 78.87801170349121 | 未改选 |
| 233 | C | Normal | {"F":78.84728717803955,"1":68.67225885391235,"4":68.8306393623352,"2":68.8283281326294} | 未改选 |
| 236 | B | Normal | 81.37501811981201 | 未改选 |
| 237 | C | Normal | {"F":81.53468716144562,"0":81.40632581710815,"3":79.27944040298462,"2":81.02730059623718} | 未改选 |
| 238 | C | Normal | {"F":81.53468716144562,"1":79.49896836280823} | 未改选 |
| 240 | B | Normal | 64.4517782330513 | 改选 |
| 243 | B | Normal | 51.97798562049866 | 未改选 |
| 244 | B | Normal | 61.99293780326843 | 未改选 |
| 259 | B | Elite | 29.643573760986328 | 未改选 |
| 260 | B | Elite | 29.74549674987793 | 未改选 |
| 291 | B | Normal | 0.0 | 改选 |
| 310 | B | Normal | 26.226484179496765 | 未改选 |
| 311 | B | Normal | 26.823104560375214 | 未改选 |
| 312 | B | Normal | 26.823104560375214 | 未改选 |
| 313 | B | Normal | 26.823104560375214 | 未改选 |
| 314 | B | Normal | 26.803096055984497 | 未改选 |
| 315 | C | Normal | {"F":26.803096055984497,"3":26.804054975509644,"5":22.223031282424927,"0":26.34568166732788} | 未改选 |
| 316 | C | Normal | {"F":26.823104560375214,"0":26.398142218589783,"4":25.490077316761017,"3":26.90833830833435} | 未改选 |
| 318 | C | Normal | {"F":11.635073184967041,"0":11.365954875946045,"7":10.613837480545044,"2":11.537949562072754} | 未改选 |
| 319 | C | Normal | {"F":11.925060272216797,"2":11.758572578430176,"5":11.628314971923828,"4":11.646493911743164} | 未改选 |
| 325 | B | Normal | 13.0 | 未改选 |
