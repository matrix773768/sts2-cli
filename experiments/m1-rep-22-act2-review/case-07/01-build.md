# case-07 · 局外构筑结果

自然 seed `4022710475` · 第一幕 通过，F16 · 第二幕 通过，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 乐加维林族母（`LAGAVULIN_MATRIARCH_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 无厌沙虫（`THE_INSATIABLE_BOSS`），从原生步骤 176 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 12/0/2 |
| 1 | 1 | (2, 1) | 弱怪 | 蟾蜍蝌蚪（`TOADPOLES_WEAK`） 胜 64 → 65 HP | 64/80 · 99 金 · 无 | 65/80 · 113 金 · 无 | 12/0/2 → 12/0/2 |
| 1 | 2 | (2, 2) | 商店 | 无 | 65/80 · 113 金 · 无 | 65/80 · 41 金 · 无 | 12/0/2 → 14/0/2 |
| 1 | 3 | (3, 3) | 事件 `SpiralingWhirlpool` | 无 | 65/80 · 41 金 · 无 | 65/80 · 41 金 · 无 | 14/0/2 → 14/0/2 |
| 1 | 4 | (3, 4) | 弱怪 | 海洋混混（`SEAPUNK_WEAK`） 胜 65 → 68 HP | 65/80 · 41 金 · 无 | 68/80 · 55 金 · 无 | 14/0/2 → 15/0/2 |
| 1 | 5 | (2, 5) | 事件 `WuppyInTrouble` | 无 | 68/80 · 55 金 · 无 | 68/80 · 55 金 · 无 | 15/0/2 → 16/0/3 |
| 1 | 6 | (2, 6) | 营火 | 无 | 68/80 · 55 金 · 无 | 80/80 · 55 金 · 无 | 16/0/3 → 16/0/3 |
| 1 | 7 | (3, 7) | 弱怪 | 淤泥旋螺（`SLUDGE_SPINNER_WEAK`） 胜 80 → 80 HP | 80/80 · 55 金 · 无 | 80/80 · 63 金 · 无 | 16/0/3 → 17/0/3 |
| 1 | 8 | (4, 8) | 精英 | 骇鳗（`TERROR_EEL_ELITE`） 胜 80 → 80 HP | 80/80 · 63 金 · 无 | 80/80 · 89 金 · 能力药水 | 17/0/3 → 18/0/4 |
| 1 | 9 | (4, 9) | 无 | 无 | 80/80 · 127 金 · 能力药水 | 80/80 · 127 金 · 能力药水 | 18/0/4 → 18/0/5 |
| 1 | 10 | (3, 10) | 普通 | 拳击构装体（`PUNCH_CONSTRUCT_NORMAL`） 胜 80 → 80 HP | 80/80 · 127 金 · 能力药水 | 80/80 · 135 金 · 赌徒特酿 | 18/0/5 → 19/0/5 |
| 1 | 11 | (3, 11) | 营火 | 无 | 80/80 · 135 金 · 赌徒特酿 | 80/80 · 135 金 · 赌徒特酿 | 19/0/5 → 19/0/5 |
| 1 | 12 | (4, 12) | 商店 | 无 | 80/80 · 135 金 · 赌徒特酿 | 80/80 · 18 金 · 赌徒特酿 | 19/0/5 → 21/0/5 |
| 1 | 13 | (4, 13) | 精英 | 鬼祟珊瑚群（`SKULKING_COLONY_ELITE`） 胜 80 → 80 HP | 80/80 · 18 金 · 赌徒特酿 | 80/80 · 51 金 · 无 | 21/0/5 → 22/0/6 |
| 1 | 14 | (3, 14) | 商店 | 无 | 80/80 · 51 金 · 无 | 80/80 · 2 金 · 无 | 22/0/6 → 23/0/6 |
| 1 | 15 | (3, 15) | 营火 | 无 | 80/80 · 2 金 · 无 | 80/80 · 2 金 · 无 | 23/0/6 → 23/0/6 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 乐加维林族母（`LAGAVULIN_MATRIARCH_BOSS`） 胜 80 → 80 HP | 80/80 · 2 金 · 无 | 80/80 · 77 金 · 火焰药水 | 23/0/6 → 24/0/6 |
| 2 | 16 | 无 | 无 | 无 | 80/80 · 77 金 · 火焰药水 | 80/80 · 77 金 · 火焰药水 | 24/0/7 → 24/0/7 |
| 2 | 17 | (0, 1) | 弱怪 | 盛碗虫（`BOWLBUGS_WEAK`） 胜 80 → 80 HP | 80/80 · 77 金 · 火焰药水 | 80/80 · 89 金 · 无 | 24/0/7 → 25/1/7 |
| 2 | 18 | (0, 2) | 事件 `DollRoom` | 无 | 80/80 · 89 金 · 无 | 80/80 · 89 金 · 无 | 25/1/7 → 25/1/8 |
| 2 | 19 | (0, 3) | 事件 `MuseumOfTorture` | 无 | 80/80 · 89 金 · 无 | 80/80 · 89 金 · 无 | 25/1/8 → 26/1/9 |
| 2 | 20 | (1, 4) | 弱怪 | 偷窃草蜢（`THIEVING_HOPPER_WEAK`） 胜 80 → 79 HP | 80/80 · 89 金 · 无 | 79/80 · 100 金 · 攻击药水 | 26/1/9 → 27/2/9 |
| 2 | 21 | (1, 5) | 事件 `TheLanternKey` | 无 | 79/80 · 100 金 · 攻击药水 | 79/80 · 200 金 · 攻击药水 | 27/2/9 → 27/2/9 |
| 2 | 22 | (2, 6) | 营火 | 无 | 79/80 · 200 金 · 攻击药水 | 79/80 · 200 金 · 攻击药水 | 27/2/9 → 27/2/9 |
| 2 | 23 | (2, 7) | 普通 | 盛碗虫群（`BOWLBUGS_NORMAL`） 胜 79 → 80 HP | 79/80 · 200 金 · 攻击药水 | 80/80 · 211 金 · 敏捷药水 | 27/2/9 → 28/2/9 |
| 2 | 24 | (3, 8) | 无 | 无 | 80/80 · 247 金 · 敏捷药水 | 80/80 · 247 金 · 敏捷药水 | 28/2/9 → 28/2/10 |
| 2 | 25 | (2, 9) | 普通 | 猎人杀手（`HUNTER_KILLER_NORMAL`） 胜 80 → 67 HP | 80/80 · 247 金 · 敏捷药水 | 67/80 · 255 金 · 攻击药水 | 28/2/10 → 29/2/10 |
| 2 | 26 | (2, 10) | 普通 | 许多外骨骼虫（`EXOSKELETONS_NORMAL`） 胜 67 → 66 HP | 67/80 · 255 金 · 攻击药水 | 66/80 · 267 金 · 无 | 29/2/10 → 30/2/10 |
| 2 | 27 | (2, 11) | 营火 | 无 | 66/80 · 267 金 · 无 | 66/80 · 267 金 · 无 | 30/2/10 → 30/2/10 |
| 2 | 28 | (2, 12) | 普通 | 棘刺蟾蜍（`SPINY_TOAD_NORMAL`） 胜 66 → 72 HP | 66/80 · 267 金 · 无 | 72/80 · 276 金 · 无 | 30/2/10 → 30/2/10 |
| 2 | 29 | (1, 13) | 商店 | 无 | 72/80 · 276 金 · 无 | 79/87 · 19 金 · 无 | 30/2/10 → 31/2/11 |
| 2 | 30 | (1, 14) | 营火 | 无 | 79/87 · 19 金 · 无 | 79/87 · 19 金 · 无 | 31/2/11 → 31/2/11 |
| 2 | 31 | (3, 15) | Boss | 无厌沙虫（`THE_INSATIABLE_BOSS`） 胜 79 → 54 HP | 79/87 · 19 金 · 无 | 54/87 · 19 金 · 无 | 31/2/11 → 31/2/11 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×2、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 60〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×2、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 5〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 80/80，金币 77，药水 0号 火焰药水，24 张牌 / 0 张已升级，7 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，附魔 Imbued=1，格挡字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×2、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕、好勇斗狠（`AggressionCard`）〔费 1〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 5〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 0〕、放电异虾〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 80/80，金币 200，药水 无，27 张牌 / 2 张已升级，9 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，附魔 Imbued=1，格挡字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×2、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕、好勇斗狠（`AggressionCard`）〔费 1〕、剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕、愧疚（`Guilty`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 22〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 0〕、放电异虾〔计数 0〕、抱抱先生〔计数 0〕、`Thumbscrew`〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 79/87，金币 19，药水 无，31 张牌 / 2 张已升级，11 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，附魔 Imbued=1，格挡字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×3、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕、好勇斗狠（`AggressionCard`）〔费 1〕、剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕、跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 60〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 0〕、放电异虾〔计数 0〕、抱抱先生〔计数 0〕、`Thumbscrew`〔计数 0〕、护喉甲〔计数 0〕、草莓〔计数 —〕

### 真实终止库存

第 2 幕 F31，HP 54/87，金币 19，药水 无，31 张牌 / 2 张已升级，11 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）〔费 1，附魔 Spiral=1，伤害字段 6〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、涅奥之怒（`NeowsFury`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，附魔 Imbued=1，格挡字段 6〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、受伤（`Injury`）〔原生费用 -1〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 ×3、灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕、惊逃（`StampedeCard`）〔费 2〕、好勇斗狠（`AggressionCard`）〔费 1〕、剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕、跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、涅奥的苦痛〔计数 0〕、`Wuppy`〔计数 0〕、彩虹戒指〔计数 0〕、臂甲〔计数 1〕、百年积木〔计数 0〕、放电异虾〔计数 0〕、抱抱先生〔计数 0〕、`Thumbscrew`〔计数 0〕、护喉甲〔计数 0〕、草莓〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s20"></a>
### 卡奖 · 步 20 · 第 1 幕 F1

HP 65/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、涅奥之怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.390110 | 未选 |
| 1 | 撕裂（`RuptureCard`）〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | 0.362776 | 未选 |
| 2 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.350870 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.420469 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s45"></a>
### 卡奖 · 步 45 · 第 1 幕 F4

HP 68/80，金币 41，药水 无，14 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、挑衅

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.480815 | 未选 |
| 1 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.497263 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.503736 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.483073 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="s65"></a>
### 卡奖 · 步 65 · 第 1 幕 F7

HP 80/80，金币 55，药水 无，16 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击、挑衅 ×2、受伤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 战鼓（`DrumOfBattleCard`）〔费 1〕 | [战鼓](../cards.md#card-drumofbattlecard) · 抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。 | 合法 | 0.635184 | 未选 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.761023 | 未选 |
| 2 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.826501 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.725461 | 未选 |

**实际结算** · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1。

<a id="s89"></a>
### 卡奖 · 步 89 · 第 1 幕 F8

HP 80/80，金币 63，药水 无，17 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅 ×2、受伤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.808049 | 未选 |
| 1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.842697 | 实际选择 |
| 2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.799642 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.815490 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s107"></a>
### 卡奖 · 步 107 · 第 1 幕 F10

HP 80/80，金币 127，药水 无，18 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅 ×2、受伤、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.857459 | 实际选择 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.798314 | 未选 |
| 2 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.819482 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.808598 | 未选 |

**实际结算** · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1。

<a id="s137"></a>
### 卡奖 · 步 137 · 第 1 幕 F13

HP 80/80，金币 18，药水 无，21 张牌 / 0 张已升级，6 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅 ×2、受伤、预备打击、御血术 ×2、灰烬打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 惊逃（`StampedeCard`）〔费 2〕 | [惊逃](../cards.md#card-stampedecard) · Stampede (Uncommon, 2 energy, Power). | 合法 | 0.972105 | 实际选择 |
| 1 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.848360 | 未选 |
| 2 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.872307 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.849537 | 未选 |

**实际结算** · 牌组 + 惊逃〔费 2〕 ×1。

<a id="s172"></a>
### 卡奖 · 步 172 · 第 1 幕 F16

HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅 ×2、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 好勇斗狠（`AggressionCard`）〔费 1〕 | [好勇斗狠](../cards.md#card-aggressioncard) · Aggression (Rare, 1 energy, Power). | 合法 | 0.974139 | 实际选择 |
| 1 | 势不可当（`JuggernautCard`）〔费 2〕 | [势不可当](../cards.md#card-juggernautcard) · Juggernaut (Rare, 2 energy, Power). Deal damage on block-gain. | 合法 | 0.954929 | 未选 |
| 2 | 狂宴（`Feed`）〔费 1，伤害字段 10〕 | [狂宴](../cards.md#card-feed) · 攻击单个敌人。触发致命时增加 3 点最大 HP，升级后增加 4 点。 | 合法 | 0.970528 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.964172 | 未选 |

**实际结算** · 牌组 + 好勇斗狠〔费 1〕 ×1。

<a id="s184"></a>
### 卡奖 · 步 184 · 第 2 幕 F17

HP 80/80，金币 77，药水 无，24 张牌 / 0 张已升级，7 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃、好勇斗狠

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.995715 | 实际选择 |
| 1 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | [劫掠](../cards.md#card-pillage) | 合法 | 0.995012 | 未选 |
| 2 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.995140 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.994195 | 未选 |

**实际结算** · 牌组 + 剑柄打击+〔费 1，伤害字段 10〕 ×1。

<a id="s204"></a>
### 卡奖 · 步 204 · 第 2 幕 F20

HP 79/80，金币 89，药水 0号 攻击药水，25 张牌 / 1 张已升级，9 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术、灰烬打击、惊逃、好勇斗狠、剑柄打击+、愧疚

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.997477 | 未选 |
| 1 | 跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕 | [跃跃欲试](../cards.md#card-expectafight) · 获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。 | 合法 | 0.997999 | 实际选择 |
| 2 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.997479 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.997613 | 未选 |

**实际结算** · 牌组 + 跃跃欲试+〔费 3，格挡字段 20〕 ×1。

<a id="s228"></a>
### 卡奖 · 步 228 · 第 2 幕 F23

HP 80/80，金币 200，药水 无，27 张牌 / 2 张已升级，9 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃、好勇斗狠、剑柄打击+、愧疚、跃跃欲试+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.996377 | 未选 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.997161 | 实际选择 |
| 2 | 坚定不移（`Unmovable`）〔费 2〕 | [坚定不移](../cards.md#card-unmovable) · Unmovable (Rare, 2 energy, Power). | 合法 | 0.996156 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.996589 | 未选 |

**实际结算** · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1。

<a id="s248"></a>
### 卡奖 · 步 248 · 第 2 幕 F25

HP 67/80，金币 247，药水 无，28 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃、好勇斗狠、剑柄打击+、愧疚、跃跃欲试+、剑柄打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | [巨像](../cards.md#card-colossuscard) · 获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。 | 合法 | 0.997914 | 未选 |
| 1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | 0.998374 | 实际选择 |
| 2 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.998289 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.998202 | 未选 |

**实际结算** · 牌组 + 重锤〔费 3，伤害字段 32〕 ×1。

<a id="s273"></a>
### 卡奖 · 步 273 · 第 2 幕 F26

HP 66/80，金币 255，药水 无，29 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃、好勇斗狠、剑柄打击+、愧疚、跃跃欲试+、剑柄打击、重锤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | 0.997717 | 未选 |
| 1 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | [劫掠](../cards.md#card-pillage) | 合法 | 0.997766 | 实际选择 |
| 2 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.997024 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.997368 | 未选 |

**实际结算** · 牌组 + 劫掠〔费 1，伤害字段 6〕 ×1。

<a id="s293"></a>
### 卡奖 · 步 293 · 第 2 幕 F28

HP 72/80，金币 267，药水 无，29 张牌 / 2 张已升级，10 件遗物。

**选前牌组** · 打击 ×4、打击〔附魔 Spiral=1〕、防御 ×4、痛击、进阶之灾、涅奥之怒、完美打击 ×2、挑衅〔附魔 Imbued=1〕、挑衅、受伤、预备打击 ×2、御血术 ×2、灰烬打击、惊逃、好勇斗狠、剑柄打击+、跃跃欲试+、剑柄打击、重锤、劫掠

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.998780 | 未选 |
| 1 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.998857 | 实际选择 |
| 2 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | 0.998519 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.998682 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 涅奥的苦痛 无 → (None, True) · 牌组 + 涅奥之怒〔费 1，伤害字段 10〕 ×1

<a id="s19"></a>
### 步 19 · 第 1 幕 F1 · 战后奖励

HP 65/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s21"></a>
### 步 21 · 第 1 幕 F1 · 战后奖励

HP 65/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 99 → 113

<a id="s23"></a>
### 步 23 · 第 1 幕 F2 · 商店

HP 65/80，金币 113，药水 无，12 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 48 | 可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 78 | 可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 24 | 可买 | 特价 |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 75 | 可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 83 | 可买 |  |
| cards/6 | 天选（`Anointed`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 金纸（`JossPaper`） | 219 | 当前不可买 |  |
| relics/1 | 小血瓶（`BloodVial`） | 167 | 当前不可买 |  |
| relics/2 | 硫磺（`Brimstone`） | 230 | 当前不可买 |  |
| potions/0 | 瓶中精灵（`FairyInABottle`） | 105 | 可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 48 | 可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 11 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 完美打击〔费 2，伤害字段 6〕 · 48 金币、`ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 24 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 49 金币、`ShopBuyCard { idx: 4 }` · 惊逃〔费 2〕 · 75 金币、`ShopBuyCard { idx: 5 }` · 箭雨〔费 1，伤害字段 10〕 · 83 金币、`ShopBuyPotion { idx: 0 }` · 瓶中精灵 · 105 金币、`ShopBuyPotion { idx: 1 }` · 能力药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 火焰药水 · 51 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 0 }` · 完美打击〔费 2，伤害字段 6〕 · 48 金币
- **结算** · 金币 113 → 65 · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1

<a id="s24"></a>
### 步 24 · 第 1 幕 F2 · 商店

HP 65/80，金币 65，药水 无，13 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 78 | 当前不可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 24 | 可买 | 特价 |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 75 | 当前不可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 83 | 当前不可买 |  |
| cards/6 | 天选（`Anointed`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 金纸（`JossPaper`） | 219 | 当前不可买 |  |
| relics/1 | 小血瓶（`BloodVial`） | 167 | 当前不可买 |  |
| relics/2 | 硫磺（`Brimstone`） | 230 | 当前不可买 |  |
| potions/0 | 瓶中精灵（`FairyInABottle`） | 105 | 当前不可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 48 | 可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 24 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 49 金币、`ShopBuyPotion { idx: 1 }` · 能力药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 火焰药水 · 51 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 24 金币
- **结算** · 金币 65 → 41 · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1

<a id="s25"></a>
### 步 25 · 第 1 幕 F2 · 商店

HP 65/80，金币 41，药水 无，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 78 | 当前不可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 999999 | 当前不可买 | 特价 |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 75 | 当前不可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 83 | 当前不可买 |  |
| cards/6 | 天选（`Anointed`）〔费 1〕 | 164 | 当前不可买 |  |
| relics/0 | 金纸（`JossPaper`） | 219 | 当前不可买 |  |
| relics/1 | 小血瓶（`BloodVial`） | 167 | 当前不可买 |  |
| relics/2 | 硫磺（`Brimstone`） | 230 | 当前不可买 |  |
| potions/0 | 瓶中精灵（`FairyInABottle`） | 105 | 当前不可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 48 | 当前不可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 51 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s27"></a>
### 步 27 · 第 1 幕 F3 · 事件 `SpiralingWhirlpool`

HP 65/80，金币 41，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · observe · Enchant a card with Spiral.、`EventChoice { idx: 1 }` · drink · Heal 26 HP.
- **实际** · `EventChoice { idx: 0 }` · observe · Enchant a card with Spiral.
- **结算** · 公开库存相同

<a id="s28"></a>
### 步 28 · 第 1 幕 F3 · 地图

HP 65/80，金币 41，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×1、+ 打击〔费 1，附魔 Spiral=1，伤害字段 6〕 ×1

<a id="s44"></a>
### 步 44 · 第 1 幕 F4 · 战后奖励

HP 68/80，金币 41，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F4 · 战后奖励

HP 68/80，金币 41，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 41 → 55

<a id="s48"></a>
### 步 48 · 第 1 幕 F5 · 事件 `WuppyInTrouble`

HP 68/80，金币 55，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · help_immediately、`EventChoice { idx: 1 }` · be_cautious、`EventChoice { idx: 2 }` · ignore
- **实际** · `EventChoice { idx: 0 }` · help_immediately
- **结算** · 遗物 `Wuppy` 无 → (60, True) · 牌组 + 受伤〔原生费用 -1〕 ×1

<a id="s50"></a>
### 步 50 · 第 1 幕 F6 · 营火

HP 68/80，金币 55，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 68 → 80

<a id="s64"></a>
### 步 64 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 55，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s66"></a>
### 步 66 · 第 1 幕 F7 · 战后奖励

HP 80/80，金币 55，药水 无，17 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 55 → 63

<a id="s87"></a>
### 步 87 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 63，药水 无，17 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 2 }` · Relic/RainbowRing、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 2 }` · Relic/RainbowRing、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/RainbowRing
- **结算** · 遗物 彩虹戒指 无 → (None, True)

<a id="s88"></a>
### 步 88 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 63，药水 无，17 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s90"></a>
### 步 90 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 63，药水 无，18 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/PowerPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowerPotion
- **结算** · 药水 无 → 能力药水

<a id="s91"></a>
### 步 91 · 第 1 幕 F8 · 战后奖励

HP 80/80，金币 63，药水 0号 能力药水，18 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`SkipReward { idx: 0 }` · Gold/26、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/26
- **结算** · 金币 63 → 89

<a id="s93"></a>
### 步 93 · 第 1 幕 F9 · 战后奖励

HP 80/80，金币 127，药水 0号 能力药水，18 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Vambrace、`SkipReward { idx: 0 }` · Chest/Vambrace、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/Vambrace
- **结算** · 遗物 臂甲 无 → (None, True)

<a id="s106"></a>
### 步 106 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 127，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/GamblersBrew、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/GamblersBrew、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s108"></a>
### 步 108 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 127，药水 无，19 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/GamblersBrew、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/GamblersBrew、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/GamblersBrew
- **结算** · 药水 无 → 赌徒特酿

<a id="s109"></a>
### 步 109 · 第 1 幕 F10 · 战后奖励

HP 80/80，金币 127，药水 0号 赌徒特酿，19 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 127 → 135

<a id="s111"></a>
### 步 111 · 第 1 幕 F11 · 营火

HP 80/80，金币 135，药水 0号 赌徒特酿，19 张牌 / 0 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`RestOption { idx: 2 }` · Restore { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 2 }` · Restore { enabled: true }
- **结算** · 遗物 `Wuppy` (0, True) → (60, True)

<a id="s113"></a>
### 步 113 · 第 1 幕 F12 · 商店

HP 80/80，金币 135，药水 0号 赌徒特酿，19 张牌 / 0 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 39 | 可买 | 特价 |
| cards/1 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 78 | 可买 |  |
| cards/2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 79 | 可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 50 | 可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 78 | 可买 |  |
| cards/5 | 探寻打击（`SeekerStrike`）〔费 1，伤害字段 9〕 | 90 | 可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 171 | 当前不可买 |  |
| relics/0 | 剃刀牙（`RazorTooth`） | 310 | 当前不可买 |  |
| relics/1 | 开心小花（`HappyFlower`） | 157 | 当前不可买 |  |
| relics/2 | 多利之镜（`DollysMirror`） | 213 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 51 | 可买 |  |
| potions/1 | 痊愈药水（`CureAll`） | 72 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 18 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 御血术〔费 1，伤害字段 15〕 · 39 金币、`ShopBuyCard { idx: 1 }` · 灰烬打击〔费 1，伤害字段 6〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 火焰屏障〔费 2，格挡字段 12〕 · 79 金币、`ShopBuyCard { idx: 3 }` · 血墙〔费 2，格挡字段 16〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 惊逃〔费 2〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 探寻打击〔费 1，伤害字段 9〕 · 90 金币、`ShopBuyPotion { idx: 0 }` · 无色药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 痊愈药水 · 72 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 49 金币、`ShopRemoveCard { deck_idx: 15 }` · 受伤〔原生费用 -1〕、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，附魔 Spiral=1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 18 }` · 御血术〔费 1，伤害字段 15〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 0 }` · 御血术〔费 1，伤害字段 15〕 · 39 金币
- **结算** · 金币 135 → 96 · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s114"></a>
### 步 114 · 第 1 幕 F12 · 商店

HP 80/80，金币 96，药水 0号 赌徒特酿，20 张牌 / 0 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 78 | 可买 |  |
| cards/2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 79 | 可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 50 | 可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 78 | 可买 |  |
| cards/5 | 探寻打击（`SeekerStrike`）〔费 1，伤害字段 9〕 | 90 | 可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 171 | 当前不可买 |  |
| relics/0 | 剃刀牙（`RazorTooth`） | 310 | 当前不可买 |  |
| relics/1 | 开心小花（`HappyFlower`） | 157 | 当前不可买 |  |
| relics/2 | 多利之镜（`DollysMirror`） | 213 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 51 | 可买 |  |
| potions/1 | 痊愈药水（`CureAll`） | 72 | 可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 灰烬打击〔费 1，伤害字段 6〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 火焰屏障〔费 2，格挡字段 12〕 · 79 金币、`ShopBuyCard { idx: 3 }` · 血墙〔费 2，格挡字段 16〕 · 50 金币、`ShopBuyCard { idx: 4 }` · 惊逃〔费 2〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 探寻打击〔费 1，伤害字段 9〕 · 90 金币、`ShopBuyPotion { idx: 0 }` · 无色药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 痊愈药水 · 72 金币、`ShopBuyPotion { idx: 2 }` · 鲜血药水 · 49 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 1 }` · 灰烬打击〔费 1，伤害字段 6〕 · 78 金币
- **结算** · 金币 96 → 18 · 牌组 + 灰烬打击〔费 1，伤害字段 6〕 ×1

<a id="s115"></a>
### 步 115 · 第 1 幕 F12 · 商店

HP 80/80，金币 18，药水 0号 赌徒特酿，21 张牌 / 0 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/2 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 79 | 当前不可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 50 | 当前不可买 |  |
| cards/4 | 惊逃（`StampedeCard`）〔费 2〕 | 78 | 当前不可买 |  |
| cards/5 | 探寻打击（`SeekerStrike`）〔费 1，伤害字段 9〕 | 90 | 当前不可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 171 | 当前不可买 |  |
| relics/0 | 剃刀牙（`RazorTooth`） | 310 | 当前不可买 |  |
| relics/1 | 开心小花（`HappyFlower`） | 157 | 当前不可买 |  |
| relics/2 | 多利之镜（`DollysMirror`） | 213 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 51 | 当前不可买 |  |
| potions/1 | 痊愈药水（`CureAll`） | 72 | 当前不可买 |  |
| potions/2 | 鲜血药水（`BloodPotion`） | 49 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s135"></a>
### 步 135 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 18，药水 无，21 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 1 }` · Relic/CentennialPuzzle、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 1 }` · Relic/CentennialPuzzle、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/CentennialPuzzle
- **结算** · 遗物 百年积木 无 → (None, True)

<a id="s136"></a>
### 步 136 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 18，药水 无，21 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/33、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s138"></a>
### 步 138 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 18，药水 无，22 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/33、`SkipReward { idx: 0 }` · Gold/33、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/33
- **结算** · 金币 18 → 51

<a id="s140"></a>
### 步 140 · 第 1 幕 F14 · 商店

HP 80/80，金币 51，药水 无，22 张牌 / 0 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 79 | 当前不可买 |  |
| cards/1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 49 | 可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 可买 | 特价 |
| cards/5 | 无休手斧（`ThrummingHatchet`）〔费 1，伤害字段 11〕 | 83 | 当前不可买 |  |
| cards/6 | 潦草急就（`Scrawl`）〔费 1〕 | 168 | 当前不可买 |  |
| relics/0 | 弹珠袋（`BagOfMarbles`） | 183 | 当前不可买 |  |
| relics/1 | 打击木偶（`StrikeDummy`） | 184 | 当前不可买 |  |
| relics/2 | 化学物X（`ChemicalX`） | 204 | 当前不可买 |  |
| potions/0 | 格挡药水（`BlockPotion`） | 49 | 可买 |  |
| potions/1 | 力量药水（`StrengthPotion`） | 49 | 可买 |  |
| potions/2 | 消亡粉末（`PowderedDemise`） | 71 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 预备打击〔费 1，伤害字段 7〕 · 49 金币、`ShopBuyCard { idx: 2 }` · 武装〔费 1，格挡字段 5〕 · 48 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 49 金币、`ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 37 金币、`ShopBuyPotion { idx: 0 }` · 格挡药水 · 49 金币、`ShopBuyPotion { idx: 1 }` · 力量药水 · 49 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 预备打击〔费 1，伤害字段 7〕 · 49 金币
- **结算** · 金币 51 → 2 · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1

<a id="s141"></a>
### 步 141 · 第 1 幕 F14 · 商店

HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 79 | 当前不可买 |  |
| cards/1 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | 999999 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 48 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 37 | 当前不可买 | 特价 |
| cards/5 | 无休手斧（`ThrummingHatchet`）〔费 1，伤害字段 11〕 | 83 | 当前不可买 |  |
| cards/6 | 潦草急就（`Scrawl`）〔费 1〕 | 168 | 当前不可买 |  |
| relics/0 | 弹珠袋（`BagOfMarbles`） | 183 | 当前不可买 |  |
| relics/1 | 打击木偶（`StrikeDummy`） | 184 | 当前不可买 |  |
| relics/2 | 化学物X（`ChemicalX`） | 204 | 当前不可买 |  |
| potions/0 | 格挡药水（`BlockPotion`） | 49 | 当前不可买 |  |
| potions/1 | 力量药水（`StrengthPotion`） | 49 | 当前不可买 |  |
| potions/2 | 消亡粉末（`PowderedDemise`） | 71 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s143"></a>
### 步 143 · 第 1 幕 F15 · 营火

HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`RestOption { idx: 2 }` · Restore { enabled: true }
- **实际** · `RestOption { idx: 2 }` · Restore { enabled: true }
- **结算** · 遗物 `Wuppy` (0, True) → (60, True)

<a id="s171"></a>
### 步 171 · 第 1 幕 F16 · 战后奖励

HP 80/80，金币 2，药水 无，23 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s173"></a>
### 步 173 · 第 1 幕 F16 · 战后奖励

HP 80/80，金币 2，药水 无，24 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/FirePotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FirePotion
- **结算** · 药水 无 → 火焰药水

<a id="s174"></a>
### 步 174 · 第 1 幕 F16 · 战后奖励

HP 80/80，金币 2，药水 0号 火焰药水，24 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · 金币 2 → 77

<a id="s175"></a>
### 步 175 · 第 1 幕 F16 · Boss 奖励

HP 80/80，金币 77，药水 0号 火焰药水，24 张牌 / 0 张已升级，6 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 浮木、`PickBossRelic { idx: 2 }` · 欧洛巴斯之触、`DiscardPotion { potion_slot: 0 }`
- **实际** · `PickBossRelic { idx: 0 }` · 放电异虾
- **结算** · 遗物 放电异虾 无 → (None, True)

<a id="s176"></a>
### 步 176 · 第 2 幕 F16 · 地图

HP 80/80，金币 77，药水 0号 火焰药水，24 张牌 / 0 张已升级，7 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，附魔 Spiral=1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 挑衅〔费 1，格挡字段 6〕 ×1、+ 挑衅〔费 1，附魔 Imbued=1，格挡字段 6〕 ×1

<a id="s183"></a>
### 步 183 · 第 2 幕 F17 · 战后奖励

HP 80/80，金币 77，药水 无，24 张牌 / 0 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s185"></a>
### 步 185 · 第 2 幕 F17 · 战后奖励

HP 80/80，金币 77，药水 无，25 张牌 / 1 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 77 → 89

<a id="s187"></a>
### 步 187 · 第 2 幕 F18 · 事件 `DollRoom`

HP 80/80，金币 89，药水 无，25 张牌 / 1 张已升级，7 件遗物。

- **可选** · `EventChoice { idx: 0 }` · random · Get a random doll relic.、`EventChoice { idx: 1 }` · take_time · Take 5 damage, choose from 2 dolls.、`EventChoice { idx: 2 }` · examine · Take 15 damage, choose from 3 dolls.
- **实际** · `EventChoice { idx: 0 }` · random · Get a random doll relic.
- **结算** · 遗物 抱抱先生 无 → (None, True)

<a id="s189"></a>
### 步 189 · 第 2 幕 F19 · 事件 `MuseumOfTorture`

HP 80/80，金币 89，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · enter
- **实际** · `EventChoice { idx: 0 }` · enter
- **结算** · 公开库存相同

<a id="s190"></a>
### 步 190 · 第 2 幕 F19 · 事件 `MuseumOfTorture`

HP 80/80，金币 89，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · view_display
- **实际** · `EventChoice { idx: 0 }` · view_display
- **结算** · 公开库存相同

<a id="s191"></a>
### 步 191 · 第 2 幕 F19 · 事件 `MuseumOfTorture`

HP 80/80，金币 89，药水 无，25 张牌 / 1 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · take、`EventChoice { idx: 1 }` · break_out
- **实际** · `EventChoice { idx: 0 }` · take
- **结算** · 遗物 `Thumbscrew` 无 → (None, True) · 牌组 + 愧疚〔原生费用 -1〕 ×1

<a id="s202"></a>
### 步 202 · 第 2 幕 F20 · 战后奖励

HP 79/80，金币 89，药水 无，25 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/AttackPotion、`TakeReward { idx: 2 }` · Card/Hemokinesis/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 2 }` · Card/Hemokinesis/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s203"></a>
### 步 203 · 第 2 幕 F20 · 战后奖励

HP 79/80，金币 89，药水 0号 攻击药水，25 张牌 / 1 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 2 }` · Card/Hemokinesis/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 2 }` · Card/Hemokinesis/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s205"></a>
### 步 205 · 第 2 幕 F20 · 战后奖励

HP 79/80，金币 89，药水 0号 攻击药水，26 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 2 }` · Card/Hemokinesis/false、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 2 }` · Card/Hemokinesis/false、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · Card/Hemokinesis/false
- **结算** · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s206"></a>
### 步 206 · 第 2 幕 F20 · 战后奖励

HP 79/80，金币 89，药水 0号 攻击药水，27 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 89 → 100

<a id="s208"></a>
### 步 208 · 第 2 幕 F21 · 事件 `TheLanternKey`

HP 79/80，金币 100，药水 0号 攻击药水，27 张牌 / 2 张已升级，9 件遗物。

- **可选** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.、`EventChoice { idx: 1 }` · keep_key · Fight for Lantern Key card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · return_key · Gain 100 gold.
- **结算** · 金币 100 → 200

<a id="s210"></a>
### 步 210 · 第 2 幕 F22 · 营火

HP 79/80，金币 200，药水 0号 攻击药水，27 张牌 / 2 张已升级，9 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`RestOption { idx: 2 }` · Restore { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 2 }` · Restore { enabled: true }
- **结算** · 遗物 `Wuppy` (0, True) → (60, True)

<a id="s227"></a>
### 步 227 · 第 2 幕 F23 · 战后奖励

HP 80/80，金币 200，药水 无，27 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s229"></a>
### 步 229 · 第 2 幕 F23 · 战后奖励

HP 80/80，金币 200，药水 无，28 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/DexterityPotion、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/DexterityPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/DexterityPotion
- **结算** · 药水 无 → 敏捷药水

<a id="s230"></a>
### 步 230 · 第 2 幕 F23 · 战后奖励

HP 80/80，金币 200，药水 0号 敏捷药水，28 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 200 → 211

<a id="s232"></a>
### 步 232 · 第 2 幕 F24 · 战后奖励

HP 80/80，金币 247，药水 0号 敏捷药水，28 张牌 / 2 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Gorget、`SkipReward { idx: 0 }` · Chest/Gorget、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/Gorget
- **结算** · 遗物 护喉甲 无 → (None, True)

<a id="s247"></a>
### 步 247 · 第 2 幕 F25 · 战后奖励

HP 67/80，金币 247，药水 无，28 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/AttackPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s249"></a>
### 步 249 · 第 2 幕 F25 · 战后奖励

HP 67/80，金币 247，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/AttackPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s250"></a>
### 步 250 · 第 2 幕 F25 · 战后奖励

HP 67/80，金币 247，药水 0号 攻击药水，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 247 → 255

<a id="s272"></a>
### 步 272 · 第 2 幕 F26 · 战后奖励

HP 66/80，金币 255，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s274"></a>
### 步 274 · 第 2 幕 F26 · 战后奖励

HP 66/80，金币 255，药水 无，30 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 255 → 267

<a id="s276"></a>
### 步 276 · 第 2 幕 F27 · 营火

HP 66/80，金币 267，药水 无，30 张牌 / 2 张已升级，10 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`RestOption { idx: 2 }` · Restore { enabled: true }
- **实际** · `RestOption { idx: 2 }` · Restore { enabled: true }
- **结算** · 遗物 `Wuppy` (0, True) → (60, True)

<a id="s292"></a>
### 步 292 · 第 2 幕 F28 · 战后奖励

HP 72/80，金币 267，药水 无，29 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s294"></a>
### 步 294 · 第 2 幕 F28 · 战后奖励

HP 72/80，金币 267，药水 无，30 张牌 / 2 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 267 → 276

<a id="s296"></a>
### 步 296 · 第 2 幕 F29 · 商店

HP 72/80，金币 276，药水 无，30 张牌 / 2 张已升级，10 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 彼岸咆哮（`HowlFromBeyond`）〔费 3，伤害字段 18〕 | 38 | 可买 | 特价 |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 71 | 可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 48 | 可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 72 | 可买 |  |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 可买 |  |
| cards/6 | 怀旧（`NostalgiaCard`）〔费 1〕 | 165 | 可买 |  |
| relics/0 | 草莓（`Strawberry`） | 186 | 可买 |  |
| relics/1 | 锚（`Anchor`） | 158 | 可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 181 | 可买 |  |
| potions/0 | 迅捷药水（`SwiftPotion`） | 51 | 可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 可买 |  |
| potions/2 | 铁心药水（`HeartOfIron`） | 71 | 可买 |  |
| 删牌 | 当前可删对象 29 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 彼岸咆哮〔费 3，伤害字段 18〕 · 38 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 71 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 燃烧〔费 1〕 · 72 金币、`ShopBuyCard { idx: 5 }` · 炸弹〔费 2〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 怀旧〔费 1〕 · 165 金币、`ShopBuyRelic { idx: 0 }` · 草莓 · 186 金币、`ShopBuyRelic { idx: 1 }` · 锚 · 158 金币、`ShopBuyRelic { idx: 2 }` · 工具箱 · 181 金币、`ShopBuyPotion { idx: 0 }` · 迅捷药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 鲜血药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 铁心药水 · 71 金币、`ShopRemoveCard { deck_idx: 15 }` · 受伤〔原生费用 -1〕、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，附魔 Spiral=1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 涅奥之怒〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 12 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 13 }` · 挑衅〔费 1，附魔 Imbued=1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 挑衅〔费 1，格挡字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 18 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 19 }` · 灰烬打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 20 }` · 惊逃〔费 2〕、`ShopRemoveCard { deck_idx: 21 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 22 }` · 好勇斗狠〔费 1〕、`ShopRemoveCard { deck_idx: 23 }` · 剑柄打击+〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 24 }` · 跃跃欲试+〔费 3，格挡字段 20〕、`ShopRemoveCard { deck_idx: 25 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 26 }` · 剑柄打击〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 27 }` · 重锤〔费 3，伤害字段 32〕、`ShopRemoveCard { deck_idx: 28 }` · 劫掠〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 29 }` · 双重打击〔费 1，伤害字段 5〕、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 0 }` · 草莓 · 186 金币
- **结算** · HP 72 → 79 · 最大 HP 80 → 87 · 金币 276 → 90 · 遗物 草莓 无 → (None, True)

<a id="s297"></a>
### 步 297 · 第 2 幕 F29 · 商店

HP 79/87，金币 90，药水 无，30 张牌 / 2 张已升级，11 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 彼岸咆哮（`HowlFromBeyond`）〔费 3，伤害字段 18〕 | 38 | 可买 | 特价 |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 71 | 可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 48 | 可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 72 | 可买 |  |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 可买 |  |
| cards/6 | 怀旧（`NostalgiaCard`）〔费 1〕 | 165 | 当前不可买 |  |
| relics/0 | 草莓（`Strawberry`） | 999999 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 158 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 181 | 当前不可买 |  |
| potions/0 | 迅捷药水（`SwiftPotion`） | 51 | 可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 可买 |  |
| potions/2 | 铁心药水（`HeartOfIron`） | 71 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 彼岸咆哮〔费 3，伤害字段 18〕 · 38 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 71 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 燃烧〔费 1〕 · 72 金币、`ShopBuyCard { idx: 5 }` · 炸弹〔费 2〕 · 84 金币、`ShopBuyPotion { idx: 0 }` · 迅捷药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 鲜血药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 铁心药水 · 71 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 71 金币
- **结算** · 金币 90 → 19 · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s298"></a>
### 步 298 · 第 2 幕 F29 · 商店

HP 79/87，金币 19，药水 无，31 张牌 / 2 张已升级，11 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 彼岸咆哮（`HowlFromBeyond`）〔费 3，伤害字段 18〕 | 38 | 当前不可买 | 特价 |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 48 | 当前不可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 72 | 当前不可买 |  |
| cards/5 | 炸弹（`TheBombCard`）〔费 2〕 | 84 | 当前不可买 |  |
| cards/6 | 怀旧（`NostalgiaCard`）〔费 1〕 | 165 | 当前不可买 |  |
| relics/0 | 草莓（`Strawberry`） | 999999 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 158 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 181 | 当前不可买 |  |
| potions/0 | 迅捷药水（`SwiftPotion`） | 51 | 当前不可买 |  |
| potions/1 | 鲜血药水（`BloodPotion`） | 48 | 当前不可买 |  |
| potions/2 | 铁心药水（`HeartOfIron`） | 71 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s300"></a>
### 步 300 · 第 2 幕 F30 · 营火

HP 79/87，金币 19，药水 无，31 张牌 / 2 张已升级，11 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`RestOption { idx: 2 }` · Restore { enabled: true }
- **实际** · `RestOption { idx: 2 }` · Restore { enabled: true }
- **结算** · 遗物 `Wuppy` (16, True) → (60, True)

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (0, 1) 普通战斗（精英 7、营火 8、商店 2、未知 3） · logit -0.1791 / (1, 1) 普通战斗（精英 7、营火 8、商店 2、未知 4） · logit -1.5621 / (2, 1) 普通战斗（精英 6、营火 7、商店 3、未知 4） · logit 3.1806 / (4, 1) 普通战斗（精英 6、营火 7、商店 2、未知 5） · logit 3.1618 / (5, 1) 普通战斗（精英 6、营火 6、商店 2、未知 5） · logit 0.3345 / (6, 1) 普通战斗（精英 6、营火 6、商店 2、未知 6） · logit 2.3605 | (2, 1) |
| 22 | 1 | 1 | [2, 1] | (2, 2) 商店（精英 6、营火 7、商店 3、未知 4） · logit 3.9665 | (2, 2) |
| 26 | 1 | 2 | [2, 2] | (3, 3) 未知（精英 6、营火 7、商店 2、未知 4） · logit 4.7421 | (3, 3) |
| 29 | 1 | 3 | [3, 3] | (3, 4) 普通战斗（精英 6、营火 7、商店 2、未知 3） · logit 0.4626 | (3, 4) |
| 47 | 1 | 4 | [3, 4] | (2, 5) 未知（精英 6、营火 7、商店 2、未知 3） · logit 3.4974 | (2, 5) |
| 49 | 1 | 5 | [2, 5] | (1, 6) 普通战斗（精英 3、营火 6、商店 2、未知 1） · logit 1.0300 / (2, 6) 营火（精英 5、营火 6、商店 2、未知 1） · logit 7.3879 / (3, 6) 精英（精英 6、营火 5、商店 2、未知 2） · logit -5.2954 | (2, 6) |
| 51 | 1 | 6 | [2, 6] | (3, 7) 普通战斗（精英 5、营火 5、商店 2、未知 1） · logit -2.1211 | (3, 7) |
| 67 | 1 | 7 | [3, 7] | (4, 8) 精英（精英 5、营火 5、商店 2、未知 1） · logit -5.0157 | (4, 8) |
| 92 | 1 | 8 | [4, 8] | (4, 9) 宝箱（精英 4、营火 5、商店 2、未知 1） · logit 0.3672 | (4, 9) |
| 94 | 1 | 9 | [4, 9] | (3, 10) 普通战斗（精英 3、营火 5、商店 2、未知 1） · logit 2.1805 / (4, 10) 精英（精英 3、营火 3、商店 1、未知 1） · logit -5.2761 | (3, 10) |
| 110 | 1 | 10 | [3, 10] | (3, 11) 营火（精英 2、营火 3、商店 2、未知 0） · logit 12.1118 / (4, 11) 普通战斗（精英 2、营火 3、商店 1、未知 1） · logit 3.2230 | (3, 11) |
| 112 | 1 | 11 | [3, 11] | (2, 12) 精英（精英 1、营火 1、商店 0、未知 0） · logit -6.3438 / (4, 12) 商店（精英 1、营火 1、商店 2、未知 0） · logit -1.5453 | (4, 12) |
| 116 | 1 | 12 | [4, 12] | (4, 13) 精英（精英 1、营火 1、商店 1、未知 0） · logit -5.6882 | (4, 13) |
| 139 | 1 | 13 | [4, 13] | (3, 14) 商店（精英 0、营火 1、商店 1、未知 0） · logit 8.1846 / (4, 14) 普通战斗（精英 0、营火 1、商店 0、未知 0） · logit 3.6324 | (3, 14) |
| 142 | 1 | 14 | [3, 14] | (3, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 6.1550 | (3, 15) |
| 144 | 1 | 15 | [3, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.8109 | (3, 16) |
| 177 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 5、营火 5、商店 2、未知 6） · logit 3.4683 / (3, 1) 普通战斗（精英 6、营火 6、商店 3、未知 6） · logit 1.9067 / (6, 1) 普通战斗（精英 6、营火 6、商店 2、未知 5） · logit -0.2951 | (0, 1) |
| 186 | 2 | 17 | [0, 1] | (0, 2) 未知（精英 5、营火 5、商店 2、未知 6） · logit 2.9181 | (0, 2) |
| 188 | 2 | 18 | [0, 2] | (0, 3) 未知（精英 5、营火 5、商店 2、未知 5） · logit -0.3163 | (0, 3) |
| 192 | 2 | 19 | [0, 3] | (1, 4) 普通战斗（精英 5、营火 5、商店 2、未知 4） · logit -0.2790 | (1, 4) |
| 207 | 2 | 20 | [1, 4] | (0, 5) 普通战斗（精英 5、营火 4、商店 2、未知 3） · logit -2.5851 / (1, 5) 未知（精英 4、营火 5、商店 2、未知 4） · logit 6.9125 | (1, 5) |
| 209 | 2 | 21 | [1, 5] | (2, 6) 营火（精英 4、营火 5、商店 2、未知 3） · logit 7.7853 | (2, 6) |
| 211 | 2 | 22 | [2, 6] | (2, 7) 普通战斗（精英 4、营火 4、商店 2、未知 3） · logit 3.8370 | (2, 7) |
| 231 | 2 | 23 | [2, 7] | (3, 8) 宝箱（精英 4、营火 4、商店 2、未知 3） · logit 1.5865 | (3, 8) |
| 233 | 2 | 24 | [3, 8] | (2, 9) 普通战斗（精英 2、营火 2、商店 1、未知 2） · logit 1.3490 / (4, 9) 精英（精英 4、营火 3、商店 2、未知 2） · logit -3.7512 | (2, 9) |
| 251 | 2 | 25 | [2, 9] | (2, 10) 未知（精英 2、营火 2、商店 1、未知 2） · logit 7.6051 | (2, 10) |
| 275 | 2 | 26 | [2, 10] | (2, 11) 营火（精英 0、营火 2、商店 1、未知 0） · logit 8.1651 / (3, 11) 精英（精英 2、营火 1、商店 1、未知 1） · logit -4.8613 | (2, 11) |
| 277 | 2 | 27 | [2, 11] | (2, 12) 普通战斗（精英 0、营火 1、商店 1、未知 0） · logit 1.3691 | (2, 12) |
| 295 | 2 | 28 | [2, 12] | (1, 13) 商店（精英 0、营火 1、商店 1、未知 0） · logit 12.2495 | (1, 13) |
| 299 | 2 | 29 | [1, 13] | (1, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 9.0150 | (1, 14) |
| 301 | 2 | 30 | [1, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -2.4586 | (3, 15) |
