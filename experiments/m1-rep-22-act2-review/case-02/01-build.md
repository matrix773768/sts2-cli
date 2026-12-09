# case-02 · 局外构筑结果

自然 seed `4022710100` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 失物盒 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 同族小队（`THE_KIN_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 帝皇蟹（`KAISER_CRAB_BOSS`），从原生步骤 206 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 攻击药水 | 11/0/1 → 12/0/2 |
| 1 | 1 | (4, 1) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 64 → 70 HP | 64/80 · 99 金 · 攻击药水 | 70/80 · 114 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 2 | (5, 2) | 事件 `Wellspring` | 无 | 70/80 · 114 金 · 无 | 70/80 · 114 金 · 迅捷药水 | 13/0/2 → 13/0/2 |
| 1 | 3 | (4, 3) | 事件 `DenseVegetation` | 无 | 70/80 · 114 金 · 迅捷药水 | 62/80 · 202 金 · 迅捷药水 | 13/0/2 → 13/0/2 |
| 1 | 4 | (4, 4) | 事件 `ByrdonisNest` | 无 | 62/80 · 202 金 · 迅捷药水 | 69/87 · 202 金 · 迅捷药水 | 13/0/2 → 13/0/2 |
| 1 | 5 | (3, 5) | 弱怪 | 一群史莱姆（`SLIMES_WEAK`） 胜 69 → 68 HP | 69/87 · 202 金 · 迅捷药水 | 68/87 · 213 金 · 流动铜液 | 13/0/2 → 14/0/2 |
| 1 | 6 | (2, 6) | 营火 | 无 | 68/87 · 213 金 · 流动铜液 | 87/87 · 213 金 · 流动铜液 | 14/0/2 → 14/0/2 |
| 1 | 7 | (2, 7) | 商店 | 无 | 87/87 · 213 金 · 流动铜液 | 87/87 · 35 金 · 流动铜液、鲜血药水 | 14/0/2 → 16/0/2 |
| 1 | 8 | (3, 8) | 营火 | 无 | 87/87 · 35 金 · 流动铜液、鲜血药水 | 87/87 · 35 金 · 流动铜液 | 16/0/2 → 16/1/2 |
| 1 | 9 | (4, 9) | 无 | 无 | 87/87 · 68 金 · 流动铜液 | 87/87 · 68 金 · 流动铜液 | 16/1/2 → 16/1/3 |
| 1 | 10 | (5, 10) | 弱怪 | 毛绒伏地虫（`FUZZY_WURM_CRAWLER_WEAK`） 胜 87 → 87 HP | 87/87 · 68 金 · 流动铜液 | 87/87 · 80 金 · 无 | 16/1/3 → 17/1/3 |
| 1 | 11 | (5, 11) | 普通 | 红宝石劫掠者（`RUBY_RAIDERS_NORMAL`） 胜 87 → 87 HP | 87/87 · 80 金 · 无 | 87/87 · 92 金 · 预知之滴 | 17/1/3 → 18/1/3 |
| 1 | 12 | (4, 12) | 普通 | 密林爬虫（`OVERGROWTH_CRAWLERS`） 胜 87 → 79 HP | 87/87 · 92 金 · 预知之滴 | 79/87 · 104 金 · 明耀酊剂 | 18/1/3 → 19/1/3 |
| 1 | 13 | (3, 13) | 普通 | 方柱构装体（`CUBEX_CONSTRUCT_NORMAL`） 胜 79 → 84 HP | 79/87 · 104 金 · 明耀酊剂 | 84/87 · 112 金 · 能力药水 | 19/1/3 → 20/1/3 |
| 1 | 14 | (2, 14) | 普通 | 密林植物（`SNAPPING_JAXFRUIT_NORMAL`） 胜 84 → 79 HP | 84/87 · 112 金 · 能力药水 | 79/87 · 125 金 · 无 | 20/1/3 → 21/1/3 |
| 1 | 15 | (3, 15) | 营火 | 无 | 79/87 · 125 金 · 无 | 87/87 · 125 金 · 无 | 21/1/3 → 21/1/3 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 同族小队（`THE_KIN_BOSS`） 胜 87 → 34 HP | 87/87 · 125 金 · 无 | 76/87 · 200 金 · 无 | 21/1/3 → 22/1/3 |
| 2 | 16 | 无 | 无 | 无 | 76/87 · 200 金 · 无 | 76/87 · 200 金 · 无 | 22/1/4 → 22/1/4 |
| 2 | 17 | (4, 1) | 弱怪 | 外骨骼虫（`EXOSKELETONS_WEAK`） 胜 76 → 81 HP | 76/87 · 200 金 · 无 | 81/87 · 209 金 · 无 | 22/1/4 → 23/1/4 |
| 2 | 18 | (4, 2) | 商店 | 无 | 81/87 · 209 金 · 无 | 90/90 · 14 金 · 无 | 23/1/4 → 23/1/8 |
| 2 | 19 | (3, 3) | 商店 | 无 | 90/90 · 14 金 · 无 | 90/90 · 14 金 · 无 | 23/1/8 → 23/1/8 |
| 2 | 20 | (3, 4) | 事件 `Amalgamator` | 无 | 90/90 · 14 金 · 无 | 90/90 · 14 金 · 无 | 23/1/8 → 22/1/8 |
| 2 | 21 | (3, 5) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 90 → 89 HP | 90/90 · 14 金 · 无 | 94/95 · 23 金 · 无 | 22/1/8 → 23/1/8 |
| 2 | 22 | (2, 6) | 普通 | 虱虫之祖（`LOUSE_PROGENITOR_NORMAL`） 胜 95 → 56 HP | 94/95 · 23 金 · 无 | 56/95 · 35 金 · 再生药水 | 23/1/8 → 24/2/8 |
| 2 | 23 | (3, 7) | 普通 | 猎人杀手（`HUNTER_KILLER_NORMAL`） 胜 57 → 22 HP | 56/95 · 35 金 · 再生药水 | 22/95 · 47 金 · 无 | 24/2/8 → 25/3/8 |
| 2 | 24 | (4, 8) | 无 | 无 | 22/95 · 86 金 · 无 | 22/95 · 86 金 · 无 | 25/3/8 → 25/3/9 |
| 2 | 25 | (5, 9) | 营火 | 无 | 22/95 · 86 金 · 无 | 50/95 · 86 金 · 无 | 25/3/9 → 25/3/9 |
| 2 | 26 | (5, 10) | 普通 | 胧光怪（`THE_OBSCURA_NORMAL`） 胜 51 → 38 HP | 50/95 · 86 金 · 无 | 38/95 · 114 金 · 敏捷药水 | 25/3/9 → 26/3/9 |
| 2 | 27 | (5, 11) | 营火 | 无 | 38/95 · 114 金 · 敏捷药水 | 66/95 · 114 金 · 敏捷药水 | 26/3/9 → 26/3/9 |
| 2 | 28 | (4, 12) | 事件 `TheLanternKey` | 无 | 66/95 · 114 金 · 敏捷药水 | 66/95 · 214 金 · 敏捷药水 | 26/3/9 → 26/3/9 |
| 2 | 29 | (3, 13) | 普通 | 许多外骨骼虫（`EXOSKELETONS_NORMAL`） 胜 67 → 73 HP | 66/95 · 214 金 · 敏捷药水 | 73/95 · 240 金 · 迅捷药水 | 26/3/9 → 27/3/9 |
| 2 | 30 | (3, 14) | 营火 | 无 | 73/95 · 240 金 · 迅捷药水 | 95/95 · 240 金 · 迅捷药水 | 27/3/9 → 27/3/9 |
| 2 | 31 | (3, 15) | Boss | 帝皇蟹（`KAISER_CRAB_BOSS`） 死 95 → 0 HP | 95/95 · 240 金 · 迅捷药水 | 0/95 · 240 金 · 无 | 27/3/9 → 27/3/9 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 87/87，金币 125，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 34/87，金币 125，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 76/87，金币 200，药水 无，22 张牌 / 1 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、祭品（`Offering`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 22/95，金币 35，药水 无，24 张牌 / 2 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、祭品（`Offering`）〔费 0〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、踩踏（`Stomp`）+〔费 3，伤害字段 15〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 0〕、芒果？？？〔计数 0〕、小血瓶？？？〔计数 0〕、锚？？？〔计数 0〕、李家华夫饼？？？〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 95/95，金币 240，药水 0号 迅捷药水，27 张牌 / 3 张已升级，9 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕 ×2、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、祭品（`Offering`）〔费 0〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、踩踏（`Stomp`）+〔费 3，伤害字段 15〕、愤怒（`Anger`）+〔费 0，伤害字段 8〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 0〕、芒果？？？〔计数 0〕、小血瓶？？？〔计数 0〕、锚？？？〔计数 0〕、李家华夫饼？？？〔计数 0〕、招财异鱼〔计数 0〕

### 真实终止库存

第 2 幕 F31，HP 0/95，金币 240，药水 无，27 张牌 / 3 张已升级，9 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕 ×2、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、祭品（`Offering`）〔费 0〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、踩踏（`Stomp`）+〔费 3，伤害字段 15〕、愤怒（`Anger`）+〔费 0，伤害字段 8〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 0〕、芒果？？？〔计数 0〕、小血瓶？？？〔计数 0〕、锚？？？〔计数 0〕、李家华夫饼？？？〔计数 0〕、招财异鱼〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s3"></a>
### 卡奖 · 步 3 · 第 1 幕 F0

HP 64/80，金币 99，药水 0号 攻击药水，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | [跃跃欲试](../cards.md#card-expectafight) · 获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。 | 合法 | 0.611657 | 实际选择 |
| 1 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.558787 | 未选 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.541492 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.534882 | 未选 |

**实际结算** · 牌组 + 跃跃欲试〔费 3，格挡字段 15〕 ×1。

<a id="s12"></a>
### 卡奖 · 步 12 · 第 1 幕 F1

HP 70/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.542471 | 未选 |
| 1 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.436182 | 未选 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.621229 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.538447 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s42"></a>
### 卡奖 · 步 42 · 第 1 幕 F5

HP 68/87，金币 202，药水 无，13 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.521039 | 未选 |
| 1 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.469792 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.535050 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.515499 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s71"></a>
### 卡奖 · 步 71 · 第 1 幕 F10

HP 87/87，金币 68，药水 无，16 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.541935 | 未选 |
| 1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.563475 | 实际选择 |
| 2 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.530066 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.539980 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s82"></a>
### 卡奖 · 步 82 · 第 1 幕 F11

HP 87/87，金币 80，药水 无，17 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.489080 | 未选 |
| 1 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.550528 | 未选 |
| 2 | 狂怒（`RageCard`）〔费 0〕 | [狂怒](../cards.md#card-ragecard) · Rage (Uncommon, 0 energy, Self). Apply Rage power (gain block on attack). | 合法 | 0.631561 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.563531 | 未选 |

**实际结算** · 牌组 + 狂怒〔费 0〕 ×1。

<a id="s103"></a>
### 卡奖 · 步 103 · 第 1 幕 F12

HP 79/87，金币 92，药水 无，18 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.612992 | 未选 |
| 1 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.581700 | 未选 |
| 2 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.614044 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.595943 | 未选 |

**实际结算** · 牌组 + 暴走〔费 1，伤害字段 10〕 ×1。

<a id="s121"></a>
### 卡奖 · 步 121 · 第 1 幕 F13

HP 84/87，金币 104，药水 无，19 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 燃烧契约（`BurningPact`）〔费 1〕 | [燃烧契约](../cards.md#card-burningpact) | 合法 | 0.557647 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.641896 | 实际选择 |
| 2 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.531921 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.630196 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="s144"></a>
### 卡奖 · 步 144 · 第 1 幕 F14

HP 79/87，金币 112，药水 无，20 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.606985 | 实际选择 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.565252 | 未选 |
| 2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.529975 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.591389 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="s203"></a>
### 卡奖 · 步 203 · 第 1 幕 F16

HP 34/87，金币 125，药水 无，21 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 祭品（`Offering`）〔费 0〕 | [祭品](../cards.md#card-offering) · Offering (Rare, 0 energy, Exhaust). Lose 6 HP, gain 2 energy, draw 3. | 合法 | 0.382951 | 实际选择 |
| 1 | 势不可当（`JuggernautCard`）〔费 2〕 | [势不可当](../cards.md#card-juggernautcard) · Juggernaut (Rare, 2 energy, Power). Deal damage on block-gain. | 合法 | 0.225077 | 未选 |
| 2 | 好勇斗狠（`AggressionCard`）〔费 1〕 | [好勇斗狠](../cards.md#card-aggressioncard) · Aggression (Rare, 1 energy, Power). | 合法 | 0.354791 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.274359 | 未选 |

**实际结算** · 牌组 + 祭品〔费 0〕 ×1。

<a id="s218"></a>
### 卡奖 · 步 218 · 第 2 幕 F17

HP 81/87，金币 200，药水 无，22 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2、祭品

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.966243 | 实际选择 |
| 1 | 燃烧契约（`BurningPact`）+〔费 1〕 | [燃烧契约](../cards.md#card-burningpact) | 合法 | 0.952680 | 未选 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.963656 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.952871 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s249"></a>
### 卡奖 · 步 249 · 第 2 幕 F21

HP 89/90，金币 14，药水 无，22 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2、祭品、与我一战！、究极打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 狂怒（`RageCard`）+〔费 0〕 | [狂怒](../cards.md#card-ragecard) · Rage (Uncommon, 0 energy, Self). Apply Rage power (gain block on attack). | 合法 | 0.994009 | 未选 |
| 1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.994450 | 实际选择 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.993027 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.993044 | 未选 |

**实际结算** · 牌组 + 飞剑回旋镖〔费 1，伤害字段 3〕 ×1。

<a id="s283"></a>
### 卡奖 · 步 283 · 第 2 幕 F22

HP 56/95，金币 23，药水 无，23 张牌 / 1 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2、祭品、与我一战！、究极打击、飞剑回旋镖

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.992107 | 未选 |
| 1 | 踩踏（`Stomp`）+〔费 3，伤害字段 15〕 | [踩踏](../cards.md#card-stomp) · Stomp (Uncommon, 3 energy, `AllEnemies` 12 damage). | 合法 | 0.994674 | 实际选择 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.992831 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.991574 | 未选 |

**实际结算** · 牌组 + 踩踏+〔费 3，伤害字段 15〕 ×1。

<a id="s309"></a>
### 卡奖 · 步 309 · 第 2 幕 F23

HP 22/95，金币 35，药水 无，24 张牌 / 2 张已升级，8 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2、祭品、与我一战！、究极打击、飞剑回旋镖、踩踏+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.976907 | 未选 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.981958 | 未选 |
| 2 | 愤怒（`Anger`）+〔费 0，伤害字段 8〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.983817 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.981331 | 未选 |

**实际结算** · 牌组 + 愤怒+〔费 0，伤害字段 8〕 ×1。

<a id="s332"></a>
### 卡奖 · 步 332 · 第 2 幕 F26

HP 38/95，金币 86，药水 无，25 张牌 / 3 张已升级，9 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠、预备打击、狂怒、暴走、突破 ×2、祭品、与我一战！、究极打击、飞剑回旋镖、踩踏+、愤怒+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | [劫掠](../cards.md#card-pillage) | 合法 | 0.988911 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.987639 | 未选 |
| 2 | 放血（`Bloodletting`）〔费 0〕 | [放血](../cards.md#card-bloodletting) · Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy. | 合法 | 0.985324 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.987728 | 未选 |

**实际结算** · 金币 86 → 101 · 牌组 + 劫掠〔费 1，伤害字段 6〕 ×1。

<a id="s351"></a>
### 卡奖 · 步 351 · 第 2 幕 F29

HP 73/95，金币 214，药水 无，26 张牌 / 3 张已升级，9 件遗物。

**选前牌组** · 打击 ×3、防御 ×4、痛击、进阶之灾、跃跃欲试+〔附魔 Imbued=1〕、愤怒、熔融之拳、完美打击、劫掠 ×2、预备打击、狂怒、暴走、突破 ×2、祭品、与我一战！、究极打击、飞剑回旋镖、踩踏+、愤怒+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.996784 | 实际选择 |
| 1 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.995735 | 未选 |
| 2 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | [跃跃欲试](../cards.md#card-expectafight) · 获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。 | 合法 | 0.996162 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.996493 | 未选 |

**实际结算** · 金币 214 → 229 · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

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

- **可选** · `TakeReward { idx: 0 }` · Potion/AttackPotion、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Potion/AttackPotion、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s2"></a>
### 步 2 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 0号 攻击药水，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s11"></a>
### 步 11 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s13"></a>
### 步 13 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 99 → 114

<a id="s15"></a>
### 步 15 · 第 1 幕 F2 · 事件 `Wellspring`

HP 70/80，金币 114，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · bottle · Gain a random potion.、`EventChoice { idx: 1 }` · bathe · Remove 1 card, gain Guilty curse.
- **实际** · `EventChoice { idx: 0 }` · bottle · Gain a random potion.
- **结算** · 公开库存相同

<a id="s16"></a>
### 步 16 · 第 1 幕 F2 · 战后奖励

HP 70/80，金币 114，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/SwiftPotion、`SkipReward { idx: 0 }` · Potion/SwiftPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Potion/SwiftPotion
- **结算** · 药水 无 → 迅捷药水

<a id="s18"></a>
### 步 18 · 第 1 幕 F3 · 事件 `DenseVegetation`

HP 70/80，金币 114，药水 0号 迅捷药水，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · trudge_on · Take 8 damage, gain 61-99 gold、`EventChoice { idx: 1 }` · rest · Heal, then fight、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · trudge_on · Take 8 damage, gain 61-99 gold
- **结算** · HP 70 → 62 · 金币 114 → 202

<a id="s20"></a>
### 步 20 · 第 1 幕 F4 · 事件 `ByrdonisNest`

HP 62/80，金币 202，药水 0号 迅捷药水，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · eat · +7 Max HP、`EventChoice { idx: 1 }` · take · Gain Byrdonis Egg card、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · eat · +7 Max HP
- **结算** · HP 62 → 69 · 最大 HP 80 → 87

<a id="s41"></a>
### 步 41 · 第 1 幕 F5 · 战后奖励

HP 68/87，金币 202，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/LiquidBronze、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/LiquidBronze、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s43"></a>
### 步 43 · 第 1 幕 F5 · 战后奖励

HP 68/87，金币 202，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/LiquidBronze、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/LiquidBronze、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/LiquidBronze
- **结算** · 药水 无 → 流动铜液

<a id="s44"></a>
### 步 44 · 第 1 幕 F5 · 战后奖励

HP 68/87，金币 202，药水 0号 流动铜液，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 202 → 213

<a id="s46"></a>
### 步 46 · 第 1 幕 F6 · 营火

HP 68/87，金币 213，药水 0号 流动铜液，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 68 → 87

<a id="s48"></a>
### 步 48 · 第 1 幕 F7 · 商店

HP 87/87，金币 213，药水 0号 流动铜液，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 78 | 可买 |  |
| cards/1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 48 | 可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 51 | 可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 50 | 可买 |  |
| cards/4 | 岩石铠甲（`StoneArmor`）〔费 1〕 | 38 | 可买 | 特价 |
| cards/5 | 净化（`Purity`）〔费 0〕 | 84 | 可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 167 | 可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 183 | 可买 |  |
| relics/1 | 冰淇淋（`IceCream`） | 246 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 172 | 可买 |  |
| potions/0 | 幸运补剂（`LuckyTonic`） | 98 | 可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 50 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 13 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 78 金币、`ShopBuyCard { idx: 1 }` · 完美打击〔费 2，伤害字段 6〕 · 48 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 岩石铠甲〔费 1〕 · 38 金币、`ShopBuyCard { idx: 5 }` · 净化〔费 0〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 劫难〔费 3〕 · 167 金币、`ShopBuyRelic { idx: 0 }` · 准备背包 · 183 金币、`ShopBuyRelic { idx: 2 }` · 肮脏地毯 · 172 金币、`ShopBuyPotion { idx: 0 }` · 幸运补剂 · 98 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 52 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 跃跃欲试〔费 3，格挡字段 15〕、`ShopRemoveCard { deck_idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 熔融之拳〔费 1，伤害字段 10〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 1 }` · 完美打击〔费 2，伤害字段 6〕 · 48 金币
- **结算** · 金币 213 → 165 · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1

<a id="s49"></a>
### 步 49 · 第 1 幕 F7 · 商店

HP 87/87，金币 165，药水 0号 流动铜液，15 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 78 | 可买 |  |
| cards/1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 51 | 可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 50 | 可买 |  |
| cards/4 | 岩石铠甲（`StoneArmor`）〔费 1〕 | 38 | 可买 | 特价 |
| cards/5 | 净化（`Purity`）〔费 0〕 | 84 | 可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 167 | 当前不可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 183 | 当前不可买 |  |
| relics/1 | 冰淇淋（`IceCream`） | 246 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 172 | 当前不可买 |  |
| potions/0 | 幸运补剂（`LuckyTonic`） | 98 | 可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 50 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 14 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 岩石铠甲〔费 1〕 · 38 金币、`ShopBuyCard { idx: 5 }` · 净化〔费 0〕 · 84 金币、`ShopBuyPotion { idx: 0 }` · 幸运补剂 · 98 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 52 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 跃跃欲试〔费 3，格挡字段 15〕、`ShopRemoveCard { deck_idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 14 }` · 完美打击〔费 2，伤害字段 6〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 78 金币
- **结算** · 金币 165 → 87 · 牌组 + 劫掠〔费 1，伤害字段 6〕 ×1

<a id="s50"></a>
### 步 50 · 第 1 幕 F7 · 商店

HP 87/87，金币 87，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 51 | 可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 50 | 可买 |  |
| cards/4 | 岩石铠甲（`StoneArmor`）〔费 1〕 | 38 | 可买 | 特价 |
| cards/5 | 净化（`Purity`）〔费 0〕 | 84 | 可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 167 | 当前不可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 183 | 当前不可买 |  |
| relics/1 | 冰淇淋（`IceCream`） | 246 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 172 | 当前不可买 |  |
| potions/0 | 幸运补剂（`LuckyTonic`） | 98 | 当前不可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 50 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 51 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 岩石铠甲〔费 1〕 · 38 金币、`ShopBuyCard { idx: 5 }` · 净化〔费 0〕 · 84 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 52 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyPotion { idx: 2 }` · 鲜血药水 · 52 金币
- **结算** · 金币 87 → 35 · 药水 流动铜液 → 流动铜液、鲜血药水

<a id="s51"></a>
### 步 51 · 第 1 幕 F7 · 商店

HP 87/87，金币 35，药水 0号 流动铜液、1号 鲜血药水，16 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 51 | 当前不可买 |  |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 50 | 当前不可买 |  |
| cards/4 | 岩石铠甲（`StoneArmor`）〔费 1〕 | 38 | 当前不可买 | 特价 |
| cards/5 | 净化（`Purity`）〔费 0〕 | 84 | 当前不可买 |  |
| cards/6 | 劫难（`CalamityCard`）〔费 3〕 | 167 | 当前不可买 |  |
| relics/0 | 准备背包（`BagOfPreparation`） | 183 | 当前不可买 |  |
| relics/1 | 冰淇淋（`IceCream`） | 246 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 172 | 当前不可买 |  |
| potions/0 | 幸运补剂（`LuckyTonic`） | 98 | 当前不可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 50 | 当前不可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`UsePotionOutOfCombat { potion_slot: 1 }`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s53"></a>
### 步 53 · 第 1 幕 F8 · 营火

HP 87/87，金币 35，药水 0号 流动铜液、1号 鲜血药水，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`UsePotionOutOfCombat { potion_slot: 1 }`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 1 }`
- **结算** · 药水 流动铜液、鲜血药水 → 流动铜液

<a id="s54"></a>
### 步 54 · 第 1 幕 F8 · 营火

HP 87/87，金币 35，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s55"></a>
### 步 55 · 第 1 幕 F8 · 营火

HP 87/87，金币 35，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 跃跃欲试〔费 3，格挡字段 15〕、`SmithCard { idx: 12 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 13 }` · 熔融之拳〔费 1，伤害字段 10〕、`SmithCard { idx: 14 }` · 完美打击〔费 2，伤害字段 6〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕
- **结算** · 牌组 − 跃跃欲试〔费 3，格挡字段 15〕 ×1、+ 跃跃欲试+〔费 3，格挡字段 20〕 ×1

<a id="s57"></a>
### 步 57 · 第 1 幕 F9 · 战后奖励

HP 87/87，金币 68，药水 0号 流动铜液，16 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/FestivePopper、`SkipReward { idx: 0 }` · Chest/FestivePopper、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/FestivePopper
- **结算** · 遗物 节日拉炮 无 → (None, True)

<a id="s70"></a>
### 步 70 · 第 1 幕 F10 · 战后奖励

HP 87/87，金币 68，药水 无，16 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s72"></a>
### 步 72 · 第 1 幕 F10 · 战后奖励

HP 87/87，金币 68，药水 无，17 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 68 → 80

<a id="s81"></a>
### 步 81 · 第 1 幕 F11 · 战后奖励

HP 87/87，金币 80，药水 无，17 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s83"></a>
### 步 83 · 第 1 幕 F11 · 战后奖励

HP 87/87，金币 80，药水 无，18 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/DropletOfPrecognition、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/DropletOfPrecognition、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DropletOfPrecognition
- **结算** · 药水 无 → 预知之滴

<a id="s84"></a>
### 步 84 · 第 1 幕 F11 · 战后奖励

HP 87/87，金币 80，药水 0号 预知之滴，18 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 80 → 92

<a id="s102"></a>
### 步 102 · 第 1 幕 F12 · 战后奖励

HP 79/87，金币 92，药水 无，18 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/RadiantTincture、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/RadiantTincture、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s104"></a>
### 步 104 · 第 1 幕 F12 · 战后奖励

HP 79/87，金币 92，药水 无，19 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/RadiantTincture、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/RadiantTincture、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/RadiantTincture
- **结算** · 药水 无 → 明耀酊剂

<a id="s105"></a>
### 步 105 · 第 1 幕 F12 · 战后奖励

HP 79/87，金币 92，药水 0号 明耀酊剂，19 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 92 → 104

<a id="s120"></a>
### 步 120 · 第 1 幕 F13 · 战后奖励

HP 84/87，金币 104，药水 无，19 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s122"></a>
### 步 122 · 第 1 幕 F13 · 战后奖励

HP 84/87，金币 104，药水 无，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/PowerPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowerPotion
- **结算** · 药水 无 → 能力药水

<a id="s123"></a>
### 步 123 · 第 1 幕 F13 · 战后奖励

HP 84/87，金币 104，药水 0号 能力药水，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 104 → 112

<a id="s143"></a>
### 步 143 · 第 1 幕 F14 · 战后奖励

HP 79/87，金币 112，药水 无，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s145"></a>
### 步 145 · 第 1 幕 F14 · 战后奖励

HP 79/87，金币 112，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 112 → 125

<a id="s147"></a>
### 步 147 · 第 1 幕 F15 · 营火

HP 79/87，金币 125，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 79 → 87

<a id="s202"></a>
### 步 202 · 第 1 幕 F16 · 战后奖励

HP 34/87，金币 125，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s204"></a>
### 步 204 · 第 1 幕 F16 · 战后奖励

HP 34/87，金币 125，药水 无，22 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 34 → 76 · 金币 125 → 200

<a id="s205"></a>
### 步 205 · 第 1 幕 F16 · Boss 奖励

HP 76/87，金币 200，药水 无，22 张牌 / 1 张已升级，3 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 浮木、`PickBossRelic { idx: 2 }` · 欧洛巴斯之触
- **实际** · `PickBossRelic { idx: 0 }` · 放电异虾
- **结算** · 遗物 放电异虾 无 → (None, True)

<a id="s206"></a>
### 步 206 · 第 2 幕 F16 · 地图

HP 76/87，金币 200，药水 无，22 张牌 / 1 张已升级，4 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 跃跃欲试+〔费 3，格挡字段 20〕 ×1、+ 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕 ×1

<a id="s217"></a>
### 步 217 · 第 2 幕 F17 · 战后奖励

HP 81/87，金币 200，药水 无，22 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s219"></a>
### 步 219 · 第 2 幕 F17 · 战后奖励

HP 81/87，金币 200，药水 无，23 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 200 → 209

<a id="s221"></a>
### 步 221 · 第 2 幕 F18 · 商店

HP 81/87，金币 209，药水 无，23 张牌 / 1 张已升级，4 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 小血瓶？？？（`FakeBloodVial`） | 48 | 可买 |  |
| relics/1 | 异蛇之眼？？？（`FakeSneckoEye`） | 49 | 可买 |  |
| relics/2 | 打击木偶？？？（`FakeStrikeDummy`） | 51 | 可买 |  |
| relics/3 | 芒果？？？（`FakeMango`） | 47 | 可买 |  |
| relics/4 | 李家华夫饼？？？（`FakeLeesWaffle`） | 49 | 可买 |  |
| relics/5 | 锚？？？（`FakeAnchor`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 小血瓶？？？ · 48 金币、`ShopBuyRelic { idx: 1 }` · 异蛇之眼？？？ · 49 金币、`ShopBuyRelic { idx: 2 }` · 打击木偶？？？ · 51 金币、`ShopBuyRelic { idx: 3 }` · 芒果？？？ · 47 金币、`ShopBuyRelic { idx: 4 }` · 李家华夫饼？？？ · 49 金币、`ShopBuyRelic { idx: 5 }` · 锚？？？ · 51 金币、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 3 }` · 芒果？？？ · 47 金币
- **结算** · HP 81 → 84 · 最大 HP 87 → 90 · 金币 209 → 162 · 遗物 芒果？？？ 无 → (None, True)

<a id="s222"></a>
### 步 222 · 第 2 幕 F18 · 商店

HP 84/90，金币 162，药水 无，23 张牌 / 1 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 小血瓶？？？（`FakeBloodVial`） | 48 | 可买 |  |
| relics/1 | 异蛇之眼？？？（`FakeSneckoEye`） | 49 | 可买 |  |
| relics/2 | 打击木偶？？？（`FakeStrikeDummy`） | 51 | 可买 |  |
| relics/3 | 芒果？？？（`FakeMango`） | 999999 | 当前不可买 |  |
| relics/4 | 李家华夫饼？？？（`FakeLeesWaffle`） | 49 | 可买 |  |
| relics/5 | 锚？？？（`FakeAnchor`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 小血瓶？？？ · 48 金币、`ShopBuyRelic { idx: 1 }` · 异蛇之眼？？？ · 49 金币、`ShopBuyRelic { idx: 2 }` · 打击木偶？？？ · 51 金币、`ShopBuyRelic { idx: 4 }` · 李家华夫饼？？？ · 49 金币、`ShopBuyRelic { idx: 5 }` · 锚？？？ · 51 金币、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 0 }` · 小血瓶？？？ · 48 金币
- **结算** · 金币 162 → 114 · 遗物 小血瓶？？？ 无 → (None, True)

<a id="s223"></a>
### 步 223 · 第 2 幕 F18 · 商店

HP 84/90，金币 114，药水 无，23 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 小血瓶？？？（`FakeBloodVial`） | 999999 | 当前不可买 |  |
| relics/1 | 异蛇之眼？？？（`FakeSneckoEye`） | 49 | 可买 |  |
| relics/2 | 打击木偶？？？（`FakeStrikeDummy`） | 51 | 可买 |  |
| relics/3 | 芒果？？？（`FakeMango`） | 999999 | 当前不可买 |  |
| relics/4 | 李家华夫饼？？？（`FakeLeesWaffle`） | 49 | 可买 |  |
| relics/5 | 锚？？？（`FakeAnchor`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 1 }` · 异蛇之眼？？？ · 49 金币、`ShopBuyRelic { idx: 2 }` · 打击木偶？？？ · 51 金币、`ShopBuyRelic { idx: 4 }` · 李家华夫饼？？？ · 49 金币、`ShopBuyRelic { idx: 5 }` · 锚？？？ · 51 金币、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 5 }` · 锚？？？ · 51 金币
- **结算** · 金币 114 → 63 · 遗物 锚？？？ 无 → (None, True)

<a id="s224"></a>
### 步 224 · 第 2 幕 F18 · 商店

HP 84/90，金币 63，药水 无，23 张牌 / 1 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 小血瓶？？？（`FakeBloodVial`） | 999999 | 当前不可买 |  |
| relics/1 | 异蛇之眼？？？（`FakeSneckoEye`） | 49 | 可买 |  |
| relics/2 | 打击木偶？？？（`FakeStrikeDummy`） | 51 | 可买 |  |
| relics/3 | 芒果？？？（`FakeMango`） | 999999 | 当前不可买 |  |
| relics/4 | 李家华夫饼？？？（`FakeLeesWaffle`） | 49 | 可买 |  |
| relics/5 | 锚？？？（`FakeAnchor`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 1 }` · 异蛇之眼？？？ · 49 金币、`ShopBuyRelic { idx: 2 }` · 打击木偶？？？ · 51 金币、`ShopBuyRelic { idx: 4 }` · 李家华夫饼？？？ · 49 金币、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 4 }` · 李家华夫饼？？？ · 49 金币
- **结算** · HP 84 → 90 · 金币 63 → 14 · 遗物 李家华夫饼？？？ 无 → (None, True)

<a id="s225"></a>
### 步 225 · 第 2 幕 F18 · 商店

HP 90/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 小血瓶？？？（`FakeBloodVial`） | 999999 | 当前不可买 |  |
| relics/1 | 异蛇之眼？？？（`FakeSneckoEye`） | 49 | 当前不可买 |  |
| relics/2 | 打击木偶？？？（`FakeStrikeDummy`） | 51 | 当前不可买 |  |
| relics/3 | 芒果？？？（`FakeMango`） | 999999 | 当前不可买 |  |
| relics/4 | 李家华夫饼？？？（`FakeLeesWaffle`） | 999999 | 当前不可买 |  |
| relics/5 | 锚？？？（`FakeAnchor`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s227"></a>
### 步 227 · 第 2 幕 F19 · 商店

HP 90/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | 48 | 当前不可买 |  |
| cards/1 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | 26 | 当前不可买 | 特价 |
| cards/2 | 燃烧契约（`BurningPact`）〔费 1〕 | 72 | 当前不可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 49 | 当前不可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 76 | 当前不可买 |  |
| cards/5 | 探寻打击（`SeekerStrike`）〔费 1，伤害字段 9〕 | 85 | 当前不可买 |  |
| cards/6 | 未掘宝石（`HiddenGem`）〔费 1〕 | 179 | 当前不可买 |  |
| relics/0 | 双截棍（`Nunchaku`） | 255 | 当前不可买 |  |
| relics/1 | 餐券（`MealTicket`） | 199 | 当前不可买 |  |
| relics/2 | 面包（`Bread`） | 218 | 当前不可买 |  |
| potions/0 | 再生药水（`RegenPotion`） | 75 | 当前不可买 |  |
| potions/1 | 虚弱药水（`WeakPotion`） | 48 | 当前不可买 |  |
| potions/2 | 能量药水（`EnergyPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s229"></a>
### 步 229 · 第 2 幕 F20 · 事件 `Amalgamator`

HP 90/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · combine_strikes · Remove 2 Strikes, gain Ultimate Strike、`EventChoice { idx: 1 }` · combine_defends · Remove 2 Defends, gain Ultimate Defend
- **实际** · `EventChoice { idx: 0 }` · combine_strikes · Remove 2 Strikes, gain Ultimate Strike
- **结算** · 公开库存相同

<a id="s230"></a>
### 步 230 · 第 2 幕 F20 · 地图

HP 90/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **实际** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 公开库存相同

<a id="s231"></a>
### 步 231 · 第 2 幕 F20 · 地图

HP 90/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`RemoveDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕
- **实际** · `RemoveDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×2、+ 究极打击〔费 1，伤害字段 14〕 ×1

<a id="s248"></a>
### 步 248 · 第 2 幕 F21 · 战后奖励

HP 89/90，金币 14，药水 无，22 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/FruitJuice、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/FruitJuice、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s250"></a>
### 步 250 · 第 2 幕 F21 · 战后奖励

HP 89/90，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/FruitJuice、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/FruitJuice、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FruitJuice
- **结算** · 药水 无 → 果汁

<a id="s251"></a>
### 步 251 · 第 2 幕 F21 · 战后奖励

HP 89/90，金币 14，药水 0号 果汁，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 0 }`
- **结算** · HP 89 → 94 · 最大 HP 90 → 95 · 药水 果汁 → 无

<a id="s252"></a>
### 步 252 · 第 2 幕 F21 · 战后奖励

HP 94/95，金币 14，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 14 → 23

<a id="s282"></a>
### 步 282 · 第 2 幕 F22 · 战后奖励

HP 56/95，金币 23，药水 无，23 张牌 / 1 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/RegenPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/RegenPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s284"></a>
### 步 284 · 第 2 幕 F22 · 战后奖励

HP 56/95，金币 23，药水 无，24 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/RegenPotion、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/RegenPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/RegenPotion
- **结算** · 药水 无 → 再生药水

<a id="s285"></a>
### 步 285 · 第 2 幕 F22 · 战后奖励

HP 56/95，金币 23，药水 0号 再生药水，24 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 23 → 35

<a id="s308"></a>
### 步 308 · 第 2 幕 F23 · 战后奖励

HP 22/95，金币 35，药水 无，24 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s310"></a>
### 步 310 · 第 2 幕 F23 · 战后奖励

HP 22/95，金币 35，药水 无，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 35 → 47

<a id="s312"></a>
### 步 312 · 第 2 幕 F24 · 战后奖励

HP 22/95，金币 86，药水 无，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/LuckyFysh、`SkipReward { idx: 0 }` · Chest/LuckyFysh、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/LuckyFysh
- **结算** · 遗物 招财异鱼 无 → (None, True)

<a id="s314"></a>
### 步 314 · 第 2 幕 F25 · 营火

HP 22/95，金币 86，药水 无，25 张牌 / 3 张已升级，9 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 22 → 50

<a id="s331"></a>
### 步 331 · 第 2 幕 F26 · 战后奖励

HP 38/95，金币 86，药水 无，25 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s333"></a>
### 步 333 · 第 2 幕 F26 · 战后奖励

HP 38/95，金币 101，药水 无，26 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DexterityPotion
- **结算** · 药水 无 → 敏捷药水

<a id="s334"></a>
### 步 334 · 第 2 幕 F26 · 战后奖励

HP 38/95，金币 101，药水 0号 敏捷药水，26 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 101 → 114

<a id="s336"></a>
### 步 336 · 第 2 幕 F27 · 营火

HP 38/95，金币 114，药水 0号 敏捷药水，26 张牌 / 3 张已升级，9 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 38 → 66

<a id="s338"></a>
### 步 338 · 第 2 幕 F28 · 事件 `TheLanternKey`

HP 66/95，金币 114，药水 0号 敏捷药水，26 张牌 / 3 张已升级，9 件遗物。

- **可选** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.、`EventChoice { idx: 1 }` · keep_key · Fight for Lantern Key card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.
- **结算** · 金币 114 → 214

<a id="s350"></a>
### 步 350 · 第 2 幕 F29 · 战后奖励

HP 73/95，金币 214，药水 无，26 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/SwiftPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/SwiftPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s352"></a>
### 步 352 · 第 2 幕 F29 · 战后奖励

HP 73/95，金币 229，药水 无，27 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/SwiftPotion、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/SwiftPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/SwiftPotion
- **结算** · 药水 无 → 迅捷药水

<a id="s353"></a>
### 步 353 · 第 2 幕 F29 · 战后奖励

HP 73/95，金币 229，药水 0号 迅捷药水，27 张牌 / 3 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 229 → 240

<a id="s355"></a>
### 步 355 · 第 2 幕 F30 · 营火

HP 73/95，金币 240，药水 0号 迅捷药水，27 张牌 / 3 张已升级，9 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 73 → 95

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 4 | 1 | 0 | 幕入口 | (1, 1) 普通战斗（精英 7、营火 8、商店 3、未知 8） · logit 2.2578 / (4, 1) 普通战斗（精英 7、营火 6、商店 2、未知 8） · logit 2.3996 | (4, 1) |
| 14 | 1 | 1 | [4, 1] | (5, 2) 未知（精英 7、营火 6、商店 2、未知 8） · logit 3.7117 | (5, 2) |
| 17 | 1 | 2 | [5, 2] | (4, 3) 未知（精英 7、营火 6、商店 2、未知 7） · logit 6.1885 / (5, 3) 普通战斗（精英 7、营火 6、商店 2、未知 5） · logit 0.4967 | (4, 3) |
| 19 | 1 | 3 | [4, 3] | (3, 4) 普通战斗（精英 6、营火 6、商店 2、未知 5） · logit 1.3104 / (4, 4) 未知（精英 7、营火 6、商店 2、未知 5） · logit 1.6447 | (4, 4) |
| 21 | 1 | 4 | [4, 4] | (3, 5) 普通战斗（精英 7、营火 6、商店 2、未知 4） · logit 0.5235 | (3, 5) |
| 45 | 1 | 5 | [3, 5] | (2, 6) 营火（精英 6、营火 6、商店 2、未知 4） · logit 14.0380 / (3, 6) 精英（精英 6、营火 4、商店 2、未知 4） · logit -5.3425 | (2, 6) |
| 47 | 1 | 6 | [2, 6] | (1, 7) 普通战斗（精英 6、营火 4、商店 1、未知 4） · logit -1.5111 / (2, 7) 商店（精英 5、营火 4、商店 2、未知 4） · logit 8.1554 | (2, 7) |
| 52 | 1 | 7 | [2, 7] | (1, 8) 精英（精英 5、营火 3、商店 1、未知 4） · logit -5.6655 / (3, 8) 营火（精英 1、营火 2、商店 0、未知 0） · logit 10.4987 | (3, 8) |
| 56 | 1 | 8 | [3, 8] | (4, 9) 宝箱（精英 1、营火 1、商店 0、未知 0） · logit 1.3132 | (4, 9) |
| 58 | 1 | 9 | [4, 9] | (5, 10) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -0.7727 | (5, 10) |
| 73 | 1 | 10 | [5, 10] | (5, 11) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -1.2782 | (5, 11) |
| 85 | 1 | 11 | [5, 11] | (4, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -3.9663 | (4, 12) |
| 106 | 1 | 12 | [4, 12] | (3, 13) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -0.3887 | (3, 13) |
| 124 | 1 | 13 | [3, 13] | (2, 14) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 2.3724 / (3, 14) 精英（精英 1、营火 1、商店 0、未知 0） · logit -0.7081 | (2, 14) |
| 146 | 1 | 14 | [2, 14] | (3, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 3.2328 | (3, 15) |
| 148 | 1 | 15 | [3, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.2256 | (3, 16) |
| 207 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 7、营火 9、商店 2、未知 8） · logit 0.9096 / (1, 1) 普通战斗（精英 7、营火 9、商店 1、未知 9） · logit 2.9032 / (3, 1) 普通战斗（精英 7、营火 9、商店 1、未知 8） · logit 2.0530 / (4, 1) 普通战斗（精英 5、营火 6、商店 2、未知 7） · logit 3.4137 | (4, 1) |
| 220 | 2 | 17 | [4, 1] | (4, 2) 未知（精英 5、营火 6、商店 2、未知 7） · logit 5.6183 | (4, 2) |
| 226 | 2 | 18 | [4, 2] | (3, 3) 商店（精英 5、营火 6、商店 2、未知 6） · logit 6.4475 | (3, 3) |
| 228 | 2 | 19 | [3, 3] | (3, 4) 未知（精英 5、营火 6、商店 1、未知 6） · logit 1.9248 / (4, 4) 普通战斗（精英 5、营火 6、商店 1、未知 5） · logit -1.3452 | (3, 4) |
| 232 | 2 | 20 | [3, 4] | (3, 5) 普通战斗（精英 5、营火 6、商店 1、未知 5） · logit -3.2832 | (3, 5) |
| 253 | 2 | 21 | [3, 5] | (2, 6) 普通战斗（精英 4、营火 6、商店 1、未知 5） · logit 1.1610 / (3, 6) 精英（精英 5、营火 6、商店 1、未知 5） · logit -4.4815 | (2, 6) |
| 286 | 2 | 22 | [2, 6] | (3, 7) 普通战斗（精英 4、营火 6、商店 1、未知 5） · logit 3.8000 | (3, 7) |
| 311 | 2 | 23 | [3, 7] | (3, 8) 宝箱（精英 4、营火 4、商店 1、未知 5） · logit 6.1839 / (4, 8) 宝箱（精英 0、营火 3、商店 0、未知 1） · logit 8.9526 | (4, 8) |
| 313 | 2 | 24 | [4, 8] | (5, 9) 营火（精英 0、营火 3、商店 0、未知 1） · logit 4.1644 | (5, 9) |
| 315 | 2 | 25 | [5, 9] | (5, 10) 普通战斗（精英 0、营火 2、商店 0、未知 1） · logit 3.5825 | (5, 10) |
| 335 | 2 | 26 | [5, 10] | (5, 11) 营火（精英 0、营火 2、商店 0、未知 1） · logit 14.5484 | (5, 11) |
| 337 | 2 | 27 | [5, 11] | (4, 12) 未知（精英 0、营火 1、商店 0、未知 1） · logit 1.3800 | (4, 12) |
| 339 | 2 | 28 | [4, 12] | (3, 13) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 4.9963 | (3, 13) |
| 354 | 2 | 29 | [3, 13] | (3, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.7307 | (3, 14) |
| 356 | 2 | 30 | [3, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -2.8111 | (3, 15) |
