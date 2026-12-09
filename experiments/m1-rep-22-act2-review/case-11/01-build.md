# case-11 · 局外构筑结果

自然 seed `4022710796` · 第一幕 通过，F16 · 第二幕 死亡，F28 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 万花筒 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 墨影幻灵（`VANTOM_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 知识恶魔（`KNOWLEDGE_DEMON_BOSS`），从原生步骤 179 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 13/0/2 |
| 1 | 1 | (0, 1) | 弱怪 | 一群史莱姆（`SLIMES_WEAK`） 胜 64 → 61 HP | 64/80 · 99 金 · 无 | 61/80 · 114 金 · 无 | 13/0/2 → 14/0/2 |
| 1 | 2 | (0, 2) | 事件 `RoomFullOfCheese` | 无 | 61/80 · 114 金 · 无 | 61/80 · 114 金 · 无 | 14/0/2 → 16/0/2 |
| 1 | 3 | (0, 3) | 弱怪 | 一只落单的小啃兽（`NIBBITS_WEAK`） 胜 61 → 62 HP | 61/80 · 114 金 · 无 | 62/80 · 123 金 · 熔炉的祝福 | 16/0/2 → 16/0/2 |
| 1 | 4 | (0, 4) | 事件 `TheLegendsWereTrue` | 无 | 62/80 · 123 金 · 熔炉的祝福 | 54/80 · 123 金 · 熔炉的祝福、果汁 | 16/0/2 → 16/0/2 |
| 1 | 5 | (0, 5) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 54 → 65 HP | 54/80 · 123 金 · 熔炉的祝福、果汁 | 65/85 · 131 金 · 癫狂之触 | 16/0/2 → 17/0/2 |
| 1 | 6 | (1, 6) | 营火 | 无 | 65/85 · 131 金 · 癫狂之触 | 85/85 · 131 金 · 癫狂之触 | 17/0/2 → 17/0/2 |
| 1 | 7 | (1, 7) | 事件 `Wellspring` | 无 | 85/85 · 131 金 · 癫狂之触 | 85/85 · 131 金 · 癫狂之触、欧洛巴斯之酸 | 17/0/2 → 17/0/2 |
| 1 | 8 | (0, 8) | 营火 | 无 | 85/85 · 131 金 · 癫狂之触、欧洛巴斯之酸 | 85/85 · 131 金 · 癫狂之触、欧洛巴斯之酸 | 17/0/2 → 17/1/2 |
| 1 | 9 | (1, 9) | 无 | 无 | 85/85 · 164 金 · 癫狂之触、欧洛巴斯之酸 | 85/85 · 164 金 · 癫狂之触、欧洛巴斯之酸 | 17/1/2 → 17/1/3 |
| 1 | 10 | (1, 10) | 营火 | 无 | 85/85 · 164 金 · 癫狂之触、欧洛巴斯之酸 | 85/85 · 164 金 · 癫狂之触、欧洛巴斯之酸 | 17/1/3 → 17/2/3 |
| 1 | 11 | (2, 11) | 普通 | 两只小啃兽（`NIBBITS_NORMAL`） 胜 85 → 78 HP | 85/85 · 164 金 · 癫狂之触、欧洛巴斯之酸 | 78/85 · 172 金 · 无 | 17/2/3 → 18/2/3 |
| 1 | 12 | (2, 12) | 精英 | 旧日雕像（`BYGONE_EFFIGY_ELITE`） 胜 78 → 39 HP | 78/85 · 172 金 · 无 | 39/85 · 203 金 · 消亡粉末 | 18/2/3 → 19/4/4 |
| 1 | 13 | (3, 13) | 普通 | 扼杀者与伙伴（`SLITHERING_STRANGLER_NORMAL`） 胜 39 → 34 HP | 39/85 · 203 金 · 消亡粉末 | 34/85 · 210 金 · 明晰提取物 | 19/4/4 → 20/4/4 |
| 1 | 14 | (3, 14) | 普通 | 密林爬虫（`OVERGROWTH_CRAWLERS`） 胜 34 → 34 HP | 34/85 · 210 金 · 明晰提取物 | 34/85 · 220 金 · 无 | 20/4/4 → 20/4/4 |
| 1 | 15 | (3, 15) | 营火 | 无 | 34/85 · 220 金 · 无 | 59/85 · 220 金 · 无 | 20/4/4 → 20/4/4 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 墨影幻灵（`VANTOM_BOSS`） 胜 59 → 8 HP | 59/85 · 220 金 · 无 | 69/85 · 295 金 · 无 | 20/4/4 → 21/4/4 |
| 2 | 16 | 无 | 无 | 无 | 69/85 · 295 金 · 无 | 69/85 · 295 金 · 无 | 21/4/5 → 21/4/5 |
| 2 | 17 | (3, 1) | 弱怪 | 外骨骼虫（`EXOSKELETONS_WEAK`） 胜 69 → 71 HP | 69/85 · 295 金 · 无 | 71/85 · 310 金 · 无 | 21/4/5 → 22/4/5 |
| 2 | 18 | (4, 2) | 商店 | 无 | 71/85 · 310 金 · 无 | 71/85 · 12 金 · 无 | 22/4/5 → 23/4/6 |
| 2 | 19 | (5, 3) | 事件 `TheLanternKey` | 无 | 71/85 · 12 金 · 无 | 71/85 · 112 金 · 无 | 23/4/6 → 23/4/6 |
| 2 | 20 | (6, 4) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 71 → 61 HP | 71/85 · 112 金 · 无 | 61/85 · 121 金 · 无 | 23/4/6 → 24/4/6 |
| 2 | 21 | (6, 5) | 营火 | 无 | 61/85 · 121 金 · 无 | 85/85 · 121 金 · 无 | 24/4/6 → 24/4/6 |
| 2 | 22 | (6, 6) | 普通 | 熟睡派对（`SLUMBERING_BEETLE_NORMAL`） 胜 85 → 72 HP | 85/85 · 121 金 · 无 | 72/85 · 135 金 · 无 | 24/4/6 → 25/4/6 |
| 2 | 23 | (6, 7) | 精英 | 蜂群术士（`ENTOMANCER_ELITE`） 胜 72 → 23 HP | 72/85 · 135 金 · 无 | 30/92 · 162 金 · 再生药水 | 25/4/6 → 26/4/7 |
| 2 | 24 | (5, 8) | 无 | 无 | 30/92 · 195 金 · 再生药水 | 30/92 · 495 金 · 再生药水 | 26/4/7 → 26/4/8 |
| 2 | 25 | (6, 9) | 普通 | 棘刺蟾蜍（`SPINY_TOAD_NORMAL`） 胜 30 → 16 HP | 30/92 · 495 金 · 再生药水 | 16/92 · 509 金 · 攻击药水 | 26/4/8 → 27/4/8 |
| 2 | 26 | (6, 10) | 营火 | 无 | 16/92 · 509 金 · 攻击药水 | 43/92 · 509 金 · 攻击药水 | 27/4/8 → 27/4/8 |
| 2 | 27 | (6, 11) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 43 → 13 HP | 43/92 · 509 金 · 攻击药水 | 13/92 · 516 金 · 异鱼之油 | 27/4/8 → 28/5/8 |
| 2 | 28 | (6, 12) | 普通 | 直飞产卵虫（`OVICOPTER_NORMAL`） 死 13 → 0 HP | 13/92 · 516 金 · 异鱼之油 | 0/92 · 516 金 · 无 | 28/5/8 → 28/5/8 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 59/85，金币 220，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 8/85，金币 220，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 69/85，金币 295，药水 无，21 张牌 / 4 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、烙印（`Brand`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕、佩尔的士兵〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 23/85，金币 135，药水 无，25 张牌 / 4 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、烙印（`Brand`）〔费 0〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕、佩尔的士兵〔计数 1〕、纸蛙〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F28，HP 13/92，金币 516，药水 0号 异鱼之油，28 张牌 / 5 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、烙印（`Brand`）〔费 0〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、燃烧（`Inflame`）〔费 1〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、火焰屏障（`FlameBarrierCard`）+〔费 2，格挡字段 16〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕、佩尔的士兵〔计数 0〕、纸蛙〔计数 0〕、草莓〔计数 0〕、古钱币〔计数 0〕

### 真实终止库存

第 2 幕 F28，HP 0/92，金币 516，药水 无，28 张牌 / 5 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕 ×2、打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、球状闪电（`BallLightning`）〔费 1，伤害字段 7〕、`WahHammer`〔费 1，伤害字段 9〕、战栗（`Tremble`）〔费 1〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 ×2、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、烙印（`Brand`）〔费 0〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、燃烧（`Inflame`）〔费 1〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、火焰屏障（`FlameBarrierCard`）+〔费 2，格挡字段 16〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、招架盾〔计数 0〕、磨刀石〔计数 0〕、佩尔的士兵〔计数 0〕、纸蛙〔计数 0〕、草莓〔计数 0〕、古钱币〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s2"></a>
### 卡奖 · 步 2 · 第 1 幕 F0

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | `Rummage`〔费 1〕 | [`Rummage`](../cards.md#card-rummage) · 抽 3 张牌，升级后抽 4 张，再加入一张 Sadness 到手牌。 | 合法 | 0.383681 | 未选 |
| 1 | 猛扑（`Pounce`）〔费 2，伤害字段 14〕 | [猛扑](../cards.md#card-pounce) · Pounce. Cost 2, Attack, AnyEnemy. Deal `base_damage` and grant the player 1 stack of `FreeSkill` (next Skill is free). | 合法 | 0.312849 | 未选 |
| 2 | 球状闪电（`BallLightning`）〔费 1，伤害字段 7〕 | [球状闪电](../cards.md#card-balllightning) · Ball Lightning. Cost 1. Deal 7 damage + channel a Lightning orb. P7-7 retrofit: orb channel now wired. | 合法 | 0.529892 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.364261 | 未选 |

**实际结算** · 牌组 + 球状闪电〔费 1，伤害字段 7〕 ×1。

<a id="s4"></a>
### 卡奖 · 步 4 · 第 1 幕 F0

HP 64/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、球状闪电

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 后空翻（`Backflip`）〔费 1，格挡字段 5〕 | [后空翻](../cards.md#card-backflip) · Backflip. Cost 1. Gain 5 block + draw 2. | 合法 | 0.501366 | 未选 |
| 1 | 鬼火（`Wisp`）〔费 0〕 | [鬼火](../cards.md#card-wisp) · 获得 1 能量。 | 合法 | 0.510178 | 未选 |
| 2 | `WahHammer`〔费 1，伤害字段 9〕 | [`WahHammer`](../cards.md#card-wahhammer) · 单体攻击，伤害按当前卡面结算。 | 合法 | 0.571467 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.529892 | 未选 |

**实际结算** · 牌组 + `WahHammer`〔费 1，伤害字段 9〕 ×1。

<a id="s21"></a>
### 卡奖 · 步 21 · 第 1 幕 F1

HP 61/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.574019 | 未选 |
| 1 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.530651 | 未选 |
| 2 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.576820 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.561032 | 未选 |

**实际结算** · 牌组 + 战栗〔费 1〕 ×1。

<a id="s43"></a>
### 卡奖 · 步 43 · 第 1 幕 F3

HP 62/80，金币 114，药水 0号 熔炉的祝福，16 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.611795 | 未选 |
| 1 | 杂耍（`JugglingCard`）〔费 1〕 | [杂耍](../cards.md#card-jugglingcard) · Juggling (Uncommon, 1 energy, Power). | 合法 | 0.551905 | 未选 |
| 2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.584799 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.625720 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s59"></a>
### 卡奖 · 步 59 · 第 1 幕 F5

HP 65/85，金币 123，药水 0号 癫狂之触，16 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.557856 | 实际选择 |
| 1 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.511405 | 未选 |
| 2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.545736 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.540875 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s90"></a>
### 卡奖 · 步 90 · 第 1 幕 F11

HP 78/85，金币 164，药水 无，17 张牌 / 2 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.377781 | 实际选择 |
| 1 | 倾泻（`Cascade`）〔原生费用 -1〕 | [倾泻](../cards.md#card-cascade) · Cascade (Rare, X-cost, Self). Auto-play `count` cards off the top of the draw pile, where `count = energy_spent + (1 if upgraded else 0)`. | 合法 | 0.322916 | 未选 |
| 2 | 旋风斩（`Whirlwind`）〔原生费用 -1，伤害字段 5〕 | [旋风斩](../cards.md#card-whirlwind) | 合法 | 0.295960 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.359235 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="s112"></a>
### 卡奖 · 步 112 · 第 1 幕 F12

HP 39/85，金币 172，药水 无，18 张牌 / 4 张已升级，4 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.091355 | 未选 |
| 1 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | [跃跃欲试](../cards.md#card-expectafight) · 获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。 | 合法 | 0.169205 | 实际选择 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.105550 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.089572 | 未选 |

**实际结算** · 牌组 + 跃跃欲试〔费 3，格挡字段 15〕 ×1。

<a id="s131"></a>
### 卡奖 · 步 131 · 第 1 幕 F13

HP 34/85，金币 203，药水 无，19 张牌 / 4 张已升级，4 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击、跃跃欲试

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.094772 | 未选 |
| 1 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.184384 | 实际选择 |
| 2 | 残酷（`CrueltyCard`）〔费 1〕 | [残酷](../cards.md#card-crueltycard) · Cruelty (Rare, 1 energy, Power). | 合法 | 0.064026 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.091681 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s148"></a>
### 卡奖 · 步 148 · 第 1 幕 F14

HP 34/85，金币 210，药水 无，20 张牌 / 4 张已升级，4 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击、跃跃欲试、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.210673 | 未选 |
| 1 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.225415 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.240184 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.254432 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s176"></a>
### 卡奖 · 步 176 · 第 1 幕 F16

HP 8/85，金币 220，药水 无，20 张牌 / 4 张已升级，4 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击、跃跃欲试、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 烙印（`Brand`）〔费 0〕 | [烙印](../cards.md#card-brand) | 合法 | 0.061009 | 实际选择 |
| 1 | 添柴（`Stoke`）〔费 1〕 | [添柴](../cards.md#card-stoke) · 消耗手牌，随后按消耗张数生成该职业的牌。升级后生成牌升级。 | 合法 | 0.048747 | 未选 |
| 2 | 势不可当（`JuggernautCard`）〔费 2〕 | [势不可当](../cards.md#card-juggernautcard) · Juggernaut (Rare, 2 energy, Power). Deal damage on block-gain. | 合法 | 0.039674 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.052586 | 未选 |

**实际结算** · 牌组 + 烙印〔费 0〕 ×1。

<a id="s194"></a>
### 卡奖 · 步 194 · 第 2 幕 F17

HP 71/85，金币 295，药水 无，21 张牌 / 4 张已升级，5 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击、跃跃欲试、与我一战！、烙印

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.991819 | 未选 |
| 1 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.990642 | 未选 |
| 2 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.992673 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.991477 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="s222"></a>
### 卡奖 · 步 222 · 第 2 幕 F20

HP 61/85，金币 112，药水 无，23 张牌 / 4 张已升级，6 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击 ×2、跃跃欲试、与我一战！、烙印、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.978243 | 未选 |
| 1 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.978495 | 实际选择 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.977138 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.975484 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s249"></a>
### 卡奖 · 步 249 · 第 2 幕 F22

HP 72/85，金币 121，药水 无，24 张牌 / 4 张已升级，6 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击 ×2、跃跃欲试、与我一战！、烙印、预备打击、熔融之拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | 0.971949 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.971404 | 未选 |
| 2 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | [踩踏](../cards.md#card-stomp) · Stomp (Uncommon, 3 energy, `AllEnemies` 12 damage). | 合法 | 0.976772 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.973806 | 未选 |

**实际结算** · 牌组 + 踩踏〔费 3，伤害字段 12〕 ×1。

<a id="s277"></a>
### 卡奖 · 步 277 · 第 2 幕 F23

HP 30/92，金币 135，药水 无，25 张牌 / 4 张已升级，7 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击 ×2、跃跃欲试、与我一战！、烙印、预备打击、熔融之拳、踩踏

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.877393 | 未选 |
| 1 | 燃烧（`Inflame`）〔费 1〕 | [燃烧](../cards.md#card-inflame) · Inflame (Uncommon, 1 energy, Power). +2 Strength. | 合法 | 0.888683 | 实际选择 |
| 2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.863302 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.880277 | 未选 |

**实际结算** · 牌组 + 燃烧〔费 1〕 ×1。

<a id="s304"></a>
### 卡奖 · 步 304 · 第 2 幕 F25

HP 16/92，金币 495，药水 无，26 张牌 / 4 张已升级，8 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击 ×2、跃跃欲试、与我一战！、烙印、预备打击、熔融之拳、踩踏、燃烧

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.823211 | 实际选择 |
| 1 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.777838 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.797101 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.810959 | 未选 |

**实际结算** · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1。

<a id="s328"></a>
### 卡奖 · 步 328 · 第 2 幕 F27

HP 13/92，金币 509，药水 无，27 张牌 / 4 张已升级，8 件遗物。

**选前牌组** · 打击+ ×2、打击 ×3、防御 ×4、痛击、进阶之灾、球状闪电、`WahHammer`、战栗、愤怒、闪电霹雳+、预备打击+、剑柄打击 ×2、跃跃欲试、与我一战！、烙印、预备打击、熔融之拳、踩踏、燃烧、完美打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | 0.359323 | 未选 |
| 1 | 火焰屏障（`FlameBarrierCard`）+〔费 2，格挡字段 16〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.416353 | 实际选择 |
| 2 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.347658 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.397131 | 未选 |

**实际结算** · 牌组 + 火焰屏障+〔费 2，格挡字段 16〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 万花筒 无 → (None, True)

<a id="s1"></a>
### 步 1 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s3"></a>
### 步 3 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s20"></a>
### 步 20 · 第 1 幕 F1 · 战后奖励

HP 61/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s22"></a>
### 步 22 · 第 1 幕 F1 · 战后奖励

HP 61/80，金币 99，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 99 → 114

<a id="s24"></a>
### 步 24 · 第 1 幕 F2 · 事件 `RoomFullOfCheese`

HP 61/80，金币 114，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.、`EventChoice { idx: 1 }` · search · Take 14 damage, gain Chosen Cheese relic.
- **实际** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.
- **结算** · 公开库存相同

<a id="s25"></a>
### 步 25 · 第 1 幕 F2 · 地图

HP 61/80，金币 114，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Breakthrough","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":3,"enchantments":[],"keywords":"None","kind":"SwordBoomerang","level":0,"replay":0,"tags":"CardTags(0)","target":"Random","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"PerfectedStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":8,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"ShrugItOff","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Breakthrough","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":3,"enchantments":[],"keywords":"None","kind":"SwordBoomerang","level":0,"replay":0,"tags":"CardTags(0)","target":"Random","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"PerfectedStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 7 }` · `{"affliction":"None","base_cost":1,"block":8,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"ShrugItOff","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`
- **实际** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1

<a id="s26"></a>
### 步 26 · 第 1 幕 F2 · 地图

HP 61/80，金币 114，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Breakthrough","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":3,"enchantments":[],"keywords":"None","kind":"SwordBoomerang","level":0,"replay":0,"tags":"CardTags(0)","target":"Random","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"PerfectedStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":8,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"ShrugItOff","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":9,"enchantments":[],"keywords":"None","kind":"Breakthrough","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":3,"enchantments":[],"keywords":"None","kind":"SwordBoomerang","level":0,"replay":0,"tags":"CardTags(0)","target":"Random","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"PerfectedStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":8,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"ShrugItOff","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`
- **实际** · `GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":4,"enchantments":[],"keywords":"None","kind":"Thunderclap","level":0,"replay":0,"tags":"CardTags(0)","target":"AllEnemies","variables":[]}`
- **结算** · 牌组 + 闪电霹雳〔费 1，伤害字段 4〕 ×1

<a id="s41"></a>
### 步 41 · 第 1 幕 F3 · 战后奖励

HP 62/80，金币 114，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BlessingOfTheForge
- **结算** · 药水 无 → 熔炉的祝福

<a id="s42"></a>
### 步 42 · 第 1 幕 F3 · 战后奖励

HP 62/80，金币 114，药水 0号 熔炉的祝福，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s44"></a>
### 步 44 · 第 1 幕 F3 · 战后奖励

HP 62/80，金币 114，药水 0号 熔炉的祝福，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 114 → 123

<a id="s46"></a>
### 步 46 · 第 1 幕 F4 · 事件 `TheLegendsWereTrue`

HP 62/80，金币 123，药水 0号 熔炉的祝福，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · nab_map · Gain Spoils Map card.、`EventChoice { idx: 1 }` · find_exit · Take 8 damage, gain a potion.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · find_exit · Take 8 damage, gain a potion.
- **结算** · HP 62 → 54

<a id="s47"></a>
### 步 47 · 第 1 幕 F4 · 战后奖励

HP 54/80，金币 123，药水 0号 熔炉的祝福，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/FruitJuice、`SkipReward { idx: 0 }` · Potion/FruitJuice、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Potion/FruitJuice
- **结算** · 药水 熔炉的祝福 → 熔炉的祝福、果汁

<a id="s57"></a>
### 步 57 · 第 1 幕 F5 · 战后奖励

HP 65/85，金币 123，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/TouchOfInsanity、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/TouchOfInsanity、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/TouchOfInsanity
- **结算** · 药水 无 → 癫狂之触

<a id="s58"></a>
### 步 58 · 第 1 幕 F5 · 战后奖励

HP 65/85，金币 123，药水 0号 癫狂之触，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s60"></a>
### 步 60 · 第 1 幕 F5 · 战后奖励

HP 65/85，金币 123，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 123 → 131

<a id="s62"></a>
### 步 62 · 第 1 幕 F6 · 营火

HP 65/85，金币 131，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 65 → 85

<a id="s64"></a>
### 步 64 · 第 1 幕 F7 · 事件 `Wellspring`

HP 85/85，金币 131，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · bottle · Gain a random potion.、`EventChoice { idx: 1 }` · bathe · Remove 1 card, gain Guilty curse.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · bottle · Gain a random potion.
- **结算** · 公开库存相同

<a id="s65"></a>
### 步 65 · 第 1 幕 F7 · 战后奖励

HP 85/85，金币 131，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/OrobicAcid、`SkipReward { idx: 0 }` · Potion/OrobicAcid、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Potion/OrobicAcid
- **结算** · 药水 癫狂之触 → 癫狂之触、欧洛巴斯之酸

<a id="s67"></a>
### 步 67 · 第 1 幕 F8 · 营火

HP 85/85，金币 131，药水 0号 癫狂之触、1号 欧洛巴斯之酸，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s68"></a>
### 步 68 · 第 1 幕 F8 · 营火

HP 85/85，金币 131，药水 0号 癫狂之触、1号 欧洛巴斯之酸，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 球状闪电〔费 1，伤害字段 7〕、`SmithCard { idx: 12 }` · `WahHammer`〔费 1，伤害字段 9〕、`SmithCard { idx: 13 }` · 战栗〔费 1〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 15 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 15 }` · 闪电霹雳〔费 1，伤害字段 4〕
- **结算** · 牌组 − 预备打击〔费 1，伤害字段 7〕 ×1、+ 预备打击+〔费 1，伤害字段 9〕 ×1

<a id="s70"></a>
### 步 70 · 第 1 幕 F9 · 战后奖励

HP 85/85，金币 164，药水 0号 癫狂之触、1号 欧洛巴斯之酸，17 张牌 / 1 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/ParryingShield、`SkipReward { idx: 0 }` · Chest/ParryingShield、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/ParryingShield
- **结算** · 遗物 招架盾 无 → (None, True)

<a id="s72"></a>
### 步 72 · 第 1 幕 F10 · 营火

HP 85/85，金币 164，药水 0号 癫狂之触、1号 欧洛巴斯之酸，17 张牌 / 1 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s73"></a>
### 步 73 · 第 1 幕 F10 · 营火

HP 85/85，金币 164，药水 0号 癫狂之触、1号 欧洛巴斯之酸，17 张牌 / 1 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 球状闪电〔费 1，伤害字段 7〕、`SmithCard { idx: 12 }` · `WahHammer`〔费 1，伤害字段 9〕、`SmithCard { idx: 13 }` · 战栗〔费 1〕、`SmithCard { idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 14 }` · 愤怒〔费 0，伤害字段 6〕
- **结算** · 牌组 − 闪电霹雳〔费 1，伤害字段 4〕 ×1、+ 闪电霹雳+〔费 1，伤害字段 7〕 ×1

<a id="s89"></a>
### 步 89 · 第 1 幕 F11 · 战后奖励

HP 78/85，金币 164，药水 无，17 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s91"></a>
### 步 91 · 第 1 幕 F11 · 战后奖励

HP 78/85，金币 164，药水 无，18 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 164 → 172

<a id="s110"></a>
### 步 110 · 第 1 幕 F12 · 战后奖励

HP 39/85，金币 172，药水 无，18 张牌 / 2 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`TakeReward { idx: 2 }` · Relic/Whetstone、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 2 }` · Relic/Whetstone、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/Whetstone
- **结算** · 遗物 磨刀石 无 → (None, True) · 牌组 − 打击〔费 1，伤害字段 6〕 ×2、+ 打击+〔费 1，伤害字段 9〕 ×2

<a id="s111"></a>
### 步 111 · 第 1 幕 F12 · 战后奖励

HP 39/85，金币 172，药水 无，18 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s113"></a>
### 步 113 · 第 1 幕 F12 · 战后奖励

HP 39/85，金币 172，药水 无，19 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowderedDemise
- **结算** · 药水 无 → 消亡粉末

<a id="s114"></a>
### 步 114 · 第 1 幕 F12 · 战后奖励

HP 39/85，金币 172，药水 0号 消亡粉末，19 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`SkipReward { idx: 0 }` · Gold/31、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/31
- **结算** · 金币 172 → 203

<a id="s130"></a>
### 步 130 · 第 1 幕 F13 · 战后奖励

HP 34/85，金币 203，药水 无，19 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/Clarity、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s132"></a>
### 步 132 · 第 1 幕 F13 · 战后奖励

HP 34/85，金币 203，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/Clarity、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/Clarity
- **结算** · 药水 无 → 明晰提取物

<a id="s133"></a>
### 步 133 · 第 1 幕 F13 · 战后奖励

HP 34/85，金币 203，药水 0号 明晰提取物，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 203 → 210

<a id="s147"></a>
### 步 147 · 第 1 幕 F14 · 战后奖励

HP 34/85，金币 210，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s149"></a>
### 步 149 · 第 1 幕 F14 · 战后奖励

HP 34/85，金币 210，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 210 → 220

<a id="s151"></a>
### 步 151 · 第 1 幕 F15 · 营火

HP 34/85，金币 220，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 34 → 59

<a id="s175"></a>
### 步 175 · 第 1 幕 F16 · 战后奖励

HP 8/85，金币 220，药水 无，20 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s177"></a>
### 步 177 · 第 1 幕 F16 · 战后奖励

HP 8/85，金币 220，药水 无，21 张牌 / 4 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 8 → 69 · 金币 220 → 295

<a id="s178"></a>
### 步 178 · 第 1 幕 F16 · Boss 奖励

HP 69/85，金币 295，药水 无，21 张牌 / 4 张已升级，4 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 佩尔之泪、`PickBossRelic { idx: 1 }` · 佩尔之爪、`PickBossRelic { idx: 2 }` · 佩尔的士兵
- **实际** · `PickBossRelic { idx: 2 }` · 佩尔的士兵
- **结算** · 遗物 佩尔的士兵 无 → (None, True)

<a id="s193"></a>
### 步 193 · 第 2 幕 F17 · 战后奖励

HP 71/85，金币 295，药水 无，21 张牌 / 4 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s195"></a>
### 步 195 · 第 2 幕 F17 · 战后奖励

HP 71/85，金币 295，药水 无，22 张牌 / 4 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 295 → 310

<a id="s197"></a>
### 步 197 · 第 2 幕 F18 · 商店

HP 71/85，金币 310，药水 无，22 张牌 / 4 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 72 | 可买 |  |
| cards/1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 48 | 可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 50 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 24 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 74 | 可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 84 | 可买 |  |
| cards/6 | 金斧（`GoldAxe`）〔费 1〕 | 175 | 可买 |  |
| relics/0 | 纸蛙（`PaperPhrog`） | 250 | 可买 |  |
| relics/1 | 五轮书（`BookOfFiveRings`） | 189 | 可买 |  |
| relics/2 | 幽灵种子（`GhostSeed`） | 213 | 可买 |  |
| potions/0 | 稳定血清（`StableSerum`） | 78 | 可买 |  |
| potions/1 | 能量药水（`EnergyPotion`） | 49 | 可买 |  |
| potions/2 | 固化药水（`Fortifier`） | 77 | 可买 |  |
| 删牌 | 当前可删对象 21 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 72 金币、`ShopBuyCard { idx: 1 }` · 预备打击〔费 1，伤害字段 7〕 · 48 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 24 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 74 金币、`ShopBuyCard { idx: 5 }` · 究极打击〔费 1，伤害字段 14〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 金斧〔费 1〕 · 175 金币、`ShopBuyRelic { idx: 0 }` · 纸蛙 · 250 金币、`ShopBuyRelic { idx: 1 }` · 五轮书 · 189 金币、`ShopBuyRelic { idx: 2 }` · 幽灵种子 · 213 金币、`ShopBuyPotion { idx: 0 }` · 稳定血清 · 78 金币、`ShopBuyPotion { idx: 1 }` · 能量药水 · 49 金币、`ShopBuyPotion { idx: 2 }` · 固化药水 · 77 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 球状闪电〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 12 }` · `WahHammer`〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 13 }` · 战栗〔费 1〕、`ShopRemoveCard { deck_idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 15 }` · 闪电霹雳+〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 16 }` · 预备打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 17 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 18 }` · 跃跃欲试〔费 3，格挡字段 15〕、`ShopRemoveCard { deck_idx: 19 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 20 }` · 烙印〔费 0〕、`ShopRemoveCard { deck_idx: 21 }` · 剑柄打击〔费 1，伤害字段 9〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 预备打击〔费 1，伤害字段 7〕 · 48 金币
- **结算** · 金币 310 → 262 · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1

<a id="s198"></a>
### 步 198 · 第 2 幕 F18 · 商店

HP 71/85，金币 262，药水 无，23 张牌 / 4 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 72 | 可买 |  |
| cards/1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 999999 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 50 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 24 | 可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 74 | 可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 84 | 可买 |  |
| cards/6 | 金斧（`GoldAxe`）〔费 1〕 | 175 | 可买 |  |
| relics/0 | 纸蛙（`PaperPhrog`） | 250 | 可买 |  |
| relics/1 | 五轮书（`BookOfFiveRings`） | 189 | 可买 |  |
| relics/2 | 幽灵种子（`GhostSeed`） | 213 | 可买 |  |
| potions/0 | 稳定血清（`StableSerum`） | 78 | 可买 |  |
| potions/1 | 能量药水（`EnergyPotion`） | 49 | 可买 |  |
| potions/2 | 固化药水（`Fortifier`） | 77 | 可买 |  |
| 删牌 | 当前可删对象 22 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 72 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 24 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 74 金币、`ShopBuyCard { idx: 5 }` · 究极打击〔费 1，伤害字段 14〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 金斧〔费 1〕 · 175 金币、`ShopBuyRelic { idx: 0 }` · 纸蛙 · 250 金币、`ShopBuyRelic { idx: 1 }` · 五轮书 · 189 金币、`ShopBuyRelic { idx: 2 }` · 幽灵种子 · 213 金币、`ShopBuyPotion { idx: 0 }` · 稳定血清 · 78 金币、`ShopBuyPotion { idx: 1 }` · 能量药水 · 49 金币、`ShopBuyPotion { idx: 2 }` · 固化药水 · 77 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 球状闪电〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 12 }` · `WahHammer`〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 13 }` · 战栗〔费 1〕、`ShopRemoveCard { deck_idx: 14 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 15 }` · 闪电霹雳+〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 16 }` · 预备打击+〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 17 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 18 }` · 跃跃欲试〔费 3，格挡字段 15〕、`ShopRemoveCard { deck_idx: 19 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 20 }` · 烙印〔费 0〕、`ShopRemoveCard { deck_idx: 21 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 22 }` · 预备打击〔费 1，伤害字段 7〕、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 0 }` · 纸蛙 · 250 金币
- **结算** · 金币 262 → 12 · 遗物 纸蛙 无 → (None, True)

<a id="s199"></a>
### 步 199 · 第 2 幕 F18 · 商店

HP 71/85，金币 12，药水 无，23 张牌 / 4 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 72 | 当前不可买 |  |
| cards/1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 999999 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 50 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 24 | 当前不可买 | 特价 |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 74 | 当前不可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 84 | 当前不可买 |  |
| cards/6 | 金斧（`GoldAxe`）〔费 1〕 | 175 | 当前不可买 |  |
| relics/0 | 纸蛙（`PaperPhrog`） | 999999 | 当前不可买 |  |
| relics/1 | 五轮书（`BookOfFiveRings`） | 189 | 当前不可买 |  |
| relics/2 | 幽灵种子（`GhostSeed`） | 213 | 当前不可买 |  |
| potions/0 | 稳定血清（`StableSerum`） | 78 | 当前不可买 |  |
| potions/1 | 能量药水（`EnergyPotion`） | 49 | 当前不可买 |  |
| potions/2 | 固化药水（`Fortifier`） | 77 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s201"></a>
### 步 201 · 第 2 幕 F19 · 事件 `TheLanternKey`

HP 71/85，金币 12，药水 无，23 张牌 / 4 张已升级，6 件遗物。

- **可选** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.、`EventChoice { idx: 1 }` · keep_key · Fight for Lantern Key card.
- **实际** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.
- **结算** · 金币 12 → 112

<a id="s221"></a>
### 步 221 · 第 2 幕 F20 · 战后奖励

HP 61/85，金币 112，药水 无，23 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s223"></a>
### 步 223 · 第 2 幕 F20 · 战后奖励

HP 61/85，金币 112，药水 无，24 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 112 → 121

<a id="s225"></a>
### 步 225 · 第 2 幕 F21 · 营火

HP 61/85，金币 121，药水 无，24 张牌 / 4 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 61 → 85

<a id="s248"></a>
### 步 248 · 第 2 幕 F22 · 战后奖励

HP 72/85，金币 121，药水 无，24 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/ColorlessPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/ColorlessPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s250"></a>
### 步 250 · 第 2 幕 F22 · 战后奖励

HP 72/85，金币 121，药水 无，25 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/ColorlessPotion、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/ColorlessPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/ColorlessPotion
- **结算** · 药水 无 → 无色药水

<a id="s251"></a>
### 步 251 · 第 2 幕 F22 · 战后奖励

HP 72/85，金币 121，药水 0号 无色药水，25 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 121 → 135

<a id="s275"></a>
### 步 275 · 第 2 幕 F23 · 战后奖励

HP 23/85，金币 135，药水 无，25 张牌 / 4 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/RegenPotion、`TakeReward { idx: 2 }` · Relic/Strawberry、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/RegenPotion、`SkipReward { idx: 2 }` · Relic/Strawberry、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/Strawberry
- **结算** · HP 23 → 30 · 最大 HP 85 → 92 · 遗物 草莓 无 → (None, True)

<a id="s276"></a>
### 步 276 · 第 2 幕 F23 · 战后奖励

HP 30/92，金币 135，药水 无，25 张牌 / 4 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/RegenPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/RegenPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s278"></a>
### 步 278 · 第 2 幕 F23 · 战后奖励

HP 30/92，金币 135，药水 无，26 张牌 / 4 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/RegenPotion、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/RegenPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/RegenPotion
- **结算** · 药水 无 → 再生药水

<a id="s279"></a>
### 步 279 · 第 2 幕 F23 · 战后奖励

HP 30/92，金币 135，药水 0号 再生药水，26 张牌 / 4 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`SkipReward { idx: 0 }` · Gold/27、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/27
- **结算** · 金币 135 → 162

<a id="s281"></a>
### 步 281 · 第 2 幕 F24 · 战后奖励

HP 30/92，金币 195，药水 0号 再生药水，26 张牌 / 4 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/OldCoin、`SkipReward { idx: 0 }` · Chest/OldCoin、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/OldCoin
- **结算** · 金币 195 → 495 · 遗物 古钱币 无 → (None, True)

<a id="s303"></a>
### 步 303 · 第 2 幕 F25 · 战后奖励

HP 16/92，金币 495，药水 无，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/AttackPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s305"></a>
### 步 305 · 第 2 幕 F25 · 战后奖励

HP 16/92，金币 495，药水 无，27 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · Potion/AttackPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s306"></a>
### 步 306 · 第 2 幕 F25 · 战后奖励

HP 16/92，金币 495，药水 0号 攻击药水，27 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 495 → 509

<a id="s308"></a>
### 步 308 · 第 2 幕 F26 · 营火

HP 16/92，金币 509，药水 0号 攻击药水，27 张牌 / 4 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 16 → 43

<a id="s327"></a>
### 步 327 · 第 2 幕 F27 · 战后奖励

HP 13/92，金币 509，药水 无，27 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/FyshOil、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/FyshOil、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s329"></a>
### 步 329 · 第 2 幕 F27 · 战后奖励

HP 13/92，金币 509，药水 无，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/FyshOil、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/FyshOil、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FyshOil
- **结算** · 药水 无 → 异鱼之油

<a id="s330"></a>
### 步 330 · 第 2 幕 F27 · 战后奖励

HP 13/92，金币 509，药水 0号 异鱼之油，28 张牌 / 5 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 509 → 516

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 5 | 1 | 0 | 幕入口 | (0, 1) 普通战斗（精英 7、营火 10、商店 2、未知 8） · logit 3.1639 / (2, 1) 普通战斗（精英 7、营火 10、商店 2、未知 11） · logit -0.7181 / (4, 1) 普通战斗（精英 8、营火 10、商店 3、未知 9） · logit -0.0243 | (0, 1) |
| 23 | 1 | 1 | [0, 1] | (0, 2) 未知（精英 7、营火 10、商店 2、未知 8） · logit -0.9360 | (0, 2) |
| 27 | 1 | 2 | [0, 2] | (0, 3) 普通战斗（精英 7、营火 10、商店 2、未知 7） · logit -0.5537 | (0, 3) |
| 45 | 1 | 3 | [0, 3] | (0, 4) 未知（精英 7、营火 10、商店 2、未知 7） · logit 4.9771 | (0, 4) |
| 48 | 1 | 4 | [0, 4] | (0, 5) 未知（精英 7、营火 10、商店 2、未知 6） · logit 5.4944 | (0, 5) |
| 61 | 1 | 5 | [0, 5] | (0, 6) 普通战斗（精英 4、营火 6、商店 1、未知 2） · logit 0.9749 / (1, 6) 营火（精英 7、营火 10、商店 2、未知 5） · logit 12.2066 | (1, 6) |
| 63 | 1 | 6 | [1, 6] | (1, 7) 未知（精英 4、营火 6、商店 1、未知 3） · logit 6.3800 / (2, 7) 普通战斗（精英 6、营火 7、商店 2、未知 4） · logit 0.5650 | (1, 7) |
| 66 | 1 | 7 | [1, 7] | (0, 8) 营火（精英 4、营火 6、商店 1、未知 2） · logit 9.5402 | (0, 8) |
| 69 | 1 | 8 | [0, 8] | (0, 9) 宝箱（精英 2、营火 3、商店 1、未知 1） · logit -3.0730 / (1, 9) 宝箱（精英 3、营火 4、商店 1、未知 2） · logit 5.8305 | (1, 9) |
| 71 | 1 | 9 | [1, 9] | (1, 10) 营火（精英 3、营火 4、商店 1、未知 2） · logit 6.4034 | (1, 10) |
| 74 | 1 | 10 | [1, 10] | (1, 11) 精英（精英 2、营火 2、商店 1、未知 1） · logit -6.1321 / (2, 11) 普通战斗（精英 2、营火 2、商店 0、未知 1） · logit -1.5483 | (2, 11) |
| 92 | 1 | 11 | [2, 11] | (2, 12) 精英（精英 2、营火 2、商店 0、未知 1） · logit -5.8562 | (2, 12) |
| 115 | 1 | 12 | [2, 12] | (1, 13) 未知（精英 1、营火 1、商店 0、未知 1） · logit -0.8370 / (3, 13) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 0.1561 | (3, 13) |
| 134 | 1 | 13 | [3, 13] | (3, 14) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 3.9648 | (3, 14) |
| 150 | 1 | 14 | [3, 14] | (3, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 5.3837 | (3, 15) |
| 152 | 1 | 15 | [3, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.9023 | (3, 16) |
| 179 | 2 | 16 | 幕入口 | (1, 1) 普通战斗（精英 6、营火 8、商店 1、未知 7） · logit 3.2115 / (3, 1) 普通战斗（精英 8、营火 10、商店 3、未知 9） · logit 3.9831 / (6, 1) 普通战斗（精英 8、营火 10、商店 2、未知 8） · logit 1.4037 | (3, 1) |
| 196 | 2 | 17 | [3, 1] | (3, 2) 未知（精英 7、营火 9、商店 2、未知 7） · logit 5.0882 / (4, 2) 商店（精英 8、营火 10、商店 3、未知 7） · logit 8.6055 | (4, 2) |
| 200 | 2 | 18 | [4, 2] | (5, 3) 未知（精英 8、营火 10、商店 2、未知 7） · logit 5.6991 | (5, 3) |
| 202 | 2 | 19 | [5, 3] | (4, 4) 商店（精英 7、营火 9、商店 2、未知 5） · logit 3.6204 / (6, 4) 未知（精英 6、营火 8、商店 1、未知 4） · logit 5.9407 | (6, 4) |
| 224 | 2 | 20 | [6, 4] | (5, 5) 普通战斗（精英 5、营火 7、商店 1、未知 3） · logit -4.0003 / (6, 5) 营火（精英 6、营火 8、商店 1、未知 3） · logit 1.0886 | (6, 5) |
| 226 | 2 | 21 | [6, 5] | (5, 6) 精英（精英 5、营火 7、商店 1、未知 3） · logit -4.4700 / (6, 6) 普通战斗（精英 5、营火 6、商店 1、未知 3） · logit -0.9101 | (6, 6) |
| 253 | 2 | 22 | [6, 6] | (6, 7) 精英（精英 5、营火 6、商店 1、未知 3） · logit -6.0045 | (6, 7) |
| 280 | 2 | 23 | [6, 7] | (5, 8) 宝箱（精英 4、营火 6、商店 1、未知 3） · logit 3.1173 | (5, 8) |
| 282 | 2 | 24 | [5, 8] | (4, 9) 普通战斗（精英 4、营火 5、商店 1、未知 3） · logit -0.2843 / (6, 9) 普通战斗（精英 1、营火 3、商店 1、未知 0） · logit 0.1983 | (6, 9) |
| 307 | 2 | 25 | [6, 9] | (6, 10) 营火（精英 1、营火 3、商店 1、未知 0） · logit 7.5774 | (6, 10) |
| 309 | 2 | 26 | [6, 10] | (6, 11) 普通战斗（精英 1、营火 2、商店 1、未知 0） · logit -0.5654 | (6, 11) |
| 331 | 2 | 27 | [6, 11] | (6, 12) 普通战斗（精英 1、营火 2、商店 1、未知 0） · logit -0.8548 | (6, 12) |
