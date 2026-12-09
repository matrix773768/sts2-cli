# case-02 · 搜索与实际执行

自然 seed `4022710100` · U5313 / O96 / B2-NBC。终战为 帝皇蟹（`KAISER_CRAB_BOSS`）。

候选评分是预期终局 HP。该值、实际兑现值及以下假想条件短带各有独立字段。完整搜索菜单、评分和 Actor 的原生 ID 与 logits 见机器证据。

[逐回合结果](02-combat.md) · [证据索引](evidence.json) · [指定原生步恢复命令](../README.md#恢复单个决策根)

<a id="s357"></a>
## 步 357 · 第 1 回合

**实际执行** · 使用 迅捷药水 · `DrinkPotion { potion_slot: 0, target: None }` · 原生 `8`。

**Actor 首选** · 使用 迅捷药水 · `DrinkPotion { potion_slot: 0, target: None }` · 原生 `8`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 使用 迅捷药水 · `DrinkPotion { potion_slot: 0, target: None }` | 8 | 29.66919 |
| 狂怒〔费 0〕（手牌 4） | 0 | 29.55394 |
| 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） | 4 | 22.23400 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 1 | 19.81961 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 3，目标 0号） | 6 | 19.60180 |

O96 使用 96/96 次转移，返回 7 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #5 | 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → `DiscardPotion { potion_slot: 0 }` → 狂怒〔费 0〕（手牌 3） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-3,4]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 13，能量 3 · 0号 碾碎爪（`Crusher`） 173/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 48.951717 | ✓ |
| #2 | 狂怒〔费 0〕（手牌 4） → 结束回合 `EndTurn` | 我方 94 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 210/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 48.946590 | ✓ |
| #3 | 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） → `DiscardPotion { potion_slot: 0 }` → 狂怒〔费 0〕（手牌 3） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-3,4]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 13，能量 3 · 0号 碾碎爪（`Crusher`） 173/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 48.934834 | ✓ |
| #0 | `DiscardPotion { potion_slot: 0 }` → 狂怒〔费 0〕（手牌 4） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-3,4]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 16，能量 3 · 0号 碾碎爪（`Crusher`） 173/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 48.912888 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `8`，确定性候选 #5，动作 `[1, 8, 0, 1, 1, 0, 0]`。确定性报价 48.951717，K2 均值 55.941025，差 -6.989307 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `6460021740059780862` | `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 4, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 3, target: Some(0) }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `EndTurn` | 我方 95 HP，格挡 27，能量 1 · 0号 碾碎爪（`Crusher`） 157/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.805378 | 通过 |
| `5951673857428890968` | `DrinkPotion { potion_slot: 0, target: None }` → `PlayCard { hand_idx: 4, target: None }` → `PlayCard { hand_idx: 6, target: Some(0) }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `EndTurn` | 我方 95 HP，格挡 23，能量 0 · 0号 碾碎爪（`Crusher`） 151/219 HP，格挡 0，意图 Attack 5×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 182/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 60.076672 | 通过 |

<a id="s358"></a>
## 步 358 · 第 1 回合

**实际执行** · 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,8]]`〕（手牌 1） · 原生 `3`。

**Actor 首选** · 狂怒〔费 0〕（手牌 4） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 狂怒〔费 0〕（手牌 4） | 0 | 29.20190 |
| 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） | 4 | 22.10878 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 1 | 19.62911 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 3，目标 0号） | 6 | 19.39980 |
| 熔融之拳〔费 1，伤害字段 10〕（手牌 6，目标 0号） | 9 | 19.38986 |

O96 使用 96/96 次转移，返回 10 项。参考停止为 `C`。实际计划 · 确定性候选 #9。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #9 | 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,8]]`〕（手牌 1） → 狂怒〔费 0〕（手牌 3） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 95 HP，格挡 16，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.306049 | ✓ |
| #4 | 熔融之拳〔费 1，伤害字段 10〕（手牌 6，目标 0号） → 狂怒〔费 0〕（手牌 4） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-4,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.198730 | ✓ |
| #2 | 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 狂怒〔费 0〕（手牌 3） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-4,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.195381 | ✓ |
| #3 | 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 3，目标 0号） → 狂怒〔费 0〕（手牌 3） → 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） → 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） → 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） → 踩踏+〔费 0，基础费 3，伤害字段 15，费用修正 `[[-1,8],[-4,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 95 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.195381 | ✓ |

<a id="s359"></a>
## 步 359 · 第 1 回合

**实际执行** · 狂怒〔费 0〕（手牌 3） · 原生 `0`。

**Actor 首选** · 狂怒〔费 0〕（手牌 3） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 狂怒〔费 0〕（手牌 3） | 0 | 27.75140 |
| 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） | 3 | 23.12556 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 1 | 20.02429 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） | 5 | 19.95879 |
| 熔融之拳〔费 1，伤害字段 10〕（手牌 5，目标 0号） | 8 | 19.75980 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s360"></a>
## 步 360 · 第 1 回合

**实际执行** · 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） · 原生 `2`。

**Actor 首选** · 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） | 2 | 23.42222 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 0 | 20.26431 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） | 4 | 20.19516 |
| 熔融之拳〔费 1，伤害字段 10〕（手牌 4，目标 0号） | 7 | 19.87990 |
| 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） | 3 | 18.77580 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s361"></a>
## 步 361 · 第 1 回合

**实际执行** · 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） · 原生 `5`。

**Actor 首选** · 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） · 原生 `5`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号） | 5 | 20.65083 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） | 2 | 20.30718 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 0 | 20.22628 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） | 3 | 16.85455 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） | 1 | 16.72881 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s362"></a>
## 步 362 · 第 1 回合

**实际执行** · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） · 原生 `2`。

**Actor 首选** · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） | 2 | 20.65663 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 0 | 20.56762 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） | 3 | 17.14283 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） | 1 | 17.00590 |
| 结束回合 `EndTurn` | 4 | 7.81585 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s363"></a>
## 步 363 · 第 1 回合

**实际执行** · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 0 | 20.96662 |
| 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） | 1 | 17.27404 |
| 结束回合 `EndTurn` | 2 | 8.10914 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s364"></a>
## 步 364 · 第 1 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 8.13220 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s365"></a>
## 步 365 · 第 2 回合

**实际执行** · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） · 原生 `1`。

**Actor 首选** · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） | 0 | 16.84298 |
| 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） | 1 | 14.19763 |
| 打击〔费 1，伤害字段 6〕（手牌 4，目标 1号） | 7 | 10.91912 |
| 打击〔费 1，伤害字段 6〕（手牌 4，目标 0号） | 6 | 9.96792 |
| 突破〔费 1，伤害字段 9〕（手牌 3） | 5 | 9.41584 |

O96 使用 96/96 次转移，返回 44 项。参考停止为 `C`。实际计划 · 确定性候选 #15。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #15 | 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） → 防御〔费 1，格挡字段 5〕（手牌 1） → 结束回合 `EndTurn` | 我方 74 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 | 36.471367 | ✓ |
| #38 | 完美打击〔费 2，伤害字段 6〕（手牌 1，目标 1号） → 防御〔费 1，格挡字段 5〕（手牌 1） → 结束回合 `EndTurn` | 我方 74 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 167/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1 | 35.305908 | ✓ |
| #21 | 打击〔费 1，伤害字段 6〕（手牌 4，目标 1号） → 防御〔费 1，格挡字段 5〕（手牌 2） → 突破〔费 1，伤害字段 9〕（手牌 2） → 结束回合 `EndTurn` | 我方 73 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 154/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 170/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1 | 35.302010 | ✓ |
| #18 | 打击〔费 1，伤害字段 6〕（手牌 4，目标 1号） → 突破〔费 1，伤害字段 9〕（手牌 3） → 防御〔费 1，格挡字段 5〕（手牌 2） → 结束回合 `EndTurn` | 我方 73 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 154/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 170/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1 | 35.301517 | ✓ |

<a id="s366"></a>
## 步 366 · 第 2 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 1） · 原生 `0`。

**Actor 首选** · 突破〔费 1，伤害字段 9〕（手牌 2） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 突破〔费 1，伤害字段 9〕（手牌 2） | 1 | 11.23871 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 1号） | 3 | 10.68128 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 2 | 10.63181 |
| 防御〔费 1，格挡字段 5〕（手牌 1） | 0 | 8.13466 |
| 结束回合 `EndTurn` | 4 | -2.16523 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s367"></a>
## 步 367 · 第 2 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 0.67054 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s368"></a>
## 步 368 · 第 3 回合

**实际执行** · 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 1号） · 原生 `2`。

**Actor 首选** · 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号） | 1 | 18.24972 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 3，目标 0号） | 5 | 18.19543 |
| 愤怒+〔费 0，伤害字段 8〕（手牌 2，目标 0号） | 3 | 12.64118 |
| 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 1号） | 2 | 12.23360 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 3，目标 1号） | 6 | 11.10611 |

O96 使用 96/96 次转移，返回 29 项。参考停止为 `C`。实际计划 · 确定性候选 #27。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #27 | 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 1号） → 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） → 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 我方 60 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 | 30.291958 | ✓ |
| #8 | 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号） → 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） → 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 我方 60 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 142/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 153/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 | 29.794662 | ✓ |
| #4 | 与我一战！〔费 2，伤害字段 5〕（手牌 3，目标 1号） → 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号） → 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 我方 60 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 139/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 163/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 | 28.682508 | ✓ |
| #22 | 愤怒+〔费 0，伤害字段 8〕（手牌 2，目标 0号） → 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） → 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 我方 60 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 145/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 163/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 | 27.692051 | ✓ |

<a id="s369"></a>
## 步 369 · 第 3 回合

**实际执行** · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） · 原生 `4`。

**Actor 首选** · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） | 3 | 17.92823 |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） | 1 | 14.38367 |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） | 0 | 11.96431 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） | 4 | 11.62751 |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 1号） | 2 | 10.36145 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s370"></a>
## 步 370 · 第 3 回合

**实际执行** · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） · 原生 `0`。

**Actor 首选** · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） | 0 | 14.96917 |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 1号） | 1 | 11.43940 |
| 结束回合 `EndTurn` | 2 | -2.20482 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s371"></a>
## 步 371 · 第 3 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | -1.59760 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s372"></a>
## 步 372 · 第 4 回合

**实际执行** · 祭品〔费 0〕（手牌 3） · 原生 `5`。

**Actor 首选** · 祭品〔费 0〕（手牌 3） · 原生 `5`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 祭品〔费 0〕（手牌 3） | 5 | 19.62456 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 3 | 13.74970 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） | 1 | 12.81209 |
| 劫掠〔费 1，伤害字段 6〕（手牌 4，目标 1号） | 7 | 12.64974 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 2 | 12.40229 |

O96 使用 96/96 次转移，返回 12 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #11 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 突破〔费 1，伤害字段 9〕（手牌 1） → 结束回合 `EndTurn` | 我方 20 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 140/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 122/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 0.902355 | ✓ |
| #6 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 0.669424 | ✓ |
| #9 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 0.664879 | ✓ |
| #8 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 突破〔费 1，伤害字段 9〕（手牌 1） → 结束回合 `EndTurn` | 我方 20 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 140/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 128/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 0.348785 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `5`，确定性候选 #11，动作 `[1, 2, 5]`。确定性报价 0.902355，K2 均值 3.646804，差 -2.744449 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `3308374466468197771` | `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 7, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 2, target: None }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `EndTurn` | 我方 15 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 134/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 51/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 2.926907 | 通过 |
| `1123132684882545152` | `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: None }` → `EndTurn` | 我方 14 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 134/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 65/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=5 | 4.366702 | 通过 |

<a id="s373"></a>
## 步 373 · 第 4 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 3 | 12.75224 |
| 愤怒〔费 0，伤害字段 6〕（手牌 5，目标 1号） | 10 | 11.86346 |
| 劫掠〔费 1，伤害字段 6〕（手牌 3，目标 1号） | 6 | 11.49319 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） | 1 | 11.49296 |
| 劫掠〔费 1，伤害字段 6〕（手牌 4，目标 1号） | 8 | 11.33663 |

O96 使用 96/96 次转移，返回 6 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #0 | 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #2 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） → 结束回合 `EndTurn` | 我方 15 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 131/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | -1.468519 | ✓ |
| #4 | 愤怒〔费 0，伤害字段 6〕（手牌 5，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 结束回合 `EndTurn` | 我方 15 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 131/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | -1.468519 | ✓ |
| #5 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 15 HP，格挡 0，能量 4 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 131/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | -1.518587 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `3`，确定性候选 #2，动作 `[3, 8, 7]`。确定性报价 -1.468519，K2 均值 18.971602，差 -20.440121 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `3431481266756804154` | `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 7, target: None }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 2, target: None }` → `EndTurn` | 我方 32 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 140/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 78/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 20.925784 | 通过 |
| `1241337197391247310` | `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 5, target: None }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 8, target: Some(1) }` → `PlayCard { hand_idx: 8, target: Some(1) }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `EndTurn` | 我方 30 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 73/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 17.017420 | 通过 |

<a id="s374"></a>
## 步 374 · 第 4 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） · 原生 `8`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） · 原生 `8`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） | 8 | 11.37941 |
| 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号） | 4 | 11.22797 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） | 1 | 11.16664 |
| 劫掠〔费 1，伤害字段 6〕（手牌 3，目标 1号） | 6 | 11.09507 |
| 劫掠〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 5 | 10.12896 |

O96 使用 96/96 次转移，返回 10 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #3 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #4 | 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #7 | 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） → 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #6 | 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） → 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 15 HP，格挡 0，能量 4 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 119/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | -1.290674 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `8`，确定性候选 #6，动作 `[8, 1, 5]`。确定性报价 -1.290674，K2 均值 1.904392，差 -3.195066 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `5163936910375576134` | `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 8, target: Some(1) }` → `PlayCard { hand_idx: 7, target: Some(1) }` → `PlayCard { hand_idx: 7, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `EndTurn` | 我方 15 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 76/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 3.215182 | 通过 |
| `5393909336336959776` | `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `EndTurn` | 我方 15 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 58/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4、Vulnerable=1 | 0.593602 | 通过 |

<a id="s375"></a>
## 步 375 · 第 4 回合

**实际执行** · 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号） · 原生 `4`。

**Actor 首选** · 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号） · 原生 `4`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号） | 4 | 11.24572 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） | 1 | 11.19310 |
| 劫掠〔费 1，伤害字段 6〕（手牌 3，目标 1号） | 6 | 11.07881 |
| 劫掠〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 5 | 10.18541 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） | 0 | 9.95269 |

O96 使用 47/96 次转移，返回 8 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #2 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #5 | 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） → 突破〔费 1，伤害字段 9〕（手牌 0） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #7 | 突破〔费 1，伤害字段 9〕（手牌 1） → 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #6 | 突破〔费 1，伤害字段 9〕（手牌 1） → 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 14 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 140/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 110/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | -1.175994 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `4`，确定性候选 #6，动作 `[2, 1, 4]`。确定性报价 -1.175994，K2 均值 2.650441，差 -3.826435 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `2484243007851607803` | `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 5, target: Some(1) }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `EndTurn` | 我方 15 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4、Vulnerable=1 | 3.021549 | 通过 |
| `117571651430173687` | `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `EndTurn` | 我方 14 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 136/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 84/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 2.279332 | 通过 |

<a id="s376"></a>
## 步 376 · 第 4 回合

**实际执行** · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5） · 原生 `7`。

**Actor 首选** · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5） · 原生 `7`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5） | 7 | 18.66485 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 1号） | 6 | 15.18935 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 0号） | 5 | 14.23312 |
| 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号） | 4 | 11.66117 |
| 究极打击〔费 1，伤害字段 14〕（手牌 0，目标 1号） | 1 | 11.59926 |

O96 使用 96/96 次转移，返回 10 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #6 | 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 1号） → 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 4） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.135138 | ✓ |
| #3 | 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5） → 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.019141 | ✓ |
| #9 | 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 0号） → 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 4） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 142/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 110/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 14.789245 | ✓ |
| #2 | 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5） → 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 118/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 13.156406 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `7`，确定性候选 #6，动作 `[6, 5, 1, 3]`。确定性报价 15.135138，K2 均值 19.491353，差 -4.356215 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `7171197371675093291` | `PlayCard { hand_idx: 5, target: None }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 3, target: Some(1) }` → `PlayCard { hand_idx: 3, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `EndTurn` | 我方 29 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 55/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 17.858271 | 通过 |
| `9139866410206562712` | `PlayCard { hand_idx: 5, target: None }` → `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 1, target: None }` → `EndTurn` | 我方 32 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 21.124434 | 通过 |

<a id="s377"></a>
## 步 377 · 第 4 回合

**实际执行** · 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） · 原生 `6`。

**Actor 首选** · 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） · 原生 `6`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） | 6 | 21.33592 |
| 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 0号） | 5 | 20.24286 |
| 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） | 1 | 18.18542 |
| 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 2，目标 1号） | 4 | 17.95059 |
| 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 1） | 2 | 16.50751 |

O96 使用 96/96 次转移，返回 14 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #13 | 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 29 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 92/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 16.884853 | ✓ |
| #2 | 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.019141 | ✓ |
| #11 | 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号） → 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 1） → 结束回合 `EndTurn` | 我方 29 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 107/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.009168 | ✓ |
| #4 | 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 0号） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 142/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 110/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 14.677625 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `6`，确定性候选 #13，动作 `[6, 1, 0, 2]`。确定性报价 16.884853，K2 均值 26.459150，差 -9.574297 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `1051718931605850649` | `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 8, target: None }` → `PlayCard { hand_idx: 7, target: Some(1) }` → `PlayCard { hand_idx: 6, target: Some(1) }` → `PlayCard { hand_idx: 3, target: Some(1) }` → `PlayCard { hand_idx: 3, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `EndTurn` | 我方 47 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 30.223219 | 通过 |
| `7049984384872106362` | `PlayCard { hand_idx: 4, target: Some(1) }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `EndTurn` | 我方 35 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 74/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 22.695082 | 通过 |

<a id="s378"></a>
## 步 378 · 第 4 回合

**实际执行** · 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） · 原生 `1`。

**Actor 首选** · 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） | 1 | 18.53508 |
| 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 2，目标 1号） | 4 | 18.30058 |
| 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 1） | 2 | 16.91028 |
| 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号） | 0 | 16.46235 |
| 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 2，目标 0号） | 3 | 14.69953 |

O96 使用 31/96 次转移，返回 8 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #5 | 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 1） → 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 29 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 92/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 16.887491 | ✓ |
| #4 | 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 29 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 92/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 16.884855 | ✓ |
| #1 | 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.019141 | ✓ |
| #0 | 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 118/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 13.156406 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `1`，确定性候选 #5，动作 `[2, 1, 2]`。确定性报价 16.887491，K2 均值 25.425413，差 -8.537921 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `546893152700296562` | `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 1, target: None }` → `EndTurn` | 我方 32 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 21.124434 | 通过 |
| `2686602352700907004` | `PlayCard { hand_idx: 0, target: Some(1) }` → `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 4, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 1, target: None }` → `EndTurn` | 我方 38 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 111/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 62/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 29.726391 | 通过 |

<a id="s379"></a>
## 步 379 · 第 4 回合

**实际执行** · 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） · 原生 `2`。

**Actor 首选** · 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号） | 2 | 19.28529 |
| 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） | 0 | 16.68440 |
| 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号） | 1 | 15.50271 |
| 结束回合 `EndTurn` | 3 | 1.89691 |

O96 使用 7/96 次转移，返回 2 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #1 | 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 29 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 92/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 16.884853 | ✓ |
| #0 | 结束回合 `EndTurn` | 我方 30 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 15.019141 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `2`，确定性候选 #1，动作 `[0, 2]`。确定性报价 16.884853，K2 均值 20.124012，差 -3.239159 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `6792556656388269425` | `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 3, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 1, target: None }` → `EndTurn` | 我方 28 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 127/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 54/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 17.552942 | 通过 |
| `8835340232046944324` | `PlayCard { hand_idx: 1, target: Some(1) }` → `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 2, target: Some(1) }` → `PlayCard { hand_idx: 0, target: None }` → `EndTurn` | 我方 35 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 74/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 22.695082 | 通过 |

<a id="s380"></a>
## 步 380 · 第 4 回合

**实际执行** · 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） · 原生 `0`。

**Actor 首选** · 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） | 0 | 16.70643 |
| 突破〔费 1，伤害字段 9〕（手牌 2） | 1 | 14.85945 |
| 防御〔费 1，格挡字段 5〕（手牌 3） | 2 | 10.87691 |
| 结束回合 `EndTurn` | 3 | 1.78870 |

O96 使用 15/96 次转移，返回 8 项。参考停止为 `C`。实际计划 · 确定性候选 #4。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #4 | 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 2） → 结束回合 `EndTurn` | 我方 32 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 21.101449 | ✓ |
| #2 | 防御〔费 1，格挡字段 5〕（手牌 3） → 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 32 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 21.101248 | ✓ |
| #7 | 防御〔费 1，格挡字段 5〕（手牌 3） → 结束回合 `EndTurn` | 我方 33 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 94/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 19.424971 | ✓ |
| #1 | 突破〔费 1，伤害字段 9〕（手牌 2） → 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0） → 结束回合 `EndTurn` | 我方 28 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 127/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 72/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 | 19.280673 | ✓ |

<a id="s381"></a>
## 步 381 · 第 4 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 2） · 原生 `1`。

**Actor 首选** · 突破〔费 1，伤害字段 9〕（手牌 1） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 突破〔费 1，伤害字段 9〕（手牌 1） | 0 | 15.21530 |
| 防御〔费 1，格挡字段 5〕（手牌 2） | 1 | 11.02519 |
| 结束回合 `EndTurn` | 2 | 1.73103 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s382"></a>
## 步 382 · 第 4 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 3.69790 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s383"></a>
## 步 383 · 第 5 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `2`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 1 | 14.36979 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 0号） | 3 | 13.68918 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 2 | 10.39026 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 4 | 9.80687 |
| 防御〔费 1，格挡字段 5〕（手牌 4） | 6 | 7.66010 |

O96 使用 96/96 次转移，返回 24 项。参考停止为 `C`。实际计划 · 确定性候选 #2。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #2 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 | 3.772493 | ✓ |
| #3 | 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 | 3.772493 | ✓ |
| #13 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 防御〔费 1，格挡字段 5〕（手牌 2） → 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 113/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 70/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 | 2.910259 | ✓ |
| #14 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） → 防御〔费 1，格挡字段 5〕（手牌 1） → 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 21 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 113/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 70/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 | 2.910259 | ✓ |

<a id="s384"></a>
## 步 384 · 第 5 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） · 原生 `1`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 1 | 14.42721 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 2 | 10.52200 |
| 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,4]]`〕（手牌 0） | 0 | 8.27633 |
| 防御〔费 1，格挡字段 5〕（手牌 2） | 3 | 7.78519 |
| 防御〔费 1，格挡字段 5〕（手牌 3） | 4 | 7.72842 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s385"></a>
## 步 385 · 第 5 回合

**实际执行** · 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） · 原生 `0`。

**Actor 首选** · 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0） | 0 | 9.82828 |
| 防御〔费 1，格挡字段 5〕（手牌 2） | 2 | 7.78524 |
| 防御〔费 1，格挡字段 5〕（手牌 1） | 1 | 7.70739 |
| 结束回合 `EndTurn` | 3 | -2.73309 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s386"></a>
## 步 386 · 第 5 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

**Actor 首选** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 8.31326 |
| 防御〔费 1，格挡字段 5〕（手牌 1） | 1 | 8.21215 |
| 结束回合 `EndTurn` | 2 | -1.59360 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s387"></a>
## 步 387 · 第 5 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

**Actor 首选** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 9.32655 |
| 结束回合 `EndTurn` | 1 | 0.37950 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s388"></a>
## 步 388 · 第 5 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 2.13610 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s389"></a>
## 步 389 · 第 6 回合

**实际执行** · 狂怒〔费 0〕（手牌 0） · 原生 `0`。

**Actor 首选** · 狂怒〔费 0〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 狂怒〔费 0〕（手牌 0） | 0 | 16.55172 |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 3，目标 0号） | 4 | 10.72476 |
| 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 0号） | 6 | 10.03378 |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 3，目标 1号） | 5 | 9.89519 |
| 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号） | 7 | 8.93594 |

O96 使用 96/96 次转移，返回 20 项。参考停止为 `C`。实际计划 · 确定性候选 #14。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #8 | 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #15 | 狂怒〔费 0〕（手牌 0） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #14 | 狂怒〔费 0〕（手牌 0） → 防御〔费 1，格挡字段 5〕（手牌 1） → 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 6 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4 | -2.739659 | ✓ |
| #7 | 防御〔费 1，格挡字段 5〕（手牌 2） → 狂怒〔费 0〕（手牌 0） → 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 6 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4 | -2.741842 | ✓ |

<a id="s390"></a>
## 步 390 · 第 6 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 1） · 原生 `2`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 3，目标 0号） · 原生 `5`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 3，目标 0号） | 5 | 10.14334 |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 2，目标 0号） | 3 | 10.13568 |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 2，目标 1号） | 4 | 9.77613 |
| 愤怒〔费 0，伤害字段 6〕（手牌 3，目标 1号） | 6 | 8.86614 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 8.81080 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s391"></a>
## 步 391 · 第 6 回合

**实际执行** · 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号） · 原生 `3`。

**Actor 首选** · 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号） | 3 | 11.76446 |
| 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 0号） | 2 | 11.34768 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 0号） | 4 | 10.94351 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 5 | 10.54149 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 9.57158 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s392"></a>
## 步 392 · 第 6 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 3 | 12.62085 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 2 | 12.48181 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 10.14867 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 9.52198 |
| 结束回合 `EndTurn` | 4 | -0.56759 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s393"></a>
## 步 393 · 第 6 回合

**实际执行** · 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 10.66846 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 10.38678 |
| 结束回合 `EndTurn` | 2 | 1.16347 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s394"></a>
## 步 394 · 第 6 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 3.50774 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s395"></a>
## 步 395 · 第 7 回合

**实际执行** · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） · 原生 `2`。

**Actor 首选** · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） | 2 | 7.26151 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 3，目标 0号） | 6 | 6.97710 |
| 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 1号） | 3 | 6.45300 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 5.62216 |
| 打击〔费 1，伤害字段 6〕（手牌 2，目标 0号） | 4 | 5.53223 |

O96 使用 96/96 次转移，返回 32 项。参考停止为 `terminal`。实际计划 · 确定性候选 #0。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #0 | 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） → 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #1 | 与我一战！〔费 2，伤害字段 5〕（手牌 3，目标 0号） → 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #2 | 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 1号） → 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |
| #3 | 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） → 愤怒+〔费 0，伤害字段 8〕（手牌 0，目标 0号） → 与我一战！〔费 2，伤害字段 5〕（手牌 1，目标 0号） → 结束回合 `EndTurn` | 终局 0 HP | 0.000000 | ✓ |

<a id="s396"></a>
## 步 396 · 第 7 回合

**实际执行** · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） · 原生 `4`。

**Actor 首选** · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） · 原生 `4`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） | 4 | 6.90553 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） | 5 | 5.38635 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 5.36403 |
| 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） | 2 | 5.36280 |
| 打击〔费 1，伤害字段 6〕（手牌 1，目标 1号） | 3 | 4.03481 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s397"></a>
## 步 397 · 第 7 回合

**实际执行** · 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） · 原生 `2`。

**Actor 首选** · 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号） | 2 | 5.33511 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 5.31491 |
| 打击〔费 1，伤害字段 6〕（手牌 1，目标 1号） | 3 | 4.39110 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 4.22712 |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 2） | 4 | 3.47224 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="s398"></a>
## 步 398 · 第 7 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | -4.12090 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

## 前序战斗随机报价索引

下表是较早的随机决策根。完整各条件短带及终点在 `b_quotes` / `c_quotes` 机器证据中。

| 原生步 | 类别 | 房型 | 均值 | 真实应用 |
| --- | --- | --- | --- | --- |
| 5 | B | Weak | 65.06674087047577 | 未改选 |
| 6 | B | Weak | 64.38776326179504 | 未改选 |
| 7 | B | Weak | 56.46805548667908 | 未改选 |
| 8 | B | Weak | 59.0845342874527 | 未改选 |
| 22 | C | Weak | {"F":65.88253450393677,"12":65.4093045592308,"0":64.39000517129898,"2":65.34164127707481} | 未改选 |
| 23 | C | Weak | {"F":64.47662830352783,"10":65.74592339992523,"17":55.79958438873291,"12":65.4130048751831} | 改选 |
| 24 | C | Weak | {"F":65.74592339992523,"2":65.74592339992523,"14":58.57577443122864,"10":68.85882352292538} | 改选 |
| 25 | C | Weak | {"F":68.85882352292538,"2":68.85882352292538,"13":63.351107716560364,"4":69.60896903276443} | 未改选 |
| 26 | C | Weak | {"F":68.85882352292538,"2":69.60896903276443,"7":68.16129755973816,"4":68.22471058368683} | 未改选 |
| 28 | C | Weak | {"F":69.43620824813843,"5":64.3945722579956,"7":55.61915683746338,"4":64.39417815208435} | 未改选 |
| 29 | C | Weak | {"F":69.98588871955872,"0":70.45340192317963,"2":68.87952381372452} | 未改选 |
| 31 | C | Weak | {"F":66.09479475021362,"6":66.21590912342072,"7":56.56348919868469,"3":66.2155612707138} | 未改选 |
| 32 | C | Weak | {"F":66.35494661331177,"3":66.35459041595459,"7":57.088709354400635,"0":63.148746967315674} | 未改选 |
| 33 | C | Weak | {"F":66.35494661331177,"2":62.578372955322266,"4":61.70093297958374,"3":66.3545994758606} | 未改选 |
| 35 | C | Weak | {"F":66.72477340698242,"3":66.82949209213257,"5":62.60734987258911,"4":66.88487958908081} | 未改选 |
| 36 | C | Weak | {"F":66.72477340698242,"0":66.79479742050171,"3":62.3596168756485,"2":66.79318952560425} | 未改选 |
| 37 | C | Weak | {"F":66.72477340698242,"1":66.72409391403198,"2":65.21949887275696} | 未改选 |
| 38 | C | Weak | {"F":66.72477340698242,"1":66.70439529418945} | 未改选 |
| 64 | B | Weak | 91.03850483894348 | 未改选 |
| 74 | B | Normal | 85.81973823159933 | 未改选 |
| 99 | B | Normal | 79.0 | 未改选 |
| 100 | B | Normal | 79.0 | 未改选 |
| 125 | C | Normal | {"F":83.75416141748428,"2":81.07026648521423,"6":83.75416141748428,"3":80.78063225746155} | 未改选 |
| 126 | C | Normal | {"F":83.1729246377945,"2":82.94395130872726,"5":83.03367507457733,"3":82.33392318338156} | 未改选 |
| 127 | C | Normal | {"F":83.33642995357513,"3":83.48297870159149,"2":82.86144724488258,"0":83.3377323448658} | 未改选 |
| 128 | C | Normal | {"F":83.108095318079,"0":83.108095318079,"3":81.80838076025248,"2":77.45818096399307} | 未改选 |
| 129 | C | Normal | {"F":84.64162075519562,"1":83.8586191534996,"2":81.96865698695183,"3":81.80838076025248} | 未改选 |
| 130 | C | Normal | {"F":84.82562255859375,"0":84.82562255859375,"2":76.95330895483494} | 未改选 |
| 131 | C | Normal | {"F":84.64162075519562,"1":80.03163480758667} | 未改选 |
| 133 | C | Normal | {"F":75.93608808517456,"7":75.81396222114563,"0":75.8142077922821,"10":69.35037612915039} | 未改选 |
| 134 | C | Normal | {"F":77.42213153839111,"1":74.37727642059326,"4":74.80666399002075,"3":74.37727642059326} | 未改选 |
| 135 | C | Normal | {"F":77.27648258209229,"4":73.2734375,"6":74.44166946411133,"3":74.35440254211426} | 未改选 |
| 137 | C | Normal | {"F":76.92407739162445,"1":76.88736426830292,"5":76.81269407272339,"0":77.13474225997925} | 未改选 |
| 138 | C | Normal | {"F":77.22887897491455,"2":77.2602653503418,"1":77.22887897491455} | 未改选 |
| 139 | C | Normal | {"F":76.61927580833435,"1":77.04653596878052} | 未改选 |
| 153 | B | Boss | 38.85947799682617 | 未改选 |
| 154 | B | Boss | 38.7414493560791 | 未改选 |
| 155 | B | Boss | 39.14577102661133 | 未改选 |
| 156 | B | Boss | 39.11019515991211 | 未改选 |
| 169 | B | Boss | 44.15921497344971 | 未改选 |
| 170 | B | Boss | 43.39415740966797 | 未改选 |
| 171 | B | Boss | 44.46099376678467 | 未改选 |
| 182 | B | Boss | 43.79105234146118 | 未改选 |
| 200 | B | Boss | 34.0 | 未改选 |
| 208 | C | Weak | {"F":79.61683988571167,"4":79.61683988571167,"7":79.61700558662415,"13":75.92148707062006} | 未改选 |
| 209 | C | Weak | {"F":81.0,"4":81.0,"6":81.0,"12":77.66478228569031} | 未改选 |
| 210 | C | Weak | {"F":79.12631273269653,"6":77.80890476703644,"4":77.80869400501251,"9":77.65878093242645} | 未改选 |
| 211 | B | Weak | 77.84709739685059 | 未改选 |
| 212 | C | Weak | {"F":78.23367977142334,"1":78.18821096420288,"3":78.06036591529846,"2":78.23414182662964} | 未改选 |
| 213 | C | Weak | {"F":78.23367977142334,"1":78.12194275856018} | 未改选 |
| 244 | B | Weak | 89.0 | 未改选 |
| 245 | B | Weak | 89.0 | 未改选 |
| 246 | B | Weak | 89.0 | 未改选 |
| 266 | B | Normal | 67.61767435073853 | 改选 |
| 269 | B | Normal | 56.338677406311035 | 改选 |
| 275 | B | Normal | 56.0 | 未改选 |
| 276 | B | Normal | 56.0 | 未改选 |
| 277 | B | Normal | 50.42462921142578 | 未改选 |
| 278 | B | Normal | 56.0 | 未改选 |
| 287 | C | Normal | {"F":51.16532564163208,"3":51.20711135864258,"5":51.16532564163208,"4":50.42297887802124} | 未改选 |
| 288 | C | Normal | {"F":51.16532564163208,"3":50.379061698913574,"4":51.16532564163208,"1":51.16531276702881} | 未改选 |
| 289 | C | Normal | {"F":51.16532564163208,"3":51.16532564163208,"1":51.16484785079956,"4":39.53844594955444} | 未改选 |
| 290 | C | Normal | {"F":48.439462661743164,"2":48.439462661743164,"0":48.43918991088867,"3":38.52345657348633} | 未改选 |
| 291 | C | Normal | {"F":48.439462661743164,"0":48.439462661743164,"2":41.22761344909668,"3":40.018646240234375} | 未改选 |
| 292 | C | Normal | {"F":51.16532564163208,"1":51.24958419799805} | 未改选 |
| 294 | C | Normal | {"F":40.000290870666504,"3":42.53497862815857,"4":34.57111597061157,"2":39.4776793718338} | 改选 |
| 295 | C | Normal | {"F":42.53497862815857,"2":42.33263444900513,"3":40.209919452667236,"1":42.033971562981606} | 未改选 |
| 297 | C | Normal | {"F":26.31371307373047,"2":26.313729286193848,"1":26.193039417266846,"5":20.8551614433527} | 未改选 |
| 298 | C | Normal | {"F":26.206977605819702,"1":26.20697021484375,"4":24.584137439727783,"0":25.281346321105957} | 未改选 |
| 299 | C | Normal | {"F":26.310786485671997,"0":25.281537532806396,"3":26.205251693725586,"2":29.275382041931152} | 改选 |
| 301 | C | Normal | {"F":15.10695743560791,"1":15.062049865722656,"5":11.39405345916748,"0":17.085702896118164} | 改选 |
| 302 | C | Normal | {"F":17.085702896118164,"0":17.03657054901123,"4":16.438593864440918,"2":20.990391731262207} | 改选 |
| 303 | C | Normal | {"F":20.990391731262207,"0":21.092540740966797,"2":20.527125358581543} | 未改选 |
| 316 | C | Normal | {"F":40.451287269592285,"0":39.87695598602295,"4":33.62240028381348,"1":39.88045692443848} | 未改选 |
| 317 | C | Normal | {"F":34.05534744262695,"1":34.06023693084717,"3":30.27566146850586,"2":34.05534744262695} | 未改选 |
| 318 | C | Normal | {"F":42.327516078948975,"0":42.32885241508484,"2":40.2628128528595} | 未改选 |
| 319 | C | Normal | {"F":37.25331735610962,"1":35.492857456207275} | 未改选 |
| 321 | C | Normal | {"F":43.975980043411255,"3":43.975980043411255,"8":13.384377479553223,"2":35.69480657577515} | 未改选 |
| 322 | C | Normal | {"F":49.0,"6":41.08979845046997,"7":13.384850025177002,"1":41.023940563201904} | 未改选 |
| 323 | C | Normal | {"F":36.39804148674011,"1":36.39804148674011,"11":36.56955909729004,"12":6.899767875671387} | 未改选 |
| 324 | C | Normal | {"F":42.69405198097229,"7":42.69403290748596,"9":42.69380855560303,"10":12.79775619506836} | 未改选 |
| 325 | C | Normal | {"F":42.710724115371704,"1":42.710487604141235,"7":42.71066617965698,"8":18.09147411584854} | 未改选 |
| 326 | C | Normal | {"F":42.69405198097229,"1":42.69413113594055,"4":42.92852258682251,"6":24.996699512004852} | 未改选 |
| 327 | C | Normal | {"F":36.416733264923096,"1":36.39713740348816,"7":29.54984402656555,"3":36.406954765319824} | 未改选 |
| 328 | C | Normal | {"F":36.416733264923096,"0":36.7879478931427,"2":33.43774914741516} | 未改选 |
| 330 | B | Normal | 38.0 | 未改选 |
| 340 | C | Normal | {"F":72.95629739761353,"2":72.92336845397949,"5":72.80050826072693,"11":72.95629739761353} | 未改选 |
| 341 | C | Normal | {"F":72.79876136779785,"1":72.79158020019531,"7":72.79876136779785,"5":72.85202074050903} | 未改选 |
| 342 | C | Normal | {"F":72.89389657974243,"4":72.85628128051758,"6":72.89389657974243,"5":72.96401190757751} | 未改选 |
| 343 | C | Normal | {"F":72.88825225830078,"3":72.88803148269653,"4":72.88825225830078,"1":72.83932161331177} | 未改选 |
| 344 | C | Normal | {"F":72.93829369544983,"1":72.93829369544983,"2":72.43353986740112,"3":72.83965420722961} | 未改选 |
| 345 | C | Normal | {"F":72.98833513259888,"1":73.35382032394409,"2":72.90255880355835} | 未改选 |
