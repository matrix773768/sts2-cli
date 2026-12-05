# 12H 开发集首次实际动作分歧复盘

指定七个现场的完整手牌、菜单、双路线及补充复现实验见[原生决策战斗记录](physical-decision-review.md)。

两臂均从同一入口和物理前缀开始。动作带中的数值是当步合法菜单索引，步号从 0 开始。R 按首次实际揭晓类别选例，V 的改善对照取同一开发集 Boss 结算 HP 增幅最大的两场。入口卡组保留顺序和重复实例。索引相对外置 experiment-logs/rep12h-night-v1。

[12H 诊断索引](diagnosis-h2.json) · [原始诊断分组](../../../sts2-assets/experiment-logs/rep12h-night-v1/diagnosis-h2.json.gz)

| 模块 | 病例 | 世界 / 楼层 | 遭遇 | A32 → 模块结算 HP |
| --- | --- | --- | --- | ---: |
| R4096 | 随机抽牌损失 | 4294200065 / 7 | TERROR_EEL_ELITE | 66 → 39 |
| R4096 | 随机抽牌损失 | 4294200040 / 16 | WATERFALL_GIANT_BOSS | 21 → 0 |
| R4096 | 其他随机效果损失 | 4294200018 / 4 | SEAPUNK_NORMAL | 36 → 20 |
| R4096 | 其他随机效果损失 | 4294200014 / 16 | WATERFALL_GIANT_BOSS | 9 → 0 |
| R4096 | EndTurn 损失 | 4294200021 / 16 | LAGAVULIN_MATRIARCH_BOSS | 60 → 34 |
| V65536 | Boss 退化 | 4294200060 / 16 | LAGAVULIN_MATRIARCH_BOSS | 75 → 27 |
| V65536 | Boss 退化 | 4294200035 / 16 | SOUL_FYSH_BOSS | 71 → 49 |
| V65536 | Boss 退化 | 4294200040 / 16 | WATERFALL_GIANT_BOSS | 21 → 0 |
| V65536 | Boss 改善对照 | 4294200006 / 16 | WATERFALL_GIANT_BOSS | 52 → 71 |
| V65536 | Boss 改善对照 | 4294200067 / 16 | SOUL_FYSH_BOSS | 0 → 8 |

## R4096 · 随机抽牌损失 · 4294200065 / 7 层

遭遇 TERROR_EEL_ELITE（Elite），入口 HP 71。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","Dismantle","Rebound","Injury","Headbutt","PommelStrike","Stomp"]`。入口最大 HP、金币、遗物与药水 `[80,245,[["BurningBlood",null],["BoomingConch",null],["Wuppy",null]],["BeetleJuice"]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,4,7,8,9,12,15]`。

两臂在第 18 步首次分歧。A32 选 1，R4096 选 2。共同战斗前缀 `[7,2,1,3,3,0,0,0,2,0,0,1,0,0,0,1,1,0]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

第 18 步的原生揭晓 `{"action":2,"binding":"PlayCard { hand_idx: 2, target: Some(0) }","card":2,"event":"unknown_draw","kind":"card","partial":{"enemy":[[-9,0]],"player":[0,0,-1]},"target":0}`。同根确定性参考方案（已与 A32 实行动作逐步对齐） `[1,0,0]`，R 预测相对价值差 +1.646445 HP。

两臂完整候选分数与平局表缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[1,0,0,0,1,1]`，结算 HP 66，胜，耗药 1。
- R4096 从分歧步起的实行动作 `[2,4,0,0,0,1,1,0,0,3]`，结算 HP 39，胜，耗药 1。

结算差 -27 HP。原始索引 `"diagnosis-h2.json.gz → R4096 → first_reveal/card/unknown_draw[0]"`，`"battles/h2/A/0056.json.gz#/rows/3"`，`"battles/h2/R4096/0056.json.gz#/rows/3"`，`"entry-sources/greedy/battle_dev/4294200064.json.gz#/1/settled/4"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0056.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/R4096/0056.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200064.json.gz)

## R4096 · 随机抽牌损失 · 4294200040 / 16 层

遭遇 WATERFALL_GIANT_BOSS（Boss），入口 HP 70。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","SetupStrikeCard","Breakthrough","DrumOfBattleCard","Taunt","Injury","IronWave","Stack","Anger","IronWave","IronWave","FightMe"]`。入口最大 HP、金币、遗物与药水 `[80,306,[["BurningBlood",null],["ScrollBoxes",null],["Wuppy",null],["CentennialPuzzle",null]],[]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,15,5,6,10,13,7,16,18,7,7,23]`。

两臂在第 2 步首次分歧。A32 选 4，R4096 选 3。共同战斗前缀 `[1,1]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

第 2 步的原生揭晓 `{"action":3,"binding":"PlayCard { hand_idx: 4, target: None }","card":4,"event":"unknown_draw","kind":"card","partial":{"enemy":[[0,0]],"player":[0,0,-1]},"target":null}`。同根确定性参考方案（已与 A32 实行动作逐步对齐） `[4,0]`，R 预测相对价值差 +1.476195 HP。

两臂完整候选分数与平局表缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[4,0,4,1,0,1,3,0,0,1,0,1,0,3,1,0,0,0,0,1,1,0,4,0,2,0,4,1,0,0,1,0,1,1,0,2,3,1,1,0,0,1,2,0]`，结算 HP 21，胜，耗药 0。
- R4096 从分歧步起的实行动作 `[3,0,4,2,0,2,0,0,0,0,4,0,1,1,0,1,0,0,0,0,4,1,0,1,3,0,4,0,0,0,3,1,0,0,0,1,3,1,0,0,2,2,1,0,3,1,1,1,0,0]`，结算 HP 0，败，耗药 0。

结算差 -21 HP。原始索引 `"diagnosis-h2.json.gz → R4096 → first_reveal/card/unknown_draw[1]"`，`"battles/h2/A/0036.json.gz#/rows/0"`，`"battles/h2/R4096/0036.json.gz#/rows/0"`，`"entry-sources/greedy/battle_dev/4294200040.json.gz#/0/settled/6"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0036.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/R4096/0036.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200040.json.gz)

## R4096 · 其他随机效果损失 · 4294200018 / 4 层

遭遇 SEAPUNK_NORMAL（Normal），入口 HP 56。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","Cinder","SetupStrikeCard","MoltenFist"]`。入口最大 HP、金币、遗物与药水 `[80,124,[["BurningBlood",null],["BoomingConch",null]],[]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,5,8,10]`。

两臂在第 0 步首次分歧。A32 选 1，R4096 选 3。共同战斗前缀 `[]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

第 0 步的原生揭晓 `{"action":3,"binding":"PlayCard { hand_idx: 2, target: Some(0) }","card":2,"event":"unknown_rng","kind":"card","partial":{"enemy":[[-18,0],[0,0]],"player":[0,0,-2]},"target":0}`。同根确定性参考方案（已与 A32 实行动作逐步对齐） `[1,3,0]`，R 预测相对价值差 +0.657378 HP。

两臂完整候选分数与平局表缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[1,3,0,5,0,1,0,4,3,0,0,3,3,0,3,1]`，结算 HP 36，胜，耗药 0。
- R4096 从分歧步起的实行动作 `[3,1,0,0,3,0,0,4,3,0,0,4,3,0,4,0,0,0,2]`，结算 HP 20，胜，耗药 0。

结算差 -16 HP。原始索引 `"diagnosis-h2.json.gz → R4096 → first_reveal/card/unknown_rng[0]"`，`"battles/h2/A/0015.json.gz#/rows/6"`，`"battles/h2/R4096/0015.json.gz#/rows/6"`，`"entry-sources/greedy/battle_dev/4294200016.json.gz#/2/settled/3"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0015.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/R4096/0015.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200016.json.gz)

## R4096 · 其他随机效果损失 · 4294200014 / 16 层

遭遇 WATERFALL_GIANT_BOSS（Boss），入口 HP 80。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad+1","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","MindBlast","TwinStrike","TwinStrike","Dismantle","Dismantle","BloodWall+1","Havoc+1","InfernalBlade+1","Cinder","Taunt+1","TwinStrike"]`。入口最大 HP、金币、遗物与药水 `[80,30,[["BurningBlood",null],["LeadPaperweight",null],["ToxicEgg",null],["BronzeScales",null]],[]]`。卡牌字典索引 `[0,0,15,0,0,1,1,1,1,2,3,4,5,5,8,8,12,16,20,21,22,5]`。

两臂在第 19 步首次分歧。A32 选 1，R4096 选 0。共同战斗前缀 `[1,0,0,0,3,2,3,1,2,0,0,1,3,0,4,2,1,0,0]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

第 19 步的原生揭晓 `{"action":0,"binding":"PlayCard { hand_idx: 0, target: Some(0) }","card":0,"event":"unknown_rng","kind":"card","partial":{"enemy":[[-18,0]],"player":[0,0,-2]},"target":0}`。同根确定性参考方案（已与 A32 实行动作逐步对齐） `[1,2,1,0]`，R 预测相对价值差 +1.620771 HP。

两臂完整候选分数与平局表缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[1,2,1,0,0,1,0,0,2,0,1,5,0,0,2,0,0,3,0,1,0,0,0,0,1,2,0]`，结算 HP 9，胜，耗药 0。
- R4096 从分歧步起的实行动作 `[0,2,0,0,1,0,0,2,0,1,1,0,0,2,0,0,4,1,0,0,0,3,2,0,0]`，结算 HP 0，败，耗药 0。

结算差 -9 HP。原始索引 `"diagnosis-h2.json.gz → R4096 → first_reveal/card/unknown_rng[1]"`，`"battles/h2/A/0013.json.gz#/rows/1"`，`"battles/h2/R4096/0013.json.gz#/rows/1"`，`"entry-sources/greedy/battle_dev/4294200008.json.gz#/6/settled/6"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0013.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/R4096/0013.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200008.json.gz)

## R4096 · EndTurn 损失 · 4294200021 / 16 层

遭遇 LAGAVULIN_MATRIARCH_BOSS（Boss），入口 HP 79。入口卡组 `["StrikeIronclad+1","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","Inflame","Uppercut+1","StampedeCard","IronWave","Anger","PerfectedStrike"]`。入口最大 HP、金币、遗物与药水 `[86,303,[["BurningBlood",null],["FishingRod",null],["BowlerHat",null],["MealTicket",null]],["RegenPotion","GlowwaterPotion"]]`。卡牌字典索引 `[20,0,0,0,0,1,1,1,1,2,3,6,10,13,15,17,7]`。

两臂在第 5 步首次分歧。A32 选 4，R4096 选 5。共同战斗前缀 `[0,0,0,0,0]`。

分歧前已归档的公开 C 投影（卡牌编号按入口来源文件的 cards 表解码） `{"bag":[[17,1],[1,1]],"block":5,"bottom":[],"choice":null,"discard":[15,0,0,20,6,1,0,7,10,1,0],"enemies":[{"attack":null,"block":12,"consecutive":1,"hp":233,"intent":"Sleep","kind":"MonsterId(\"LagavulinMatriarch\")","max_hp":233,"powers":[["Plating",12],["Asleep",2]],"previous_intent":"Sleep","visible_intents":["Sleep"]}],"energy":0,"exhaust":[26,2,1],"gold":303,"hand":[],"hp":84,"max_energy":3,"max_hp":86,"phase":"PlayerTurnStart","play":[],"potion_slots":[],"potions":[],"powers":[["Stampede",1],["Regen",4]],"relics":[["BurningBlood",null],["FishingRod",null],["BowlerHat",null],["MealTicket",null]],"round":2,"stars":0,"terminal":null,"top":[],"turn":2}`。完整原生公开帧缺失。

第 5 步的原生揭晓 `{"action":5,"binding":"EndTurn","card":null,"event":"unknown_rng","kind":"end_turn","partial":{"enemy":[[0,0]],"player":[0,0,0]},"target":null}`。同根确定性参考方案（已与 A32 实行动作逐步对齐） `[4,3,0,0]`，R 预测相对价值差 +2.811030 HP。

第 6 步的原生揭晓 `{"action":5,"binding":"EndTurn","card":null,"event":"unknown_rng","kind":"end_turn","partial":{"enemy":[[0,0]],"player":[0,0,0]},"target":null}`。该步确定性备选动作序列 `[0,3,2,0]`，R 预测相对价值差 +3.080883 HP。

两臂完整候选分数与平局表缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[4,3,0,0,3,3,2,0,1,0,0,0,1,0,1,0,3,0,0,0,3,0,0]`，结算 HP 60，胜，耗药 2。
- R4096 从分歧步起的实行动作 `[5,5,1,2,0,3,0,2,0,0,1,3,2,0,0,4,0,0,0,1,0,2,1,0,3,0,0,0,0,1,1,2]`，结算 HP 34，胜，耗药 2。

结算差 -26 HP。原始索引 `"diagnosis-h2.json.gz → R4096 → first_reveal/end_turn/unknown_rng[0]"`，`"battles/h2/A/0019.json.gz#/rows/3"`，`"battles/h2/R4096/0019.json.gz#/rows/3"`，`"entry-sources/greedy/battle_dev/4294200016.json.gz#/5/settled/7"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0019.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/R4096/0019.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200016.json.gz)

## V65536 · Boss 退化 · 4294200060 / 16 层

遭遇 LAGAVULIN_MATRIARCH_BOSS（Boss），入口 HP 80。入口卡组 `["StrikeIronclad","StrikeIronclad+1","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","TwinStrike","Injury","DingyDagger","Hemokinesis","SwordBoomerang","Tremble","StampedeCard","Stomp","Unrelenting"]`。入口最大 HP、金币、遗物与药水 `[80,49,[["BurningBlood",null],["WingedBoots",null],["Wuppy",null],["LastingCandy",null],["Gorget",null]],["StableSerum"]]`。卡牌字典索引 `[0,7,0,0,0,1,1,1,8,2,3,4,9,10,11,12,15,16,19,20]`。

两臂在第 0 步首次分歧。A32 选 4，V65536 选 3。共同战斗前缀 `[]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

两臂完整候选分数与平局表缺失。A32 与 V 的分段方案边界及 V 预测差缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[4,6,0,0,1,0,0,0,2,0,0,4,1,0,0,0,1,0,3,2,0,1,0,2,0,0,0,0,1,1]`，结算 HP 75，胜，耗药 1。
- V65536 从分歧步起的实行动作 `[3,3,3,4,0,5,6,1,0,0,1,2,1,0,1,1,0,1,0,4,1,0,4,4,2,2,0,0,0,3,2,0,0,2,0,1,0,4,1,0]`，结算 HP 27，胜，耗药 1。

结算差 -48 HP。原始索引 `"diagnosis-h2.json.gz → V65536 → Boss[0]"`，`"battles/h2/A/0052.json.gz#/rows/5"`，`"battles/h2/V65536/0052.json.gz#/rows/5"`，`"entry-sources/greedy/battle_dev/4294200056.json.gz#/4/settled/5"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0052.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/V65536/0052.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200056.json.gz)

## V65536 · Boss 退化 · 4294200035 / 16 层

遭遇 SOUL_FYSH_BOSS（Boss），入口 HP 68。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","HellraiserCard","MoltenFist","Anger","Injury","Inflame","Bludgeon","Headbutt","IronWave","Thunderclap","MoltenFist","FightMe"]`。入口最大 HP、金币、遗物与药水 `[80,196,[["BurningBlood",null],["ArcaneScroll",null],["Wuppy",null],["Permafrost",null],["PaperPhrog",null]],[]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,4,7,9,10,13,16,17,14,15,7,23]`。

两臂在第 1 步首次分歧。A32 选 0，V65536 选 2。共同战斗前缀 `[4]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

两臂完整候选分数与平局表缺失。A32 与 V 的分段方案边界及 V 预测差缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[0,1,0,2,0,0,0,0,3,2,0,0,1,0,0,0,1,0,0,0,0,1,1,0,1,10,0,0,2,0,1]`，结算 HP 71，胜，耗药 0。
- V65536 从分歧步起的实行动作 `[2,0,0,2,0,0,0,0,3,2,0,0,0,0,0,4,1,0,0,1,1,1,0,2,0,0,0,0,0,1,0,0,4,0,0,0,2,0,0,2,1,0]`，结算 HP 49，胜，耗药 0。

结算差 -22 HP。原始索引 `"diagnosis-h2.json.gz → V65536 → Boss[1]"`，`"battles/h2/A/0032.json.gz#/rows/0"`，`"battles/h2/V65536/0032.json.gz#/rows/0"`，`"entry-sources/greedy/battle_dev/4294200032.json.gz#/3/settled/9"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0032.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/V65536/0032.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200032.json.gz)

## V65536 · Boss 退化 · 4294200040 / 16 层

遭遇 WATERFALL_GIANT_BOSS（Boss），入口 HP 70。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","SetupStrikeCard","Breakthrough","DrumOfBattleCard","Taunt","Injury","IronWave","Stack","Anger","IronWave","IronWave","FightMe"]`。入口最大 HP、金币、遗物与药水 `[80,306,[["BurningBlood",null],["ScrollBoxes",null],["Wuppy",null],["CentennialPuzzle",null]],[]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,15,5,6,10,13,7,16,18,7,7,23]`。

两臂在第 24 步首次分歧。A32 选 4，V65536 选 2。共同战斗前缀 `[1,1,4,0,4,1,0,1,3,0,0,1,0,1,0,3,1,0,0,0,0,1,1,0]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

两臂完整候选分数与平局表缺失。A32 与 V 的分段方案边界及 V 预测差缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[4,0,2,0,4,1,0,0,1,0,1,1,0,2,3,1,1,0,0,1,2,0]`，结算 HP 21，胜，耗药 0。
- V65536 从分歧步起的实行动作 `[2,3,0,0,4,1,0,0,1,0,1,2,1,1,1,1,0,1,2,1,0,1,2,1,0,0,0]`，结算 HP 0，败，耗药 0。

结算差 -21 HP。原始索引 `"diagnosis-h2.json.gz → V65536 → Boss[2]"`，`"battles/h2/A/0036.json.gz#/rows/0"`，`"battles/h2/V65536/0036.json.gz#/rows/0"`，`"entry-sources/greedy/battle_dev/4294200040.json.gz#/0/settled/6"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0036.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/V65536/0036.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200040.json.gz)

## V65536 · Boss 改善对照 · 4294200006 / 16 层

遭遇 WATERFALL_GIANT_BOSS（Boss），入口 HP 80。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","DemonFormCard","Injury","SwordBoomerang","PommelStrike","Salvo","Pillage","Headbutt","Headbutt"]`。入口最大 HP、金币、遗物与药水 `[80,34,[["BurningBlood",null],["NewLeaf",null],["Wuppy",null],["Shovel",null],["StoneCalendar",null],["StoneCracker",null]],["DexterityPotion"]]`。卡牌字典索引 `[0,0,0,0,1,1,1,1,2,3,4,8,10,15,16,17,18,18]`。

两臂在第 0 步首次分歧。A32 选 6，V65536 选 5。共同战斗前缀 `[]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

两臂完整候选分数与平局表缺失。A32 与 V 的分段方案边界及 V 预测差缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[6,1,1,6,1,2,0,6,2,0,2,3,0,0,7,4,3,2,7,0,0,3,1,0]`，结算 HP 52，胜，耗药 0。
- V65536 从分歧步起的实行动作 `[5,1,3,1,0,1,0,1,2,0,6,2,0,2,3,0,0,5,5,1,0,3,2,5,3]`，结算 HP 71，胜，耗药 1。

结算差 +19 HP。原始索引 `"H2 逐场原始账本"`，`"battles/h2/A/0005.json.gz#/rows/4"`，`"battles/h2/V65536/0005.json.gz#/rows/4"`，`"entry-sources/greedy/battle_dev/4294200000.json.gz#/6/settled/5"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0005.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/V65536/0005.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200000.json.gz)

## V65536 · Boss 改善对照 · 4294200067 / 16 层

遭遇 SOUL_FYSH_BOSS（Boss），入口 HP 45。入口卡组 `["StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","StrikeIronclad","DefendIronclad","DefendIronclad","DefendIronclad","DefendIronclad","Bash","AscendersBane","Glitterstream","FocusedStrikeCard","PerfectedStrike","Thunderclap","PerfectedStrike","TwinStrike","Dismantle","InfernalBlade","SetupStrikeCard","IronWave","Thunderclap"]`。入口最大 HP、金币、遗物与药水 `[80,265,[["BurningBlood",null],["Kaleidoscope",null],["GremlinHorn",null],["JuzuBracelet",null],["Gorget",null]],[]]`。卡牌字典索引 `[0,0,0,0,0,1,1,1,1,2,3,4,9,12,15,12,19,28,14,10,26,15]`。

两臂在第 8 步首次分歧。A32 选 3，V65536 选 1。共同战斗前缀 `[1,1,2,0,0,4,1,0]`。

分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。

两臂完整候选分数与平局表缺失。A32 与 V 的分段方案边界及 V 预测差缺失。原始账本没有逐步列出所有揭晓结果。

- A32 从分歧步起的实行动作 `[3,1,0,2,1,0,1,3,0,0,0,0,0,1,0,0]`，结算 HP 0，败，耗药 0。
- V65536 从分歧步起的实行动作 `[1,3,0,2,1,0,4,1,0,0,3,0,0,1]`，结算 HP 8，胜，耗药 0。

结算差 +8 HP。原始索引 `"H2 逐场原始账本"`，`"battles/h2/A/0058.json.gz#/rows/7"`，`"battles/h2/V65536/0058.json.gz#/rows/7"`，`"entry-sources/greedy/battle_dev/4294200064.json.gz#/3/settled/9"`。

[A32 原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/A/0058.json.gz) · [模块原始轨迹](../../../sts2-assets/experiment-logs/rep12h-night-v1/battles/h2/V65536/0058.json.gz) · [入口物理带](../../../sts2-assets/experiment-logs/rep12h-night-v1/entry-sources/greedy/battle_dev/4294200064.json.gz)
