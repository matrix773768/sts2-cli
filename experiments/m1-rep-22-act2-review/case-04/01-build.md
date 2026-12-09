# case-04 · 局外构筑结果

自然 seed `4022710085` · 第一幕 通过，F16 · 第二幕 通过，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 灵魂异鱼（`SOUL_FYSH_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 知识恶魔（`KNOWLEDGE_DEMON_BOSS`），从原生步骤 171 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 12/0/2 |
| 1 | 1 | (2, 1) | 弱怪 | 海洋混混（`SEAPUNK_WEAK`） 胜 64 → 59 HP | 64/80 · 99 金 · 无 | 59/80 · 107 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 2 | (2, 2) | 商店 | 无 | 59/80 · 107 金 · 无 | 59/80 · 35 金 · 无 | 13/0/2 → 14/0/2 |
| 1 | 3 | (1, 3) | 弱怪 | 一些噬尸蛞蝓（`CORPSE_SLUGS_WEAK`） 胜 59 → 60 HP | 59/80 · 35 金 · 无 | 60/80 · 43 金 · 异蛇之油 | 14/0/2 → 15/0/2 |
| 1 | 4 | (2, 4) | 事件 `SunkenStatue` | 无 | 60/80 · 43 金 · 异蛇之油 | 53/80 · 145 金 · 异蛇之油 | 15/0/2 → 15/0/2 |
| 1 | 5 | (2, 5) | 事件 `BrainLeech` | 无 | 53/80 · 145 金 · 异蛇之油 | 53/80 · 145 金 · 异蛇之油 | 15/0/2 → 16/0/2 |
| 1 | 6 | (2, 6) | 弱怪 | 蟾蜍蝌蚪（`TOADPOLES_WEAK`） 胜 53 → 57 HP | 53/80 · 145 金 · 异蛇之油 | 57/80 · 152 金 · 复制药水 | 16/0/2 → 17/0/2 |
| 1 | 7 | (2, 7) | 营火 | 无 | 57/80 · 152 金 · 复制药水 | 80/80 · 152 金 · 无 | 17/0/2 → 17/0/2 |
| 1 | 8 | (1, 8) | 精英 | 骇鳗（`TERROR_EEL_ELITE`） 胜 80 → 54 HP | 80/80 · 152 金 · 无 | 54/80 · 184 金 · 幸运补剂 | 17/0/2 → 18/0/3 |
| 1 | 9 | (0, 9) | 无 | 无 | 54/80 · 219 金 · 幸运补剂 | 54/80 · 219 金 · 幸运补剂 | 18/0/3 → 18/0/4 |
| 1 | 10 | (0, 10) | 普通 | 邪恶气体（`LIVING_FOG_NORMAL`） 胜 54 → 58 HP | 54/80 · 219 金 · 幸运补剂 | 58/80 · 226 金 · 无 | 18/0/4 → 19/0/4 |
| 1 | 11 | (0, 11) | 营火 | 无 | 58/80 · 226 金 · 无 | 80/80 · 226 金 · 无 | 19/0/4 → 19/0/4 |
| 1 | 12 | (1, 12) | 普通 | 化石追踪者（`FOSSIL_STALKER_NORMAL`） 胜 80 → 77 HP | 80/80 · 226 金 · 无 | 77/80 · 240 金 · 超巨化药水 | 19/0/4 → 20/0/4 |
| 1 | 13 | (0, 13) | 事件 `SunkenTreasury` | 无 | 77/80 · 240 金 · 超巨化药水 | 77/80 · 294 金 · 超巨化药水 | 20/0/4 → 20/0/4 |
| 1 | 14 | (0, 14) | 商店 | 无 | 77/80 · 294 金 · 超巨化药水 | 77/80 · 14 金 · 超巨化药水 | 20/0/4 → 26/0/5 |
| 1 | 15 | (0, 15) | 营火 | 无 | 77/80 · 14 金 · 超巨化药水 | 80/80 · 14 金 · 超巨化药水 | 26/0/5 → 26/0/5 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 灵魂异鱼（`SOUL_FYSH_BOSS`） 胜 80 → 41 HP | 80/80 · 14 金 · 超巨化药水 | 72/80 · 89 金 · 无 | 26/0/5 → 27/0/5 |
| 2 | 16 | 无 | 无 | 无 | 72/80 · 89 金 · 无 | 72/80 · 89 金 · 无 | 27/0/6 → 27/0/6 |
| 2 | 17 | (1, 1) | 弱怪 | 盛碗虫（`BOWLBUGS_WEAK`） 胜 72 → 75 HP | 72/80 · 89 金 · 无 | 75/80 · 96 金 · 能量药水 | 27/0/6 → 28/0/6 |
| 2 | 18 | (0, 2) | 事件 `FieldOfManSizedHoles` | 无 | 75/80 · 96 金 · 能量药水 | 75/80 · 96 金 · 能量药水 | 28/0/6 → 28/0/6 |
| 2 | 19 | (0, 3) | 弱怪 | 外骨骼虫（`EXOSKELETONS_WEAK`） 胜 75 → 64 HP | 75/80 · 96 金 · 能量药水 | 64/80 · 108 金 · 无 | 28/0/6 → 29/1/6 |
| 2 | 20 | (0, 4) | 商店 | 无 | 64/80 · 108 金 · 无 | 64/80 · 31 金 · 无 | 29/1/6 → 30/1/6 |
| 2 | 21 | (0, 5) | 普通 | 盛碗虫群（`BOWLBUGS_NORMAL`） 胜 64 → 51 HP | 64/80 · 31 金 · 无 | 51/80 · 44 金 · 无 | 30/1/6 → 31/1/6 |
| 2 | 22 | (0, 6) | 普通 | 棘刺蟾蜍（`SPINY_TOAD_NORMAL`） 胜 51 → 18 HP | 51/80 · 44 金 · 无 | 18/80 · 59 金 · 无 | 31/1/6 → 32/1/6 |
| 2 | 23 | (0, 7) | 无 | 无 | 18/80 · 91 金 · 无 | 18/80 · 91 金 · 无 | 32/1/6 → 32/1/7 |
| 2 | 24 | (0, 8) | 无 | 无 | 18/80 · 122 金 · 无 | 18/80 · 122 金 · 无 | 32/1/7 → 32/1/8 |
| 2 | 25 | (0, 9) | 营火 | 无 | 18/80 · 122 金 · 无 | 42/80 · 122 金 · 无 | 32/1/8 → 32/1/8 |
| 2 | 26 | (1, 10) | 事件 `SpiritGrafter` | 无 | 42/80 · 122 金 · 无 | 67/80 · 122 金 · 无 | 32/1/8 → 33/1/8 |
| 2 | 27 | (2, 11) | 营火 | 无 | 67/80 · 122 金 · 无 | 80/80 · 122 金 · 无 | 33/1/8 → 33/1/8 |
| 2 | 28 | (2, 12) | 商店 | 无 | 80/80 · 122 金 · 无 | 80/80 · 19 金 · 虚弱药水 | 33/1/8 → 34/1/8 |
| 2 | 29 | (1, 13) | 事件 `RoomFullOfCheese` | 无 | 80/80 · 19 金 · 虚弱药水 | 80/80 · 19 金 · 虚弱药水 | 34/1/8 → 36/1/8 |
| 2 | 30 | (0, 14) | 营火 | 无 | 80/80 · 19 金 · 虚弱药水 | 80/80 · 19 金 · 虚弱药水 | 36/1/8 → 36/2/8 |
| 2 | 31 | (3, 15) | Boss | 知识恶魔（`KNOWLEDGE_DEMON_BOSS`） 胜 80 → 31 HP | 80/80 · 19 金 · 虚弱药水 | 31/80 · 19 金 · 无 | 36/2/8 → 36/2/8 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 14，药水 0号 超巨化药水，26 张牌 / 0 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、恶魔形态（`DemonFormCard`）〔费 3〕、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 41/80，金币 14，药水 无，26 张牌 / 0 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、恶魔形态（`DemonFormCard`）〔费 3〕、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 72/80，金币 89，药水 无，27 张牌 / 0 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、恶魔形态（`DemonFormCard`）〔费 3〕 ×2、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 0〕、营养汤〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 18/80，金币 91，药水 无，32 张牌 / 1 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、恶魔形态（`DemonFormCard`）〔费 3〕 ×2、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕 ×2、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 PerfectFit=1，伤害字段 10〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、战斗专注（`BattleTrance`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 0〕、营养汤〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 80/80，金币 19，药水 0号 虚弱药水，36 张牌 / 2 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 0，附魔 TezcatarasEmber=1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、恶魔形态（`DemonFormCard`）〔费 3〕 ×2、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕 ×2、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 PerfectFit=1，伤害字段 10〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、战斗专注（`BattleTrance`）〔费 0〕、羽化（`Metamorphosis`）〔费 2〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，伤害字段 6〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 0〕、营养汤〔计数 0〕、转经轮〔计数 —〕、钢笔尖〔计数 —〕

### 真实终止库存

第 2 幕 F31，HP 31/80，金币 19，药水 无，36 张牌 / 2 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 0，附魔 TezcatarasEmber=1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、惊逃（`StampedeCard`）〔费 2〕 ×2、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、恶魔形态（`DemonFormCard`）〔费 3〕 ×2、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、欺凌（`Bully`）〔费 0，伤害字段 4〕 ×2、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、怨恨（`Spite`）〔费 0，伤害字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 PerfectFit=1，伤害字段 10〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、战斗专注（`BattleTrance`）〔费 0〕、羽化（`Metamorphosis`）〔费 2〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，伤害字段 6〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、金刚杵〔计数 0〕、棋子〔计数 0〕、星系仪〔计数 0〕、营养汤〔计数 0〕、转经轮〔计数 0〕、钢笔尖〔计数 1〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s21"></a>
### 卡奖 · 步 21 · 第 1 幕 F1

HP 59/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.529298 | 未选 |
| 1 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.450867 | 未选 |
| 2 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.674579 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.489434 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s42"></a>
### 卡奖 · 步 42 · 第 1 幕 F3

HP 60/80，金币 35，药水 0号 异蛇之油，14 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 惊逃（`StampedeCard`）〔费 2〕 | [惊逃](../cards.md#card-stampedecard) · Stampede (Uncommon, 2 energy, Power). | 合法 | 0.807840 | 实际选择 |
| 1 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.731151 | 未选 |
| 2 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.663436 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.700999 | 未选 |

**实际结算** · 牌组 + 惊逃〔费 2〕 ×1。

<a id="s48"></a>
### 卡奖 · 步 48 · 第 1 幕 F5

HP 53/80，金币 145，药水 0号 异蛇之油，15 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | — | 未选 |
| 1 | 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 | [无情猛攻](../cards.md#card-unrelenting) · 攻击单个敌人，使下一张攻击免费。 | 合法 | — | 实际选择 |
| 2 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | — | 未选 |
| 3 | 杂耍（`JugglingCard`）〔费 1〕 | [杂耍](../cards.md#card-jugglingcard) · Juggling (Uncommon, 1 energy, Power). | 合法 | — | 未选 |
| 4 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | — | 未选 |

**实际结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1。

**REP-5 回退 logits** · 0号 3.4990、1号 5.0210、2号 2.5425、3号 -0.0322、4号 4.7630、5号 -6.6803。

<a id="s63"></a>
### 卡奖 · 步 63 · 第 1 幕 F6

HP 57/80，金币 145，药水 0号 复制药水，16 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.850172 | 未选 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.892868 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.903099 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.884554 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s87"></a>
### 卡奖 · 步 87 · 第 1 幕 F8

HP 54/80，金币 152，药水 无，17 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 恶魔形态（`DemonFormCard`）〔费 3〕 | [恶魔形态](../cards.md#card-demonformcard) · Demon Form (Rare, 3 energy, Power). +2 Strength each turn. | 合法 | 0.965743 | 实际选择 |
| 1 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.935502 | 未选 |
| 2 | 放血（`Bloodletting`）〔费 0〕 | [放血](../cards.md#card-bloodletting) · Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy. | 合法 | 0.937388 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.947659 | 未选 |

**实际结算** · 牌组 + 恶魔形态〔费 3〕 ×1。

<a id="s105"></a>
### 卡奖 · 步 105 · 第 1 幕 F10

HP 58/80，金币 219，药水 无，18 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳、恶魔形态

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.977386 | 未选 |
| 1 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.982004 | 未选 |
| 2 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.983250 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.981465 | 未选 |

**实际结算** · 牌组 + 闪电霹雳〔费 1，伤害字段 4〕 ×1。

<a id="s120"></a>
### 卡奖 · 步 120 · 第 1 幕 F12

HP 77/80，金币 226，药水 0号 超巨化药水，19 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳、恶魔形态、闪电霹雳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 燃烧契约（`BurningPact`）〔费 1〕 | [燃烧契约](../cards.md#card-burningpact) | 合法 | 0.986598 | 未选 |
| 1 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | [欺凌](../cards.md#card-bully) · 攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。 | 合法 | 0.991343 | 实际选择 |
| 2 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.988563 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.988954 | 未选 |

**实际结算** · 牌组 + 欺凌〔费 0，伤害字段 4〕 ×1。

<a id="s127"></a>
### 卡奖 · 步 127 · 第 1 幕 F14

HP 77/80，金币 65，药水 0号 超巨化药水，20 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳、恶魔形态、闪电霹雳、欺凌

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.992961 | 未选 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.995575 | 实际选择 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.994814 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.994567 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="s129"></a>
### 卡奖 · 步 129 · 第 1 幕 F14

HP 77/80，金币 65，药水 0号 超巨化药水，21 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳、恶魔形态、闪电霹雳、欺凌、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 怨恨（`Spite`）〔费 0，伤害字段 5〕 | [怨恨](../cards.md#card-spite) · Spite (Uncommon, 0 energy, Attack, AnyEnemy). | 合法 | 0.996667 | 实际选择 |
| 1 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.995687 | 未选 |
| 2 | 拆卸（`Dismantle`）〔费 1，伤害字段 8〕 | [拆卸](../cards.md#card-dismantle) | 合法 | 0.996623 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.995575 | 未选 |

**实际结算** · 牌组 + 怨恨〔费 0，伤害字段 5〕 ×1。

<a id="s131"></a>
### 卡奖 · 步 131 · 第 1 幕 F14

HP 77/80，金币 65，药水 0号 超巨化药水，22 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳、恶魔形态、闪电霹雳、欺凌、飞剑回旋镖、怨恨

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.996351 | 未选 |
| 1 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.997148 | 实际选择 |
| 2 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.995632 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.996667 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s133"></a>
### 卡奖 · 步 133 · 第 1 幕 F14

HP 77/80，金币 65，药水 0号 超巨化药水，23 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳 ×2、恶魔形态、闪电霹雳、欺凌、飞剑回旋镖、怨恨

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.996381 | 未选 |
| 1 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.997056 | 未选 |
| 2 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.997258 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.997148 | 未选 |

**实际结算** · 牌组 + 暴走〔费 1，伤害字段 10〕 ×1。

<a id="s135"></a>
### 卡奖 · 步 135 · 第 1 幕 F14

HP 77/80，金币 65，药水 0号 超巨化药水，24 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃、无情猛攻、熔融之拳 ×2、恶魔形态、闪电霹雳、欺凌、飞剑回旋镖、怨恨、暴走

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 惊逃（`StampedeCard`）〔费 2〕 | [惊逃](../cards.md#card-stampedecard) · Stampede (Uncommon, 2 energy, Power). | 合法 | 0.997519 | 实际选择 |
| 1 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.996896 | 未选 |
| 2 | 狱火（`InfernoCard`）〔费 1〕 | [狱火](../cards.md#card-infernocard) · Inferno (Uncommon, 1 energy, Power). Apply Inferno(6) to the player and bump the power's per-instance `counter` (== `self_damage` accumulator) by 1. Pin: ` | 合法 | 0.997473 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.997258 | 未选 |

**实际结算** · 牌组 + 惊逃〔费 2〕 ×1。

<a id="s168"></a>
### 卡奖 · 步 168 · 第 1 幕 F16

HP 41/80，金币 14，药水 无，26 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃 ×2、无情猛攻、熔融之拳 ×2、恶魔形态、闪电霹雳、欺凌、飞剑回旋镖、怨恨、暴走、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 好勇斗狠（`AggressionCard`）〔费 1〕 | [好勇斗狠](../cards.md#card-aggressioncard) · Aggression (Rare, 1 energy, Power). | 合法 | 0.959419 | 未选 |
| 1 | 恶魔形态（`DemonFormCard`）〔费 3〕 | [恶魔形态](../cards.md#card-demonformcard) · Demon Form (Rare, 3 energy, Power). +2 Strength each turn. | 合法 | 0.966446 | 实际选择 |
| 2 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | [地狱狂徒](../cards.md#card-hellraisercard) · Hellraiser (Rare, 2 energy, Power). | 合法 | 0.957703 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.958039 | 未选 |

**实际结算** · 牌组 + 恶魔形态〔费 3〕 ×1。

<a id="s184"></a>
### 卡奖 · 步 184 · 第 2 幕 F17

HP 75/80，金币 89，药水 无，27 张牌 / 0 张已升级，6 件遗物。

**选前牌组** · 打击〔附魔 TezcatarasEmber=1〕 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃 ×2、无情猛攻、熔融之拳 ×2、恶魔形态 ×2、闪电霹雳、欺凌、飞剑回旋镖、怨恨、暴走、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.994858 | 未选 |
| 1 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.995337 | 实际选择 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.994776 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.994903 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

<a id="s209"></a>
### 卡奖 · 步 209 · 第 2 幕 F19

HP 64/80，金币 96，药水 无，28 张牌 / 0 张已升级，6 件遗物。

**选前牌组** · 打击〔附魔 TezcatarasEmber=1〕 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃 ×2、无情猛攻、熔融之拳、恶魔形态 ×2、闪电霹雳、欺凌、飞剑回旋镖、怨恨、熔融之拳〔附魔 PerfectFit=1〕、暴走、铁斩波、双重打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）+〔费 1，伤害字段 12〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.994044 | 未选 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.994794 | 实际选择 |
| 2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.992153 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.993364 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖+〔费 1，伤害字段 3〕 ×1。

<a id="s229"></a>
### 卡奖 · 步 229 · 第 2 幕 F21

HP 51/80，金币 31，药水 无，30 张牌 / 1 张已升级，6 件遗物。

**选前牌组** · 打击〔附魔 TezcatarasEmber=1〕 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃 ×2、无情猛攻、熔融之拳、恶魔形态 ×2、闪电霹雳、欺凌、飞剑回旋镖、怨恨、熔融之拳〔附魔 PerfectFit=1〕、暴走、铁斩波、双重打击、飞剑回旋镖+、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.978725 | 未选 |
| 1 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.983190 | 未选 |
| 2 | 战斗专注（`BattleTrance`）〔费 0〕 | [战斗专注](../cards.md#card-battletrance) · Battle Trance (Uncommon, 0 energy, Self). Draw 3. Apply `NoDraw` (preventing further draws this turn). | 合法 | 0.983512 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.981187 | 未选 |

**实际结算** · 牌组 + 战斗专注〔费 0〕 ×1。

<a id="s243"></a>
### 卡奖 · 步 243 · 第 2 幕 F22

HP 18/80，金币 44，药水 无，31 张牌 / 1 张已升级，6 件遗物。

**选前牌组** · 打击〔附魔 TezcatarasEmber=1〕 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒、与我一战！ ×2、惊逃 ×2、无情猛攻、熔融之拳、恶魔形态 ×2、闪电霹雳、欺凌、飞剑回旋镖、怨恨、熔融之拳〔附魔 PerfectFit=1〕、暴走、铁斩波、双重打击、飞剑回旋镖+、御血术、战斗专注

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | [欺凌](../cards.md#card-bully) · 攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。 | 合法 | 0.871633 | 实际选择 |
| 1 | 契约终结（`PactsEnd`）〔费 0，伤害字段 18〕 | [契约终结](../cards.md#card-pactsend) · Pacts End (Rare, 0 energy, `AllEnemies` 17 damage). | 合法 | 0.843290 | 未选 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.859862 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.862718 | 未选 |

**实际结算** · 牌组 + 欺凌〔费 0，伤害字段 4〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1

<a id="s20"></a>
### 步 20 · 第 1 幕 F1 · 战后奖励

HP 59/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s22"></a>
### 步 22 · 第 1 幕 F1 · 战后奖励

HP 59/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 99 → 107

<a id="s24"></a>
### 步 24 · 第 1 幕 F2 · 商店

HP 59/80，金币 107，药水 无，13 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | 36 | 可买 | 特价 |
| cards/1 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | 72 | 可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 52 | 可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 78 | 可买 |  |
| cards/5 | 发现（`Discovery`）〔费 1〕 | 88 | 可买 |  |
| cards/6 | 大奖（`Jackpot`）〔费 3，伤害字段 25〕 | 167 | 当前不可买 |  |
| relics/0 | 战纹涂料（`WarPaint`） | 175 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 149 | 当前不可买 |  |
| relics/2 | 李家华夫饼（`LeesWaffle`） | 213 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 52 | 可买 |  |
| potions/1 | 赌徒特酿（`GamblersBrew`） | 76 | 可买 |  |
| potions/2 | 缚魂药水（`PotionOfBinding`） | 77 | 可买 |  |
| 删牌 | 当前可删对象 12 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 暴走〔费 1，伤害字段 10〕 · 36 金币、`ShopBuyCard { idx: 1 }` · 与我一战！〔费 2，伤害字段 5〕 · 72 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 52 金币、`ShopBuyCard { idx: 3 }` · 武装〔费 1，格挡字段 5〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 发现〔费 1〕 · 88 金币、`ShopBuyPotion { idx: 0 }` · 能量药水 · 52 金币、`ShopBuyPotion { idx: 1 }` · 赌徒特酿 · 76 金币、`ShopBuyPotion { idx: 2 }` · 缚魂药水 · 77 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 与我一战！〔费 2，伤害字段 5〕 · 72 金币
- **结算** · 金币 107 → 35 · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1

<a id="s25"></a>
### 步 25 · 第 1 幕 F2 · 商店

HP 59/80，金币 35，药水 无，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | 36 | 当前不可买 | 特价 |
| cards/1 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | 999999 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/3 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 发现（`Discovery`）〔费 1〕 | 88 | 当前不可买 |  |
| cards/6 | 大奖（`Jackpot`）〔费 3，伤害字段 25〕 | 167 | 当前不可买 |  |
| relics/0 | 战纹涂料（`WarPaint`） | 175 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 149 | 当前不可买 |  |
| relics/2 | 李家华夫饼（`LeesWaffle`） | 213 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 52 | 当前不可买 |  |
| potions/1 | 赌徒特酿（`GamblersBrew`） | 76 | 当前不可买 |  |
| potions/2 | 缚魂药水（`PotionOfBinding`） | 77 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s40"></a>
### 步 40 · 第 1 幕 F3 · 战后奖励

HP 60/80，金币 35，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/SneckoOil、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/SneckoOil、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/SneckoOil
- **结算** · 药水 无 → 异蛇之油

<a id="s41"></a>
### 步 41 · 第 1 幕 F3 · 战后奖励

HP 60/80，金币 35，药水 0号 异蛇之油，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s43"></a>
### 步 43 · 第 1 幕 F3 · 战后奖励

HP 60/80，金币 35，药水 0号 异蛇之油，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 35 → 43

<a id="s45"></a>
### 步 45 · 第 1 幕 F4 · 事件 `SunkenStatue`

HP 60/80，金币 43，药水 0号 异蛇之油，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · grab_sword · Gain Sword of Stone relic.、`EventChoice { idx: 1 }` · dive · Gain ~111 gold, take 7 damage.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · dive · Gain ~111 gold, take 7 damage.
- **结算** · HP 60 → 53 · 金币 43 → 145

<a id="s47"></a>
### 步 47 · 第 1 幕 F5 · 事件 `BrainLeech`

HP 53/80，金币 145，药水 0号 异蛇之油，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.、`EventChoice { idx: 1 }` · rip · Take 5 damage, gain a colorless card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · share_knowledge · Pick 1 of 5 character cards to gain.
- **结算** · 公开库存相同

<a id="s61"></a>
### 步 61 · 第 1 幕 F6 · 战后奖励

HP 57/80，金币 145，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/Duplicator、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/Duplicator、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/Duplicator
- **结算** · 药水 无 → 复制药水

<a id="s62"></a>
### 步 62 · 第 1 幕 F6 · 战后奖励

HP 57/80，金币 145，药水 0号 复制药水，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s64"></a>
### 步 64 · 第 1 幕 F6 · 战后奖励

HP 57/80，金币 145，药水 0号 复制药水，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 145 → 152

<a id="s66"></a>
### 步 66 · 第 1 幕 F7 · 营火

HP 57/80，金币 152，药水 0号 复制药水，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 57 → 80

<a id="s86"></a>
### 步 86 · 第 1 幕 F8 · 战后奖励

HP 54/80，金币 152，药水 无，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/LuckyTonic、`TakeReward { idx: 2 }` · Relic/Vajra、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/LuckyTonic、`SkipReward { idx: 2 }` · Relic/Vajra、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s88"></a>
### 步 88 · 第 1 幕 F8 · 战后奖励

HP 54/80，金币 152，药水 无，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/LuckyTonic、`TakeReward { idx: 2 }` · Relic/Vajra、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/LuckyTonic、`SkipReward { idx: 2 }` · Relic/Vajra、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/LuckyTonic
- **结算** · 药水 无 → 幸运补剂

<a id="s89"></a>
### 步 89 · 第 1 幕 F8 · 战后奖励

HP 54/80，金币 152，药水 0号 幸运补剂，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 2 }` · Relic/Vajra、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 2 }` · Relic/Vajra、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · Relic/Vajra
- **结算** · 遗物 金刚杵 无 → (None, True)

<a id="s90"></a>
### 步 90 · 第 1 幕 F8 · 战后奖励

HP 54/80，金币 152，药水 0号 幸运补剂，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`SkipReward { idx: 0 }` · Gold/32、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/32
- **结算** · 金币 152 → 184

<a id="s92"></a>
### 步 92 · 第 1 幕 F9 · 战后奖励

HP 54/80，金币 219，药水 0号 幸运补剂，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/GamePiece、`SkipReward { idx: 0 }` · Chest/GamePiece、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/GamePiece
- **结算** · 遗物 棋子 无 → (None, True)

<a id="s104"></a>
### 步 104 · 第 1 幕 F10 · 战后奖励

HP 58/80，金币 219，药水 无，18 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s106"></a>
### 步 106 · 第 1 幕 F10 · 战后奖励

HP 58/80，金币 219，药水 无，19 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 219 → 226

<a id="s108"></a>
### 步 108 · 第 1 幕 F11 · 营火

HP 58/80，金币 226，药水 无，19 张牌 / 0 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 58 → 80

<a id="s118"></a>
### 步 118 · 第 1 幕 F12 · 战后奖励

HP 77/80，金币 226，药水 无，19 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/GigantificationPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/GigantificationPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/GigantificationPotion
- **结算** · 药水 无 → 超巨化药水

<a id="s119"></a>
### 步 119 · 第 1 幕 F12 · 战后奖励

HP 77/80，金币 226，药水 0号 超巨化药水，19 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s121"></a>
### 步 121 · 第 1 幕 F12 · 战后奖励

HP 77/80，金币 226，药水 0号 超巨化药水，20 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 226 → 240

<a id="s123"></a>
### 步 123 · 第 1 幕 F13 · 事件 `SunkenTreasury`

HP 77/80，金币 240，药水 0号 超巨化药水，20 张牌 / 0 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · first_chest · Gain 54 gold.、`EventChoice { idx: 1 }` · second_chest · Gain 317 gold + Greed curse.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · first_chest · Gain 54 gold.
- **结算** · 金币 240 → 294

<a id="s125"></a>
### 步 125 · 第 1 幕 F14 · 商店

HP 77/80，金币 294，药水 0号 超巨化药水，20 张牌 / 0 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 51 | 可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 25 | 可买 | 特价 |
| cards/2 | 狂怒（`RageCard`）〔费 0〕 | 77 | 可买 |  |
| cards/3 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | 73 | 可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 74 | 可买 |  |
| cards/5 | 闪亮登场（`DramaticEntrance`）〔费 0，伤害字段 11〕 | 87 | 可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 174 | 可买 |  |
| relics/0 | 律动残余（`BeatingRemnant`） | 255 | 可买 |  |
| relics/1 | 地精之角（`GremlinHorn`） | 222 | 可买 |  |
| relics/2 | 星系仪（`Orrery`） | 229 | 可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 可买 |  |
| potions/1 | 铁心药水（`HeartOfIron`） | 75 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 19 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 51 金币、`ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 25 金币、`ShopBuyCard { idx: 2 }` · 狂怒〔费 0〕 · 77 金币、`ShopBuyCard { idx: 3 }` · 被遗忘的仪式〔费 1〕 · 73 金币、`ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 74 金币、`ShopBuyCard { idx: 5 }` · 闪亮登场〔费 0，伤害字段 11〕 · 87 金币、`ShopBuyCard { idx: 6 }` · 秘密技法〔费 0〕 · 174 金币、`ShopBuyRelic { idx: 0 }` · 律动残余 · 255 金币、`ShopBuyRelic { idx: 1 }` · 地精之角 · 222 金币、`ShopBuyRelic { idx: 2 }` · 星系仪 · 229 金币、`ShopBuyPotion { idx: 0 }` · 速度药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 铁心药水 · 75 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 49 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 13 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 14 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 15 }` · 无情猛攻〔费 2，伤害字段 14〕、`ShopRemoveCard { deck_idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 17 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 18 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 19 }` · 欺凌〔费 0，伤害字段 4〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 2 }` · 星系仪 · 229 金币
- **结算** · 金币 294 → 65 · 遗物 星系仪 无 → (None, True)

<a id="s126"></a>
### 步 126 · 第 1 幕 F14 · 战后奖励

HP 77/80，金币 65，药水 0号 超巨化药水，20 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`TakeReward { idx: 1 }` · CardPick、`TakeReward { idx: 2 }` · CardPick、`TakeReward { idx: 3 }` · CardPick、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`SkipReward { idx: 3 }` · CardPick、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s128"></a>
### 步 128 · 第 1 幕 F14 · 战后奖励

HP 77/80，金币 65，药水 0号 超巨化药水，21 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`TakeReward { idx: 1 }` · CardPick、`TakeReward { idx: 2 }` · CardPick、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s130"></a>
### 步 130 · 第 1 幕 F14 · 战后奖励

HP 77/80，金币 65，药水 0号 超巨化药水，22 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 1 }` · CardPick、`TakeReward { idx: 2 }` · CardPick、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s132"></a>
### 步 132 · 第 1 幕 F14 · 战后奖励

HP 77/80，金币 65，药水 0号 超巨化药水，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 2 }` · CardPick、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 2 }` · CardPick、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s134"></a>
### 步 134 · 第 1 幕 F14 · 战后奖励

HP 77/80，金币 65，药水 0号 超巨化药水，24 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 4 }` · CardPick
- **结算** · 公开库存相同

<a id="s136"></a>
### 步 136 · 第 1 幕 F14 · 商店

HP 77/80，金币 65，药水 0号 超巨化药水，25 张牌 / 0 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 51 | 可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 25 | 可买 | 特价 |
| cards/2 | 狂怒（`RageCard`）〔费 0〕 | 77 | 当前不可买 |  |
| cards/3 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | 73 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 74 | 当前不可买 |  |
| cards/5 | 闪亮登场（`DramaticEntrance`）〔费 0，伤害字段 11〕 | 87 | 当前不可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 174 | 当前不可买 |  |
| relics/0 | 律动残余（`BeatingRemnant`） | 255 | 当前不可买 |  |
| relics/1 | 地精之角（`GremlinHorn`） | 222 | 当前不可买 |  |
| relics/2 | 星系仪（`Orrery`） | 999999 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 可买 |  |
| potions/1 | 铁心药水（`HeartOfIron`） | 75 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 51 金币、`ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 25 金币、`ShopBuyPotion { idx: 0 }` · 速度药水 · 51 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 49 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 51 金币
- **结算** · 金币 65 → 14 · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1

<a id="s137"></a>
### 步 137 · 第 1 幕 F14 · 商店

HP 77/80，金币 14，药水 0号 超巨化药水，26 张牌 / 0 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 999999 | 当前不可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 25 | 当前不可买 | 特价 |
| cards/2 | 狂怒（`RageCard`）〔费 0〕 | 77 | 当前不可买 |  |
| cards/3 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | 73 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 74 | 当前不可买 |  |
| cards/5 | 闪亮登场（`DramaticEntrance`）〔费 0，伤害字段 11〕 | 87 | 当前不可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 174 | 当前不可买 |  |
| relics/0 | 律动残余（`BeatingRemnant`） | 255 | 当前不可买 |  |
| relics/1 | 地精之角（`GremlinHorn`） | 222 | 当前不可买 |  |
| relics/2 | 星系仪（`Orrery`） | 999999 | 当前不可买 |  |
| potions/0 | 速度药水（`SpeedPotion`） | 51 | 当前不可买 |  |
| potions/1 | 铁心药水（`HeartOfIron`） | 75 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s139"></a>
### 步 139 · 第 1 幕 F15 · 营火

HP 77/80，金币 14，药水 0号 超巨化药水，26 张牌 / 0 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 77 → 80

<a id="s167"></a>
### 步 167 · 第 1 幕 F16 · 战后奖励

HP 41/80，金币 14，药水 无，26 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s169"></a>
### 步 169 · 第 1 幕 F16 · 战后奖励

HP 41/80，金币 14，药水 无，27 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 41 → 72 · 金币 14 → 89

<a id="s170"></a>
### 步 170 · 第 1 幕 F16 · Boss 奖励

HP 72/80，金币 89，药水 无，27 张牌 / 0 张已升级，5 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 营养汤、`PickBossRelic { idx: 1 }` · 烘焙手套、`PickBossRelic { idx: 2 }` · 黄金印
- **实际** · `PickBossRelic { idx: 0 }` · 营养汤
- **结算** · 遗物 营养汤 无 → (None, True) · 牌组 − 打击〔费 1，伤害字段 6〕 ×5、+ 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×5

<a id="s183"></a>
### 步 183 · 第 2 幕 F17 · 战后奖励

HP 75/80，金币 89，药水 无，27 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/EnergyPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/EnergyPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s185"></a>
### 步 185 · 第 2 幕 F17 · 战后奖励

HP 75/80，金币 89，药水 无，28 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/EnergyPotion、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/EnergyPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/EnergyPotion
- **结算** · 药水 无 → 能量药水

<a id="s186"></a>
### 步 186 · 第 2 幕 F17 · 战后奖励

HP 75/80，金币 89，药水 0号 能量药水，28 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 89 → 96

<a id="s188"></a>
### 步 188 · 第 2 幕 F18 · 事件 `FieldOfManSizedHoles`

HP 75/80，金币 96，药水 0号 能量药水，28 张牌 / 0 张已升级，6 件遗物。

- **可选** · `EventChoice { idx: 0 }` · resist · Remove 2 cards, gain Normality curse.、`EventChoice { idx: 1 }` · enter · Enchant a card with Perfect Fit.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · enter · Enchant a card with Perfect Fit.
- **结算** · 公开库存相同

<a id="s189"></a>
### 步 189 · 第 2 幕 F18 · 地图

HP 75/80，金币 96，药水 0号 能量药水，28 张牌 / 0 张已升级，6 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`EnchantDeckCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`EnchantDeckCard { idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`EnchantDeckCard { idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`EnchantDeckCard { idx: 13 }` · 与我一战！〔费 2，伤害字段 5〕、`EnchantDeckCard { idx: 14 }` · 惊逃〔费 2〕、`EnchantDeckCard { idx: 15 }` · 无情猛攻〔费 2，伤害字段 14〕、`EnchantDeckCard { idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕、`EnchantDeckCard { idx: 17 }` · 恶魔形态〔费 3〕、`EnchantDeckCard { idx: 18 }` · 闪电霹雳〔费 1，伤害字段 4〕、`EnchantDeckCard { idx: 19 }` · 欺凌〔费 0，伤害字段 4〕、`EnchantDeckCard { idx: 20 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`EnchantDeckCard { idx: 21 }` · 怨恨〔费 0，伤害字段 5〕
- **实际** · `EnchantDeckCard { idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1、+ 熔融之拳〔费 1，附魔 PerfectFit=1，伤害字段 10〕 ×1

<a id="s208"></a>
### 步 208 · 第 2 幕 F19 · 战后奖励

HP 64/80，金币 96，药水 无，28 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s210"></a>
### 步 210 · 第 2 幕 F19 · 战后奖励

HP 64/80，金币 96，药水 无，29 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 96 → 108

<a id="s212"></a>
### 步 212 · 第 2 幕 F20 · 商店

HP 64/80，金币 108，药水 无，29 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | 49 | 可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 77 | 可买 |  |
| cards/2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 51 | 可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 25 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 73 | 可买 |  |
| cards/5 | 心神不宁（`Restlessness`）〔费 0〕 | 84 | 可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 167 | 当前不可买 |  |
| relics/0 | 节日拉炮（`FestivePopper`） | 199 | 当前不可买 |  |
| relics/1 | 船夹板（`HornCleat`） | 238 | 当前不可买 |  |
| relics/2 | 燃烧木棍（`BurningSticks`） | 188 | 当前不可买 |  |
| potions/0 | 流动铜液（`LiquidBronze`） | 75 | 可买 |  |
| potions/1 | 熔炉的祝福（`BlessingOfTheForge`） | 73 | 可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 23 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 双重打击〔费 1，伤害字段 5〕 · 49 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 77 金币、`ShopBuyCard { idx: 2 }` · 耸肩无视〔费 1，格挡字段 8〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 战栗〔费 1〕 · 25 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 73 金币、`ShopBuyCard { idx: 5 }` · 心神不宁〔费 0〕 · 84 金币、`ShopBuyPotion { idx: 0 }` · 流动铜液 · 75 金币、`ShopBuyPotion { idx: 1 }` · 熔炉的祝福 · 73 金币、`ShopBuyPotion { idx: 2 }` · 能力药水 · 49 金币、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 13 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 14 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 15 }` · 无情猛攻〔费 2，伤害字段 14〕、`ShopRemoveCard { deck_idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 17 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 18 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 19 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 20 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`ShopRemoveCard { deck_idx: 21 }` · 怨恨〔费 0，伤害字段 5〕、`ShopRemoveCard { deck_idx: 22 }` · 熔融之拳〔费 1，附魔 PerfectFit=1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 23 }` · 暴走〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 24 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 25 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`ShopRemoveCard { deck_idx: 26 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 27 }` · 双重打击〔费 1，伤害字段 5〕、`ShopRemoveCard { deck_idx: 28 }` · 飞剑回旋镖+〔费 1，伤害字段 3〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 77 金币
- **结算** · 金币 108 → 31 · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s213"></a>
### 步 213 · 第 2 幕 F20 · 商店

HP 64/80，金币 31，药水 无，30 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | 49 | 当前不可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 |  |
| cards/2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 51 | 当前不可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 25 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 73 | 当前不可买 |  |
| cards/5 | 心神不宁（`Restlessness`）〔费 0〕 | 84 | 当前不可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 167 | 当前不可买 |  |
| relics/0 | 节日拉炮（`FestivePopper`） | 199 | 当前不可买 |  |
| relics/1 | 船夹板（`HornCleat`） | 238 | 当前不可买 |  |
| relics/2 | 燃烧木棍（`BurningSticks`） | 188 | 当前不可买 |  |
| potions/0 | 流动铜液（`LiquidBronze`） | 75 | 当前不可买 |  |
| potions/1 | 熔炉的祝福（`BlessingOfTheForge`） | 73 | 当前不可买 |  |
| potions/2 | 能力药水（`PowerPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 3 }` · 战栗〔费 1〕 · 25 金币、`LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s228"></a>
### 步 228 · 第 2 幕 F21 · 战后奖励

HP 51/80，金币 31，药水 无，30 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s230"></a>
### 步 230 · 第 2 幕 F21 · 战后奖励

HP 51/80，金币 31，药水 无，31 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 31 → 44

<a id="s242"></a>
### 步 242 · 第 2 幕 F22 · 战后奖励

HP 18/80，金币 44，药水 无，31 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s244"></a>
### 步 244 · 第 2 幕 F22 · 战后奖励

HP 18/80，金币 44，药水 无，32 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 44 → 59

<a id="s246"></a>
### 步 246 · 第 2 幕 F23 · 战后奖励

HP 18/80，金币 91，药水 无，32 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/PrayerWheel、`SkipReward { idx: 0 }` · Chest/PrayerWheel、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/PrayerWheel
- **结算** · 遗物 转经轮 无 → (None, True)

<a id="s248"></a>
### 步 248 · 第 2 幕 F24 · 战后奖励

HP 18/80，金币 122，药水 无，32 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/PenNib、`SkipReward { idx: 0 }` · Chest/PenNib、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/PenNib
- **结算** · 遗物 钢笔尖 无 → (None, True)

<a id="s250"></a>
### 步 250 · 第 2 幕 F25 · 营火

HP 18/80，金币 122，药水 无，32 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 18 → 42

<a id="s252"></a>
### 步 252 · 第 2 幕 F26 · 事件 `SpiritGrafter`

HP 42/80，金币 122，药水 无，32 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · let_it_in · Heal 25 HP, gain Metamorphosis card.、`EventChoice { idx: 1 }` · rejection · Remove 1 card, take 9 damage.
- **实际** · `EventChoice { idx: 0 }` · let_it_in · Heal 25 HP, gain Metamorphosis card.
- **结算** · HP 42 → 67 · 牌组 + 羽化〔费 2〕 ×1

<a id="s254"></a>
### 步 254 · 第 2 幕 F27 · 营火

HP 67/80，金币 122，药水 无，33 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 67 → 80

<a id="s256"></a>
### 步 256 · 第 2 幕 F28 · 商店

HP 80/80，金币 122，药水 无，33 张牌 / 1 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 拆卸（`Dismantle`）〔费 1，伤害字段 8〕 | 73 | 可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 51 | 可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 52 | 可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 24 | 可买 | 特价 |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 72 | 可买 |  |
| cards/5 | 无休手斧（`ThrummingHatchet`）〔费 1，伤害字段 11〕 | 90 | 可买 |  |
| cards/6 | 贪婪之手（`HandOfGreed`）〔费 2，伤害字段 20〕 | 166 | 当前不可买 |  |
| relics/0 | 草莓（`Strawberry`） | 159 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 155 | 当前不可买 |  |
| relics/2 | 面包（`Bread`） | 181 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 52 | 可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 27 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 拆卸〔费 1，伤害字段 8〕 · 73 金币、`ShopBuyCard { idx: 1 }` · 突破〔费 1，伤害字段 9〕 · 51 金币、`ShopBuyCard { idx: 2 }` · 破灭〔费 1〕 · 52 金币、`ShopBuyCard { idx: 3 }` · 坚毅〔费 1，格挡字段 7〕 · 24 金币、`ShopBuyCard { idx: 4 }` · 惊逃〔费 2〕 · 72 金币、`ShopBuyCard { idx: 5 }` · 无休手斧〔费 1，伤害字段 11〕 · 90 金币、`ShopBuyPotion { idx: 0 }` · 能量药水 · 52 金币、`ShopBuyPotion { idx: 1 }` · 鲜血药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 虚弱药水 · 52 金币、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 13 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 14 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 15 }` · 无情猛攻〔费 2，伤害字段 14〕、`ShopRemoveCard { deck_idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 17 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 18 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 19 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 20 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`ShopRemoveCard { deck_idx: 21 }` · 怨恨〔费 0，伤害字段 5〕、`ShopRemoveCard { deck_idx: 22 }` · 熔融之拳〔费 1，附魔 PerfectFit=1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 23 }` · 暴走〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 24 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 25 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`ShopRemoveCard { deck_idx: 26 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 27 }` · 双重打击〔费 1，伤害字段 5〕、`ShopRemoveCard { deck_idx: 28 }` · 飞剑回旋镖+〔费 1，伤害字段 3〕、`ShopRemoveCard { deck_idx: 29 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 30 }` · 战斗专注〔费 0〕、`ShopRemoveCard { deck_idx: 31 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 32 }` · 羽化〔费 2〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 突破〔费 1，伤害字段 9〕 · 51 金币
- **结算** · 金币 122 → 71 · 牌组 + 突破〔费 1，伤害字段 9〕 ×1

<a id="s257"></a>
### 步 257 · 第 2 幕 F28 · 商店

HP 80/80，金币 71，药水 无，34 张牌 / 1 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 拆卸（`Dismantle`）〔费 1，伤害字段 8〕 | 73 | 当前不可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 52 | 可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 24 | 可买 | 特价 |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 72 | 当前不可买 |  |
| cards/5 | 无休手斧（`ThrummingHatchet`）〔费 1，伤害字段 11〕 | 90 | 当前不可买 |  |
| cards/6 | 贪婪之手（`HandOfGreed`）〔费 2，伤害字段 20〕 | 166 | 当前不可买 |  |
| relics/0 | 草莓（`Strawberry`） | 159 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 155 | 当前不可买 |  |
| relics/2 | 面包（`Bread`） | 181 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 52 | 可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 破灭〔费 1〕 · 52 金币、`ShopBuyCard { idx: 3 }` · 坚毅〔费 1，格挡字段 7〕 · 24 金币、`ShopBuyPotion { idx: 0 }` · 能量药水 · 52 金币、`ShopBuyPotion { idx: 1 }` · 鲜血药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 虚弱药水 · 52 金币、`LeaveShop`
- **实际** · `ShopBuyPotion { idx: 2 }` · 虚弱药水 · 52 金币
- **结算** · 金币 71 → 19 · 药水 无 → 虚弱药水

<a id="s258"></a>
### 步 258 · 第 2 幕 F28 · 商店

HP 80/80，金币 19，药水 0号 虚弱药水，34 张牌 / 1 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 拆卸（`Dismantle`）〔费 1，伤害字段 8〕 | 73 | 当前不可买 |  |
| cards/1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 |  |
| cards/2 | 破灭（`Havoc`）〔费 1〕 | 52 | 当前不可买 |  |
| cards/3 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 24 | 当前不可买 | 特价 |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 72 | 当前不可买 |  |
| cards/5 | 无休手斧（`ThrummingHatchet`）〔费 1，伤害字段 11〕 | 90 | 当前不可买 |  |
| cards/6 | 贪婪之手（`HandOfGreed`）〔费 2，伤害字段 20〕 | 166 | 当前不可买 |  |
| relics/0 | 草莓（`Strawberry`） | 159 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 155 | 当前不可买 |  |
| relics/2 | 面包（`Bread`） | 181 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 52 | 当前不可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 当前不可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s260"></a>
### 步 260 · 第 2 幕 F29 · 事件 `RoomFullOfCheese`

HP 80/80，金币 19，药水 0号 虚弱药水，34 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.、`EventChoice { idx: 1 }` · search · Take 14 damage, gain Chosen Cheese relic.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.
- **结算** · 公开库存相同

<a id="s261"></a>
### 步 261 · 第 2 幕 F29 · 地图

HP 80/80，金币 19，药水 0号 虚弱药水，34 张牌 / 1 张已升级，8 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Headbutt","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Headbutt","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 7 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"PommelStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1

<a id="s262"></a>
### 步 262 · 第 2 幕 F29 · 地图

HP 80/80，金币 19，药水 0号 虚弱药水，35 张牌 / 1 张已升级，8 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Headbutt","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Headbutt","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":7,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"TrueGrit","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1

<a id="s264"></a>
### 步 264 · 第 2 幕 F30 · 营火

HP 80/80，金币 19，药水 0号 虚弱药水，36 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s265"></a>
### 步 265 · 第 2 幕 F30 · 营火

HP 80/80，金币 19，药水 0号 虚弱药水，36 张牌 / 1 张已升级，8 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`SmithCard { idx: 12 }` · 与我一战！〔费 2，伤害字段 5〕、`SmithCard { idx: 13 }` · 与我一战！〔费 2，伤害字段 5〕、`SmithCard { idx: 14 }` · 惊逃〔费 2〕、`SmithCard { idx: 15 }` · 无情猛攻〔费 2，伤害字段 14〕、`SmithCard { idx: 16 }` · 熔融之拳〔费 1，伤害字段 10〕、`SmithCard { idx: 17 }` · 恶魔形态〔费 3〕、`SmithCard { idx: 18 }` · 闪电霹雳〔费 1，伤害字段 4〕、`SmithCard { idx: 19 }` · 欺凌〔费 0，伤害字段 4〕、`SmithCard { idx: 20 }` · 飞剑回旋镖〔费 1，伤害字段 3〕、`SmithCard { idx: 21 }` · 怨恨〔费 0，伤害字段 5〕、`SmithCard { idx: 22 }` · 熔融之拳〔费 1，附魔 PerfectFit=1，伤害字段 10〕、`SmithCard { idx: 23 }` · 暴走〔费 1，伤害字段 10〕、`SmithCard { idx: 24 }` · 惊逃〔费 2〕、`SmithCard { idx: 25 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`SmithCard { idx: 26 }` · 恶魔形态〔费 3〕、`SmithCard { idx: 27 }` · 双重打击〔费 1，伤害字段 5〕、`SmithCard { idx: 28 }` · 飞剑回旋镖+〔费 1，伤害字段 3〕、`SmithCard { idx: 29 }` · 御血术〔费 1，伤害字段 15〕、`SmithCard { idx: 30 }` · 战斗专注〔费 0〕、`SmithCard { idx: 31 }` · 欺凌〔费 0，伤害字段 4〕、`SmithCard { idx: 32 }` · 羽化〔费 2〕、`SmithCard { idx: 33 }` · 突破〔费 1，伤害字段 9〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 3 }` · 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 0，附魔 TezcatarasEmber=1，伤害字段 6〕 ×1、+ 打击+〔费 0，附魔 TezcatarasEmber=1，伤害字段 9〕 ×1

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (0, 1) 普通战斗（精英 6、营火 5、商店 1、未知 7） · logit -1.1418 / (2, 1) 普通战斗（精英 6、营火 5、商店 2、未知 5） · logit 3.1961 / (4, 1) 普通战斗（精英 3、营火 6、商店 0、未知 3） · logit -0.7425 / (6, 1) 普通战斗（精英 3、营火 6、商店 1、未知 4） · logit 2.8356 | (2, 1) |
| 23 | 1 | 1 | [2, 1] | (2, 2) 商店（精英 6、营火 5、商店 2、未知 5） · logit -3.0508 | (2, 2) |
| 26 | 1 | 2 | [2, 2] | (1, 3) 普通战斗（精英 6、营火 5、商店 1、未知 5） · logit 0.9832 | (1, 3) |
| 44 | 1 | 3 | [1, 3] | (2, 4) 未知（精英 6、营火 5、商店 1、未知 5） · logit 2.2272 | (2, 4) |
| 46 | 1 | 4 | [2, 4] | (1, 5) 普通战斗（精英 6、营火 5、商店 1、未知 3） · logit -3.9338 / (2, 5) 未知（精英 6、营火 5、商店 1、未知 4） · logit -0.4133 | (2, 5) |
| 49 | 1 | 5 | [2, 5] | (2, 6) 普通战斗（精英 6、营火 5、商店 1、未知 3） · logit 2.9237 | (2, 6) |
| 65 | 1 | 6 | [2, 6] | (2, 7) 营火（精英 5、营火 4、商店 1、未知 2） · logit -0.4773 / (3, 7) 未知（精英 2、营火 2、商店 0、未知 1） · logit -6.4616 | (2, 7) |
| 68 | 1 | 7 | [2, 7] | (1, 8) 精英（精英 5、营火 3、商店 1、未知 2） · logit -6.6413 | (1, 8) |
| 91 | 1 | 8 | [1, 8] | (0, 9) 宝箱（精英 4、营火 3、商店 1、未知 2） · logit 2.4011 | (0, 9) |
| 93 | 1 | 9 | [0, 9] | (0, 10) 普通战斗（精英 4、营火 3、商店 1、未知 2） · logit 1.2871 | (0, 10) |
| 107 | 1 | 10 | [0, 10] | (0, 11) 营火（精英 3、营火 3、商店 1、未知 2） · logit 14.0361 / (1, 11) 精英（精英 3、营火 2、商店 1、未知 2） · logit -5.6370 | (0, 11) |
| 109 | 1 | 11 | [0, 11] | (0, 12) 精英（精英 1、营火 1、商店 1、未知 1） · logit -6.2915 / (1, 12) 未知（精英 2、营火 2、商店 1、未知 2） · logit 1.3563 | (1, 12) |
| 122 | 1 | 12 | [1, 12] | (0, 13) 未知（精英 0、营火 1、商店 1、未知 1） · logit 7.9169 / (1, 13) 精英（精英 1、营火 1、商店 1、未知 0） · logit -4.4700 / (2, 13) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit 3.1823 | (0, 13) |
| 124 | 1 | 13 | [0, 13] | (0, 14) 商店（精英 0、营火 1、商店 1、未知 0） · logit 10.0183 | (0, 14) |
| 138 | 1 | 14 | [0, 14] | (0, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 6.6951 | (0, 15) |
| 140 | 1 | 15 | [0, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.4551 | (3, 16) |
| 171 | 2 | 16 | 幕入口 | (1, 1) 普通战斗（精英 4、营火 6、商店 2、未知 6） · logit 3.9238 / (4, 1) 普通战斗（精英 7、营火 8、商店 2、未知 9） · logit 2.6541 | (1, 1) |
| 187 | 2 | 17 | [1, 1] | (0, 2) 未知（精英 4、营火 6、商店 2、未知 6） · logit 0.2474 | (0, 2) |
| 190 | 2 | 18 | [0, 2] | (0, 3) 普通战斗（精英 4、营火 6、商店 2、未知 5） · logit -0.1312 | (0, 3) |
| 211 | 2 | 19 | [0, 3] | (0, 4) 商店（精英 2、营火 4、商店 2、未知 5） · logit 5.2513 / (1, 4) 普通战斗（精英 4、营火 6、商店 1、未知 3） · logit 2.0092 | (0, 4) |
| 214 | 2 | 20 | [0, 4] | (0, 5) 未知（精英 2、营火 4、商店 1、未知 5） · logit -3.0599 | (0, 5) |
| 231 | 2 | 21 | [0, 5] | (0, 6) 普通战斗（精英 2、营火 4、商店 1、未知 4） · logit 4.6460 | (0, 6) |
| 245 | 2 | 22 | [0, 6] | (0, 7) 未知（精英 2、营火 4、商店 1、未知 4） · logit 6.0905 | (0, 7) |
| 247 | 2 | 23 | [0, 7] | (0, 8) 宝箱（精英 2、营火 4、商店 1、未知 3） · logit 7.6588 | (0, 8) |
| 249 | 2 | 24 | [0, 8] | (0, 9) 营火（精英 2、营火 4、商店 1、未知 3） · logit 7.4412 | (0, 9) |
| 251 | 2 | 25 | [0, 9] | (0, 10) 精英（精英 2、营火 1、商店 0、未知 2） · logit -5.2975 / (1, 10) 未知（精英 1、营火 3、商店 1、未知 3） · logit 10.1035 | (1, 10) |
| 253 | 2 | 26 | [1, 10] | (0, 11) 未知（精英 1、营火 1、商店 0、未知 2） · logit -1.0329 / (1, 11) 普通战斗（精英 1、营火 2、商店 1、未知 1） · logit 1.4973 / (2, 11) 营火（精英 0、营火 3、商店 1、未知 1） · logit 15.1181 | (2, 11) |
| 255 | 2 | 27 | [2, 11] | (2, 12) 商店（精英 0、营火 2、商店 1、未知 1） · logit 8.7902 | (2, 12) |
| 259 | 2 | 28 | [2, 12] | (1, 13) 未知（精英 0、营火 1、商店 0、未知 1） · logit 8.3657 / (3, 13) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 5.2078 | (1, 13) |
| 263 | 2 | 29 | [1, 13] | (0, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.9909 | (0, 14) |
| 266 | 2 | 30 | [0, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -3.1659 | (3, 15) |
