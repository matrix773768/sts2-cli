# case-03 · 局外构筑结果

自然 seed `4022710819` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 灵魂异鱼（`SOUL_FYSH_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 帝皇蟹（`KAISER_CRAB_BOSS`），从原生步骤 173 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 12/0/2 |
| 1 | 1 | (3, 1) | 弱怪 | 蟾蜍蝌蚪（`TOADPOLES_WEAK`） 胜 64 → 65 HP | 64/80 · 99 金 · 无 | 65/80 · 113 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 2 | (3, 2) | 商店 | 无 | 65/80 · 113 金 · 无 | 65/80 · 12 金 · 迅捷药水 | 13/0/2 → 14/0/2 |
| 1 | 3 | (3, 3) | 弱怪 | 一些噬尸蛞蝓（`CORPSE_SLUGS_WEAK`） 胜 65 → 71 HP | 65/80 · 12 金 · 迅捷药水 | 71/80 · 27 金 · 能力药水 | 14/0/2 → 15/0/2 |
| 1 | 4 | (4, 4) | 弱怪 | 淤泥旋螺（`SLUDGE_SPINNER_WEAK`） 胜 71 → 69 HP | 71/80 · 27 金 · 能力药水 | 74/85 · 36 金 · 无 | 15/0/2 → 16/0/2 |
| 1 | 5 | (5, 5) | 事件 `AbyssalBaths` | 无 | 74/85 · 36 金 · 无 | 84/85 · 36 金 · 无 | 16/0/2 → 16/0/2 |
| 1 | 6 | (4, 6) | 事件 `SunkenTreasury` | 无 | 84/85 · 36 金 · 无 | 84/85 · 103 金 · 无 | 16/0/2 → 16/0/2 |
| 1 | 7 | (4, 7) | 营火 | 无 | 84/85 · 103 金 · 无 | 85/85 · 103 金 · 无 | 16/0/2 → 16/0/2 |
| 1 | 8 | (3, 8) | 事件 `TheLegendsWereTrue` | 无 | 85/85 · 103 金 · 无 | 77/85 · 103 金 · 流动铜液 | 16/0/2 → 16/0/2 |
| 1 | 9 | (3, 9) | 无 | 无 | 77/85 · 142 金 · 流动铜液 | 77/85 · 142 金 · 流动铜液 | 16/0/2 → 16/0/3 |
| 1 | 10 | (4, 10) | 普通 | 邪恶气体（`LIVING_FOG_NORMAL`） 胜 77 → 72 HP | 77/85 · 142 金 · 流动铜液 | 72/85 · 150 金 · 无 | 16/0/3 → 17/0/3 |
| 1 | 11 | (3, 11) | 事件 `EndlessConveyor` | 无 | 72/85 · 150 金 · 无 | 76/89 · 30 金 · 无 | 17/0/3 → 18/1/3 |
| 1 | 12 | (2, 12) | 精英 | 花园幽灵鳗（`PHANTASMAL_GARDENERS_ELITE`） 胜 76 → 54 HP | 76/89 · 30 金 · 无 | 54/89 · 58 金 · 无 | 18/1/3 → 19/1/4 |
| 1 | 13 | (2, 13) | 商店 | 无 | 54/89 · 58 金 · 无 | 54/89 · 9 金 · 无 | 19/1/4 → 20/1/4 |
| 1 | 14 | (2, 14) | 事件 `BrainLeech` | 无 | 54/89 · 9 金 · 无 | 54/89 · 9 金 · 无 | 20/1/4 → 21/1/4 |
| 1 | 15 | (2, 15) | 营火 | 无 | 54/89 · 9 金 · 无 | 80/89 · 9 金 · 无 | 21/1/4 → 21/1/4 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 灵魂异鱼（`SOUL_FYSH_BOSS`） 胜 80 → 32 HP | 80/89 · 9 金 · 无 | 77/89 · 84 金 · 无 | 21/1/4 → 22/1/4 |
| 2 | 16 | 无 | 无 | 无 | 77/89 · 84 金 · 无 | 77/89 · 84 金 · 无 | 24/1/5 → 24/1/5 |
| 2 | 17 | (0, 1) | 弱怪 | 盛碗虫（`BOWLBUGS_WEAK`） 胜 77 → 79 HP | 77/89 · 84 金 · 无 | 79/89 · 92 金 · 预知之滴 | 24/1/5 → 25/1/5 |
| 2 | 18 | (0, 2) | 商店 | 无 | 79/89 · 92 金 · 预知之滴 | 79/89 · 20 金 · 预知之滴 | 25/1/5 → 26/1/5 |
| 2 | 19 | (0, 3) | 无 | 无 | 79/89 · 58 金 · 预知之滴 | 79/89 · 58 金 · 预知之滴 | 26/1/5 → 26/3/6 |
| 2 | 20 | (0, 4) | 事件 `TheLanternKey` | 无 | 79/89 · 58 金 · 预知之滴 | 79/89 · 158 金 · 预知之滴 | 26/3/6 → 26/3/6 |
| 2 | 21 | (0, 5) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 79 → 70 HP | 79/89 · 158 金 · 预知之滴 | 70/89 · 168 金 · 无 | 26/3/6 → 26/3/6 |
| 2 | 22 | (1, 6) | 普通 | 胧光怪（`THE_OBSCURA_NORMAL`） 胜 70 → 50 HP | 70/89 · 168 金 · 无 | 50/89 · 179 金 · 明晰提取物 | 26/3/6 → 27/3/6 |
| 2 | 23 | (0, 7) | 营火 | 无 | 50/89 · 179 金 · 明晰提取物 | 76/89 · 179 金 · 明晰提取物 | 27/3/6 → 27/3/6 |
| 2 | 24 | (0, 8) | 无 | 无 | 76/89 · 218 金 · 明晰提取物 | 76/89 · 218 金 · 明晰提取物 | 27/3/6 → 27/5/7 |
| 2 | 25 | (0, 9) | 商店 | 无 | 76/89 · 218 金 · 明晰提取物 | 76/89 · 23 金 · 明晰提取物 | 27/5/7 → 27/5/8 |
| 2 | 26 | (0, 10) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 76 → 55 HP | 76/89 · 23 金 · 明晰提取物 | 55/89 · 31 金 · 液态记忆 | 27/5/8 → 28/5/8 |
| 2 | 27 | (1, 11) | 营火 | 无 | 55/89 · 31 金 · 液态记忆 | 81/89 · 31 金 · 液态记忆 | 28/5/8 → 28/5/8 |
| 2 | 28 | (2, 12) | 事件 `InfestedAutomaton` | 无 | 81/89 · 31 金 · 液态记忆 | 81/89 · 31 金 · 液态记忆 | 28/5/8 → 29/5/8 |
| 2 | 29 | (2, 13) | 事件 `ColorfulPhilosophers` | 无 | 81/89 · 31 金 · 液态记忆 | 81/89 · 31 金 · 液态记忆 | 29/5/8 → 31/5/8 |
| 2 | 30 | (2, 14) | 营火 | 无 | 81/89 · 31 金 · 液态记忆 | 89/89 · 31 金 · 液态记忆 | 31/5/8 → 31/5/8 |
| 2 | 31 | (3, 15) | Boss | 帝皇蟹（`KAISER_CRAB_BOSS`） 死 89 → 0 HP | 89/89 · 31 金 · 液态记忆 | 0/89 · 31 金 · 无 | 31/5/8 → 31/5/8 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/89，金币 9，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 32/89，金币 9，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 77/89，金币 84，药水 无，24 张牌 / 1 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、痛殴（`Thrash`）〔费 1，伤害字段 4〕、放松（`Relax`）〔费 3，格挡字段 16〕 ×2
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 0〕、佩尔之角〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 50/89，金币 179，药水 0号 明晰提取物，27 张牌 / 3 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、痛殴（`Thrash`）〔费 1，伤害字段 4〕、放松（`Relax`）+〔费 3，格挡字段 18〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 0〕、佩尔之角〔计数 0〕、战纹涂料〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 89/89，金币 31，药水 0号 液态记忆，31 张牌 / 5 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、痛殴（`Thrash`）+〔费 1，伤害字段 6〕、放松（`Relax`）+〔费 3，格挡字段 18〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、惊逃（`StampedeCard`）〔费 2〕、收割（`Reap`）〔费 3，伤害字段 27〕、重构（`Transfigure`）〔费 1〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 0〕、佩尔之角〔计数 0〕、战纹涂料〔计数 0〕、磨刀石〔计数 0〕、波纹水盆〔计数 0〕

### 真实终止库存

第 2 幕 F31，HP 0/89，金币 31，药水 无，31 张牌 / 5 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、怨恨（`Spite`）〔费 0，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、燃烧（`Inflame`）+〔费 1〕、心灵震慑（`MindBlast`）〔费 1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、痛殴（`Thrash`）+〔费 1，伤害字段 6〕、放松（`Relax`）+〔费 3，格挡字段 18〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、惊逃（`StampedeCard`）〔费 2〕、收割（`Reap`）〔费 3，伤害字段 27〕、重构（`Transfigure`）〔费 1〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、佛珠手链〔计数 0〕、碎石钻〔计数 0〕、佩尔之角〔计数 0〕、战纹涂料〔计数 0〕、磨刀石〔计数 0〕、波纹水盆〔计数 4〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s23"></a>
### 卡奖 · 步 23 · 第 1 幕 F1

HP 65/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.565317 | 实际选择 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.506122 | 未选 |
| 2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.403998 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.482028 | 未选 |

**实际结算** · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1。

<a id="s45"></a>
### 卡奖 · 步 45 · 第 1 幕 F3

HP 71/80，金币 12，药水 无，14 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 怨恨（`Spite`）〔费 0，伤害字段 5〕 | [怨恨](../cards.md#card-spite) · Spite (Uncommon, 0 energy, Attack, AnyEnemy). | 合法 | 0.517187 | 实际选择 |
| 1 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.450025 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.450812 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.413940 | 未选 |

**实际结算** · 牌组 + 怨恨〔费 0，伤害字段 5〕 ×1。

<a id="s61"></a>
### 卡奖 · 步 61 · 第 1 幕 F4

HP 69/80，金币 27，药水 0号 果汁，15 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.565112 | 实际选择 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.522975 | 未选 |
| 2 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.545791 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.534052 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="s94"></a>
### 卡奖 · 步 94 · 第 1 幕 F10

HP 72/85，金币 142，药水 无，16 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.286801 | 实际选择 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.217689 | 未选 |
| 2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.153633 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.186846 | 未选 |

**实际结算** · 牌组 + 燃烧〔费 1〕 ×1。

<a id="s125"></a>
### 卡奖 · 步 125 · 第 1 幕 F12

HP 54/89，金币 30，药水 无，18 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | [上勾拳](../cards.md#card-uppercut) · Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1). | 合法 | 0.805678 | 实际选择 |
| 1 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.733758 | 未选 |
| 2 | 旋风斩（`Whirlwind`）〔原生费用 -1，伤害字段 5〕 | [旋风斩](../cards.md#card-whirlwind) | 合法 | 0.721092 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.768905 | 未选 |

**实际结算** · 牌组 + 上勾拳〔费 2，伤害字段 13〕 ×1。

<a id="s132"></a>
### 卡奖 · 步 132 · 第 1 幕 F14

HP 54/89，金币 9，药水 无，20 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | — | 实际选择 |
| 1 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | — | 未选 |
| 2 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | — | 未选 |
| 3 | 惊逃（`StampedeCard`）〔费 2〕 | [惊逃](../cards.md#card-stampedecard) · Stampede (Uncommon, 2 energy, Power). | 合法 | — | 未选 |
| 4 | 燃烧契约（`BurningPact`）〔费 1〕 | [燃烧契约](../cards.md#card-burningpact) | 合法 | — | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

**REP-5 回退 logits** · 0号 6.3903、1号 2.9385、2号 1.0320、3号 6.0173、4号 -0.3745。

<a id="s170"></a>
### 卡奖 · 步 170 · 第 1 幕 F16

HP 32/89，金币 9，药水 无，21 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 恶魔之焰（`FiendFire`）〔费 2，伤害字段 7〕 | [恶魔之焰](../cards.md#card-fiendfire) | 合法 | 0.421752 | 未选 |
| 1 | 痛殴（`Thrash`）〔费 1，伤害字段 4〕 | [痛殴](../cards.md#card-thrash) · 攻击目标两次。随机消耗手中另一张攻击，并把该攻击的折算伤害并入本张牌的后续伤害。 | 合法 | 0.506365 | 实际选择 |
| 2 | 倾泻（`Cascade`）〔原生费用 -1〕 | [倾泻](../cards.md#card-cascade) · Cascade (Rare, X-cost, Self). Auto-play `count` cards off the top of the draw pile, where `count = energy_spent + (1 if upgraded else 0)`. | 合法 | 0.446684 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.460849 | 未选 |

**实际结算** · 牌组 + 痛殴〔费 1，伤害字段 4〕 ×1。

<a id="s187"></a>
### 卡奖 · 步 187 · 第 2 幕 F17

HP 79/89，金币 84，药水 无，24 张牌 / 1 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴、放松 ×2

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.962624 | 未选 |
| 1 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | [跃跃欲试](../cards.md#card-expectafight) · 获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。 | 合法 | 0.970711 | 实际选择 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.970133 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.961615 | 未选 |

**实际结算** · 牌组 + 跃跃欲试〔费 3，格挡字段 15〕 ×1。

<a id="s215"></a>
### 卡奖 · 步 215 · 第 2 幕 F21

HP 70/89，金币 158，药水 无，26 张牌 / 3 张已升级，6 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴、放松+ ×2、跃跃欲试、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.949326 | 未选 |
| 1 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.950052 | 未选 |
| 2 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.946817 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.953737 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s241"></a>
### 卡奖 · 步 241 · 第 2 幕 F22

HP 50/89，金币 168，药水 无，26 张牌 / 3 张已升级，6 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴、放松+ ×2、跃跃欲试、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.913542 | 实际选择 |
| 1 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.902527 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.907418 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.912457 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="s274"></a>
### 卡奖 · 步 274 · 第 2 幕 F26

HP 55/89，金币 23，药水 无，27 张牌 / 5 张已升级，8 件遗物。

**选前牌组** · 打击+、打击 ×4、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破 ×2、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴+、放松+ ×2、跃跃欲试、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.902358 | 未选 |
| 1 | 破灭（`Havoc`）+〔费 0〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.896991 | 未选 |
| 2 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | [踩踏](../cards.md#card-stomp) · Stomp (Uncommon, 3 energy, `AllEnemies` 12 damage). | 合法 | 0.908780 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.902238 | 未选 |

**实际结算** · 牌组 + 踩踏〔费 3，伤害字段 12〕 ×1。

<a id="s284"></a>
### 卡奖 · 步 284 · 第 2 幕 F29

HP 81/89，金币 31，药水 0号 液态记忆，29 张牌 / 5 张已升级，8 件遗物。

**选前牌组** · 打击+、打击 ×4、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破 ×2、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴+、放松+ ×2、跃跃欲试、御血术、踩踏、惊逃

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 收割（`Reap`）〔费 3，伤害字段 27〕 | [收割](../cards.md#card-reap) · Reap (Common, 3 energy, Attack, Retain). Deal 27 damage. Upgrade: +6 (→33). | 合法 | 0.985307 | 实际选择 |
| 1 | 唤起（`Invoke`）〔费 1〕 | [唤起](../cards.md#card-invoke) · 下一回合获得 2 点召唤和 2 能量，升级后两者各为 3。 | 合法 | 0.983708 | 未选 |
| 2 | 恐惧（`Fear`）〔费 1，伤害字段 7〕 | [恐惧](../cards.md#card-fear) · 攻击并对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.985020 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.983852 | 未选 |

**实际结算** · 牌组 + 收割〔费 3，伤害字段 27〕 ×1。

<a id="s286"></a>
### 卡奖 · 步 286 · 第 2 幕 F29

HP 81/89，金币 31，药水 0号 液态记忆，30 张牌 / 5 张已升级，8 件遗物。

**选前牌组** · 打击+、打击 ×4、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破 ×2、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴+、放松+ ×2、跃跃欲试、御血术、踩踏、惊逃、收割

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 灰烬之灵（`SpiritOfAsh`）〔费 1〕 | [灰烬之灵](../cards.md#card-spiritofash) · Spirit of Ash (Rare, 1 energy, Power, Self). | 合法 | 0.981871 | 未选 |
| 1 | 死神形态（`ReaperForm`）〔费 3〕 | [死神形态](../cards.md#card-reaperform) · Reaper Form (Rare, 3 energy, Power, Self). | 合法 | 0.983499 | 未选 |
| 2 | 重构（`Transfigure`）〔费 1〕 | [重构](../cards.md#card-transfigure) | 合法 | 0.985553 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.985307 | 未选 |

**实际结算** · 牌组 + 重构〔费 1〕 ×1。

<a id="s288"></a>
### 卡奖 · 步 288 · 第 2 幕 F29

HP 81/89，金币 31，药水 0号 液态记忆，31 张牌 / 5 张已升级，8 件遗物。

**选前牌组** · 打击+、打击 ×4、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、突破 ×2、怨恨、飞剑回旋镖、燃烧+、心灵震慑、上勾拳、愤怒、剑柄打击、痛殴+、放松+ ×2、跃跃欲试、御血术、踩踏、惊逃、收割、重构

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 无处可逃（`NoEscape`）〔费 1〕 | [无处可逃](../cards.md#card-noescape) · No Escape (Uncommon, 1 energy, Skill, AnyEnemy). Apply Doom to the target equal to `CalculatedDoom`: a base amount plus 5 per full 10 Doom already on the target. | 合法 | 0.984197 | 未选 |
| 1 | 切断（`Severance`）〔费 2，伤害字段 13〕 | [切断](../cards.md#card-severance) · 攻击单个敌人，并向手牌、弃牌堆、抽牌堆各加入一张 Soul，抽牌堆位置随机。 | 合法 | 0.985054 | 未选 |
| 2 | 钙化（`CalcifyCard`）〔费 1〕 | [钙化](../cards.md#card-calcifycard) · 自身获得 4 层 Calcify，升级后 6 层。该能力给自己的 Osty 攻击加伤。 | 合法 | 0.984231 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.985553 | 实际选择 |

**实际结算** · 公开库存相同。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1

<a id="s22"></a>
### 步 22 · 第 1 幕 F1 · 战后奖励

HP 65/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s24"></a>
### 步 24 · 第 1 幕 F1 · 战后奖励

HP 65/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 99 → 113

<a id="s26"></a>
### 步 26 · 第 1 幕 F2 · 商店

HP 65/80，金币 113，药水 无，13 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 49 | 可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 52 | 可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 51 | 可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 24 | 可买 | 特价 |
| cards/4 | 狱火（`InfernoCard`）〔费 1〕 | 71 | 可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 82 | 可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 171 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 168 | 当前不可买 |  |
| relics/1 | 双截棍（`Nunchaku`） | 221 | 当前不可买 |  |
| relics/2 | 熔岩灯（`LavaLamp`） | 208 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 可买 |  |
| potions/1 | 迅捷药水（`SwiftPotion`） | 49 | 可买 |  |
| potions/2 | 格挡药水（`BlockPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 12 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 49 金币、`ShopBuyCard { idx: 1 }` · 突破〔费 1，伤害字段 9〕 · 52 金币、`ShopBuyCard { idx: 2 }` · 破灭〔费 1〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 24 金币、`ShopBuyCard { idx: 4 }` · 狱火〔费 1〕 · 71 金币、`ShopBuyCard { idx: 5 }` · 究极防御〔费 1，格挡字段 11〕 · 82 金币、`ShopBuyPotion { idx: 0 }` · 速度药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 迅捷药水 · 49 金币、`ShopBuyPotion { idx: 2 }` · 格挡药水 · 52 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 完美打击〔费 2，伤害字段 6〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 突破〔费 1，伤害字段 9〕 · 52 金币
- **结算** · 金币 113 → 61 · 牌组 + 突破〔费 1，伤害字段 9〕 ×1

<a id="s27"></a>
### 步 27 · 第 1 幕 F2 · 商店

HP 65/80，金币 61，药水 无，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 49 | 可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 51 | 可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 24 | 可买 | 特价 |
| cards/4 | 狱火（`InfernoCard`）〔费 1〕 | 71 | 当前不可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 82 | 当前不可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 171 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 168 | 当前不可买 |  |
| relics/1 | 双截棍（`Nunchaku`） | 221 | 当前不可买 |  |
| relics/2 | 熔岩灯（`LavaLamp`） | 208 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 可买 |  |
| potions/1 | 迅捷药水（`SwiftPotion`） | 49 | 可买 |  |
| potions/2 | 格挡药水（`BlockPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 49 金币、`ShopBuyCard { idx: 2 }` · 破灭〔费 1〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 24 金币、`ShopBuyPotion { idx: 0 }` · 速度药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 迅捷药水 · 49 金币、`ShopBuyPotion { idx: 2 }` · 格挡药水 · 52 金币、`LeaveShop`
- **实际** · `ShopBuyPotion { idx: 1 }` · 迅捷药水 · 49 金币
- **结算** · 金币 61 → 12 · 药水 无 → 迅捷药水

<a id="s28"></a>
### 步 28 · 第 1 幕 F2 · 商店

HP 65/80，金币 12，药水 0号 迅捷药水，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 49 | 当前不可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 51 | 当前不可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 24 | 当前不可买 | 特价 |
| cards/4 | 狱火（`InfernoCard`）〔费 1〕 | 71 | 当前不可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 82 | 当前不可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 171 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 168 | 当前不可买 |  |
| relics/1 | 双截棍（`Nunchaku`） | 221 | 当前不可买 |  |
| relics/2 | 熔岩灯（`LavaLamp`） | 208 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 当前不可买 |  |
| potions/1 | 迅捷药水（`SwiftPotion`） | 999999 | 当前不可买 |  |
| potions/2 | 格挡药水（`BlockPotion`） | 52 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s44"></a>
### 步 44 · 第 1 幕 F3 · 战后奖励

HP 71/80，金币 12，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F3 · 战后奖励

HP 71/80，金币 12，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · Potion/PowerPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowerPotion
- **结算** · 药水 无 → 能力药水

<a id="s47"></a>
### 步 47 · 第 1 幕 F3 · 战后奖励

HP 71/80，金币 12，药水 0号 能力药水，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 12 → 27

<a id="s59"></a>
### 步 59 · 第 1 幕 F4 · 战后奖励

HP 69/80，金币 27，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/FruitJuice、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/FruitJuice、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FruitJuice
- **结算** · 药水 无 → 果汁

<a id="s60"></a>
### 步 60 · 第 1 幕 F4 · 战后奖励

HP 69/80，金币 27，药水 0号 果汁，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s62"></a>
### 步 62 · 第 1 幕 F4 · 战后奖励

HP 69/80，金币 27，药水 0号 果汁，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 0 }`
- **结算** · HP 69 → 74 · 最大 HP 80 → 85 · 药水 果汁 → 无

<a id="s63"></a>
### 步 63 · 第 1 幕 F4 · 战后奖励

HP 74/85，金币 27，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 27 → 36

<a id="s65"></a>
### 步 65 · 第 1 幕 F5 · 事件 `AbyssalBaths`

HP 74/85，金币 36，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · immerse · +2 Max HP, take 3 damage、`EventChoice { idx: 1 }` · abstain · Heal 10 HP
- **实际** · `EventChoice { idx: 1 }` · abstain · Heal 10 HP
- **结算** · HP 74 → 84

<a id="s67"></a>
### 步 67 · 第 1 幕 F6 · 事件 `SunkenTreasury`

HP 84/85，金币 36，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · first_chest · Gain 67 gold.、`EventChoice { idx: 1 }` · second_chest · Gain 350 gold + Greed curse.
- **实际** · `EventChoice { idx: 0 }` · first_chest · Gain 67 gold.
- **结算** · 金币 36 → 103

<a id="s69"></a>
### 步 69 · 第 1 幕 F7 · 营火

HP 84/85，金币 103，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 84 → 85

<a id="s71"></a>
### 步 71 · 第 1 幕 F8 · 事件 `TheLegendsWereTrue`

HP 85/85，金币 103，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · nab_map · Gain Spoils Map card.、`EventChoice { idx: 1 }` · find_exit · Take 8 damage, gain a potion.
- **实际** · `EventChoice { idx: 1 }` · find_exit · Take 8 damage, gain a potion.
- **结算** · HP 85 → 77

<a id="s72"></a>
### 步 72 · 第 1 幕 F8 · 战后奖励

HP 77/85，金币 103，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/LiquidBronze、`SkipReward { idx: 0 }` · Potion/LiquidBronze、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Potion/LiquidBronze
- **结算** · 药水 无 → 流动铜液

<a id="s74"></a>
### 步 74 · 第 1 幕 F9 · 战后奖励

HP 77/85，金币 142，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/JuzuBracelet、`SkipReward { idx: 0 }` · Chest/JuzuBracelet、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/JuzuBracelet
- **结算** · 遗物 佛珠手链 无 → (None, True)

<a id="s93"></a>
### 步 93 · 第 1 幕 F10 · 战后奖励

HP 72/85，金币 142，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s95"></a>
### 步 95 · 第 1 幕 F10 · 战后奖励

HP 72/85，金币 142，药水 无，17 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 142 → 150

<a id="s97"></a>
### 步 97 · 第 1 幕 F11 · 事件 `EndlessConveyor`

HP 72/85，金币 150，药水 无，17 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · grab · Gain a random Colorless card.、`EventChoice { idx: 1 }` · observe · Upgrade 1 random card (free).
- **实际** · `EventChoice { idx: 0 }` · grab · Gain a random Colorless card.
- **结算** · 金币 150 → 110 · 牌组 + 心灵震慑〔费 1〕 ×1

<a id="s98"></a>
### 步 98 · 第 1 幕 F11 · 事件 `EndlessConveyor`

HP 72/85，金币 110，药水 无，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · grab · Gain 4 Max HP.、`EventChoice { idx: 1 }` · leave · Leave the conveyor.
- **实际** · `EventChoice { idx: 0 }` · grab · Gain 4 Max HP.
- **结算** · HP 72 → 76 · 最大 HP 85 → 89 · 金币 110 → 70

<a id="s99"></a>
### 步 99 · 第 1 幕 F11 · 事件 `EndlessConveyor`

HP 76/89，金币 70，药水 无，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · grab · Upgrade a random card.、`EventChoice { idx: 1 }` · leave · Leave the conveyor.
- **实际** · `EventChoice { idx: 0 }` · grab · Upgrade a random card.
- **结算** · 金币 70 → 30 · 牌组 − 燃烧〔费 1〕 ×1、+ 燃烧+〔费 1〕 ×1

<a id="s100"></a>
### 步 100 · 第 1 幕 F11 · 事件 `EndlessConveyor`

HP 76/89，金币 30，药水 无，18 张牌 / 1 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 1 }` · leave · Leave the conveyor.
- **实际** · `EventChoice { idx: 1 }` · leave · Leave the conveyor.
- **结算** · 公开库存相同

<a id="s123"></a>
### 步 123 · 第 1 幕 F12 · 战后奖励

HP 54/89，金币 30，药水 无，18 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Relic/StoneCracker、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Relic/StoneCracker、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/StoneCracker
- **结算** · 遗物 碎石钻 无 → (None, True)

<a id="s124"></a>
### 步 124 · 第 1 幕 F12 · 战后奖励

HP 54/89，金币 30，药水 无，18 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s126"></a>
### 步 126 · 第 1 幕 F12 · 战后奖励

HP 54/89，金币 30，药水 无，19 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`SkipReward { idx: 0 }` · Gold/28、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/28
- **结算** · 金币 30 → 58

<a id="s128"></a>
### 步 128 · 第 1 幕 F13 · 商店

HP 54/89，金币 58，药水 无，19 张牌 / 1 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | 52 | 可买 |  |
| cards/1 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | 49 | 可买 |  |
| cards/2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 52 | 可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 52 | 可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 可买 | 特价 |
| cards/5 | 勒紧（`Fasten`）〔费 1〕 | 84 | 当前不可买 |  |
| cards/6 | 永恒铠甲（`EternalArmor`）〔费 3〕 | 178 | 当前不可买 |  |
| relics/0 | 百年积木（`CentennialPuzzle`） | 169 | 当前不可买 |  |
| relics/1 | 五轮书（`BookOfFiveRings`） | 171 | 当前不可买 |  |
| relics/2 | 王室印章（`RoyalStamp`） | 221 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 52 | 可买 |  |
| potions/1 | 技能药水（`SkillPotion`） | 48 | 可买 |  |
| potions/2 | 无色药水（`ColorlessPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 头槌〔费 1，伤害字段 9〕 · 52 金币、`ShopBuyCard { idx: 1 }` · 愤怒〔费 0，伤害字段 6〕 · 49 金币、`ShopBuyCard { idx: 2 }` · 血墙〔费 2，格挡字段 16〕 · 52 金币、`ShopBuyCard { idx: 3 }` · 坚毅〔费 1，格挡字段 7〕 · 52 金币、`ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 37 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 52 金币、`ShopBuyPotion { idx: 1 }` · 技能药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 无色药水 · 49 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 愤怒〔费 0，伤害字段 6〕 · 49 金币
- **结算** · 金币 58 → 9 · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1

<a id="s129"></a>
### 步 129 · 第 1 幕 F13 · 商店

HP 54/89，金币 9，药水 无，20 张牌 / 1 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | 52 | 当前不可买 |  |
| cards/1 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 52 | 当前不可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 52 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 当前不可买 | 特价 |
| cards/5 | 勒紧（`Fasten`）〔费 1〕 | 84 | 当前不可买 |  |
| cards/6 | 永恒铠甲（`EternalArmor`）〔费 3〕 | 178 | 当前不可买 |  |
| relics/0 | 百年积木（`CentennialPuzzle`） | 169 | 当前不可买 |  |
| relics/1 | 五轮书（`BookOfFiveRings`） | 171 | 当前不可买 |  |
| relics/2 | 王室印章（`RoyalStamp`） | 221 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 52 | 当前不可买 |  |
| potions/1 | 技能药水（`SkillPotion`） | 48 | 当前不可买 |  |
| potions/2 | 无色药水（`ColorlessPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s131"></a>
### 步 131 · 第 1 幕 F14 · 事件 `BrainLeech`

HP 54/89，金币 9，药水 无，20 张牌 / 1 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.、`EventChoice { idx: 1 }` · rip · Take 5 damage, gain a colorless card.
- **实际** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.
- **结算** · 公开库存相同

<a id="s134"></a>
### 步 134 · 第 1 幕 F15 · 营火

HP 54/89，金币 9，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 54 → 80

<a id="s169"></a>
### 步 169 · 第 1 幕 F16 · 战后奖励

HP 32/89，金币 9，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s171"></a>
### 步 171 · 第 1 幕 F16 · 战后奖励

HP 32/89，金币 9，药水 无，22 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 32 → 77 · 金币 9 → 84

<a id="s172"></a>
### 步 172 · 第 1 幕 F16 · Boss 奖励

HP 77/89，金币 84，药水 无，22 张牌 / 1 张已升级，4 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 佩尔之角、`PickBossRelic { idx: 1 }` · 佩尔之翼、`PickBossRelic { idx: 2 }` · 佩尔之眼
- **实际** · `PickBossRelic { idx: 0 }` · 佩尔之角
- **结算** · 遗物 佩尔之角 无 → (None, True) · 牌组 + 放松〔费 3，格挡字段 16〕 ×2

<a id="s186"></a>
### 步 186 · 第 2 幕 F17 · 战后奖励

HP 79/89，金币 84，药水 无，24 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s188"></a>
### 步 188 · 第 2 幕 F17 · 战后奖励

HP 79/89，金币 84，药水 无，25 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DropletOfPrecognition
- **结算** · 药水 无 → 预知之滴

<a id="s189"></a>
### 步 189 · 第 2 幕 F17 · 战后奖励

HP 79/89，金币 84，药水 0号 预知之滴，25 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 84 → 92

<a id="s191"></a>
### 步 191 · 第 2 幕 F18 · 商店

HP 79/89，金币 92，药水 0号 预知之滴，25 张牌 / 1 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 50 | 可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 72 | 可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 50 | 可买 |  |
| cards/3 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | 76 | 可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 可买 | 特价 |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 86 | 可买 |  |
| cards/6 | 未掘宝石（`HiddenGem`）〔费 1〕 | 166 | 当前不可买 |  |
| relics/0 | 转经轮（`PrayerWheel`） | 251 | 当前不可买 |  |
| relics/1 | 打击木偶（`StrikeDummy`） | 159 | 当前不可买 |  |
| relics/2 | 羽翼护符（`WingCharm`） | 204 | 当前不可买 |  |
| potions/0 | 技能药水（`SkillPotion`） | 52 | 可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 52 | 可买 |  |
| potions/2 | 明晰提取物（`Clarity`） | 77 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 50 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 72 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 邪眼〔费 1，格挡字段 8〕 · 76 金币、`ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 37 金币、`ShopBuyCard { idx: 5 }` · 究极防御〔费 1，格挡字段 11〕 · 86 金币、`ShopBuyPotion { idx: 0 }` · 技能药水 · 52 金币、`ShopBuyPotion { idx: 1 }` · 格挡药水 · 52 金币、`ShopBuyPotion { idx: 2 }` · 明晰提取物 · 77 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 72 金币
- **结算** · 金币 92 → 20 · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s192"></a>
### 步 192 · 第 2 幕 F18 · 商店

HP 79/89，金币 20，药水 0号 预知之滴，26 张牌 / 1 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 50 | 当前不可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 50 | 当前不可买 |  |
| cards/3 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | 76 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 当前不可买 | 特价 |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 86 | 当前不可买 |  |
| cards/6 | 未掘宝石（`HiddenGem`）〔费 1〕 | 166 | 当前不可买 |  |
| relics/0 | 转经轮（`PrayerWheel`） | 251 | 当前不可买 |  |
| relics/1 | 打击木偶（`StrikeDummy`） | 159 | 当前不可买 |  |
| relics/2 | 羽翼护符（`WingCharm`） | 204 | 当前不可买 |  |
| potions/0 | 技能药水（`SkillPotion`） | 52 | 当前不可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 52 | 当前不可买 |  |
| potions/2 | 明晰提取物（`Clarity`） | 77 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s194"></a>
### 步 194 · 第 2 幕 F19 · 战后奖励

HP 79/89，金币 58，药水 0号 预知之滴，26 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/WarPaint、`SkipReward { idx: 0 }` · Chest/WarPaint、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/WarPaint
- **结算** · 遗物 战纹涂料 无 → (None, True) · 牌组 − 放松〔费 3，格挡字段 16〕 ×2、+ 放松+〔费 3，格挡字段 18〕 ×2

<a id="s196"></a>
### 步 196 · 第 2 幕 F20 · 事件 `TheLanternKey`

HP 79/89，金币 58，药水 0号 预知之滴，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.、`EventChoice { idx: 1 }` · keep_key · Fight for Lantern Key card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.
- **结算** · 金币 58 → 158

<a id="s214"></a>
### 步 214 · 第 2 幕 F21 · 战后奖励

HP 70/89，金币 158，药水 无，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s216"></a>
### 步 216 · 第 2 幕 F21 · 战后奖励

HP 70/89，金币 158，药水 无，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 158 → 168

<a id="s240"></a>
### 步 240 · 第 2 幕 F22 · 战后奖励

HP 50/89，金币 168，药水 无，26 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/Clarity、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s242"></a>
### 步 242 · 第 2 幕 F22 · 战后奖励

HP 50/89，金币 168，药水 无，27 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/Clarity、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/Clarity
- **结算** · 药水 无 → 明晰提取物

<a id="s243"></a>
### 步 243 · 第 2 幕 F22 · 战后奖励

HP 50/89，金币 168，药水 0号 明晰提取物，27 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 168 → 179

<a id="s245"></a>
### 步 245 · 第 2 幕 F23 · 营火

HP 50/89，金币 179，药水 0号 明晰提取物，27 张牌 / 3 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 50 → 76

<a id="s247"></a>
### 步 247 · 第 2 幕 F24 · 战后奖励

HP 76/89，金币 218，药水 0号 明晰提取物，27 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Whetstone、`SkipReward { idx: 0 }` · Chest/Whetstone、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/Whetstone
- **结算** · 遗物 磨刀石 无 → (None, True) · 牌组 − 打击〔费 1，伤害字段 6〕 ×1、− 痛殴〔费 1，伤害字段 4〕 ×1、+ 打击+〔费 1，伤害字段 9〕 ×1、+ 痛殴+〔费 1，伤害字段 6〕 ×1

<a id="s249"></a>
### 步 249 · 第 2 幕 F25 · 商店

HP 76/89，金币 218，药水 0号 明晰提取物，27 张牌 / 5 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 50 | 可买 |  |
| cards/1 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | 24 | 可买 | 特价 |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 50 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 72 | 可买 |  |
| cards/5 | 连射（`Volley`）〔原生费用 -1，伤害字段 10〕 | 90 | 可买 |  |
| cards/6 | 乱战（`MayhemCard`）〔费 2〕 | 165 | 可买 |  |
| relics/0 | 波纹水盆（`RippleBasin`） | 195 | 可买 |  |
| relics/1 | 钢笔尖（`PenNib`） | 199 | 可买 |  |
| relics/2 | 神秘打火机（`MysticLighter`） | 204 | 可买 |  |
| potions/0 | 癫狂之触（`TouchOfInsanity`） | 75 | 可买 |  |
| potions/1 | 缚魂药水（`PotionOfBinding`） | 78 | 可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 26 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 完美打击〔费 2，伤害字段 6〕 · 50 金币、`ShopBuyCard { idx: 1 }` · 熔融之拳〔费 1，伤害字段 10〕 · 24 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 49 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 72 金币、`ShopBuyCard { idx: 5 }` · 连射〔原生费用 -1，伤害字段 10〕 · 90 金币、`ShopBuyCard { idx: 6 }` · 乱战〔费 2〕 · 165 金币、`ShopBuyRelic { idx: 0 }` · 波纹水盆 · 195 金币、`ShopBuyRelic { idx: 1 }` · 钢笔尖 · 199 金币、`ShopBuyRelic { idx: 2 }` · 神秘打火机 · 204 金币、`ShopBuyPotion { idx: 0 }` · 癫狂之触 · 75 金币、`ShopBuyPotion { idx: 1 }` · 缚魂药水 · 78 金币、`ShopBuyPotion { idx: 2 }` · 能力药水 · 52 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 突破〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 14 }` · 怨恨〔费 0，伤害字段 5〕、`ShopRemoveCard { deck_idx: 15 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`ShopRemoveCard { deck_idx: 16 }` · 燃烧+〔费 1〕、`ShopRemoveCard { deck_idx: 17 }` · 心灵震慑〔费 1〕、`ShopRemoveCard { deck_idx: 18 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 19 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 20 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 21 }` · 痛殴+〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 22 }` · 放松+〔费 3，格挡字段 18〕、`ShopRemoveCard { deck_idx: 23 }` · 放松+〔费 3，格挡字段 18〕、`ShopRemoveCard { deck_idx: 24 }` · 跃跃欲试〔费 3，格挡字段 15〕、`ShopRemoveCard { deck_idx: 25 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 26 }` · 突破〔费 1，伤害字段 9〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 0 }` · 波纹水盆 · 195 金币
- **结算** · 金币 218 → 23 · 遗物 波纹水盆 无 → (None, True)

<a id="s250"></a>
### 步 250 · 第 2 幕 F25 · 商店

HP 76/89，金币 23，药水 0号 明晰提取物，27 张牌 / 5 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 50 | 当前不可买 |  |
| cards/1 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | 24 | 当前不可买 | 特价 |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 50 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 72 | 当前不可买 |  |
| cards/5 | 连射（`Volley`）〔原生费用 -1，伤害字段 10〕 | 90 | 当前不可买 |  |
| cards/6 | 乱战（`MayhemCard`）〔费 2〕 | 165 | 当前不可买 |  |
| relics/0 | 波纹水盆（`RippleBasin`） | 999999 | 当前不可买 |  |
| relics/1 | 钢笔尖（`PenNib`） | 199 | 当前不可买 |  |
| relics/2 | 神秘打火机（`MysticLighter`） | 204 | 当前不可买 |  |
| potions/0 | 癫狂之触（`TouchOfInsanity`） | 75 | 当前不可买 |  |
| potions/1 | 缚魂药水（`PotionOfBinding`） | 78 | 当前不可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 52 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s273"></a>
### 步 273 · 第 2 幕 F26 · 战后奖励

HP 55/89，金币 23，药水 无，27 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/LiquidMemories、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/LiquidMemories、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s275"></a>
### 步 275 · 第 2 幕 F26 · 战后奖励

HP 55/89，金币 23，药水 无，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/LiquidMemories、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/LiquidMemories、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/LiquidMemories
- **结算** · 药水 无 → 液态记忆

<a id="s276"></a>
### 步 276 · 第 2 幕 F26 · 战后奖励

HP 55/89，金币 23，药水 0号 液态记忆，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 23 → 31

<a id="s278"></a>
### 步 278 · 第 2 幕 F27 · 营火

HP 55/89，金币 31，药水 0号 液态记忆，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 55 → 81

<a id="s280"></a>
### 步 280 · 第 2 幕 F28 · 事件 `InfestedAutomaton`

HP 81/89，金币 31，药水 0号 液态记忆，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · study · Gain a random Power card、`EventChoice { idx: 1 }` · touch_core · Gain a random 0-cost card、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · study · Gain a random Power card
- **结算** · 牌组 + 惊逃〔费 2〕 ×1

<a id="s282"></a>
### 步 282 · 第 2 幕 F29 · 事件 `ColorfulPhilosophers`

HP 81/89，金币 31，药水 0号 液态记忆，29 张牌 / 5 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · necrobinder · Common, Uncommon and Rare Necrobinder card rewards.、`EventChoice { idx: 1 }` · regent · Common, Uncommon and Rare Regent card rewards.、`EventChoice { idx: 2 }` · fool · Common, Uncommon and Rare Fool card rewards.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · necrobinder · Common, Uncommon and Rare Necrobinder card rewards.
- **结算** · 公开库存相同

<a id="s283"></a>
### 步 283 · 第 2 幕 F29 · 战后奖励

HP 81/89，金币 31，药水 0号 液态记忆，29 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`TakeReward { idx: 1 }` · CardPick、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s285"></a>
### 步 285 · 第 2 幕 F29 · 战后奖励

HP 81/89，金币 31，药水 0号 液态记忆，30 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 1 }` · CardPick、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s287"></a>
### 步 287 · 第 2 幕 F29 · 战后奖励

HP 81/89，金币 31，药水 0号 液态记忆，31 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s290"></a>
### 步 290 · 第 2 幕 F30 · 营火

HP 81/89，金币 31，药水 0号 液态记忆，31 张牌 / 5 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 81 → 89

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (1, 1) 普通战斗（精英 1、营火 4、商店 1、未知 3） · logit 1.7025 / (3, 1) 普通战斗（精英 7、营火 6、商店 2、未知 8） · logit 4.0982 / (4, 1) 普通战斗（精英 7、营火 7、商店 1、未知 9） · logit 1.9519 | (3, 1) |
| 25 | 1 | 1 | [3, 1] | (3, 2) 商店（精英 7、营火 6、商店 2、未知 8） · logit 1.4285 | (3, 2) |
| 29 | 1 | 2 | [3, 2] | (3, 3) 普通战斗（精英 7、营火 6、商店 1、未知 8） · logit -0.9343 | (3, 3) |
| 48 | 1 | 3 | [3, 3] | (4, 4) 普通战斗（精英 7、营火 6、商店 1、未知 8） · logit -0.2301 | (4, 4) |
| 64 | 1 | 4 | [4, 4] | (3, 5) 普通战斗（精英 4、营火 3、商店 1、未知 3） · logit 1.1548 / (5, 5) 未知（精英 6、营火 5、商店 1、未知 8） · logit 3.4601 | (5, 5) |
| 66 | 1 | 5 | [5, 5] | (4, 6) 未知（精英 3、营火 3、商店 1、未知 4） · logit 8.2338 / (6, 6) 精英（精英 6、营火 4、商店 1、未知 5） · logit -5.7880 | (4, 6) |
| 68 | 1 | 6 | [4, 6] | (4, 7) 营火（精英 3、营火 3、商店 1、未知 3） · logit 13.1532 | (4, 7) |
| 70 | 1 | 7 | [4, 7] | (3, 8) 未知（精英 3、营火 2、商店 1、未知 3） · logit 5.4251 | (3, 8) |
| 73 | 1 | 8 | [3, 8] | (3, 9) 宝箱（精英 3、营火 2、商店 1、未知 2） · logit 0.3850 | (3, 9) |
| 75 | 1 | 9 | [3, 9] | (4, 10) 普通战斗（精英 3、营火 2、商店 1、未知 2） · logit -0.2560 | (4, 10) |
| 96 | 1 | 10 | [4, 10] | (3, 11) 未知（精英 1、营火 1、商店 1、未知 2） · logit 1.0825 / (4, 11) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -1.0111 / (5, 11) 普通战斗（精英 2、营火 1、商店 0、未知 0） · logit -2.7563 | (3, 11) |
| 101 | 1 | 11 | [3, 11] | (2, 12) 精英（精英 1、营火 1、商店 1、未知 1） · logit -4.8315 | (2, 12) |
| 127 | 1 | 12 | [2, 12] | (2, 13) 商店（精英 0、营火 1、商店 1、未知 1） · logit 11.5755 | (2, 13) |
| 130 | 1 | 13 | [2, 13] | (2, 14) 未知（精英 0、营火 1、商店 0、未知 1） · logit 10.2459 | (2, 14) |
| 133 | 1 | 14 | [2, 14] | (2, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 5.8490 | (2, 15) |
| 135 | 1 | 15 | [2, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit 0.2794 | (3, 16) |
| 173 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 6、营火 8、商店 1、未知 8） · logit 3.0809 / (1, 1) 普通战斗（精英 6、营火 8、商店 0、未知 8） · logit 0.5541 / (3, 1) 普通战斗（精英 6、营火 8、商店 1、未知 6） · logit -0.1447 / (5, 1) 普通战斗（精英 7、营火 10、商店 1、未知 6） · logit -0.2534 | (0, 1) |
| 190 | 2 | 17 | [0, 1] | (0, 2) 商店（精英 6、营火 8、商店 1、未知 8） · logit 6.6699 | (0, 2) |
| 193 | 2 | 18 | [0, 2] | (0, 3) 未知（精英 6、营火 8、商店 0、未知 8） · logit 5.2679 | (0, 3) |
| 195 | 2 | 19 | [0, 3] | (0, 4) 未知（精英 6、营火 7、商店 0、未知 7） · logit 0.6251 / (1, 4) 普通战斗（精英 6、营火 8、商店 0、未知 6） · logit 0.3176 | (0, 4) |
| 197 | 2 | 20 | [0, 4] | (0, 5) 普通战斗（精英 6、营火 7、商店 0、未知 6） · logit -1.6249 | (0, 5) |
| 217 | 2 | 21 | [0, 5] | (0, 6) 精英（精英 4、营火 5、商店 0、未知 4） · logit -1.4856 / (1, 6) 普通战斗（精英 5、营火 7、商店 0、未知 6） · logit 2.7653 | (1, 6) |
| 244 | 2 | 22 | [1, 6] | (0, 7) 营火（精英 3、营火 5、商店 0、未知 4） · logit 11.8181 / (1, 7) 普通战斗（精英 5、营火 6、商店 0、未知 4） · logit 4.6322 / (2, 7) 未知（精英 5、营火 6、商店 0、未知 5） · logit 9.2859 | (0, 7) |
| 246 | 2 | 23 | [0, 7] | (0, 8) 宝箱（精英 2、营火 4、商店 0、未知 3） · logit 6.4610 / (1, 8) 宝箱（精英 3、营火 4、商店 0、未知 3） · logit 4.9317 | (0, 8) |
| 248 | 2 | 24 | [0, 8] | (0, 9) 未知（精英 2、营火 4、商店 0、未知 3） · logit 1.6766 | (0, 9) |
| 251 | 2 | 25 | [0, 9] | (0, 10) 普通战斗（精英 2、营火 4、商店 0、未知 2） · logit 2.0955 | (0, 10) |
| 277 | 2 | 26 | [0, 10] | (0, 11) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -0.9357 / (1, 11) 营火（精英 2、营火 4、商店 0、未知 2） · logit 15.2087 | (1, 11) |
| 279 | 2 | 27 | [1, 11] | (0, 12) 精英（精英 1、营火 1、商店 0、未知 0） · logit -6.3815 / (2, 12) 未知（精英 1、营火 2、商店 0、未知 2） · logit 3.7990 | (2, 12) |
| 281 | 2 | 28 | [2, 12] | (2, 13) 未知（精英 0、营火 1、商店 0、未知 1） · logit 9.4995 / (3, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -3.8708 | (2, 13) |
| 289 | 2 | 29 | [2, 13] | (2, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 10.0432 | (2, 14) |
| 291 | 2 | 30 | [2, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -3.1575 | (3, 15) |
