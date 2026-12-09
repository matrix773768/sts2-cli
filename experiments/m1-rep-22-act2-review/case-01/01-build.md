# case-01 · 局外构筑结果

自然 seed `4022710058` · 第一幕 通过，F16 · 第二幕 通过，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 奥术卷轴 无 → (None, True) · 牌组 + 岿然不动〔费 2，格挡字段 30〕 ×1。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 同族小队（`THE_KIN_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 帝皇蟹（`KAISER_CRAB_BOSS`），从原生步骤 235 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 12/0/2 |
| 1 | 1 | (0, 1) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 64 → 67 HP | 64/80 · 99 金 · 无 | 67/80 · 108 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 2 | (0, 2) | 事件 `TabletOfTruth` | 无 | 67/80 · 108 金 · 无 | 80/80 · 108 金 · 无 | 13/0/2 → 13/0/2 |
| 1 | 3 | (0, 3) | 无 | 无 | 80/80 · 140 金 · 无 | 80/80 · 140 金 · 无 | 13/0/2 → 13/0/3 |
| 1 | 4 | (0, 4) | 弱怪 | 一只落单的小啃兽（`NIBBITS_WEAK`） 胜 80 → 80 HP | 80/80 · 140 金 · 无 | 80/80 · 153 金 · 鲜血药水 | 13/0/3 → 14/0/3 |
| 1 | 5 | (1, 5) | 事件 `SelfHelpBook` | 无 | 80/80 · 153 金 · 鲜血药水 | 80/80 · 153 金 · 无 | 14/0/3 → 14/0/3 |
| 1 | 6 | (2, 6) | 弱怪 | 毛绒伏地虫（`FUZZY_WURM_CRAWLER_WEAK`） 胜 80 → 80 HP | 80/80 · 153 金 · 无 | 80/80 · 162 金 · 无 | 14/0/3 → 15/0/3 |
| 1 | 7 | (1, 7) | 普通 | 雾菇（`FOGMOG_NORMAL`） 胜 80 → 80 HP | 80/80 · 162 金 · 无 | 80/80 · 175 金 · 无 | 15/0/3 → 16/0/3 |
| 1 | 8 | (1, 8) | 营火 | 无 | 80/80 · 175 金 · 无 | 80/80 · 175 金 · 无 | 16/0/3 → 16/1/3 |
| 1 | 9 | (1, 9) | 无 | 无 | 80/80 · 213 金 · 无 | 80/80 · 213 金 · 无 | 16/1/3 → 16/1/4 |
| 1 | 10 | (2, 10) | 普通 | 一大群史莱姆（`SLIMES_NORMAL`） 胜 80 → 80 HP | 80/80 · 213 金 · 无 | 80/80 · 225 金 · 无 | 16/1/4 → 17/1/4 |
| 1 | 11 | (3, 11) | 精英 | 异蛙寄生虫（`PHROG_PARASITE_ELITE`） 胜 80 → 41 HP | 80/80 · 225 金 · 无 | 41/80 · 256 金 · 力量药水 | 17/1/4 → 18/1/5 |
| 1 | 12 | (4, 12) | 营火 | 无 | 41/80 · 256 金 · 力量药水 | 65/80 · 256 金 · 力量药水 | 18/1/5 → 18/1/5 |
| 1 | 13 | (4, 13) | 普通 | 密林爬虫（`OVERGROWTH_CRAWLERS`） 胜 65 → 68 HP | 65/80 · 256 金 · 力量药水 | 68/80 · 264 金 · 无 | 18/1/5 → 19/1/5 |
| 1 | 14 | (5, 14) | 商店 | 无 | 68/80 · 264 金 · 无 | 68/80 · 6 金 · 无 | 19/1/5 → 19/1/6 |
| 1 | 15 | (5, 15) | 营火 | 无 | 68/80 · 6 金 · 无 | 80/80 · 6 金 · 无 | 19/1/6 → 19/1/6 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 同族小队（`THE_KIN_BOSS`） 胜 80 → 38 HP | 80/80 · 6 金 · 无 | 71/80 · 81 金 · 无 | 19/1/6 → 20/1/6 |
| 2 | 16 | 无 | 无 | 无 | 71/80 · 81 金 · 无 | 71/80 · 81 金 · 无 | 20/1/7 → 20/1/7 |
| 2 | 17 | (5, 1) | 弱怪 | 偷窃草蜢（`THIEVING_HOPPER_WEAK`） 胜 71 → 77 HP | 71/80 · 81 金 · 无 | 77/80 · 95 金 · 火焰药水 | 20/1/7 → 21/1/7 |
| 2 | 18 | (5, 2) | 事件 `Bugslayer` | 无 | 77/80 · 95 金 · 火焰药水 | 77/80 · 95 金 · 火焰药水 | 21/1/7 → 22/1/7 |
| 2 | 19 | (6, 3) | 事件 `ThisOrThat` | 无 | 77/80 · 95 金 · 火焰药水 | 77/80 · 95 金 · 火焰药水 | 22/1/7 → 23/1/8 |
| 2 | 20 | (6, 4) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 77 → 66 HP | 77/80 · 95 金 · 火焰药水 | 66/80 · 110 金 · 无 | 23/1/8 → 23/1/8 |
| 2 | 21 | (6, 5) | 普通 | 直飞产卵虫（`OVICOPTER_NORMAL`） 胜 66 → 60 HP | 66/80 · 110 金 · 无 | 60/80 · 121 金 · 无 | 23/1/8 → 24/1/8 |
| 2 | 22 | (6, 6) | 事件 `CrystalSphere` | 无 | 60/80 · 121 金 · 无 | 60/80 · 69 金 · 无 | 24/1/8 → 25/1/8 |
| 2 | 23 | (6, 7) | 营火 | 无 | 60/80 · 69 金 · 无 | 80/80 · 69 金 · 无 | 25/1/8 → 25/1/8 |
| 2 | 24 | (6, 8) | 无 | 无 | 80/80 · 105 金 · 无 | 87/87 · 105 金 · 无 | 25/1/8 → 25/1/9 |
| 2 | 25 | (6, 9) | 普通 | 许多外骨骼虫（`EXOSKELETONS_NORMAL`） 胜 87 → 87 HP | 87/87 · 105 金 · 无 | 87/87 · 115 金 · 马萨雷斯的赠礼 | 25/1/9 → 26/1/9 |
| 2 | 26 | (6, 10) | 精英 | 残杀千足虫（`DECIMILLIPEDE_ELITE`） 胜 87 → 87 HP | 87/87 · 115 金 · 马萨雷斯的赠礼 | 87/87 · 147 金 · 虚弱药水 | 26/1/9 → 27/2/10 |
| 2 | 27 | (6, 11) | 普通 | 虱虫之祖（`LOUSE_PROGENITOR_NORMAL`） 胜 87 → 87 HP | 87/87 · 147 金 · 虚弱药水 | 87/87 · 161 金 · 无 | 27/2/10 → 28/2/10 |
| 2 | 28 | (6, 12) | 普通 | 熟睡派对（`SLUMBERING_BEETLE_NORMAL`） 胜 87 → 87 HP | 87/87 · 161 金 · 无 | 87/87 · 168 金 · 无 | 28/2/10 → 29/2/10 |
| 2 | 29 | (6, 13) | 精英 | 感染棱柱（`INFESTED_PRISMS_ELITE`） 胜 87 → 81 HP | 87/87 · 168 金 · 无 | 81/87 · 201 金 · 无 | 29/2/10 → 30/2/11 |
| 2 | 30 | (6, 14) | 营火 | 无 | 81/87 · 201 金 · 无 | 87/87 · 201 金 · 无 | 30/2/11 → 30/2/11 |
| 2 | 31 | (3, 15) | Boss | 帝皇蟹（`KAISER_CRAB_BOSS`） 胜 87 → 28 HP | 87/87 · 201 金 · 无 | 28/87 · 201 金 · 无 | 30/2/11 → 30/2/11 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、战斗专注（`BattleTrance`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 38/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、战斗专注（`BattleTrance`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 10〕

### 第二幕合法入口

第 2 幕 F16，HP 71/80，金币 81，药水 无，20 张牌 / 1 张已升级，7 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、战斗专注（`BattleTrance`）〔费 0〕、原始力量（`PrimalForce`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 10〕、放电异虾〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 60/80，金币 69，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 23〕、放电异虾〔计数 0〕、烛台〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 87/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、与我一战！（`FightMe`）+〔费 2，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 41〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 —〕

### 真实终止库存

第 2 幕 F31，HP 28/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、与我一战！（`FightMe`）+〔费 2，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 46〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 19〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s15"></a>
### 卡奖 · 步 15 · 第 1 幕 F1

HP 67/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.304721 | 未选 |
| 1 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.336078 | 未选 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.349701 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.333481 | 未选 |

**实际结算** · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1。

<a id="s45"></a>
### 卡奖 · 步 45 · 第 1 幕 F4

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.612405 | 实际选择 |
| 1 | 放血（`Bloodletting`）〔费 0〕 | [放血](../cards.md#card-bloodletting) · Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy. | 合法 | 0.508103 | 未选 |
| 2 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.567460 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.570886 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s66"></a>
### 卡奖 · 步 66 · 第 1 幕 F6

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波、熔融之拳〔附魔 Sharp=2〕

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.782336 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.588034 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.607408 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.554384 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s81"></a>
### 卡奖 · 步 81 · 第 1 幕 F7

HP 80/80，金币 162，药水 无，15 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.719977 | 未选 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.717749 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.741793 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.734428 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="s120"></a>
### 卡奖 · 步 120 · 第 1 幕 F10

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.664911 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.753170 | 实际选择 |
| 2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.729615 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.743350 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="s157"></a>
### 卡奖 · 步 157 · 第 1 幕 F11

HP 41/80，金币 225，药水 0号 力量药水，17 张牌 / 1 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.793231 | 未选 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.813498 | 实际选择 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.804567 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.794676 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="s177"></a>
### 卡奖 · 步 177 · 第 1 幕 F13

HP 68/80，金币 256，药水 无，18 张牌 / 1 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战斗专注（`BattleTrance`）〔费 0〕 | [战斗专注](../cards.md#card-battletrance) · Battle Trance (Uncommon, 0 energy, Self). Draw 3. Apply `NoDraw` (preventing further draws this turn). | 合法 | 0.880482 | 实际选择 |
| 1 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.783531 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.878159 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.834888 | 未选 |

**实际结算** · 牌组 + 战斗专注〔费 0〕 ×1。

<a id="s232"></a>
### 卡奖 · 步 232 · 第 1 幕 F16

HP 38/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击、战斗专注

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | [地狱狂徒](../cards.md#card-hellraisercard) · Hellraiser (Rare, 2 energy, Power). | 合法 | 0.657663 | 未选 |
| 1 | 焚烧（`Conflagration`）〔费 1，伤害字段 2〕 | [焚烧](../cards.md#card-conflagration) · 伤害所有敌人 4 次，升级后 5 次。 | 合法 | 0.600726 | 未选 |
| 2 | 原始力量（`PrimalForce`）〔费 0〕 | [原始力量](../cards.md#card-primalforce) · Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`. | 合法 | 0.928925 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.558456 | 未选 |

**实际结算** · 牌组 + 原始力量〔费 0〕 ×1。

<a id="s248"></a>
### 卡奖 · 步 248 · 第 2 幕 F17

HP 77/80，金币 81，药水 0号 火焰药水，20 张牌 / 1 张已升级，7 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击、原始力量、战斗专注

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.990198 | 未选 |
| 1 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.994317 | 实际选择 |
| 2 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.994070 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.992461 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s275"></a>
### 卡奖 · 步 275 · 第 2 幕 F20

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.990128 | 未选 |
| 1 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.988904 | 未选 |
| 2 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.990919 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.991086 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s293"></a>
### 卡奖 · 步 293 · 第 2 幕 F21

HP 60/80，金币 110，药水 无，23 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.991526 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.989821 | 未选 |
| 2 | 残酷（`CrueltyCard`）〔费 1〕 | [残酷](../cards.md#card-crueltycard) · Cruelty (Rare, 1 energy, Power). | 合法 | 0.987731 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.990427 | 未选 |

**实际结算** · 牌组 + 燃烧〔费 1〕 ×1。

<a id="s298"></a>
### 卡奖 · 步 298 · 第 2 幕 F22

HP 60/80，金币 69，药水 无，24 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.992879 | 实际选择 |
| 1 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.992360 | 未选 |
| 2 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | [上勾拳](../cards.md#card-uppercut) · Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1). | 合法 | 0.992360 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.990666 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s319"></a>
### 卡奖 · 步 319 · 第 2 幕 F25

HP 87/87，金币 105，药水 无，25 张牌 / 1 张已升级，9 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.995271 | 实际选择 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.995230 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.994745 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.994582 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

<a id="s339"></a>
### 卡奖 · 步 339 · 第 2 幕 F26

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.998123 | 未选 |
| 1 | 与我一战！（`FightMe`）+〔费 2，伤害字段 6〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.998895 | 实际选择 |
| 2 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.998173 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.998143 | 未选 |

**实际结算** · 牌组 + 与我一战！+〔费 2，伤害字段 6〕 ×1。

<a id="s362"></a>
### 卡奖 · 步 362 · 第 2 幕 F27

HP 87/87，金币 147，药水 0号 鲜血药水，27 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.999329 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.999260 | 未选 |
| 2 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.999121 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.999274 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s389"></a>
### 卡奖 · 步 389 · 第 2 幕 F28

HP 87/87，金币 161，药水 无，28 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.999022 | 未选 |
| 1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.998909 | 未选 |
| 2 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.999110 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.998997 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="s406"></a>
### 卡奖 · 步 406 · 第 2 幕 F29

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，11 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+、预备打击、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.999740 | 未选 |
| 1 | 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 | [无情猛攻](../cards.md#card-unrelenting) · 攻击单个敌人，使下一张攻击免费。 | 合法 | 0.999748 | 实际选择 |
| 2 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.999725 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.999701 | 未选 |

**实际结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 奥术卷轴 无 → (None, True) · 牌组 + 岿然不动〔费 2，格挡字段 30〕 ×1

<a id="s14"></a>
### 步 14 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s16"></a>
### 步 16 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 99 → 108

<a id="s18"></a>
### 步 18 · 第 1 幕 F2 · 事件 `TabletOfTruth`

HP 67/80，金币 108，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · decipher · Lose 3 Max HP, upgrade a card.、`EventChoice { idx: 1 }` · smash · Heal 20 HP.
- **实际** · `EventChoice { idx: 1 }` · smash · Heal 20 HP.
- **结算** · HP 67 → 80

<a id="s20"></a>
### 步 20 · 第 1 幕 F3 · 战后奖励

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Shuriken、`SkipReward { idx: 0 }` · Chest/Shuriken、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/Shuriken
- **结算** · 遗物 手里剑 无 → (None, True)

<a id="s44"></a>
### 步 44 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/BloodPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="s47"></a>
### 步 47 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 0号 鲜血药水，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 140 → 153

<a id="s49"></a>
### 步 49 · 第 1 幕 F5 · 事件 `SelfHelpBook`

HP 80/80，金币 153，药水 0号 鲜血药水，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.、`EventChoice { idx: 1 }` · read_passage · Enchant a Skill with Nimble +2.、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 0 }`
- **结算** · 药水 鲜血药水 → 无

<a id="s50"></a>
### 步 50 · 第 1 幕 F5 · 事件 `SelfHelpBook`

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.、`EventChoice { idx: 1 }` · read_passage · Enchant a Skill with Nimble +2.
- **实际** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.
- **结算** · 公开库存相同

<a id="s51"></a>
### 步 51 · 第 1 幕 F5 · 地图

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1、+ 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1

<a id="s65"></a>
### 步 65 · 第 1 幕 F6 · 战后奖励

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s67"></a>
### 步 67 · 第 1 幕 F6 · 战后奖励

HP 80/80，金币 153，药水 无，15 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 153 → 162

<a id="s80"></a>
### 步 80 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 162，药水 无，15 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s82"></a>
### 步 82 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 162，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 162 → 175

<a id="s84"></a>
### 步 84 · 第 1 幕 F8 · 营火

HP 80/80，金币 175，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s85"></a>
### 步 85 · 第 1 幕 F8 · 营火

HP 80/80，金币 175，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 岿然不动〔费 2，格挡字段 30〕、`SmithCard { idx: 12 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`SmithCard { idx: 13 }` · 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕
- **结算** · 牌组 − 岿然不动〔费 2，格挡字段 30〕 ×1、+ 岿然不动+〔费 2，格挡字段 40〕 ×1

<a id="s87"></a>
### 步 87 · 第 1 幕 F9 · 战后奖励

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/PotionBelt、`SkipReward { idx: 0 }` · Chest/PotionBelt、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/PotionBelt
- **结算** · 遗物 药水腰带 无 → (None, True)

<a id="s119"></a>
### 步 119 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s121"></a>
### 步 121 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 213，药水 无，17 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 213 → 225

<a id="s154"></a>
### 步 154 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 无，17 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/StrengthPotion、`TakeReward { idx: 2 }` · Relic/Orichalcum、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/StrengthPotion、`SkipReward { idx: 2 }` · Relic/Orichalcum、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/Orichalcum
- **结算** · 遗物 奥利哈钢 无 → (None, True)

<a id="s155"></a>
### 步 155 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 无，17 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/StrengthPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/StrengthPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/StrengthPotion
- **结算** · 药水 无 → 力量药水

<a id="s156"></a>
### 步 156 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 0号 力量药水，17 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s158"></a>
### 步 158 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 0号 力量药水，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`SkipReward { idx: 0 }` · Gold/31、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/31
- **结算** · 金币 225 → 256

<a id="s160"></a>
### 步 160 · 第 1 幕 F12 · 营火

HP 41/80，金币 256，药水 0号 力量药水，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 41 → 65

<a id="s176"></a>
### 步 176 · 第 1 幕 F13 · 战后奖励

HP 68/80，金币 256，药水 无，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s178"></a>
### 步 178 · 第 1 幕 F13 · 战后奖励

HP 68/80，金币 256，药水 无，19 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 256 → 264

<a id="s180"></a>
### 步 180 · 第 1 幕 F14 · 商店

HP 68/80，金币 264，药水 无，19 张牌 / 1 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 52 | 可买 |  |
| cards/1 | 全身撞击（`BodySlam`）〔费 1〕 | 25 | 可买 | 特价 |
| cards/2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 73 | 可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 50 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 75 | 可买 |  |
| cards/5 | 妙计（`Finesse`）〔费 0，格挡字段 4〕 | 84 | 可买 |  |
| cards/6 | 天选（`Anointed`）〔费 1〕 | 169 | 可买 |  |
| relics/0 | 音叉（`TuningFork`） | 258 | 可买 |  |
| relics/1 | 吃不完的糖（`LastingCandy`） | 227 | 可买 |  |
| relics/2 | 硫磺（`Brimstone`） | 221 | 可买 |  |
| potions/0 | 瓶装潜能（`BottledPotential`） | 99 | 可买 |  |
| potions/1 | 敏捷药水（`DexterityPotion`） | 51 | 可买 |  |
| potions/2 | 肌肉药水（`FlexPotion`） | 50 | 可买 |  |
| 删牌 | 当前可删对象 18 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 余烬〔费 2，伤害字段 18〕 · 52 金币、`ShopBuyCard { idx: 1 }` · 全身撞击〔费 1〕 · 25 金币、`ShopBuyCard { idx: 2 }` · 火焰屏障〔费 2，格挡字段 12〕 · 73 金币、`ShopBuyCard { idx: 3 }` · 战栗〔费 1〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 75 金币、`ShopBuyCard { idx: 5 }` · 妙计〔费 0，格挡字段 4〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 天选〔费 1〕 · 169 金币、`ShopBuyRelic { idx: 0 }` · 音叉 · 258 金币、`ShopBuyRelic { idx: 1 }` · 吃不完的糖 · 227 金币、`ShopBuyRelic { idx: 2 }` · 硫磺 · 221 金币、`ShopBuyPotion { idx: 0 }` · 瓶装潜能 · 99 金币、`ShopBuyPotion { idx: 1 }` · 敏捷药水 · 51 金币、`ShopBuyPotion { idx: 2 }` · 肌肉药水 · 50 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 岿然不动+〔费 2，格挡字段 40〕、`ShopRemoveCard { deck_idx: 12 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`ShopRemoveCard { deck_idx: 13 }` · 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕、`ShopRemoveCard { deck_idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 15 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 突破〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 17 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 18 }` · 战斗专注〔费 0〕、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 0 }` · 音叉 · 258 金币
- **结算** · 金币 264 → 6 · 遗物 音叉 无 → (None, True)

<a id="s181"></a>
### 步 181 · 第 1 幕 F14 · 商店

HP 68/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 52 | 当前不可买 |  |
| cards/1 | 全身撞击（`BodySlam`）〔费 1〕 | 25 | 当前不可买 | 特价 |
| cards/2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 73 | 当前不可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 50 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 75 | 当前不可买 |  |
| cards/5 | 妙计（`Finesse`）〔费 0，格挡字段 4〕 | 84 | 当前不可买 |  |
| cards/6 | 天选（`Anointed`）〔费 1〕 | 169 | 当前不可买 |  |
| relics/0 | 音叉（`TuningFork`） | 999999 | 当前不可买 |  |
| relics/1 | 吃不完的糖（`LastingCandy`） | 227 | 当前不可买 |  |
| relics/2 | 硫磺（`Brimstone`） | 221 | 当前不可买 |  |
| potions/0 | 瓶装潜能（`BottledPotential`） | 99 | 当前不可买 |  |
| potions/1 | 敏捷药水（`DexterityPotion`） | 51 | 当前不可买 |  |
| potions/2 | 肌肉药水（`FlexPotion`） | 50 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s183"></a>
### 步 183 · 第 1 幕 F15 · 营火

HP 68/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 68 → 80

<a id="s231"></a>
### 步 231 · 第 1 幕 F16 · 战后奖励

HP 38/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s233"></a>
### 步 233 · 第 1 幕 F16 · 战后奖励

HP 38/80，金币 6，药水 无，20 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 38 → 71 · 金币 6 → 81

<a id="s234"></a>
### 步 234 · 第 1 幕 F16 · Boss 奖励

HP 71/80，金币 81，药水 无，20 张牌 / 1 张已升级，6 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 沙堡、`PickBossRelic { idx: 2 }` · 古老牙齿
- **实际** · `PickBossRelic { idx: 0 }` · 放电异虾
- **结算** · 遗物 放电异虾 无 → (None, True)

<a id="s235"></a>
### 步 235 · 第 2 幕 F16 · 地图

HP 71/80，金币 81，药水 无，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 岿然不动+〔费 2，格挡字段 40〕 ×1、+ 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕 ×1

<a id="s245"></a>
### 步 245 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 无，19 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 2 }` · Card/BattleTrance/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 2 }` · Card/BattleTrance/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Card/BattleTrance/false
- **结算** · 牌组 + 战斗专注〔费 0〕 ×1

<a id="s246"></a>
### 步 246 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 无，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FirePotion
- **结算** · 药水 无 → 火焰药水

<a id="s247"></a>
### 步 247 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 0号 火焰药水，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s249"></a>
### 步 249 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 0号 火焰药水，21 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 81 → 95

<a id="s251"></a>
### 步 251 · 第 2 幕 F18 · 事件 `Bugslayer`

HP 77/80，金币 95，药水 0号 火焰药水，21 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EventChoice { idx: 0 }` · exterminate · Gain Exterminate card、`EventChoice { idx: 1 }` · squash · Gain Squash card、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · exterminate · Gain Exterminate card
- **结算** · 牌组 + 杀灭〔费 1，伤害字段 3〕 ×1

<a id="s253"></a>
### 步 253 · 第 2 幕 F19 · 事件 `ThisOrThat`

HP 77/80，金币 95，药水 0号 火焰药水，22 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EventChoice { idx: 0 }` · plain · Take 6 damage, gain ~55 gold.、`EventChoice { idx: 1 }` · ornate · Gain a relic + Clumsy curse.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · ornate · Gain a relic + Clumsy curse.
- **结算** · 遗物 烛台 无 → (None, True) · 牌组 + 笨拙〔原生费用 -1〕 ×1

<a id="s274"></a>
### 步 274 · 第 2 幕 F20 · 战后奖励

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s276"></a>
### 步 276 · 第 2 幕 F20 · 战后奖励

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 95 → 110

<a id="s292"></a>
### 步 292 · 第 2 幕 F21 · 战后奖励

HP 60/80，金币 110，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s294"></a>
### 步 294 · 第 2 幕 F21 · 战后奖励

HP 60/80，金币 110，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 110 → 121

<a id="s296"></a>
### 步 296 · 第 2 幕 F22 · 事件 `CrystalSphere`

HP 60/80，金币 121，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · pay · Spend 52 gold for 3 divinations.、`EventChoice { idx: 1 }` · debt · 6 divinations, gain Debt curse.
- **实际** · `EventChoice { idx: 0 }` · pay · Spend 52 gold for 3 divinations.
- **结算** · 金币 121 → 69

<a id="s297"></a>
### 步 297 · 第 2 幕 F22 · 战后奖励

HP 60/80，金币 69，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s300"></a>
### 步 300 · 第 2 幕 F23 · 营火

HP 60/80，金币 69，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 60 → 80

<a id="s302"></a>
### 步 302 · 第 2 幕 F24 · 战后奖励

HP 80/80，金币 105，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Strawberry、`SkipReward { idx: 0 }` · Chest/Strawberry、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/Strawberry
- **结算** · HP 80 → 87 · 最大 HP 80 → 87 · 遗物 草莓 无 → (None, True)

<a id="s318"></a>
### 步 318 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 无，25 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/MazalethsGift、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/MazalethsGift、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s320"></a>
### 步 320 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 无，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/MazalethsGift、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/MazalethsGift、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/MazalethsGift
- **结算** · 药水 无 → 马萨雷斯的赠礼

<a id="s321"></a>
### 步 321 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 0号 马萨雷斯的赠礼，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 105 → 115

<a id="s337"></a>
### 步 337 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`TakeReward { idx: 2 }` · Relic/VexingPuzzlebox、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 2 }` · Relic/VexingPuzzlebox、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/VexingPuzzlebox
- **结算** · 遗物 烦人机关盒 无 → (None, True)

<a id="s338"></a>
### 步 338 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s340"></a>
### 步 340 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/WeakPotion
- **结算** · 药水 无 → 虚弱药水

<a id="s341"></a>
### 步 341 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 0号 虚弱药水，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`SkipReward { idx: 0 }` · Gold/32、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/32
- **结算** · 金币 115 → 147

<a id="s360"></a>
### 步 360 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 无，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="s361"></a>
### 步 361 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 0号 鲜血药水，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s363"></a>
### 步 363 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 0号 鲜血药水，28 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 147 → 161

<a id="s388"></a>
### 步 388 · 第 2 幕 F28 · 战后奖励

HP 87/87，金币 161，药水 无，28 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s390"></a>
### 步 390 · 第 2 幕 F28 · 战后奖励

HP 87/87，金币 161，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 161 → 168

<a id="s404"></a>
### 步 404 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Relic/Nunchaku、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Relic/Nunchaku、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/Nunchaku
- **结算** · 遗物 双截棍 无 → (None, True)

<a id="s405"></a>
### 步 405 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s407"></a>
### 步 407 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，30 张牌 / 2 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`SkipReward { idx: 0 }` · Gold/33、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/33
- **结算** · 金币 168 → 201

<a id="s409"></a>
### 步 409 · 第 2 幕 F30 · 营火

HP 81/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 81 → 87

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (0, 1) 普通战斗（精英 8、营火 9、商店 2、未知 8） · logit 2.5582 / (2, 1) 普通战斗（精英 8、营火 10、商店 3、未知 9） · logit 0.0887 / (5, 1) 普通战斗（精英 8、营火 10、商店 2、未知 10） · logit 1.3809 | (0, 1) |
| 17 | 1 | 1 | [0, 1] | (0, 2) 未知（精英 8、营火 9、商店 2、未知 8） · logit 3.8286 | (0, 2) |
| 19 | 1 | 2 | [0, 2] | (0, 3) 未知（精英 8、营火 9、商店 2、未知 7） · logit 0.5301 | (0, 3) |
| 21 | 1 | 3 | [0, 3] | (0, 4) 普通战斗（精英 8、营火 9、商店 2、未知 6） · logit -0.4049 | (0, 4) |
| 48 | 1 | 4 | [0, 4] | (0, 5) 普通战斗（精英 5、营火 7、商店 2、未知 2） · logit 2.9234 / (1, 5) 未知（精英 8、营火 8、商店 2、未知 6） · logit 5.6029 | (1, 5) |
| 52 | 1 | 5 | [1, 5] | (2, 6) 未知（精英 8、营火 8、商店 2、未知 5） · logit -0.7596 | (2, 6) |
| 68 | 1 | 6 | [2, 6] | (1, 7) 普通战斗（精英 5、营火 6、商店 2、未知 2） · logit -0.2880 / (3, 7) 精英（精英 5、营火 6、商店 1、未知 4） · logit -4.7194 | (1, 7) |
| 83 | 1 | 7 | [1, 7] | (1, 8) 营火（精英 4、营火 6、商店 2、未知 2） · logit 15.1987 / (2, 8) 精英（精英 5、营火 5、商店 2、未知 2） · logit -5.7731 | (1, 8) |
| 86 | 1 | 8 | [1, 8] | (1, 9) 宝箱（精英 4、营火 5、商店 2、未知 2） · logit -0.9813 | (1, 9) |
| 88 | 1 | 9 | [1, 9] | (1, 10) 精英（精英 2、营火 2、商店 1、未知 1） · logit -4.8807 / (2, 10) 普通战斗（精英 2、营火 4、商店 1、未知 2） · logit -2.4972 | (2, 10) |
| 122 | 1 | 10 | [2, 10] | (3, 11) 精英（精英 2、营火 4、商店 1、未知 2） · logit -5.0984 | (3, 11) |
| 159 | 1 | 11 | [3, 11] | (3, 12) 普通战斗（精英 1、营火 1、商店 0、未知 1） · logit -3.8614 / (4, 12) 营火（精英 1、营火 4、商店 1、未知 2） · logit 9.5462 | (4, 12) |
| 161 | 1 | 12 | [4, 12] | (3, 13) 精英（精英 1、营火 1、商店 0、未知 1） · logit -3.3819 / (4, 13) 未知（精英 0、营火 2、商店 1、未知 1） · logit 8.8134 | (4, 13) |
| 179 | 1 | 13 | [4, 13] | (4, 14) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 3.8936 / (5, 14) 商店（精英 0、营火 1、商店 1、未知 0） · logit 5.7868 | (5, 14) |
| 182 | 1 | 14 | [5, 14] | (5, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 5.4863 | (5, 15) |
| 184 | 1 | 15 | [5, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.7934 | (3, 16) |
| 236 | 2 | 16 | 幕入口 | (1, 1) 普通战斗（精英 6、营火 6、商店 2、未知 7） · logit 3.6265 / (5, 1) 普通战斗（精英 5、营火 7、商店 2、未知 6） · logit 3.7862 | (5, 1) |
| 250 | 2 | 17 | [5, 1] | (5, 2) 未知（精英 5、营火 7、商店 2、未知 6） · logit 2.4253 | (5, 2) |
| 252 | 2 | 18 | [5, 2] | (5, 3) 普通战斗（精英 3、营火 5、商店 2、未知 3） · logit -0.6885 / (6, 3) 未知（精英 2、营火 2、商店 0、未知 2） · logit 4.4699 | (6, 3) |
| 254 | 2 | 19 | [6, 3] | (6, 4) 普通战斗（精英 2、营火 2、商店 0、未知 1） · logit -1.3018 | (6, 4) |
| 277 | 2 | 20 | [6, 4] | (6, 5) 普通战斗（精英 2、营火 2、商店 0、未知 1） · logit 1.9151 | (6, 5) |
| 295 | 2 | 21 | [6, 5] | (6, 6) 未知（精英 2、营火 2、商店 0、未知 1） · logit 9.9706 | (6, 6) |
| 299 | 2 | 22 | [6, 6] | (6, 7) 营火（精英 2、营火 2、商店 0、未知 0） · logit 11.6089 | (6, 7) |
| 301 | 2 | 23 | [6, 7] | (6, 8) 宝箱（精英 2、营火 1、商店 0、未知 0） · logit 2.2265 | (6, 8) |
| 303 | 2 | 24 | [6, 8] | (6, 9) 普通战斗（精英 2、营火 1、商店 0、未知 0） · logit -1.8292 | (6, 9) |
| 322 | 2 | 25 | [6, 9] | (6, 10) 精英（精英 2、营火 1、商店 0、未知 0） · logit -5.3555 | (6, 10) |
| 342 | 2 | 26 | [6, 10] | (6, 11) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -2.3873 | (6, 11) |
| 365 | 2 | 27 | [6, 11] | (6, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -3.3488 | (6, 12) |
| 391 | 2 | 28 | [6, 12] | (6, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -2.3689 | (6, 13) |
| 408 | 2 | 29 | [6, 13] | (6, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 9.4420 | (6, 14) |
| 410 | 2 | 30 | [6, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -2.9752 | (3, 15) |
