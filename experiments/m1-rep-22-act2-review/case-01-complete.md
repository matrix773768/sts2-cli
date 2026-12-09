# 首例完整复盘 · case-01

先读决策题可保留独立判断。以下各节按构筑、战斗和搜索证据组织。


---

# case-01 · 决策题

每题只提供指定原生步骤的可见状态和合法选项。按顺序独立作答后，可打开对应结果页。

## 卡牌奖励 · 步 15 · 第 1 幕 F1

HP 67/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**当前牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）〔费 2，格挡字段 30〕

**遗物** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 |
| --- | --- | --- | --- |
| 0 | 战栗（`Tremble`）〔费 1〕 | [战栗](cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 |
| 1 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 |
| 跳过 | 跳过 | — | 合法 |

[查看该卡奖的结果](case-01/01-build.md#s15)

## 战斗 · 步 411 · 第 2 幕 F31

公开遭遇为 帝皇蟹（`KAISER_CRAB_BOSS`）。

HP 87/87，格挡 40，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 挑衅〔费 1，格挡字段 6〕、1号 剑柄打击〔费 1，伤害字段 9〕、2号 突破〔费 1，伤害字段 9〕、3号 双重打击〔费 1，伤害字段 5〕、4号 打击〔费 1，伤害字段 6〕、5号 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×4、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=0
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `None`。
- 1号可见意图组 `["Attack"]`，最近意图 `None`。

**永久牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、与我一战！（`FightMe`）+〔费 2，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕

**遗物及计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 41〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 —〕

| 原生 ID | 此刻合法动作 |
| --- | --- |
| 0 | 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号） |
| 1 | 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 1号） |
| 2 | 剑柄打击〔费 1，伤害字段 9〕（手牌 1，目标 0号） |
| 3 | 剑柄打击〔费 1，伤害字段 9〕（手牌 1，目标 1号） |
| 4 | 突破〔费 1，伤害字段 9〕（手牌 2） |
| 5 | 双重打击〔费 1，伤害字段 5〕（手牌 3，目标 0号） |
| 6 | 双重打击〔费 1，伤害字段 5〕（手牌 3，目标 1号） |
| 7 | 打击〔费 1，伤害字段 6〕（手牌 4，目标 0号） |
| 8 | 打击〔费 1，伤害字段 6〕（手牌 4，目标 1号） |
| 9 | 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 5，目标 0号） |
| 10 | 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 5，目标 1号） |
| 11 | 结束回合 `EndTurn` |

[查看该步战斗结果](case-01/02-combat.md#s411) · [查看搜索证据](case-01/03-search.md#s411)


---

# case-01 · 局外构筑结果

自然 seed `4022710058` · 第一幕 通过，F16 · 第二幕 通过，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](case-01/00-decisions.md) · [最终战斗](case-01/02-combat.md) · [完整证据索引](case-01/evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 奥术卷轴 无 → (None, True) · 牌组 + 岿然不动〔费 2，格挡字段 30〕 ×1。 [开局完整菜单](#build-s0)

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

<a id="build-s15"></a>
### 卡奖 · 步 15 · 第 1 幕 F1

HP 67/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战栗（`Tremble`）〔费 1〕 | [战栗](cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.304721 | 未选 |
| 1 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.336078 | 未选 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.349701 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.333481 | 未选 |

**实际结算** · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1。

<a id="build-s45"></a>
### 卡奖 · 步 45 · 第 1 幕 F4

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](cards.md#card-moltenfist) | 合法 | 0.612405 | 实际选择 |
| 1 | 放血（`Bloodletting`）〔费 0〕 | [放血](cards.md#card-bloodletting) · Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy. | 合法 | 0.508103 | 未选 |
| 2 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.567460 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.570886 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="build-s66"></a>
### 卡奖 · 步 66 · 第 1 幕 F6

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波、熔融之拳〔附魔 Sharp=2〕

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.782336 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.588034 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.607408 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.554384 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="build-s81"></a>
### 卡奖 · 步 81 · 第 1 幕 F7

HP 80/80，金币 162，药水 无，15 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.719977 | 未选 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.717749 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.741793 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.734428 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="build-s120"></a>
### 卡奖 · 步 120 · 第 1 幕 F10

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 破灭（`Havoc`）〔费 1〕 | [破灭](cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.664911 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.753170 | 实际选择 |
| 2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.729615 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.743350 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="build-s157"></a>
### 卡奖 · 步 157 · 第 1 幕 F11

HP 41/80，金币 225，药水 0号 力量药水，17 张牌 / 1 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.793231 | 未选 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.813498 | 实际选择 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.804567 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.794676 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="build-s177"></a>
### 卡奖 · 步 177 · 第 1 幕 F13

HP 68/80，金币 256，药水 无，18 张牌 / 1 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战斗专注（`BattleTrance`）〔费 0〕 | [战斗专注](cards.md#card-battletrance) · Battle Trance (Uncommon, 0 energy, Self). Draw 3. Apply `NoDraw` (preventing further draws this turn). | 合法 | 0.880482 | 实际选择 |
| 1 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.783531 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.878159 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.834888 | 未选 |

**实际结算** · 牌组 + 战斗专注〔费 0〕 ×1。

<a id="build-s232"></a>
### 卡奖 · 步 232 · 第 1 幕 F16

HP 38/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击、战斗专注

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | [地狱狂徒](cards.md#card-hellraisercard) · Hellraiser (Rare, 2 energy, Power). | 合法 | 0.657663 | 未选 |
| 1 | 焚烧（`Conflagration`）〔费 1，伤害字段 2〕 | [焚烧](cards.md#card-conflagration) · 伤害所有敌人 4 次，升级后 5 次。 | 合法 | 0.600726 | 未选 |
| 2 | 原始力量（`PrimalForce`）〔费 0〕 | [原始力量](cards.md#card-primalforce) · Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`. | 合法 | 0.928925 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.558456 | 未选 |

**实际结算** · 牌组 + 原始力量〔费 0〕 ×1。

<a id="build-s248"></a>
### 卡奖 · 步 248 · 第 2 幕 F17

HP 77/80，金币 81，药水 0号 火焰药水，20 张牌 / 1 张已升级，7 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒、挑衅、突破、剑柄打击、原始力量、战斗专注

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.990198 | 未选 |
| 1 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.994317 | 实际选择 |
| 2 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.994070 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.992461 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="build-s275"></a>
### 卡奖 · 步 275 · 第 2 幕 F20

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.990128 | 未选 |
| 1 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.988904 | 未选 |
| 2 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.990919 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.991086 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="build-s293"></a>
### 卡奖 · 步 293 · 第 2 幕 F21

HP 60/80，金币 110，药水 无，23 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.991526 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.989821 | 未选 |
| 2 | 残酷（`CrueltyCard`）〔费 1〕 | [残酷](cards.md#card-crueltycard) · Cruelty (Rare, 1 energy, Power). | 合法 | 0.987731 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.990427 | 未选 |

**实际结算** · 牌组 + 燃烧〔费 1〕 ×1。

<a id="build-s298"></a>
### 卡奖 · 步 298 · 第 2 幕 F22

HP 60/80，金币 69，药水 无，24 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](cards.md#card-fightme) | 合法 | 0.992879 | 实际选择 |
| 1 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.992360 | 未选 |
| 2 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | [上勾拳](cards.md#card-uppercut) · Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1). | 合法 | 0.992360 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.990666 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="build-s319"></a>
### 卡奖 · 步 319 · 第 2 幕 F25

HP 87/87，金币 105，药水 无，25 张牌 / 1 张已升级，9 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.995271 | 实际选择 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.995230 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.994745 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.994582 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

<a id="build-s339"></a>
### 卡奖 · 步 339 · 第 2 幕 F26

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.998123 | 未选 |
| 1 | 与我一战！（`FightMe`）+〔费 2，伤害字段 6〕 | [与我一战！](cards.md#card-fightme) | 合法 | 0.998895 | 实际选择 |
| 2 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](cards.md#card-rampage) | 合法 | 0.998173 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.998143 | 未选 |

**实际结算** · 牌组 + 与我一战！+〔费 2，伤害字段 6〕 ×1。

<a id="build-s362"></a>
### 卡奖 · 步 362 · 第 2 幕 F27

HP 87/87，金币 147，药水 0号 鲜血药水，27 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.999329 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.999260 | 未选 |
| 2 | 破灭（`Havoc`）〔费 1〕 | [破灭](cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.999121 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.999274 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="build-s389"></a>
### 卡奖 · 步 389 · 第 2 幕 F28

HP 87/87，金币 161，药水 无，28 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.999022 | 未选 |
| 1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.998909 | 未选 |
| 2 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.999110 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.998997 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="build-s406"></a>
### 卡奖 · 步 406 · 第 2 幕 F29

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，11 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、岿然不动+〔附魔 Imbued=1〕、铁斩波、熔融之拳〔附魔 Sharp=2〕、愤怒 ×2、挑衅、突破、剑柄打击、原始力量、战斗专注、杀灭、笨拙、燃烧、与我一战！、双重打击、与我一战！+、预备打击、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕 | [剑柄打击](cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.999740 | 未选 |
| 1 | 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 | [无情猛攻](cards.md#card-unrelenting) · 攻击单个敌人，使下一张攻击免费。 | 合法 | 0.999748 | 实际选择 |
| 2 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.999725 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.999701 | 未选 |

**实际结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="build-s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 奥术卷轴 无 → (None, True) · 牌组 + 岿然不动〔费 2，格挡字段 30〕 ×1

<a id="build-s14"></a>
### 步 14 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s16"></a>
### 步 16 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 99 → 108

<a id="build-s18"></a>
### 步 18 · 第 1 幕 F2 · 事件 `TabletOfTruth`

HP 67/80，金币 108，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · decipher · Lose 3 Max HP, upgrade a card.、`EventChoice { idx: 1 }` · smash · Heal 20 HP.
- **实际** · `EventChoice { idx: 1 }` · smash · Heal 20 HP.
- **结算** · HP 67 → 80

<a id="build-s20"></a>
### 步 20 · 第 1 幕 F3 · 战后奖励

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Shuriken、`SkipReward { idx: 0 }` · Chest/Shuriken、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/Shuriken
- **结算** · 遗物 手里剑 无 → (None, True)

<a id="build-s44"></a>
### 步 44 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 无，13 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s46"></a>
### 步 46 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/BloodPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="build-s47"></a>
### 步 47 · 第 1 幕 F4 · 战后奖励

HP 80/80，金币 140，药水 0号 鲜血药水，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 140 → 153

<a id="build-s49"></a>
### 步 49 · 第 1 幕 F5 · 事件 `SelfHelpBook`

HP 80/80，金币 153，药水 0号 鲜血药水，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.、`EventChoice { idx: 1 }` · read_passage · Enchant a Skill with Nimble +2.、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 0 }`
- **结算** · 药水 鲜血药水 → 无

<a id="build-s50"></a>
### 步 50 · 第 1 幕 F5 · 事件 `SelfHelpBook`

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.、`EventChoice { idx: 1 }` · read_passage · Enchant a Skill with Nimble +2.
- **实际** · `EventChoice { idx: 0 }` · read_back · Enchant an Attack with Sharp +2.
- **结算** · 公开库存相同

<a id="build-s51"></a>
### 步 51 · 第 1 幕 F5 · 地图

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1、+ 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1

<a id="build-s65"></a>
### 步 65 · 第 1 幕 F6 · 战后奖励

HP 80/80，金币 153，药水 无，14 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s67"></a>
### 步 67 · 第 1 幕 F6 · 战后奖励

HP 80/80，金币 153，药水 无，15 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 153 → 162

<a id="build-s80"></a>
### 步 80 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 162，药水 无，15 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s82"></a>
### 步 82 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 162，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 162 → 175

<a id="build-s84"></a>
### 步 84 · 第 1 幕 F8 · 营火

HP 80/80，金币 175，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="build-s85"></a>
### 步 85 · 第 1 幕 F8 · 营火

HP 80/80，金币 175，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 岿然不动〔费 2，格挡字段 30〕、`SmithCard { idx: 12 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`SmithCard { idx: 13 }` · 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕
- **结算** · 牌组 − 岿然不动〔费 2，格挡字段 30〕 ×1、+ 岿然不动+〔费 2，格挡字段 40〕 ×1

<a id="build-s87"></a>
### 步 87 · 第 1 幕 F9 · 战后奖励

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/PotionBelt、`SkipReward { idx: 0 }` · Chest/PotionBelt、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/PotionBelt
- **结算** · 遗物 药水腰带 无 → (None, True)

<a id="build-s119"></a>
### 步 119 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 213，药水 无，16 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s121"></a>
### 步 121 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 213，药水 无，17 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 213 → 225

<a id="build-s154"></a>
### 步 154 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 无，17 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/StrengthPotion、`TakeReward { idx: 2 }` · Relic/Orichalcum、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/StrengthPotion、`SkipReward { idx: 2 }` · Relic/Orichalcum、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/Orichalcum
- **结算** · 遗物 奥利哈钢 无 → (None, True)

<a id="build-s155"></a>
### 步 155 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 无，17 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/StrengthPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/StrengthPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/StrengthPotion
- **结算** · 药水 无 → 力量药水

<a id="build-s156"></a>
### 步 156 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 0号 力量药水，17 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s158"></a>
### 步 158 · 第 1 幕 F11 · 战后奖励

HP 41/80，金币 225，药水 0号 力量药水，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`SkipReward { idx: 0 }` · Gold/31、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/31
- **结算** · 金币 225 → 256

<a id="build-s160"></a>
### 步 160 · 第 1 幕 F12 · 营火

HP 41/80，金币 256，药水 0号 力量药水，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 41 → 65

<a id="build-s176"></a>
### 步 176 · 第 1 幕 F13 · 战后奖励

HP 68/80，金币 256，药水 无，18 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s178"></a>
### 步 178 · 第 1 幕 F13 · 战后奖励

HP 68/80，金币 256，药水 无，19 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 256 → 264

<a id="build-s180"></a>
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

<a id="build-s181"></a>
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

<a id="build-s183"></a>
### 步 183 · 第 1 幕 F15 · 营火

HP 68/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 68 → 80

<a id="build-s231"></a>
### 步 231 · 第 1 幕 F16 · 战后奖励

HP 38/80，金币 6，药水 无，19 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s233"></a>
### 步 233 · 第 1 幕 F16 · 战后奖励

HP 38/80，金币 6，药水 无，20 张牌 / 1 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 38 → 71 · 金币 6 → 81

<a id="build-s234"></a>
### 步 234 · 第 1 幕 F16 · Boss 奖励

HP 71/80，金币 81，药水 无，20 张牌 / 1 张已升级，6 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 沙堡、`PickBossRelic { idx: 2 }` · 古老牙齿
- **实际** · `PickBossRelic { idx: 0 }` · 放电异虾
- **结算** · 遗物 放电异虾 无 → (None, True)

<a id="build-s235"></a>
### 步 235 · 第 2 幕 F16 · 地图

HP 71/80，金币 81，药水 无，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 岿然不动+〔费 2，格挡字段 40〕 ×1、+ 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕 ×1

<a id="build-s245"></a>
### 步 245 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 无，19 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 2 }` · Card/BattleTrance/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 2 }` · Card/BattleTrance/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Card/BattleTrance/false
- **结算** · 牌组 + 战斗专注〔费 0〕 ×1

<a id="build-s246"></a>
### 步 246 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 无，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FirePotion
- **结算** · 药水 无 → 火焰药水

<a id="build-s247"></a>
### 步 247 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 0号 火焰药水，20 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s249"></a>
### 步 249 · 第 2 幕 F17 · 战后奖励

HP 77/80，金币 81，药水 0号 火焰药水，21 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 81 → 95

<a id="build-s251"></a>
### 步 251 · 第 2 幕 F18 · 事件 `Bugslayer`

HP 77/80，金币 95，药水 0号 火焰药水，21 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EventChoice { idx: 0 }` · exterminate · Gain Exterminate card、`EventChoice { idx: 1 }` · squash · Gain Squash card、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · exterminate · Gain Exterminate card
- **结算** · 牌组 + 杀灭〔费 1，伤害字段 3〕 ×1

<a id="build-s253"></a>
### 步 253 · 第 2 幕 F19 · 事件 `ThisOrThat`

HP 77/80，金币 95，药水 0号 火焰药水，22 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EventChoice { idx: 0 }` · plain · Take 6 damage, gain ~55 gold.、`EventChoice { idx: 1 }` · ornate · Gain a relic + Clumsy curse.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · ornate · Gain a relic + Clumsy curse.
- **结算** · 遗物 烛台 无 → (None, True) · 牌组 + 笨拙〔原生费用 -1〕 ×1

<a id="build-s274"></a>
### 步 274 · 第 2 幕 F20 · 战后奖励

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s276"></a>
### 步 276 · 第 2 幕 F20 · 战后奖励

HP 66/80，金币 95，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 95 → 110

<a id="build-s292"></a>
### 步 292 · 第 2 幕 F21 · 战后奖励

HP 60/80，金币 110，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s294"></a>
### 步 294 · 第 2 幕 F21 · 战后奖励

HP 60/80，金币 110，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 110 → 121

<a id="build-s296"></a>
### 步 296 · 第 2 幕 F22 · 事件 `CrystalSphere`

HP 60/80，金币 121，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · pay · Spend 52 gold for 3 divinations.、`EventChoice { idx: 1 }` · debt · 6 divinations, gain Debt curse.
- **实际** · `EventChoice { idx: 0 }` · pay · Spend 52 gold for 3 divinations.
- **结算** · 金币 121 → 69

<a id="build-s297"></a>
### 步 297 · 第 2 幕 F22 · 战后奖励

HP 60/80，金币 69，药水 无，24 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s300"></a>
### 步 300 · 第 2 幕 F23 · 营火

HP 60/80，金币 69，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 60 → 80

<a id="build-s302"></a>
### 步 302 · 第 2 幕 F24 · 战后奖励

HP 80/80，金币 105，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Strawberry、`SkipReward { idx: 0 }` · Chest/Strawberry、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/Strawberry
- **结算** · HP 80 → 87 · 最大 HP 80 → 87 · 遗物 草莓 无 → (None, True)

<a id="build-s318"></a>
### 步 318 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 无，25 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/MazalethsGift、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/MazalethsGift、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s320"></a>
### 步 320 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 无，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/MazalethsGift、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/MazalethsGift、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/MazalethsGift
- **结算** · 药水 无 → 马萨雷斯的赠礼

<a id="build-s321"></a>
### 步 321 · 第 2 幕 F25 · 战后奖励

HP 87/87，金币 105，药水 0号 马萨雷斯的赠礼，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 105 → 115

<a id="build-s337"></a>
### 步 337 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`TakeReward { idx: 2 }` · Relic/VexingPuzzlebox、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 2 }` · Relic/VexingPuzzlebox、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/VexingPuzzlebox
- **结算** · 遗物 烦人机关盒 无 → (None, True)

<a id="build-s338"></a>
### 步 338 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，26 张牌 / 1 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s340"></a>
### 步 340 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 无，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Potion/WeakPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/WeakPotion
- **结算** · 药水 无 → 虚弱药水

<a id="build-s341"></a>
### 步 341 · 第 2 幕 F26 · 战后奖励

HP 87/87，金币 115，药水 0号 虚弱药水，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`SkipReward { idx: 0 }` · Gold/32、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/32
- **结算** · 金币 115 → 147

<a id="build-s360"></a>
### 步 360 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 无，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="build-s361"></a>
### 步 361 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 0号 鲜血药水，27 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s363"></a>
### 步 363 · 第 2 幕 F27 · 战后奖励

HP 87/87，金币 147，药水 0号 鲜血药水，28 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 147 → 161

<a id="build-s388"></a>
### 步 388 · 第 2 幕 F28 · 战后奖励

HP 87/87，金币 161，药水 无，28 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s390"></a>
### 步 390 · 第 2 幕 F28 · 战后奖励

HP 87/87，金币 161，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 161 → 168

<a id="build-s404"></a>
### 步 404 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Relic/Nunchaku、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Relic/Nunchaku、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/Nunchaku
- **结算** · 遗物 双截棍 无 → (None, True)

<a id="build-s405"></a>
### 步 405 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，29 张牌 / 2 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="build-s407"></a>
### 步 407 · 第 2 幕 F29 · 战后奖励

HP 81/87，金币 168，药水 无，30 张牌 / 2 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`SkipReward { idx: 0 }` · Gold/33、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/33
- **结算** · 金币 168 → 201

<a id="build-s409"></a>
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


---

# case-01 · 最终战斗结果

第 2 幕 F31，帝皇蟹（`KAISER_CRAB_BOSS`）。真实结算为胜利，入口 87 HP，终局 28 HP。

[决策题](case-01/00-decisions.md) · [构筑](case-01/01-build.md) · [搜索](case-01/03-search.md) · [原生证据](case-01/evidence.json)

## 入战

**永久库存** · HP 87/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。

**完整牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、与我一战！（`FightMe`）+〔费 2，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕

**遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 41〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 —〕

Crusher 与 Rocket 是两只独立的必杀单位。Crusher 的 Bug Sting 同时施加虚弱和脆弱，Guarded Strike 带格挡，Adapt 加力量。Rocket 使用自己的行动循环。

战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。

## 玩家第 1 回合

HP 87/87，格挡 40，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 挑衅〔费 1，格挡字段 6〕、1号 剑柄打击〔费 1，伤害字段 9〕、2号 突破〔费 1，伤害字段 9〕、3号 双重打击〔费 1，伤害字段 5〕、4号 打击〔费 1，伤害字段 6〕、5号 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×4、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=0
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `None`。
- 1号可见意图组 `["Attack"]`，最近意图 `None`。

<a id="combat-s411"></a>
### 步 411 · 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 87 HP，格挡 40，能量 3 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕、全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕

<a id="combat-s412"></a>
### 步 412 · 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号）

执行原生 `7` / `PlayCard { hand_idx: 4, target: Some(0) }`。

我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 150/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕

<a id="combat-s413"></a>
### 步 413 · 突破〔费 1，伤害字段 9〕（手牌 1）

执行原生 `2` / `PlayCard { hand_idx: 1, target: None }`。

我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 150/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 46，能量 1 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕

<a id="combat-s414"></a>
### 步 414 · 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 86 HP，格挡 46，能量 1 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 46，能量 0 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",1]]

<a id="combat-s415"></a>
### 步 415 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 86/87，格挡 21，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×4、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=3
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

## 玩家第 2 回合

HP 86/87，格挡 0，能量 5/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 痛击〔费 2，伤害字段 8〕、1号 防御〔费 1，格挡字段 5〕、2号 与我一战！〔费 2，伤害字段 5〕、3号 无情猛攻〔费 2，伤害字段 14〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=3
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

<a id="combat-s416"></a>
### 步 416 · 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号）

执行原生 `5` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 86 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 122/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 痛击〔费 0，基础费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、与我一战！〔费 0，基础费 2，伤害字段 5〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",1],["FreeAttack",1]]

<a id="combat-s417"></a>
### 步 417 · 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号）

执行原生 `3` / `PlayCard { hand_idx: 2, target: Some(0) }`。

我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 122/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 5×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 玩家状态变化后 · [["Surrounded",1],["Strength",4]]

<a id="combat-s418"></a>
### 步 418 · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 5×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2
- 玩家状态变化后 · [["Surrounded",1],["Strength",5]]

<a id="combat-s419"></a>
### 步 419 · 防御〔费 1，格挡字段 5〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 86 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2 → 我方 86 HP，格挡 5，能量 0 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕

<a id="combat-s420"></a>
### 步 420 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 64/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=5 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=6
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

## 玩家第 3 回合

HP 64/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、1号 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕、2号 打击〔费 1，伤害字段 6〕、3号 打击〔费 1，伤害字段 6〕、4号 原始力量〔费 0〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=5 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=6
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

<a id="combat-s421"></a>
### 步 421 · 原始力量〔费 0〕（手牌 4）

执行原生 `8` / `PlayCard { hand_idx: 4, target: None }`。

我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×4

<a id="combat-s422"></a>
### 步 422 · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号）

执行原生 `6` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 85/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×3

<a id="combat-s423"></a>
### 步 423 · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 64 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 85/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 60/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×2

<a id="combat-s424"></a>
### 步 424 · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 64 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 60/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",6]]

<a id="combat-s425"></a>
### 步 425 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 54/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=6、Weak=2、Frail=2 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=9
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

## 玩家第 4 回合

HP 54/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 打击〔费 1，伤害字段 6〕、1号 与我一战！+〔费 2，伤害字段 6〕、2号 燃烧〔费 1〕、3号 愤怒〔费 0，伤害字段 6〕、4号 笨拙〔费 0，基础费 -1〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=6、Weak=2、Frail=2 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=9
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

<a id="combat-s426"></a>
### 步 426 · 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 54 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、燃烧〔费 1〕、愤怒〔费 0，伤害字段 6〕、笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",10],["Weak",2],["Frail",2]]

<a id="combat-s427"></a>
### 步 427 · 燃烧〔费 1〕（手牌 1）

执行原生 `2` / `PlayCard { hand_idx: 1, target: None }`。

我方 54 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕、笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",12],["Weak",2],["Frail",2]]

<a id="combat-s428"></a>
### 步 428 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 165/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、笨拙〔费 0，基础费 -1〕

<a id="combat-s429"></a>
### 步 429 · 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 165/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",13],["Weak",2],["Frail",2]]

<a id="combat-s430"></a>
### 步 430 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 22/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×2、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=13、Weak=1、Frail=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=12
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

## 玩家第 5 回合

HP 22/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 飞剑回旋镖〔费 1，伤害字段 3〕、1号 战斗专注〔费 0〕、2号 杀灭〔费 1，伤害字段 3〕、3号 愤怒〔费 0，伤害字段 6〕、4号 预备打击〔费 1，伤害字段 7〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 进阶之灾〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、打击〔费 1，伤害字段 6〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×2、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=13、Weak=1、Frail=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=12
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

<a id="combat-s431"></a>
### 步 431 · 战斗专注〔费 0〕（手牌 1）

执行原生 `1` / `PlayCard { hand_idx: 1, target: None }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、杀灭〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、预备打击〔费 1，伤害字段 7〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",13],["Weak",1],["Frail",1],["NoDraw",1]]

<a id="combat-s432"></a>
### 步 432 · 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 1号）

执行原生 `5` / `PlayCard { hand_idx: 3, target: Some(1) }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、杀灭〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",16],["Weak",1],["Frail",1],["NoDraw",1],["SetupStrike",3]]

<a id="combat-s433"></a>
### 步 433 · 杀灭〔费 1，伤害字段 3〕（手牌 1）

执行原生 `1` / `PlayCard { hand_idx: 1, target: None }`。

我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 71，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕

<a id="combat-s434"></a>
### 步 434 · 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 71，意图 Sleep，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 29，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",17],["Weak",1],["Frail",1],["NoDraw",1],["SetupStrike",3]]

<a id="combat-s435"></a>
### 步 435 · 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 29，意图 Sleep，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 12，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕

<a id="combat-s436"></a>
### 步 436 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 22/87，格挡 6，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 防御〔费 1，格挡字段 5〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×3、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×3、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×4、战斗专注〔费 0〕、预备打击〔费 1，伤害字段 7〕、杀灭〔费 1，伤害字段 3〕、飞剑回旋镖〔费 1，伤害字段 3〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=14 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=16
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

## 玩家第 6 回合

HP 22/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 防御〔费 1，格挡字段 5〕、1号 愤怒〔费 0，伤害字段 6〕、2号 愤怒〔费 0，伤害字段 6〕、3号 杀灭〔费 1，伤害字段 3〕、4号 巨石〔费 1，伤害字段 20〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、全身撞击〔费 1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×3、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、巨石〔费 1，伤害字段 20〕 ×3、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、挑衅〔费 1，格挡字段 6〕 ×1、双重打击〔费 1，伤害字段 5〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=14 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=16
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

<a id="combat-s437"></a>
### 步 437 · 杀灭〔费 1，伤害字段 3〕（手牌 3）

执行原生 `3` / `PlayCard { hand_idx: 3, target: None }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 41/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、愤怒〔费 0，伤害字段 6〕 ×2、巨石〔费 1，伤害字段 20〕

<a id="combat-s438"></a>
### 步 438 · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 3, target: Some(1) }`。

我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 41/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 7/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、愤怒〔费 0，伤害字段 6〕 ×2

<a id="combat-s439"></a>
### 步 439 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(1) }`。

原生胜利结算，28 HP。

## 终局对账

真实胜利 · 28 HP · 主动耗药 0。
永久库存 · HP 28/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。
遗物及复活计数 · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 46〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 19〕。


---

# case-01 · 搜索与实际执行

自然 seed `4022710058` · U5313 / O96 / B2-NBC。终战为 帝皇蟹（`KAISER_CRAB_BOSS`）。

候选评分是预期终局 HP。该值、实际兑现值及以下假想条件短带各有独立字段。完整搜索菜单、评分和 Actor 的原生 ID 与 logits 见机器证据。

[逐回合结果](case-01/02-combat.md) · [证据索引](case-01/evidence.json) · [指定原生步恢复命令](README.md#恢复单个决策根)

<a id="search-s411"></a>
## 步 411 · 第 1 回合

**实际执行** · 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号） | 0 | 26.77269 |
| 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 5，目标 0号） | 9 | 21.61798 |
| 剑柄打击〔费 1，伤害字段 9〕（手牌 1，目标 0号） | 2 | 21.40388 |
| 双重打击〔费 1，伤害字段 5〕（手牌 3，目标 0号） | 5 | 20.79837 |
| 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 1号） | 1 | 20.50135 |

O96 使用 96/96 次转移，返回 4 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #2 | 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号） → 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号） → 结束回合 `EndTurn` | 我方 87 HP，格挡 26，能量 2 · 0号 碾碎爪（`Crusher`） 150/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 45.672676 | ✓ |
| #3 | 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 5，目标 0号） → 结束回合 `EndTurn` | 我方 87 HP，格挡 20，能量 3 · 0号 碾碎爪（`Crusher`） 179/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 41.050468 | ✓ |
| #0 | 结束回合 `EndTurn` | 我方 87 HP，格挡 15，能量 3 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 37.178658 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `0`，确定性候选 #2，动作 `[0, 7, 7]`。确定性报价 45.672676，K2 均值 51.800440，差 -6.127764 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `4674630693929922361` | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 4, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 123/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.517532 | 通过 |
| `3686405402980893656` | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 4, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 113/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.083347 | 通过 |

<a id="search-s412"></a>
## 步 412 · 第 1 回合

**实际执行** · 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号） · 原生 `7`。

**Actor 首选** · 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号） · 原生 `7`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号） | 7 | 22.93150 |
| 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 20.69952 |
| 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 0号） | 3 | 20.13095 |
| 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 1号） | 8 | 18.61797 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 5 | 17.94706 |

O96 使用 96/96 次转移，返回 20 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #8 | 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 0号） → 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 3，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 2，目标 1号） → 结束回合 `EndTurn` | 我方 87 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 136/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 203/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 52.174728 | ✓ |
| #17 | 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） → 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 3，目标 0号） → 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 1号） → 结束回合 `EndTurn` | 我方 87 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 141/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 199/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 51.951996 | ✓ |
| #7 | 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 0号） → 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 3，目标 0号） → 突破〔费 1，伤害字段 9〕（手牌 1） → 结束回合 `EndTurn` | 我方 86 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 123/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.513634 | ✓ |
| #19 | 突破〔费 1，伤害字段 9〕（手牌 1） → 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 0号） → 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 2，目标 0号） → 结束回合 `EndTurn` | 我方 86 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 123/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.506241 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `7`，确定性候选 #8，动作 `[3, 5, 4, 0]`。确定性报价 52.174728，K2 均值 51.926222，差 0.248507 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `557832958331463711` | `PlayCard { hand_idx: 4, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 3, target: None }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 107/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.769096 | 通过 |
| `8285256978063933717` | `PlayCard { hand_idx: 4, target: Some(0) }` → `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `PlayCard { hand_idx: 2, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 113/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 52.083347 | 通过 |

<a id="search-s413"></a>
## 步 413 · 第 1 回合

**实际执行** · 突破〔费 1，伤害字段 9〕（手牌 1） · 原生 `2`。

**Actor 首选** · 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 23.26114 |
| 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 0号） | 3 | 22.48114 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 5 | 19.69272 |
| 突破〔费 1，伤害字段 9〕（手牌 1） | 2 | 16.85260 |
| 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 1号） | 4 | 15.99575 |

O96 使用 55/96 次转移，返回 22 项。参考停止为 `unknown_draw`。实际计划 · 确定性候选 #11。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #11 | 突破〔费 1，伤害字段 9〕（手牌 1） → 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 1号） → 结束回合 `EndTurn` | 我方 86 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 52.733799 | ✓ |
| #15 | 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 1号） → 突破〔费 1，伤害字段 9〕（手牌 1） → 结束回合 `EndTurn` | 我方 86 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 52.733406 | ✓ |
| #19 | 打击〔费 1，伤害字段 6〕（手牌 3，目标 1号） → 突破〔费 1，伤害字段 9〕（手牌 1） → 结束回合 `EndTurn` | 我方 86 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 194/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 52.204166 | ✓ |
| #3 | 双重打击〔费 1，伤害字段 5〕（手牌 2，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 2，目标 1号） → 结束回合 `EndTurn` | 我方 87 HP，格挡 21，能量 0 · 0号 碾碎爪（`Crusher`） 136/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 203/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 | 52.182877 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `0`，确定性候选 #11，动作 `[2, 3, 0]`。确定性报价 52.733799，K2 均值 50.788231，差 1.945568 HP。准入阈值严格大于 1 HP。实际改选。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `1714908872821309665` | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 123/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 49.969574 | 通过 |
| `8956462881871130377` | `PlayCard { hand_idx: 0, target: Some(0) }` → `PlayCard { hand_idx: 1, target: Some(0) }` → `EndTurn` | 我方 87 HP，格挡 26，能量 0 · 0号 碾碎爪（`Crusher`） 123/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 | 51.606888 | 通过 |

<a id="search-s414"></a>
## 步 414 · 第 1 回合

**实际执行** · 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 1号） · 原生 `3`。

**Actor 首选** · 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号） | 0 | 23.93842 |
| 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 0号） | 2 | 23.43676 |
| 打击〔费 1，伤害字段 6〕（手牌 2，目标 0号） | 4 | 20.30321 |
| 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 1号） | 3 | 16.66673 |
| 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 1号） | 1 | 16.26660 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s415"></a>
## 步 415 · 第 1 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 7.89870 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s416"></a>
## 步 416 · 第 2 回合

**实际执行** · 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号） · 原生 `5`。

**Actor 首选** · 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号） · 原生 `5`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号） | 5 | 25.74039 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） | 3 | 22.33686 |
| 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） | 0 | 18.98171 |
| 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 1号） | 6 | 13.28163 |
| 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） | 4 | 13.23010 |

O96 使用 96/96 次转移，返回 27 项。参考停止为 `C`。实际计划 · 确定性候选 #15。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #15 | 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号） → 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号） → 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 64 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 | 41.752459 | ✓ |
| #2 | 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） → 无情猛攻〔费 2，伤害字段 14〕（手牌 2，目标 0号） → 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 1，目标 0号） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 56 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 88/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Vulnerable=1、Strength=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1 | 38.320049 | ✓ |
| #4 | 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号） → 无情猛攻〔费 2，伤害字段 14〕（手牌 2，目标 0号） → 痛击〔费 0，基础费 2，伤害字段 8〕（手牌 0，目标 0号） → 防御〔费 1，格挡字段 5〕（手牌 0） → 结束回合 `EndTurn` | 我方 56 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 107/219 HP，格挡 0，意图 MultiAttack 7×2，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Strength=1 | 38.201986 | ✓ |
| #23 | 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号） → 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） → 防御〔费 1，格挡字段 5〕（手牌 2） → 结束回合 `EndTurn` | 我方 64 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 125/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 | 37.998701 | ✓ |

<a id="search-s417"></a>
## 步 417 · 第 2 回合

**实际执行** · 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号） · 原生 `3`。

**Actor 首选** · 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号） | 3 | 30.35865 |
| 痛击〔费 0，基础费 2，伤害字段 8〕（手牌 0，目标 0号） | 0 | 26.23654 |
| 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 1号） | 4 | 20.34920 |
| 痛击〔费 0，基础费 2，伤害字段 8〕（手牌 0，目标 1号） | 1 | 17.66154 |
| 防御〔费 1，格挡字段 5〕（手牌 3） | 5 | 9.15540 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s418"></a>
## 步 418 · 第 2 回合

**实际执行** · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） · 原生 `1`。

**Actor 首选** · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 痛击〔费 2，伤害字段 8〕（手牌 0，目标 0号） | 0 | 18.43813 |
| 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号） | 1 | 13.61400 |
| 防御〔费 1，格挡字段 5〕（手牌 2） | 3 | 9.69560 |
| 防御〔费 1，格挡字段 5〕（手牌 1） | 2 | 9.34728 |
| 结束回合 `EndTurn` | 4 | -3.32980 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s419"></a>
## 步 419 · 第 2 回合

**实际执行** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

**Actor 首选** · 防御〔费 1，格挡字段 5〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 9.45730 |
| 防御〔费 1，格挡字段 5〕（手牌 1） | 1 | 9.13217 |
| 结束回合 `EndTurn` | 2 | -2.34236 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s420"></a>
## 步 420 · 第 2 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 0.05398 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s421"></a>
## 步 421 · 第 3 回合

**实际执行** · 原始力量〔费 0〕（手牌 4） · 原生 `8`。

**Actor 首选** · 原始力量〔费 0〕（手牌 4） · 原生 `8`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 原始力量〔费 0〕（手牌 4） | 8 | 19.60526 |
| 铁斩波〔费 1，伤害字段 5，格挡字段 5〕（手牌 0，目标 0号） | 0 | 16.54603 |
| 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕（手牌 1，目标 0号） | 2 | 15.77674 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 6 | 12.26437 |
| 打击〔费 1，伤害字段 6〕（手牌 2，目标 0号） | 4 | 11.82273 |

O96 使用 96/96 次转移，返回 26 项。参考停止为 `C`。实际计划 · 确定性候选 #0。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #0 | 原始力量〔费 0〕（手牌 4） → 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 | 42.643957 | ✓ |
| #10 | 原始力量〔费 0〕（手牌 4） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 | 42.643957 | ✓ |
| #11 | 原始力量〔费 0〕（手牌 4） → 巨石〔费 1，伤害字段 20〕（手牌 1，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 | 42.643957 | ✓ |
| #6 | 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕（手牌 1，目标 1号） → 原始力量〔费 0〕（手牌 3） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） → 结束回合 `EndTurn` | 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 60/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 153/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Vulnerable=1、Strength=3 | 40.543551 | ✓ |

<a id="search-s422"></a>
## 步 422 · 第 3 回合

**实际执行** · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号） · 原生 `6`。

**Actor 首选** · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号） · 原生 `6`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号） | 6 | 15.85338 |
| 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） | 0 | 15.82649 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 0号） | 2 | 15.65248 |
| 巨石〔费 1，伤害字段 20〕（手牌 2，目标 0号） | 4 | 15.30949 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 1号） | 3 | 7.74281 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s423"></a>
## 步 423 · 第 3 回合

**实际执行** · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） | 0 | 16.97341 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 0号） | 2 | 16.56914 |
| 巨石〔费 1，伤害字段 20〕（手牌 2，目标 0号） | 4 | 16.47795 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 1号） | 3 | 8.90379 |
| 巨石〔费 1，伤害字段 20〕（手牌 0，目标 1号） | 1 | 8.69700 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s424"></a>
## 步 424 · 第 3 回合

**实际执行** · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） · 原生 `0`。

**Actor 首选** · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号） | 0 | 18.79290 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 0号） | 2 | 18.21416 |
| 巨石〔费 1，伤害字段 20〕（手牌 1，目标 1号） | 3 | 9.93595 |
| 巨石〔费 1，伤害字段 20〕（手牌 0，目标 1号） | 1 | 9.73362 |
| 结束回合 `EndTurn` | 4 | -1.16063 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s425"></a>
## 步 425 · 第 3 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 0.44587 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s426"></a>
## 步 426 · 第 4 回合

**实际执行** · 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） · 原生 `2`。

**Actor 首选** · 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） | 2 | 23.72914 |
| 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 1号） | 3 | 22.15299 |
| 燃烧〔费 1〕（手牌 2） | 4 | 18.35921 |
| 愤怒〔费 0，伤害字段 6〕（手牌 3，目标 1号） | 6 | 12.79254 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 11.74486 |

O96 使用 96/96 次转移，返回 28 项。参考停止为 `C`。实际计划 · 确定性候选 #15。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #15 | 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） → 燃烧〔费 1〕（手牌 1） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 | 23.819969 | ✓ |
| #8 | 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） → 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） → 燃烧〔费 1〕（手牌 1） → 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 153/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 | 23.768142 | ✓ |
| #4 | 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） → 与我一战！+〔费 2，伤害字段 6〕（手牌 0，目标 0号） → 燃烧〔费 1〕（手牌 0） → 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 156/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 | 23.616353 | ✓ |
| #3 | 愤怒〔费 0，伤害字段 6〕（手牌 3，目标 1号） → 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号） → 燃烧〔费 1〕（手牌 1） → 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 156/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 | 23.615470 | ✓ |

<a id="search-s427"></a>
## 步 427 · 第 4 回合

**实际执行** · 燃烧〔费 1〕（手牌 1） · 原生 `2`。

**Actor 首选** · 燃烧〔费 1〕（手牌 1） · 原生 `2`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 燃烧〔费 1〕（手牌 1） | 2 | 25.45336 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 4 | 15.14819 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 0号） | 3 | 13.50414 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 13.19285 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 11.53992 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s428"></a>
## 步 428 · 第 4 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 3 | 17.03569 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号） | 2 | 16.46401 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 14.16253 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 13.32496 |
| 结束回合 `EndTurn` | 4 | 2.15099 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s429"></a>
## 步 429 · 第 4 回合

**实际执行** · 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） · 原生 `1`。

**Actor 首选** · 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号） | 0 | 13.62254 |
| 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号） | 1 | 13.59122 |
| 结束回合 `EndTurn` | 2 | 1.40577 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s430"></a>
## 步 430 · 第 4 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 2.86506 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s431"></a>
## 步 431 · 第 5 回合

**实际执行** · 战斗专注〔费 0〕（手牌 1） · 原生 `1`。

**Actor 首选** · 战斗专注〔费 0〕（手牌 1） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 战斗专注〔费 0〕（手牌 1） | 1 | 24.57162 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 0号） | 5 | 22.06769 |
| 杀灭〔费 1，伤害字段 3〕（手牌 2） | 2 | 15.31123 |
| 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 1号） | 6 | 15.21064 |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） | 0 | 14.59203 |

O96 使用 96/96 次转移，返回 15 项。参考停止为 `unknown_draw`。实际计划 · 沿 Actor 或条件准入执行。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #12 | 预备打击〔费 1，伤害字段 7〕（手牌 4，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 2） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 25.372134 | ✓ |
| #11 | 杀灭〔费 1，伤害字段 3〕（手牌 2） → 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 128/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 24.818186 | ✓ |
| #2 | 杀灭〔费 1，伤害字段 3〕（手牌 2） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 128/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 24.672465 | ✓ |
| #9 | 杀灭〔费 1，伤害字段 3〕（手牌 2） → 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 128/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 24.638862 | ✓ |

**B 类 · 假想条件世界**。Actor 原生 `1`，确定性候选 #12，动作 `[6, 2, 3]`。确定性报价 25.372134，K2 均值 26.056772，差 -0.684638 HP。准入阈值严格大于 1 HP。实际沿用原路线。

| 条件键 | 短带动作 | 条件终点 | 报价 | 独立样本核验 |
| --- | --- | --- | --- | --- |
| `1419488884883605982` | `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 3, target: Some(0) }` → `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 136/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.056772 | 通过 |
| `5574819319308000850` | `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 3, target: Some(0) }` → `PlayCard { hand_idx: 1, target: None }` → `PlayCard { hand_idx: 0, target: None }` → `PlayCard { hand_idx: 0, target: Some(1) }` → `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 136/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.056772 | 通过 |

<a id="search-s432"></a>
## 步 432 · 第 5 回合

**实际执行** · 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 1号） · 原生 `5`。

**Actor 首选** · 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 0号） · 原生 `4`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 0号） | 4 | 22.67672 |
| 杀灭〔费 1，伤害字段 3〕（手牌 1） | 1 | 19.91068 |
| 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 1号） | 5 | 15.09678 |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） | 0 | 14.79832 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 0号） | 2 | 14.67726 |

O96 使用 96/96 次转移，返回 26 项。参考停止为 `C`。实际计划 · 确定性候选 #2。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #2 | 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 1） → 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） → 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.638148 | ✓ |
| #12 | 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 0号） → 打击〔费 1，伤害字段 6〕（手牌 3，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 1） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 122/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.282465 | ✓ |
| #11 | 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 0号） → 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 1） → 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 122/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.279912 | ✓ |
| #7 | 打击〔费 1，伤害字段 6〕（手牌 4，目标 1号） → 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 0号） → 杀灭〔费 1，伤害字段 3〕（手牌 1） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 结束回合 `EndTurn` | 我方 22 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 124/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 | 26.233633 | ✓ |

<a id="search-s433"></a>
## 步 433 · 第 5 回合

**实际执行** · 杀灭〔费 1，伤害字段 3〕（手牌 1） · 原生 `1`。

**Actor 首选** · 杀灭〔费 1，伤害字段 3〕（手牌 1） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 杀灭〔费 1，伤害字段 3〕（手牌 1） | 1 | 21.45882 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 0号） | 2 | 15.92818 |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） | 0 | 15.92015 |
| 打击〔费 1，伤害字段 6〕（手牌 3，目标 0号） | 4 | 12.55675 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 3 | 10.36559 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s434"></a>
## 步 434 · 第 5 回合

**实际执行** · 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） · 原生 `0`。

**Actor 首选** · 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0） | 0 | 32.53724 |
| 防御〔费 1，格挡字段 5〕（手牌 3） | 3 | 14.59688 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 1 | 13.24083 |
| 打击〔费 1，伤害字段 6〕（手牌 2，目标 1号） | 2 | 10.28021 |
| 结束回合 `EndTurn` | 4 | 6.92504 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s435"></a>
## 步 435 · 第 5 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） · 原生 `0`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号） | 0 | 15.19024 |
| 结束回合 `EndTurn` | 1 | 9.12586 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s436"></a>
## 步 436 · 第 5 回合

**实际执行** · 结束回合 `EndTurn` · 原生 `0`。

**Actor 首选** · 结束回合 `EndTurn` · 原生 `0`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 结束回合 `EndTurn` | 0 | 9.76044 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s437"></a>
## 步 437 · 第 6 回合

**实际执行** · 杀灭〔费 1，伤害字段 3〕（手牌 3） · 原生 `3`。

**Actor 首选** · 杀灭〔费 1，伤害字段 3〕（手牌 3） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 杀灭〔费 1，伤害字段 3〕（手牌 3） | 3 | 34.79688 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 1 | 24.20827 |
| 巨石〔费 1，伤害字段 20〕（手牌 4，目标 1号） | 4 | 23.28425 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 2 | 20.54051 |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 17.33622 |

O96 使用 96/96 次转移，返回 49 项。参考停止为 `terminal`。实际计划 · 确定性候选 #0。

| 候选 | 完整行动路径（假想） | C 或终局 | 旧 C 评分 | 短带独立重放 |
| --- | --- | --- | --- | --- |
| #0 | 杀灭〔费 1，伤害字段 3〕（手牌 3） → 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 终局 28 HP | 28.000000 | ✓ |
| #1 | 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 2） → 巨石〔费 1，伤害字段 20〕（手牌 2，目标 1号） | 终局 28 HP | 28.000000 | ✓ |
| #2 | 巨石〔费 1，伤害字段 20〕（手牌 4，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 3） → 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 终局 28 HP | 28.000000 | ✓ |
| #3 | 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） → 杀灭〔费 1，伤害字段 3〕（手牌 2） → 巨石〔费 1，伤害字段 20〕（手牌 2，目标 1号） | 终局 28 HP | 28.000000 | ✓ |

<a id="search-s438"></a>
## 步 438 · 第 6 回合

**实际执行** · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号） · 原生 `3`。

**Actor 首选** · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号） · 原生 `3`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号） | 3 | 36.67207 |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 1 | 33.86638 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 2 | 32.75677 |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 28.32555 |
| 结束回合 `EndTurn` | 4 | 14.65981 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

<a id="search-s439"></a>
## 步 439 · 第 6 回合

**实际执行** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `1`。

**Actor 首选** · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） · 原生 `1`。

| Actor 排序前五动作 | 原生 ID | logit |
| --- | --- | --- |
| 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号） | 1 | 39.07169 |
| 愤怒〔费 0，伤害字段 6〕（手牌 2，目标 1号） | 2 | 38.78587 |
| 防御〔费 1，格挡字段 5〕（手牌 0） | 0 | 31.81976 |
| 结束回合 `EndTurn` | 3 | 16.70213 |

该步没有独立 O96 查询收据。可能沿已确认计划或受选择屏约束，实际动作见战斗页。

## 前序战斗随机报价索引

下表是较早的随机决策根。完整各条件短带及终点在 `b_quotes` / `c_quotes` 机器证据中。

| 原生步 | 类别 | 房型 | 均值 | 真实应用 |
| --- | --- | --- | --- | --- |
| 72 | C | Normal | {"F":77.24961161613464,"1":77.24961161613464,"6":60.64791488647461,"4":67.9907341003418} | 未改选 |
| 73 | C | Normal | {"F":76.02709616720676,"3":76.0270536094904,"4":68.02801632881165,"0":73.06117248535156} | 未改选 |
| 74 | C | Normal | {"F":76.02709616720676,"2":71.28534805774689,"1":76.02709616720676} | 未改选 |
| 89 | C | Normal | {"F":76.88134503364563,"14":76.87819695472717,"20":55.05908966064453,"6":77.25025296211243} | 未改选 |
| 90 | C | Normal | {"F":76.88134503364563,"6":77.25279569625854,"16":62.13132858276367,"5":76.34820365905762} | 未改选 |
| 91 | C | Normal | {"F":76.88134503364563,"1":76.34849691390991,"9":68.00979137420654,"3":76.8816192150116} | 未改选 |
| 92 | C | Normal | {"F":76.88134503364563,"2":76.21358323097229,"6":74.5368447303772,"4":76.19924831390381} | 未改选 |
| 94 | C | Normal | {"F":78.61367511749268,"4":66.13179142773151,"9":53.70738673210144,"1":66.13179142773151} | 未改选 |
| 95 | C | Normal | {"F":78.61367511749268,"5":76.66048908233643,"6":58.12449932098389,"3":63.06770420074463} | 未改选 |
| 96 | C | Normal | {"F":78.61367511749268,"2":73.96154201030731,"1":78.61367511749268} | 未改选 |
| 98 | B | Normal | 80.99920105934143 | 未改选 |
| 99 | C | Normal | {"F":80.99920105934143,"3":80.41648292541504,"4":79.30628609657288,"1":79.42961251735687} | 未改选 |
| 101 | C | Normal | {"F":79.0047218799591,"2":80.55253195762634,"7":68.580402135849,"0":79.00647449493408} | 改选 |
| 102 | B | Normal | 82.63301515579224 | 未改选 |
| 103 | C | Normal | {"F":82.63301515579224,"0":82.81546449661255,"2":82.61003351211548,"6":74.53133392333984} | 未改选 |
| 104 | C | Normal | {"F":82.63301515579224,"1":82.31404685974121,"3":82.34041404724121,"0":82.813551902771} | 未改选 |
| 106 | C | Normal | {"F":82.26750349998474,"4":82.2684874534607,"5":81.77911877632141,"0":82.59651470184326} | 未改选 |
| 107 | C | Normal | {"F":81.86592090129852,"3":81.86592090129852,"5":81.78622531890869,"0":81.90901374816895} | 未改选 |
| 108 | C | Normal | {"F":82.1380124092102,"0":82.18124675750732,"4":81.83037734031677,"2":82.1380124092102} | 未改选 |
| 110 | C | Normal | {"F":81.29260623455048,"0":81.29374313354492,"5":77.73716163635254,"4":81.55150353908539} | 未改选 |
| 111 | C | Normal | {"F":81.23781418800354,"2":81.23781418800354,"5":77.69580078125,"4":81.23699533939362} | 未改选 |
| 112 | C | Normal | {"F":81.23781418800354,"3":81.23781418800354,"4":81.33504629135132,"2":81.51611733436584} | 未改选 |
| 113 | C | Normal | {"F":81.2355124950409,"1":81.2992091178894} | 未改选 |
| 115 | B | Normal | 81.41796731948853 | 未改选 |
| 133 | B | Elite | 45.956512451171875 | 未改选 |
| 134 | B | Elite | 45.982927322387695 | 未改选 |
| 162 | B | Normal | 67.27207922935486 | 未改选 |
| 163 | B | Normal | 67.08167952299118 | 未改选 |
| 174 | B | Normal | 68.0 | 未改选 |
| 190 | B | Boss | 37.367764472961426 | 未改选 |
| 198 | B | Boss | 30.682424068450928 | 未改选 |
| 203 | B | Boss | 36.55065870285034 | 改选 |
| 222 | B | Boss | 30.544660091400146 | 未改选 |
| 267 | B | Weak | 60.44053816795349 | 改选 |
| 278 | C | Normal | {"F":41.46493148803711,"0":49.5106258392334,"5":27.79387855529785,"1":35.686644554138184} | 改选 |
| 279 | C | Normal | {"F":49.74434757232666,"3":40.37979316711426,"4":35.15308856964111,"0":49.74434757232666} | 未改选 |
| 280 | C | Normal | {"F":49.75496959686279,"2":40.36781692504883,"3":37.642313957214355,"1":49.75496959686279} | 未改选 |
| 281 | C | Normal | {"F":49.251949310302734,"1":39.7254524230957,"2":39.9937686920166} | 未改选 |
| 283 | C | Normal | {"F":47.740546464920044,"0":46.673354387283325,"12":46.678974628448486,"13":37.98133182525635} | 未改选 |
| 284 | C | Normal | {"F":53.51237368583679,"0":53.511335611343384,"5":53.81910490989685,"9":37.639315605163574} | 未改选 |
| 285 | C | Normal | {"F":48.36623167991638,"8":48.36834216117859,"9":40.46502494812012,"1":46.234790563583374} | 未改选 |
| 286 | C | Normal | {"F":48.218491315841675,"2":50.15335488319397,"8":41.99008655548096,"0":46.027846336364746} | 改选 |
| 287 | C | Normal | {"F":50.39248979091644,"0":48.932772159576416,"3":48.933274030685425,"1":52.09138768911362} | 改选 |
| 304 | C | Normal | {"F":88.02254247665405,"8":87.94719755649567,"14":82.2380051612854,"9":87.34327185153961} | 未改选 |
| 305 | C | Normal | {"F":88.36456370353699,"11":88.59984636306763,"13":86.40563154965639,"5":87.70077383518219} | 未改选 |
| 306 | C | Normal | {"F":88.70658493041992,"3":89.04281067848206,"5":87.43481290340424,"2":88.77334451675415} | 未改选 |
| 308 | C | Normal | {"F":86.31744706630707,"1":86.31744706630707,"4":72.23843440413475,"0":86.40177273750305} | 未改选 |
| 309 | B | Normal | 89.54208493232727 | 未改选 |
| 310 | C | Normal | {"F":89.71291756629944,"1":89.71291756629944,"7":84.10661172866821,"4":89.59379637241364} | 未改选 |
| 311 | C | Normal | {"F":89.80865430831909,"0":89.80865430831909,"6":84.04788136482239,"5":89.80824446678162} | 未改选 |
| 312 | C | Normal | {"F":89.80865430831909,"2":89.80865430831909,"3":89.4994467496872,"1":89.80865430831909} | 未改选 |
| 313 | C | Normal | {"F":89.7435986995697,"2":89.48220443725586,"0":89.7435986995697} | 未改选 |
| 314 | C | Normal | {"F":89.8837502002716,"1":89.72662258148193} | 未改选 |
| 323 | B | Elite | 75.58987760543823 | 未改选 |
| 335 | B | Elite | 87.0 | 未改选 |
| 343 | B | Normal | 90.42465567588806 | 未改选 |
| 351 | B | Normal | 90.81121361255646 | 未改选 |
| 352 | B | Normal | 90.83389902114868 | 未改选 |
| 366 | B | Normal | 82.57892870903015 | 未改选 |
| 367 | B | Normal | 85.16628748178482 | 未改选 |
| 385 | B | Normal | 87.0 | 未改选 |
| 401 | B | Elite | 81.0 | 未改选 |
