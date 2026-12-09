# case-09 · 局外构筑结果

自然 seed `4022710089` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 橙型香盒 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 同族小队（`THE_KIN_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 无厌沙虫（`THE_INSATIABLE_BOSS`），从原生步骤 163 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 11/1/2 |
| 1 | 1 | (1, 1) | 弱怪 | 一群史莱姆（`SLIMES_WEAK`） 胜 64 → 69 HP | 64/80 · 99 金 · 无 | 69/80 · 111 金 · 无色药水 | 11/1/2 → 11/1/2 |
| 1 | 2 | (0, 2) | 商店 | 无 | 69/80 · 111 金 · 无色药水 | 69/80 · 11 金 · 无色药水 | 11/1/2 → 10/1/2 |
| 1 | 3 | (1, 3) | 事件 `BrainLeech` | 无 | 69/80 · 11 金 · 无色药水 | 69/80 · 11 金 · 无色药水 | 10/1/2 → 11/1/2 |
| 1 | 4 | (0, 4) | 商店 | 无 | 69/80 · 11 金 · 无色药水 | 69/80 · 11 金 · 无色药水 | 11/1/2 → 11/1/2 |
| 1 | 5 | (0, 5) | 弱怪 | 一只落单的小啃兽（`NIBBITS_WEAK`） 胜 69 → 65 HP | 69/80 · 11 金 · 无色药水 | 65/80 · 20 金 · 无 | 11/1/2 → 12/1/2 |
| 1 | 6 | (1, 6) | 营火 | 无 | 65/80 · 20 金 · 无 | 80/80 · 20 金 · 无 | 12/1/2 → 12/1/2 |
| 1 | 7 | (1, 7) | 无 | 无 | 80/80 · 56 金 · 无 | 80/80 · 56 金 · 无 | 12/1/2 → 12/1/3 |
| 1 | 8 | (2, 8) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 80 → 80 HP | 80/80 · 56 金 · 无 | 80/80 · 71 金 · 肌肉药水 | 12/1/3 → 13/1/3 |
| 1 | 9 | (3, 9) | 无 | 无 | 80/80 · 104 金 · 肌肉药水 | 80/80 · 104 金 · 肌肉药水 | 13/1/3 → 13/1/4 |
| 1 | 10 | (4, 10) | 营火 | 无 | 80/80 · 104 金 · 肌肉药水 | 80/80 · 104 金 · 肌肉药水 | 13/1/4 → 13/2/4 |
| 1 | 11 | (3, 11) | 事件 `ByrdonisNest` | 无 | 80/80 · 104 金 · 肌肉药水 | 87/87 · 104 金 · 肌肉药水 | 13/2/4 → 13/2/4 |
| 1 | 12 | (4, 12) | 普通 | 密林植物（`SNAPPING_JAXFRUIT_NORMAL`） 胜 87 → 87 HP | 87/87 · 104 金 · 肌肉药水 | 87/87 · 111 金 · 无 | 13/2/4 → 14/2/4 |
| 1 | 13 | (5, 13) | 商店 | 无 | 87/87 · 111 金 · 无 | 87/87 · 13 金 · 无 | 14/2/4 → 16/2/4 |
| 1 | 14 | (6, 14) | 普通 | 方柱构装体（`CUBEX_CONSTRUCT_NORMAL`） 胜 87 → 87 HP | 87/87 · 13 金 · 无 | 87/87 · 22 金 · 无 | 16/2/4 → 17/2/4 |
| 1 | 15 | (6, 15) | 营火 | 无 | 87/87 · 22 金 · 无 | 87/87 · 22 金 · 无 | 17/2/4 → 17/3/4 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 同族小队（`THE_KIN_BOSS`） 胜 87 → 48 HP | 87/87 · 22 金 · 无 | 79/87 · 97 金 · 无 | 17/3/4 → 18/3/4 |
| 2 | 16 | 无 | 无 | 无 | 79/87 · 97 金 · 无 | 79/87 · 97 金 · 无 | 18/3/5 → 18/3/5 |
| 2 | 17 | (5, 1) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 79 → 85 HP | 79/87 · 97 金 · 无 | 85/87 · 106 金 · 无 | 18/3/5 → 19/3/5 |
| 2 | 18 | (6, 2) | 事件 `SlipperyBridge` | 无 | 85/87 · 106 金 · 无 | 85/87 · 106 金 · 无 | 19/3/5 → 18/3/5 |
| 2 | 19 | (6, 3) | 弱怪 | 偷窃草蜢（`THIEVING_HOPPER_WEAK`） 胜 85 → 82 HP | 85/87 · 106 金 · 无 | 82/87 · 115 金 · 无 | 18/3/5 → 19/3/5 |
| 2 | 20 | (6, 4) | 普通 | 胧光怪（`THE_OBSCURA_NORMAL`） 胜 82 → 85 HP | 82/87 · 115 金 · 无 | 85/87 · 123 金 · 固化药水 | 19/3/5 → 20/3/5 |
| 2 | 21 | (6, 5) | 营火 | 无 | 85/87 · 123 金 · 固化药水 | 87/87 · 123 金 · 固化药水 | 20/3/5 → 20/3/5 |
| 2 | 22 | (6, 6) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 87 → 62 HP | 87/87 · 123 金 · 固化药水 | 62/87 · 131 金 · 能力药水 | 20/3/5 → 21/3/5 |
| 2 | 23 | (6, 7) | 营火 | 无 | 62/87 · 131 金 · 能力药水 | 87/87 · 131 金 · 能力药水 | 21/3/5 → 21/3/5 |
| 2 | 24 | (5, 8) | 无 | 无 | 87/87 · 167 金 · 能力药水 | 87/87 · 167 金 · 能力药水 | 21/3/5 → 21/3/6 |
| 2 | 25 | (4, 9) | 精英 | 感染棱柱（`INFESTED_PRISMS_ELITE`） 胜 87 → 68 HP | 87/87 · 167 金 · 能力药水 | 68/87 · 212 金 · 无 | 21/3/6 → 21/3/7 |
| 2 | 26 | (4, 10) | 商店 | 无 | 68/87 · 212 金 · 无 | 68/87 · 9 金 · 无 | 21/3/7 → 22/3/8 |
| 2 | 27 | (4, 11) | 营火 | 无 | 68/87 · 9 金 · 无 | 87/87 · 9 金 · 无 | 22/3/8 → 22/3/8 |
| 2 | 28 | (4, 12) | 普通 | 虱虫之祖（`LOUSE_PROGENITOR_NORMAL`） 胜 87 → 70 HP | 87/87 · 9 金 · 无 | 70/87 · 32 金 · 肌肉药水 | 22/3/8 → 22/3/8 |
| 2 | 29 | (5, 13) | 精英 | 蜂群术士（`ENTOMANCER_ELITE`） 胜 70 → 10 HP | 70/87 · 32 金 · 肌肉药水 | 10/87 · 80 金 · 敏捷药水 | 22/3/8 → 23/4/9 |
| 2 | 30 | (5, 14) | 营火 | 无 | 10/87 · 80 金 · 敏捷药水 | 36/87 · 80 金 · 敏捷药水 | 23/4/9 → 23/4/9 |
| 2 | 31 | (3, 15) | Boss | 无厌沙虫（`THE_INSATIABLE_BOSS`） 死 36 → 0 HP | 36/87 · 80 金 · 敏捷药水 | 0/87 · 80 金 · 无 | 23/4/9 → 23/4/9 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 87/87，金币 22，药水 无，17 张牌 / 3 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、愤怒（`Anger`）〔费 0，伤害字段 6〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 48/87，金币 22，药水 无，17 张牌 / 3 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、愤怒（`Anger`）〔费 0，伤害字段 6〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 79/87，金币 97，药水 无，18 张牌 / 3 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 62/87，金币 131，药水 0号 能力药水，21 张牌 / 3 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 36/87，金币 80，药水 0号 敏捷药水，23 张牌 / 4 张已升级，9 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 ×2、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 0〕、紫水晶茄子〔计数 0〕、节日拉炮〔计数 0〕、会员卡〔计数 0〕、斗篷扣〔计数 —〕

### 真实终止库存

第 2 幕 F31，HP 0/87，金币 80，药水 无，23 张牌 / 4 张已升级，9 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 ×2、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 0〕、紫水晶茄子〔计数 0〕、节日拉炮〔计数 0〕、会员卡〔计数 0〕、斗篷扣〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s21"></a>
### 卡奖 · 步 21 · 第 1 幕 F1

HP 69/80，金币 99，药水 无，11 张牌 / 1 张已升级，2 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.435044 | 未选 |
| 1 | 战鼓（`DrumOfBattleCard`）〔费 1〕 | [战鼓](../cards.md#card-drumofbattlecard) · 抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。 | 合法 | 0.434260 | 未选 |
| 2 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.433722 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.477850 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s29"></a>
### 卡奖 · 步 29 · 第 1 幕 F3

HP 69/80，金币 11，药水 0号 无色药水，10 张牌 / 1 张已升级，2 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | — | 未选 |
| 1 | 战鼓（`DrumOfBattleCard`）〔费 1〕 | [战鼓](../cards.md#card-drumofbattlecard) · 抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。 | 合法 | — | 未选 |
| 2 | 狱火（`InfernoCard`）〔费 1〕 | [狱火](../cards.md#card-infernocard) · Inferno (Uncommon, 1 energy, Power). Apply Inferno(6) to the player and bump the power's per-instance `counter` (== `self_damage` accumulator) by 1. Pin: ` | 合法 | — | 实际选择 |
| 3 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | — | 未选 |
| 4 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | — | 未选 |

**实际结算** · 牌组 + 狱火〔费 1〕 ×1。

**REP-5 回退 logits** · 0号 1.3427、1号 0.1053、2号 5.3073、3号 0.6019、4号 -0.0170、5号 -5.4494。

<a id="s47"></a>
### 卡奖 · 步 47 · 第 1 幕 F5

HP 65/80，金币 11，药水 无，11 张牌 / 1 张已升级，2 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾、狱火

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.472929 | 实际选择 |
| 1 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.394376 | 未选 |
| 2 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.438460 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.458351 | 未选 |

**实际结算** · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1。

<a id="s66"></a>
### 卡奖 · 步 66 · 第 1 幕 F8

HP 80/80，金币 56，药水 0号 肌肉药水，12 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾、狱火、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.506455 | 未选 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.555315 | 实际选择 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.540977 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.520744 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="s93"></a>
### 卡奖 · 步 93 · 第 1 幕 F12

HP 87/87，金币 104，药水 无，13 张牌 / 2 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾、狱火、铁斩波、挑衅+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.745835 | 未选 |
| 1 | 黑暗之拥（`DarkEmbraceCard`）〔费 2〕 | [黑暗之拥](../cards.md#card-darkembracecard) · Dark Embrace (Rare, 2 energy, Power). Draw 1 on exhaust — listener path. | 合法 | 0.663536 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.750574 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.733973 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="s115"></a>
### 卡奖 · 步 115 · 第 1 幕 F14

HP 87/87，金币 13，药水 无，16 张牌 / 2 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾、狱火、铁斩波、挑衅+、挑衅 ×2、重锤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战鼓（`DrumOfBattleCard`）〔费 1〕 | [战鼓](../cards.md#card-drumofbattlecard) · 抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。 | 合法 | 0.624467 | 未选 |
| 1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.725171 | 未选 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.853311 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.716750 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s160"></a>
### 卡奖 · 步 160 · 第 1 幕 F16

HP 48/87，金币 22，药水 无，17 张牌 / 3 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、痛击、进阶之灾、狱火+、铁斩波、挑衅+、挑衅 ×2、重锤、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 黑暗之拥（`DarkEmbraceCard`）〔费 2〕 | [黑暗之拥](../cards.md#card-darkembracecard) · Dark Embrace (Rare, 2 energy, Power). Draw 1 on exhaust — listener path. | 合法 | 0.489374 | 未选 |
| 1 | 好勇斗狠（`AggressionCard`）〔费 1〕 | [好勇斗狠](../cards.md#card-aggressioncard) · Aggression (Rare, 1 energy, Power). | 合法 | 0.668531 | 未选 |
| 2 | 原始力量（`PrimalForce`）〔费 0〕 | [原始力量](../cards.md#card-primalforce) · Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`. | 合法 | 0.873910 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.589962 | 未选 |

**实际结算** · 牌组 + 原始力量〔费 0〕 ×1。

<a id="s175"></a>
### 卡奖 · 步 175 · 第 2 幕 F17

HP 85/87，金币 97，药水 无，18 张牌 / 3 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、铁斩波、挑衅+、挑衅 ×2、重锤、愤怒、原始力量、破击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.981991 | 未选 |
| 1 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.989620 | 实际选择 |
| 2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.982464 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.986582 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s190"></a>
### 卡奖 · 步 190 · 第 2 幕 F19

HP 82/87，金币 106，药水 无，17 张牌 / 3 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.988274 | 未选 |
| 1 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.989252 | 实际选择 |
| 2 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.987380 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.988487 | 未选 |

**实际结算** · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1。

<a id="s210"></a>
### 卡奖 · 步 210 · 第 2 幕 F20

HP 85/87，金币 115，药水 无，19 张牌 / 3 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击、铁斩波、重锤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | [邪眼](../cards.md#card-evileye) · Evil Eye (Uncommon, 1 energy, 8 block, Self). | 合法 | 0.982292 | 未选 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.988070 | 实际选择 |
| 2 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.986265 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.985651 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="s240"></a>
### 卡奖 · 步 240 · 第 2 幕 F22

HP 62/87，金币 123，药水 无，20 张牌 / 3 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击、铁斩波、重锤、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 无惧疼痛（`FeelNoPainCard`）+〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | 0.959178 | 未选 |
| 1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.967436 | 未选 |
| 2 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.967950 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.967194 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="s267"></a>
### 卡奖 · 步 267 · 第 2 幕 F25

HP 68/87，金币 167，药水 无，21 张牌 / 3 张已升级，7 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击、铁斩波、重锤、飞剑回旋镖、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.959718 | 未选 |
| 1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.962326 | 未选 |
| 2 | 战鼓（`DrumOfBattleCard`）〔费 1〕 | [战鼓](../cards.md#card-drumofbattlecard) · 抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。 | 合法 | 0.955607 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.965387 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s298"></a>
### 卡奖 · 步 298 · 第 2 幕 F28

HP 70/87，金币 9，药水 0号 肌肉药水，22 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击、铁斩波、重锤、飞剑回旋镖 ×2、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.941599 | 未选 |
| 1 | 彼岸咆哮（`HowlFromBeyond`）〔费 3，伤害字段 18〕 | [彼岸咆哮](../cards.md#card-howlfrombeyond) · Howl from Beyond (Uncommon, 3 energy, `AllEnemies` 16 damage). | 合法 | 0.951658 | 未选 |
| 2 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.949128 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.953719 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s325"></a>
### 卡奖 · 步 325 · 第 2 幕 F29

HP 10/87，金币 32，药水 0号 敏捷药水，22 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×4、打击+、防御 ×3、进阶之灾、狱火+、挑衅+、挑衅 ×2、愤怒 ×2、原始力量、破击、铁斩波、重锤、飞剑回旋镖 ×2、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.187021 | 实际选择 |
| 1 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.147025 | 未选 |
| 2 | 地狱之刃（`InfernalBlade`）+〔费 0〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.181947 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.168197 | 未选 |

**实际结算** · 牌组 + 熔融之拳+〔费 1，伤害字段 14〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 橙型香盒 无 → (None, True)

<a id="s1"></a>
### 步 1 · 第 1 幕 F0 · 地图

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `UpgradeDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`UpgradeDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`UpgradeDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`UpgradeDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`UpgradeDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`UpgradeDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`UpgradeDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`UpgradeDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`UpgradeDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`UpgradeDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕
- **实际** · `UpgradeDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×1、+ 打击+〔费 1，伤害字段 9〕 ×1

<a id="s20"></a>
### 步 20 · 第 1 幕 F1 · 战后奖励

HP 69/80，金币 99，药水 无，11 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/ColorlessPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/ColorlessPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s22"></a>
### 步 22 · 第 1 幕 F1 · 战后奖励

HP 69/80，金币 99，药水 无，11 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/ColorlessPotion、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/ColorlessPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/ColorlessPotion
- **结算** · 药水 无 → 无色药水

<a id="s23"></a>
### 步 23 · 第 1 幕 F1 · 战后奖励

HP 69/80，金币 99，药水 0号 无色药水，11 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 99 → 111

<a id="s25"></a>
### 步 25 · 第 1 幕 F2 · 商店

HP 69/80，金币 111，药水 0号 无色药水，11 张牌 / 1 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 全身撞击（`BodySlam`）〔费 1〕 | 51 | 可买 |  |
| cards/1 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 25 | 可买 | 特价 |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 可买 |  |
| cards/3 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | 76 | 可买 |  |
| cards/4 | 撕裂（`RuptureCard`）〔费 1〕 | 75 | 可买 |  |
| cards/5 | 花样百出（`JackOfAllTrades`）〔费 0〕 | 89 | 可买 |  |
| cards/6 | 乱战（`MayhemCard`）〔费 2〕 | 173 | 当前不可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 161 | 当前不可买 |  |
| relics/1 | 卡戎之灰（`CharonsAshes`） | 265 | 当前不可买 |  |
| relics/2 | 算盘（`TheAbacus`） | 217 | 当前不可买 |  |
| potions/0 | 复制药水（`Duplicator`） | 71 | 可买 |  |
| potions/1 | 攻击药水（`AttackPotion`） | 48 | 可买 |  |
| potions/2 | 爆炸安瓿（`ExplosiveAmpoule`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 10 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 全身撞击〔费 1〕 · 51 金币、`ShopBuyCard { idx: 1 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 25 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 巨像〔费 1，格挡字段 4〕 · 76 金币、`ShopBuyCard { idx: 4 }` · 撕裂〔费 1〕 · 75 金币、`ShopBuyCard { idx: 5 }` · 花样百出〔费 0〕 · 89 金币、`ShopBuyPotion { idx: 0 }` · 复制药水 · 71 金币、`ShopBuyPotion { idx: 1 }` · 攻击药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 爆炸安瓿 · 48 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕
- **结算** · 金币 111 → 11 · 牌组 − 防御〔费 1，格挡字段 5〕 ×1

<a id="s26"></a>
### 步 26 · 第 1 幕 F2 · 商店

HP 69/80，金币 11，药水 0号 无色药水，10 张牌 / 1 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 全身撞击（`BodySlam`）〔费 1〕 | 51 | 当前不可买 |  |
| cards/1 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 25 | 当前不可买 | 特价 |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/3 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | 76 | 当前不可买 |  |
| cards/4 | 撕裂（`RuptureCard`）〔费 1〕 | 75 | 当前不可买 |  |
| cards/5 | 花样百出（`JackOfAllTrades`）〔费 0〕 | 89 | 当前不可买 |  |
| cards/6 | 乱战（`MayhemCard`）〔费 2〕 | 173 | 当前不可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 161 | 当前不可买 |  |
| relics/1 | 卡戎之灰（`CharonsAshes`） | 265 | 当前不可买 |  |
| relics/2 | 算盘（`TheAbacus`） | 217 | 当前不可买 |  |
| potions/0 | 复制药水（`Duplicator`） | 71 | 当前不可买 |  |
| potions/1 | 攻击药水（`AttackPotion`） | 48 | 当前不可买 |  |
| potions/2 | 爆炸安瓿（`ExplosiveAmpoule`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 | 已使用 |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s28"></a>
### 步 28 · 第 1 幕 F3 · 事件 `BrainLeech`

HP 69/80，金币 11，药水 0号 无色药水，10 张牌 / 1 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.、`EventChoice { idx: 1 }` · rip · Take 5 damage, gain a colorless card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.
- **结算** · 公开库存相同

<a id="s31"></a>
### 步 31 · 第 1 幕 F4 · 商店

HP 69/80，金币 11，药水 0号 无色药水，11 张牌 / 1 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 26 | 当前不可买 | 特价 |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 52 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 52 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 51 | 当前不可买 |  |
| cards/4 | 撕裂（`RuptureCard`）〔费 1〕 | 72 | 当前不可买 |  |
| cards/5 | 心灵震慑（`MindBlast`）〔费 1〕 | 89 | 当前不可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 173 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 189 | 当前不可买 |  |
| relics/1 | 弹珠袋（`BagOfMarbles`） | 166 | 当前不可买 |  |
| relics/2 | 扭曲锤子（`GnarledHammer`） | 177 | 当前不可买 |  |
| potions/0 | 固化药水（`Fortifier`） | 75 | 当前不可买 |  |
| potions/1 | 瓶中精灵（`FairyInABottle`） | 104 | 当前不可买 |  |
| potions/2 | 熔炉的祝福（`BlessingOfTheForge`） | 72 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F5 · 战后奖励

HP 65/80，金币 11，药水 无，11 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s48"></a>
### 步 48 · 第 1 幕 F5 · 战后奖励

HP 65/80，金币 11，药水 无，12 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 11 → 20

<a id="s50"></a>
### 步 50 · 第 1 幕 F6 · 营火

HP 65/80，金币 20，药水 无，12 张牌 / 1 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 65 → 80

<a id="s52"></a>
### 步 52 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 56，药水 无，12 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/RedMask、`SkipReward { idx: 0 }` · Chest/RedMask、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/RedMask
- **结算** · 遗物 红面具 无 → (None, True)

<a id="s64"></a>
### 步 64 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 56，药水 无，12 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · Potion/FlexPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · Potion/FlexPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FlexPotion
- **结算** · 药水 无 → 肌肉药水

<a id="s65"></a>
### 步 65 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 56，药水 0号 肌肉药水，12 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s67"></a>
### 步 67 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 56，药水 0号 肌肉药水，13 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 56 → 71

<a id="s69"></a>
### 步 69 · 第 1 幕 F9 · 战后奖励

HP 80/80，金币 104，药水 0号 肌肉药水，13 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/SparklingRouge、`SkipReward { idx: 0 }` · Chest/SparklingRouge、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/SparklingRouge
- **结算** · 遗物 闪亮口红 无 → (None, True)

<a id="s71"></a>
### 步 71 · 第 1 幕 F10 · 营火

HP 80/80，金币 104，药水 0号 肌肉药水，13 张牌 / 1 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s72"></a>
### 步 72 · 第 1 幕 F10 · 营火

HP 80/80，金币 104，药水 0号 肌肉药水，13 张牌 / 1 张已升级，4 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击+〔费 1，伤害字段 9〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 9 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 10 }` · 狱火〔费 1〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 10 }` · 狱火〔费 1〕
- **结算** · 牌组 − 挑衅〔费 1，格挡字段 6〕 ×1、+ 挑衅+〔费 1，格挡字段 7〕 ×1

<a id="s74"></a>
### 步 74 · 第 1 幕 F11 · 事件 `ByrdonisNest`

HP 80/80，金币 104，药水 0号 肌肉药水，13 张牌 / 2 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · eat · +7 Max HP、`EventChoice { idx: 1 }` · take · Gain Byrdonis Egg card、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · eat · +7 Max HP
- **结算** · HP 80 → 87 · 最大 HP 80 → 87

<a id="s92"></a>
### 步 92 · 第 1 幕 F12 · 战后奖励

HP 87/87，金币 104，药水 无，13 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s94"></a>
### 步 94 · 第 1 幕 F12 · 战后奖励

HP 87/87，金币 104，药水 无，14 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 104 → 111

<a id="s96"></a>
### 步 96 · 第 1 幕 F13 · 商店

HP 87/87，金币 111，药水 无，14 张牌 / 2 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 76 | 可买 |  |
| cards/1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | 73 | 可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 48 | 可买 |  |
| cards/3 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 25 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 78 | 可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 87 | 可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 170 | 当前不可买 |  |
| relics/0 | 碎石钻（`StoneCracker`） | 209 | 当前不可买 |  |
| relics/1 | 梨子（`Pear`） | 214 | 当前不可买 |  |
| relics/2 | 三角铃鼓（`RingingTriangle`） | 187 | 当前不可买 |  |
| potions/0 | 瓶装潜能（`BottledPotential`） | 99 | 可买 |  |
| potions/1 | 消亡粉末（`PowderedDemise`） | 74 | 可买 |  |
| potions/2 | 能量药水（`EnergyPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 踩踏〔费 3，伤害字段 12〕 · 76 金币、`ShopBuyCard { idx: 1 }` · 重锤〔费 3，伤害字段 32〕 · 73 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 48 金币、`ShopBuyCard { idx: 3 }` · 挑衅〔费 1，格挡字段 6〕 · 25 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 箭雨〔费 1，伤害字段 10〕 · 87 金币、`ShopBuyPotion { idx: 0 }` · 瓶装潜能 · 99 金币、`ShopBuyPotion { idx: 1 }` · 消亡粉末 · 74 金币、`ShopBuyPotion { idx: 2 }` · 能量药水 · 49 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 重锤〔费 3，伤害字段 32〕 · 73 金币
- **结算** · 金币 111 → 38 · 牌组 + 重锤〔费 3，伤害字段 32〕 ×1

<a id="s97"></a>
### 步 97 · 第 1 幕 F13 · 商店

HP 87/87，金币 38，药水 无，15 张牌 / 2 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 76 | 当前不可买 |  |
| cards/1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | 999999 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 48 | 当前不可买 |  |
| cards/3 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 25 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 87 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 170 | 当前不可买 |  |
| relics/0 | 碎石钻（`StoneCracker`） | 209 | 当前不可买 |  |
| relics/1 | 梨子（`Pear`） | 214 | 当前不可买 |  |
| relics/2 | 三角铃鼓（`RingingTriangle`） | 187 | 当前不可买 |  |
| potions/0 | 瓶装潜能（`BottledPotential`） | 99 | 当前不可买 |  |
| potions/1 | 消亡粉末（`PowderedDemise`） | 74 | 当前不可买 |  |
| potions/2 | 能量药水（`EnergyPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 3 }` · 挑衅〔费 1，格挡字段 6〕 · 25 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 3 }` · 挑衅〔费 1，格挡字段 6〕 · 25 金币
- **结算** · 金币 38 → 13 · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1

<a id="s98"></a>
### 步 98 · 第 1 幕 F13 · 商店

HP 87/87，金币 13，药水 无，16 张牌 / 2 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 76 | 当前不可买 |  |
| cards/1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | 999999 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 48 | 当前不可买 |  |
| cards/3 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 999999 | 当前不可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 87 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 170 | 当前不可买 |  |
| relics/0 | 碎石钻（`StoneCracker`） | 209 | 当前不可买 |  |
| relics/1 | 梨子（`Pear`） | 214 | 当前不可买 |  |
| relics/2 | 三角铃鼓（`RingingTriangle`） | 187 | 当前不可买 |  |
| potions/0 | 瓶装潜能（`BottledPotential`） | 99 | 当前不可买 |  |
| potions/1 | 消亡粉末（`PowderedDemise`） | 74 | 当前不可买 |  |
| potions/2 | 能量药水（`EnergyPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s114"></a>
### 步 114 · 第 1 幕 F14 · 战后奖励

HP 87/87，金币 13，药水 无，16 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s116"></a>
### 步 116 · 第 1 幕 F14 · 战后奖励

HP 87/87，金币 13，药水 无，17 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 13 → 22

<a id="s118"></a>
### 步 118 · 第 1 幕 F15 · 营火

HP 87/87，金币 22，药水 无，17 张牌 / 2 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s119"></a>
### 步 119 · 第 1 幕 F15 · 营火

HP 87/87，金币 22，药水 无，17 张牌 / 2 张已升级，4 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击+〔费 1，伤害字段 9〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 9 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 10 }` · 狱火〔费 1〕、`SmithCard { idx: 11 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`SmithCard { idx: 12 }` · 挑衅+〔费 1，格挡字段 7〕、`SmithCard { idx: 13 }` · 挑衅〔费 1，格挡字段 6〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 8 }` · 痛击〔费 2，伤害字段 8〕
- **结算** · 牌组 − 狱火〔费 1〕 ×1、+ 狱火+〔费 1〕 ×1

<a id="s159"></a>
### 步 159 · 第 1 幕 F16 · 战后奖励

HP 48/87，金币 22，药水 无，17 张牌 / 3 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s161"></a>
### 步 161 · 第 1 幕 F16 · 战后奖励

HP 48/87，金币 22，药水 无，18 张牌 / 3 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 48 → 79 · 金币 22 → 97

<a id="s162"></a>
### 步 162 · 第 1 幕 F16 · Boss 奖励

HP 79/87，金币 97，药水 无，18 张牌 / 3 张已升级，4 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 沙堡、`PickBossRelic { idx: 2 }` · 古老牙齿
- **实际** · `PickBossRelic { idx: 2 }` · 古老牙齿
- **结算** · 遗物 古老牙齿 无 → (None, True) · 牌组 − 痛击〔费 2，伤害字段 8〕 ×1、+ 破击〔费 1，伤害字段 20〕 ×1

<a id="s174"></a>
### 步 174 · 第 2 幕 F17 · 战后奖励

HP 85/87，金币 97，药水 无，18 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s176"></a>
### 步 176 · 第 2 幕 F17 · 战后奖励

HP 85/87，金币 97，药水 无，19 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 97 → 106

<a id="s178"></a>
### 步 178 · 第 2 幕 F18 · 事件 `SlipperyBridge`

HP 85/87，金币 106，药水 无，19 张牌 / 3 张已升级，5 件遗物。

- **可选** · `EventChoice { idx: 0 }` · overcome · Lose a random card.、`EventChoice { idx: 1 }` · hold_on · Take 3 damage, reroll card.
- **实际** · `EventChoice { idx: 0 }` · overcome · Lose a random card.
- **结算** · 牌组 − 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1

<a id="s189"></a>
### 步 189 · 第 2 幕 F19 · 战后奖励

HP 82/87，金币 106，药水 无，17 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Card/Bludgeon/false、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Card/Bludgeon/false、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s191"></a>
### 步 191 · 第 2 幕 F19 · 战后奖励

HP 82/87，金币 106，药水 无，18 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Card/Bludgeon/false、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Card/Bludgeon/false、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Card/Bludgeon/false
- **结算** · 牌组 + 重锤〔费 3，伤害字段 32〕 ×1

<a id="s192"></a>
### 步 192 · 第 2 幕 F19 · 战后奖励

HP 82/87，金币 106，药水 无，19 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 106 → 115

<a id="s209"></a>
### 步 209 · 第 2 幕 F20 · 战后奖励

HP 85/87，金币 115，药水 无，19 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/Fortifier、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/Fortifier、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s211"></a>
### 步 211 · 第 2 幕 F20 · 战后奖励

HP 85/87，金币 115，药水 无，20 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/Fortifier、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/Fortifier、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/Fortifier
- **结算** · 药水 无 → 固化药水

<a id="s212"></a>
### 步 212 · 第 2 幕 F20 · 战后奖励

HP 85/87，金币 115，药水 0号 固化药水，20 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 115 → 123

<a id="s214"></a>
### 步 214 · 第 2 幕 F21 · 营火

HP 85/87，金币 123，药水 0号 固化药水，20 张牌 / 3 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 85 → 87

<a id="s239"></a>
### 步 239 · 第 2 幕 F22 · 战后奖励

HP 62/87，金币 123，药水 无，20 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s241"></a>
### 步 241 · 第 2 幕 F22 · 战后奖励

HP 62/87，金币 123，药水 无，21 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/PowerPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowerPotion
- **结算** · 药水 无 → 能力药水

<a id="s242"></a>
### 步 242 · 第 2 幕 F22 · 战后奖励

HP 62/87，金币 123，药水 0号 能力药水，21 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 123 → 131

<a id="s244"></a>
### 步 244 · 第 2 幕 F23 · 营火

HP 62/87，金币 131，药水 0号 能力药水，21 张牌 / 3 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 62 → 87

<a id="s246"></a>
### 步 246 · 第 2 幕 F24 · 战后奖励

HP 87/87，金币 167，药水 0号 能力药水，21 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/AmethystAubergine、`SkipReward { idx: 0 }` · Chest/AmethystAubergine、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/AmethystAubergine
- **结算** · 遗物 紫水晶茄子 无 → (None, True)

<a id="s265"></a>
### 步 265 · 第 2 幕 F25 · 战后奖励

HP 68/87，金币 167，药水 无，21 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Relic/FestivePopper、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/30、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Relic/FestivePopper、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/FestivePopper
- **结算** · 遗物 节日拉炮 无 → (None, True)

<a id="s266"></a>
### 步 266 · 第 2 幕 F25 · 战后奖励

HP 68/87，金币 167，药水 无，21 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/30、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s268"></a>
### 步 268 · 第 2 幕 F25 · 战后奖励

HP 68/87，金币 167，药水 无，21 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/30、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 167 → 182

<a id="s269"></a>
### 步 269 · 第 2 幕 F25 · 战后奖励

HP 68/87，金币 182，药水 无，21 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`SkipReward { idx: 0 }` · Gold/30、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/30
- **结算** · 金币 182 → 212

<a id="s271"></a>
### 步 271 · 第 2 幕 F26 · 商店

HP 68/87，金币 212，药水 无，21 张牌 / 3 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 48 | 可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 24 | 可买 | 特价 |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 52 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 52 | 可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 76 | 可买 |  |
| cards/5 | 拳斗（`Fisticuffs`）〔费 1，伤害字段 7〕 | 83 | 可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 164 | 可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 199 | 可买 |  |
| relics/1 | 波纹水盆（`RippleBasin`） | 244 | 当前不可买 |  |
| relics/2 | 会员卡（`MembershipCard`） | 191 | 可买 |  |
| potions/0 | 力量药水（`StrengthPotion`） | 49 | 可买 |  |
| potions/1 | 流动铜液（`LiquidBronze`） | 79 | 可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 20 | 150 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 48 金币、`ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 24 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 52 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 52 金币、`ShopBuyCard { idx: 4 }` · 惊逃〔费 2〕 · 76 金币、`ShopBuyCard { idx: 5 }` · 拳斗〔费 1，伤害字段 7〕 · 83 金币、`ShopBuyCard { idx: 6 }` · 炼制药水〔费 1〕 · 164 金币、`ShopBuyRelic { idx: 0 }` · 皇家枕头 · 199 金币、`ShopBuyRelic { idx: 2 }` · 会员卡 · 191 金币、`ShopBuyPotion { idx: 0 }` · 力量药水 · 49 金币、`ShopBuyPotion { idx: 1 }` · 流动铜液 · 79 金币、`ShopBuyPotion { idx: 2 }` · 能力药水 · 48 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 狱火+〔费 1〕、`ShopRemoveCard { deck_idx: 10 }` · 挑衅+〔费 1，格挡字段 7〕、`ShopRemoveCard { deck_idx: 11 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 12 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 原始力量〔费 0〕、`ShopRemoveCard { deck_idx: 15 }` · 破击〔费 1，伤害字段 20〕、`ShopRemoveCard { deck_idx: 16 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`ShopRemoveCard { deck_idx: 18 }` · 重锤〔费 3，伤害字段 32〕、`ShopRemoveCard { deck_idx: 19 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`ShopRemoveCard { deck_idx: 20 }` · 剑柄打击〔费 1，伤害字段 9〕、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 2 }` · 会员卡 · 191 金币
- **结算** · 金币 212 → 21 · 遗物 会员卡 无 → (None, True)

<a id="s272"></a>
### 步 272 · 第 2 幕 F26 · 商店

HP 68/87，金币 21，药水 无，21 张牌 / 3 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 48 | 当前不可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 24 | 可买 | 特价 |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 76 | 当前不可买 |  |
| cards/5 | 拳斗（`Fisticuffs`）〔费 1，伤害字段 7〕 | 83 | 当前不可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 199 | 当前不可买 |  |
| relics/1 | 波纹水盆（`RippleBasin`） | 244 | 当前不可买 |  |
| relics/2 | 会员卡（`MembershipCard`） | 999999 | 当前不可买 |  |
| potions/0 | 力量药水（`StrengthPotion`） | 49 | 当前不可买 |  |
| potions/1 | 流动铜液（`LiquidBronze`） | 79 | 当前不可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 24 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 24 金币
- **结算** · 金币 21 → 9 · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1

<a id="s273"></a>
### 步 273 · 第 2 幕 F26 · 商店

HP 68/87，金币 9，药水 无，22 张牌 / 3 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 48 | 当前不可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 999999 | 当前不可买 | 特价 |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 76 | 当前不可买 |  |
| cards/5 | 拳斗（`Fisticuffs`）〔费 1，伤害字段 7〕 | 83 | 当前不可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 199 | 当前不可买 |  |
| relics/1 | 波纹水盆（`RippleBasin`） | 244 | 当前不可买 |  |
| relics/2 | 会员卡（`MembershipCard`） | 999999 | 当前不可买 |  |
| potions/0 | 力量药水（`StrengthPotion`） | 49 | 当前不可买 |  |
| potions/1 | 流动铜液（`LiquidBronze`） | 79 | 当前不可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 150 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s275"></a>
### 步 275 · 第 2 幕 F27 · 营火

HP 68/87，金币 9，药水 无，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 68 → 87

<a id="s296"></a>
### 步 296 · 第 2 幕 F28 · 战后奖励

HP 70/87，金币 9，药水 无，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/FlexPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/FlexPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/FlexPotion
- **结算** · 药水 无 → 肌肉药水

<a id="s297"></a>
### 步 297 · 第 2 幕 F28 · 战后奖励

HP 70/87，金币 9，药水 0号 肌肉药水，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s299"></a>
### 步 299 · 第 2 幕 F28 · 战后奖励

HP 70/87，金币 9，药水 0号 肌肉药水，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 9 → 24

<a id="s300"></a>
### 步 300 · 第 2 幕 F28 · 战后奖励

HP 70/87，金币 24，药水 0号 肌肉药水，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 24 → 32

<a id="s323"></a>
### 步 323 · 第 2 幕 F29 · 战后奖励

HP 10/87，金币 32，药水 无，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/DexterityPotion、`TakeReward { idx: 3 }` · Relic/CloakClasp、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/DexterityPotion、`SkipReward { idx: 3 }` · Relic/CloakClasp、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/DexterityPotion
- **结算** · 药水 无 → 敏捷药水

<a id="s324"></a>
### 步 324 · 第 2 幕 F29 · 战后奖励

HP 10/87，金币 32，药水 0号 敏捷药水，22 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · Relic/CloakClasp、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · Relic/CloakClasp、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 4 }` · CardPick
- **结算** · 公开库存相同

<a id="s326"></a>
### 步 326 · 第 2 幕 F29 · 战后奖励

HP 10/87，金币 32，药水 0号 敏捷药水，23 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · Relic/CloakClasp、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · Relic/CloakClasp、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · Relic/CloakClasp
- **结算** · 遗物 斗篷扣 无 → (None, True)

<a id="s327"></a>
### 步 327 · 第 2 幕 F29 · 战后奖励

HP 10/87，金币 32，药水 0号 敏捷药水，23 张牌 / 4 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 32 → 47

<a id="s328"></a>
### 步 328 · 第 2 幕 F29 · 战后奖励

HP 10/87，金币 47，药水 0号 敏捷药水，23 张牌 / 4 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`SkipReward { idx: 0 }` · Gold/33、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/33
- **结算** · 金币 47 → 80

<a id="s330"></a>
### 步 330 · 第 2 幕 F30 · 营火

HP 10/87，金币 80，药水 0号 敏捷药水，23 张牌 / 4 张已升级，9 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 10 → 36

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 2 | 1 | 0 | 幕入口 | (1, 1) 普通战斗（精英 6、营火 7、商店 2、未知 6） · logit 3.1878 / (2, 1) 普通战斗（精英 6、营火 7、商店 2、未知 5） · logit 3.0449 / (3, 1) 普通战斗（精英 6、营火 7、商店 1、未知 6） · logit -0.4157 / (5, 1) 普通战斗（精英 6、营火 7、商店 1、未知 5） · logit -0.0478 | (1, 1) |
| 24 | 1 | 1 | [1, 1] | (0, 2) 商店（精英 6、营火 7、商店 2、未知 6） · logit 5.5461 | (0, 2) |
| 27 | 1 | 2 | [0, 2] | (0, 3) 普通战斗（精英 6、营火 7、商店 1、未知 5） · logit -0.7807 / (1, 3) 未知（精英 6、营火 7、商店 1、未知 6） · logit 6.7140 | (1, 3) |
| 30 | 1 | 3 | [1, 3] | (0, 4) 未知（精英 6、营火 7、商店 1、未知 5） · logit -1.0679 | (0, 4) |
| 32 | 1 | 4 | [0, 4] | (0, 5) 普通战斗（精英 6、营火 7、商店 1、未知 4） · logit -0.8601 | (0, 5) |
| 49 | 1 | 5 | [0, 5] | (0, 6) 精英（精英 6、营火 6、商店 1、未知 4） · logit -5.3228 / (1, 6) 营火（精英 5、营火 6、商店 1、未知 4） · logit 14.3283 | (1, 6) |
| 51 | 1 | 6 | [1, 6] | (1, 7) 未知（精英 5、营火 5、商店 1、未知 4） · logit -5.0547 | (1, 7) |
| 53 | 1 | 7 | [1, 7] | (0, 8) 精英（精英 5、营火 3、商店 0、未知 2） · logit -6.2108 / (2, 8) 普通战斗（精英 4、营火 5、商店 1、未知 3） · logit 3.7518 | (2, 8) |
| 68 | 1 | 8 | [2, 8] | (1, 9) 宝箱（精英 4、营火 3、商店 0、未知 2） · logit -2.3711 / (3, 9) 宝箱（精英 2、营火 4、商店 1、未知 3） · logit 2.8332 | (3, 9) |
| 70 | 1 | 9 | [3, 9] | (3, 10) 普通战斗（精英 2、营火 3、商店 1、未知 3） · logit 2.9850 / (4, 10) 营火（精英 2、营火 4、商店 1、未知 3） · logit 14.0411 | (4, 10) |
| 73 | 1 | 10 | [4, 10] | (3, 11) 未知（精英 2、营火 3、商店 1、未知 3） · logit 1.9794 | (3, 11) |
| 75 | 1 | 11 | [3, 11] | (2, 12) 精英（精英 2、营火 2、商店 0、未知 2） · logit -6.5811 / (4, 12) 普通战斗（精英 0、营火 1、商店 1、未知 0） · logit 1.2180 | (4, 12) |
| 95 | 1 | 12 | [4, 12] | (5, 13) 商店（精英 0、营火 1、商店 1、未知 0） · logit 5.3639 | (5, 13) |
| 99 | 1 | 13 | [5, 13] | (6, 14) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 2.4750 | (6, 14) |
| 117 | 1 | 14 | [6, 14] | (6, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.2233 | (6, 15) |
| 120 | 1 | 15 | [6, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit 0.0433 | (3, 16) |
| 163 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 4、营火 4、商店 2、未知 5） · logit 1.3253 / (1, 1) 普通战斗（精英 8、营火 8、商店 2、未知 7） · logit 1.1473 / (3, 1) 普通战斗（精英 8、营火 7、商店 1、未知 7） · logit 2.8479 / (5, 1) 普通战斗（精英 3、营火 5、商店 1、未知 3） · logit 2.9633 | (5, 1) |
| 177 | 2 | 17 | [5, 1] | (6, 2) 未知（精英 3、营火 5、商店 1、未知 3） · logit 0.0034 | (6, 2) |
| 179 | 2 | 18 | [6, 2] | (6, 3) 普通战斗（精英 3、营火 5、商店 1、未知 2） · logit 1.0927 | (6, 3) |
| 193 | 2 | 19 | [6, 3] | (6, 4) 未知（精英 3、营火 5、商店 1、未知 2） · logit 4.9371 | (6, 4) |
| 213 | 2 | 20 | [6, 4] | (6, 5) 营火（精英 3、营火 5、商店 1、未知 1） · logit 6.5905 | (6, 5) |
| 215 | 2 | 21 | [6, 5] | (6, 6) 未知（精英 3、营火 4、商店 1、未知 1） · logit 10.4214 | (6, 6) |
| 243 | 2 | 22 | [6, 6] | (6, 7) 营火（精英 3、营火 4、商店 1、未知 0） · logit 14.0890 | (6, 7) |
| 245 | 2 | 23 | [6, 7] | (5, 8) 宝箱（精英 3、营火 3、商店 1、未知 0） · logit 3.8478 | (5, 8) |
| 247 | 2 | 24 | [5, 8] | (4, 9) 精英（精英 3、营火 3、商店 1、未知 0） · logit -1.2648 | (4, 9) |
| 270 | 2 | 25 | [4, 9] | (4, 10) 商店（精英 1、营火 2、商店 1、未知 0） · logit 12.4962 / (5, 10) 营火（精英 2、营火 2、商店 0、未知 0） · logit 4.8040 | (4, 10) |
| 274 | 2 | 26 | [4, 10] | (4, 11) 营火（精英 1、营火 2、商店 0、未知 0） · logit 8.2099 | (4, 11) |
| 276 | 2 | 27 | [4, 11] | (4, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -3.3434 | (4, 12) |
| 301 | 2 | 28 | [4, 12] | (5, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -1.2328 | (5, 13) |
| 329 | 2 | 29 | [5, 13] | (5, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.1892 | (5, 14) |
| 331 | 2 | 30 | [5, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -2.8628 | (3, 15) |
