# case-06 · 局外构筑结果

自然 seed `4022710502` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 失物盒 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 乐加维林族母（`LAGAVULIN_MATRIARCH_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 知识恶魔（`KNOWLEDGE_DEMON_BOSS`），从原生步骤 150 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无色药水 | 11/0/1 → 12/0/2 |
| 1 | 1 | (4, 1) | 弱怪 | 蟾蜍蝌蚪（`TOADPOLES_WEAK`） 胜 64 → 70 HP | 64/80 · 99 金 · 无色药水 | 70/80 · 114 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 2 | (5, 2) | 事件 `RoomFullOfCheese` | 无 | 70/80 · 114 金 · 无 | 70/80 · 114 金 · 无 | 13/0/2 → 15/0/2 |
| 1 | 3 | (5, 3) | 商店 | 无 | 70/80 · 114 金 · 无 | 70/80 · 23 金 · 无 | 15/0/2 → 17/0/2 |
| 1 | 4 | (5, 4) | 事件 `BrainLeech` | 无 | 70/80 · 23 金 · 无 | 70/80 · 23 金 · 无 | 17/0/2 → 18/0/2 |
| 1 | 5 | (4, 5) | 弱怪 | 一些噬尸蛞蝓（`CORPSE_SLUGS_WEAK`） 胜 70 → 66 HP | 70/80 · 23 金 · 无 | 66/80 · 34 金 · 能量药水 | 18/0/2 → 19/0/2 |
| 1 | 6 | (4, 6) | 事件 `SelfHelpBook` | 无 | 66/80 · 34 金 · 能量药水 | 66/80 · 34 金 · 能量药水 | 19/0/2 → 19/0/2 |
| 1 | 7 | (3, 7) | 商店 | 无 | 66/80 · 34 金 · 能量药水 | 66/80 · 34 金 · 能量药水 | 19/0/2 → 19/0/2 |
| 1 | 8 | (2, 8) | 营火 | 无 | 66/80 · 34 金 · 能量药水 | 80/80 · 34 金 · 能量药水 | 19/0/2 → 19/0/2 |
| 1 | 9 | (1, 9) | 无 | 无 | 80/80 · 65 金 · 能量药水 | 80/80 · 65 金 · 能量药水 | 19/0/2 → 19/0/3 |
| 1 | 10 | (0, 10) | 营火 | 无 | 80/80 · 65 金 · 能量药水 | 80/80 · 65 金 · 能量药水 | 19/0/3 → 19/1/3 |
| 1 | 11 | (0, 11) | 弱怪 | 淤泥旋螺（`SLUDGE_SPINNER_WEAK`） 胜 80 → 80 HP | 80/80 · 65 金 · 能量药水 | 80/80 · 79 金 · 格挡药水 | 19/1/3 → 20/1/3 |
| 1 | 12 | (0, 12) | 营火 | 无 | 80/80 · 79 金 · 格挡药水 | 80/80 · 79 金 · 格挡药水 | 20/1/3 → 20/2/3 |
| 1 | 13 | (0, 13) | 普通 | 许多噬尸蛞蝓（`CORPSE_SLUGS_NORMAL`） 胜 80 → 80 HP | 80/80 · 79 金 · 格挡药水 | 80/80 · 92 金 · 无 | 20/2/3 → 21/2/3 |
| 1 | 14 | (0, 14) | 精英 | 鬼祟珊瑚群（`SKULKING_COLONY_ELITE`） 胜 80 → 60 HP | 80/80 · 92 金 · 无 | 60/80 · 122 金 · 无 | 21/2/3 → 22/2/4 |
| 1 | 15 | (1, 15) | 营火 | 无 | 60/80 · 122 金 · 无 | 80/80 · 122 金 · 无 | 22/2/4 → 22/2/4 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 乐加维林族母（`LAGAVULIN_MATRIARCH_BOSS`） 胜 80 → 54 HP | 80/80 · 122 金 · 无 | 74/80 · 197 金 · 预知之滴 | 22/2/4 → 23/2/4 |
| 2 | 16 | 无 | 无 | 无 | 74/80 · 197 金 · 预知之滴 | 74/80 · 197 金 · 预知之滴 | 23/2/5 → 23/2/5 |
| 2 | 17 | (5, 1) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 74 → 53 HP | 74/80 · 197 金 · 预知之滴 | 53/80 · 205 金 · 敏捷药水 | 23/2/5 → 24/2/5 |
| 2 | 18 | (6, 2) | 事件 `Amalgamator` | 无 | 53/80 · 205 金 · 敏捷药水 | 53/80 · 205 金 · 敏捷药水 | 24/2/5 → 23/2/5 |
| 2 | 19 | (6, 3) | 弱怪 | 偷窃草蜢（`THIEVING_HOPPER_WEAK`） 胜 53 → 46 HP | 53/80 · 205 金 · 敏捷药水 | 46/80 · 215 金 · 迅捷药水 | 23/2/5 → 24/2/5 |
| 2 | 20 | (6, 4) | 商店 | 无 | 46/80 · 215 金 · 迅捷药水 | 46/80 · 15 金 · 迅捷药水 | 24/2/5 → 24/2/6 |
| 2 | 21 | (5, 5) | 营火 | 无 | 46/80 · 15 金 · 迅捷药水 | 70/80 · 15 金 · 迅捷药水 | 24/2/6 → 24/2/6 |
| 2 | 22 | (4, 6) | 普通 | 直飞产卵虫（`OVICOPTER_NORMAL`） 胜 70 → 65 HP | 70/80 · 15 金 · 迅捷药水 | 65/80 · 29 金 · 无 | 24/2/6 → 25/2/6 |
| 2 | 23 | (3, 7) | 普通 | 棘刺蟾蜍（`SPINY_TOAD_NORMAL`） 胜 65 → 56 HP | 65/80 · 29 金 · 无 | 56/80 · 36 金 · 无 | 25/2/6 → 26/3/6 |
| 2 | 24 | (3, 8) | 无 | 无 | 56/80 · 69 金 · 无 | 56/80 · 69 金 · 无 | 26/3/6 → 26/3/7 |
| 2 | 25 | (3, 9) | 营火 | 无 | 56/80 · 69 金 · 无 | 80/80 · 69 金 · 无 | 26/3/7 → 26/3/7 |
| 2 | 26 | (3, 10) | 精英 | 残杀千足虫（`DECIMILLIPEDE_ELITE`） 胜 80 → 16 HP | 80/80 · 69 金 · 无 | 16/80 · 102 金 · 敏捷药水 | 26/3/7 → 26/3/8 |
| 2 | 27 | (3, 11) | 营火 | 无 | 16/80 · 102 金 · 敏捷药水 | 40/80 · 102 金 · 敏捷药水 | 26/3/8 → 26/3/8 |
| 2 | 28 | (3, 12) | 普通 | 猎人杀手（`HUNTER_KILLER_NORMAL`） 胜 40 → 25 HP | 40/80 · 102 金 · 敏捷药水 | 25/80 · 111 金 · 无 | 26/3/8 → 27/3/8 |
| 2 | 29 | (3, 13) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 25 → 19 HP | 25/80 · 111 金 · 无 | 19/80 · 124 金 · 无 | 27/3/8 → 28/3/8 |
| 2 | 30 | (3, 14) | 营火 | 无 | 19/80 · 124 金 · 无 | 43/80 · 124 金 · 无 | 28/3/8 → 28/3/8 |
| 2 | 31 | (3, 15) | Boss | 知识恶魔（`KNOWLEDGE_DEMON_BOSS`） 死 43 → 0 HP | 43/80 · 124 金 · 无 | 0/80 · 124 金 · 无 | 28/3/8 → 28/3/8 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 122，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 54/80，金币 122，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 74/80，金币 197，药水 0号 预知之滴，23 张牌 / 2 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 56/80，金币 29，药水 无，25 张牌 / 2 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、双重打击（`TwinStrike`）〔费 1，附魔 Momentum=5，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 0〕、拳刃〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 43/80，金币 124，药水 无，28 张牌 / 3 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、双重打击（`TwinStrike`）〔费 1，附魔 Momentum=5，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、战栗（`Tremble`）〔费 1〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 0〕、拳刃〔计数 0〕、棋子〔计数 0〕、水银沙漏〔计数 0〕

### 真实终止库存

第 2 幕 F31，HP 0/80，金币 124，药水 无，28 张牌 / 3 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、双重打击（`TwinStrike`）〔费 1，附魔 Momentum=5，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、战栗（`Tremble`）〔费 1〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 0〕、拳刃〔计数 0〕、棋子〔计数 0〕、水银沙漏〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s2"></a>
### 卡奖 · 步 2 · 第 1 幕 F0

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.558047 | 未选 |
| 1 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.486611 | 未选 |
| 2 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.581360 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.528776 | 未选 |

**实际结算** · 牌组 + 暴走〔费 1，伤害字段 10〕 ×1。

<a id="s15"></a>
### 卡奖 · 步 15 · 第 1 幕 F1

HP 70/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.521776 | 未选 |
| 1 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.524750 | 未选 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.635657 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.564445 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s27"></a>
### 卡奖 · 步 27 · 第 1 幕 F4

HP 70/80，金币 23，药水 无，17 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒 ×2、剑柄打击、预备打击、踩踏

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | — | 未选 |
| 1 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | — | 未选 |
| 2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | — | 未选 |
| 3 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | — | 未选 |
| 4 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | — | 实际选择 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

**REP-5 回退 logits** · 0号 0.7776、1号 4.3340、2号 1.0687、3号 5.2197、4号 5.8866。

<a id="s41"></a>
### 卡奖 · 步 41 · 第 1 幕 F5

HP 66/80，金币 23，药水 无，18 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒 ×2、剑柄打击、预备打击、踩踏、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.633853 | 未选 |
| 1 | 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 | [无情猛攻](../cards.md#card-unrelenting) · 攻击单个敌人，使下一张攻击免费。 | 合法 | 0.681676 | 实际选择 |
| 2 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.502005 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.563866 | 未选 |

**实际结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1。

<a id="s67"></a>
### 卡奖 · 步 67 · 第 1 幕 F11

HP 80/80，金币 65，药水 无，19 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、无情猛攻

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.908504 | 实际选择 |
| 1 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | [邪眼](../cards.md#card-evileye) · Evil Eye (Uncommon, 1 energy, 8 block, Self). | 合法 | 0.864291 | 未选 |
| 2 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.897846 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.886994 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s89"></a>
### 卡奖 · 步 89 · 第 1 幕 F13

HP 80/80，金币 79，药水 无，20 张牌 / 2 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、无情猛攻、熔融之拳+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.903924 | 实际选择 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.886822 | 未选 |
| 2 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | 0.891347 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.898320 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s108"></a>
### 卡奖 · 步 108 · 第 1 幕 F14

HP 60/80，金币 92，药水 无，21 张牌 / 2 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、无情猛攻、熔融之拳+、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | [邪眼](../cards.md#card-evileye) · Evil Eye (Uncommon, 1 energy, 8 block, Self). | 合法 | 0.805568 | 未选 |
| 1 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | [上勾拳](../cards.md#card-uppercut) · Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1). | 合法 | 0.853152 | 实际选择 |
| 2 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.845935 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.828272 | 未选 |

**实际结算** · 牌组 + 上勾拳〔费 2，伤害字段 13〕 ×1。

<a id="s146"></a>
### 卡奖 · 步 146 · 第 1 幕 F16

HP 54/80，金币 122，药水 无，22 张牌 / 2 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、无情猛攻、熔融之拳+、预备打击、上勾拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 原始力量（`PrimalForce`）〔费 0〕 | [原始力量](../cards.md#card-primalforce) · Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`. | 合法 | 0.985939 | 实际选择 |
| 1 | 祭品（`Offering`）〔费 0〕 | [祭品](../cards.md#card-offering) · Offering (Rare, 0 energy, Exhaust). Lose 6 HP, gain 2 energy, draw 3. | 合法 | 0.882800 | 未选 |
| 2 | 时候未到（`NotYet`）〔费 2〕 | [时候未到](../cards.md#card-notyet) · 恢复 10 HP，升级后恢复 13 HP。 | 合法 | 0.687198 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.733101 | 未选 |

**实际结算** · 牌组 + 原始力量〔费 0〕 ×1。

<a id="s170"></a>
### 卡奖 · 步 170 · 第 2 幕 F17

HP 53/80，金币 197，药水 0号 敏捷药水，23 张牌 / 2 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、无情猛攻、熔融之拳+、预备打击、上勾拳、原始力量、破击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.997042 | 实际选择 |
| 1 | 怨恨（`Spite`）〔费 0，伤害字段 5〕 | [怨恨](../cards.md#card-spite) · Spite (Uncommon, 0 energy, Attack, AnyEnemy). | 合法 | 0.997039 | 未选 |
| 2 | 狂怒（`RageCard`）〔费 0〕 | [狂怒](../cards.md#card-ragecard) · Rage (Uncommon, 0 energy, Self). Apply Rage power (gain block on attack). | 合法 | 0.996706 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.996724 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

<a id="s189"></a>
### 卡奖 · 步 189 · 第 2 幕 F19

HP 46/80，金币 205，药水 0号 迅捷药水，23 张牌 / 2 张已升级，5 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击、上勾拳、原始力量、破击、双重打击、究极打击、无情猛攻

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.993835 | 未选 |
| 1 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.991860 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.994075 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.993780 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s211"></a>
### 卡奖 · 步 211 · 第 2 幕 F22

HP 65/80，金币 15，药水 无，24 张牌 / 2 张已升级，6 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击 ×2、上勾拳、原始力量、破击、双重打击〔附魔 Momentum=5〕、究极打击、无情猛攻

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | 0.989897 | 未选 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.991739 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.992537 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.991752 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s223"></a>
### 卡奖 · 步 223 · 第 2 幕 F23

HP 56/80，金币 29，药水 无，25 张牌 / 2 张已升级，6 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击 ×2、上勾拳、原始力量、破击、双重打击〔附魔 Momentum=5〕、究极打击、无情猛攻、熔融之拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.993297 | 未选 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.994135 | 实际选择 |
| 2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.991441 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.992761 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖+〔费 1，伤害字段 3〕 ×1。

<a id="s247"></a>
### 卡奖 · 步 247 · 第 2 幕 F26

HP 16/80，金币 69，药水 无，26 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击 ×2、上勾拳、原始力量、破击、双重打击〔附魔 Momentum=5〕、究极打击、无情猛攻、熔融之拳、飞剑回旋镖+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.900852 | 未选 |
| 1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | 0.872758 | 未选 |
| 2 | 薪火之源（`Pyre`）〔费 2〕 | [薪火之源](../cards.md#card-pyre) · 增加 1 点最大能量，升级后增加 2 点。 | 合法 | 0.907859 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.913981 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s269"></a>
### 卡奖 · 步 269 · 第 2 幕 F28

HP 25/80，金币 102，药水 无，26 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击 ×2、上勾拳、原始力量、破击、双重打击〔附魔 Momentum=5〕、究极打击、无情猛攻、熔融之拳、飞剑回旋镖+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.787350 | 未选 |
| 1 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.836152 | 实际选择 |
| 2 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.829423 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.831420 | 未选 |

**实际结算** · 牌组 + 战栗〔费 1〕 ×1。

<a id="s282"></a>
### 卡奖 · 步 282 · 第 2 幕 F29

HP 19/80，金币 111，药水 无，27 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、进阶之灾、暴走、愤怒、剑柄打击、愤怒〔附魔 Sharp=2〕、预备打击+、踩踏、突破、熔融之拳+、预备打击 ×2、上勾拳、原始力量、破击、双重打击〔附魔 Momentum=5〕、究极打击、无情猛攻、熔融之拳、飞剑回旋镖+、战栗

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | 0.797923 | 未选 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.845463 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.851266 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.839622 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 失物盒 无 → (None, True)

<a id="s1"></a>
### 步 1 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/ColorlessPotion、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Potion/ColorlessPotion、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s3"></a>
### 步 3 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/ColorlessPotion、`SkipReward { idx: 0 }` · Potion/ColorlessPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Potion/ColorlessPotion
- **结算** · 药水 无 → 无色药水

<a id="s14"></a>
### 步 14 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s16"></a>
### 步 16 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 99 → 114

<a id="s18"></a>
### 步 18 · 第 1 幕 F2 · 事件 `RoomFullOfCheese`

HP 70/80，金币 114，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.、`EventChoice { idx: 1 }` · search · Take 14 damage, gain Chosen Cheese relic.
- **实际** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.
- **结算** · 公开库存相同

<a id="s19"></a>
### 步 19 · 第 1 幕 F2 · 地图

HP 70/80，金币 114，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 7 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1

<a id="s20"></a>
### 步 20 · 第 1 幕 F2 · 地图

HP 70/80，金币 114，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1

<a id="s22"></a>
### 步 22 · 第 1 幕 F3 · 商店

HP 70/80，金币 114，药水 无，15 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 52 | 可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 39 | 可买 | 特价 |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 50 | 可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 75 | 可买 |  |
| cards/5 | 均衡（`Equilibrium`）〔费 2，格挡字段 13〕 | 85 | 可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 174 | 当前不可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 197 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 184 | 当前不可买 |  |
| relics/2 | 火龙果（`DragonFruit`） | 197 | 当前不可买 |  |
| potions/0 | 再生药水（`RegenPotion`） | 71 | 可买 |  |
| potions/1 | 易伤药水（`VulnerablePotion`） | 52 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 14 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 预备打击〔费 1，伤害字段 7〕 · 52 金币、`ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 39 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 武装〔费 1，格挡字段 5〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 无惧疼痛〔费 1〕 · 75 金币、`ShopBuyCard { idx: 5 }` · 均衡〔费 2，格挡字段 13〕 · 85 金币、`ShopBuyPotion { idx: 0 }` · 再生药水 · 71 金币、`ShopBuyPotion { idx: 1 }` · 易伤药水 · 52 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 48 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 暴走〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 0 }` · 预备打击〔费 1，伤害字段 7〕 · 52 金币
- **结算** · 金币 114 → 62 · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1

<a id="s23"></a>
### 步 23 · 第 1 幕 F3 · 商店

HP 70/80，金币 62，药水 无，16 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 999999 | 当前不可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 39 | 可买 | 特价 |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 50 | 可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 75 | 当前不可买 |  |
| cards/5 | 均衡（`Equilibrium`）〔费 2，格挡字段 13〕 | 85 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 174 | 当前不可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 197 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 184 | 当前不可买 |  |
| relics/2 | 火龙果（`DragonFruit`） | 197 | 当前不可买 |  |
| potions/0 | 再生药水（`RegenPotion`） | 71 | 当前不可买 |  |
| potions/1 | 易伤药水（`VulnerablePotion`） | 52 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 39 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 武装〔费 1，格挡字段 5〕 · 48 金币、`ShopBuyPotion { idx: 1 }` · 易伤药水 · 52 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 48 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 39 金币
- **结算** · 金币 62 → 23 · 牌组 + 踩踏〔费 3，伤害字段 12〕 ×1

<a id="s24"></a>
### 步 24 · 第 1 幕 F3 · 商店

HP 70/80，金币 23，药水 无，17 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 999999 | 当前不可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 999999 | 当前不可买 | 特价 |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 50 | 当前不可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 当前不可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 75 | 当前不可买 |  |
| cards/5 | 均衡（`Equilibrium`）〔费 2，格挡字段 13〕 | 85 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 174 | 当前不可买 |  |
| relics/0 | 皇家枕头（`RegalPillow`） | 197 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 184 | 当前不可买 |  |
| relics/2 | 火龙果（`DragonFruit`） | 197 | 当前不可买 |  |
| potions/0 | 再生药水（`RegenPotion`） | 71 | 当前不可买 |  |
| potions/1 | 易伤药水（`VulnerablePotion`） | 52 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s26"></a>
### 步 26 · 第 1 幕 F4 · 事件 `BrainLeech`

HP 70/80，金币 23，药水 无，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.、`EventChoice { idx: 1 }` · rip · Take 5 damage, gain a colorless card.
- **实际** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.
- **结算** · 公开库存相同

<a id="s40"></a>
### 步 40 · 第 1 幕 F5 · 战后奖励

HP 66/80，金币 23，药水 无，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/EnergyPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/EnergyPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s42"></a>
### 步 42 · 第 1 幕 F5 · 战后奖励

HP 66/80，金币 23，药水 无，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/EnergyPotion、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/EnergyPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/EnergyPotion
- **结算** · 药水 无 → 能量药水

<a id="s43"></a>
### 步 43 · 第 1 幕 F5 · 战后奖励

HP 66/80，金币 23，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 23 → 34

<a id="s45"></a>
### 步 45 · 第 1 幕 F6 · 事件 `SelfHelpBook`

HP 66/80，金币 34，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.、`EventChoice { idx: 1 }` · read_passage · Enchant a Skill with Nimble +2.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F6 · 地图

HP 66/80，金币 34，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`EnchantDeckCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`EnchantDeckCard { idx: 11 }` · 暴走〔费 1，伤害字段 10〕、`EnchantDeckCard { idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`EnchantDeckCard { idx: 13 }` · 剑柄打击〔费 1，伤害字段 9〕
- **实际** · `EnchantDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕
- **结算** · 牌组 − 愤怒〔费 0，伤害字段 6〕 ×1、+ 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×1

<a id="s48"></a>
### 步 48 · 第 1 幕 F7 · 商店

HP 66/80，金币 34，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | 37 | 当前不可买 | 特价 |
| cards/1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 50 | 当前不可买 |  |
| cards/2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 49 | 当前不可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 50 | 当前不可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 76 | 当前不可买 |  |
| cards/5 | 万向斩（`Omnislice`）〔费 0，伤害字段 8〕 | 83 | 当前不可买 |  |
| cards/6 | 潦草急就（`Scrawl`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 地精之角（`GremlinHorn`） | 193 | 当前不可买 |  |
| relics/1 | 红头骨（`RedSkull`） | 167 | 当前不可买 |  |
| relics/2 | 王室印章（`RoyalStamp`） | 222 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 48 | 当前不可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 51 | 当前不可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s50"></a>
### 步 50 · 第 1 幕 F8 · 营火

HP 66/80，金币 34，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 66 → 80

<a id="s52"></a>
### 步 52 · 第 1 幕 F9 · 战后奖励

HP 80/80，金币 65，药水 0号 能量药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Orichalcum、`SkipReward { idx: 0 }` · Chest/Orichalcum、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/Orichalcum
- **结算** · 遗物 奥利哈钢 无 → (None, True)

<a id="s54"></a>
### 步 54 · 第 1 幕 F10 · 营火

HP 80/80，金币 65，药水 0号 能量药水，19 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s55"></a>
### 步 55 · 第 1 幕 F10 · 营火

HP 80/80，金币 65，药水 0号 能量药水，19 张牌 / 0 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 暴走〔费 1，伤害字段 10〕、`SmithCard { idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 13 }` · 剑柄打击〔费 1，伤害字段 9〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕、`SmithCard { idx: 15 }` · 预备打击〔费 1，伤害字段 7〕、`SmithCard { idx: 16 }` · 踩踏〔费 3，伤害字段 12〕、`SmithCard { idx: 17 }` · 突破〔费 1，伤害字段 9〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 14 }` · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕
- **结算** · 牌组 − 预备打击〔费 1，伤害字段 7〕 ×1、+ 预备打击+〔费 1，伤害字段 9〕 ×1

<a id="s66"></a>
### 步 66 · 第 1 幕 F11 · 战后奖励

HP 80/80，金币 65，药水 无，19 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/BlockPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/BlockPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s68"></a>
### 步 68 · 第 1 幕 F11 · 战后奖励

HP 80/80，金币 65，药水 无，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/BlockPotion、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/BlockPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BlockPotion
- **结算** · 药水 无 → 格挡药水

<a id="s69"></a>
### 步 69 · 第 1 幕 F11 · 战后奖励

HP 80/80，金币 65，药水 0号 格挡药水，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 65 → 79

<a id="s71"></a>
### 步 71 · 第 1 幕 F12 · 营火

HP 80/80，金币 79，药水 0号 格挡药水，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s72"></a>
### 步 72 · 第 1 幕 F12 · 营火

HP 80/80，金币 79，药水 0号 格挡药水，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 暴走〔费 1，伤害字段 10〕、`SmithCard { idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 13 }` · 剑柄打击〔费 1，伤害字段 9〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕、`SmithCard { idx: 15 }` · 预备打击+〔费 1，伤害字段 9〕、`SmithCard { idx: 16 }` · 踩踏〔费 3，伤害字段 12〕、`SmithCard { idx: 17 }` · 突破〔费 1，伤害字段 9〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 17 }` · 突破〔费 1，伤害字段 9〕
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1、+ 熔融之拳+〔费 1，伤害字段 14〕 ×1

<a id="s88"></a>
### 步 88 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 79，药水 无，20 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s90"></a>
### 步 90 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 79，药水 无，21 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 79 → 92

<a id="s107"></a>
### 步 107 · 第 1 幕 F14 · 战后奖励

HP 60/80，金币 92，药水 无，21 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`TakeReward { idx: 1 }` · Relic/Permafrost、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/30、`SkipReward { idx: 1 }` · Relic/Permafrost、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s109"></a>
### 步 109 · 第 1 幕 F14 · 战后奖励

HP 60/80，金币 92，药水 无，22 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`TakeReward { idx: 1 }` · Relic/Permafrost、`SkipReward { idx: 0 }` · Gold/30、`SkipReward { idx: 1 }` · Relic/Permafrost、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/Permafrost
- **结算** · 遗物 永冻冰晶 无 → (None, True)

<a id="s110"></a>
### 步 110 · 第 1 幕 F14 · 战后奖励

HP 60/80，金币 92，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/30、`SkipReward { idx: 0 }` · Gold/30、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/30
- **结算** · 金币 92 → 122

<a id="s112"></a>
### 步 112 · 第 1 幕 F15 · 营火

HP 60/80，金币 122，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 60 → 80

<a id="s145"></a>
### 步 145 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 122，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s147"></a>
### 步 147 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 122，药水 无，23 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DropletOfPrecognition
- **结算** · 药水 无 → 预知之滴

<a id="s148"></a>
### 步 148 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 122，药水 0号 预知之滴，23 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 54 → 74 · 金币 122 → 197

<a id="s149"></a>
### 步 149 · 第 1 幕 F16 · Boss 奖励

HP 74/80，金币 197，药水 0号 预知之滴，23 张牌 / 2 张已升级，4 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 棱彩宝石、`PickBossRelic { idx: 1 }` · 浮木、`PickBossRelic { idx: 2 }` · 古老牙齿、`DiscardPotion { potion_slot: 0 }`
- **实际** · `PickBossRelic { idx: 2 }` · 古老牙齿
- **结算** · 遗物 古老牙齿 无 → (None, True) · 牌组 − 痛击〔费 2，伤害字段 8〕 ×1、+ 破击〔费 1，伤害字段 20〕 ×1

<a id="s168"></a>
### 步 168 · 第 2 幕 F17 · 战后奖励

HP 53/80，金币 197，药水 无，23 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DexterityPotion
- **结算** · 药水 无 → 敏捷药水

<a id="s169"></a>
### 步 169 · 第 2 幕 F17 · 战后奖励

HP 53/80，金币 197，药水 0号 敏捷药水，23 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s171"></a>
### 步 171 · 第 2 幕 F17 · 战后奖励

HP 53/80，金币 197，药水 0号 敏捷药水，24 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 197 → 205

<a id="s173"></a>
### 步 173 · 第 2 幕 F18 · 事件 `Amalgamator`

HP 53/80，金币 205，药水 0号 敏捷药水，24 张牌 / 2 张已升级，5 件遗物。

- **可选** · `EventChoice { idx: 0 }` · combine_strikes · Remove 2 Strikes, gain Ultimate Strike、`EventChoice { idx: 1 }` · combine_defends · Remove 2 Defends, gain Ultimate Defend、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · combine_strikes · Remove 2 Strikes, gain Ultimate Strike
- **结算** · 公开库存相同

<a id="s174"></a>
### 步 174 · 第 2 幕 F18 · 地图

HP 53/80，金币 205，药水 0号 敏捷药水，24 张牌 / 2 张已升级，5 件遗物。

- **可选** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **实际** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 公开库存相同

<a id="s175"></a>
### 步 175 · 第 2 幕 F18 · 地图

HP 53/80，金币 205，药水 0号 敏捷药水，24 张牌 / 2 张已升级，5 件遗物。

- **可选** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕
- **实际** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×2、+ 究极打击〔费 1，伤害字段 14〕 ×1

<a id="s186"></a>
### 步 186 · 第 2 幕 F19 · 战后奖励

HP 46/80，金币 205，药水 无，22 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/SwiftPotion、`TakeReward { idx: 2 }` · Card/Unrelenting/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/SwiftPotion、`SkipReward { idx: 2 }` · Card/Unrelenting/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Card/Unrelenting/false
- **结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1

<a id="s187"></a>
### 步 187 · 第 2 幕 F19 · 战后奖励

HP 46/80，金币 205，药水 无，23 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/SwiftPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/SwiftPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/SwiftPotion
- **结算** · 药水 无 → 迅捷药水

<a id="s188"></a>
### 步 188 · 第 2 幕 F19 · 战后奖励

HP 46/80，金币 205，药水 0号 迅捷药水，23 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s190"></a>
### 步 190 · 第 2 幕 F19 · 战后奖励

HP 46/80，金币 205，药水 0号 迅捷药水，24 张牌 / 2 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 205 → 215

<a id="s192"></a>
### 步 192 · 第 2 幕 F20 · 商店

HP 46/80，金币 215，药水 0号 迅捷药水，24 张牌 / 2 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 77 | 可买 |  |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 146 | 可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 49 | 可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 51 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 35 | 可买 | 特价 |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 可买 |  |
| cards/6 | 撕碎（`Rend`）〔费 1〕 | 166 | 可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 220 | 当前不可买 |  |
| relics/1 | 卡戎之灰（`CharonsAshes`） | 257 | 当前不可买 |  |
| relics/2 | 拳刃（`PunchDagger`） | 200 | 可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 50 | 可买 |  |
| potions/1 | 明耀酊剂（`RadiantTincture`） | 76 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 23 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 踩踏〔费 3，伤害字段 12〕 · 77 金币、`ShopBuyCard { idx: 1 }` · 扯碎〔费 2，伤害字段 5〕 · 146 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 坚毅〔费 1，格挡字段 7〕 · 51 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 35 金币、`ShopBuyCard { idx: 5 }` · 炸弹〔费 2〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 撕碎〔费 1〕 · 166 金币、`ShopBuyRelic { idx: 2 }` · 拳刃 · 200 金币、`ShopBuyPotion { idx: 0 }` · 速度药水 · 50 金币、`ShopBuyPotion { idx: 1 }` · 明耀酊剂 · 76 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 51 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 4 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 暴走〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 9 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 10 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 11 }` · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 12 }` · 预备打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 13 }` · 踩踏〔费 3，伤害字段 12〕、`ShopRemoveCard { deck_idx: 14 }` · 突破〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 15 }` · 熔融之拳+〔费 1，伤害字段 14〕、`ShopRemoveCard { deck_idx: 16 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 17 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 18 }` · 原始力量〔费 0〕、`ShopRemoveCard { deck_idx: 19 }` · 破击〔费 1，伤害字段 20〕、`ShopRemoveCard { deck_idx: 20 }` · 双重打击〔费 1，伤害字段 5〕、`ShopRemoveCard { deck_idx: 21 }` · 究极打击〔费 1，伤害字段 14〕、`ShopRemoveCard { deck_idx: 22 }` · 无情猛攻〔费 2，伤害字段 14〕、`ShopRemoveCard { deck_idx: 23 }` · 预备打击〔费 1，伤害字段 7〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 2 }` · 拳刃 · 200 金币
- **结算** · 金币 215 → 15 · 遗物 拳刃 无 → (None, True)

<a id="s193"></a>
### 步 193 · 第 2 幕 F20 · 商店

HP 46/80，金币 15，药水 0号 迅捷药水，24 张牌 / 2 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 77 | 当前不可买 |  |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 146 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 49 | 当前不可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 51 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 35 | 当前不可买 | 特价 |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 当前不可买 |  |
| cards/6 | 撕碎（`Rend`）〔费 1〕 | 166 | 当前不可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 220 | 当前不可买 |  |
| relics/1 | 卡戎之灰（`CharonsAshes`） | 257 | 当前不可买 |  |
| relics/2 | 拳刃（`PunchDagger`） | 999999 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 50 | 当前不可买 |  |
| potions/1 | 明耀酊剂（`RadiantTincture`） | 76 | 当前不可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 51 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 4 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 进阶之灾〔原生费用 -1〕、`EnchantDeckCard { idx: 8 }` · 暴走〔费 1，伤害字段 10〕、`EnchantDeckCard { idx: 9 }` · 愤怒〔费 0，伤害字段 6〕、`EnchantDeckCard { idx: 10 }` · 剑柄打击〔费 1，伤害字段 9〕、`EnchantDeckCard { idx: 11 }` · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕、`EnchantDeckCard { idx: 12 }` · 预备打击+〔费 1，伤害字段 9〕、`EnchantDeckCard { idx: 13 }` · 踩踏〔费 3，伤害字段 12〕、`EnchantDeckCard { idx: 14 }` · 突破〔费 1，伤害字段 9〕、`EnchantDeckCard { idx: 15 }` · 熔融之拳+〔费 1，伤害字段 14〕、`EnchantDeckCard { idx: 16 }` · 预备打击〔费 1，伤害字段 7〕
- **实际** · `EnchantDeckCard { idx: 13 }` · 踩踏〔费 3，伤害字段 12〕
- **结算** · 牌组 − 双重打击〔费 1，伤害字段 5〕 ×1、+ 双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕 ×1

<a id="s194"></a>
### 步 194 · 第 2 幕 F20 · 商店

HP 46/80，金币 15，药水 0号 迅捷药水，24 张牌 / 2 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 77 | 当前不可买 |  |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 146 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 49 | 当前不可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 51 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 35 | 当前不可买 | 特价 |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 当前不可买 |  |
| cards/6 | 撕碎（`Rend`）〔费 1〕 | 166 | 当前不可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 220 | 当前不可买 |  |
| relics/1 | 卡戎之灰（`CharonsAshes`） | 257 | 当前不可买 |  |
| relics/2 | 拳刃（`PunchDagger`） | 999999 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 50 | 当前不可买 |  |
| potions/1 | 明耀酊剂（`RadiantTincture`） | 76 | 当前不可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 51 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s196"></a>
### 步 196 · 第 2 幕 F21 · 营火

HP 46/80，金币 15，药水 0号 迅捷药水，24 张牌 / 2 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 46 → 70

<a id="s210"></a>
### 步 210 · 第 2 幕 F22 · 战后奖励

HP 65/80，金币 15，药水 无，24 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s212"></a>
### 步 212 · 第 2 幕 F22 · 战后奖励

HP 65/80，金币 15，药水 无，25 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 15 → 29

<a id="s222"></a>
### 步 222 · 第 2 幕 F23 · 战后奖励

HP 56/80，金币 29，药水 无，25 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s224"></a>
### 步 224 · 第 2 幕 F23 · 战后奖励

HP 56/80，金币 29，药水 无，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 29 → 36

<a id="s226"></a>
### 步 226 · 第 2 幕 F24 · 战后奖励

HP 56/80，金币 69，药水 无，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/GamePiece、`SkipReward { idx: 0 }` · Chest/GamePiece、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/GamePiece
- **结算** · 遗物 棋子 无 → (None, True)

<a id="s228"></a>
### 步 228 · 第 2 幕 F25 · 营火

HP 56/80，金币 69，药水 无，26 张牌 / 3 张已升级，7 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 56 → 80

<a id="s245"></a>
### 步 245 · 第 2 幕 F26 · 战后奖励

HP 16/80，金币 69，药水 无，26 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`TakeReward { idx: 2 }` · Relic/MercuryHourglass、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 2 }` · Relic/MercuryHourglass、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/MercuryHourglass
- **结算** · 遗物 水银沙漏 无 → (None, True)

<a id="s246"></a>
### 步 246 · 第 2 幕 F26 · 战后奖励

HP 16/80，金币 69，药水 无，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s248"></a>
### 步 248 · 第 2 幕 F26 · 战后奖励

HP 16/80，金币 69，药水 无，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DexterityPotion
- **结算** · 药水 无 → 敏捷药水

<a id="s249"></a>
### 步 249 · 第 2 幕 F26 · 战后奖励

HP 16/80，金币 69，药水 0号 敏捷药水，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`SkipReward { idx: 0 }` · Gold/33、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/33
- **结算** · 金币 69 → 102

<a id="s251"></a>
### 步 251 · 第 2 幕 F27 · 营火

HP 16/80，金币 102，药水 0号 敏捷药水，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 16 → 40

<a id="s268"></a>
### 步 268 · 第 2 幕 F28 · 战后奖励

HP 25/80，金币 102，药水 无，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s270"></a>
### 步 270 · 第 2 幕 F28 · 战后奖励

HP 25/80，金币 102，药水 无，27 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 102 → 111

<a id="s281"></a>
### 步 281 · 第 2 幕 F29 · 战后奖励

HP 19/80，金币 111，药水 无，27 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s283"></a>
### 步 283 · 第 2 幕 F29 · 战后奖励

HP 19/80，金币 111，药水 无，28 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 111 → 124

<a id="s285"></a>
### 步 285 · 第 2 幕 F30 · 营火

HP 19/80，金币 124，药水 无，28 张牌 / 3 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 19 → 43

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 4 | 1 | 0 | 幕入口 | (2, 1) 普通战斗（精英 8、营火 11、商店 3、未知 9） · logit 0.2659 / (4, 1) 普通战斗（精英 6、营火 9、商店 2、未知 10） · logit 2.6141 | (4, 1) |
| 17 | 1 | 1 | [4, 1] | (5, 2) 未知（精英 6、营火 9、商店 2、未知 10） · logit 5.5134 | (5, 2) |
| 21 | 1 | 2 | [5, 2] | (5, 3) 未知（精英 6、营火 9、商店 2、未知 9） · logit 5.4886 | (5, 3) |
| 25 | 1 | 3 | [5, 3] | (4, 4) 普通战斗（精英 6、营火 9、商店 2、未知 7） · logit 0.0485 / (5, 4) 未知（精英 6、营火 9、商店 2、未知 7） · logit 1.2037 | (5, 4) |
| 28 | 1 | 4 | [5, 4] | (4, 5) 普通战斗（精英 6、营火 9、商店 2、未知 6） · logit 1.2814 | (4, 5) |
| 44 | 1 | 5 | [4, 5] | (4, 6) 未知（精英 6、营火 9、商店 2、未知 6） · logit 8.4124 | (4, 6) |
| 47 | 1 | 6 | [4, 6] | (3, 7) 商店（精英 6、营火 8、商店 2、未知 5） · logit 10.6183 / (4, 7) 营火（精英 6、营火 6、商店 1、未知 4） · logit 6.1515 | (3, 7) |
| 49 | 1 | 7 | [3, 7] | (2, 8) 营火（精英 3、营火 4、商店 0、未知 2） · logit 13.9471 / (4, 8) 普通战斗（精英 6、营火 5、商店 1、未知 4） · logit 2.5448 | (2, 8) |
| 51 | 1 | 8 | [2, 8] | (1, 9) 宝箱（精英 1、营火 3、商店 0、未知 0） · logit 5.7410 / (2, 9) 宝箱（精英 3、营火 1、商店 0、未知 2） · logit 0.0748 | (1, 9) |
| 53 | 1 | 9 | [1, 9] | (0, 10) 营火（精英 1、营火 3、商店 0、未知 0） · logit 6.4443 | (0, 10) |
| 56 | 1 | 10 | [0, 10] | (0, 11) 普通战斗（精英 1、营火 2、商店 0、未知 0） · logit 3.5818 | (0, 11) |
| 70 | 1 | 11 | [0, 11] | (0, 12) 营火（精英 1、营火 2、商店 0、未知 0） · logit 4.1519 | (0, 12) |
| 73 | 1 | 12 | [0, 12] | (0, 13) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -0.4954 | (0, 13) |
| 91 | 1 | 13 | [0, 13] | (0, 14) 精英（精英 1、营火 1、商店 0、未知 0） · logit 1.1871 | (0, 14) |
| 111 | 1 | 14 | [0, 14] | (1, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 5.3239 | (1, 15) |
| 113 | 1 | 15 | [1, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.5962 | (3, 16) |
| 150 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 4、营火 7、商店 2、未知 5） · logit 1.7418 / (3, 1) 普通战斗（精英 8、营火 11、商店 2、未知 6） · logit 2.4042 / (5, 1) 普通战斗（精英 6、营火 10、商店 2、未知 3） · logit 3.3194 | (5, 1) |
| 172 | 2 | 17 | [5, 1] | (6, 2) 未知（精英 6、营火 10、商店 2、未知 3） · logit 3.1932 | (6, 2) |
| 176 | 2 | 18 | [6, 2] | (6, 3) 未知（精英 6、营火 10、商店 2、未知 2） · logit 6.8603 | (6, 3) |
| 191 | 2 | 19 | [6, 3] | (6, 4) 商店（精英 6、营火 10、商店 2、未知 1） · logit 6.5799 | (6, 4) |
| 195 | 2 | 20 | [6, 4] | (5, 5) 营火（精英 6、营火 10、商店 1、未知 1） · logit -0.8762 | (5, 5) |
| 197 | 2 | 21 | [5, 5] | (4, 6) 普通战斗（精英 4、营火 8、商店 1、未知 1） · logit 2.0228 / (6, 6) 精英（精英 3、营火 4、商店 0、未知 1） · logit -1.3661 | (4, 6) |
| 213 | 2 | 22 | [4, 6] | (3, 7) 普通战斗（精英 2、营火 6、商店 1、未知 1） · logit 3.5081 / (5, 7) 普通战斗（精英 2、营火 3、商店 0、未知 1） · logit 1.4492 | (3, 7) |
| 225 | 2 | 23 | [3, 7] | (3, 8) 宝箱（精英 2、营火 6、商店 1、未知 1） · logit 5.3973 | (3, 8) |
| 227 | 2 | 24 | [3, 8] | (3, 9) 营火（精英 2、营火 4、商店 0、未知 0） · logit 3.2951 / (4, 9) 普通战斗（精英 2、营火 5、商店 1、未知 1） · logit -2.3045 | (3, 9) |
| 229 | 2 | 25 | [3, 9] | (3, 10) 精英（精英 2、营火 3、商店 0、未知 0） · logit -4.3288 | (3, 10) |
| 250 | 2 | 26 | [3, 10] | (3, 11) 营火（精英 1、营火 3、商店 0、未知 0） · logit 9.7304 / (4, 11) 普通战斗（精英 1、营火 2、商店 0、未知 0） · logit 0.6699 | (3, 11) |
| 252 | 2 | 27 | [3, 11] | (3, 12) 普通战斗（精英 1、营火 2、商店 0、未知 0） · logit -3.5218 | (3, 12) |
| 271 | 2 | 28 | [3, 12] | (2, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -3.1281 / (3, 13) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 4.4047 | (3, 13) |
| 284 | 2 | 29 | [3, 13] | (3, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.6152 | (3, 14) |
| 286 | 2 | 30 | [3, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -3.1466 | (3, 15) |
